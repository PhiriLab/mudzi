"""Mudzi command-line interface.

    mudzi discover --db catalog.db [--source who-iris] [--from-file page.xml]
    mudzi list --db catalog.db
    mudzi gaps --db catalog.db [--json]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from mudzi.agents.base import AuditLog
from mudzi.agents.discovery import DiscoveryAgent
from mudzi.agents.inquiry import InquiryAgent
from mudzi.catalog import Catalog
from mudzi.sources.registry import load_registry

DEFAULT_DB = "catalog.db"
DEFAULT_AUDIT_LOG = "audit.jsonl"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="mudzi")
    sub = parser.add_subparsers(dest="command", required=True)

    p_disc = sub.add_parser("discover", help="harvest a source into the catalog")
    p_disc.add_argument("--db", default=DEFAULT_DB)
    p_disc.add_argument("--source", default="who-iris")
    p_disc.add_argument("--from-file", help="parse a saved OAI-PMH XML file instead of the live endpoint")
    p_disc.add_argument("--max-pages", type=int, default=1000)
    p_disc.add_argument("--audit-log", default=DEFAULT_AUDIT_LOG)

    p_list = sub.add_parser("list", help="list catalogued resources")
    p_list.add_argument("--db", default=DEFAULT_DB)

    p_gaps = sub.add_parser("gaps", help="scan the catalog for evidence gaps")
    p_gaps.add_argument("--db", default=DEFAULT_DB)
    p_gaps.add_argument("--json", action="store_true", help="emit the full report as JSON")
    p_gaps.add_argument("--audit-log", default=DEFAULT_AUDIT_LOG)

    args = parser.parse_args(argv)

    # Read-only commands must never invent a catalog: sqlite3.connect would
    # create an empty file and 'gaps' would then publish a confidently wrong
    # everything-is-missing report (and audit it as fact).
    if args.command in ("list", "gaps") and not Path(args.db).exists():
        print(
            f"catalog {args.db!r} does not exist — run 'mudzi discover' first",
            file=sys.stderr,
        )
        return 2

    if args.command == "discover":
        registry = load_registry()
        if args.source not in registry:
            print(f"unknown source {args.source!r}; known: {sorted(registry)}", file=sys.stderr)
            return 2
        source = registry[args.source]
        if source.status != "active" and not args.from_file:
            print(f"source {source.id!r} is {source.status}, not harvestable yet", file=sys.stderr)
            return 2
        agent = DiscoveryAgent(AuditLog(Path(args.audit_log)))
        stats = agent.run(
            {
                "source": source,
                "db": args.db,
                "from_file": args.from_file,
                "max_pages": args.max_pages,
            }
        )
        print(
            f"{source.id}: seen={stats['seen']} matched={stats['matched']} "
            f"new={stats['new']} updated={stats['updated']} unchanged={stats['unchanged']}"
        )
        return 0

    if args.command == "list":
        catalog = Catalog(args.db)
        for rec in catalog.all_records():
            flag = "" if rec.transformable else "  [catalogue-only licence]"
            print(f"{rec.native_id}  {rec.title}{flag}")
        print(f"-- {catalog.count()} resources")
        catalog.close()
        return 0

    if args.command == "gaps":
        agent = InquiryAgent(AuditLog(Path(args.audit_log)))
        report = agent.run({"db": args.db})
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
            return 0
        d = report["denominator"]
        print(f"Corpus scanned: {d['resources']} resources from {', '.join(d['sources']) or 'no sources'}")
        print(f"Method: {d['method']}")
        for gap in report["gaps"]:
            print(f"  [{gap['kind']}] {gap['statement']}")
        print(f"-- {len(report['gaps'])} gaps (statements describe this corpus, not the world)")
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
