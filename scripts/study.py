"""Fixed-capacity triage of existing decisions. Standard library only, no sampling."""
import csv
import hashlib
import json
import math
from collections import defaultdict
from itertools import permutations
from pathlib import Path
from statistics import fmean

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results"
POLICIES = ("random", "confidence", "swap", "second")
NAMES = {"pandalm": "PandaLM", "mt_bench": "MT-Bench"}


def yield_pct(bins, budget):
    """Expected mismatches per 100 reviews. Bins are (size, mismatches), best first.

    Count available space in hundredths of one review, avoiding rounding a
    fractional slot or imposing any order inside a tied priority group.
    """
    if not 0 < budget <= 100:
        raise ValueError("budget must be in (0,100]")
    capacity = sum(n for n, _ in bins) * budget
    if not capacity:
        raise ValueError("empty eligible pool")
    remaining, caught = capacity, 0.0
    for n, misses in bins:
        if n:
            used = min(remaining, 100*n)
            caught += used * misses / n
            remaining -= used
            if remaining == 0:
                break
    return 100 * caught / capacity


def binary_yield(n, misses, flagged, flagged_misses, budget=10):
    return yield_pct(((flagged, flagged_misses), (n-flagged, misses-flagged_misses)), budget)


def summarize_pair(rows, first, other, decisive=False):
    """Use one identical pool for all four queues within an ordered pair."""
    # Group totals allow an exact delete-one-prompt calculation in constant
    # time per group. Only the two binary policies enter the primary contrast.
    groups = defaultdict(lambda: [0]*6)
    confidence = [[0, 0] for _ in range(5)]
    for group, human, grades in rows:
        a, b, level = grades[first]
        c = grades[other][0]
        if not (human and a and b and level and c) or (decisive and human == "t"):
            continue
        miss = int(human != a)
        counts = groups[group]
        counts[0] += 1
        counts[1] += miss
        if a != c:
            counts[2] += 1
            counts[3] += miss
        if a != b:
            counts[4] += 1
            counts[5] += miss
        confidence[level-1][0] += 1
        confidence[level-1][1] += miss
    if not groups:
        raise ValueError(f"No valid rows for {first}, {other}")
    totals = list(map(sum, zip(*groups.values())))
    return totals, confidence, groups


def point(totals, confidence, budget):
    n, m, d, dm, s, sm = totals
    return dict(random=100*m/n, confidence=yield_pct(confidence, budget),
                swap=binary_yield(n, m, s, sm, budget),
                second=binary_yield(n, m, d, dm, budget))


def deleted_gap(total, removed):
    n, m, d, dm, s, sm = (t-r for t, r in zip(total, removed))
    return binary_yield(n, m, d, dm) - binary_yield(n, m, s, sm)


def jackknife(gap, deletions):
    g = len(deletions)
    if g < 2:
        raise ValueError("Need at least two prompt groups")
    centre = fmean(deletions)
    se = math.sqrt((g-1)/g * math.fsum((v-centre)**2 for v in deletions))
    return {"gap": gap, "se": se, "interval": [gap-1.96*se, gap+1.96*se],
            "delete_one_range": [min(deletions), max(deletions)]}


def read_data(name, audit):
    path = ROOT / "data" / (name + ".csv")
    if hashlib.sha256(path.read_bytes()).hexdigest() != audit["csv_sha256"]:
        raise ValueError("Input file has changed. Run prepare.mjs again.")
    records, judges = {}, set()
    with path.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            group, human, grades = records.setdefault(r["record"], (r["group"], r["human"], {}))
            j = r["judge"]
            if j in grades or (group, human) != (r["group"], r["human"]):
                raise ValueError("Duplicate or inconsistent record")
            judges.add(j)
            grades[j] = (r["original"], r["swapped"], int(r["confidence"] or 0))
    if (len(records) != audit["records"] or len(judges) != audit["judges"]
            or any(set(grades) != judges for _, _, grades in records.values())):
        raise ValueError("Incomplete panel grid")
    return list(records.values()), sorted(judges)


def panel_mean(points):
    return {p: fmean(r[p] for r in points) for p in POLICIES}


def study(name, rows, judges):
    group_ids = sorted({row[0] for row in rows})
    sizes, decisive_sizes, decisive_points, pair_table = [], [], [], []
    by_budget = {b: [] for b in range(1, 31)}
    by_judge = defaultdict(list)
    deletions = {g: 0.0 for g in group_ids}
    for first, other in permutations(judges, 2):
        total, confidence, counts = summarize_pair(rows, first, other)
        sizes.append(total[0])
        for budget, points in by_budget.items():
            points.append(point(total, confidence, budget))
        at_ten = by_budget[10][-1]
        by_judge[first].append(at_ten)
        pair_table.append({"primary": first, "other": other, "eligible": total[0],
                           "disagreements": total[1], "second_flags": total[2],
                           "second_hits": total[3], "swap_flags": total[4],
                           "swap_hits": total[5], **at_ten})
        for group in group_ids:
            deletions[group] += deleted_gap(total, counts.get(group, (0,)*6))
        sub, levels, _ = summarize_pair(rows, first, other, decisive=True)
        decisive_sizes.append(sub[0])
        decisive_points.append(point(sub, levels, 10))
    n_pairs = len(sizes)
    means = {k: panel_mean(v) for k, v in by_budget.items()}
    at_ten = means[10]
    judges_table = [{"primary": k, **panel_mean(v)} for k, v in by_judge.items()]
    gap = at_ten["second"] - at_ten["swap"]
    loo = [s/n_pairs for s in deletions.values()]
    stats = jackknife(gap, loo)
    demo = {"name": NAMES[name], "records": len(rows), "groups": len(group_ids),
            "judges": len(judges), "pairs": n_pairs, "interval": stats["interval"],
            "budgets": [{"budget": b, **v} for b, v in means.items()]}
    summary = {**at_ten, "pairs": n_pairs, "min_n": min(sizes), "max_n": max(sizes),
               "mean_n": fmean(sizes),
               "wins": sum(j["second"] > j["swap"] + 1e-10 for j in judges_table),
               "ties": sum(abs(j["second"]-j["swap"]) < 1e-10 for j in judges_table),
               "contrast": stats, "decisive": {**panel_mean(decisive_points),
               "min_n": min(decisive_sizes), "max_n": max(decisive_sizes)}}
    curve = []
    for b, scores in means.items():
        for policy, value in scores.items():
            found = b * value / 100
            curve.append({"budget_pct": b, "policy": policy, "yield_pct": value,
                          "found_per_100_grades": found,
                          "capture_pct": 100*found/scores["random"]})
    return summary, demo, {"pairs":pair_table, "primary":judges_table, "curve":curve,
                            "deletions":[{"prompt_index":i, "gap":v}
                                         for i, v in enumerate(loo, 1)]}


def save_table(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    audit = json.loads((OUT / "inputs.json").read_text())
    summary, demo = {}, {}
    for name in NAMES:
        rows, judges = read_data(name, audit[name])
        summary[name], demo[name], tables = study(name, rows, judges)
        for key, records in tables.items():
            save_table(OUT / (name + "_" + key + ".csv"), records)
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    (OUT / "plot.js").write_text("window.STUDY = " + json.dumps(demo, indent=2) + ";\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
