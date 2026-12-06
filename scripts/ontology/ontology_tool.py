#!/usr/bin/env python3
"""Conxian ontology tool.

One checked model of the estate, plus the checks that stop it drifting.

The ontology (`ontology/conxian_ontology.json`) is *not* a second schema. Every enum
in it is BOUND to the code that defines it, and `check-code` fails when the two
disagree. That is the whole point: the previous failure mode was hand-maintained
facts going stale, so nothing here may be hand-typed without a check.

Commands
    check-code          enum values in the ontology vs the enums in the source repos
    check-inventories   inventory files vs the classes declared here
    check-relationships every relationship endpoint names a declared class
    emit                write JSON-LD, JSON Schema and the compact agent map
    check-all           all of the above checks

Usage
    python3 scripts/ontology/ontology_tool.py check-code --checkouts /path/to/dir
    python3 scripts/ontology/ontology_tool.py check-inventories --registry FILE --capability-evidence FILE
    python3 scripts/ontology/ontology_tool.py emit --out-dir ontology/generated

`--checkouts` is a directory containing one sub-directory per repository name, e.g.
    /tmp/checkouts/lib-conxian-core/src/fee.rs
    /tmp/checkouts/conxius-enclave-sdk/src/protocol/bridges/mod.rs
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ONTOLOGY_PATH = Path(__file__).resolve().parents[2] / "ontology" / "conxian_ontology.json"


class OntologyError(Exception):
    """Raised for malformed ontology input; not a check failure."""


# ── loading ──────────────────────────────────────────────────────────────────


def load_ontology(path: Path = ONTOLOGY_PATH) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise OntologyError(f"ontology not found at {path}") from exc
    except json.JSONDecodeError as exc:
        raise OntologyError(f"ontology is not valid JSON: {exc}") from exc

    for field in ("ontologyVersion", "enums", "classes", "relationships"):
        if field not in data:
            raise OntologyError(f"ontology missing required field: {field}")
    return data


# ── rust enum extraction ─────────────────────────────────────────────────────

_ENUM_START = re.compile(r"^\s*pub\s+enum\s+(?P<symbol>[A-Za-z0-9_]+)")
_IDENT = re.compile(r"^\s*(?P<name>[A-Za-z_][A-Za-z0-9_]*)")
_BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.S)
_ATTRIBUTE = re.compile(r"#!?\[[^\]]*\]", re.S)


def _strip_comments_and_attributes(body: str) -> str:
    body = _BLOCK_COMMENT.sub("", body)
    body = _ATTRIBUTE.sub("", body)
    kept = []
    for line in body.splitlines():
        if line.strip().startswith("//"):
            continue
        kept.append(line.split("//", 1)[0])
    return "\n".join(kept)


def _extract_brace_body(text: str) -> str | None:
    """Return the text between the first '{' and its matching '}'."""
    start = text.find("{")
    if start == -1:
        return None
    depth = 0
    for index in range(start, len(text)):
        char = text[index]
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return text[start + 1 : index]
    return None


def _split_top_level(body: str) -> list[str]:
    """Split on commas that are not nested inside (), {}, [] or <>."""
    parts, current, depth = [], [], 0
    for char in body:
        if char in "({[<":
            depth += 1
        elif char in ")}]>":
            depth -= 1
        if char == "," and depth == 0:
            parts.append("".join(current))
            current = []
        else:
            current.append(char)
    if "".join(current).strip():
        parts.append("".join(current))
    return parts


def parse_rust_enum(source: str, symbol: str) -> list[str] | None:
    """Return the variant names of `pub enum <symbol>`, or None if absent.

    Handles doc comments, attributes, discriminants, tuple/struct payloads, nested
    braces, and single-line enums. It is a drift detector, not a Rust parser.
    """
    lines = source.splitlines()
    start = None
    for index, line in enumerate(lines):
        match = _ENUM_START.match(line)
        if match and match.group("symbol") == symbol:
            start = index
            break
    if start is None:
        return None

    body = _extract_brace_body("\n".join(lines[start:]))
    if body is None:
        return []

    variants: list[str] = []
    for part in _split_top_level(_strip_comments_and_attributes(body)):
        match = _IDENT.match(part.strip())
        if match:
            variants.append(match.group("name"))
    return variants


def check_code(
    ontology: dict[str, Any], checkouts: Path, only: str | None = None
) -> list[str]:
    """Compare every bound enum's declared values against the real source.

    `only` restricts the check to enums bound to a single repository, so a product
    repo can gate its own PRs without checking out every other bound repo.
    """
    errors: list[str] = []
    checked = 0
    for name, spec in ontology["enums"].items():
        binding = spec.get("binding")
        if not binding:
            errors.append(f"{name}: no code binding declared")
            continue
        if only and binding.get("repo") != only:
            continue
        checked += 1

        path = checkouts / binding["repo"] / binding["path"]
        if not path.exists():
            errors.append(f"{name}: bound file missing: {path}")
            continue

        found = parse_rust_enum(path.read_text(encoding="utf-8"), binding["symbol"])
        if found is None:
            errors.append(f"{name}: symbol {binding['symbol']} not found in {path}")
            continue

        declared = list(spec["values"])
        if found != declared:
            missing = [v for v in found if v not in declared]
            stale = [v for v in declared if v not in found]
            detail = []
            if missing:
                detail.append(f"in code but not ontology: {missing}")
            if stale:
                detail.append(f"in ontology but not code: {stale}")
            errors.append(
                f"{name}: drift vs {binding['repo']}/{binding['path']} — "
                + "; ".join(detail or [f"order differs: code={found} ontology={declared}"])
            )
    if only and checked == 0:
        errors.append(f"--only {only!r} matched no bound enum; the filter is wrong, not the code")
    return errors


def check_enum_mappings(ontology: dict[str, Any]) -> list[str]:
    """A declared enum mapping must reference real enums and real values."""
    errors: list[str] = []
    enums = ontology["enums"]
    for name, spec in enums.items():
        mapping = spec.get("mapsTo")
        if not mapping:
            continue
        target = mapping.get("enum")
        if target not in enums:
            errors.append(f"{name}: mapsTo unknown enum {target!r}")
            continue
        for pair in mapping.get("pairs", []):
            if len(pair) != 2:
                errors.append(f"{name}: malformed mapping pair {pair!r}")
                continue
            left, right = pair
            if left not in spec["values"]:
                errors.append(f"{name}: mapping source {left!r} is not one of its values")
            if right not in enums[target]["values"]:
                errors.append(f"{name}: mapping target {right!r} is not a value of {target}")
    return errors


# ── inventory checks ─────────────────────────────────────────────────────────


def _check_instance(
    ontology: dict[str, Any], class_name: str, item: dict[str, Any], where: str
) -> list[str]:
    spec = ontology["classes"][class_name]
    errors: list[str] = []

    for field in spec.get("required", []):
        if field not in item:
            errors.append(f"{where}: missing required property {field!r} for {class_name}")

    for field, rules in spec.get("properties", {}).items():
        if field not in item:
            continue
        value = item[field]
        if "enum" in rules and value not in rules["enum"]:
            errors.append(
                f"{where}: {field}={value!r} is not in the closed set {rules['enum']}"
            )
        if rules.get("type") == "boolean" and not isinstance(value, bool):
            errors.append(f"{where}: {field} must be boolean, got {type(value).__name__}")
        if rules.get("type") == "integer" and not isinstance(value, int):
            errors.append(f"{where}: {field} must be integer, got {type(value).__name__}")
        if rules.get("type") == "array" and not isinstance(value, list):
            errors.append(f"{where}: {field} must be array, got {type(value).__name__}")
    return errors


def check_registry(ontology: dict[str, Any], path: Path) -> list[str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    repos = data.get("repositories")
    if not isinstance(repos, list):
        return [f"{path.name}: 'repositories' must be a list"]

    errors: list[str] = []
    seen: set[str] = set()
    for index, repo in enumerate(repos):
        where = f"{path.name}:repositories[{index}]"
        errors.extend(_check_instance(ontology, "Repository", repo, where))
        name = repo.get("name")
        if name in seen:
            errors.append(f"{where}: duplicate repository name {name!r}")
        elif name:
            seen.add(name)
    return errors


def check_capability_evidence(ontology: dict[str, Any], path: Path) -> list[str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    caps = data.get("capabilities")
    if not isinstance(caps, list):
        return [f"{path.name}: 'capabilities' must be a list"]

    errors: list[str] = []
    seen: set[str] = set()
    for index, cap in enumerate(caps):
        where = f"{path.name}:capabilities[{index}]"
        errors.extend(_check_instance(ontology, "Capability", cap, where))
        cap_id = cap.get("id")
        if cap_id in seen:
            errors.append(f"{where}: duplicate capability id {cap_id!r}")
        elif cap_id:
            seen.add(cap_id)
    return errors


def check_relationships(ontology: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    classes = ontology["classes"]
    for rel in ontology["relationships"]:
        for end in ("from", "to"):
            target = rel.get(end)
            if target not in classes:
                errors.append(f"relationship {rel}: {end}={target!r} is not a declared class")
    return errors


# ── emission ─────────────────────────────────────────────────────────────────


def emit(ontology: dict[str, Any], out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []

    jsonld = {
        "@context": {
            "@vocab": "https://conxian.org/ontology#",
            "owl": "http://www.w3.org/2002/07/owl#",
            "rdfs": "http://www.w3.org/2000/01/rdf-schema#",
        },
        "@id": "https://conxian.org/ontology",
        "@type": "owl:Ontology",
        "version": ontology["ontologyVersion"],
        "comment": ontology["description"],
        "authority": ontology["authority"],
        "classes": {
            name: {
                "@type": "owl:Class",
                "comment": spec["description"],
                "identity": spec["identity"],
                "required": spec["required"],
                "properties": spec["properties"],
            }
            for name, spec in ontology["classes"].items()
        },
        "enums": {
            name: {
                "@type": "rdfs:Datatype",
                "comment": spec["description"],
                "values": spec["values"],
                "binding": spec["binding"],
            }
            for name, spec in ontology["enums"].items()
        },
        "relationships": [
            {"subject": r["from"], "predicate": r["verb"], "object": r["to"], "cardinality": r["cardinality"]}
            for r in ontology["relationships"]
        ],
    }
    path = out_dir / "conxian_ontology.jsonld"
    path.write_text(json.dumps(jsonld, indent=2) + "\n", encoding="utf-8")
    written.append(path)

    for name, spec in ontology["classes"].items():
        schema = {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "$id": f"https://conxian.org/schema/{name}.schema.json",
            "title": name,
            "description": spec["description"],
            "type": "object",
            "additionalProperties": False,
            "required": spec["required"],
            "properties": {
                field: {k: v for k, v in rules.items() if k in ("type", "enum")}
                for field, rules in spec["properties"].items()
            },
        }
        path = out_dir / f"{name}.schema.json"
        path.write_text(json.dumps(schema, indent=2) + "\n", encoding="utf-8")
        written.append(path)

    written.append(_emit_agent_map(ontology, out_dir))
    return written


def _emit_agent_map(ontology: dict[str, Any], out_dir: Path) -> Path:
    lines = [
        "# Conxian agent map (generated)",
        "",
        f"Generated from `ontology/conxian_ontology.json` v{ontology['ontologyVersion']}.",
        "Do not edit by hand — run `ontology_tool.py emit`.",
        "",
        "## Canon",
        "",
        f"- {ontology['authority']['canon']}",
        f"- {ontology['authority']['rule']}",
        "",
        "## Closed vocabularies",
        "",
    ]
    for name, spec in ontology["enums"].items():
        binding = spec["binding"]
        lines.append(
            f"- **{name}** ({len(spec['values'])}): {', '.join(spec['values'])}"
            f"  \n  defined in `{binding['repo']}/{binding['path']}` as `{binding['symbol']}`"
        )
    lines += ["", "## Classes", ""]
    for name, spec in ontology["classes"].items():
        lines.append(f"- **{name}** — {spec['description']}")
        lines.append(f"  required: {', '.join(spec['required'])}")
    lines += ["", "## Relationships", ""]
    for rel in ontology["relationships"]:
        lines.append(
            f"- `{rel['from']}` —{rel['verb']}→ `{rel['to']}` ({rel['cardinality']})"
        )
    lines.append("")

    path = out_dir / "AGENT_MAP.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


# ── cli ──────────────────────────────────────────────────────────────────────


def _report(errors: list[str], ok_message: str) -> int:
    if errors:
        for error in errors:
            print(f"FAIL {error}", file=sys.stderr)
        print(f"\n{len(errors)} problem(s) found.", file=sys.stderr)
        return 1
    print(ok_message)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Conxian ontology tool")
    parser.add_argument("--ontology", type=Path, default=ONTOLOGY_PATH)
    sub = parser.add_subparsers(dest="command", required=True)

    code = sub.add_parser("check-code", help="ontology enums vs source enums")
    code.add_argument("--checkouts", type=Path, required=True)
    code.add_argument("--only", help="restrict to enums bound to this repository")

    inv = sub.add_parser("check-inventories", help="inventory files vs ontology classes")
    inv.add_argument("--registry", type=Path)
    inv.add_argument("--capability-evidence", type=Path)

    emit_cmd = sub.add_parser("emit", help="write JSON-LD, JSON Schema and the agent map")
    emit_cmd.add_argument("--out-dir", type=Path, required=True)

    all_cmd = sub.add_parser("check-all", help="run every check")
    all_cmd.add_argument("--checkouts", type=Path)
    all_cmd.add_argument("--only", help="restrict the code check to this repository")
    all_cmd.add_argument("--registry", type=Path)
    all_cmd.add_argument("--capability-evidence", type=Path)

    args = parser.parse_args(argv)

    try:
        ontology = load_ontology(args.ontology)
    except OntologyError as exc:
        print(f"FAIL {exc}", file=sys.stderr)
        return 2

    errors: list[str] = []

    if args.command in ("check-code", "check-all"):
        if getattr(args, "checkouts", None):
            errors += check_code(ontology, args.checkouts, getattr(args, "only", None))
        errors += check_enum_mappings(ontology)

    if args.command in ("check-inventories", "check-all"):
        if getattr(args, "registry", None):
            errors += check_registry(ontology, args.registry)
        if getattr(args, "capability_evidence", None):
            errors += check_capability_evidence(ontology, args.capability_evidence)

    if args.command == "check-all":
        errors += check_relationships(ontology)

    if args.command == "emit":
        written = emit(ontology, args.out_dir)
        for path in written:
            print(f"wrote {path}")
        return 0

    return _report(errors, f"ontology checks passed ({args.command})")


if __name__ == "__main__":
    raise SystemExit(main())
