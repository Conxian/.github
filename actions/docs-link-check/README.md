# `docs-link-check`

Fails a build when a relative link in the documentation points at a file that no longer
exists. Renaming or moving a record is normal; leaving every link that pointed at it dangling
is not, and nothing notices without this.

## Usage

```yaml
      - uses: Conxian/.github/actions/docs-link-check@<40-character-sha>
        with:
          docs-dir: docs
          exceptions-path: ops/doc-link-exceptions.json
```

Pin by commit SHA — a branch reference would let a change here alter what every repository
enforces.

## What it does and does not check

| Case | Result |
|---|---|
| `[x](./present.md)` | passes |
| `[x](./renamed.md)` where the file is gone | **fails** unless recorded |
| `[x](https://example.com)` / `[x](#anchor)` / `mailto:` | skipped |
| `[x](../conxian-gateway/README.md)` into a declared submodule | skipped — a plain checkout has no submodule content |
| recorded in the exceptions file | passes, and reported `STALE` once it resolves again |

No network calls. External URL liveness is a separate problem (rate limits, transient 5xx)
and is not attempted here.

## The exceptions file

```json
{
  "exceptions": [
    { "link": "docs/OLD.md -> ./MOVED.md", "reason": "pre-existing when the gate was added", "tracking": "owner/repo#123" }
  ]
}
```

Keys are `<path relative to repo root> -> <link target>`. Generate the current set with
`report: true`, then review each entry before recording it — the point is a counted debt with
an owner, not a silencer.

## Tests

```bash
python3 -m unittest discover -s actions/docs-link-check -p 'test_*.py'
```
