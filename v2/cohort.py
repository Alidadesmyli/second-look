"""Validate the V1 prepared grids and construct prompt-disjoint batches."""
import csv
import hashlib
import json
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from policy import Training, Visible

ROOT = Path(__file__).resolve().parents[1]
LABELS = {"a", "b", "t"}
NAMES = ("pandalm", "mt_bench")
HEADER = ["record", "group", "human", "judge", "original", "swapped", "confidence"]


@dataclass(frozen=True)
class Grade:
    group: str
    case: Visible
    miss: bool
    flip: Optional[bool]

    def training(self):
        return Training(self.case, self.miss, self.flip)


def read_grid(path, spec):
    if hashlib.sha256(path.read_bytes()).hexdigest() != spec["csv_sha256"]:
        raise ValueError(f"{path.name} differs from the V1 digest")
    records, keys = {}, set()
    eligible, audit = defaultdict(list), {}
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.reader(stream)
        if next(reader) != HEADER:
            raise ValueError("Unexpected prepared grid header")
        for record, group, human, judge, grade, swap, level in reader:
            if not record or not re.fullmatch(r"[a-f0-9]{64}", group) or not judge:
                raise ValueError("Invalid record identity")
            if (record, judge) in keys:
                raise ValueError("Repeated record and judge")
            keys.add((record, judge))
            if human not in LABELS or records.setdefault(record, (group, human)) != (group, human):
                raise ValueError("Inconsistent prompt group or human vote")
            if grade not in LABELS | {""} or swap not in LABELS | {""}:
                raise ValueError("Unknown canonical verdict")
            if level not in {"", "1", "2", "3", "4", "5"}:
                raise ValueError("Invalid confidence")
            stats = audit.setdefault(judge, dict(eligible=0, excluded=0, missing_repeat=0))
            if not grade or not level:
                stats["excluded"] += 1
                continue
            stats["eligible"] += 1
            stats["missing_repeat"] += int(not swap)
            case = Visible(record, int(level), grade == "t")
            eligible[judge].append(Grade(group, case, grade != human,
                                         None if not swap else grade != swap))
    groups = {v[0] for v in records.values()}
    if (len(records) != spec["records"] or len(groups) != spec["groups"]
            or len(audit) != spec["judges"] or len(keys) != len(records)*len(audit)
            or set(eligible) != set(audit)):
        raise ValueError("Incomplete panel grid")
    return dict(eligible), groups, audit


def inputs():
    # The caller also checks that preparation has not rewritten the V1 audit.
    spec = json.loads((ROOT / "results/inputs.json").read_text())
    grids, groups, audit = {}, {}, {}
    for name in NAMES:
        grids[name], groups[name], audit[name] = read_grid(ROOT / "data" / (name + ".csv"), spec[name])
    if grids["pandalm"].keys() != grids["mt_bench"].keys():
        raise ValueError("Panel mismatch")
    audit["overlapping_prompts"] = len(groups["pandalm"] & groups["mt_bench"])
    return grids, groups, audit


def batches(name, judge, grids, groups):
    """Split all records of a given prompt together, across all judges."""
    if name not in NAMES:
        raise ValueError(name)
    source = grids["pandalm"][judge]
    target = grids[name][judge]
    fold_count = 5 if name == "pandalm" else 1
    assignment = {g: i % fold_count for i, g in enumerate(sorted(groups[name]))}
    seen = set()
    for fold in range(fold_count):
        held = {g for g, k in assignment.items() if k == fold}
        train = [r for r in source if r.group not in held]
        test = [r for r in target if r.group in held]
        if not test or {r.group for r in train} & held:
            raise ValueError("Empty test split or overlapping prompts")
        ids = {r.case.record for r in test}
        if len(ids) != len(test) or seen & ids:
            raise ValueError("Duplicate evaluation")
        seen.update(ids)
        yield fold, train, test
    if len(seen) != len(target):
        raise ValueError("Incomplete out-of-fold coverage")
