"""Independent small examples for the replay and its fold adjustment."""
import csv
import io
import unittest
from dataclasses import replace
from statistics import mean

from cohort import Grade, batches
from evaluate import Batch, judge_run, jackknife
from policy import POLICIES, Visible, fit, priorities, replay


def rows():
    return [Grade(str(i//25), Visible(str(i), i % 5 + 1, i % 7 == 0),
                  i % 4 == 0, None if i % 9 == 0 else i % 4 == 0)
            for i in range(250)]


class ReplayIntegration(unittest.TestCase):
    def test_hidden_label_does_not_change_choices(self):
        data = rows()
        model = fit(r.training() for r in data[50:])
        test = data[:50]
        reversed_labels = [replace(r, miss=not r.miss) for r in test]
        ranks = priorities((r.case.record for r in test), 4)
        for method in POLICIES:
            first, second = Batch(test), Batch(reversed_labels)
            choices = [replay(b.visible, model, method, 20, 10, ranks, b.repeat.__getitem__)
                       for b in (first, second)]
            self.assertEqual(choices[0], choices[1])
            a, b = [v.run(model, method, 10, 20, ranks) for v in (first, second)]
            self.assertEqual(a["hits"] + b["hits"], 5)

    def test_delete_group_against_full_replay(self):
        data = rows()
        grids = {"pandalm": {"judge": data}}
        groups = {"pandalm": {r.group for r in data}}
        totals, gaps = judge_run("pandalm", "judge", grids, groups, csv.writer(io.StringIO()))
        self.assertEqual(set(gaps), groups["pandalm"])
        self.assertEqual(totals[10, 20, "learned", 0]["reviews"], 25)
        folds = [(fit(r.training() for r in train), test)
                 for _, train, test in batches("pandalm", "judge", grids, groups)]
        # Re-evaluate every fold, including the four unaffected ones. In the
        # shortened fold 25 cases give only two slots after rounding.
        for deleted in groups["pandalm"]:
            differences = []
            for seed in range(10):
                delta, reviews = 0, 0
                for model, held in folds:
                    keep = [r for r in held if r.group != deleted]
                    cases = [r.case for r in keep]
                    ranks = priorities([c.record for c in cases], seed)
                    flips = {r.case.record: r.flip for r in keep}
                    misses = {r.case.record for r in keep if r.miss}
                    for policy, sign in (("learned", 1), ("random", -1)):
                        _, queue, _ = replay(cases, model, policy, 20, 10, ranks, flips.get)
                        delta += sign * sum(i in misses for i in queue)
                    reviews += len(keep)//10
                self.assertEqual(reviews, 22)
                differences.append(100*delta/reviews)
            self.assertAlmostEqual(gaps[deleted], mean(differences))

    def test_interval(self):
        lo, hi = jackknife(1, [0, 2])
        self.assertAlmostEqual(lo, -0.96)
        self.assertAlmostEqual(hi, 2.96)
        self.assertEqual(jackknife(1, [1, 1, 1]), [1, 1])
