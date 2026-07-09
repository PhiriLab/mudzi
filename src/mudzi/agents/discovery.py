"""Evidence Discovery Agent (Tier 0) — docs/ARCHITECTURE.md §4.1.

Harvests source repositories over OAI-PMH (Dublin Core), classifies records for
mental-health relevance, tags licences, and maintains the living catalog with
new/updated/unchanged detection.

Phase 0 supports harvesting from a live endpoint (urllib, resumption tokens)
or from a saved OAI-PMH XML file (deterministic runs and tests).
"""

from __future__ import annotations

import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

from mudzi.agents.base import Agent
from mudzi.catalog import Catalog
from mudzi.models import AutonomyTier, LicenceFamily, ResourceRecord
from mudzi.sources.registry import Source

_NS = {
    "oai": "http://www.openarchives.org/OAI/2.0/",
    "dc": "http://purl.org/dc/elements/1.1/",
}

# Recall-oriented English/French term list for Phase 0; Phase 1 replaces this
# with an embedding classifier + human spot-audit of exclusions.
MENTAL_HEALTH_TERMS = (
    "mental health",
    "mental disorder",
    "mental, behavioural",
    "psychosocial",
    "psychological",
    "psychiatr",
    "depression",
    "anxiety",
    "suicide",
    "self-harm",
    "psychosis",
    "schizophrenia",
    "bipolar",
    "dementia",
    "epilepsy",
    "substance use",
    "substance abuse",
    "alcohol use",
    "drug use disorder",
    "mhgap",
    "counselling",
    "psychotherapy",
    "stress management",
    "wellbeing",
    "santé mentale",
    "troubles mentaux",
    "psychosocial",
    "dépression",
    "suicide",
)


def is_mental_health(record: ResourceRecord) -> bool:
    haystack = " ".join([record.title, *record.subjects]).lower()
    return any(term in haystack for term in MENTAL_HEALTH_TERMS)


class OaiProtocolError(RuntimeError):
    """An OAI-PMH <error> response (arrives as HTTP 200, not an HTTP error)."""


def parse_oai_records(xml_text: str, source: Source) -> tuple[list[ResourceRecord], str]:
    """Parse an OAI-PMH ListRecords response into ResourceRecords.

    Returns (records, resumption_token); token is '' when the list is complete.
    Raises OaiProtocolError on protocol errors (e.g. badResumptionToken) —
    treating them as "list complete" would record a silent partial harvest as
    success. Harvests are idempotent (catalog upserts), so failing loudly and
    rerunning is always safe.
    """
    root = ET.fromstring(xml_text)

    error = root.find("oai:error", _NS)
    if error is not None:
        code = error.get("code", "unknown")
        if code == "noRecordsMatch":  # a legitimate, complete empty result
            return [], ""
        raise OaiProtocolError(f"OAI-PMH error {code}: {(error.text or '').strip()}")

    records: list[ResourceRecord] = []

    for rec in root.iter(f"{{{_NS['oai']}}}record"):
        header = rec.find("oai:header", _NS)
        if header is None or header.get("status") == "deleted":
            continue
        identifier = header.findtext("oai:identifier", "", _NS)
        datestamp = header.findtext("oai:datestamp", "", _NS)

        meta = rec.find("oai:metadata", _NS)
        if meta is None:
            continue
        titles = [e.text or "" for e in meta.iter(f"{{{_NS['dc']}}}title")]
        subjects = [e.text or "" for e in meta.iter(f"{{{_NS['dc']}}}subject")]
        languages = [e.text or "" for e in meta.iter(f"{{{_NS['dc']}}}language")]
        dates = [e.text or "" for e in meta.iter(f"{{{_NS['dc']}}}date")]
        identifiers = [e.text or "" for e in meta.iter(f"{{{_NS['dc']}}}identifier")]
        rights = " ".join(e.text or "" for e in meta.iter(f"{{{_NS['dc']}}}rights")).lower()

        url = next((i for i in identifiers if i.startswith("http")), "")
        if not url or not titles:
            continue

        if "cc by-nc-sa" in rights or "creativecommons.org/licenses/by-nc-sa" in rights:
            licence = LicenceFamily.CC_BY_NC_SA_IGO
        elif "by-nc" in rights or "creativecommons.org/licenses/by-nc" in rights:
            # CC BY-NC / BY-NC-ND must never fall through to CC_BY: that would
            # grant adaptation rights the licence may not permit. UNKNOWN keeps
            # them catalogue-only until a governance decision adds explicit
            # families for them (TODOS.md).
            licence = LicenceFamily.UNKNOWN
        elif "cc by" in rights or "creativecommons.org/licenses/by/" in rights:
            licence = LicenceFamily.CC_BY
        elif rights:
            licence = LicenceFamily.ALL_RIGHTS_RESERVED
        else:
            licence = source.default_licence

        records.append(
            ResourceRecord(
                source_id=source.id,
                native_id=identifier or url,
                title=titles[0],
                url=url,
                languages=[l for l in languages if l],
                date_issued=min(dates) if dates else "",
                subjects=[s for s in subjects if s],
                licence=licence,
                datestamp=datestamp,
            )
        )

    token_el = root.find(".//oai:resumptionToken", _NS)
    token = (token_el.text or "").strip() if token_el is not None else ""
    return records, token


# 4xx codes that are throttling/timeout signals, not permanent client errors.
RETRYABLE_HTTP_CODES = frozenset({408, 429})
MAX_RETRY_AFTER = 120.0  # never let a server-suggested delay exceed this


def _retry_after_seconds(exc: urllib.error.HTTPError) -> float | None:
    value = exc.headers.get("Retry-After") if exc.headers else None
    try:
        return float(value) if value else None
    except (TypeError, ValueError):
        return None


def fetch_oai_page(
    endpoint: str,
    resumption_token: str = "",
    timeout: int = 60,
    retries: int = 4,
    backoff: float = 2.0,
) -> str:
    """Fetch one ListRecords page, retrying transient failures.

    A multi-hour unattended harvest must survive read timeouts, 5xx hiccups,
    and throttling (429/408, honouring Retry-After); other client errors are
    permanent and raised immediately.
    """
    if resumption_token:
        params = {"verb": "ListRecords", "resumptionToken": resumption_token}
    else:
        params = {"verb": "ListRecords", "metadataPrefix": "oai_dc"}
    url = f"{endpoint}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"User-Agent": "mudzi-discovery/0.1"})

    for attempt in range(retries + 1):
        delay = backoff * 2**attempt
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as exc:
            retryable = exc.code >= 500 or exc.code in RETRYABLE_HTTP_CODES
            if not retryable or attempt == retries:
                raise
            retry_after = _retry_after_seconds(exc)
            if exc.fp is not None:  # wraps a live response; leaks sockets if dropped
                exc.close()
            if retry_after is not None:
                delay = max(delay, min(retry_after, MAX_RETRY_AFTER))
        except OSError:  # read timeouts, connection resets, DNS blips
            if attempt == retries:
                raise
        time.sleep(delay)
    raise AssertionError("unreachable")


class DiscoveryAgent(Agent):
    name = "evidence-discovery"
    tier = AutonomyTier.T0_AUTONOMOUS

    def run(self, job: dict) -> dict:
        """job: {source: Source, db: path, from_file: optional path, max_pages: int}"""
        source: Source = job["source"]
        catalog = Catalog(job["db"])
        stats = {"seen": 0, "matched": 0, "new": 0, "updated": 0, "unchanged": 0}

        try:
            for records in self._pages(job, source):
                for record in records:
                    stats["seen"] += 1
                    if not is_mental_health(record):
                        continue
                    stats["matched"] += 1
                    outcome = catalog.upsert(record)
                    stats[outcome] += 1
                    if outcome != "unchanged":
                        self.audit.record(
                            self.name, "catalogue", record.native_id,
                            {"outcome": outcome, "title": record.title},
                        )
        finally:
            catalog.close()

        self.audit.record(self.name, "harvest-complete", source.id, stats)
        return stats

    def _pages(self, job: dict, source: Source):
        if job.get("from_file"):
            xml_text = Path(job["from_file"]).read_text(encoding="utf-8")
            records, _ = parse_oai_records(xml_text, source)
            yield records
            return

        if source.harvest_protocol != "oai-pmh":
            raise ValueError(
                f"source {source.id!r} uses harvest_protocol"
                f" {source.harvest_protocol!r}; live harvest supports only 'oai-pmh'"
            )

        token = ""
        for _ in range(job.get("max_pages", 1000)):
            xml_text = fetch_oai_page(source.endpoint, token)
            records, token = parse_oai_records(xml_text, source)
            yield records
            if not token:
                break
