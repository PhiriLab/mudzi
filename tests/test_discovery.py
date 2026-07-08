import tempfile
import unittest
from pathlib import Path

from mudzi.agents.base import AuditLog
from mudzi.agents.discovery import DiscoveryAgent, is_mental_health, parse_oai_records
from mudzi.catalog import Catalog
from mudzi.models import LicenceFamily
from mudzi.sources.registry import load_registry

FIXTURE = Path(__file__).parent / "fixtures" / "oai_listrecords.xml"


class ParseTests(unittest.TestCase):
    def setUp(self):
        self.source = load_registry()["who-iris"]
        self.records, self.token = parse_oai_records(
            FIXTURE.read_text(encoding="utf-8"), self.source
        )

    def test_parses_non_deleted_records(self):
        self.assertEqual(len(self.records), 3)  # deleted record skipped
        self.assertEqual(self.token, "")

    def test_licence_from_rights_and_source_default(self):
        mhgap = next(r for r in self.records if "mhGAP" in r.title)
        self.assertEqual(mhgap.licence, LicenceFamily.CC_BY_NC_SA_IGO)
        pm_plus = next(r for r in self.records if "Gestion" in r.title)
        # no dc:rights → falls back to the source's default licence
        self.assertEqual(pm_plus.licence, self.source.default_licence)

    def test_mental_health_filter_english_and_french(self):
        matched = [r for r in self.records if is_mental_health(r)]
        titles = " ".join(r.title for r in matched)
        self.assertEqual(len(matched), 2)
        self.assertIn("mhGAP", titles)
        self.assertIn("Gestion", titles)  # matched via 'Santé mentale' subject


class HarvestTests(unittest.TestCase):
    def test_harvest_from_file_then_update_detection(self):
        source = load_registry()["who-iris"]
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "catalog.db"
            agent = DiscoveryAgent(AuditLog(Path(tmp) / "audit.jsonl"))
            job = {"source": source, "db": db, "from_file": FIXTURE}

            stats = agent.run(dict(job))
            self.assertEqual(stats["seen"], 3)
            self.assertEqual(stats["matched"], 2)
            self.assertEqual(stats["new"], 2)

            # second identical harvest: nothing new, nothing updated
            stats = agent.run(dict(job))
            self.assertEqual(stats["new"], 0)
            self.assertEqual(stats["updated"], 0)
            self.assertEqual(stats["unchanged"], 2)

            # a changed datestamp marks the resource as updated
            catalog = Catalog(db)
            record = next(r for r in catalog.all_records() if "mhGAP" in r.title)
            record.datestamp = "2026-06-30"
            self.assertEqual(catalog.upsert(record), "updated")
            catalog.close()


if __name__ == "__main__":
    unittest.main()
