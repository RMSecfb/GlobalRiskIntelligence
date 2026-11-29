import unittest
from datetime import datetime, timezone

from monitor.vintages import parse_vintages

HEADER = b"id,observed_on,released_at,value,source_url\n"
NOW = datetime(2026, 11, 29, tzinfo=timezone.utc)


class VintageTest(unittest.TestCase):
    def test_separate_releases_have_separate_versions(self):
        data = HEADER + (
            b"SOFR,2026-11-01,2026-11-02T12:00:00Z,4,https://example.org/a\n"
            b"SOFR,2026-11-01,2026-11-03T12:00:00Z,4.1,https://example.org/a\n"
        )
        rows = parse_vintages(data, {"SOFR"}, NOW)
        self.assertNotEqual(rows[0][4], rows[1][4])

    def test_naive_future_and_duplicate_timestamps_rejected(self):
        row = b"SOFR,2026-11-01,2026-11-02T12:00:00Z,4,https://example.org/a\n"
        for data in (row.replace(b"00Z", b"00"), row.replace(b"11-02", b"11-30"), row * 2):
            with self.assertRaises(ValueError):
                parse_vintages(HEADER + data, {"SOFR"}, NOW)
