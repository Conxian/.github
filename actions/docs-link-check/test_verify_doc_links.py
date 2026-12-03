import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "verify_doc_links", Path(__file__).parent / "verify_doc_links.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class LinkScanTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.docs = self.root / "docs"
        self.docs.mkdir()
        (self.docs / "present.md").write_text("# present\n", encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, name, body):
        p = self.docs / name
        p.write_text(body, encoding="utf-8")
        return p

    def scan(self, subs=()):
        return MODULE.scan(self.docs, set(subs))

    def test_existing_target_is_not_reported(self):
        self.write("a.md", "see [x](./present.md)\n")
        self.assertEqual(self.scan(), [])

    def test_missing_target_is_reported(self):
        self.write("a.md", "see [x](./gone.md)\n")
        broken = self.scan()
        self.assertEqual(len(broken), 1)
        self.assertIn("gone.md", broken[0]["link"])

    def test_anchor_and_absolute_urls_are_skipped(self):
        self.write("a.md", "[a](https://example.com) [b](#section) [c](mailto:x@y.z)\n")
        self.assertEqual(self.scan(), [])

    def test_anchor_on_a_real_file_is_skipped_after_the_hash(self):
        self.write("a.md", "[x](./present.md#heading)\n")
        self.assertEqual(self.scan(), [])

    def test_links_into_a_declared_submodule_are_skipped(self):
        """A plain checkout has no submodule content, so this is not a broken link."""
        self.write("a.md", "[x](../conxian-gateway/README.md)\n")
        self.assertEqual(self.scan(subs={"conxian-gateway"}), [])

    def test_a_path_outside_the_repository_is_reported(self):
        self.write("a.md", "[x](../../outside.md)\n")
        self.assertEqual(len(self.scan()), 1)


class ExceptionTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.docs = self.root / "docs"
        self.docs.mkdir()
        self.exc = self.root / "exceptions.json"

    def tearDown(self):
        self._tmp.cleanup()

    def run_gate(self, links, exceptions):
        (self.docs / "a.md").write_text("\n".join(f"[x]({l})" for l in links), encoding="utf-8")
        self.exc.write_text(json.dumps({"exceptions": exceptions}), encoding="utf-8")
        return MODULE.main(["--docs", str(self.docs), "--exceptions", str(self.exc)])

    def test_unlisted_break_fails(self):
        self.assertEqual(self.run_gate(["./gone.md"], []), 1)

    def test_listed_break_passes(self):
        key = "docs/a.md -> ./gone.md"
        code = self.run_gate(["./gone.md"], [{"link": key, "reason": "r", "tracking": "#1"}])
        self.assertEqual(code, 0)

    def test_missing_exceptions_file_is_treated_as_empty(self):
        (self.docs / "a.md").write_text("[x](./gone.md)", encoding="utf-8")
        code = MODULE.main(["--docs", str(self.docs), "--exceptions", str(self.root / "nope.json")])
        self.assertEqual(code, 1)

    def test_report_mode_always_succeeds(self):
        (self.docs / "a.md").write_text("[x](./gone.md)", encoding="utf-8")
        code = MODULE.main(["--docs", str(self.docs), "--exceptions", str(self.root / "nope.json"), "--report"])
        self.assertEqual(code, 0)

    def test_stale_exception_is_reported_not_silent(self):
        """An entry whose link resolves again must be surfaced, or the ledger rots."""
        (self.docs / "present.md").write_text("# p\n", encoding="utf-8")
        key = "docs/a.md -> ./present.md"
        self.exc.write_text(
            json.dumps({"exceptions": [{"link": key, "reason": "r", "tracking": "#1"}]}), encoding="utf-8"
        )
        (self.docs / "a.md").write_text("[x](./present.md)", encoding="utf-8")
        import io
        from contextlib import redirect_stderr
        err = io.StringIO()
        with redirect_stderr(err):
            code = MODULE.main(["--docs", str(self.docs), "--exceptions", str(self.exc)])
        self.assertEqual(code, 0)
        self.assertIn("STALE", err.getvalue())


if __name__ == "__main__":
    unittest.main()
