"""Unit tests for the openness gate. Run: python3 -m unittest discover -s scripts/tests -p 'test_*.py' -v"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import verify_openness as gate


class OpennessGateTests(unittest.TestCase):
    def scan(self, path, text, prev=""):
        out = []
        gate.scan_line(path, 1, text, prev, out)
        return out

    def test_kyc_on_public_is_blocked(self):
        self.assertEqual(len(self.scan("src/public_routes.rs", "require_kyc(user)?;")), 1)

    def test_kyc_on_private_is_allowed(self):
        self.assertEqual(self.scan("src/private/billing.rs", "require_kyc(user)?;"), [])

    def test_token_is_blocked(self):
        self.assertEqual(len(self.scan("src/lib.rs", "let governance_token = 1;")), 1)

    def test_token_in_tests_is_allowed(self):
        self.assertEqual(self.scan("tests/x.rs", "let governance_token = 1;"), [])

    def test_simulated_proof_is_blocked(self):
        self.assertEqual(len(self.scan("src/lib.rs", "let simulated_proof = 1;")), 1)

    def test_public_kill_switch_is_blocked(self):
        self.assertEqual(len(self.scan("src/public_routes.rs", "global_kill_switch();")), 1)

    def test_inline_exception_waives(self):
        line = "require_kyc(user)?; # openness-exception: https://github.com/Conxian/x/issues/1 — reason"
        self.assertEqual(self.scan("src/public_routes.rs", line), [])

    def test_previous_line_exception_waives(self):
        prev = "# openness-exception: https://github.com/Conxian/x/issues/1 — reason"
        self.assertEqual(self.scan("src/public_routes.rs", "require_kyc(user)?;", prev), [])

    def test_non_code_is_skipped(self):
        self.assertEqual(self.scan("docs/x.md", "governance_token airdrop"), [])


if __name__ == "__main__":
    unittest.main()
