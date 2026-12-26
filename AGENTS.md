# Conxian — Organization Agent Baseline

Org-wide defaults for AI agents working across the Conxian ecosystem. This is the
"rules" layer of the agentic BOS (Business Operating System). A repo-level
`AGENTS.md` overrides these where more specific; the nearest `AGENTS.md` wins.

## Ecosystem context (single source of truth)
- **Canonical KB / registry**: `Conxian/.github-private`
  (`docs/ECOSYSTEM_REGISTRY.json`, `ECOSYSTEM_STATE.md`, `GOVERNANCE_ENFORCEMENT.md`).
- **Forward change delivery**: ordinary work → `dev → staged → main`.
  `main` is the production/default branch; `dev` is integration and `staged`
  is the release candidate. Reverse `main → staged → dev` reconciliation
  preserves already accepted changes; it is not forward release promotion.
  Follow each repository's current promotion policy and exact candidate evidence.
- **Governance repos** (`.github`, `.github-private`) flow `main`-direct via
  human review; they are outside the promotion chain.
- **Read before extending work**: inspect current repository heads, the nearest
  agent guidance, linked issues and the newest canonical KB checkpoint. Older
  continuity notes are dated evidence and must not override newer verified state.

## Doctrine and canon (read before adding a principle)

- **Doctrines are registered in the portfolio canon**: `conxian-business/docs/CANON.md`. It orders
  five layers — law, then the canon's ten articles, then scoped doctrines, then one source per
  topic, then evidence — and it names which document wins when two disagree.
- **Two rules resolve almost every apparent conflict**: *law beats doctrine always*, and *scope
  beats seniority*. Most "contradictions" are two documents governing different surfaces.
- **Scope three surfaces and do not borrow language across them**: the **public mesh** (open,
  permissionless, no account, sats-primary), the **managed tier** (contracted, priced, fiat), and
  the **client engagement** (SOW, DPA, invoice). A statement true on one is often false on another.
- **Never add a competing ethos, charter, vision or principles file.** Register what you write in
  the canon, with the surface it governs, or it is not normative and may be deleted without a
  decision. `conxian-business` enforces this in CI (`scripts/verify_canon.py`, workflow
  `Doctrine canon`); the same rule applies here by convention.
- **Layer 3 is single-source.** One price source, one claims register, one definition per term.
  Quoting a price is not setting one.
- **Describe the mechanism, never the legal status.** "Designed to meet POPIA §19" is defensible;
  "POPIA compliant", "certified", "approved" are claims we cannot make.

## Non-negotiable rules
- Never commit secrets, tokens, or keys; use org/repo secrets.
- Do not modify branch-protection rulesets or org governance files without
  human review.
- Toolchain pins are canonical in `conxian-business/.github/LTS_VERSIONS.json`
  (LTS track). Rust repos: MSRV **1.100.0**; run
  `cargo clippy --all-targets --all-features -- -D warnings` before push.
- JS/Node repos: **Node 26** is the locked toolchain standard. Do not downgrade
  `node-version`, `engines.node`, `.nvmrc`, or toolchain-check scripts below 26 —
  downgrades are autorejected by CI (`toolchain-guard`).
- Security-first (OD-01): production deploys require multisig/TEE storage.
  A provider label, feature flag or successful build does not establish that
  requirement; preserve operation-specific evidence and independent review.

## Universal-chain scope and evidence

Conxian serves chains, networks, layers and assets with Bitcoin L1 as the
canonical trust/finality root. Bitcoin-rooted does not mean Bitcoin-only.
External assets, bridges and independently evidenced staking adapters remain
in scope. Conxian introduces no native token, native staking incentive or
speculative tokenomics. Public protocol/developer work and commercial managed
services retain their owning repository boundaries and licenses.

Keep identifiers, assets, protocol modules, evidence records, runtime
registrations, observed connections and production-qualified operations
separate. Read current machine inventories and validators before publishing a
count. Neither a registry entry nor an aggregate count authorizes signing,
custody, execution or deployment. Preserve independently qualified capabilities;
resolve uncertain claims through their specific evidence and acceptance gates.

## Priorities within universal-chain scope
- **Core**: Bitcoin/UTXO (Bitcoin, Stacks, Liquid, Babylon, BOB).
- **Secondary**: EVM (Ethereum, Base, Arbitrum, Optimism, Polygon) and
  Cosmos/IBC (Cosmos Hub, Osmosis, Celestia).
- Prefer burn-block-height (Nakamoto) readiness in all Stacks contracts (OD-04).
