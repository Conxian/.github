# Release checklist (`staged → main`)

Copy this into the promotion PR body. A promotion PR without it is rejected by the merge gate.

```markdown
<!-- RELEASE-CHECKLIST -->

### Release checklist

- [ ] **Scope.** The diff contains only what the release notes claim. No drive-by refactors.
- [ ] **Tests.** Full CI green on the candidate SHA: build, test, lint, coverage, security.
- [ ] **Docs.** README badge, status line, dependency examples and any version table match the new version.
- [ ] **Changelog.** `CHANGELOG.md` has a dated section for the version, in Keep a Changelog form.
- [ ] **Manifests.** Exactly one authoritative version manifest agrees with the tag; internal
      dependency pins on this repository's own packages are updated.
- [ ] **Residue.** No `stub`, `placeholder`, `changeme`, `TODO(release)` or scratch files in the diff.
- [ ] **Rollback.** The previous tag is recorded below and is still installable.
- [ ] **Consumers.** Every first-party consumer of a breaking change is either updated or its pin is
      intentionally held back, and that is stated below.

Previous version: `vX.Y.Z`
Breaking changes: none | <list>
Consumers affected: none | <repo: action>
```

## Why each line exists

| Line | What it prevents |
|---|---|
| Scope | a release that ships something nobody reviewed under a "release" label |
| Tests | the tag becoming the first place a failure is discovered |
| Docs | consumers pinning a version the README still calls unreleased |
| Changelog | release notes that are empty or invented at tag time |
| Manifests | a tag that disagrees with the package metadata |
| Residue | scaffolding reaching a published artifact |
| Rollback | discovering after the fact that the previous version cannot be reinstalled |
| Consumers | a breaking change landing without its dependants |

## Machine enforcement

`release-standard.yml` enforces the manifest, changelog and ancestry lines at tag time. The rest are
enforced by review. The conductor's readiness report flags a repository whose last release is older
than its cadence, which is the symptom of a checklist that is being skipped.
