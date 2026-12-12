#!/usr/bin/env python3
"""Generate a release manifest with SHA-256 digests for release assets."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--dist", default="dist")
    parser.add_argument("--output", default="release-manifest.json")
    parser.add_argument("--repository", default=os.environ.get("GITHUB_REPOSITORY", ""))
    parser.add_argument("--commit", default=os.environ.get("GITHUB_SHA", ""))
    parser.add_argument("--run-id", default=os.environ.get("GITHUB_RUN_ID", ""))
    args = parser.parse_args()

    dist = Path(args.dist)
    files = sorted(path for path in dist.rglob("*") if path.is_file()) if dist.is_dir() else []
    hashes = {str(path.relative_to(dist)): sha256(path) for path in files}
    manifest = {
        "schema": "conxian.release-manifest.v1",
        "tag": args.tag,
        "version": args.version,
        "repository": args.repository,
        "commit": args.commit,
        "run_id": args.run_id,
        "artifacts": sorted(hashes),
        "sha256": hashes,
    }

    output = Path(args.output)
    output.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    Path(f"{output}.sha256").write_text(f"{sha256(output)}  {output.name}\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
