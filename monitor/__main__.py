import argparse
import json
from datetime import date
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]


def initialize(database):
    database.parent.mkdir(parents=True, exist_ok=True)
    connection = duckdb.connect(str(database))
    try:
        connection.execute((ROOT / "monitor/schema.sql").read_text(encoding="utf-8"))
    except Exception:
        connection.close()
        raise
    return connection


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["init", "market", "publish", "archive", "feeds", "extract", "november"])
    parser.add_argument("--database", type=Path, default=ROOT / "data/risk.duckdb")
    parser.add_argument("--start", type=date.fromisoformat, default=date(2000, 1, 1))
    parser.add_argument("--end", type=date.fromisoformat, default=date.today())
    parser.add_argument("--only", nargs="+")
    parser.add_argument("--allow-series", nargs="*", default=[])
    parser.add_argument("--target", type=Path, default=ROOT / "site/data/snapshot.json")
    parser.add_argument("--article-url")
    parser.add_argument("--excerpt", type=Path)
    args = parser.parse_args()
    if args.start > args.end:
        parser.error("--start must be on or before --end")
    if args.command == "extract" and not (args.article_url and args.excerpt):
        parser.error("extract requires --article-url and --excerpt")
    with initialize(args.database) as database:
        if args.command == "extract":
            from monitor.llm import extract
            result = extract(database, args.article_url, args.excerpt.read_text(encoding="utf-8"))
            print(json.dumps(result, ensure_ascii=False, default=str))
        if args.command == "november":
            from monitor.case_study import november
            print(json.dumps(november(database), ensure_ascii=False))
        if args.command == "feeds":
            from monitor.feeds import collect
            print(json.dumps(collect(database, args.start, args.end), ensure_ascii=False))
        if args.command == "archive":
            from monitor.intelligence import import_archive
            print(f"Archived {import_archive(database)} source documents")
        if args.command == "publish":
            from monitor.publish import publish
            publish(database, args.target, set(args.allow_series))
        if args.command == "market":
            from monitor.market import export_parquet, update
            status, quality = update(database, args.start, args.end, args.only)
            export_parquet(database, args.database.with_suffix(".parquet"))
            print(json.dumps({"status": status, "quality": quality}, ensure_ascii=False))
            if status == "failed":
                return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
