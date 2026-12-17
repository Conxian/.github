#!/usr/bin/env python3
"""Fail when the workspace dependency graph drifts from the approved baseline.

The default is the newest version that resolves all open issues, not the newest
published version. A package may have more than one version only when a
downstream crate forces it; every duplicate in the baseline names a default,
an owner, and a removal condition.

Scope:
- All packages: a new duplicate package or a new version of an existing
  duplicate fails the check.
- Crypto packages: exact versions are pinned because signing correctness and
  the SDK boundary depend on them.
"""

from __future__ import annotations

import json
import re
import sys
import tomllib
from pathlib import Path

BASELINE_PATH = Path("scripts/dependency_alignment_baseline.json")
LOCK_PATH = Path("Cargo.lock")

# Exact defaults/boundaries for the signing and key-handling packages.
CRYPTO_ALLOWED: dict[str, set[str]] = {
    "secp256k1": {"0.29.100", "0.30.0", "0.31.1", "0.33.1"},
    "musig2": {"0.4.1"},
}
# Not every Rust repo consumes every signing package.
OPTIONAL_CRYPTO = {"musig2"}

# Packages this organisation publishes. Their version moves on every release, so
# pinning it here failed every release PR of the package itself. What still has
# to hold is that a consumer resolves exactly one of them.
FIRST_PARTY_PACKAGES = frozenset({"lib-conxian-core", "conxius-enclave-sdk"})
BITCOIN_PREFIX = "0.32."

GENERIC_REASON = "transitive duplicate; parent crates pin different majors"
GENERIC_REMOVAL = "remove when parent crates converge on the default"
CRYPTO_REASON = "crypto boundary; a parent crate pins this major"
CRYPTO_REMOVAL = "remove when the parent upgrades to the default"


def version_key(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in re.findall(r"\d+", version)) or (0,)


def package_versions(lock: dict) -> dict[str, list[str]]:
    versions: dict[str, set[str]] = {}
    for package in lock.get("package", []):
        versions.setdefault(package["name"], set()).add(package["version"])
    return {name: sorted(values, key=version_key) for name, values in versions.items()}


def duplicates(lock: dict) -> dict[str, list[str]]:
    return {name: versions for name, versions in package_versions(lock).items() if len(versions) > 1}


def load_baseline(path: Path = BASELINE_PATH) -> dict:
    if not path.exists():
        raise SystemExit(
            f"{path} is missing; run scripts/verify_dependency_alignment.py --write-baseline"
        )
    return json.loads(path.read_text())


def check(lock: dict, baseline: dict) -> list[str]:
    errors: list[str] = []
    current = duplicates(lock)
    known = baseline.get("packages", {})

    for name, versions in current.items():
        if name not in known:
            errors.append(
                f"{name}: new duplicate {versions}; add it to {BASELINE_PATH} with a "
                "default, owner, and removal condition"
            )
            continue
        allowed = set(known[name].get("allowed", []))
        unexpected = [version for version in versions if version not in allowed]
        if unexpected:
            errors.append(
                f"{name}: new version(s) {unexpected}; baseline allows {sorted(allowed)}. "
                "Update the baseline only with a removal condition."
            )
        default = known[name].get("default")
        if default and default not in versions:
            errors.append(f"{name}: recorded default {default} is missing from Cargo.lock")

    extra_crypto = baseline.get("crypto_allow", {})
    for name, global_allowed in CRYPTO_ALLOWED.items():
        found = package_versions(lock).get(name, [])
        if not found:
            if name in OPTIONAL_CRYPTO:
                continue
            errors.append(f"{name}: not found in Cargo.lock")
            continue
        allowed = set(global_allowed) | set(extra_crypto.get(name, []))
        unexpected = [version for version in found if version not in allowed]
        if unexpected:
            errors.append(
                f"{name}: unexpected {unexpected}; the signing boundary allows {sorted(allowed)}"
            )

    for name in sorted(FIRST_PARTY_PACKAGES):
        found = package_versions(lock).get(name, [])
        if len(found) < 2:
            continue
        declared = set(extra_crypto.get(name, []))
        undeclared = [version for version in found if version not in declared]
        if len(undeclared) != 1:
            errors.append(
                f"{name}: {found} resolve at the same time; keep one version, or "
                f"record the extra ones in crypto_allow (declared: {sorted(declared)})"
            )

    bitcoin = package_versions(lock).get("bitcoin", [])
    if not bitcoin:
        errors.append("bitcoin: not found in Cargo.lock")
    for version in bitcoin:
        if not version.startswith(BITCOIN_PREFIX):
            errors.append(
                f"bitcoin: {version} is outside the stable {BITCOIN_PREFIX}x line; "
                "0.33 is beta-only upstream"
            )

    return errors


def write_baseline(lock: dict, path: Path = BASELINE_PATH) -> None:
    existing = json.loads(path.read_text()) if path.exists() else {"packages": {}}
    known = existing.get("packages", {})
    packages = {}
    for name, versions in duplicates(lock).items():
        previous = known.get(name, {})
        packages[name] = {
            "allowed": versions,
            "default": previous.get("default", versions[-1]),
            "reason": previous.get("reason", GENERIC_REASON),
            "removal": previous.get("removal", GENERIC_REMOVAL),
        }
    path.write_text(json.dumps({"packages": packages}, indent=2, sort_keys=True) + "\n")
    print(f"wrote {len(packages)} duplicate packages to {path}")


def self_test() -> int:
    baseline = {
        "packages": {
            "syn": {"allowed": ["1.0.109", "2.0.119"], "default": "2.0.119"},
            "secp256k1": {
                "allowed": ["0.29.100", "0.30.0", "0.31.1", "0.33.1"],
                "default": "0.33.1",
            },
        }
    }
    good = {
        "package": [
            {"name": "syn", "version": "1.0.109"},
            {"name": "syn", "version": "2.0.119"},
            {"name": "secp256k1", "version": "0.29.100"},
            {"name": "secp256k1", "version": "0.30.0"},
            {"name": "secp256k1", "version": "0.31.1"},
            {"name": "secp256k1", "version": "0.33.1"},
            {"name": "bitcoin", "version": "0.32.102"},
            {"name": "musig2", "version": "0.4.1"},
            {"name": "conxius-enclave-sdk", "version": "2.1.0"},
            {"name": "lib-conxian-core", "version": "0.3.3"},
        ]
    }
    assert not check(good, baseline), check(good, baseline)

    nexus_like = {
        "package": [
            {"name": "secp256k1", "version": "0.29.100"},
            {"name": "secp256k1", "version": "0.30.0"},
            {"name": "secp256k1", "version": "0.33.1"},
            {"name": "bitcoin", "version": "0.32.102"},
        ]
    }
    assert not check(nexus_like, baseline), check(nexus_like, baseline)

    new_duplicate = {"package": good["package"] + [{"name": "foo", "version": "1.0.0"}, {"name": "foo", "version": "2.0.0"}]}
    assert check(new_duplicate, baseline), "expected a new duplicate to fail"

    new_syn = {"package": [{"name": "syn", "version": "1.0.109"}, {"name": "syn", "version": "3.0.0"}]}
    assert check(new_syn, baseline), "expected a new version to fail"

    bad_crypto = {
        "package": [
            {"name": "secp256k1", "version": "0.34.0"},
            {"name": "bitcoin", "version": "0.32.102"},
        ]
    }
    assert check(bad_crypto, baseline), "expected crypto drift to fail"

    allowed_crypto = dict(baseline)
    allowed_crypto["crypto_allow"] = {"secp256k1": ["0.34.0"]}
    assert not check(bad_crypto, allowed_crypto), "expected a recorded exception to pass"

    old_sdk = {
        "package": [
            {"name": "secp256k1", "version": "0.33.1"},
            {"name": "bitcoin", "version": "0.32.102"},
            {"name": "conxius-enclave-sdk", "version": "2.0.17"},
        ]
    }
    assert not check(old_sdk, baseline), "a single first-party version must pass"

    split_sdk = {
        "package": [
            {"name": "secp256k1", "version": "0.33.1"},
            {"name": "bitcoin", "version": "0.32.102"},
            {"name": "conxius-enclave-sdk", "version": "2.1.0"},
            {"name": "conxius-enclave-sdk", "version": "2.2.0"},
        ]
    }
    assert check(split_sdk, baseline), "expected an undeclared first-party split to fail"

    declared_split = dict(baseline)
    declared_split["packages"] = dict(baseline["packages"])
    declared_split["packages"]["conxius-enclave-sdk"] = {
        "allowed": ["2.1.0", "2.2.0"],
        "default": "2.2.0",
    }
    declared_split["crypto_allow"] = {"conxius-enclave-sdk": ["2.1.0"]}
    assert not check(split_sdk, declared_split), "expected a declared split to pass"

    bad_bitcoin = {"package": [{"name": "bitcoin", "version": "0.33.0-beta"}]}
    assert check(bad_bitcoin, baseline), "expected beta bitcoin to fail"

    print("self-test passed")
    return 0


def _arg(name: str, default: Path) -> Path:
    if name in sys.argv:
        return Path(sys.argv[sys.argv.index(name) + 1])
    return default


def main() -> int:
    if "--self-test" in sys.argv:
        return self_test()

    lock_path = _arg("--lockfile", LOCK_PATH)
    baseline_path = _arg("--baseline", BASELINE_PATH)

    if not lock_path.exists():
        print(f"{lock_path} not found; run from the repository root", file=sys.stderr)
        return 1
    with lock_path.open("rb") as handle:
        lock = tomllib.load(handle)

    if "--write-baseline" in sys.argv:
        write_baseline(lock, baseline_path)
        return 0

    baseline = load_baseline(baseline_path)
    errors = check(lock, baseline)
    current = duplicates(lock)
    known = baseline.get("packages", {})

    print(f"duplicate packages: {len(current)} (baseline: {len(known)})")
    for name, versions in sorted(current.items()):
        default = known.get(name, {}).get("default", "?")
        print(f"  {name:24} {', '.join(versions):42} default {default}")
    for name in sorted(set(known) - set(current)):
        print(f"  info: {name} is no longer duplicated")

    if errors:
        print("\nDependency alignment failed:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1

    print("\nDependency alignment OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
