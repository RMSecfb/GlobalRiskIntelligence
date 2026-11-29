import unittest

import pandas as pd

from monitor.research import event_starts, forward_outcomes, lead_lag


class ResearchTest(unittest.TestCase):
    def test_future_window_has_no_partial_outcomes(self):
        result = forward_outcomes(pd.Series([100, 105, 80, 115]), 2)
        self.assertAlmostEqual(result.iloc[0]["drawdown"], 80/105-1)
        self.assertTrue(pd.isna(result.iloc[-2]["return"]))

    def test_only_contiguous_run_starts_count(self):
        self.assertEqual(event_starts(pd.Series([True, True, False, True])).tolist(),
                         [True, False, False, True])

    def test_positive_lag_means_a_leads_b(self):
        a = pd.Series([i*i % 29 for i in range(50)])
        changes = pd.DataFrame({"a": a, "b": a.shift(2)})
        rows = lead_lag(changes, 3)
        self.assertAlmostEqual(next(r["pearson"] for r in rows if r["lag"] == 2), 1)

    def test_point_in_time_requires_known_release_and_uses_available_version(self):
        import tempfile
        from pathlib import Path

        from monitor.__main__ import initialize
        from monitor.research import point_in_time

        with tempfile.TemporaryDirectory() as directory:
            with initialize(Path(directory) / "risk.duckdb") as database:
                database.execute("""
                    INSERT INTO indicator_history VALUES
                    ('TEST', '2026-11-01', NULL, '2026-11-05T12:00:00Z', 'unknown', 8, NULL),
                    ('TEST', '2026-11-01', '2026-11-02T12:00:00Z', '2026-11-05T12:00:00Z', 'v1', 1, NULL),
                    ('TEST', '2026-11-01', '2026-11-04T12:00:00Z', '2026-11-05T12:00:00Z', 'v2', 2, NULL)
                """)
                before = point_in_time(database, "2026-11-02T11:59:59Z")
                after = point_in_time(database, "2026-11-03T00:00:00Z")
                self.assertTrue(before.empty)
                self.assertEqual(after.value.tolist(), [1])
