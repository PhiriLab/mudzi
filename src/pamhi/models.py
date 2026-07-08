"""Core data model for PAMHI Phase 0.

Deliberately stdlib-only (dataclasses): Phase 1 migrates these shapes to
Pydantic + Postgres without changing field semantics (docs/ARCHITECTURE.md §3).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum


class AutonomyTier(str, Enum):
    """Who must be in the loop before an output ships (docs/VISION_CRITIQUE.md §2.1)."""

    T0_AUTONOMOUS = "T0"  # metadata-only work; post-hoc audit
    T1_AUDITED = "T1"     # auto-publish with sampling audit + fidelity checks
    T2_GATED = "T2"       # named reviewer sign-off before publication
    T3_PANEL = "T3"       # clinical editorial panel sign-off


class LicenceFamily(str, Enum):
    CC_BY_NC_SA_IGO = "cc-by-nc-sa-3.0-igo"
    CC_BY = "cc-by-4.0"
    ALL_RIGHTS_RESERVED = "all-rights-reserved"
    UNKNOWN = "unknown"


# Licences under which we may create adaptations/translations (with required
# disclaimers). Anything else is catalogued link+metadata only, never transformed.
TRANSFORMABLE_LICENCES = frozenset(
    {LicenceFamily.CC_BY_NC_SA_IGO, LicenceFamily.CC_BY}
)

# Disclaimers injected mechanically at render time, keyed by licence family.
ADAPTATION_DISCLAIMERS = {
    LicenceFamily.CC_BY_NC_SA_IGO: (
        "This is an adaptation of an original work by the World Health "
        "Organization (WHO). Responsibility for the views and content of this "
        "adaptation rests solely with the adapter; the adaptation is not "
        "endorsed by WHO. Licensed under CC BY-NC-SA 3.0 IGO."
    ),
    LicenceFamily.CC_BY: (
        "This is an adaptation of an openly licensed original work; it is not "
        "endorsed by the original publisher. Licensed under CC BY 4.0."
    ),
}


@dataclass
class ResourceRecord:
    """A catalogued publication from a trusted source (one row in `resource`)."""

    source_id: str
    native_id: str  # e.g. IRIS handle "10665/250239"
    title: str
    url: str
    languages: list[str] = field(default_factory=list)
    date_issued: str = ""
    subjects: list[str] = field(default_factory=list)
    licence: LicenceFamily = LicenceFamily.UNKNOWN
    datestamp: str = ""  # source-side last-modified; drives update detection

    def validate(self) -> None:
        for name in ("source_id", "native_id", "title", "url"):
            if not getattr(self, name).strip():
                raise ValueError(f"ResourceRecord.{name} must be non-empty")
        if not self.url.startswith(("http://", "https://")):
            raise ValueError(f"ResourceRecord.url is not a link: {self.url!r}")

    @property
    def transformable(self) -> bool:
        return self.licence in TRANSFORMABLE_LICENCES

    def to_dict(self) -> dict:
        d = asdict(self)
        d["licence"] = self.licence.value
        return d
