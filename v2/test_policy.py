"""Synthetic checks of the V2 protocol. No benchmark inputs are needed."""

import unittest

from policy import (
    POLICIES, Training, Visible, fit, priorities, replay, requests, reviews,
)


def informative_cell():
    # Five flips, all misses. Five stable replies, all matches.
    return [Training(Visible(f"train-{i}", 4, False), i < 5, i < 5)
            for i in range(10)]


def partial_cell():
    # The only miss occurs on the row with an unavailable repeat.
    return [Training(Visible(f"partial-{i}", 3, False), miss, flip)
            for i, (miss, flip) in enumerate(
                [(False, True), (False, False), (False, False), (True, None)])]


class TableTests(unittest.TestCase):
    def test_hand_calculation_and_cutoffs(self):
        model = fit(informative_cell())
        cell = model.cell(Visible("new", 4, False))
        self.assertAlmostEqual(cell.risk, 1 / 2)
        self.assertAlmostEqual(cell.changed, 7 / 9)
        self.assertAlmostEqual(cell.stable, 2 / 9)
        self.assertAlmostEqual(cell.availability, 1)
        self.assertAlmostEqual(cell.p, 1 / 2)
        self.assertAlmostEqual(cell.gain(1 / 2), 5 / 36)
        for cutoff in (0.1, 2 / 9, 7 / 9, 0.9):
            self.assertEqual(cell.gain(cutoff), 0)

    def test_missing_replies_affect_risk_but_convey_no_gain(self):
        cell = fit(partial_cell()).cell(Visible("x", 3, False))
        # q = 1/3, conditional mean on usable replies = 32/135.
        self.assertAlmostEqual(cell.changed, 4 / 15)
        self.assertAlmostEqual(cell.stable, 2 / 9)
        self.assertAlmostEqual(cell.availability, 3 / 4)
        self.assertAlmostEqual(cell.p, 1 / 3)
        self.assertAlmostEqual(cell.risk, 47 / 180)
        self.assertAlmostEqual(cell.gain(1 / 4), 1 / 240)

    def test_high_risk_can_have_zero_gain(self):
        rows = [Training(Visible(str(i), 2, True), True, i < 4)
                for i in range(8)]
        cell = fit(rows).cell(Visible("new", 2, True))
        self.assertAlmostEqual(cell.risk, 0.95)
        self.assertAlmostEqual(cell.changed, cell.stable)
        self.assertEqual(cell.gain(0.5), 0)

    def test_unseen_and_empty_training(self):
        empty = fit([])
        self.assertEqual(empty.cutoff(10), 0.5)
        for model in (empty, fit(informative_cell())):
            for case in (Visible("x", 4, True), Visible("y", 1, False)):
                cell = model.cell(case)
                self.assertEqual((cell.risk, cell.changed, cell.stable), (0.5,) * 3)
                self.assertEqual((cell.availability, cell.p, cell.gain(0.5)), (0, 0, 0))

    def test_failed_request_keeps_mixture_risk(self):
        rows = partial_cell() + [
            Training(Visible(f"other-{i}", 2, False), i == 0, None)
            for i in range(5)]
        model = fit(rows)
        cases = [Visible("partial", 3, False), Visible("other", 2, False)]
        ranks = priorities(["partial", "other"], 2)
        # 47/180 < 2/7 < 1/3. Substituting q after failure reverses the order.
        for answers in ({}, {"partial": None}):
            self.assertEqual(reviews(cases, model, "learned", 50, ranks, answers),
                             ("other",))


class ReplayTests(unittest.TestCase):
    def setUp(self):
        # Training risks are 2/3 once, 1/2 ten times and 1/11 nine times.
        rows = informative_cell() + [Training(Visible("tie", 4, True), True, None)]
        rows += [Training(Visible(f"low-{i}", 1, False), False, None)
                 for i in range(9)]
        self.model = fit(rows)
        self.cases = [Visible("a", 4, False), Visible("b", 4, False),
                      Visible("t", 4, True)] + [Visible(c, 1, False) for c in "cdefghi"]
        self.ids = [case.record for case in self.cases]
        self.ranks = priorities(self.ids, 7)

    def test_training_cutoff_counts_examples_and_uses_at_least_one(self):
        for pct in (1, 5):
            self.assertAlmostEqual(self.model.cutoff(pct), 2 / 3)
        self.assertAlmostEqual(self.model.cutoff(10), 1 / 2)
        self.assertAlmostEqual(self.model.cutoff(20), 1 / 2)

    def test_requests_are_blind_and_only_requested_replies_change_review(self):
        self.assertCountEqual(requests(self.cases, self.model, "learned", 20, 10,
                                       self.ranks), ["a", "b"])
        for a, b, expected in ((True, False, "a"), (False, True, "b"),
                               (False, None, "t"), (None, None, "t")):
            for hidden in (True, False):
                with self.subTest(a=a, b=b, hidden=hidden):
                    replies = dict.fromkeys(self.ids, hidden)
                    replies.update(a=a, b=b)
                    calls = []

                    def lookup(record):
                        self.assertIn(record, ("a", "b"))
                        calls.append(record)
                        return replies[record]

                    asked, queue, missing = replay(self.cases, self.model, "learned",
                                                   20, 10, self.ranks, lookup)
                    self.assertCountEqual(calls, ["a", "b"])
                    self.assertCountEqual(asked, calls)
                    self.assertEqual(queue, (expected,))
                    self.assertEqual(missing, (a, b).count(None))

    def test_controls_and_residual_id_ties(self):
        tied = (dict.fromkeys(self.ids, 0), dict.fromkeys(self.ids, 0))
        expected = {"learned": "ab", "random": "ab", "confidence": "cd",
                    "none": "", "all": self.ids, "raw": ""}
        self.assertCountEqual(POLICIES, expected.keys())
        for method, ids in expected.items():
            with self.subTest(method=method):
                calls = []
                asked, queue, missing = replay(self.cases[::-1], self.model, method,
                                               20, 10, tied, calls.append)
                self.assertCountEqual(asked, ids)
                self.assertCountEqual(calls, ids)
                self.assertEqual(missing, len(ids))
                self.assertEqual(queue, ("c",) if method == "raw" else ("t",))

    def test_priority_streams_are_repeatable_and_order_independent(self):
        self.assertEqual(self.ranks, priorities(reversed(self.ids), 7))
        self.assertNotEqual(self.ranks, priorities(self.ids, 8))
        self.assertNotEqual(self.ranks[0], self.ranks[1])
        for stream in self.ranks:
            self.assertCountEqual(stream.keys(), self.ids)

    def test_rounding_and_separate_tie_priorities(self):
        ids = [f"r{i:02}" for i in range(23)]
        cases = [Visible(key, 3, False) for key in ids]
        ranks = (dict(zip(ids[::-1], range(23))), dict(zip(ids, range(23))))
        for method in ("random", "confidence", "learned"):
            with self.subTest(method=method):
                asked, queue, missing = replay(cases, fit([]), method, 20, 10,
                                               ranks, lambda key: None)
                self.assertCountEqual(asked, ids[-4:])
                self.assertCountEqual(queue, ids[:2])
                self.assertEqual(missing, 4)

    def test_no_review_slots_is_an_error(self):
        with self.assertRaises((ValueError, AssertionError)):
            replay(self.cases[:9], self.model, "none", 20, 10, self.ranks,
                   lambda key: None)


if __name__ == "__main__":
    unittest.main()
