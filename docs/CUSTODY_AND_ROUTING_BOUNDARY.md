# Custody and Routing Boundary

Conxian Labs is a **non-custodial software and infrastructure provider**.
We **route**; we do not **offer** DeFi, custody, or discretionary fund authority.

## We do

- Publish developer connection surfaces: SDKs, ABIs, interfaces, OpenAPI,
  source commit references, audit reports, SBOM and provenance.
- Let third parties build, integrate, and connect to the protocol.

## We do not

- Ship deployable fund-bearing contracts (`.clar`, contract `.wasm`, deploy
  scripts, signed transactions, keystores, deployer keys, mnemonics).
- Sign or authorize deployment of fund-bearing contracts from CI.
- Hold protocol fees, escrow, settlement, treasury, or yield state. Those
  belong to contract- or DAO-defined paths; regulated partners remain
  responsible for regulated custody.

## Enforcement

`release-standard.yml` runs `Enforce custody/routing boundary` before SBOM,
attestation, and release. A fund-bearing or custody artifact fails the release.
Deployment remains on the contract/DAO multisig path (OD-01).
