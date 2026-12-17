#!/usr/bin/env python3
"""Decide whether a repository is ready to release.

The conductor runs this for every repository on the release schedule and turns
the output into one issue. The point is not to know the version number; it is to
answer, per repository, "can the train leave, and if not, what is missing".

The evaluation is a pure function over a snapshot so it can be tested without
the network. Collection is a thin REST client.
"""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.request
from typing import Any

API = "https://api.github.com"


class Http:
    def __init__(self, token: str, base: str = API) -> None:
        self.token = token
        self.base = base

    def get(self, path: str) -> Any:
        request = urllib.request.Request(
            f"{self.base}{path}",
            headers={
                "Authorization": f"Bearer {self.token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "conxian-release-readiness",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            if error.code in (403, 404, 409, 422):
                return {"__status__": error.code}
            raise


def _safe(get: Any, path: str, default: Any) -> Any:
    payload = get(path)
    if isinstance(payload, dict) and "__status__" in payload:
        return default
    return payload


def _parse(timestamp: str | None) -> dt.datetime | None:
    if not timestamp:
        return None
    return dt.datetime.fromisoformat(timestamp.replace("Z", "+00:00"))


def summarise_checks(runs: list[dict[str, Any]]) -> dict[str, Any]:
    failing: list[str] = []
    pending: list[str] = []
    for run in runs:
        name = run.get("name") or "unknown"
        if run.get("status") != "completed":
            pending.append(name)
        elif run.get("conclusion") not in ("success", "neutral", "skipped"):
            failing.append(name)
    state = "failure" if failing else ("pending" if pending else "success")
    return {"state": state, "failing": sorted(failing), "pending": sorted(pending)}


def collect(repo: str, token: str, branch: str = "main", http: Http | None = None) -> dict[str, Any]:
    client = http or Http(token)
    get = client.get

    releases = _safe(get, f"/repos/{repo}/releases?per_page=20", []) or []
    published = [
        release for release in releases if isinstance(release, dict) and not release.get("draft")
    ]
    latest = published[0] if published else None

    head = _safe(get, f"/repos/{repo}/commits/{branch}", {}) or {}
    head_sha = head.get("sha", "")
    head_date = ((head.get("commit") or {}).get("committer") or {}).get("date")

    tag_sha = ""
    commits_since = 0
    if latest:
        reference = _safe(get, f"/repos/{repo}/git/ref/tags/{latest['tag_name']}", {}) or {}
        target = (reference.get("object") or {}).get("sha", "")
        if (reference.get("object") or {}).get("type") == "tag" and target:
            tag_object = _safe(get, f"/repos/{repo}/git/tags/{target}", {}) or {}
            target = (tag_object.get("object") or {}).get("sha", "")
        tag_sha = target
        if tag_sha and head_sha and tag_sha != head_sha:
            comparison = _safe(get, f"/repos/{repo}/compare/{tag_sha}...{head_sha}", {}) or {}
            commits_since = int(comparison.get("ahead_by") or 0)

    open_prs = _safe(get, f"/repos/{repo}/pulls?state=open&per_page=50", []) or []
    release_prs = [
        pr
        for pr in open_prs
        if isinstance(pr, dict)
        and str(pr.get("title", "")).lower().startswith(
            ("chore(release)", "chore: release", "release:")
        )
    ]
    release_pr = None
    if release_prs:
        pr = release_prs[0]
        checks = _safe(
            get, f"/repos/{repo}/commits/{pr['head']['sha']}/check-runs?per_page=100", {}
        ) or {}
        runs = checks.get("check_runs", []) if isinstance(checks, dict) else []
        release_pr = {
            "number": pr.get("number"),
            "title": pr.get("title", ""),
            "draft": bool(pr.get("draft")),
            "checks": summarise_checks(runs),
        }

    checks = _safe(get, f"/repos/{repo}/commits/{head_sha}/check-runs?per_page=100", {}) or {}
    runs = checks.get("check_runs", []) if isinstance(checks, dict) else []

    manifest = _safe(get, f"/repos/{repo}/contents/.release-please-manifest.json", {}) or {}
    manifest_version = None
    if manifest.get("content"):
        try:
            decoded = base64.b64decode(manifest["content"]).decode("utf-8")
            manifest_version = json.loads(decoded).get(".")
        except (ValueError, KeyError):
            manifest_version = None

    repository = _safe(get, f"/repos/{repo}", {}) or {}
    environments = _safe(get, f"/repos/{repo}/environments", {}) or {}
    environment_names = [
        env.get("name") for env in environments.get("environments", []) if isinstance(env, dict)
    ]

    return {
        "repo": repo,
        "branch": branch,
        "main_sha": head_sha,
        "main_date": head_date,
        "last_release": {
            "tag": (latest or {}).get("tag_name"),
            "published_at": (latest or {}).get("published_at"),
            "commit": tag_sha,
        },
        "commits_since_release": commits_since,
        "release_pr": release_pr,
        "main_checks": summarise_checks(runs),
        "manifest_version": manifest_version,
        "immutable_releases": bool(repository.get("immutable_releases")),
        "environments": environment_names,
        "open_pr_count": len([pr for pr in open_prs if isinstance(pr, dict)]),
    }


def evaluate(
    snapshot: dict[str, Any], cadence_days: int, now: dt.datetime | None = None
) -> dict[str, Any]:
    now = now or dt.datetime.now(dt.timezone.utc)
    reasons: list[str] = []
    actions: list[str] = []

    last = snapshot.get("last_release") or {}
    released_at = _parse(last.get("published_at"))
    age_days = (now - released_at).days if released_at else None
    cadence_days = max(int(cadence_days), 1)
    due = age_days is None or age_days >= cadence_days

    if age_days is None:
        reasons.append("no published release")
    else:
        reasons.append(
            f"last release {last.get('tag')} is {age_days}d old (cadence {cadence_days}d)"
        )

    main_checks = snapshot.get("main_checks") or {}
    if main_checks.get("state") == "failure":
        verdict = "blocked"
        reasons.append("main is red: " + ", ".join(main_checks.get("failing", [])))
        actions.append("fix the failing checks on main before the train")
    elif snapshot.get("release_pr"):
        pr = snapshot["release_pr"]
        checks = (pr.get("checks") or {}).get("state")
        if pr.get("draft"):
            verdict = "waiting"
            reasons.append(f"release PR #{pr['number']} is still a draft")
            actions.append(f"mark PR #{pr['number']} ready for review")
        elif checks == "success":
            verdict = "ready"
            reasons.append(f"release PR #{pr['number']} is green")
            actions.append(f"merge PR #{pr['number']}; the tag then triggers release-standard")
        elif checks == "failure":
            verdict = "blocked"
            reasons.append(f"release PR #{pr['number']} has failing checks")
            actions.append(f"fix PR #{pr['number']}")
        else:
            verdict = "waiting"
            reasons.append(f"release PR #{pr['number']} checks are still running")
    elif not due:
        verdict = "ok"
        actions.append("nothing to do until the next train")
    elif snapshot.get("commits_since_release", 0) == 0 and last.get("tag"):
        verdict = "idle"
        reasons.append("no commits on main since the last release")
        actions.append("nothing to release")
    else:
        verdict = "due"
        reasons.append(
            f"{snapshot.get('commits_since_release')} commits on main since the last release"
        )
        actions.append(
            "check the release-please run on main: it opens a pull request only when a "
            "feat, fix or perf commit landed since the last tag"
        )

    manifest_version = snapshot.get("manifest_version")
    last_tag = (last.get("tag") or "").lstrip("v")
    if manifest_version and last_tag and manifest_version != last_tag:
        reasons.append(f"manifest {manifest_version} != last tag {last_tag}")
        if verdict in ("ok", "idle"):
            verdict = "due"
            actions.append("a release PR is outstanding: open it with release-please")

    if "release" not in (snapshot.get("environments") or []):
        reasons.append("no release environment: a tag publish will run without an approval gate")

    return {
        "repo": snapshot.get("repo"),
        "verdict": verdict,
        "due": due,
        "age_days": age_days,
        "cadence_days": cadence_days,
        "reasons": reasons,
        "actions": actions,
    }


VERDICT_ORDER = {"blocked": 0, "ready": 1, "due": 2, "waiting": 3, "idle": 4, "ok": 5}


def render(results: list[dict[str, Any]], title: str) -> str:
    lines = [
        f"## {title}",
        "",
        "| Repository | Verdict | Last release | Cadence | Why | Next |",
        "|---|---|---|---|---|---|",
    ]
    for row in sorted(
        results, key=lambda item: (VERDICT_ORDER.get(item["verdict"], 9), item["repo"])
    ):
        age = "never" if row["age_days"] is None else f"{row['age_days']}d"
        lines.append(
            "| `{repo}` | **{verdict}** | {age} | {cadence}d | {why} | {next} |".format(
                repo=row["repo"],
                verdict=row["verdict"],
                age=age,
                cadence=row["cadence_days"],
                why="; ".join(row["reasons"]),
                next="; ".join(row["actions"]) or "-",
            )
        )
    counts: dict[str, int] = {}
    for row in results:
        counts[row["verdict"]] = counts.get(row["verdict"], 0) + 1
    lines += ["", "Totals: " + ", ".join(f"{name}={count}" for name, count in sorted(counts.items()))]
    return "\n".join(lines)


def self_test() -> None:
    now = dt.datetime(2026, 12, 17, tzinfo=dt.timezone.utc)

    def snapshot(**overrides: Any) -> dict[str, Any]:
        base = {
            "repo": "Conxian/demo",
            "last_release": {"tag": "v1.0.0", "published_at": "2026-12-10T00:00:00Z"},
            "commits_since_release": 3,
            "release_pr": None,
            "main_checks": {"state": "success", "failing": [], "pending": []},
            "manifest_version": "1.0.0",
            "environments": ["release"],
        }
        base.update(overrides)
        return base

    cases = [
        (
            "fresh release, no work",
            snapshot(
                last_release={"tag": "v1.0.0", "published_at": "2026-12-16T00:00:00Z"},
                commits_since_release=0,
            ),
            14,
            "ok",
        ),
        (
            "red main wins over everything",
            snapshot(main_checks={"state": "failure", "failing": ["build"], "pending": []}),
            14,
            "blocked",
        ),
        (
            "green release PR",
            snapshot(release_pr={"number": 7, "draft": False, "checks": {"state": "success"}}),
            14,
            "ready",
        ),
        (
            "draft release PR",
            snapshot(release_pr={"number": 7, "draft": True, "checks": {"state": "success"}}),
            14,
            "waiting",
        ),
        (
            "never released",
            snapshot(
                last_release={"tag": None, "published_at": None},
                commits_since_release=0,
                manifest_version=None,
            ),
            31,
            "due",
        ),
        (
            "overdue with commits",
            snapshot(last_release={"tag": "v1.0.0", "published_at": "2026-11-20T00:00:00Z"}),
            14,
            "due",
        ),
        (
            "overdue but nothing to ship",
            snapshot(
                commits_since_release=0,
                last_release={"tag": "v1.0.0", "published_at": "2026-11-01T00:00:00Z"},
            ),
            14,
            "idle",
        ),
        (
            "manifest ahead of tag",
            snapshot(
                last_release={"tag": "v1.0.0", "published_at": "2026-12-16T00:00:00Z"},
                commits_since_release=0,
                manifest_version="1.1.0",
            ),
            14,
            "due",
        ),
    ]

    failures = 0
    for label, snap, cadence, expected in cases:
        actual = evaluate(snap, cadence, now=now)["verdict"]
        if actual != expected:
            failures += 1
            print(f"FAIL: {label}: expected {expected}, got {actual}")
        else:
            print(f"ok: {label}")

    red = evaluate(
        snapshot(main_checks={"state": "failure", "failing": ["build"], "pending": []}),
        14,
        now=now,
    )
    if "build" not in " ".join(red["reasons"]):
        failures += 1
        print("FAIL: blocked verdict must name the failing check")

    if failures:
        raise SystemExit(f"{failures} readiness self-test case(s) failed")
    print("release readiness self-test passed")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Release readiness for one repository.")
    parser.add_argument("--repo", help="owner/name")
    parser.add_argument("--cadence-days", type=int, default=14)
    parser.add_argument("--branch", default="main")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--report", help="write the markdown table to this path")
    parser.add_argument("--title", default="Release readiness")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        self_test()
        return 0

    if not args.repo:
        parser.error("--repo is required unless --self-test is set")

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        raise SystemExit("GITHUB_TOKEN is required")

    snapshot = collect(args.repo, token, branch=args.branch)
    result = evaluate(snapshot, args.cadence_days)
    if args.json:
        print(json.dumps({"snapshot": snapshot, "result": result}, indent=2))
    else:
        print(render([result], args.title))

    if args.report:
        with open(args.report, "w", encoding="utf-8") as handle:
            handle.write(render([result], args.title) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
