import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from mudzi.cli import main

FIXTURE = Path(__file__).parent / "fixtures" / "oai_listrecords.xml"


class GapsCommandTests(unittest.TestCase):
    def _populated_db(self, tmp: str) -> str:
        db = str(Path(tmp) / "catalog.db")
        audit = str(Path(tmp) / "audit.jsonl")
        with contextlib.redirect_stdout(io.StringIO()):
            code = main(
                ["discover", "--db", db, "--from-file", str(FIXTURE), "--audit-log", audit]
            )
        self.assertEqual(code, 0)
        return db

    def test_gaps_json_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = self._populated_db(tmp)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = main(
                    ["gaps", "--db", db, "--json", "--audit-log", str(Path(tmp) / "a.jsonl")]
                )
            self.assertEqual(code, 0)
            report = json.loads(out.getvalue())
            self.assertEqual(report["denominator"]["resources"], 2)
            self.assertIn("language", {g["kind"] for g in report["gaps"]})

    def test_gaps_refuses_missing_catalog(self):
        # a typo'd --db must not fabricate an empty catalog and a false report
        with tempfile.TemporaryDirectory() as tmp:
            missing = str(Path(tmp) / "nope.db")
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                code = main(["gaps", "--db", missing])
            self.assertEqual(code, 2)
            self.assertFalse(Path(missing).exists())
            self.assertIn("does not exist", err.getvalue())

    def test_gaps_human_output_carries_denominator_caveat(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = self._populated_db(tmp)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = main(
                    ["gaps", "--db", db, "--audit-log", str(Path(tmp) / "a.jsonl")]
                )
            self.assertEqual(code, 0)
            text = out.getvalue()
            self.assertIn("Corpus scanned: 2 resources from who-iris", text)
            self.assertIn("statements describe this corpus, not the world", text)


if __name__ == "__main__":
    unittest.main()
