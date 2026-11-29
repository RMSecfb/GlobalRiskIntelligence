"""Download current-vintage public observations, retaining retrieval versions."""
import concurrent.futures
import io
import json
import math
import os
import time
import uuid
from datetime import date, datetime, timezone
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
SPREADS = {"SOFR-IORB": ("SOFR", "IORB"), "SOFR-EFFR": ("SOFR", "EFFR"),
           "EFFR-IORB": ("EFFR", "IORB"), "VXN-VIX": ("VXN", "VIX")}


def parse_series(content, code, start, end):
    frame = pd.read_csv(io.StringIO(content))
    date_column = next((col for col in ("observation_date", "DATE") if col in frame), None)
    if not date_column or code not in frame:
        raise ValueError("Unexpected FRED CSV columns")
    dates = pd.to_datetime(frame[date_column], errors="raise").dt.date
    values = pd.to_numeric(frame[code].replace(".", None), errors="raise")
    if dates.duplicated().any():
        raise ValueError("Duplicate observation dates")
    observations = {day: float(value) for day, value in zip(dates, values)
                    if start <= day <= end and pd.notna(value) and math.isfinite(value)}
    if not observations:
        raise ValueError("Empty observation period")
    return observations


def retrieve(code, start, end):
    for attempt in range(3):
        try:
            response = requests.get("https://fred.stlouisfed.org/graph/fredgraph.csv",
                                    params={"id": code, "cosd": start.isoformat(), "coed": end.isoformat()},
                                    timeout=20)
            response.raise_for_status()
            return parse_series(response.text, code, start, end)
        except (requests.RequestException, ValueError) as error:
            if attempt == 2:
                raise error
            time.sleep(2 ** attempt)


def update(database, start, end, only=None):
    started = datetime.now(timezone.utc)
    run_id = uuid.uuid4().hex
    catalog = json.loads((ROOT / "config/indicators.json").read_text())
    latest = {}
    quality = {}
    supported = [item for item in catalog
                 if item["access"] == "fred" and (not only or item["id"] in only)]
    if not supported:
        raise ValueError("No supported indicators selected")
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        jobs = {pool.submit(retrieve, item["code"], start, end): item["id"] for item in supported}
        for job in concurrent.futures.as_completed(jobs):
            key = jobs[job]
            try:
                latest[key] = job.result()
                last = max(latest[key])
                status = "stale" if (end - last).days > 14 else "ok"
                quality[key] = (status, f"{len(latest[key])} 筆，最新 {last}")
            except (requests.RequestException, ValueError) as error:
                quality[key] = ("error", str(error)[:250])
    for key, (left, right) in SPREADS.items():
        unit = "點" if left == "VXN" else "bp"
        catalog.append({"id": key, "kind": "level", "unit": unit, "access": "derived",
                        "source_url": f"https://fred.stlouisfed.org/series/{left}" if left != "VXN" else
                                      "https://fred.stlouisfed.org/series/VXNCLS"})
        if left in latest and right in latest:
            shared = latest[left].keys() & latest[right].keys()
            factor = 100 if unit == "bp" else 1
            if shared:
                latest[key] = {day: factor * (latest[left][day] - latest[right][day]) for day in shared}
    completed = datetime.now(timezone.utc)
    status = ("ok" if all(x[0] == "ok" for x in quality.values())
              else "partial" if latest else "failed")
    database.begin()
    try:
        for item in catalog:
            key = item["id"]
            database.execute("INSERT OR REPLACE INTO indicator_master VALUES (?, ?, ?, ?, ?, ?)",
                             [key, key, item.get("unit"), item["kind"], item["access"], item.get("source_url")])
            if key in latest:
                database.executemany("INSERT INTO indicator_history VALUES (?, ?, NULL, ?, ?, ?, ?)",
                                     [(key, day, completed, run_id, value, item.get("source_url"))
                                      for day, value in sorted(latest[key].items())])
        database.executemany("INSERT INTO data_quality_log VALUES (?, ?, ?, ?)",
                             [(run_id, key, *record) for key, record in quality.items()])
        database.execute("INSERT INTO update_log VALUES (?, ?, ?, ?)", [run_id, started, completed, status])
        database.commit()
    except Exception:
        database.rollback()
        raise
    return status, quality


def export_parquet(database, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    database.execute("COPY indicator_history TO ? (FORMAT PARQUET, COMPRESSION ZSTD)", [str(temporary)])
    os.replace(temporary, path)
