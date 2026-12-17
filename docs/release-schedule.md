# Release schedule

The cadence this organisation releases on, what triggers a release, and what runs without anyone
asking. Companion documents: `release-discipline.md` (the rules), `release-checklist.md` (the
`staged → main` gate), and `RELEASES.md` (the generated status table).

## 1. Tracks and cadence

| Track | Repositories | Cadence | Trigger | Version rule |
|---|---|---|---|---|
| Library / SDK | `lib-conxian-core`, `conxius-enclave-sdk`, `conxian_market` | every 14 days | release-please PR merged | SemVer |
| Runtime | `conxian-gateway`, `conxian-nexus` | monthly minor train, patches as needed | release-please PR merged | SemVer |
| Application | `conxius-wallet` | monthly, aligned to the Play track | release-please PR merged, then Play promotion | SemVer |
| Platform | `conxius-platform` | monthly | release-please PR merged | SemVer |
| Governance / BOS | `conxian-business` | monthly | release-please PR merged | CalVer `YYYY.MM.N` |
| Static sites | `conxian-labs-site`, `conxian-org-site`, `conxian.github.io` | continuous deploy | push to `main` | none |
| Governance | `.github`, `.github-private` | continuous | push to `main` | none |

The machine-readable copy of this table is `release-train.json` at the repository root. The conductor
reads that file; this document explains it. Change both together.

## 2. Train calendar

- **Monthly train:** first Tuesday, 09:00 UTC. Applies to runtime, application, platform and
  governance/BOS.
- **Fortnightly train:** every second Thursday, 09:00 UTC, counted from 2026-01-01. Applies to
  libraries and SDKs.
- **Patch releases:** any time, when a merged fix needs to reach consumers before the next train.
- **Security releases:** any time, no calendar, no freeze.

The conductor runs every Monday 06:00 UTC and writes the readiness report. It does not need to run on
a train day to be useful — it is the thing that tells you whether the train can leave.

## 3. Rules that make the schedule real

1. **The train does not wait for features.** If a change is not on `main` by the freeze, it ships in
   the next train.
2. **Freeze window:** 24 hours before a train, `main` accepts release-blocking fixes only.
3. **Security releases ignore the calendar.** Cut as a patch immediately.
4. **No release without a release-please PR.** The version bump and the changelog are reviewed like
   code.
5. **A release is not done until the release workflow verifies it.** `release-standard.yml` builds,
   attests, signs, and only then publishes.
6. **Nothing is published from a branch other than `main`.** The tag must descend from `main`.

## 4. What runs itself

| Step | Automation | Where |
|---|---|---|
| Version bump + changelog PR | release-please on every push to `main` | `.github/workflows/release-please.yml` in each repo |
| PR title linting | commitlint on `pull_request` | `.github/workflows/commitlint.yml` |
| Promotion `dev → staged → main` | auto-promotion PRs, machine-gated merge | `auto-promotion.yml` in each repo |
| Release build, attestation, signature, publish | `release-standard.yml` | `Conxian/.github` |
| Readiness report and nudges | the conductor, weekly | `.github/workflows/release-conductor.yml` |
| Reusable-workflow pin refresh | monthly PR | `.github/workflows/pin-refresh.yml` |
| Status table | weekly | `.github/workflows/releases-dashboard.yml` |

What is left for a human: approving the `release` environment deployment, and the wallet Play
promotion. Both are deliberate — one is an irreversible registry publish, the other is a store
release.

## 5. Owners

| Area | Owner |
|---|---|
| Release schedule, conductor, shared workflows | repository owner (`@botshelomokoka`) |
| Library/SDK versioning and MSRV | repository owner |
| Runtime releases (gateway, nexus) | repository owner |
| Wallet Play track | repository owner |
| Security releases | repository owner, out of band |

The team is small, so every row points at the same person. The value of writing it down is that the
escalation path is unambiguous when it is not that person.

## 6. Escalation

| Situation | Action |
|---|---|
| A train is blocked | conductor issue lists the blocking repo and reason; fix or defer that repo only |
| Release workflow fails after the tag | re-run the workflow; the tag is the source of truth, never re-tag |
| A bad version reached a registry | yank (crates.io) or deprecate (npm) and cut a patch; never overwrite |
| Promotion drift (`main` ahead of `staged`) | backmerge `main → staged → dev` before the next train |
| Environment approval pending | owner approves in the Actions UI; the conductor issue names the run |

## 7. Opting a repository in

A repository joins the schedule when it has:

1. `release-please-config.json` and `.release-please-manifest.json` at the root.
2. `.github/workflows/release-please.yml` calling the reusable workflow.
3. `.github/workflows/pr-title.yml` calling the commitlint workflow.
4. `CHANGELOG.md` in Keep a Changelog form, with a section matching the released version.
5. An entry in `release-train.json` with its track and cadence.
6. A `release` environment with a reviewer requirement and a `v*` tag deployment policy.

Item 6 is the one that fails silently: an environment that only allows protected branches rejects
every tag-triggered release. Check it when onboarding a repository.

## 8. Credentials

The release automation reuses what the organisation already has. Nothing here needs a new token.

| Need | Existing credential | Where it is documented |
|---|---|---|
| Cross-repository reads, dispatch, `gh pr merge --admin` in the conductor and pin refresh | `ORG_RECONCILE_PAT` org secret | `conxian-tenant0-access/PAT_ROTATION.md` |
| Opening the release pull request and pushing the version commit | `RELEASE_PLEASE_TOKEN` where it exists, else the workflow `GITHUB_TOKEN` | this document, §7 |
| Signing release artifacts | none — Sigstore keyless via `id-token: write` | `release-standard.yml` |
| Registry publish | `CARGO_REGISTRY_TOKEN` / `NPM_TOKEN` repository secrets, unchanged | each repository |

`ORG_RECONCILE_PAT` is the org PAT. The organisation rejects classic PATs older than 30 days, so
rotation is a standing task, not a one-off. A second org token would double that task and give the
org two credentials to revoke in an incident, so do not mint one.

Release signing needs no vault entry: keyless signing binds the artifact to the workflow identity.
If a repository ever needs a long-lived signing key, it belongs in the sealed vault
(`conxian-tenant0-access`, see `docs/VAULT_ONBOARDING.md`), not in a new repository secret.
