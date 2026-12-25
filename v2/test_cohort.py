import hashlib
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from cohort import Grade, Visible, batches, read_grid


class CohortTest(unittest.TestCase):
    def setUp(self):
        d = TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path = Path(d.name) / "grid.csv"
        self.header = "record,group,human,judge,original,swapped,confidence\n"
        self.rows = ["1," + "a"*64 + ",b,j1,a,,3\n", "1," + "a"*64 + ",b,j2,t,a,4\n"]

    def audit(self, lines):
        data = (self.header + "".join(lines)).encode()
        self.path.write_bytes(data)
        spec = dict(csv_sha256=hashlib.sha256(data).hexdigest(), records=1, groups=1, judges=2)
        return read_grid(self.path, spec)

    def test_bad_rows(self):
        self.audit(self.rows)
        for error, bad in [
                ("Incomplete panel", self.rows[:1]),
                ("Repeated record", self.rows + self.rows),
                ("human vote", [r.replace(",b,", ",x,") for r in self.rows]),
                ("human vote", [self.rows[0], self.rows[1].replace(",b,", ",a,")]),
                ("confidence", [self.rows[0], self.rows[1].replace(",4", ",9")])]:
            with self.assertRaisesRegex(ValueError, error):
                self.audit(bad)
        with self.assertRaisesRegex(ValueError, "digest"):
            read_grid(self.path, {"csv_sha256": "incorrect"})

    def test_failed_repeat_is_included(self):
        grades, _, audit = self.audit(self.rows)
        self.assertEqual(audit["j1"]["missing_repeat"], 1)
        self.assertIsNone(grades["j1"][0].flip)
        self.assertTrue(grades["j2"][0].flip)

    def test_group_integrity_and_transfer_overlap(self):
        def grade(i):
            return Grade(str(i//2), Visible(str(i), 3, False), False, True)
        grids = {"pandalm": {"j": [grade(i) for i in range(20)]},
                 "mt_bench": {"j": [grade(0), grade(20)]}}
        groups = {name: {r.group for r in panel["j"]} for name, panel in grids.items()}
        folds = list(batches("pandalm", "j", grids, groups))
        self.assertEqual(len(folds), 5)
        self.assertEqual(sum(len(test) for _, _, test in folds), 20)
        for _, train, test in folds:
            self.assertTrue({r.group for r in train}.isdisjoint(r.group for r in test))
        [(fold, train, test)] = batches("mt_bench", "j", grids, groups)
        self.assertEqual((fold, len(train), len(test)), (0, 18, 2))
        self.assertNotIn("0", {r.group for r in train})
