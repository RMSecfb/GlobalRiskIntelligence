import argparse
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
    parser.add_argument("command", choices=["init"])
    parser.add_argument("--database", type=Path, default=ROOT / "data/risk.duckdb")
    args = parser.parse_args()
    initialize(args.database).close()


if __name__ == "__main__":
    main()
