"""Reconstruct the V2 results using only exported counts and deletion gaps."""

import argparse
import csv
import json
import math
from collections import defaultdict
from itertools import product
from pathlib import Path


FOLDS = {"pandalm": 5, "mt_bench": 1}
JUDGES = 22
SEEDS = range(10)
GRID = set(product((5, 10, 20), (10, 20, 40)))
METHODS = {"learned", "random", "confidence", "none", "all", "raw"}
COUNTS = ("n", "available", "attempts", "missing", "reviews", "hits")
GROUPS = 164


def require(condition, message):
    if not condition:
        raise ValueError(message)


def close(actual, expected, label):
    if expected is None:
        require(actual is None, f"{label} should be null")
        return
    require(type(actual) in (float, int) and math.isfinite(actual)
            and abs(actual - expected) <= 1e-8,
            f"{label} expected {expected}, found {actual!r}")


def rows(path, columns):
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        require(sorted(reader.fieldnames or []) == sorted(columns),
                f"Unexpected header in {path.name}")
        for row in reader:
            where = f"{path.name} line {reader.line_num}"
            require(None not in row and all(v and v.strip() for v in row.values()),
                    f"{where} has incomplete or extra fields")
            yield where, row


def pool_counts(path):
    """Validate each batch, then pool folds before computing any rates."""
    seen = defaultdict(set)
    pools = defaultdict(dict)
    sizes, references, unavailable = {}, {}, {}
    most_missing, most_usable = defaultdict(int), defaultdict(int)
    columns = ("dataset", "judge", "fold", "seed", "review", "repeat", "method")
    for where, row in rows(path, columns + COUNTS):
        data, judge, method = row["dataset"], row["judge"], row["method"]
        fold, seed, review, repeat = (int(row[k]) for k in columns[2:6])
        require(data in FOLDS and fold in range(FOLDS[data]) and seed in SEEDS
                and (review, repeat) in GRID and method in METHODS,
                f"{where} is outside the planned design")
        batch = data, judge, fold
        key = seed, review, repeat, method
        require(key not in seen[batch], f"Duplicate observation at {where}")
        seen[batch].add(key)

        values = [int(row[k]) for k in COUNTS]
        n, available, attempts, missing, slots, hits = values
        require(sizes.setdefault(batch, (n, available)) == (n, available),
                f"{where} changed the evaluation cohort")
        budget = n * repeat // 100
        if method in {"none", "raw"}:
            budget = 0
        elif method == "all":
            budget = n
        require(0 <= available <= n and 0 <= missing <= attempts == budget
                and 0 < slots == n * review // 100,
                f"{where} violates counts or budgets")
        require(0 <= hits <= min(slots, available) and slots - hits <= n - available,
                f"{where} has impossible hits")

        # A cost reference cannot change with the selective request budget.
        if method in {"none", "all", "raw"}:
            ref = batch, seed, review, method
            require(references.setdefault(ref, hits) == hits,
                    f"{where} changed a fixed reference across budgets")
        if method == "all":
            require(unavailable.setdefault(batch, missing) == missing,
                    f"{where} changed full-access missingness")
        most_missing[batch] = max(most_missing[batch], missing)
        most_usable[batch] = max(most_usable[batch], attempts - missing)

        pool = pools[data, review, repeat, method]
        totals = pool.setdefault((judge, seed), [0] * len(COUNTS))
        for i, count in enumerate(values):
            totals[i] += count

    panel = {judge for data, judge, fold in seen if data == "pandalm"}
    require(len(panel) == JUDGES, f"Expected {JUDGES} PandaLM judges")
    expected = {(d, j, f) for d in FOLDS for j in panel for f in range(FOLDS[d])}
    require(set(seen) == expected, "Missing folds or inconsistent judge panels")
    for batch, keys in seen.items():
        # Valid keys are unique and drawn from this finite Cartesian product.
        require(len(keys) == len(SEEDS) * len(GRID) * len(METHODS),
                f"Incomplete seeds, grid or policies in {batch}")
        require(most_missing[batch] <= unavailable[batch]
                and most_usable[batch] <= sizes[batch][0] - unavailable[batch],
                f"Selective counts contradict full-access availability in {batch}")
    return pools


def aggregate(pool):
    totals = {k: sum(col) / len(SEEDS)
              for k, col in zip(COUNTS, zip(*pool.values()))}
    yields, captures = [], []
    for n, available, attempts, missing, slots, hits in pool.values():
        yields.append(100 * hits / slots)
        if available:
            captures.append(100 * hits / available)
    totals["yield_pct"] = math.fsum(yields) / len(yields)
    totals["capture_pct"] = math.fsum(captures) / len(captures) if captures else None
    totals["capture_judges"] = len(captures) // len(SEEDS)
    totals["achieved_repeat_pct"] = totals["attempts"] / totals["n"] * 100
    totals["achieved_review_pct"] = totals["reviews"] / totals["n"] * 100
    return totals


def interval(path, gap):
    deleted = {}
    for where, row in rows(path, ("index", "gap")):
        index, value = int(row["index"]), float(row["gap"])
        require(index in range(GROUPS) and index not in deleted and -100 <= value <= 100,
                f"Invalid or duplicate deletion at {where}")
        deleted[index] = value
    require(len(deleted) == GROUPS, "Incomplete prompt deletions")
    mean = math.fsum(deleted.values()) / GROUPS
    ss = math.fsum((value - mean) ** 2 for value in deleted.values())
    margin = 1.96 * math.sqrt((GROUPS - 1) * ss / GROUPS)
    return [gap - margin, gap + margin]


def check(directory):
    pools = pool_counts(directory / "counts.csv")
    summary = json.loads((directory / "summary.json").read_text(encoding="utf-8"))
    gaps = {}
    for data in FOLDS:
        points = set()
        for point in summary[data]["grid"]:
            review, repeat = point["review"], point["repeat"]
            pair = review, repeat
            require(pair in GRID and pair not in points, f"Invalid grid point {data} {pair}")
            points.add(pair)
            policies = point["policies"]
            require(set(policies) == METHODS, f"Wrong policies for {data} {pair}")
            yields = {}
            for method in METHODS:
                key = data, review, repeat, method
                metrics = aggregate(pools[key])
                for field, value in metrics.items():
                    close(policies[method][field], value, f"{key} {field}")
                yields[method] = metrics["yield_pct"]
            if pair == (10, 20):
                gaps[data] = yields["learned"] - yields["random"]
                close(summary[data]["gap"], gaps[data], f"{data} gap")
                for method in METHODS:
                    pool = pools[data, review, repeat, method]
                    judges = {j for j, _ in pool}
                    require(set(summary[data]["by_judge"]) == judges, "Judge summaries incomplete")
                    for judge in judges:
                        partial = {(judge, s): pool[judge, s] for s in SEEDS}
                        for k, v in aggregate(partial).items():
                            close(summary[data]["by_judge"][judge][method][k], v,
                                  f"{data} {judge} {method} {k}")
        require(points == GRID, f"Incomplete summary grid for {data}")

    bounds = interval(directory / "deletions.csv", gaps["pandalm"])
    reported = summary["pandalm"]["interval"]
    require(isinstance(reported, list) and len(reported) == 2, "Expected two interval bounds")
    for i, bound in enumerate(bounds):
        close(reported[i], bound, f"PandaLM interval bound {i}")
    close(summary["mt_bench"]["interval"], None, "MT-Bench interval")
    return {"learned_minus_random_pp": gaps, "pandalm_interval": bounds}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_directory", type=Path)
    print(json.dumps(check(parser.parse_args().output_directory), indent=2))
