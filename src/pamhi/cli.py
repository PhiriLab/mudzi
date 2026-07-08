"""PAMHI command-line interface.

    pamhi discover --db catalog.db [--source who-iris] [--from-file page.xml]
    pamhi list --db catalog.db
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from pamhi.agents.base import AuditLog
from pamhi.agents.discovery import DiscoveryAgent
from pamhi.catalog import Catalog
from pamhi.sources.registry import load_registry


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="pamhi")
    sub = parser.add_subparsers(dest="command", required=True)

    p_disc = sub.add_parser("discover", help="harvest a source into the catalog")
    p_disc.add_argument("--db", default="catalog.db")
    p_disc.add_argument("--source", default="who-iris")
    p_disc.add_argument("--from-file", help="parse a saved OAI-PMH XML file instead of the live endpoint")
    p_disc.add_argument("--max-pages", type=int, default=1000)
    p_disc.add_argument("--audit-log", default="audit.jsonl")

    p_list = sub.add_parser("list", help="list catalogued resources")
    p_list.add_argument("--db", default="catalog.db")

    args = parser.parse_args(argv)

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

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
