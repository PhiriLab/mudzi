"""Inquiry Engine (Tier 0 corpus scans) — docs/ARCHITECTURE.md §4.1.

The "intellectual collaborator" mandate as a component (docs/VISION_CRITIQUE.md
Part II §7.3, §8): scan the living catalog for negative space — priority
languages with no resources, priority conditions with no or thin coverage,
knowledge locked behind non-transformable licences — and emit gap records.

Every gap statement carries its **denominator**: it is a claim about *this
corpus at this moment*, never about the world. "No Swahili resources in our
catalog" is checkable; "no Swahili resources exist" is not ours to say.

Phase 0 is deliberately supply-side and deterministic (critique §2.10): it
runs on day one from catalog metadata alone. Burden weighting, rubric scoring,
trial-registry novelty checks and hypothesis generation arrive in later phases.
"""

from __future__ import annotations

from datetime import datetime, timezone

from mudzi.agents.base import Agent
from mudzi.catalog import Catalog
from mudzi.models import AutonomyTier, ResourceRecord

# Roadmap languages (EN/FR pilot, then AR/PT/SW), keyed by the codes and names
# sources actually emit in dc:language.
PRIORITY_LANGUAGES = {
    "en": ("en", "eng", "english"),
    "fr": ("fr", "fra", "fre", "french", "français"),
    "ar": ("ar", "ara", "arabic"),
    "pt": ("pt", "por", "portuguese", "português"),
    "sw": ("sw", "swa", "swahili"),
}

# mhGAP priority conditions, matched recall-first against title + subjects
# (same Phase 0 approach as discovery.MENTAL_HEALTH_TERMS; Phase 1 replaces
# keyword matching with a classifier + human spot-audit).
PRIORITY_CONDITIONS = {
    "depression": ("depress", "dépress", "thinking healthy"),
    "anxiety-and-stress": ("anxiety", "anxié", "stress"),
    "psychosis": ("psychosis", "psychose", "schizophren"),
    "suicide-and-self-harm": ("suicide", "self-harm", "automutilation", "live life"),
    "substance-use": ("substance use", "substance abuse", "alcohol", "alcool", "drug use"),
    "child-and-adolescent": ("child", "adolescent", "enfant", "paediatric", "pediatric"),
    "dementia": ("dementia", "démence", "isupport"),
    "epilepsy": ("epilep", "épilep"),
}

# ≤ this many resources on a priority condition counts as thin coverage.
THIN_COVERAGE_THRESHOLD = 2

# Evidence lists embedded in gap records are capped at this many examples.
MAX_EVIDENCE_SAMPLE = 10

# Condition × language claims are only made for languages the Phase 0 keyword
# classifier can actually read (critique Part II §7.4): the condition terms are
# EN/FR-only, so "no depression resources in Swahili" would be unverifiable —
# a Swahili resource about depression would match no keyword. Expanding this
# set requires per-language terms with native-speaker review (TODOS.md).
CLASSIFIABLE_LANGUAGES = frozenset({"en", "fr"})


def normalise_language(raw: str) -> str | None:
    """Map a dc:language value onto a priority language code, else None.

    Region-tagged codes (en-US, pt_BR) match on their primary subtag.
    """
    value = raw.strip().lower().replace("_", "-").split("-")[0]
    for code, aliases in PRIORITY_LANGUAGES.items():
        if value in aliases:
            return code
    return None


def _qualified_id(record: ResourceRecord) -> str:
    # native_id alone can collide or duplicate across sources; the catalog
    # PK is (source_id, native_id), so evidence uses the same key.
    return f"{record.source_id}:{record.native_id}"


def conditions_covered(record: ResourceRecord) -> set[str]:
    haystack = " ".join([record.title, *record.subjects]).lower()
    return {
        condition
        for condition, terms in PRIORITY_CONDITIONS.items()
        if any(term in haystack for term in terms)
    }


def scan_gaps(records: list[ResourceRecord]) -> dict:
    """Deterministic supply-side gap scan. Pure function of the catalog."""
    denominator = {
        "resources": len(records),
        "sources": sorted({r.source_id for r in records}),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "method": "phase-0 supply-side metadata scan (title/subject keywords)",
    }
    gaps: list[dict] = []

    # Count distinct resources per language — not raw dc:language tags — so
    # "N corpus resources exist in that language" is literally what is counted
    # (a record tagged both "en" and "eng" must count once).
    by_language: dict[str, int] = {code: 0 for code in PRIORITY_LANGUAGES}
    by_condition: dict[str, list[str]] = {c: [] for c in PRIORITY_CONDITIONS}
    condition_languages: dict[str, set[str]] = {c: set() for c in PRIORITY_CONDITIONS}
    for record in records:
        record_languages = {
            code for raw in record.languages if (code := normalise_language(raw))
        }
        for code in record_languages:
            by_language[code] += 1
        for condition in conditions_covered(record):
            by_condition[condition].append(_qualified_id(record))
            condition_languages[condition] |= record_languages

    for code, count in by_language.items():
        if count == 0:
            gaps.append(
                {
                    "kind": "language",
                    "subject": code,
                    "statement": (
                        f"No catalogued resources are available in '{code}' "
                        f"(0 of {len(records)} resources in this corpus)."
                    ),
                    "evidence": {"resources_in_language": 0},
                }
            )

    for condition, native_ids in by_condition.items():
        if not native_ids:
            gaps.append(
                {
                    "kind": "condition",
                    "subject": condition,
                    "statement": (
                        f"Priority condition '{condition}' has no catalogued "
                        f"resources (0 of {len(records)})."
                    ),
                    "evidence": {"matched_resources": []},
                }
            )
        elif len(native_ids) <= THIN_COVERAGE_THRESHOLD:
            gaps.append(
                {
                    "kind": "condition",
                    "subject": condition,
                    "statement": (
                        f"Priority condition '{condition}' has thin coverage: "
                        f"{len(native_ids)} of {len(records)} resources."
                    ),
                    "evidence": {"matched_resources": sorted(native_ids)[:MAX_EVIDENCE_SAMPLE]},
                }
            )

    # Cross-product gaps: corpus-level counts saturate quickly on a large
    # corpus; the invisible populations live in condition × language cells.
    # Only languages the corpus covers at all are flagged here (a wholly
    # missing language is already reported above).
    for condition, native_ids in by_condition.items():
        if not native_ids:
            continue  # already reported as an absent condition
        for code, count in by_language.items():
            if code not in CLASSIFIABLE_LANGUAGES:
                continue  # cannot honestly claim absence we cannot detect
            if count > 0 and code not in condition_languages[condition]:
                gaps.append(
                    {
                        "kind": "condition-language",
                        "subject": f"{condition}/{code}",
                        "statement": (
                            f"Priority condition '{condition}' has "
                            f"{len(native_ids)} catalogued resources, but none "
                            f"in '{code}' — despite {count} corpus resources "
                            "existing in that language."
                        ),
                        "evidence": {
                            "condition_resources": len(native_ids),
                            "language_resources_in_corpus": count,
                        },
                    }
                )

    locked = sorted(_qualified_id(r) for r in records if not r.transformable)
    if locked:
        gaps.append(
            {
                "kind": "licence",
                "subject": "catalogue-only",
                "statement": (
                    f"{len(locked)} of {len(records)} resources carry licences that "
                    "permit cataloguing but not adaptation or translation — this "
                    "knowledge exists but cannot reach new languages or formats "
                    "through this platform."
                ),
                "evidence": {"matched_resources": locked[:MAX_EVIDENCE_SAMPLE]},
            }
        )

    return {"denominator": denominator, "gaps": gaps}


class InquiryAgent(Agent):
    name = "inquiry-engine"
    tier = AutonomyTier.T0_AUTONOMOUS

    def run(self, job: dict) -> dict:
        """job: {db: path}"""
        catalog = Catalog(job["db"])
        try:
            report = scan_gaps(catalog.all_records())
        finally:
            catalog.close()

        self.audit.record(
            self.name,
            "gap-scan",
            str(job["db"]),
            {
                "resources": report["denominator"]["resources"],
                "gaps": len(report["gaps"]),
                "by_kind": {
                    kind: sum(1 for g in report["gaps"] if g["kind"] == kind)
                    for kind in ("language", "condition", "condition-language", "licence")
                },
            },
        )
        return report
