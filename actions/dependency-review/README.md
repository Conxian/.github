# Estate dependency and licence review

One definition of the dependency-review policy for every Conxian repository: fail on `high`
severity advisories and deny `GPL-2.0`, `GPL-3.0`, `LGPL-2.1`, `LGPL-3.0` and `AGPL-3.0`.

## Use it

```yaml
name: Dependency Review
on:
  pull_request:
    types: [opened, synchronize, reopened, ready_for_review]
permissions:
  contents: read
jobs:
  dependency-review:
    runs-on: ubuntu-latest
    steps:
      - uses: Conxian/.github/actions/dependency-review@<commit-sha>
```

Do not copy `deny-licenses` into the caller. If a repository needs a different severity
threshold, pass `fail-on-severity` — the licence set is not an input.

## Keeping consumers current

Pin by commit SHA. `conxian-business` runs
`scripts/verify_licence_policy_conformance.py`, which fails when a consumer pins a revision
whose policy differs from `main` here. Bump the pin in the same change that alters the policy.
