## Summary

<!-- What changed and why? -->

## Security and Governance Checklist

- [ ] I assessed whether this change affects security posture, threat model, or governance controls.
- [ ] I verified no secrets, tokens, private keys, or sensitive internal data were introduced.
- [ ] I updated documentation/policies (`SECURITY.md`, `SUPPORT.md`, `CONTRIBUTING.md`, templates, workflows, `release.yml`) where required.
- [ ] I confirmed this change respects the [Openness Charter](../docs/governance/OPENNESS_CHARTER_2026_12_20.md): no KYC/allowlist/token/simulated proof on the public path.
- [ ] If sensitive files changed, I requested and obtained required CODEOWNERS review.
- [ ] I linked the tracking issue (for example, `CON-176`).

## Sensitive Files (CODEOWNERS-enforced)

- `CODEOWNERS`
- `SECURITY.md`
- `SUPPORT.md`
- `.github/ISSUE_TEMPLATE/**`
- `.github/PULL_REQUEST_TEMPLATE*`
- `.github/workflows/**`
- `.github/release.yml`

## Linked issue

Closes #

## ITIL change record

- **Change type:** standard / normal / emergency
- **Service(s) affected:** <!-- from docs/operations/SERVICE_CATALOGUE.md -->
- **Risk and blast radius:**
- **Rollback:** <!-- exact workflow, revert or command -->
- **Verification / evidence:** <!-- checks, run IDs, probes -->
