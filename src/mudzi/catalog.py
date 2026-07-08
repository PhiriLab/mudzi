"""The living evidence catalog — Phase 0 system of record (SQLite).

Schema mirrors the `resource` table in docs/ARCHITECTURE.md §3.2 so the Phase 1
Postgres migration is mechanical.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from mudzi.models import LicenceFamily, ResourceRecord

_SCHEMA = """
CREATE TABLE IF NOT EXISTS resource (
    source_id   TEXT NOT NULL,
    native_id   TEXT NOT NULL,
    title       TEXT NOT NULL,
    url         TEXT NOT NULL,
    languages   TEXT NOT NULL DEFAULT '[]',
    date_issued TEXT NOT NULL DEFAULT '',
    subjects    TEXT NOT NULL DEFAULT '[]',
    licence     TEXT NOT NULL DEFAULT 'unknown',
    datestamp   TEXT NOT NULL DEFAULT '',
    status      TEXT NOT NULL DEFAULT 'active',
    first_seen  TEXT NOT NULL DEFAULT (datetime('now')),
    last_seen   TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (source_id, native_id)
);
"""


class Catalog:
    def __init__(self, db_path: Path | str):
        self.conn = sqlite3.connect(str(db_path))
        self.conn.execute(_SCHEMA)
        self.conn.commit()

    def upsert(self, record: ResourceRecord) -> str:
        """Insert or refresh a record. Returns 'new', 'updated' or 'unchanged'.

        'updated' means the source-side datestamp changed — the signal that a
        publication was revised and downstream artifacts may be stale.
        """
        record.validate()
        row = self.conn.execute(
            "SELECT datestamp FROM resource WHERE source_id=? AND native_id=?",
            (record.source_id, record.native_id),
        ).fetchone()

        if row is None:
            self.conn.execute(
                "INSERT INTO resource (source_id, native_id, title, url, languages,"
                " date_issued, subjects, licence, datestamp) VALUES (?,?,?,?,?,?,?,?,?)",
                (
                    record.source_id,
                    record.native_id,
                    record.title,
                    record.url,
                    json.dumps(record.languages),
                    record.date_issued,
                    json.dumps(record.subjects),
                    record.licence.value,
                    record.datestamp,
                ),
            )
            self.conn.commit()
            return "new"

        outcome = "updated" if row[0] != record.datestamp else "unchanged"
        self.conn.execute(
            "UPDATE resource SET title=?, url=?, languages=?, date_issued=?,"
            " subjects=?, licence=?, datestamp=?, last_seen=datetime('now')"
            " WHERE source_id=? AND native_id=?",
            (
                record.title,
                record.url,
                json.dumps(record.languages),
                record.date_issued,
                json.dumps(record.subjects),
                record.licence.value,
                record.datestamp,
                record.source_id,
                record.native_id,
            ),
        )
        self.conn.commit()
        return outcome

    def all_records(self) -> list[ResourceRecord]:
        rows = self.conn.execute(
            "SELECT source_id, native_id, title, url, languages, date_issued,"
            " subjects, licence, datestamp FROM resource ORDER BY source_id, native_id"
        ).fetchall()
        return [
            ResourceRecord(
                source_id=r[0],
                native_id=r[1],
                title=r[2],
                url=r[3],
                languages=json.loads(r[4]),
                date_issued=r[5],
                subjects=json.loads(r[6]),
                licence=LicenceFamily(r[7]),
                datestamp=r[8],
            )
            for r in rows
        ]

    def count(self) -> int:
        return self.conn.execute("SELECT COUNT(*) FROM resource").fetchone()[0]

    def close(self) -> None:
        self.conn.close()
