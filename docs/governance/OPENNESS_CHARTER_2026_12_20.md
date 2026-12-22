# Conxian Openness Charter

> **Status:** Adopted (owner-approved 2026-12-20) | **Applies to:** every public surface and every repository
> **Owner:** protocol governance (pending #1167) | **Enforced by:** `scripts/verify_openness.py` + PR gate
> **Companion:** `docs/research/ORG_OPENNESS_REVIEW_2026_12_20.md`

---

## 1. Why this exists

Conxian follows the **Bitcoin ethos of openness**: permissionless access, no gatekeepers, open
standards, verifiability, self-sovereignty, and no rent-seeking token. A principle that is only
prose does not survive a deadline. This charter turns the principle into **pass/fail rules** and a
**measured gate**, so a PR that violates openness fails the same way a failing test fails.

## 2. The eight invariants (pass/fail)

1. **Permissionless floor.** The public path requires no account, no KYC, no allowlist, no token.
   A Lightning wallet is the only credential.
2. **No gate on the public mesh.** Anyone may serve. Attestation and reputation are *signals a payer
   may read*, never entry requirements. Private meshes may gate themselves; the public mesh may not.
3. **Open standards, no chokepoint.** L402/x402, OpenAI-compatible APIs, Nostr identity, torrents.
   No single model host or agent runtime may become mandatory.
4. **Verify, don't trust.** Every published claim has a test that fails if the claim is withdrawn.
   Receipts are checkable (macaroon + preimage + metered usage).
5. **Self-sovereignty.** Keys, model choice, data, and spend limits stay with the user.
6. **No rent-seeking token.** No governance token, airdrop, or transferable membership.
7. **Neutrality.** No favoured provider, model, or rail. L402 sats is primary; x402 is optional.
8. **Censorship resistance.** Abuse handling is per-user blocklists plus reputation, not a central
   kill switch on the public path.

## 3. Scope — public vs private

| Path | Definition | May gate? |
|:---|:---|:---|
| **Public** | Reachable without a Conxian-issued account or key | **No** — must satisfy all eight invariants |
| **Private / managed** | Operator-gated; tenant, enterprise, or compliance tier | Yes — KYC, allowlists, attestation are allowed |

**The public path must never import a private gate.** If a feature needs KYC or an allowlist, it
lives on the private/managed path and is advertised as such.

## 4. Enforcement

`scripts/verify_openness.py` runs on every pull request (changed lines only) and in `--check` mode
on the default branch. Rules:

| Rule | What it blocks |
|:---|:---|
| R1 | KYC / allowlist / proof-of-personhood on a public-path file |
| R2 | Governance token, airdrop, transferable receipt, points token |
| R3 | Simulated / mock / dummy proofs in non-test source |
| R4 | A central kill switch on the public path |

**Exceptions.** A violation may be waived only with an inline comment on the offending line:

```
# openness-exception: <issue-url> — <reason>
```

The linked issue must record the rationale and an expiry. Exceptions are listed in the quarterly
openness review; an exception without an issue is itself a violation.

**A gate is a measurement, not a label.** A green badge without a passing run is not evidence.

## 5. Amendment

Amendments follow the constitution: proof-of-contribution, no token, Bitcoin-anchored decisions
(#1167). Until the founding franchise is resolved, owner-approved amendments are recorded here with
date, rationale, and the approving issue.

## 6. What this charter is not

- It is **not** a licence. Licences are separate and tracked in #2415 / #1594.
- It does **not** promise that private/managed tiers are open. They may gate by design.
- It does **not** replace the truth/verification gates (#2804, #1597, #1055); it depends on them.

## 7. Current state (2026-12-20)

See `docs/research/ORG_OPENNESS_REVIEW_2026_12_20.md`. Summary: **Amber, with one Red
(verification #4) and two Amber/Red (public-mesh gating #2, censorship resistance #8).** The
charter is the control that closes the gap; #1167 is the structural prerequisite. The refreshed
offer-level scorecard is `docs/research/HOSTED_VS_SELF_HOST_PARITY_2026_12_20.md` (v2, `3026ca6`).

## 8. Stewardship, not ownership (the #1167 gap)

"Open like Bitcoin to all" means **no permissioned gate, not no rules**. Bitcoin has strict rules
and no one who can unilaterally change them; anyone may join, run, verify, or fork.

Until #1167 lands, the company is the de facto gate: it controls DNS, the cloud, the release signer,
the treasury, and the identity provider. That is a **stewardship** role, and it must be exercised as
one.

Rules:

- The company may **fund** the protocol; it may not **gate** access to it.
- Every capability must have a **self-host path** that does not require Conxian infrastructure.
- The treasury may not be a condition of participation; fees are transparent, cost-based, and
  optional for self-hosters.
- The founding franchise must be **earnable by anyone** (proof of contribution), not a fixed insider
  list.
- Chokepoints (DNS, Cloudflare, a single cloud, a shared agent PAT, AWS root) are **openness
  defects** and are tracked as such, not as ops trivia.

Resolution path for #1167: publish how anyone becomes a contributor → make self-host first-class →
transfer treasury control only after the constitution and franchise are operative → donate the
protocol and trademark to a neutral foundation if the community chooses (the enclave SDK donation,
#701, is the precedent).

## 9. Hosted service, not a gate (the business model)

Conxian charges for **services it provides** — hosting, SLA, support, compliance, operations,
integration — not for permission to use the protocol. Anyone may self-host the same capability.
Convenience is paid; access is not. Charging for hosting is not rent-seeking; charging for the
right to run, verify, or leave would be.

The parity test (pass/fail):

1. **Same protocol.** The hosted service speaks the same open standard (L402/x402, OpenAI-compatible, Nostr).
2. **Same data, exportable.** A customer can export their data and leave.
3. **Same capability, self-hostable.** The self-host path is documented and works without Conxian infrastructure.
4. **No withheld feature that breaks self-host.** Open-core is allowed only where the withheld part is *hosted operations* (SLA, support, multi-region, compliance), not protocol function.
5. **No KYC on the public path.** KYC belongs to managed/compliance tiers, not to access.
6. **Competing hosts allowed.** Conxian does not use the protocol to exclude other hosting providers.
7. **Security parity.** Security fixes ship to self-hosters at the same time as hosted customers. A self-host that is slower to patch is a second-class citizen, not an alternative.

What we charge for: uptime, support, compliance, convenience, operations, integration.
What we never charge for: the right to run the protocol, the right to verify, the right to leave.

A hosted tier that fails any of the seven tests is a gate, and a gate is an openness defect — fix it
or label it honestly as a private/managed path.
