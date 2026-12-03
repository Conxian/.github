import importlib.util
import json
import os
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "rollback_app_platform", Path(__file__).parent / "rollback_app_platform.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

DEPLOYMENTS = [
    {"id": "cur", "phase": "ACTIVE", "previous_deployment_id": "prev"},
    {"id": "prev", "phase": "SUPERSEDED", "previous_deployment_id": "older"},
    {"id": "older", "phase": "SUPERSEDED", "previous_deployment_id": None},
]


class PickTargetTests(unittest.TestCase):
    def test_default_is_the_deployment_the_active_one_replaced(self):
        self.assertEqual(MODULE.pick_target(DEPLOYMENTS), "prev")

    def test_explicit_target_wins(self):
        self.assertEqual(MODULE.pick_target(DEPLOYMENTS, "older"), "older")

    def test_no_active_deployment_is_an_error(self):
        with self.assertRaises(MODULE.RollbackError):
            MODULE.pick_target([{"id": "x", "phase": "SUPERSEDED"}])

    def test_active_without_predecessor_is_an_error(self):
        with self.assertRaises(MODULE.RollbackError):
            MODULE.pick_target([{"id": "x", "phase": "ACTIVE", "previous_deployment_id": None}])

    def test_self_reference_is_rejected(self):
        """The platform must never be asked to roll back to the deployment that is running."""
        with self.assertRaises(MODULE.RollbackError):
            MODULE.pick_target([{"id": "x", "phase": "ACTIVE", "previous_deployment_id": "x"}])


class BuiltCommitTests(unittest.TestCase):
    def test_prefers_the_named_component(self):
        dep = {"services": [
            {"name": "redis", "source_commit_hash": "r" * 40},
            {"name": "nexus", "source_commit_hash": "n" * 40},
        ]}
        self.assertEqual(MODULE.built_commit(dep, "nexus"), "n" * 40)

    def test_falls_back_to_any_component_with_a_commit(self):
        dep = {"services": [{"name": "redis", "source_commit_hash": "r" * 40}]}
        self.assertEqual(MODULE.built_commit(dep, "nexus"), "r" * 40)

    def test_no_commit_at_all_is_an_error(self):
        with self.assertRaises(MODULE.RollbackError):
            MODULE.built_commit({"services": [{"name": "redis"}]})


class IdentityTests(unittest.TestCase):
    """assert_identity is what turns "the platform says active" into "the service is right"."""

    def serve(self, payload, status=200):
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):  # noqa: N802
                body = json.dumps(payload).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        return f"http://127.0.0.1:{server.server_port}/health"

    def test_matching_identity_passes(self):
        url = self.serve({"status": "ok", "service": "conxian-nexus"})
        MODULE.assert_identity(url, "conxian-nexus")

    def test_healthy_status_also_passes(self):
        url = self.serve({"status": "healthy", "service": "conxian-business"})
        MODULE.assert_identity(url, "conxian-business")

    def test_wrong_identity_fails(self):
        url = self.serve({"status": "ok", "service": "something-else"})
        with self.assertRaises(MODULE.RollbackError):
            MODULE.assert_identity(url, "conxian-nexus")

    def test_unhealthy_status_fails(self):
        url = self.serve({"status": "unhealthy"})
        with self.assertRaises(MODULE.RollbackError):
            MODULE.assert_identity(url, None)

    def test_unreachable_endpoint_fails(self):
        with self.assertRaises(MODULE.RollbackError):
            MODULE.assert_identity("http://127.0.0.1:1/health", None)


class CredentialTests(unittest.TestCase):
    def test_refuses_without_a_token(self):
        """A rollback attempt with no credential must not be reported as a rollback."""
        import os
        saved = os.environ.pop("DO_API_TOKEN", None)
        try:
            self.assertEqual(MODULE.main(["--app-id", "x"]), 2)
        finally:
            if saved is not None:
                os.environ["DO_API_TOKEN"] = saved


class PinTests(unittest.TestCase):
    """A pinned app blocks every later deployment, so skip_pin must be the default."""

    def run_with_fake_api(self, extra_args):
        calls = []

        def fake(token, method, path, body=None, timeout=30):
            calls.append((method, path, body))
            if path.startswith("/apps/x/deployments?"):
                return {"deployments": DEPLOYMENTS}
            if path.endswith("/rollback/validate"):
                return {"valid": True, "warnings": []}
            if path.endswith("/rollback"):
                return {"deployment": {"id": "new"}}
            if "/deployments/" in path:
                return {"deployment": {
                    "id": "new", "phase": "ACTIVE",
                    "services": [{"name": "nexus", "source_commit_hash": "a" * 40}],
                }}
            return {}

        saved = MODULE.api_call
        MODULE.api_call = fake
        os.environ["DO_API_TOKEN"] = "test-token"
        try:
            code = MODULE.main(["--app-id", "x"] + extra_args)
        finally:
            MODULE.api_call = saved
            os.environ.pop("DO_API_TOKEN", None)
        return code, calls

    def test_default_skips_the_pin(self):
        code, calls = self.run_with_fake_api([])
        self.assertEqual(code, 0)
        body = next(c[2] for c in calls if c[1].endswith("/rollback"))
        self.assertTrue(body["skip_pin"])

    def test_pin_flag_turns_the_pin_on(self):
        code, calls = self.run_with_fake_api(["--pin"])
        self.assertEqual(code, 0)
        body = next(c[2] for c in calls if c[1].endswith("/rollback"))
        self.assertFalse(body["skip_pin"])

    def test_rolls_back_to_the_previous_deployment_by_default(self):
        _, calls = self.run_with_fake_api([])
        body = next(c[2] for c in calls if c[1].endswith("/rollback"))
        self.assertEqual(body["deployment_id"], "prev")

    def test_refuses_when_validation_says_invalid(self):
        def fake(token, method, path, body=None, timeout=30):
            if path.startswith("/apps/x/deployments?"):
                return {"deployments": DEPLOYMENTS}
            if path.endswith("/rollback/validate"):
                return {"valid": False}
            raise AssertionError(f"must not reach {path} after an invalid validation")

        saved = MODULE.api_call
        MODULE.api_call = fake
        os.environ["DO_API_TOKEN"] = "test-token"
        try:
            code = MODULE.main(["--app-id", "x"])
        finally:
            MODULE.api_call = saved
            os.environ.pop("DO_API_TOKEN", None)
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
