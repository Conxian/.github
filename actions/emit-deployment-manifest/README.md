# `emit-deployment-manifest`

Emits the `deployment-manifest` and `verification-result` instances that the PaaS contract
spine expects after a deploy. The schemas are owned by `conxius-platform/schemas`.

## Usage

```yaml
      - name: Emit the deployment manifest and verification result
        uses: Conxian/.github/actions/emit-deployment-manifest@<40-character-sha>
        with:
          repo: ${{ github.repository }}
          service: labs-site
          version: ${{ steps.version.outputs.value }}
          commit-sha: ${{ github.sha }}
          trigger: push
          artifact: ${{ runner.temp }}/site.tar
          artifact-type: static-site
          artifact-name: conxian-labs-site
          artifact-reference: "digitalocean-app <app-id> deployment <deployment-id>"
          checks: |
            deploy-active=passed
            live-http-200=passed
          evidence-uri: ${{ github.server_url }}/${{ github.repository }}/actions/runs/${{ github.run_id }}
```

## Pin by SHA, never by branch

`uses: ...@main` would let a change to this repository alter what every deploying repository
records. Pin the full commit SHA, and treat a bump as a reviewed change.

## What it will not do

- It will not write anything unless every check is `passed`. A failed deploy cannot be
  recorded as a successful one.
- It does not read secrets, take a token, or contact the network. It hashes a local artifact
  and writes two files.
- It does not publish. The caller commits the output to its own `deployment-manifests`
  branch; consumers read that branch anonymously over HTTPS, so no cross-repository
  credential is involved in either direction.

## Checks must be real

The action records what it is told. Pass a check only when the step that performs it has
already run and succeeded in the same job — a manifest is evidence, and a check that was
never executed is a false record.

## Tests

```bash
python3 -m unittest discover -s actions/emit-deployment-manifest -p 'test_*.py'
```
