# Hosted vs self-host parity — current offers scored

> **Status:** Review | **Date:** 2026-12-20 | **Owner:** product / openness
> **Rule:** `docs/governance/OPENNESS_CHARTER_2026_12_20.md` §9. Charge for the service, never for permission.
> **Method:** repo/issue/doc evidence only; `?` means the repository does not yet prove it.
> A score of `?` is an evidence gap, not a pass.

Legend: ✅ holds · ⚠️ partial/needs work · ❌ fails · ? unproven · N/A not a public service.

## The seven tests

1. Same protocol (open standard, no proprietary dialect).
2. Same data, exportable (exit rights).
3. Same capability, self-hostable without Conxian infrastructure.
4. No withheld feature that breaks self-host (open-core withholds hosted ops only).
5. No KYC on the public path.
6. Competing hosts allowed.
7. Security parity (fixes ship to self-hosters at the same time).

## Scorecard

| Offer | 1 Protocol | 2 Export | 3 Self-host | 4 No withheld fn | 5 No KYC public | 6 Competing hosts | 7 Sec parity | Verdict |
|:---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:---|
| **Managed gateway** (`managed-gateway-endpoint`) | ✅ OpenAPI/MIT | ? | ✅ docker-compose #549 | ⚠️ managed extras | ⚠️ card rails KYC (#1348) | ✅ MIT | ? | **Amber** — document export; split KYC to managed |
| **Metered relay** (`/nwc/relay`) | ✅ NWC | ? | ❌ no self-host path | ❌ admin-only (#2312) | ⚠️ | ? | ? | **Red** — gate |
| **Settlement ops** (`/agent/propose`) | ✅ | ? | ⚠️ enclave SDK MIT, TEE hardware | ⚠️ proposal-only (#1116) | ✅? | ? | ? | **Amber/Red** — verifier + self-host unclear |
| **BOS** | N/A internal | N/A | N/A | N/A | N/A | N/A | N/A | **N/A** — private by design |
| **Inference** (proposed) | ✅ L402/OpenAI | ✅ receipts | ✅ mesh-llm/Skippy | ✅ by design | ✅ L402 public | ✅ | ✅ by design | **Green (design)** — not built |
| **Enclave KMaaS** (#509) | ✅ | ? | ⚠️ hardware dependency | ⚠️ | ⚠️ | ? | ? | **Amber** |
| **ERP / Platform** | ✅ MIT | ⚠️ ERPNext export | ✅ | ✅ | ⚠️ | ✅ | ? | **Amber** |

## What each verdict means

**Managed gateway — Amber.** The gateway is MIT and self-hostable (#549), so tests 1, 3, 6 hold.
The gaps are evidence: no documented data-export path (2), and card rails carry KYC (#1348) that must
stay on the managed/compliance tier and never leak onto the L402 public path (5). Test 7 needs a
written patch-parity policy.

**Metered relay — Red.** #2312 records `/nwc/relay` as admin-only (401 for customers) and there is no
documented self-host path. As it stands it is a gate, not a service. Either publish a self-host NWC
relay path or label it explicitly as a managed-only convenience.

**Settlement ops — Amber/Red.** The enclave SDK is MIT, but the TEE hardware and the proposal-only
settlement (#1116) mean a self-hoster cannot yet reproduce the trust claim. This is the same
verification gap as Openness invariant #4. Fix #1055/#975 before calling it a service.

**BOS — N/A.** Internal business operations are private by design; the openness tests apply to
public protocol surfaces, not to the company's own back office.

**Inference — Green by design.** L402 public floor, OpenAI-compatible, mesh-llm/Skippy self-host,
receipts exportable, no KYC on the floor, security parity by design. The verdict is design-only until
Phase 1 lands (#2870).

**Enclave KMaaS — Amber.** Open SDK, but hardware dependency and unclear export/security parity.
Document the self-host hardware path and the patch policy.

**ERP / Platform — Amber.** MIT platform and ERPNext are self-hostable; export and the KYC boundary
need documenting.

## Evidence gaps to close (in order)

1. **Data export** for managed gateway, relay, enclave, ERP — a documented export command and test.
2. **Self-host path** for the metered relay — or an honest "managed-only" label.
3. **KYC boundary** — a test that the L402 public path works with no tenant and no KYC.
4. **Security parity** — a written policy that security fixes ship to self-hosters at the same time,
   with a release-note field that proves it.
5. **Settlement verifier** — #1055/#975 before settlement ops is called a service.

## How to keep this current

Re-score on every release. A new offer cannot be published until it has a row here. The
`verify_openness.py` gate covers code-level violations (R1–R4); this matrix covers the product-level
parity the gate cannot see.
