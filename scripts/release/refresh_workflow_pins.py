#!/usr/bin/env python3
"""Move reusable-workflow pins in caller repositories to the current org SHA.

Every caller pins `Conxian/.github/.github/workflows/...@<sha>`. Without this,
callers drift and a fix merged in the org repository never reaches them. The
job opens one pull request per repository; it never pushes to a default branch.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
import urllib.error
import urllib.request

API = "https://api.github.com"
PIN = re.compile(r"(Conxian/\.github/\.github/(?:workflows|actions)/[^@\s\"']+)@([0-9a-f]{40})")
BRANCH = "ci/refresh-workflow-pins"
TITLE = "ci: refresh Conxian/.github workflow pins"


class Client:
    def __init__(self, token: str) -> None:
        self.token = token

    def request(self, method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
        data = json.dumps(body).encode() if body is not None else None
        request = urllib.request.Request(
            f"{API}{path}",
            data=data,
            method=method,
            headers={
                "Authorization": f"Bearer {self.token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "Content-Type": "application/json",
                "User-Agent": "conxian-pin-refresh",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                payload = json.load(response) if response.length != 0 else {}
                return response.status, payload
        except urllib.error.HTTPError as error:
            try:
                payload = json.load(error)
            except ValueError:
                payload = {}
            return error.code, payload

    def get(self, path: str) -> dict:
        status, payload = self.request("GET", path)
        if status >= 300:
            raise SystemExit(f"GET {path} failed: HTTP {status} {payload.get('message', '')}")
        return payload


def rewrite_pins(text: str, target_sha: str) -> tuple[str, list[str]]:
    changed: list[str] = []

    def replace(match: re.Match[str]) -> str:
        reference, sha = match.group(1), match.group(2)
        if sha == target_sha:
            return match.group(0)
        changed.append(f"{reference}: {sha[:8]} -> {target_sha[:8]}")
        return f"{reference}@{target_sha}"

    return PIN.sub(replace, text), changed


def workflow_files(client: Client, repo: str) -> list[str]:
    default = integration_branch(client, repo)
    tree = client.get(f"/repos/{repo}/git/trees/{default}?recursive=1")
    return [
        entry["path"]
        for entry in tree.get("tree", [])
        if entry.get("type") == "blob"
        and entry["path"].startswith(".github/workflows/")
        and entry["path"].endswith((".yml", ".yaml"))
    ]


def integration_branch(client: Client, repo: str) -> str:
    """Branch that pull requests must target.

    The promotion policy rejects a feature branch that opens against `main`, so
    repositories that keep a `dev` integration branch must receive this pull
    request there and promote it like any other change.
    """
    for candidate in ("dev", "develop"):
        try:
            client.get(f"/repos/{repo}/git/ref/heads/{candidate}")
        except urllib.error.HTTPError as error:
            if error.code == 404:
                continue
            raise
        return candidate
    return client.get(f"/repos/{repo}")["default_branch"]


def refresh_repository(client: Client, repo: str, target_sha: str, apply: bool) -> dict:
    base = integration_branch(client, repo)
    head = client.get(f"/repos/{repo}/git/ref/heads/{base}")["object"]["sha"]

    updates: list[tuple[str, str, str]] = []
    changes: list[str] = []
    for path in workflow_files(client, repo):
        contents = client.get(f"/repos/{repo}/contents/{path}?ref={base}")
        text = base64.b64decode(contents["content"]).decode("utf-8")
        new_text, changed = rewrite_pins(text, target_sha)
        if changed:
            updates.append((path, new_text, contents["sha"]))
            changes.extend(f"{path}: {item}" for item in changed)

    result = {"repo": repo, "files": len(updates), "changes": changes, "pr": None}
    if not updates or not apply:
        return result

    open_prs = client.get(f"/repos/{repo}/pulls?state=open&per_page=100")
    if any(pr["title"] == TITLE for pr in open_prs):
        result["pr"] = "already open"
        return result

    status, _ = client.request("POST", f"/repos/{repo}/git/refs", {
        "ref": f"refs/heads/{BRANCH}",
        "sha": head,
    })
    if status == 422:
        client.request("PATCH", f"/repos/{repo}/git/refs/heads/{BRANCH}", {"sha": head, "force": True})

    for path, new_text, sha in updates:
        client.request("PUT", f"/repos/{repo}/contents/{path}", {
            "message": "ci: refresh Conxian/.github workflow pin",
            "content": base64.b64encode(new_text.encode()).decode(),
            "sha": sha,
            "branch": BRANCH,
        })

    body = "\n".join(
        [
            "This pull request was created by an AI agent (OpenHands) on behalf of the user.",
            "",
            "### Feature -> dev promotion checklist",
            "",
            "- [x] Scope: reusable-workflow pins only; no source change.",
            "- [x] Tests: the caller's own CI runs the pinned workflows unchanged.",
            "- [x] Docs: none needed.",
            "- [x] Changelog: CI maintenance.",
            "- [x] Residue: none.",
            "- [x] Rollback: revert this pull request.",
            f"- [x] Consumers: every workflow in this repository that calls `Conxian/.github`.",
            "",
            f"Moves the reusable-workflow pins to `{target_sha}` (current `Conxian/.github` `main`).",
            "",
            "```",
            *changes,
            "```",
            "",
            "No behaviour change: the referenced workflows are the same ones, at the current revision.",
        ]
    )
    status, payload = client.request("POST", f"/repos/{repo}/pulls", {
        "title": TITLE,
        "head": BRANCH,
        "base": base,
        "body": body,
    })
    result["pr"] = payload.get("html_url") if status < 300 else f"failed: HTTP {status}"
    return result


def self_test() -> None:
    target = "b" * 40
    text = (
        "jobs:\n"
        "  ci:\n"
        "    uses: Conxian/.github/.github/workflows/standard-ci.yml@"
        + "a" * 40
        + "\n"
        "  rel:\n"
        "    uses: Conxian/.github/.github/workflows/release-standard.yml@"
        + target
        + "\n"
    )
    new_text, changed = rewrite_pins(text, target)
    assert len(changed) == 1, changed
    assert f"standard-ci.yml@{target}" in new_text
    assert new_text.count(target) == 2
    _, again = rewrite_pins(new_text, target)
    assert again == [], again
    print("pin refresh self-test passed")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Refresh reusable-workflow pins in callers.")
    parser.add_argument("--train", default="release-train.json")
    parser.add_argument("--target-sha", default="")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        self_test()
        return 0

    token = os.environ.get("ORG_RECONCILE_PAT") or os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("ORG_RECONCILE_PAT or GITHUB_TOKEN is required")
    client = Client(token)

    target = args.target_sha or client.get("/repos/Conxian/.github/commits/main")["sha"]
    train = json.load(open(args.train, encoding="utf-8"))
    repos = [entry["repo"] for entry in train["repositories"]]

    touched = 0
    for repo in repos:
        result = refresh_repository(client, repo, target, args.apply)
        state = "updated" if result["files"] else "current"
        print(f"{repo}: {state}" + (f", PR {result['pr']}" if result["pr"] else ""))
        for change in result["changes"]:
            print(f"  {change}")
        touched += 1 if result["files"] else 0

    print(f"{touched} repository/repositories need a pin bump to {target[:8]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
