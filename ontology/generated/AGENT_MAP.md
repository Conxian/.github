# Conxian agent map (generated)

Generated from `ontology/conxian_ontology.json` v1.0.0.
Do not edit by hand — run `ontology_tool.py emit`.

## Canon

- lib-conxian-core/src (Rust). conxian_market/src/core_types.ts declares itself a mirror of it.
- Enum values here are BOUND to code. If code and this file disagree, CI fails. This file is not a second schema; it is a checked projection of the real one.

## Closed vocabularies

- **SettlementRail** (8): Statechain, Sbtc, Rgb, Babylon, Fedimint, Lightning, StacksDex, EvmErc8183  
  defined in `lib-conxian-core/src/fee.rs` as `SettlementRail`
- **VolumeDecayTier** (4): Tier1, Tier2, Tier3, Tier4  
  defined in `lib-conxian-core/src/fee.rs` as `VolumeDecayTier`
- **TrustTier** (4): Strict, Managed, Expedient, ObserverOnly  
  defined in `lib-conxian-core/src/control_model/trust.rs` as `TrustTier`
- **RailTrustTier** (4): T1, T2, T3, T4  
  defined in `conxius-enclave-sdk/src/protocol/bridges/mod.rs` as `RailTrustTier`

## Classes

- **Repository** — A source repository owned by the organisation. Shape mirrors .github-private/docs/ECOSYSTEM_REGISTRY.json.
  required: name, visibility, status, archived, classification
- **Capability** — A thing the SDK or a service can do, with independent evidence axes.
  required: id, name, family, api, implementation, integration, independentReview, productionSupport
- **Gate** — A condition that must be satisfied before a state change is legitimate.
  required: id, criteria
- **Control** — A mechanism that is actually enforced by the platform on a branch.
  required: kind, target, enforced
- **Credential** — A secret or key, and where its sealed form lives.
  required: name, kind, sealedAt
- **Actor** — A human or agent identity that owns or acts.
  required: login, kind
- **Measure** — A published count. MUST be derived, never typed.
  required: name, value, derivedFrom

## Relationships

- `Actor` —owns→ `Repository` (1..n)
- `Repository` —owns→ `Capability` (1..n)
- `Capability` —has→ `Gate` (0..n)
- `Control` —enforcedOn→ `Repository` (0..n)
- `Credential` —sealedIn→ `Repository` (1..1)
- `Measure` —derivedFrom→ `Repository` (1..1)
