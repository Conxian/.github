#!/usr/bin/env python3
"""Verify that relative links in `docs/` resolve to files in this repository.

The documentation set is large and mostly unique evidence, and it is edited often. Renaming
or moving a record leaves every link that pointed at it dangling, and nothing noticed: 74 of
1,004 relative links in `docs/` pointed at files that no longer exist when this gate was
added.

This checks links *within the repository* only. It makes no network calls, so it is
deterministic and costs seconds -- external URL liveness is a different problem with a
different failure mode (rate limits, transient 5xx) and is not attempted here.

Three things are deliberately not failures:

- absolute URLs, `mailto:` and pure anchors;
- links into a declared submodule, because a plain checkout does not contain one (read from
  `.gitmodules`, not hard-coded);
- links recorded in `ops/doc-link-exceptions.json`.

The exceptions file is a **debt ledger, not a silencer**: every entry carries a reason and a
tracking issue, and an unlisted broken link fails the gate. That is the same pattern
`verify_deployment_manifests.py` uses for missing manifests.

Usage:
    python3 scripts/verify_doc_links.py            # verify (CI)
    python3 scripts/verify_doc_links.py --report   # list every broken link, always exit 0
    python3 scripts/verify_doc_links.py --json

Exit codes: 0 every broken link is recorded, 1 an unlisted broken link, 2 cannot run.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

# This copy runs inside the *caller's* workspace, so the repository root is the working
# directory -- not the directory the script happens to live in.
REPO_ROOT = Path.cwd()
DOCS_DIR = REPO_ROOT / "docs"
EXCEPTIONS = REPO_ROOT / "ops" / "doc-link-exceptions.json"
GITMODULES = REPO_ROOT / ".gitmodules"

LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
SKIP_PREFIXES = ("http://", "https://", "mailto:", "tel:", "#")


def submodule_paths() -> set[str]:
    """Top-level directories that are gitlinks. A plain checkout does not have their files."""
    if not GITMODULES.exists():
        return set()
    out = subprocess.run(
        ["git", "config", "-f", str(GITMODULES), "--get-regexp", r"^submodule\..*\.path$"],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
    )
    if out.returncode != 0:
        return set()
    paths = set()
    for line in out.stdout.splitlines():
        parts = line.split()
        if len(parts) == 2:
            paths.add(parts[1].rstrip("/"))
    return paths


def iter_links(path: Path):
    """Yield (target, raw) for every relative link in a markdown file."""
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return
    for match in LINK_RE.finditer(text):
        raw = match.group(1).strip()
        if not raw or raw.startswith(SKIP_PREFIXES):
            continue
        target = raw.split("#", 1)[0].strip()
        if target:
            yield target, raw


def classify(path: Path, target: str, subs: set[str], root: Path) -> str:
    """'ok', 'submodule' or 'broken' for one link target."""
    resolved = Path(os.path.normpath(path.parent / target))
    if resolved.exists():
        return "ok"
    try:
        rel = resolved.relative_to(root)
    except ValueError:
        return "broken"
    if rel.parts and rel.parts[0] in subs:
        return "submodule"
    return "broken"


def load_exceptions(path: Path) -> dict:
    if not path.exists():
        return {}
    doc = json.loads(path.read_text(encoding="utf-8"))
    return {e["link"]: e for e in doc.get("exceptions", []) if isinstance(e, dict) and "link" in e}


def link_key(doc: Path, target: str, root: Path) -> str:
    """Stable identifier for one broken link, relative to the repository root."""
    try:
        where = doc.relative_to(root).as_posix()
    except ValueError:
        where = doc.as_posix()
    return f"{where} -> {target}"


def scan(docs: Path, subs: set[str], root: Path | None = None) -> list[dict]:
    root = root or docs.parent
    broken = []
    for doc in sorted(docs.rglob("*.md")):
        for target, raw in iter_links(doc):
            if classify(doc, target, subs, root) == "broken":
                broken.append(
                    {"link": link_key(doc, target, root), "doc": doc.as_posix(), "target": target, "raw": raw}
                )
    return broken


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--docs", type=Path, default=DOCS_DIR)
    ap.add_argument("--exceptions", type=Path, default=EXCEPTIONS)
    ap.add_argument("--report", action="store_true", help="list every broken link and exit 0")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    if not args.docs.is_dir():
        print(f"error: {args.docs} is not a directory", file=sys.stderr)
        return 2

    subs = submodule_paths()
    broken = scan(args.docs, subs, args.docs.parent)
    exceptions = load_exceptions(args.exceptions)

    unlisted = [b for b in broken if b["link"] not in exceptions]
    stale = [k for k in exceptions if k not in {b["link"] for b in broken}]

    if args.json:
        print(json.dumps({"broken": broken, "unlisted": unlisted, "stale_exceptions": stale}, indent=2))
        return 0 if args.report or not unlisted else 1

    if args.report:
        print(f"doc-links: {len(broken)} broken relative link(s)")
        for b in broken:
            print(f"  {b['link']}")
        return 0

    print(f"doc-links: {len(broken)} broken, {len(broken) - len(unlisted)} recorded, {len(unlisted)} unlisted")
    for b in unlisted:
        print(f"  FAIL {b['link']}", file=sys.stderr)
    for key in stale:
        print(f"  STALE exception (link now resolves, remove it): {key}", file=sys.stderr)

    if unlisted:
        return 1
    print("doc-links: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
