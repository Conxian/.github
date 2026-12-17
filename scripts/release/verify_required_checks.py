#!/usr/bin/env python3
"""Aggregate every check run on a commit into one required status.

Branch protection can only require statuses that exist. This turns "any check
failed" into a single status, so a repository can require one name instead of
listing every job it will ever add.

When run on a pull request it waits for the other checks to finish before
deciding, otherwise it would pass before the jobs it is meant to guard.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request

API = "https://api.github.com"
SELF_NAMES = {"all-required-checks", "All required checks complete"}
PASSING = {"success", "neutral", "skipped"}


def evaluate(runs: list[dict], ignore: set[str]) -> tuple[list[str], list[str]]:
    failing: list[str] = []
    pending: list[str] = []
    for run in runs:
        name = run.get("name") or "unknown"
        if name in SELF_NAMES or name in ignore:
            continue
        if run.get("status") != "completed":
            pending.append(name)
        elif run.get("conclusion") not in PASSING:
            failing.append(f"{name} ({run.get('conclusion')})")
    return sorted(set(failing)), sorted(set(pending))


def collect(repository: str, sha: str, token: str) -> list[dict]:
    runs: list[dict] = []
    page = 1
    while True:
        request = urllib.request.Request(
            f"{API}/repos/{repository}/commits/{sha}/check-runs?per_page=100&page={page}",
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "conxian-required-checks",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                payload = json.load(response)
        except urllib.error.HTTPError as error:
            raise SystemExit(f"cannot list check runs for {sha}: HTTP {error.code}")
        batch = payload.get("check_runs", [])
        runs.extend(batch)
        if len(batch) < 100:
            return runs
        page += 1


def self_test() -> None:
    runs = [
        {"name": "build", "status": "completed", "conclusion": "success"},
        {"name": "test", "status": "completed", "conclusion": "failure"},
        {"name": "lint", "status": "in_progress", "conclusion": None},
        {"name": "all-required-checks", "status": "completed", "conclusion": "failure"},
        {"name": "optional", "status": "completed", "conclusion": "failure"},
    ]
    failing, pending = evaluate(runs, {"optional"})
    assert failing == ["test (failure)"], failing
    assert pending == ["lint"], pending

    failing, pending = evaluate(
        [
            {"name": "build", "status": "completed", "conclusion": "success"},
            {"name": "skipped-job", "status": "completed", "conclusion": "skipped"},
        ],
        set(),
    )
    assert failing == [] and pending == [], (failing, pending)
    print("required checks self-test passed")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Aggregate check runs into one required status.")
    parser.add_argument("--sha", default=os.environ.get("GITHUB_SHA", ""))
    parser.add_argument("--repository", default=os.environ.get("GITHUB_REPOSITORY", ""))
    parser.add_argument("--ignore", default="")
    parser.add_argument("--wait-minutes", type=int, default=0)
    parser.add_argument("--interval-seconds", type=int, default=30)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        self_test()
        return 0

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token or not args.sha or not args.repository:
        raise SystemExit("GITHUB_TOKEN, --sha and --repository are required")

    ignore = {name.strip() for name in args.ignore.split(",") if name.strip()}
    deadline = time.monotonic() + max(args.wait_minutes, 0) * 60

    while True:
        failing, pending = evaluate(collect(args.repository, args.sha, token), ignore)
        if failing:
            for name in failing:
                print(f"::error::check failed: {name}")
            return 1
        if not pending:
            print(f"all required checks passed for {args.sha}")
            return 0
        if time.monotonic() >= deadline:
            for name in pending:
                print(f"::error::check did not finish: {name}")
            return 1
        print(f"waiting for: {', '.join(pending)}")
        time.sleep(max(args.interval_seconds, 5))


if __name__ == "__main__":
    sys.exit(main())
