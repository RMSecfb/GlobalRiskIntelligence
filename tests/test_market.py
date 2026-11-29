import unittest
from datetime import date

from monitor.market import parse_series


class MarketTest(unittest.TestCase):
    def test_missing_and_outside_dates_are_excluded(self):
        result = parse_series("observation_date,SOFR\n2026-01-01,.\n2026-01-02,4.1\n2026-01-03,4\n",
                              "SOFR", date(2026, 1, 1), date(2026, 1, 2))
        self.assertEqual(result, {date(2026, 1, 2): 4.1})

    def test_duplicates_fail(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            parse_series("DATE,SOFR\n2026-01-01,4\n2026-01-01,5\n",
                         "SOFR", date(2026, 1, 1), date(2026, 1, 2))
