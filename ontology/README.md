# Conxian ontology

One machine-readable model of the estate, with the checks that stop it drifting.

## Why this exists

Not as an academic exercise. Because stated facts about our own estate kept going stale
and nobody noticed until something broke — a corrections log of "13 open PRs" that were 15,
"14 repos" that were 13 + 1 archived, a module count that was 43, then 45, then 46.

The full research and the reasoning behind the choices below are in
[`docs/architecture/ONTOLOGY_RESEARCH_AND_DESIGN_2026_12_03.md`](../docs/architecture/ONTOLOGY_RESEARCH_AND_DESIGN_2026_12_03.md).

## The design in one paragraph

This is **not a second schema**. Every closed vocabulary here is *bound* to the code that defines
it, and `check-code` fails the build when the two disagree. The canon is
`lib-conxian-core/src` (Rust); `conxian_market/src/core_types.ts` declares itself a mirror. So the
artefact cannot drift from the code, because it is checked against the code.

Validation is **closed-world** (a value outside the declared set fails, a missing required field
fails, an unexpected property fails). That is deliberate: an open-world reasoner would infer its way
around an error instead of rejecting it.

## Files

| Path | What it is |
| --- | --- |
| `conxian_ontology.json` | The model: 7 classes, 4 code-bound enums, 6 relationships |
| `generated/` | Emitted artefacts — **do not edit**, regenerate |
| `generated/AGENT_MAP.md` | Compact map for agent prompts |
| `generated/*.schema.json` | Closed-world JSON Schema per class |
| `generated/conxian_ontology.jsonld` | JSON-LD projection for tooling |
| `../scripts/ontology/ontology_tool.py` | The checks and the emitter |
| `../tests/test_ontology_tool.py` | 26 tests, including a strictness proof |

## Usage

```bash
# enum values vs the real source (needs checkouts of the product repos)
python3 scripts/ontology/ontology_tool.py check-code --checkouts /path/to/checkouts

# inventories vs the declared classes
python3 scripts/ontology/ontology_tool.py check-inventories \
  --registry docs/ECOSYSTEM_REGISTRY.json \
  --capability-evidence /path/to/capability-evidence.json

# everything
python3 scripts/ontology/ontology_tool.py check-all --checkouts /path/to/checkouts \
  --registry docs/ECOSYSTEM_REGISTRY.json \
  --capability-evidence /path/to/capability-evidence.json

# regenerate the artefacts
python3 scripts/ontology/ontology_tool.py emit --out-dir ontology/generated

# tests
python3 -m unittest discover -s tests -v
```

`--checkouts` is a directory with one sub-directory per repository name:

```
checkouts/
  lib-conxian-core/src/fee.rs
  lib-conxian-core/src/control_model/trust.rs
  conxius-enclave-sdk/src/protocol/bridges/mod.rs
```

## CI

[`.github/workflows/ontology.yml`](../.github/workflows/ontology.yml) checks out the product repos,
runs the tests, runs every check, and **fails if `generated/` is stale**. Regenerating is part of
changing the model.

## What this deliberately does not do

- **No OWL reasoner.** Open-world semantics explain errors away; a governance gate must reject.
- **No triple store.** There is no query requirement yet.
- **No whole-enterprise model.** It covers seven classes and the five questions we actually ask.
- **No hand-maintained duplicate.** That was the failure this replaces.

## Adding to the model

1. Edit `conxian_ontology.json`.
2. If you added an enum, bind it to the file and symbol that define it.
3. Run `emit` and commit `generated/`.
4. Run `check-all`. If code and ontology disagree, the check tells you which side to fix — do not
   edit `generated/` to make it pass.

## Open item

`SettlementRail` ownership was ambiguous between two documents until 2026-12-03; it is now resolved
to `lib-conxian-core/src/fee.rs` on the evidence that `conxian_market/src/core_types.ts` calls itself
a mirror. If that ever changes, change it here **and** in both documents, and the check will catch
the enum drift.
