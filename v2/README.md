# Second Look V2

**Can we choose which grades deserve a second judgment before seeing it?**

Human reviewers can inspect 100 of every 1,000 grades. This study lets the system repeat only 200 grades with the answer order reversed. It compares a learned allocation rule against random requests and low-confidence requests at the same cost.

**Implementation checkpoint · unexecuted.** The [plan](ROADMAP.md) and [protocol](PROTOCOL.md) preceded implementation. The input checks, simulator, proposed analysis and dashboard are written. There are no V2 measurements or pass claims. [V1](../README.md) remains the version with measured results.

## What makes a repeat useful?

Imagine two groups of grades. A highly disputed group has a 95% estimated chance of disagreeing with humans. A repeat leaves that estimate unchanged. The team would prioritise those grades either way. In another group, risk is 50% before a repeat. It becomes about 78% if the answer changes and 22% if it stays the same. Near a 50% review cutoff, learning the outcome could move a case across the boundary. The second group gets higher priority for **repeat requests**, even though its initial risk is lower.

These numbers illustrate [hand calculations](test_policy.py). Whether this idea works on real grades is the empirical question.

## Code map

| File | Purpose |
| --- | --- |
| [cohort.py](cohort.py) | Validate V1 input digests, build prompt groups and prevent overlap in development and transfer |
| [policy.py](policy.py) | Fit conditional risk tables, rank requests, look up only requested verdicts and rank the human queue |
| [evaluate.py](evaluate.py) | Pool folds per judge, aggregate ten seeds, measure achieved capacity and estimate paired prompt uncertainty |
| [check.py](check.py) | Reconstruct rates, counts, contrasts and the interval from aggregate files independently of the evaluation modules |
| [render.py](render.py) and [dashboard template](demo.html) | Build a standalone result explorer only after the aggregate checks pass |
| [Cohort tests](test_cohort.py), [policy tests](test_policy.py) and [evaluation tests](test_evaluate.py) | Check label isolation, budget rounding, failed repeats, an empty cell and full replay against the deletion shortcut |
| [Manual audit plan](AUDIT.md) | Small blinded sample, grading rubric and cautions on interpretation |

## Manual verification only

The [GitHub Actions workflow](../.github/workflows/second-look-v2.yml) has a manual dispatch trigger only. There are no push, pull-request or scheduled triggers. The job uses a standard hosted Linux runner, read-only repository access, one job at a time and an eight-minute timeout. A timeout limits execution, not account spending. Confirm the available allowance before a run. No repository write, deployment or automatic result publication is configured.

- **synthetic** is the default selection. It runs only the Python test suite, without downloading a benchmark.
- **evaluate** runs those tests first, downloads the pinned public inputs, checks the prepared files against the unchanged V1 audit, then checks one fold before the full serial evaluation. The smoke check verifies budgets and does not report performance. The output is accepted only if the independent calculations agree. The workflow requests one day of retention for the aggregate results and offline HTML. Treat workflow logs and artifacts as public.

The workflow does not start itself. Keep local runs deferred while the primary machine is on battery or experiencing resource pressure. No additional inference service is required.

### Reproduction on a separate machine

Run the synthetic suite from the repository root with Python 3.9 or newer. The complete pipeline also needs Git, npm and Node 24.

```sh
python3 -m unittest discover -s v2 -p 'test_*.py' -v
```

For the full pipeline, use a fresh output directory so prior results are never silently reused.

```sh
set -eu
npm ci --ignore-scripts --no-fund --no-audit
python3 -I scripts/fetch.py
node --single-threaded --v8-pool-size=1 --max-old-space-size=160 scripts/prepare.mjs
git diff --exit-code -- results/inputs.json
revision=$(git rev-parse HEAD)
python3 v2/evaluate.py smoke v2-output --revision "$revision"
python3 v2/evaluate.py evaluate v2-output --revision "$revision"
python3 v2/render.py v2-output
```

### How to review a future run

Check the revision and input hashes in `inputs.json`. Inspect the fold, seed, judge and budget counters in `counts.csv`. The two selective policies and their random control must have identical review and request counts per batch. The fixed references have different request costs. `summary.json` contains both grids and per-judge results for the planned budgets. `deletions.csv` contains the 164 PandaLM deletion gaps. `verification.json` records the independent calculation. Review `index.html` at both budget extremes before accepting the demo.

The aggregate checker independently verifies the arithmetic. It shares the exported batch counts and deletion gaps with the estimator. Separate synthetic tests compare the deletion shortcut against full replay. Neither check supplies a fresh benchmark or human annotations.

This study reuses the [DIAL release](https://huggingface.co/datasets/CSML/DIAL) by [Cai et al.](https://arxiv.org/abs/2609.31215). V1 and V2 use different eligibility rules and units of averaging. Their numerical estimates should not be subtracted as if the studies used identical cohorts.
