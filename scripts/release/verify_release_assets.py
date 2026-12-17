#!/usr/bin/env python3
"""Verify that a GitHub release carries exactly the assets the build produced.

`release-standard.yml` calls this twice: once against the draft, before anything
is published, and once against the published release. The second call is what
turns "the upload command exited zero" into "the release is correct".

A release is accepted when:
  * every file in the staged directory is present as an asset, with the same size;
  * no extra asset is present, except the manifest and its checksum;
  * the manifest lists every staged artifact with the digest that is on disk;
  * the release is not a draft when --published is set.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import sys
import urllib.error
import urllib.request

API = "https://api.github.com"
MANIFEST_NAME = "release-manifest.json"
CHECKSUM_NAME = "release-manifest.json.sha256"
IGNORED_EXTRA = {MANIFEST_NAME, CHECKSUM_NAME}


def sha256(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def staged_assets(dist: pathlib.Path) -> dict[str, int]:
    if not dist.is_dir():
        return {}
    return {
        str(path.relative_to(dist)): path.stat().st_size
        for path in sorted(dist.rglob("*"))
        if path.is_file()
    }


def compare(
    staged: dict[str, int],
    assets: dict[str, int],
    manifest: dict,
    published: bool,
    is_draft: bool,
) -> list[str]:
    problems: list[str] = []

    for name, size in staged.items():
        if name not in assets:
            problems.append(f"missing asset: {name}")
        elif assets[name] != size:
            problems.append(f"size mismatch for {name}: staged {size}, released {assets[name]}")

    extra = sorted(set(assets) - set(staged) - IGNORED_EXTRA)
    for name in extra:
        problems.append(f"unexpected asset: {name}")

    listed = set(manifest.get("artifacts") or [])
    for name in staged:
        if name not in listed:
            problems.append(f"manifest does not list {name}")

    if published and is_draft:
        problems.append("release is still a draft")

    return problems


def _release_request(url: str, token: str) -> urllib.request.Request:
    return urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "conxian-release-assets",
        },
    )


def fetch_release(repository: str, tag: str, token: str) -> dict:
    """Return the release for ``tag``, drafts included.

    ``GET /releases/tags/{tag}`` answers 404 for a draft, so a check that runs
    between "create the draft" and "publish the draft" could never pass. Fall
    back to the release list, which does return drafts.
    """
    try:
        with urllib.request.urlopen(
            _release_request(f"{API}/repos/{repository}/releases/tags/{tag}", token),
            timeout=30,
        ) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        if error.code != 404:
            raise

    with urllib.request.urlopen(
        _release_request(f"{API}/repos/{repository}/releases?per_page=100", token),
        timeout=30,
    ) as response:
        releases = json.load(response)

    for release in releases:
        if release.get("tag_name") == tag:
            return release
    raise SystemExit(f"no release found for {tag}")


def self_test() -> None:
    staged = {"a.crate": 10, "sbom.json": 20}
    manifest = {"artifacts": ["a.crate", "sbom.json"]}
    cases = [
        (
            "clean release",
            {"a.crate": 10, "sbom.json": 20, MANIFEST_NAME: 5, CHECKSUM_NAME: 1},
            False,
            False,
            [],
        ),
        (
            "published but still draft",
            {"a.crate": 10, "sbom.json": 20, MANIFEST_NAME: 5},
            True,
            True,
            ["release is still a draft"],
        ),
        (
            "asset missing",
            {"a.crate": 10, MANIFEST_NAME: 5},
            False,
            False,
            ["missing asset: sbom.json"],
        ),
        (
            "leaked build output",
            {"a.crate": 10, "sbom.json": 20, "index.js": 3, MANIFEST_NAME: 5},
            False,
            False,
            ["unexpected asset: index.js"],
        ),
        (
            "wrong size",
            {"a.crate": 11, "sbom.json": 20, MANIFEST_NAME: 5},
            False,
            False,
            ["size mismatch for a.crate: staged 10, released 11"],
        ),
    ]

    failures = 0
    for label, assets, published, is_draft, expected in cases:
        actual = compare(staged, assets, manifest, published, is_draft)
        if actual != expected:
            failures += 1
            print(f"FAIL: {label}: expected {expected}, got {actual}")
        else:
            print(f"ok: {label}")

    if failures:
        raise SystemExit(f"{failures} asset verification case(s) failed")
    print("release asset verification self-test passed")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify release assets against the build output.")
    parser.add_argument("--tag")
    parser.add_argument("--dist", type=pathlib.Path, default=pathlib.Path("release-dist"))
    parser.add_argument("--manifest", type=pathlib.Path, default=pathlib.Path("release-manifest.json"))
    parser.add_argument("--repository", default=os.environ.get("GITHUB_REPOSITORY", ""))
    parser.add_argument("--published", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        self_test()
        return 0

    if not args.tag:
        parser.error("--tag is required unless --self-test is set")

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        raise SystemExit("GITHUB_TOKEN is required")
    if not args.repository:
        raise SystemExit("GITHUB_REPOSITORY is required")

    staged = staged_assets(args.dist)
    if not staged:
        raise SystemExit(f"no staged artifacts in {args.dist}")

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    for name in staged:
        if manifest.get("sha256", {}).get(name) != sha256(args.dist / name):
            raise SystemExit(f"manifest digest does not match {name}")

    release = fetch_release(args.repository, args.tag, token)
    assets = {asset["name"]: int(asset["size"]) for asset in release.get("assets", [])}

    problems = compare(staged, assets, manifest, args.published, bool(release.get("draft")))
    if problems:
        for problem in problems:
            print(f"::error::{problem}")
        raise SystemExit(f"{len(problems)} release asset problem(s)")

    print(f"release {args.tag} verified: {len(staged)} artifact(s), {len(assets)} asset(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
