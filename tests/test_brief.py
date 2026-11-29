import unittest

from monitor.brief import unusual


class BriefTest(unittest.TestCase):
    def test_current_observation_does_not_enter_reference_window(self):
        history = [(str(day), float(day % 2)) for day in range(60)]
        signals = unusual({"SOFR": history + [("latest", 5.0)]})
        self.assertEqual(signals[0]["sample"], 60)
        self.assertEqual(signals[0]["percentile"], 100)

    def test_constant_and_short_histories_are_skipped(self):
        self.assertEqual(unusual({"empty": [], "constant": [("date", 4.0)] * 80}), [])
