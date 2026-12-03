#!/usr/bin/env python3
"""Roll a DigitalOcean App Platform app back to a previous deployment.

SOP-05 requires a rollback path alongside the deploy itself. This implements one, and it
exists because the platform's default is a trap: `POST /v2/apps/{app}/rollback` **pins** the
app to the rollback deployment, which silently blocks every later deployment -- manual and
auto-deploy -- until the rollback is committed or reverted. An un-pinned rollback that
disables the pipeline is not a recovery, it is a second incident. So `skip_pin` defaults to
true here.

Order matters and is deliberate:

1. Resolve the target. Default is the deployment the current one replaced, taken from the
   platform's own `previous_deployment_id` chain rather than guessed from list order.
2. Validate first (`/rollback/validate`). The platform rejects unsuitable targets -- rolling
   back *to* the currently active deployment fails with `incompatible_phase` -- and reports
   warnings before anything changes.
3. Roll back with the pin skipped.
4. Wait for the new deployment to become active.
5. Read the commit the platform built, and assert the live identity.

Nothing is recorded unless all of that succeeds; the caller emits the manifest.

Usage:
    python3 rollback_app_platform.py --app-id ... --health-url ... --expect-service ...
    python3 rollback_app_platform.py --app-id ... --deployment-id <target>

Exit codes: 0 rolled back and verified, 2 refused or failed.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request

API = "https://api.digitalocean.com/v2"
ACTIVE = "ACTIVE"
TERMINAL_BAD = {"ERROR", "CANCELED", "SUPERSEDED"}


class RollbackError(Exception):
    """The rollback was refused, or could not be verified."""


def api_call(token: str, method: str, path: str, body: dict | None = None, timeout: int = 30):
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(
        f"{API}{path}",
        method=method,
        data=data,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "conxian-rollback",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310
            return json.loads(response.read() or b"{}")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode(errors="replace")[:400]
        raise RollbackError(f"{method} {path} -> HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RollbackError(f"{method} {path} -> unreachable: {exc.reason}") from exc


def pick_target(deployments: list[dict], explicit: str | None = None) -> str:
    """The deployment to roll back to.

    Default is the one the active deployment replaced, per the platform's own chain. A
    deployment cannot be rolled back to itself, and rolling back to a superseded
    deployment is what "previous" means.
    """
    if explicit:
        return explicit
    active = next((d for d in deployments if d.get("phase") == ACTIVE), None)
    if active is None:
        raise RollbackError("no active deployment to roll back from")
    previous = active.get("previous_deployment_id")
    if not previous:
        raise RollbackError(
            f"the active deployment {active.get('id')} records no previous deployment; "
            "pass --deployment-id explicitly"
        )
    if previous == active.get("id"):
        raise RollbackError("the platform reported the active deployment as its own predecessor")
    return previous


def built_commit(deployment: dict, component: str | None = None) -> str:
    """The commit the platform built for this deployment, per component."""
    services = deployment.get("services") or []
    candidates = [s for s in services if s.get("source_commit_hash")]
    if component:
        preferred = [s for s in candidates if s.get("name") == component]
        if preferred:
            return preferred[0]["source_commit_hash"]
    if not candidates:
        raise RollbackError("the deployment reports no source commit for any component")
    return candidates[0]["source_commit_hash"]


def wait_for_active(token: str, app_id: str, deployment_id: str, attempts: int, delay: int) -> dict:
    for i in range(1, attempts + 1):
        doc = api_call(token, "GET", f"/apps/{app_id}/deployments/{deployment_id}")
        deployment = doc["deployment"]
        phase = deployment.get("phase")
        print(f"deployment {deployment_id} phase: {phase} ({i}/{attempts})")
        if phase == ACTIVE:
            return deployment
        if phase in TERMINAL_BAD:
            raise RollbackError(f"the rollback deployment ended {phase}")
        time.sleep(delay)
    raise RollbackError(f"the rollback deployment did not become active within {attempts * delay}s")


def assert_identity(health_url: str, expect_service: str | None, timeout: int = 20) -> None:
    request = urllib.request.Request(health_url, headers={"User-Agent": "conxian-rollback"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310
            body = json.loads(response.read())
    except Exception as exc:  # noqa: BLE001 - any failure here is a failed rollback
        raise RollbackError(f"{health_url} did not answer: {exc}") from exc
    status = body.get("status")
    if status not in ("ok", "healthy"):
        raise RollbackError(f"{health_url} reports status {status!r}")
    if expect_service and body.get("service") != expect_service:
        raise RollbackError(
            f"{health_url} identifies as {body.get('service')!r}, expected {expect_service!r}"
        )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--app-id", required=True)
    ap.add_argument("--deployment-id", default=None, help="target; defaults to the previous deployment")
    ap.add_argument("--component", default=None, help="component whose commit to report")
    ap.add_argument("--health-url", default=None)
    ap.add_argument("--expect-service", default=None)
    ap.add_argument("--pin", action="store_true", help="pin the app to the rollback (blocks future deploys)")
    ap.add_argument("--attempts", type=int, default=60)
    ap.add_argument("--delay", type=int, default=10)
    args = ap.parse_args(argv)

    token = os.environ.get("DO_API_TOKEN", "").strip()
    if not token:
        print("error: DO_API_TOKEN is empty; refusing to attempt a rollback without a credential", file=sys.stderr)
        return 2

    try:
        listing = api_call(token, "GET", f"/apps/{args.app_id}/deployments?per_page=20")
        target = pick_target(listing.get("deployments", []), args.deployment_id)
        print(f"rollback target: {target}")

        validation = api_call(
            token, "POST", f"/apps/{args.app_id}/rollback/validate", {"deployment_id": target}
        )
        if not validation.get("valid", False):
            raise RollbackError(f"the platform refuses this rollback: {json.dumps(validation)[:400]}")
        warnings = validation.get("warnings") or []
        for warning in warnings:
            print(f"warning: {warning}")
        print(f"validation: valid ({len(warnings)} warning(s))")

        created = api_call(
            token,
            "POST",
            f"/apps/{args.app_id}/rollback",
            {"deployment_id": target, "skip_pin": not args.pin},
        )
        deployment_id = created["deployment"]["id"]
        print(f"rollback deployment: {deployment_id} (pin {'on' if args.pin else 'skipped'})")

        deployment = wait_for_active(token, args.app_id, deployment_id, args.attempts, args.delay)
        commit = built_commit(deployment, args.component)
        print(f"platform built: {commit}")

        if args.health_url:
            assert_identity(args.health_url, args.expect_service)
            print("health ok")
    except RollbackError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    print(f"rolled back to {target} via {deployment_id}")
    print(f"deployment-id={deployment_id}")
    print(f"commit-sha={commit}")
    print(f"target-deployment-id={target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
