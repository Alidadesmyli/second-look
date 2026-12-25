import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from study import binary_yield, deleted_gap, jackknife, point, summarize_pair, yield_pct


class TestTriage(unittest.TestCase):
    def test_partial_bin(self):
        # 2 reviews. One definite miss, then 1/3 of the next bin which contains 2 misses.
        self.assertAlmostEqual(yield_pct([(1, 1), (3, 2), (6, 0)], 20), 100*5/6)

    def test_tied_flags_and_fill(self):
        self.assertAlmostEqual(binary_yield(10, 4, 4, 3), 75)
        self.assertAlmostEqual(binary_yield(10, 4, 1, 1, 20), 100*2/3)
        self.assertAlmostEqual(binary_yield(10, 4, 0, 0), 40)
        self.assertAlmostEqual(binary_yield(10, 4, 10, 4), 40)
        self.assertAlmostEqual(binary_yield(10, 4, 4, 3, 100), 40)

    def test_fractional_reviews(self):
        self.assertAlmostEqual(yield_pct([(3, 1), (1, 1)], 10), 100/3)
        self.assertRaises(ValueError, yield_pct, [(1, 1)], 0)
        self.assertRaises(ValueError, yield_pct, [], 10)

    def test_shared_eligibility_and_direction(self):
        rows = [
            ("p", "a", {"j": ("b", "b", 1), "k": ("a", "", 0)}),
            ("q", "t", {"j": ("t", "a", 5), "k": ("t", "b", 4)}),
            ("r", "b", {"j": ("a", "", 5), "k": ("a", "t", 4)}),
            ("s", "b", {"j": ("a", "t", 0), "k": ("b", "t", 4)}),
            ("s", "a", {"j": ("a", "t", 4), "k": ("", "b", 4)}),
        ]
        counts, bins, groups = summarize_pair(rows, "j", "k")
        self.assertEqual(counts, [2, 1, 1, 1, 1, 0])
        self.assertEqual(point(counts, bins, 10),
                         dict(random=50, confidence=100, second=100, swap=0))
        self.assertEqual(deleted_gap(counts, groups["p"]), 0)
        self.assertEqual(summarize_pair(rows, "j", "k", True)[0][0], 1)

    def test_group_deletion(self):
        tot = [20, 6, 4, 3, 2, 1]
        sub = [10, 2, 2, 1, 1, 1]
        self.assertEqual(deleted_gap(tot, sub), 100)
        self.assertEqual(jackknife(4, [3, 5])["se"], 1)
        self.assertEqual(jackknife(4, [4, 4, 4])["interval"], [4, 4])


if __name__ == "__main__":
    unittest.main()
