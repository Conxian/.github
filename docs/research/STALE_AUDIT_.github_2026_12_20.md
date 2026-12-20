# Stale-claim audit — .github (session 12 of 16)

> **Date:** 2026-12-20 | **Commit:** `6ed09e4` | **Method:** governance docs vs repository state
> **Scope:** `README.MD`, `repository-taxonomy.md`, `profile/README.md`, `docs/**`, `SECURITY.md`
> **Excluded by design:** dated snapshots (`docs/public-repo-control-matrix.md`, 2026-07-25),
> `ontology/generated/**`.

## Verdicts

| # | Claim | Source | Evidence | Verdict | Action |
|:--|:---|:---|:---|:---|:---|
| 1 | "`conxian.github.io` … is archived; its Pages surface is retired" | `README.MD` | API `archived=false`; Pages live; site returns **HTTP 200** | **False** | Corrected |
| 2 | "`conxian.github.io` is archived and is not a current documentation hub" | `README.MD` | Same | **False** | Corrected |
| 3 | "archived 2026-11-01; the org Pages surface is retired" | `repository-taxonomy.md` | Same | **False** | Corrected |
| 4 | "Latest GitHub Release: v0.2.5" (platform) | `docs/public-repo-control-matrix.md` | Explicit "Snapshot: 2026-07-25" | Historical | Left as-is |
| 5 | "`2.0.17` while development tracks `2.1.0`" | `actions/dependency-alignment/README.md` | Example of a documented compatibility contract | Accurate | — |
| 6 | Rolling `main`-only security support | `SECURITY.md` | Repo publishes no versioned releases | Accurate | — |

## Fixed in this PR

- `README.MD`: replaced both "archived / Pages retired" statements with the verified live
  state (`https://conxian.github.io`, HTTP 200 on 2026-12-20).
- `repository-taxonomy.md`: `conxian.github.io` recorded as a live documentation index, with
  `conxian-labs-site` still the production corporate surface.

## Next session

`.github-private` (L4 governance). Then `conxian-tenant0-access`,
`dual-spiral-research-extension`, `governance-provider`.
