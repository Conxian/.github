#!/usr/bin/env python3
"""Render the weekly release train report from readiness snapshots."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "actions" / "release-readiness"))

from release_readiness import VERDICT_ORDER, render  # noqa: E402

VERDICT_TEXT = {
    "blocked": "Something is red. Fix it or the repository sits out this train.",
    "ready": "A green release pull request is waiting to be merged.",
    "due": "Past cadence. release-please opens a pull request when a feat, fix or perf commit landed since the last tag; if none did, there is nothing to bump.",
    "waiting": "A release pull request exists but is not green or not ready.",
    "idle": "Past cadence but nothing to ship. No action.",
    "ok": "Inside cadence. No action.",
}


def load_results(directory: pathlib.Path) -> list[dict]:
    results = []
    for path in sorted(directory.glob("*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        if "result" in payload:
            results.append(payload["result"])
    return results


def render_report(
    results: list[dict],
    train: dict,
    generated_at: dt.datetime,
    dispatch_enabled: bool,
) -> str:
    tracks = train.get("tracks", {})
    by_repo = {entry["repo"]: entry for entry in train.get("repositories", [])}

    lines = [
        "<!-- release-conductor -->",
        "# Release train",
        "",
        f"Generated {generated_at.strftime('%Y-%m-%d %H:%M UTC')}. "
        "Schedule: [`docs/release-schedule.md`](docs/release-schedule.md). "
        "This issue is rewritten on every run; subscribe instead of commenting.",
        "",
    ]
    lines.append(render(results, "Can the train leave?"))
    lines.append("")

    actionable = [row for row in results if row["verdict"] in ("blocked", "ready", "due")]
    actionable.sort(key=lambda row: (VERDICT_ORDER.get(row["verdict"], 9), row["repo"]))

    lines += ["## What needs a human", ""]
    if not actionable:
        lines.append("Nothing. Every repository is inside cadence and green.")
    else:
        for row in actionable:
            entry = by_repo.get(row["repo"], {})
            track = tracks.get(entry.get("track", ""), {})
            lines.append(
                f"- **{row['repo']}** ({entry.get('track', 'unassigned')}, "
                f"{track.get('version_scheme', 'semver')}): "
                + "; ".join(row["actions"] or row["reasons"])
            )
    lines.append("")

    if not dispatch_enabled:
        lines += [
            "> Cross-repository actions are disabled because `ORG_AUTOMATION_TOKEN` is not set.",
            "> The report is read-only until that secret exists.",
            "",
        ]

    lines += ["## Verdict key", ""]
    for verdict in sorted(VERDICT_ORDER, key=lambda name: VERDICT_ORDER[name]):
        lines.append(f"- **{verdict}** — {VERDICT_TEXT[verdict]}")
    lines += [
        "",
        "## Automation boundary",
        "",
        "The conductor reports, nudges and dispatches release-please. It does not approve the",
        "`release` environment and does not merge pull requests; both stay with the owner. See",
        "`docs/release-schedule.md` §4.",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render the release train report.")
    parser.add_argument("--results", required=True, type=pathlib.Path)
    parser.add_argument("--train", required=True, type=pathlib.Path)
    parser.add_argument("--out", required=True, type=pathlib.Path)
    parser.add_argument("--dispatch-enabled", action="store_true")
    args = parser.parse_args(argv)

    train = json.loads(args.train.read_text(encoding="utf-8"))
    results = load_results(args.results)
    if not results:
        raise SystemExit(f"no readiness results in {args.results}")

    report = render_report(results, train, dt.datetime.now(dt.timezone.utc), args.dispatch_enabled)
    args.out.write_text(report + "\n", encoding="utf-8")
    print(f"wrote {args.out} ({len(results)} repositories)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
