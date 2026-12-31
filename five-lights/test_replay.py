import unittest
from pathlib import Path
from statistics import mean
from replay import load, profile, difference, tail


class Replay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.laps = load(Path(__file__).with_name("frames.csv"))

    def test_complete_drives(self):
        self.assertEqual(len(self.laps), 12)
        self.assertEqual(sum(map(len, self.laps.values())), 13989)
        for rows in self.laps.values():
            self.assertEqual(len(profile(rows)), 45)

    def test_lap_order_and_sections(self):
        for run, expected, count in [(1, .6353, 41), (2, .7550, 40), (None, .6951, 43)]:
            values = difference(self.laps, run)
            self.assertAlmostEqual(mean(values), expected, places=4)
            self.assertEqual(sum(x > 0 for x in values), count)
        self.assertAlmostEqual(mean(difference(self.laps, field=3)), .6332, places=4)

    def test_intervals(self):
        self.assertEqual(tail(self.laps, "pulse"), (296, 1, 3825))
        self.assertEqual(tail(self.laps, "steady"), (169, 1, 3936))

    def test_alignment(self):
        deltas = [mean(difference(self.laps, shift=i)) for i in range(-4, 5)]
        self.assertAlmostEqual(min(deltas), .6833, places=4)
        self.assertAlmostEqual(max(deltas), .7297, places=4)

    def test_missing_section(self):
        with self.assertRaises(ValueError):
            profile([(0, None, 2, 1)] * 20)


if __name__ == "__main__":
    unittest.main()
