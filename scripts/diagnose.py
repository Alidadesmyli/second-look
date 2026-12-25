"""Post hoc decomposition at 10%. Keep both original queues fixed.

Split their expected hits by the human label AFTER selection, instead of
filtering out ties and re-forming queues as in the planned sensitivity check.
"""
import csv
import json
from itertools import permutations
from math import isclose
from statistics import fmean

from study import NAMES, OUT, read_data


def decompose(name, audit, primary):
    records, judges = read_data(name, audit)
    with (OUT / (name + "_pairs.csv")).open() as f:
        table = {(r["primary"], r["other"]): r for r in csv.DictReader(f)}
    hits = {policy: [] for policy in ("swap", "second")}
    for j, k in permutations(judges, 2):
        pair = table[j, k]
        n = int(pair["eligible"])
        # These are inclusion probabilities conditional on being flagged or unflagged.
        rates = {}
        for policy in hits:
            flags = int(pair[policy + "_flags"])
            rates[policy] = (max(0, n/10-flags)/(n-flags) if flags < n else 0,
                             min(1, n/10/flags) if flags else 0)
        by_label = {p: [0., 0.] for p in hits}
        for _, human, grades in records:
            original, swap, level = grades[j]
            second = grades[k][0]
            if not (original and swap and level and second and human) or original == human:
                continue
            tied = int(human == "t")
            by_label["swap"][tied] += rates["swap"][original != swap]
            by_label["second"][tied] += rates["second"][original != second]
        for p in hits:
            parts = [v*1000/n for v in by_label[p]]
            if not isclose(sum(parts), float(pair[p]), abs_tol=1e-8):
                raise ValueError(f"{name}, {j}, {k}, {p} does not reconcile")
            hits[p].append(parts)
    output = {}
    for ix, label in enumerate(["human_decisive", "human_tie"]):
        output[label] = {p: fmean(parts[ix] for parts in hits[p]) for p in hits}
        output[label]["gap"] = output[label]["second"] - output[label]["swap"]
    if not isclose(sum(v["gap"] for v in output.values()), primary["contrast"]["gap"], abs_tol=1e-8):
        raise ValueError("Decomposition failed")
    return output


if __name__ == "__main__":
    inputs = json.loads((OUT / "inputs.json").read_text())
    summary = json.loads((OUT / "summary.json").read_text())
    result = {key: decompose(key, inputs[key], summary[key]) for key in NAMES}
    (OUT / "diagnostic.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
