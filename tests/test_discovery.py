import tempfile
import unittest
import urllib.error
from unittest import mock
from pathlib import Path

from mudzi.agents.base import AuditLog
from mudzi.agents.discovery import (
    DiscoveryAgent,
    OaiProtocolError,
    fetch_oai_page,
    is_mental_health,
    parse_oai_records,
)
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


_OAI_ERROR_XML = """<?xml version="1.0"?>
<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/">
  <error code="{code}">{text}</error>
</OAI-PMH>"""

_OAI_RIGHTS_XML = """<?xml version="1.0"?>
<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/"><ListRecords><record>
<header><identifier>x1</identifier><datestamp>2026-01-01</datestamp></header>
<metadata><oai_dc:dc xmlns:oai_dc="http://www.openarchives.org/OAI/2.0/oai_dc/"
 xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:title>Mental health guide</dc:title>
<dc:identifier>https://x/1</dc:identifier>
<dc:rights>{rights}</dc:rights>
</oai_dc:dc></metadata></record></ListRecords></OAI-PMH>"""


class OaiErrorTests(unittest.TestCase):
    def test_protocol_error_raises_instead_of_silent_partial_harvest(self):
        xml = _OAI_ERROR_XML.format(code="badResumptionToken", text="token expired")
        with self.assertRaises(OaiProtocolError) as ctx:
            parse_oai_records(xml, load_registry()["who-iris"])
        self.assertIn("badResumptionToken", str(ctx.exception))

    def test_no_records_match_is_a_complete_empty_result(self):
        xml = _OAI_ERROR_XML.format(code="noRecordsMatch", text="")
        records, token = parse_oai_records(xml, load_registry()["who-iris"])
        self.assertEqual((records, token), ([], ""))


class LicenceClassificationTests(unittest.TestCase):
    def _licence_for(self, rights: str):
        xml = _OAI_RIGHTS_XML.format(rights=rights)
        records, _ = parse_oai_records(xml, load_registry()["who-iris"])
        return records[0]

    def test_by_nc_never_falls_through_to_transformable_cc_by(self):
        for rights in ("CC BY-NC 4.0", "CC BY-NC-ND 3.0",
                       "https://creativecommons.org/licenses/by-nc/4.0/"):
            record = self._licence_for(rights)
            self.assertEqual(record.licence, LicenceFamily.UNKNOWN, rights)
            self.assertFalse(record.transformable, rights)

    def test_plain_cc_by_remains_transformable(self):
        record = self._licence_for("CC BY 4.0")
        self.assertEqual(record.licence, LicenceFamily.CC_BY)
        self.assertTrue(record.transformable)


class HarvestTests(unittest.TestCase):
    def test_live_harvest_refuses_non_oai_pmh_sources(self):
        # 'e-utilities'/'api' sources are registered but the live harvester
        # only speaks OAI-PMH; activating one must fail loudly, not query
        # the wrong protocol against the endpoint.
        source = load_registry()["pubmed"]
        with tempfile.TemporaryDirectory() as tmp:
            agent = DiscoveryAgent(AuditLog(Path(tmp) / "audit.jsonl"))
            with self.assertRaises(ValueError):
                agent.run({"source": source, "db": Path(tmp) / "catalog.db"})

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


class FetchRetryTests(unittest.TestCase):
    def _response(self, text: bytes):
        resp = mock.MagicMock()
        resp.__enter__.return_value.read.return_value = text
        return resp

    def test_retries_transient_timeout_then_succeeds(self):
        effects = [TimeoutError(), TimeoutError(), self._response(b"<xml/>")]
        with mock.patch("urllib.request.urlopen", side_effect=effects) as opened:
            with mock.patch("time.sleep") as slept:
                self.assertEqual(fetch_oai_page("https://x/oai"), "<xml/>")
        self.assertEqual(opened.call_count, 3)
        # the exponential schedule is load-bearing politeness, not decoration
        slept.assert_has_calls([mock.call(2.0), mock.call(4.0)])

    def test_server_error_is_retried(self):
        err = urllib.error.HTTPError("https://x/oai", 503, "unavailable", None, None)
        effects = [err, self._response(b"<xml/>")]
        with mock.patch("urllib.request.urlopen", side_effect=effects) as opened:
            with mock.patch("time.sleep"):
                self.assertEqual(fetch_oai_page("https://x/oai"), "<xml/>")
        self.assertEqual(opened.call_count, 2)

    def test_server_error_gives_up_after_retry_budget(self):
        err = urllib.error.HTTPError("https://x/oai", 500, "boom", None, None)
        with mock.patch("urllib.request.urlopen", side_effect=err) as opened:
            with mock.patch("time.sleep"):
                with self.assertRaises(urllib.error.HTTPError):
                    fetch_oai_page("https://x/oai", retries=2)
        self.assertEqual(opened.call_count, 3)

    def test_throttling_is_retried_and_retry_after_honoured(self):
        err = urllib.error.HTTPError(
            "https://x/oai", 429, "slow down", {"Retry-After": "7"}, None
        )
        effects = [err, self._response(b"<xml/>")]
        with mock.patch("urllib.request.urlopen", side_effect=effects):
            with mock.patch("time.sleep") as slept:
                self.assertEqual(fetch_oai_page("https://x/oai"), "<xml/>")
        slept.assert_called_once_with(7.0)  # server ask beats the 2.0 backoff

    def test_client_error_is_not_retried(self):
        err = urllib.error.HTTPError("https://x/oai", 404, "not found", None, None)
        with mock.patch("urllib.request.urlopen", side_effect=err) as opened:
            with self.assertRaises(urllib.error.HTTPError):
                fetch_oai_page("https://x/oai")
        self.assertEqual(opened.call_count, 1)

    def test_gives_up_after_retry_budget(self):
        with mock.patch("urllib.request.urlopen", side_effect=TimeoutError()) as opened:
            with mock.patch("time.sleep"):
                with self.assertRaises(TimeoutError):
                    fetch_oai_page("https://x/oai", retries=2)
        self.assertEqual(opened.call_count, 3)


if __name__ == "__main__":
    unittest.main()
