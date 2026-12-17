# Dependency Alignment

One gate for every repository. The policy lives in this action; repositories
carry only their own baseline data.

## What it checks

- A new duplicate package appears in `Cargo.lock` without a baseline entry.
- A known duplicate gains a new version.
- A signing/key-handling package leaves its approved version boundary.
- Two versions of a first-party package resolve at once without a recorded
  exception.
- `bitcoin` leaves the stable `0.32.x` line (0.33 is beta-only upstream).

The baseline records a default version, a reason, and a removal condition for
every duplicate. The default is the newest version that resolves all open
issues, not the newest published version.

## Why one action

Copying the script into each repository would create competing gates with
different rules. This action is the single implementation. Repositories supply
`scripts/dependency_alignment_baseline.json` as data.

Existing gates stay separate and complementary:

- `dependency-review` checks licences and vulnerabilities in the diff.
- `cargo-audit` checks RustSec advisories.
- This gate checks duplicate versions and signing boundaries.

## Adopt

1. Generate the baseline from the repository lockfile:

   ```bash
   python3 verify_dependency_alignment.py --write-baseline
   ```

2. Review the new `scripts/dependency_alignment_baseline.json`. Add a specific
   reason and removal condition where the generic text is not accurate.

3. Call the reusable workflow from the repository CI:

   ```yaml
   jobs:
     dependency-alignment:
       uses: Conxian/.github/.github/workflows/dependency-alignment.yml@<full-sha>
       with:
         baseline: scripts/dependency_alignment_baseline.json
   ```

   Or call the action directly after `actions/checkout`:

   ```yaml
   - uses: Conxian/.github/actions/dependency-alignment@<full-sha>
     with:
       baseline: scripts/dependency_alignment_baseline.json
   ```

4. Pin the action or workflow to a full commit SHA. Do not use `@main`.

## First-party packages

`lib-conxian-core` and `conxius-enclave-sdk` are published by this organisation,
so their version moves on every release. Pinning it here failed every release PR
of the package itself — the gate compared the new version against the last
released one. The gate therefore does not pin them.

What it still enforces is that a consumer does not silently resolve two of
them. A deliberate compatibility contract (for example, publishing against
`2.0.17` while development tracks `2.1.0`) must be recorded in the repository
baseline, both as a duplicate in `packages` and in `crypto_allow`.

## Per-repo crypto exceptions

A baseline may record a documented compatibility contract:

```json
{
  "crypto_allow": {
    "conxius-enclave-sdk": ["2.0.17"]
  }
}
```

The exception applies only to that repository. Record why and when it will be
removed in the baseline entry. Do not add the version to the global action.

## When the check fails

- A new duplicate: add it to the baseline with an owner and a removal
  condition, or remove the duplicate by upgrading the parent crate.
- A new version of a known duplicate: update the baseline only after deciding
  whether the new version should become the default.
- A crypto boundary change: update the policy here, not in the caller repo.

Do not add a second dependency-alignment script to a repository. Change this
action and let every consumer inherit the change.
