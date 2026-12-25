"""Serial evaluation. Keep response lookups separate from post-queue scoring."""
import argparse
import csv
import json
import math
import platform
from collections import defaultdict
from itertools import product
from pathlib import Path
from statistics import fmean

from cohort import NAMES, ROOT, batches, inputs
from policy import POLICIES, fit, priorities, replay

SEEDS = range(10)
GRID = tuple(product((5, 10, 20), (10, 20, 40)))
PRIMARY = (10, 20)
PAIR = ("learned", "random")
FIELDS = ("n", "available", "attempts", "missing", "reviews", "hits")


class Batch:
    """Only original information and a limited repeat lookup reach the policy."""
    def __init__(self, rows):
        self.visible = tuple(r.case for r in rows)
        self.repeat = {r.case.record: r.flip for r in rows}
        self.misses = {r.case.record for r in rows if r.miss}

    def run(self, model, method, review, repeat, ranks):
        asked, queue, failed = replay(self.visible, model, method, repeat, review,
                                      ranks, self.repeat.__getitem__)
        n = len(self.visible)
        target = n if method == "all" else 0 if method in ("none", "raw") else n*repeat//100
        if len(asked) != target or len(set(asked)) != target:
            raise ValueError("Request budget violation")
        if len(queue) != n*review//100 or len(set(queue)) != len(queue):
            raise ValueError("Review budget violation")
        hits = len(self.misses.intersection(queue))
        return dict(n=n, available=len(self.misses), attempts=len(asked),
                    missing=failed, reviews=len(queue), hits=hits)


def statistics(totals):
    # One row per (original judge, seed), after pooling its folds.
    rates = [100*t["hits"]/t["reviews"] for t in totals]
    captures = [100*t["hits"]/t["available"] for t in totals if t["available"]]
    counts = {f: sum(t[f] for t in totals)/len(SEEDS) for f in FIELDS}
    return dict(yield_pct=fmean(rates), capture_pct=fmean(captures) if captures else None,
                capture_judges=len(captures)//len(SEEDS),
                achieved_repeat_pct=100*counts["attempts"]/counts["n"],
                achieved_review_pct=100*counts["reviews"]/counts["n"], **counts)


def jackknife(gap, deletions):
    g = len(deletions)
    if g < 2:
        raise ValueError("At least two deletion groups are required")
    mean = fmean(deletions)
    se = math.sqrt((g-1)/g * math.fsum((v-mean)**2 for v in deletions))
    return [gap - 1.96*se, gap + 1.96*se]


def smoke(grids, groups):
    judge = min(grids["pandalm"])
    _, train, test = next(batches("pandalm", judge, grids, groups))
    model = fit(r.training() for r in train)
    batch = Batch(test)
    ranks = priorities((r.case.record for r in test), 0)
    for method in POLICIES:
        batch.run(model, method, *PRIMARY, ranks)
    print("First fold passed budget checks for six policies.")


def judge_run(name, judge, grids, groups, writer):
    totals = defaultdict(lambda: dict.fromkeys(FIELDS, 0))
    # Each prompt belongs to at most one test fold. Store the change from
    # replacing that fold alone. This is equivalent to replaying all five.
    adjustments = defaultdict(dict)
    for fold, train, test in batches(name, judge, grids, groups):
        model = fit(row.training() for row in train)
        batch = Batch(test)
        ranks = [priorities((r.case.record for r in test), seed) for seed in SEEDS]
        baseline = {}
        for seed, review_repeat, method in product(SEEDS, GRID, POLICIES):
            review, repeat = review_repeat
            counts = batch.run(model, method, review, repeat, ranks[seed])
            writer.writerow([name, judge, fold, seed, review, repeat, method] +
                            [counts[f] for f in FIELDS])
            pooled = totals[review, repeat, method, seed]
            for field in FIELDS:
                pooled[field] += counts[field]
            if review_repeat == PRIMARY and method in PAIR:
                baseline[method, seed] = counts
        if name != "pandalm":
            continue
        for group in sorted({r.group for r in test}):
            reduced = Batch([r for r in test if r.group != group])
            for method, seed in product(PAIR, SEEDS):
                updated = reduced.run(model, method, *PRIMARY, ranks[seed])
                prior = baseline[method, seed]
                adjustments[group][method, seed] = (
                    updated["hits"] - prior["hits"], updated["reviews"] - prior["reviews"])
    gaps = {}
    if name == "pandalm":
        for group in groups[name]:
            signed = []
            for method, seed in product(PAIR, SEEDS):
                pooled = totals[PRIMARY + (method, seed)]
                dh, dr = adjustments[group].get((method, seed), (0, 0))
                sign = 1 if method == "learned" else -1
                signed.append(sign * 100 * (pooled["hits"]+dh)/(pooled["reviews"]+dr))
            gaps[group] = math.fsum(signed) / len(SEEDS)
    return totals, gaps


def evaluate(name, grids, groups, writer):
    panel = defaultdict(list)
    deletions = defaultdict(list)
    judges = {}
    for judge in sorted(grids[name]):
        totals, gaps = judge_run(name, judge, grids, groups, writer)
        for key, counts in totals.items():
            panel[key[:3]].append(counts)
        for group, value in gaps.items():
            deletions[group].append(value)
        judges[judge] = {m: statistics([totals[PRIMARY + (m, s)] for s in SEEDS])
                         for m in POLICIES}
    grid = []
    for review, repeat in GRID:
        scores = {m: statistics(panel[review, repeat, m]) for m in POLICIES}
        grid.append(dict(review=review, repeat=repeat, policies=scores))
    scores = next(g["policies"] for g in grid if (g["review"], g["repeat"]) == PRIMARY)
    gap = scores["learned"]["yield_pct"] - scores["random"]["yield_pct"]
    removed = [fmean(deletions[g]) for g in sorted(deletions)]
    interval = jackknife(gap, removed) if name == "pandalm" else None
    return dict(grid=grid, interval=interval, gap=gap, by_judge=judges), removed


def save(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False, sort_keys=True) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("smoke", "evaluate"))
    parser.add_argument("output", type=Path)
    parser.add_argument("--revision", required=True, help="Git commit being evaluated")
    args = parser.parse_args()
    grids, groups, audit = inputs()
    if args.stage == "smoke":
        smoke(grids, groups)
        return
    out = args.output
    out.mkdir(parents=True, exist_ok=False)
    spec = json.loads((ROOT / "results/inputs.json").read_text())
    save(out / "inputs.json", dict(audit=audit, revision=args.revision, python=platform.python_version(),
                                  data={n: spec[n]["csv_sha256"] for n in NAMES}))
    results = {}
    with (out / "counts.csv").open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["dataset", "judge", "fold", "seed", "review", "repeat", "method", *FIELDS])
        for name in NAMES:
            results[name], deleted = evaluate(name, grids, groups, writer)
            if name == "pandalm":
                with (out / "deletions.csv").open("w", newline="") as dest:
                    rows = csv.writer(dest, lineterminator="\n")
                    rows.writerow(["index", "gap"])
                    rows.writerows(enumerate(deleted))
    save(out / "summary.json", results)


if __name__ == "__main__":
    main()
