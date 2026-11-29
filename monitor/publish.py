"""Publish metadata and explicitly approved market series."""
import json
import os
from monitor.brief import unusual


def publish(database, target, allowed):
    rows = database.execute("""
        SELECT id, observed_on, value FROM indicator_history
        QUALIFY row_number() OVER (PARTITION BY id, observed_on ORDER BY fetched_at DESC, version DESC) = 1
        ORDER BY id, observed_on
    """).fetchall()
    series = {}
    newest = {}
    for key, observed, value in rows:
        newest[key] = observed.isoformat()
        if key in allowed:
            series.setdefault(key, []).append([observed.isoformat(), value])
    indicators = database.execute("SELECT id, unit, kind, access, source_url FROM indicator_master ORDER BY id").fetchall()
    run = database.execute("SELECT finished_at, status FROM update_log ORDER BY started_at DESC LIMIT 1").fetchone()
    success = database.execute("SELECT max(finished_at) FROM update_log WHERE status='ok'").fetchone()[0]
    topics = database.execute("SELECT id, name, status FROM risk_topics ORDER BY id").fetchall()
    evidence = database.execute("""
        SELECT topic_id, kind, evidence, article_url, title, published_at
        FROM risk_evidence JOIN risk_articles ON risk_evidence.article_url = risk_articles.url
        WHERE risk_articles.published_at <= current_timestamp
        ORDER BY published_at DESC
    """).fetchall()
    quality = database.execute("""
        SELECT indicator_id, data_quality_log.status, detail
        FROM data_quality_log JOIN update_log ON run_id = update_log.id
        QUALIFY row_number() OVER (PARTITION BY indicator_id ORDER BY started_at DESC) = 1
    """).fetchall()
    statuses = {key: (status, detail) for key, status, detail in quality}
    payload = {
        "signals": unusual(series),
        "last_success": success, "update": run, "series": series, "topics": topics, "evidence": evidence,
        "indicators": [dict(id=key, unit=unit, kind=kind, access=access, source=url, latest=newest.get(key),
                            published=key in series, quality=statuses.get(key, ("未評估", None))[0]) for key, unit, kind, access, url in indicators],
    }
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix(".tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, default=str, allow_nan=False), encoding="utf-8")
    os.replace(temporary, target)
