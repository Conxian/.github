# Ruleset truth: what each repository actually enforces

Measured 2026-12-25. Every row is a read-back from the GitHub rulesets API, not an
inference from a check being green or red. Repository documentation across the org has
repeatedly described an intended gate as though it were the live one; this file exists so
there is one place to check instead.

## How to re-read it

```bash
# both a fine-grained token with ruleset read and a classic PAT work
gh api repos/Conxian/<repo>/rulesets --jq '.[] | "\(.id) \(.name)"'
gh api repos/Conxian/<repo>/rulesets/<id>
```

Ruleset reads for the **three private repositories return 403** with the credentials
available on 2026-12-25, so their gate state is *unverified* here — not absent. Do not
record them as having no protection.

## Why this file exists

`Enforce branch promotion rules` is an Actions job. Documentation in at least four
repositories stated it as *the* promotion gate. It is a required context in **two**
repositories and in none of the product repositories, where the gate is CircleCI plus the
two security integrations:

```
ci/circleci: verify | ci/circleci: tests | ci/circleci: promotion-policy
GitGuardian Security Checks | Socket Security: Pull Request Alerts
```

The distinction matters in both directions. An operator who waits for the Actions job in a
product repository waits for a check that is never produced. An operator who reads a red
Actions lane as a blocked gate will think merges are blocked when the CircleCI lane is
green — which is exactly what a GitHub Actions billing lock produces, since every job then
fails at step 0 while CircleCI keeps working.

## Active rulesets by repository

`~DEFAULT_BRANCH` is GitHub's own notation for the repository's default branch.

The bypass column was re-read after the 2026-12-25 narrowing, so it shows
`OrganizationAdmin` on rulesets that carry required checks, and `none` on every
ruleset that does not.

| Repository | Ruleset (id) | Refs | Required contexts | Bypass |
|---|---|---|---|---|
| `.github` | `main` (23017158) | `~DEFAULT_BRANCH` | none | none |
| `.github` | `main-required-checks` (29666826) | `~DEFAULT_BRANCH` | `lint-and-format`, `governance-and-security`, `security`, `test`, `toolchain-guard`, `Enforce branch promotion rules`, `codeowners-gate`, `deployment-manifest-action`, `docs-link-check-action`, `governance-checklist`, `guard`, `rollback-action`, `sensitive-files` | OrganizationAdmin/— `pull_request` |
| `conxian-gateway` | `codeql-required-staged-main` (29703571) | `~DEFAULT_BRANCH`, `staged` | `ci/circleci: test`, `ci/circleci: js-tests`, `GitGuardian Security Checks`, `Socket Security: Pull Request Alerts` | OrganizationAdmin/— `pull_request` |
| `conxian-gateway` | `main` (23017152) | `~DEFAULT_BRANCH`, `staged`, `dev` | none | none |
| `conxian-gateway` | `main-required-checks` (29666831) | `~DEFAULT_BRANCH`, `staged`, `dev` | `ci/circleci: test`, `ci/circleci: js-tests`, `GitGuardian Security Checks`, `Socket Security: Pull Request Alerts` | OrganizationAdmin/— `pull_request` |
| `conxian-gateway` | `main-required-extras` (29454430) | `main` | `ci/circleci: test`, `ci/circleci: js-tests`, `GitGuardian Security Checks`, `Socket Security: Pull Request Alerts` | OrganizationAdmin/— `pull_request` |
| `conxian-gateway` | `release-tags` (28383973) | `refs/tags/v*` | none | none |
| `conxian-labs-site` | `dev` (29454253) | `dev` | `ci/circleci: verify`, `ci/circleci: tests`, `GitGuardian Security Checks`, `Socket Security: Pull Request Alerts`, `ci/circleci: promotion-policy` | OrganizationAdmin/— `pull_request` |
| `conxian-labs-site` | `main` (23017156) | `~DEFAULT_BRANCH` | none | none |
| `conxian-labs-site` | `main-required-checks` (29666829) | `~DEFAULT_BRANCH` | `ci/circleci: verify`, `ci/circleci: tests`, `GitGuardian Security Checks`, `Socket Security: Pull Request Alerts`, `ci/circleci: promotion-policy` | OrganizationAdmin/— `pull_request` |
| `conxian-labs-site` | `release-tags` (28383986) | `refs/tags/v*` | none | none |
| `conxian-labs-site` | `staged` (29454254) | `staged` | `ci/circleci: verify`, `ci/circleci: tests`, `GitGuardian Security Checks`, `Socket Security: Pull Request Alerts`, `ci/circleci: promotion-policy` | OrganizationAdmin/— `pull_request` |
| `conxian-nexus` | `dev` (24836870) | `dev` | none | none |
| `conxian-nexus` | `dev-required-checks` (29666835) | `dev` | `ci/circleci: test`, `GitGuardian Security Checks`, `Socket Security: Pull Request Alerts` | OrganizationAdmin/— `pull_request` |
| `conxian-nexus` | `main` (19543903) | `~DEFAULT_BRANCH` | none | none |
| `conxian-nexus` | `main-required-checks` (29666837) | `~DEFAULT_BRANCH` | `ci/circleci: test`, `GitGuardian Security Checks`, `Socket Security: Pull Request Alerts` | OrganizationAdmin/— `pull_request` |
| `conxian-nexus` | `release-tags` (28383979) | `refs/tags/v*` | none | none |
| `conxian-nexus` | `staged` (29454255) | `staged` | `ci/circleci: test`, `GitGuardian Security Checks`, `Socket Security: Pull Request Alerts` | OrganizationAdmin/— `pull_request` |
| `conxian-org-site` | `main` (24270231) | `main` | none | none |
| `conxian-org-site` | `main-required-checks` (29666843) | `main` | `Analyze (actions)`, `Analyze (javascript-typescript)`, `Build & Validate Astro Site`, `GitGuardian Security Checks`, `Gitleaks Security Scan`, `Socket Security: Pull Request Alerts`, `Enforce branch promotion rules`, `dependency-review`, `guard` | OrganizationAdmin/— `pull_request` |
| `conxian_market` | `dev` (28371599) | `dev` | `ci/circleci: verify`, `ci/circleci: tests`, `GitGuardian Security Checks`, `Socket Security: Pull Request Alerts` | OrganizationAdmin/— `pull_request` |
| `conxian_market` | `main` (23017154) | `~DEFAULT_BRANCH`, `staged` | none | none |
| `conxian_market` | `main-required-checks` (29666841) | `~DEFAULT_BRANCH`, `staged` | `ci/circleci: verify`, `ci/circleci: tests`, `GitGuardian Security Checks`, `Socket Security: Pull Request Alerts` | OrganizationAdmin/— `pull_request` |
| `conxian_market` | `main-required-extras` (29454437) | `main` | `ci/circleci: verify`, `ci/circleci: tests`, `GitGuardian Security Checks`, `Socket Security: Pull Request Alerts` | OrganizationAdmin/— `pull_request` |
| `conxian_market` | `release-tags` (28383984) | `refs/tags/v*` | none | none |
| `conxius-enclave-sdk` | `main` (28337542) | `~DEFAULT_BRANCH` | none | none |
| `conxius-enclave-sdk` | `main-required-checks` (29666838) | `~DEFAULT_BRANCH` | `ci/circleci: test`, `GitGuardian Security Checks`, `Socket Security: Pull Request Alerts` | OrganizationAdmin/— `pull_request` |
| `conxius-enclave-sdk` | `release-tags` (28383978) | `refs/tags/v*` | none | none |
| `conxius-enclave-sdk` | `staged-dev` (24272283) | `staged`, `dev` | none | none |
| `conxius-enclave-sdk` | `staged-dev-required-checks` (29666840) | `staged`, `dev` | `ci/circleci: test`, `GitGuardian Security Checks`, `Socket Security: Pull Request Alerts` | OrganizationAdmin/— `pull_request` |
| `conxius-enclave-sdk` | `staged-required-extras` (29454445) | `staged` | `ci/circleci: test`, `GitGuardian Security Checks`, `Socket Security: Pull Request Alerts` | OrganizationAdmin/— `pull_request` |
| `conxius-platform` | `dev` (28371598) | `dev` | `ci/circleci: verify`, `ci/circleci: tests`, `ci/circleci: gates`, `GitGuardian Security Checks`, `Socket Security: Pull Request Alerts` | OrganizationAdmin/— `pull_request` |
| `conxius-platform` | `main` (18509165) | `main`, `staged` | none | none |
| `conxius-platform` | `main-required-checks` (29664366) | `main`, `staged` | `ci/circleci: verify`, `ci/circleci: tests`, `ci/circleci: gates`, `GitGuardian Security Checks`, `Socket Security: Pull Request Alerts` | OrganizationAdmin/— `pull_request` |
| `conxius-platform` | `main-required-extras` (29454453) | `main` | `ci/circleci: verify`, `ci/circleci: tests`, `ci/circleci: gates`, `GitGuardian Security Checks`, `Socket Security: Pull Request Alerts` | OrganizationAdmin/— `pull_request` |
| `conxius-platform` | `release-branches` (28386645) | `release/**` | `ci/circleci: verify`, `ci/circleci: tests`, `ci/circleci: gates`, `GitGuardian Security Checks`, `Socket Security: Pull Request Alerts` | OrganizationAdmin/— `pull_request` |
| `conxius-platform` | `release-tags` (28383982) | `refs/tags/v*` | none | user/41502979 `always` |
| `conxius-wallet` | `dev` (24837020) | `dev` | `ci/circleci: verify`, `ci/circleci: tests`, `GitGuardian Security Checks`, `Socket Security: Pull Request Alerts` | OrganizationAdmin/— `pull_request` |
| `conxius-wallet` | `main` (23017150) | `~DEFAULT_BRANCH`, `staged` | none | none |
| `conxius-wallet` | `main-codeql-required-checks` (29666828) | `~DEFAULT_BRANCH` | `ci/circleci: verify`, `ci/circleci: tests`, `GitGuardian Security Checks`, `Socket Security: Pull Request Alerts` | OrganizationAdmin/— `pull_request` |
| `conxius-wallet` | `main-required-checks` (29666827) | `~DEFAULT_BRANCH`, `staged` | `ci/circleci: verify`, `ci/circleci: tests`, `GitGuardian Security Checks`, `Socket Security: Pull Request Alerts` | OrganizationAdmin/— `pull_request` |
| `conxius-wallet` | `release-tags` (28383983) | `refs/tags/v*` | none | none |
| `dual-spiral-research-extension` | — | — | no active rulesets | — |
| `governance-provider` | `main` (28461842) | `~DEFAULT_BRANCH` | none | none |
| `lib-conxian-core` | `main` (23017153) | `~DEFAULT_BRANCH`, `staged`, `dev` | none | none |
| `lib-conxian-core` | `main-required-checks` (29666833) | `~DEFAULT_BRANCH`, `staged`, `dev` | `ci/circleci: test`, `GitGuardian Security Checks`, `Socket Security: Pull Request Alerts` | OrganizationAdmin/— `pull_request` |
| `lib-conxian-core` | `release-tags` (28383980) | `refs/tags/v*` | none | none |

## What the table shows

1. **Every ruleset that carries required checks also carries a bypass actor.** 25 active
   rulesets carry required checks and **0** of them are bypass-free. A repository admin can
   therefore merge with a required check red. Since 2026-12-25 the actor is `OrganizationAdmin`
   only — no repository role and no automation identity holds it — and the 13 rulesets that
   carry no required checks were stripped of bypass entirely, so the pull request requirement
   and the force-push ban are hard on those refs. `conxius-platform` declares an invariant against
   exactly this and its own verifier exits 1 on it (Conxian/conxius-platform#1940).
2. **`dual-spiral-research-extension` has no active rulesets** — no required checks, no
   force-push protection, no deletion protection.
3. **`governance-provider` has review protection only** — a `pull_request` rule with no required
   checks and no bypass actor.
4. **One ruleset grants a single user `always` bypass** (`conxius-platform` `release-tags`,
   user id `41502979`, which is @botshelomokoka — the owner). `always` is the strongest bypass
   mode; it is scoped to `refs/tags/v*`.
5. **The required context sets are consistent within a repository but not across the org.**
   CircleCI job names differ (`test`, `tests`, `verify`, `gates`, `js-tests`), so a context
   cannot be assumed to exist in another repository.

## Related measurement facts

- **Billing usage.** `GET /users/{u}/settings/billing/actions` and
  `GET /orgs/{o}/settings/billing/actions` return **410 Gone**. The working endpoint is
  `GET /organizations/{org}/settings/billing/usage`, which needs `admin:org`.
- **Projects v2.** A fine-grained token scoped to repository permissions cannot read
  organization projects (`Resource not accessible by integration`). Use a classic token with
  `project` scope.

## Rule for anyone editing this file

Re-read the API before changing a row, and record the date. Do not add a row from memory, and
do not mark a private repository as unprotected because a read failed — write *unverified*.
