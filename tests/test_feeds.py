import unittest
from datetime import date, datetime, timezone

from monitor.feeds import parse_rss


class FeedsTest(unittest.TestCase):
    def test_filters_future_and_unverified_dates(self):
        xml = b"""<rss version="2.0"><channel>
        <item><link>https://example.org/a</link><title>A</title><pubDate>Wed, 11 Nov 2026 11:00:00 GMT</pubDate></item>
        <item><link>https://example.org/b</link><title>B</title><pubDate>Sun, 29 Nov 2026 11:00:00 GMT</pubDate></item>
        <item><link>https://example.org/c</link><title>C</title><pubDate>invalid</pubDate></item>
        </channel></rss>"""
        result = parse_rss(xml, date(2026, 6, 1), date(2026, 11, 29),
                           datetime(2026, 11, 29, 1, tzinfo=timezone.utc))
        self.assertEqual(list(result), ["https://example.org/a"])

    def test_rdf_date_only_uses_end_of_day(self):
        xml = b"""<rdf:RDF xmlns="http://purl.org/rss/1.0/"
          xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"
          xmlns:dc="http://purl.org/dc/elements/1.1/">
          <item><link>https://www.bis.org/test</link><title>Research</title>
          <dc:date>2026-11-27T00:00:00Z</dc:date></item></rdf:RDF>"""
        result = parse_rss(xml, date(2026, 6, 1), date(2026, 11, 29),
                           datetime(2026, 11, 29, 1, tzinfo=timezone.utc))
        self.assertEqual(result["https://www.bis.org/test"][1].hour, 23)
