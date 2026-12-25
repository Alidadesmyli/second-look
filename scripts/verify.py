"""Fail before generating the self-contained demo if the saved evidence disagrees."""
import csv
import json
from math import isclose
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results"


def read(name):
    return json.loads((OUT / (name + ".json")).read_text())


def equal(x, y):
    if not isclose(x, y, rel_tol=0, abs_tol=1e-10):
        raise ValueError(f"{x} does not match {y}")


summary, check, audit, diagnostic = map(read, ["summary", "independent", "inputs", "diagnostic"])
data = json.loads((OUT / "plot.js").read_text().split("=", 1)[1].strip().rstrip(";"))
for name in ["pandalm", "mt_bench"]:
    s, a, d = summary[name], audit[name], data[name]
    if set(check[name]) != {"second", "swap", "confidence", "random", "pairs", "min_n", "max_n", "wins"}:
        raise ValueError("Incomplete independent check")
    for field, score in check[name].items():
        equal(score, s[field])
    equal(s["pairs"], a["judges"] * (a["judges"] - 1))
    equal(a["observed_rows"] + a["missing_rows"], a["records"]*a["judges"]*2)
    for k in ["records", "groups", "judges"]:
        equal(a[k], d[k])
    equal(d["pairs"], s["pairs"])
    if d["interval"] != s["contrast"]["interval"]:
        raise ValueError("Interval mismatch")
    with (OUT / (name + "_curve.csv")).open() as f:
        curve = {(int(r["budget_pct"]), r["policy"]): r for r in csv.DictReader(f)}
    equal(len(curve), 120)
    equal(len(d["budgets"]), 30)
    for p in ["second", "swap", "random", "confidence"]:
        last = 0
        for b, row in enumerate(d["budgets"], start=1):
            equal(b, row["budget"])
            r = curve[b, p]
            equal(float(r["yield_pct"]), row[p])
            found = float(r["found_per_100_grades"])
            equal(found, row[p]*b/100)
            equal(float(r["capture_pct"]), 100*found/s["random"])
            if not (last <= found <= min(s["random"], b) and 0 <= row[p] <= 100):
                raise ValueError("Invalid capacity or non-monotone capture")
            last = found
        equal(d["budgets"][9][p], s[p])
    for p in ["second", "swap"]:
        equal(sum(t[p] for t in diagnostic[name].values()), s[p])
    d.update(partition=diagnostic[name], ties=a["human_ties"], decisive=s["decisive"])
    print(name, "passed independent checks, 120 policy and budget cells, intervals and tie decomposition")

template = (ROOT / "scripts/demo.html").read_text()
if template.count("/* STUDY_DATA */") != 1:
    raise ValueError("Missing or repeated data placeholder")
payload = json.dumps(data, allow_nan=False, separators=(",", ":")).replace("<", "\\u003c")
(ROOT / "demo/index.html").write_text(template.replace("/* STUDY_DATA */", "window.STUDY=" + payload + ";"))
