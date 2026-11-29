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
