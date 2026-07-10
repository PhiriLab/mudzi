"""Load and validate the federated source registry (docs/ARCHITECTURE.md §3.2)."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from mudzi.models import LicenceFamily

REGISTRY_PATH = Path(__file__).with_name("registry.json")

VALID_PROTOCOLS = {"oai-pmh", "rss", "sitemap", "manual", "e-utilities", "api"}
VALID_TRUST = {"trusted", "pending-review", "rejected"}
VALID_STATUS = {"active", "planned", "suspended"}


@dataclass
class Source:
    id: str
    name: str
    org: str
    harvest_protocol: str
    endpoint: str
    default_licence: LicenceFamily
    trust_status: str
    status: str
    notes: str = ""

    def validate(self) -> None:
        if self.harvest_protocol not in VALID_PROTOCOLS:
            raise ValueError(f"{self.id}: unknown harvest_protocol {self.harvest_protocol!r}")
        if self.trust_status not in VALID_TRUST:
            raise ValueError(f"{self.id}: unknown trust_status {self.trust_status!r}")
        if self.status not in VALID_STATUS:
            raise ValueError(f"{self.id}: unknown status {self.status!r}")
        if self.status == "active" and self.trust_status != "trusted":
            raise ValueError(f"{self.id}: active sources must be trusted")


def load_registry(path: Path = REGISTRY_PATH) -> dict[str, Source]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    sources: dict[str, Source] = {}
    for entry in raw["sources"]:
        src = Source(
            id=entry["id"],
            name=entry["name"],
            org=entry["org"],
            harvest_protocol=entry["harvest_protocol"],
            endpoint=entry["endpoint"],
            default_licence=LicenceFamily(entry["default_licence"]),
            trust_status=entry["trust_status"],
            status=entry["status"],
            notes=entry.get("notes", ""),
        )
        src.validate()
        if src.id in sources:
            raise ValueError(f"duplicate source id {src.id!r}")
        sources[src.id] = src
    return sources
