# Hosted vs self-host parity — refreshed scorecard (v2)

> **Status:** Review v2 (refreshed from code) | **Date:** 2026-12-20 | **Evidence:** `conxian-gateway@3026ca6`
> **Rule:** `docs/governance/OPENNESS_CHARTER_2026_12_20.md` §9 — charge for the service, never for permission.
> **Legend:** ✅ holds · ⚠️ partial/needs work · ❌ fails · ? unproven · N/A not a public service.
> A `?` is an evidence gap, not a pass.

## What changed since v1

v1 was built from issue text. v2 is built from the code at `3026ca6`. Corrections:

- `/nwc/relay` and `/agent/propose` are **`AuthPlane::ManagedKey`**, not "admin-only". The old `#2312`
  reference is dead (404) and is removed.
- `#1116` (closed 2026-12-01) and `#1055` (closed 2026-12-12) are **closed**. The verifier is no
  longer a hard stub: `verify_bitvm_attestation` checks an attestation against operator-configured
  `BITVM_TRUSTED_VERIFIERS` and fails closed when none are set (`zkc.rs:156`). Settlement remains
  **proposal-only** and trusts an off-gateway verifier.
- `#2114` and `#509` were not gateway issues; removed. Self-host is confirmed by the
  `sovereign-node` lane in `docker-compose.yml` and by #549 (open).
- The public floor is real but narrow: `billing/quote`, `billing/subscribe`, `billing/verify` and
  `billing/fee-report` are `AuthPlane::Public`; `PUBLIC_ROUTES` is health + chains RPC. There is
  **no `/inference` route** yet.

## The seven tests

1. Same protocol (open standard, no proprietary dialect).
2. Same data, exportable (exit rights).
3. Same capability, self-hostable without Conxian infrastructure.
4. No withheld feature that breaks self-host (open-core withholds hosted ops only).
5. No KYC on the public path.
6. Competing hosts allowed.
7. Security parity (fixes ship to self-hosters at the same time).

## Scorecard

| Offer | 1 | 2 | 3 | 4 | 5 | 6 | 7 | Verdict | Evidence |
|:---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:---|:---|
| **Managed gateway** | ✅ | ? | ✅ | ⚠️ | ⚠️ | ✅ | ? | **Amber** | OpenAPI/MIT; `docker-compose.yml` sovereign-node; #549; public billing routes |
| **Metered relay** `/nwc/relay` | ✅ | ? | ❌ | ❌ | ⚠️ | ? | ? | **Red** | `route_registry.rs:345` ManagedKey; `mint_managed_key` (MoR store) |
| **Settlement ops** `/agent/propose` + `/agent/settle` | ✅ | ? | ⚠️ | ⚠️ | ✅? | ? | ? | **Amber** (upgraded) | ManagedKey; `verify_bitvm_attestation` + `BITVM_TRUSTED_VERIFIERS`, fail-closed |
| **BOS** | N/A | N/A | N/A | N/A | N/A | N/A | N/A | **N/A** | internal by design |
| **Inference** (proposed) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | **Green (design)** | no route yet; L402 + mesh-llm/Skippy design |
| **Enclave KMaaS** | ✅ | ? | ⚠️ | ⚠️ | ⚠️ | ? | ? | **Amber** | MIT SDK; hardware dependency |
| **ERP / Platform** | ✅ | ⚠️ | ✅ | ✅ | ⚠️ | ✅ | ? | **Amber** | MIT/ERPNext; export + KYC boundary |

## Offer notes

### Managed gateway — Amber

The base gateway is self-hostable: `docker-compose.yml` ships a `sovereign-node` lane, and #549 tracks
the reference regtest stack. Public billing (`/billing/quote`, `/billing/subscribe`, `/billing/verify`)
and the fee meter (`/billing/fee-report`) are `AuthPlane::Public`, so a payer can price and start a
subscription without an account.

Gaps: no documented data-export path (test 2); `/agent/*` is `ManagedKey`-only (test 4 — allowed only
if labelled as managed); card rails carry KYC (#1348) that must not leak onto the L402 public path
(test 5); no written patch-parity policy (test 7).

### Metered relay `/nwc/relay` — Red

`route_registry.rs:345` mounts it as `AuthPlane::ManagedKey`. The key is minted by
`mint_managed_key` (`paystack_checkout.rs:501`) from the MoR key store
(`MOR_WEBHOOK_DATABASE_URL`), i.e. by Conxian's paid checkout. There is no public or documented
self-host relay path. As it stands it is a **managed-tier gate**, not a service with a self-host
alternative. Either publish a self-host NWC relay path or label it explicitly managed-only.

### Settlement ops `/agent/propose` + `/agent/settle` — Amber (upgraded)

The old "hard stub" claim is stale. `verify_bitvm_attestation` (`zkc.rs:156`) verifies an attestation
against operator-configured `BITVM_TRUSTED_VERIFIERS` and fails closed when none are set. The gateway
does not re-implement BitVM2; it trusts an off-gateway verifier. `/agent/propose` is proposal-only
("never moves funds") and both routes are `ManagedKey`. Self-hosters can configure their own trusted
verifier, but the route still needs a Conxian-issued managed key. Upgrade: document the self-host
verifier config and a self-issue key path; #975 (protocol fee) remains open.

### BOS — N/A

Internal business operations are private by design; the openness tests apply to public protocol
surfaces, not the company's back office.

### Inference — Green (design)

No `/inference` route exists yet. The design satisfies all seven tests: L402 public floor,
OpenAI-compatible API, mesh-llm/Skippy self-host, exportable receipts, no KYC on the floor, competing
hosts, security parity. Verdict is design-only until Phase 1 (#2870) lands.

### Enclave KMaaS — Amber

Open MIT SDK, but hardware dependency (TEE/StrongBox) and unproven export/patch parity. Document the
self-host hardware path and the patch policy.

### ERP / Platform — Amber

MIT platform and ERPNext are self-hostable; data export and the KYC boundary need documenting.

## Upgrade actions (ordered)

1. **Metered relay (Red → Amber):** publish a self-host NWC relay path, or label `/nwc/relay` managed-only in the offer catalogue.
2. **Managed keys (Amber → Green):** document a self-issue/local key-store path so `/agent/*` is not a Conxian gate; today the key is minted by the MoR checkout.
3. **Data export:** add a documented export command/endpoint for gateway, relay, enclave and ERP tenant data (test 2).
4. **Security parity:** publish a written policy that security fixes ship to self-hosters at the same time, with a release-note field that proves it (test 7).
5. **Settlement:** document `BITVM_TRUSTED_VERIFIERS` for self-host and the off-gateway trust assumption; track #975 for the protocol fee.
6. **Inference:** keep the design; build Phase 1 (#2870).

## Evidence index

- `internal/api/src/route_registry.rs:335` — `/agent/propose`, `AuthPlane::ManagedKey`, "proposal-only; never moves funds".
- `internal/api/src/route_registry.rs:345` — `/nwc/relay`, `AuthPlane::ManagedKey`.
- `internal/api/src/route_registry.rs:776` — `/agent/settle`, `AuthPlane::ManagedKey`.
- `internal/api/src/route_registry.rs:807` — `PUBLIC_ROUTES` = health, health/live, health/ready, chains/rpc.
- `internal/api/src/route_registry.rs:580` — `PUBLIC_BILLING_ROUTES` = quote, subscribe, verify.
- `internal/api/src/route_registry.rs:667` — `PUBLIC_FEE_ROUTES` = fee-report GET/POST.
- `internal/api/src/paystack_checkout.rs:501` — `mint_managed_key` via the MoR key store.
- `internal/compliance/src/zkc.rs:156` — `verify_bitvm_attestation` + `BITVM_TRUSTED_VERIFIERS`, fail-closed.
- `docker-compose.yml` — `sovereign-node` self-host lane.
- Issues: #549 open (reference compose), #975 open (protocol fee), #1116 closed, #1055 closed.
