import json
import tempfile
import unittest
from pathlib import Path

from mudzi.agents.base import AuditLog
from mudzi.agents.discovery import DiscoveryAgent
from mudzi.agents.inquiry import InquiryAgent, conditions_covered, normalise_language, scan_gaps
from mudzi.catalog import Catalog
from mudzi.models import LicenceFamily, ResourceRecord
from mudzi.sources.registry import load_registry

FIXTURE = Path(__file__).parent / "fixtures" / "oai_listrecords.xml"


class HelperTests(unittest.TestCase):
    def test_language_normalisation(self):
        self.assertEqual(normalise_language("en"), "en")
        self.assertEqual(normalise_language("Fre"), "fr")
        self.assertEqual(normalise_language("Swahili"), "sw")
        self.assertIsNone(normalise_language("de"))

    def test_region_tagged_codes_match_primary_subtag(self):
        self.assertEqual(normalise_language("en-US"), "en")
        self.assertEqual(normalise_language("pt_BR"), "pt")
        self.assertEqual(normalise_language("fr-FR"), "fr")
        self.assertIsNone(normalise_language("de-DE"))

    def test_condition_matching_english_and_french(self):
        record = ResourceRecord(
            source_id="s", native_id="n", title="Guide d'intervention mhGAP",
            url="https://x", subjects=["Épilepsie", "Dépression"],
        )
        self.assertEqual(conditions_covered(record), {"epilepsy", "depression"})


class GapScanTests(unittest.TestCase):
    def _harvested_db(self, tmp: str) -> Path:
        db = Path(tmp) / "catalog.db"
        agent = DiscoveryAgent(AuditLog(Path(tmp) / "audit.jsonl"))
        agent.run({"source": load_registry()["who-iris"], "db": db, "from_file": FIXTURE})
        return db

    def test_gap_report_over_fixture_corpus(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = self._harvested_db(tmp)
            agent = InquiryAgent(AuditLog(Path(tmp) / "audit.jsonl"))
            report = agent.run({"db": db})

            # every gap claim carries its denominator
            self.assertEqual(report["denominator"]["resources"], 2)
            self.assertEqual(report["denominator"]["sources"], ["who-iris"])

            language_gaps = {g["subject"] for g in report["gaps"] if g["kind"] == "language"}
            self.assertEqual(language_gaps, {"ar", "pt", "sw"})  # en + fr are covered

            condition_gaps = {
                g["subject"]: g for g in report["gaps"] if g["kind"] == "condition"
            }
            # epilepsy has zero coverage in the fixture corpus
            self.assertIn("epilepsy", condition_gaps)
            self.assertIn("no catalogued resources", condition_gaps["epilepsy"]["statement"])
            # mhGAP title covers substance use — thin, not absent
            self.assertIn("substance-use", condition_gaps)
            self.assertIn("thin coverage", condition_gaps["substance-use"]["statement"])

            # cross-product: substance-use is covered in en but not fr,
            # even though the corpus holds French resources
            cross = {g["subject"] for g in report["gaps"] if g["kind"] == "condition-language"}
            self.assertIn("substance-use/fr", cross)
            self.assertNotIn("substance-use/en", cross)
            self.assertNotIn("substance-use/sw", cross)  # sw absent corpus-wide: not repeated here

            # both fixture records are transformable: no licence gap
            self.assertEqual([g for g in report["gaps"] if g["kind"] == "licence"], [])

            # T0 governance contract: the scan appends a gap-scan audit event
            events = [
                json.loads(line)
                for line in (Path(tmp) / "audit.jsonl").read_text().splitlines()
            ]
            gap_events = [e for e in events if e["agent"] == "inquiry-engine"]
            self.assertEqual(len(gap_events), 1)
            self.assertEqual(gap_events[0]["job_type"], "gap-scan")
            self.assertEqual(gap_events[0]["payload"]["gaps"], len(report["gaps"]))

    def test_licence_gap_when_knowledge_is_locked(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = self._harvested_db(tmp)
            catalog = Catalog(db)
            catalog.upsert(
                ResourceRecord(
                    source_id="who-iris", native_id="10665/locked",
                    title="Suicide prevention toolkit", url="https://iris.who.int/x",
                    languages=["en"], licence=LicenceFamily.ALL_RIGHTS_RESERVED,
                )
            )
            catalog.close()

            report = scan_gaps(Catalog(db).all_records())
            licence_gaps = [g for g in report["gaps"] if g["kind"] == "licence"]
            self.assertEqual(len(licence_gaps), 1)
            # evidence ids carry the source qualifier (catalog PK is source+native)
            self.assertIn(
                "who-iris:10665/locked", licence_gaps[0]["evidence"]["matched_resources"]
            )
            # the locked resource also lifts suicide coverage out of "absent"
            suicide = next(
                g for g in report["gaps"]
                if g["kind"] == "condition" and g["subject"] == "suicide-and-self-harm"
            )
            self.assertIn("thin coverage", suicide["statement"])


class EmptyCorpusTests(unittest.TestCase):
    def test_scan_gaps_on_empty_corpus(self):
        report = scan_gaps([])
        self.assertEqual(report["denominator"]["resources"], 0)
        self.assertEqual(report["denominator"]["sources"], [])
        kinds = [g["kind"] for g in report["gaps"]]
        # nothing to cross or lock in an empty corpus
        self.assertNotIn("condition-language", kinds)
        self.assertNotIn("licence", kinds)
        self.assertEqual(kinds.count("language"), 5)
        self.assertEqual(kinds.count("condition"), 8)

    def test_cross_product_claims_limited_to_classifiable_languages(self):
        records = [
            ResourceRecord(source_id="s", native_id="1", title="Depression guide",
                           url="https://x", languages=["en"]),
            ResourceRecord(source_id="s", native_id="2", title="Relatório geral",
                           url="https://x", languages=["pt"]),
            ResourceRecord(source_id="s", native_id="3", title="Rapport général",
                           url="https://x", languages=["fr"]),
        ]
        report = scan_gaps(records)
        cross = {g["subject"] for g in report["gaps"] if g["kind"] == "condition-language"}
        # fr is classifiable: absence of a French depression resource is checkable
        self.assertIn("depression/fr", cross)
        # pt resources exist, but the keyword lists cannot read Portuguese —
        # claiming "no depression resources in pt" would be unverifiable
        self.assertNotIn("depression/pt", cross)

    def test_duplicate_language_tags_count_one_resource(self):
        record = ResourceRecord(
            source_id="s", native_id="n", title="Guide mhGAP",
            url="https://x", languages=["en", "eng", "English"],
        )
        report = scan_gaps([record])
        en_gaps = [
            g for g in report["gaps"]
            if g["kind"] == "language" and g["subject"] == "en"
        ]
        self.assertEqual(en_gaps, [])  # en covered — and counted once, not thrice


if __name__ == "__main__":
    unittest.main()
