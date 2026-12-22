# Openness & Open Inference — status and index

> **Date:** 2026-12-20 | **Owner:** protocol / openness | **Single source of truth for this thread**
> Floor = consume and pay sats. Ceiling = bring your own AI. Charge for hosting, never for permission.

## Where everything lives

| Artifact | Path | State |
|:---|:---|:---|
| Open Inference plan | `docs/research/OPEN_INFERENCE_FLOOR_CEILING_2026_12_20.md` | merged (#2867) |
| Org openness review | `docs/research/ORG_OPENNESS_REVIEW_2026_12_20.md` | merged (#2867), v2 note |
| Openness Charter | `docs/governance/OPENNESS_CHARTER_2026_12_20.md` | merged (#2867), §8–§9 |
| Hosted vs self-host parity | `docs/research/HOSTED_VS_SELF_HOST_PARITY_2026_12_20.md` | v2 in #2874 |
| Gate | `scripts/verify_openness.py` | merged (#2867); org-wide in `.github#145` |
| Gate tests | `scripts/tests/test_verify_openness.py` | #2874 |
| Roadmap addendum | `docs/operations/GATEWAY_ENGINE_ROADMAP_2026_12_16.md` | merged (#2867) |

## Merged / open / blocked

- **Merged:** `conxian-business#2867` (`111d795`) — plan, review, charter, gate, roadmap addendum.
- **Open:** `conxian-business#2874` — v2 alignment (parity v2, review corrections, this index, gate tests).
- **Open, blocked:** `Conxian/.github#145` — org-wide gate; blocked on CODEOWNERS review of `standard-ci.yml` / PR template.
- **Issues:** #2868 epic, #2869 P0 classify surfaces, #2870 P1 L402 contract, #2871 P1 dual-rail, #2872 P0 charter+gate.
- **Milestone:** `Open Inference — floor to ceiling (2027-Q1)`.

## Current verdicts (parity v2, `conxian-gateway@3026ca6`)

| Offer | Verdict |
|:---|:---|
| Managed gateway | Amber — self-host lane exists; export + patch parity unproven |
| Metered relay `/nwc/relay` | Red — `ManagedKey`; key minted by the MoR checkout; no self-host relay path |
| Settlement ops `/agent/propose` + `/agent/settle` | Amber — real `verify_bitvm_attestation` + `BITVM_TRUSTED_VERIFIERS`, proposal-only, managed-key |
| BOS | N/A — internal by design |
| Inference (proposed) | Green (design) — no `/inference` route yet |
| Enclave KMaaS | Amber — hardware dependency; export/patch parity unproven |
| ERP / Platform | Amber — self-hostable; export + KYC boundary to document |

## Openness scorecard (8 invariants)

| # | Invariant | Rating |
|:--|:---|:---|
| 1 | Permissionless floor | Amber |
| 2 | No gate on public mesh | Amber/Red |
| 3 | Open standards, no chokepoint | Amber |
| 4 | Verify, don't trust | **Red** |
| 5 | Self-sovereignty | Amber |
| 6 | No rent-seeking token | **Green** |
| 7 | Neutrality | Amber |
| 8 | Censorship resistance | Amber/Red |

## Next actions (ordered)

1. Merge **#2874**; approve **`.github#145`** (CODEOWNERS).
2. **Metered relay (Red → Amber):** publish a self-host NWC relay path, or label `/nwc/relay` managed-only.
3. **Managed keys (Amber → Green):** document a self-issue/local key-store path.
4. **Data export:** documented export for gateway, relay, enclave, ERP.
5. **Security parity:** written policy + release-note field.
6. **Settlement:** document `BITVM_TRUSTED_VERIFIERS` and the off-gateway trust assumption; #975.
7. **Inference:** build Phase 1 (#2870).
8. **#1167:** publish how anyone becomes a contributor (the structural prerequisite).

## Decisions recorded

- 2026-12-20 — floor/ceiling model: consume-and-pay sats is the floor, BYO-AI the ceiling.
- 2026-12-20 — business model: charge for hosted service, never for permission (charter §9).
- 2026-12-20 — governance: stewardship, not ownership; the company funds, it does not gate (charter §8).
