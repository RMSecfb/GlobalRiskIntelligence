"""Collect source metadata using configured public RSS feeds."""
from datetime import datetime, time, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlparse
from xml.etree import ElementTree
import json

import requests

from monitor.intelligence import ROOT


def parse_rss(content, start, end, now):
    root = ElementTree.fromstring(content)
    if root.tag == "{http://www.w3.org/1999/02/22-rdf-syntax-ns#}RDF":
        prefix = "{http://purl.org/rss/1.0/}"
        items = root.findall(prefix + "item")
    elif root.tag == "rss" and root.find("channel") is not None:
        prefix = ""
        items = root.findall("./channel/item")
    else:
        raise ValueError("Expected an RSS channel")
    articles = {}
    for item in items:
        url = (item.findtext(prefix + "link") or "").strip()
        title = (item.findtext(prefix + "title") or "").strip()
        raw_date = item.findtext("{http://purl.org/dc/elements/1.1/}date" if prefix else "pubDate")
        if not raw_date or not title or urlparse(url).scheme != "https" or not urlparse(url).hostname:
            continue
        try:
            if prefix:
                published = datetime.fromisoformat(raw_date)
                if len(raw_date) == 10 or published.time() == time.min:
                    published = datetime.combine(published.date(), time(23, 59, 59), timezone.utc)
            else:
                published = parsedate_to_datetime(raw_date)
        except (ValueError, TypeError, OverflowError):
            continue
        if published.tzinfo is None or published > now:
            continue
        if start <= published.date() <= end:
            articles[url] = (title, published)
    return articles


def collect(database, start, end):
    sources = json.loads((ROOT / "config/sources.json").read_text(encoding="utf-8"))
    now = datetime.now(timezone.utc)
    results = []
    for source in sources:
        for feed in source.get("feeds", []):
            try:
                response = requests.get(feed, timeout=15)
                response.raise_for_status()
                articles = parse_rss(response.content, start, end, now)
                with database.cursor() as transaction:
                    transaction.begin()
                    transaction.execute("INSERT OR IGNORE INTO risk_sources VALUES (?, ?, ?, ?)",
                                        [source[key] for key in ("id", "name", "url", "access")])
                    for url, (title, published) in articles.items():
                        transaction.execute("INSERT OR IGNORE INTO risk_articles VALUES (?, ?, ?, ?, ?, 'rss-1')",
                                            [url, source["id"], title, published, now])
                    transaction.commit()
                days = [published.date().isoformat() for _, published in articles.values()]
                results.append(dict(feed=feed, status="ok", count=len(articles),
                                    earliest=min(days, default=None), latest=max(days, default=None)))
            except (requests.RequestException, ElementTree.ParseError, ValueError) as error:
                results.append(dict(feed=feed, status="error", error=str(error)[:250]))
    return results
