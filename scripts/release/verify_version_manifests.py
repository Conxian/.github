#!/usr/bin/env python3
"""Verify every supplied release manifest declares the release version."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


def strip_v(value: str) -> str:
    return value[1:] if value.startswith("v") else value


def read_package(path: Path) -> str | None:
    try:
        return json.loads(path.read_text(encoding="utf-8")).get("version")
    except Exception:
        return None


def read_pyproject(path: Path) -> str | None:
    match = re.search(r'^version\s*=\s*"([^"]+)"', path.read_text(encoding="utf-8"), re.MULTILINE)
    return match.group(1) if match else None


def read_cargo(path: Path) -> str | None:
    text = path.read_text(encoding="utf-8")
    for section in ("[package]", "[workspace.package]"):
        block = re.search(
            rf"^{re.escape(section)}\s*$(.*?)(?=^\[|\Z)",
            text,
            re.MULTILINE | re.DOTALL,
        )
        if block:
            match = re.search(r'^version\s*=\s*"([^"]+)"', block.group(1), re.MULTILINE)
            if match:
                return match.group(1)
    match = re.search(r'^version\s*=\s*"([^"]+)"', text, re.MULTILINE)
    return match.group(1) if match else None


def read_readme(path: Path) -> str | None:
    match = re.search(
        r"Synchronized platform baseline:\s*`v([^`]+)`",
        path.read_text(encoding="utf-8"),
    )
    return match.group(1) if match else None


def read_changelog(path: Path) -> str | None:
    for line in path.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^##\s*\[([^\]]+)\]", line.strip())
        if not match:
            continue
        value = match.group(1).strip()
        if value[:1].lower() == "v":
            value = value[1:]
        if re.fullmatch(r"\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?", value):
            return value
    return None


def read_gradle(path: Path) -> str | None:
    match = re.search(r'versionName\s+["\']([^"\']+)["\']', path.read_text(encoding="utf-8"))
    return match.group(1) if match else None


def version_from(path: Path) -> str | None:
    name = path.name
    if name == "package.json":
        return read_package(path)
    if name == "pyproject.toml":
        return read_pyproject(path)
    if name == "Cargo.toml":
        return read_cargo(path)
    if name == "README.md":
        return read_readme(path)
    if name == "CHANGELOG.md":
        return read_changelog(path)
    if name.startswith("build.gradle"):
        return read_gradle(path)
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True)
    parser.add_argument("--manifests", default="")
    args = parser.parse_args()

    expected = strip_v(args.version)
    failures: list[str] = []
    checked = 0
    for raw in args.manifests.split():
        path = Path(raw)
        checked += 1
        if not path.is_file():
            failures.append(f"{raw}: missing")
            continue
        actual = version_from(path)
        if actual is None:
            failures.append(f"{raw}: no release version found")
        elif actual != expected:
            failures.append(f"{raw}: {actual} != {expected}")

    if failures:
        for failure in failures:
            print(f"::error::{failure}")
        return 1
    print(f"release manifests synchronized at {expected} ({checked} checked)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
