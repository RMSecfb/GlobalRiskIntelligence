"""Import reviewed source metadata and source-attributed evidence."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def import_archive(database):
    archive = json.loads((ROOT / "config/research_archive.json").read_text(encoding="utf-8"))
    sources = json.loads((ROOT / "config/sources.json").read_text(encoding="utf-8"))
    now = datetime.now(timezone.utc)
    with database.cursor() as table:
        table.begin()
        for source in sources:
            table.execute("INSERT OR IGNORE INTO risk_sources VALUES (?, ?, ?, ?)",
                          [source[key] for key in ("id", "name", "url", "access")])
        for key, label in archive["topics"].items():
            table.execute("INSERT OR IGNORE INTO risk_topics VALUES (?, ?, '待驗證')", [key, label])
        for document in archive["documents"]:
            if not archive["window"][0] <= document["day"] <= archive["window"][1]:
                raise ValueError("Archive document outside collection window")
            if not document["url"].startswith("https://"):
                raise ValueError("Archive document must use HTTPS")
            # Only the publication date is confirmed. End of UTC day is a conservative bound.
            published = document["day"] + "T23:59:59+00:00"
            table.execute("INSERT OR IGNORE INTO risk_articles VALUES (?, ?, ?, ?, ?, ?)",
                          [document["url"], document["source"], document["title"], published, now, "review-1"])
            for evidence in document["evidence"]:
                key = hashlib.sha256(json.dumps([document["url"], evidence], sort_keys=True).encode()).hexdigest()
                table.execute("INSERT OR IGNORE INTO risk_evidence VALUES (?, ?, ?, ?, ?, ?)",
                              [key, evidence["topic"], document["url"], evidence["kind"], evidence["summary"], now])
        table.commit()
    return len(archive["documents"])
