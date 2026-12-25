# Conxian

Public repositories for the Conxian-Labs builder / operator layer.

> **Status:** Operational · **Model:** Zero-custody, zero-raw-data infrastructure · 

## Purpose

This GitHub organization is the public code and documentation surface for the broader Conxian ecosystem.

- **Conxian-Labs** = builder / operator / company responsible for shipping, supporting, and explaining public products and infrastructure around the ecosystem.

Company operations, legal work, financial administration, and other sensitive internal workflows are managed separately from this public codebase. Public work is tracked in GitHub Issues and linked pull requests.

## Canonical identity

- **Conxian-Labs** = builder / operator / company-facing identity.

## Core public surfaces

| Surface | Repository | Role |
| --- | --- | --- |
| Shared protocol libraries | [lib-conxian-core](https://github.com/Conxian/lib-conxian-core) | Reusable deterministic primitives and shared ecosystem logic |
| Enclave SDK | [conxius-enclave-sdk](https://github.com/Conxian/conxius-enclave-sdk) | SDK for hardware-secured execution environments (beta/conditional) |
| Reference client | [conxius-wallet](https://github.com/Conxian/conxius-wallet) | Reference client and integration blueprint: demonstrates SDK signing, Gateway anchoring and Nexus verification end to end. Not the primary commercial product |
| Gateway | [conxian-gateway](https://github.com/Conxian/conxian-gateway) | Middleware and integration surface |
| Nexus | [conxian-nexus](https://github.com/Conxian/conxian-nexus) | Universal-chain observation, verification, and proof layer |
| Platform | [conxius-platform](https://github.com/Conxian/conxius-platform) | Control plane, orchestration, and environment scaffolding |
| Marketplace | [conxian_market](https://github.com/Conxian/conxian_market) | Discovery, settlement, and escrow for autonomous AI labor |
| Governance | [conxian-business](https://github.com/Conxian/conxian-business) | Public-safe BOS governance and CI/CD orchestration |
| Labs site | [conxian-labs-site](https://github.com/Conxian/conxian-labs-site) | Conxian-Labs portfolio and public information site |
| Organization site | [conxian-org-site](https://github.com/Conxian/conxian-org-site) | Organization website |

Retired repositories `Conxian`, `conxian_ui`, and `conxius-orbit` are no longer public surfaces.

## Pinned repositories (recommended order)

Infrastructure leads. The order below was revised on 2026-12-25 by the ownership review that settled
what Conxian-Labs sells: deterministic primitives, cross-repo contracts and verifiers, with the
reference client as evidence that the layers compose. It supersedes the order in the
[#48 decision](https://github.com/Conxian/.github/issues/48#issuecomment-5078201839), where the wallet
led because it was then treated as the entry point to the ecosystem. The `Conxian` repository from
that decision has since been retired, so it is no longer a pin target.

| Order | Repository | Rationale |
| --- | --- | --- |
| 1 | [conxian-gateway](https://github.com/Conxian/conxian-gateway) | The contract an external system integrates against: ISO 20022, anchors, billing. |
| 2 | [conxian-nexus](https://github.com/Conxian/conxian-nexus) | Produces the state-transition circuit and the conformance vector every other surface consumes. |
| 3 | [conxius-enclave-sdk](https://github.com/Conxian/conxius-enclave-sdk) | Signing and attestation primitives, and the third independent consumer of that vector. |
| 4 | [lib-conxian-core](https://github.com/Conxian/lib-conxian-core) | Deterministic primitives the layers above depend on. |
| 5 | [conxius-wallet](https://github.com/Conxian/conxius-wallet) | Reference client and integration blueprint — the proof, not the product. |

Applying pins is a manual organization-administrator action; no API sets them. At the 2026-12-25
check only `.github` was pinned, so no repository from this list is currently on the organization
front page.

## Public repo standards

Public repositories in this organization should clearly state:

- purpose
- current status
- scope and boundaries
- governance relation
- security reporting path
- contact path
- license

## Proof Guild — earn credit by proving, not claiming

We built the protocol; the part we can't do alone is **independently verify** it.
The **Proof Guild** is our open lane for that: outside contributors earn credit by
**reproducing or disproving** a claim — never by asserting it.

**The rule:** we reward *verified outcomes*, never *claims*. No self-attestation.
A contribution may move an item to `attested`; it never moves it to `accepted` —
acceptance stays machine-gated. A proof that survives an adversarial challenge
window is recorded under your name; a refuted one earns nothing.

Three ways to take part:

1. **Join the ceremony** — hold share 3 of our 2-of-3 FROST release key. Run the
   DKG on your own hardware; never share a secret. → [open call](https://github.com/Conxian/conxius-enclave-sdk/issues/720)
2. **Break it** — reproduce an attestation, recompute our release countdown, or
   find residue our guards miss. → challenges: [business #1844](https://github.com/Conxian/conxian-business/issues/1844) · [gateway #828](https://github.com/Conxian/conxian-gateway/issues/828) · [enclave-sdk #721](https://github.com/Conxian/conxius-enclave-sdk/issues/721)
3. **Claim a gate** — move a gated capability to enabled, with evidence.

Program hub: [Conxian/conxian-business#1843](https://github.com/Conxian/conxian-business/issues/1843).
Everything is checkable — pull the evidence, recompute the count, verify the
signature yourself. Nothing is "trust us".

## Contact

- General: [admin@conxian-labs.com](mailto:admin@conxian-labs.com)
- Support: [support@conxian-labs.com](mailto:support@conxian-labs.com)
- Security: [security@conxian-labs.com](mailto:security@conxian-labs.com)
- Partnerships and business: [admin+partnerships@conxian-labs.com](mailto:admin+partnerships@conxian-labs.com)

Official Labs site: [conxian-labs.com](https://conxian-labs.com)
