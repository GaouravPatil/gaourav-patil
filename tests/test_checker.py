import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from checker import parse_time, contiguous_ranges, longest_constant_runs


class CheckerTests(unittest.TestCase):
    def test_parse_timestamp(self):
        self.assertEqual(parse_time("2025-03-01 12:30"), datetime(2025, 3, 1, 12, 30))
        self.assertIsNone(parse_time("not-a-time"))

    def test_contiguous_ranges_split_on_gap(self):
        t0 = datetime(2025, 3, 1, 0, 0)
        values = [t0, t0 + timedelta(minutes=10), t0 + timedelta(hours=1)]
        self.assertEqual(
            contiguous_ranges(values, timedelta(minutes=10)),
            [(values[0], values[1]), (values[2], values[2])],
        )

    def test_constant_run_threshold(self):
        t0 = datetime(2025, 3, 1, 0, 0)
        rows = [
            {"_time": t0 + timedelta(minutes=10 * i), "temp_c": "6.5"}
            for i in range(73)
        ]
        runs = longest_constant_runs(rows, "temp_c", 10, min_hours=12)
        self.assertEqual(len(runs), 1)
        self.assertEqual(runs[0][2], "6.5")
        self.assertEqual(runs[0][3], 73)


if __name__ == "__main__":
    unittest.main()
