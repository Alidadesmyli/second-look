"""Recompute the protocol's 10% review yields directly from the two CSV files."""

import csv
import json
from collections import defaultdict
from fractions import Fraction
from itertools import permutations
from pathlib import Path


def yield_at_ten_percent(priority, misses):
    """Lower scores go first. Count capacity in tenths of a review."""
    n = len(misses)
    boundary = sorted(priority)[(n - 1) // 10]
    before = [m for p, m in zip(priority, misses) if p < boundary]
    tied = [m for p, m in zip(priority, misses) if p == boundary]
    remaining = n - 10 * len(before)
    found = 10 * sum(before) + remaining * Fraction(sum(tied), len(tied))
    return 100 * found / n


def check(path):
    labels = {"a", "b", "t"}
    votes = defaultdict(dict)
    humans = {}
    with path.open(newline="", encoding="utf-8") as source:
        for row in csv.DictReader(source):
            key, judge = row["record"], row["judge"]
            if key in votes[judge]:
                raise ValueError(f"Duplicate record {key} for {judge}")
            if humans.setdefault(key, row["human"]) != row["human"]:
                raise ValueError(f"Inconsistent human vote for {key}")
            votes[judge][key] = row["original"], row["swapped"], row["confidence"]

    scores = defaultdict(list)
    margins = defaultdict(Fraction)
    sizes = []
    for primary, other in permutations(votes, 2):
        second, swap, confidence, misses = [], [], [], []
        for key, (original, reversed_vote, level) in votes[primary].items():
            peer = votes[other].get(key)
            if not peer or level not in {"1", "2", "3", "4", "5"}:
                continue
            if not {original, reversed_vote, peer[0], humans[key]} <= labels:
                continue
            # False sorts before True, so disagreement comes first.
            second.append(original == peer[0])
            swap.append(original == reversed_vote)
            confidence.append(int(level))
            misses.append(original != humans[key])
        if not misses:
            raise ValueError(f"No eligible records for {primary}, {other}")
        sizes.append(len(misses))
        scores["second"].append(yield_at_ten_percent(second, misses))
        scores["swap"].append(yield_at_ten_percent(swap, misses))
        scores["confidence"].append(yield_at_ten_percent(confidence, misses))
        scores["random"].append(Fraction(100 * sum(misses), len(misses)))
        margins[primary] += scores["second"][-1] - scores["swap"][-1]

    result = {k: float(sum(v) / len(v)) for k, v in scores.items()}
    result.update(pairs=len(sizes), min_n=min(sizes), max_n=max(sizes),
                  wins=sum(delta > 0 for delta in margins.values()))
    return result


if __name__ == "__main__":
    data = Path(__file__).resolve().parents[1] / "data"
    print(json.dumps({name: check(data / (name + ".csv"))
                      for name in ("pandalm", "mt_bench")}))
