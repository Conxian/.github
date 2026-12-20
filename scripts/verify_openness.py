#!/usr/bin/env python3
"""Conxian openness gate.

Fails a change that violates the Openness Charter (docs/governance/OPENNESS_CHARTER_2026_12_20.md).
A violation may be waived only with an inline ``# openness-exception: <issue-url> — <reason>``
on the offending line (or the line immediately above it).

Usage:
    python3 scripts/verify_openness.py --diff origin/main HEAD
    python3 scripts/verify_openness.py --check            # scan the whole tree
    python3 scripts/verify_openness.py --paths a.py b.rs  # scan specific files
    python3 scripts/verify_openness.py --self-test

Exit codes: 0 = clean, 1 = violations, 2 = usage/error.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

EXCEPTION = re.compile(r"#\s*openness-exception:\s*(\S+)\s*[\u2014-]\s*(.+)")

# (id, name, pattern, message, public_only)
RULES = [
    (
        "R1",
        "no-kyc-on-public",
        re.compile(r"(?i)\b(require_kyc|kyc_required|allowlist|whitelist|proof_of_personhood)\b"),
        "Public path must not require KYC/allowlist/proof-of-personhood; move it to a managed path.",
        True,
    ),
    (
        "R2",
        "no-token",
        re.compile(r"(?i)\b(governance_token|airdrop|transferable_receipt|points_token)\b"),
        "No governance token, airdrop, or transferable receipt (constitution).",
        False,
    ),
    (
        "R3",
        "no-simulated-proof",
        re.compile(r"(?i)\b(simulated_proof|mock_proof|fake_verif|dummy_verif)\b"),
        "A simulated proof is a trust claim; ship a real verifier or remove the claim (#1055).",
        False,
    ),
    (
        "R4",
        "no-public-killswitch",
        re.compile(r"(?i)\b(global_kill_switch|public_kill_switch)\b"),
        "No central kill switch on the public path; scope it to private/managed.",
        True,
    ),
]

SKIP_DIRS = {".git", "node_modules", "target", "vendor", "dist", "build", ".venv", "venv"}
TEST_MARKERS = ("test", "tests", "spec", "mock", "fixtures")
PUBLIC_MARKERS = ("public_routes", "pub_routes", "public_rout", "PUBLIC_ROUTES")
CODE_EXTS = {
    ".rs", ".py", ".ts", ".tsx", ".js", ".jsx", ".go", ".java", ".kt", ".sol",
    ".toml", ".yaml", ".yml", ".json", ".sh", ".sql", ".c", ".h", ".cpp", ".rb", ".php",
}
SKIP_FILES = {"scripts/verify_openness.py"}


def is_code(path: str) -> bool:
    return Path(path).suffix.lower() in CODE_EXTS and path not in SKIP_FILES


def is_test(path: str) -> bool:
    low = path.lower()
    return any(m in low for m in TEST_MARKERS)


def is_public(path: str, text: str) -> bool:
    return "public" in path.lower() or any(m in text for m in PUBLIC_MARKERS)


def waived(text: str, prev: str) -> bool:
    return bool(EXCEPTION.search(text) or EXCEPTION.search(prev or ""))


def scan_line(path: str, lineno: int, text: str, prev: str, out: list) -> None:
    if not is_code(path):
        return
    for rid, name, pattern, message, public_only in RULES:
        if rid in ("R2", "R3") and is_test(path):
            continue
        if public_only and not is_public(path, text):
            continue
        if pattern.search(text) and not waived(text, prev):
            out.append(
                {
                    "rule": rid,
                    "name": name,
                    "path": path,
                    "line": lineno,
                    "text": text.strip(),
                    "message": message,
                }
            )


def iter_tree(root: Path):
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        try:
            data = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        rel = str(p.relative_to(root))
        prev = ""
        for i, line in enumerate(data.splitlines(), 1):
            yield rel, i, line, prev
            prev = line


def iter_diff(base: str, head: str):
    try:
        diff = subprocess.run(
            ["git", "diff", "--unified=0", f"{base}...{head}"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout
    except subprocess.CalledProcessError as exc:
        print(f"git diff failed: {exc.stderr}", file=sys.stderr)
        raise SystemExit(2)
    path = ""
    lineno = 0
    prev = ""
    for raw in diff.splitlines():
        if raw.startswith("+++ b/"):
            path = raw[6:]
            prev = ""
        elif raw.startswith("@@"):
            m = re.search(r"\+(\d+)", raw)
            lineno = int(m.group(1)) if m else 0
        elif raw.startswith("+") and not raw.startswith("+++"):
            text = raw[1:]
            yield path, lineno, text, prev
            prev = text
            lineno += 1


def run(args) -> int:
    violations: list = []
    if args.diff:
        base, head = args.diff
        for path, lineno, text, prev in iter_diff(base, head):
            scan_line(path, lineno, text, prev, violations)
    else:
        paths = args.paths or []
        if paths:
            root = Path(".")
            for name in paths:
                p = root / name
                if not p.is_file():
                    continue
                try:
                    lines = p.read_text(encoding="utf-8").splitlines()
                except (UnicodeDecodeError, OSError):
                    continue
                prev = ""
                for i, line in enumerate(lines, 1):
                    scan_line(name, i, line, prev, violations)
                    prev = line
        else:
            for path, lineno, text, prev in iter_tree(Path(".")):
                scan_line(path, lineno, text, prev, violations)

    if args.json:
        print(json.dumps({"violations": violations, "count": len(violations)}, indent=2))
    else:
        if not violations:
            print("openness gate: clean")
        for v in violations:
            print(f"{v['path']}:{v['line']}: {v['rule']} {v['name']}: {v['message']}")
            print(f"    {v['text']}")
        if violations:
            print(f"\nopenness gate: {len(violations)} violation(s). See OPENNESS_CHARTER_2026_12_20.md.")
    return 1 if violations else 0


def self_test() -> int:
    cases = [
        ("src/public_routes.rs", 'require_kyc(user)?;', 1),
        ("src/public_routes.rs", 'let x = 1;', 0),
        ("src/private/billing.rs", 'require_kyc(user)?;', 0),
        ("src/lib.rs", 'let governance_token = 1;', 1),
        ("tests/x.rs", 'let governance_token = 1;', 0),
        ("src/lib.rs", 'let simulated_proof = 1;', 1),
        ("src/public_routes.rs", 'global_kill_switch();', 1),
        ("src/public_routes.rs", '# openness-exception: https://github.com/Conxian/x/issues/1 — reason', 0),
    ]
    failures = 0
    for path, text, expected in cases:
        out: list = []
        scan_line(path, 1, text, "", out)
        got = len(out)
        if got != expected:
            failures += 1
            print(f"FAIL {path!r} {text!r}: expected {expected}, got {got}")
    print("self-test:", "ok" if failures == 0 else f"{failures} failure(s)")
    return 0 if failures == 0 else 1


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Conxian openness gate")
    parser.add_argument("--diff", nargs=2, metavar=("BASE", "HEAD"))
    parser.add_argument("--paths", nargs="*")
    parser.add_argument("--check", action="store_true", help="scan the whole tree (default)")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
