"""Agent contract and append-only audit log (docs/ARCHITECTURE.md §4).

Every agent: consumes a typed job, is idempotent, declares an autonomy tier,
and records every action in the audit log. Governance invariant #6: the log is
append-only.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from pamhi.models import AutonomyTier


class AuditLog:
    """Append-only JSONL event log. One line per agent action."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def record(self, agent: str, job_type: str, subject: str, payload: dict) -> None:
        event = {
            "at": datetime.now(timezone.utc).isoformat(),
            "agent": agent,
            "job_type": job_type,
            "subject": subject,
            "payload": payload,
        }
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(event, ensure_ascii=False) + "\n")


class Agent:
    """Base contract. Subclasses set `name` and `tier` and implement run()."""

    name: str = "agent"
    tier: AutonomyTier = AutonomyTier.T0_AUTONOMOUS

    def __init__(self, audit: AuditLog):
        self.audit = audit

    def run(self, job: dict) -> dict:
        raise NotImplementedError
