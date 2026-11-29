"""Import licensed observations and verified release times for historical replay."""
import csv
import hashlib
import io
import json
import math
from datetime import date, datetime, timezone
from urllib.parse import urlsplit

from monitor.market import ROOT


def parse_vintages(raw, known_ids, fetched_at):
    csv_rows = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    fields = {"id", "observed_on", "released_at", "value", "source_url"}
    if not fields <= set(csv_rows.fieldnames or []):
        raise ValueError("Vintage CSV requires " + ", ".join(sorted(fields)))
    version = hashlib.sha256(raw).hexdigest()
    unique = set()
    rows = []
    for row in csv_rows:
        key = row["id"]
        observed = date.fromisoformat(row["observed_on"])
        released = datetime.fromisoformat(row["released_at"])
        value = float(row["value"])
        url = urlsplit(row["source_url"])
        if key not in known_ids:
            raise ValueError(f"Unknown indicator: {key}")
        if released.tzinfo is None or released > fetched_at or released.date() < observed:
            raise ValueError(f"Invalid release timestamp: {key} {observed}")
        if not math.isfinite(value) or url.scheme != "https" or not url.hostname or url.username:
            raise ValueError(f"Invalid value or source: {key} {observed}")
        ident = (key, observed, released)
        if ident in unique:
            raise ValueError(f"Duplicate release: {key} {observed}")
        unique.add(ident)
        # Each release of an observation in a batch has its own version ID.
        record_version = version + ":" + released.astimezone(timezone.utc).isoformat()
        rows.append((key, observed, released, fetched_at, record_version, value, row["source_url"]))
    if not rows:
        raise ValueError("CSV has no observations")
    return rows


def import_vintages(database, path):
    catalog = {row["id"]: row for row in json.loads((ROOT / "config/indicators.json").read_text())}
    rows = parse_vintages(path.read_bytes(), catalog.keys(), datetime.now(timezone.utc))
    with database.cursor() as transaction:
        transaction.begin()
        for key in {row[0] for row in rows}:
            item = catalog[key]
            transaction.execute("INSERT OR IGNORE INTO indicator_master VALUES (?, ?, ?, ?, ?, ?)",
                                [key, key, item.get("unit"), item["kind"], item["access"], item.get("source_url")])
        transaction.executemany("INSERT OR IGNORE INTO indicator_history VALUES (?, ?, ?, ?, ?, ?, ?)", rows)
        transaction.commit()
    return len(rows)
