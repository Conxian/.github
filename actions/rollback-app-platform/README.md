# `rollback-app-platform`

Rolls a DigitalOcean App Platform app back to a previous deployment and verifies the result.
This is the rollback path SOP-05 requires, next to the deploy that produces the manifest.

## Usage

```yaml
      - name: Roll back
        id: rollback
        uses: Conxian/.github/actions/rollback-app-platform@<40-character-sha>
        with:
          app-id: f344a9c0-9a69-40bc-b407-5f6fe0a237a2
          api-token: ${{ secrets.DIGITAL_OCEAN_API_KEY }}
          component: nexus
          health-url: https://nexus.conxian.org/health
          expect-service: conxian-nexus
```

Outputs `deployment-id`, `commit-sha` and `target-deployment-id` so the caller can emit a
manifest for the rollback with the commit the platform actually built.

## The pin, which is the reason this exists

`POST /v2/apps/{app}/rollback` **pins the app to the rollback deployment** by default. While
pinned, every new deployment is blocked — manual and auto-deploy — until the rollback is
committed or reverted. A rollback that quietly disables the pipeline is a second incident,
so this action sends `skip_pin: true` unless `pin: true` is passed deliberately.

## It refuses before it changes anything

- Target defaults to the deployment the active one replaced, from the platform's own
  `previous_deployment_id` chain. It refuses if the active deployment records none, or if the
  platform reports the active deployment as its own predecessor.
- It calls `/rollback/validate` first and stops when the platform says the rollback is
  unsuitable. Rolling back *to* the currently active deployment fails there with
  `incompatible_phase`, which is the correct behaviour.
- It verifies the live identity after the rollback, not just the deployment phase.

## Pin by SHA

`@main` would let a change here alter what every repository does during an incident. Pin the
full commit SHA.

## Tests

```bash
python3 -m unittest discover -s actions/rollback-app-platform -p 'test_*.py'
```
