# Second Look V2

**Can we choose which grades deserve a second judgment before seeing it?**

Suppose human reviewers can check 100 of every 1,000 AI grades. A team can ask the same AI judge to grade up to 200 pairs again with the answer order reversed. Which 200 should it choose?

**On PandaLM, a learned rule found 66.64 disagreements per 100 reviews, compared with 65.07 for random repeat requests.** The difference was +1.57 per 100 reviews. The approximate 95% interval runs from −0.04 to +3.18 and includes zero. This replay leaves the advantage of targeting repeats uncertain.

[Explore both budgets](https://alidadesmyli.github.io/second-look/v2/) · [Offline HTML](demo/index.html) · [Analysis plan](PROTOCOL.md) · [Checked estimates](results/verification.json) · [Roadmap](ROADMAP.md)

## What did a second judgment buy?

The replay uses archived grades and human preferences. A disagreement means the **original** AI grade differs from the recorded human vote, with a tie as a separate outcome. A repeat can move a case in the review queue. It never replaces the original grade. The first three policies use identical request and review budgets and the same final ranking by updated risk. Only the choice of which grades to repeat changes.

| How to choose repeats | PandaLM disagreements per 100 reviews | PandaLM share of disagreements found | MT-Bench disagreements per 100 reviews | MT-Bench share found |
| --- | ---: | ---: | ---: | ---: |
| Learned allocation | 66.64 | 19.74% | 56.83 | 12.46% |
| Uniform random requests | 65.07 | 19.20% | 55.15 | 12.09% |
| Lowest confidence first | 65.10 | 19.31% | 55.74 | 12.26% |
| No repeats, rank by learned risk | 61.79 | 18.15% | 49.06 | 10.71% |
| No repeats, rank by raw confidence | 51.01 | 14.88% | 56.70 | 12.64% |
| Repeat every grade | 68.54 | 20.55% | 60.85 | 13.45% |

**Primary comparison.** On PandaLM the learned rule beat random requests for 15 of 22 judge configurations and trailed for seven. The differences ranged from −3.91 to +7.80 disagreements per 100 reviews. Across the panel, adding 4,079 targeted requests to the learned ranking found an average of 97.4 additional disagreements in 2,005 reviews. Repeating every grade took 16,522 more requests for another 38.4 disagreements. These totals count attempts, including failed lookups. Actual prices and delays were outside the study.

**Exploratory transfer.** On MT-Bench, with the rule fitted only on PandaLM, the learned allocation beat random requests by 1.68 per 100 reviews. Yet simply reviewing the lowest-confidence grades without repeats came within 0.13 of the learned rule and caught a slightly larger share of disagreements. With review capacity reduced to 5% and the repeat limit held at 20%, raw confidence did better (58.32 versus 54.53). In this setting a team could conserve its repeat budget. Both benchmarks appeared in [V1](../README.md) and share a data source. Validation on fresh data is still needed.

## How to read the estimates

| Benchmark | Exact prompts | Eligible grades | Excluded grades | Unavailable repeats in eligible pool | Requests at 20% limit | Reviews at 10% limit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| PandaLM | 164 | 20,601 | 189 | 120 | 4,079 (19.80%) | 2,005 (9.73%) |
| MT-Bench | 80 | 25,786 | 592 | 375 | 5,143 (19.94%) | 2,564 (9.94%) |

- Each grade represents one judge and one answer pair. PandaLM uses five held-out folds grouped by exact prompt. No exact prompt appeared in both benchmarks. Each judge and fold receives an integer quota rounded down. Failed requests consume a slot and leave the risk estimate unchanged.
- Rates pool folds within each judge, then weight all 22 judge configurations equally and average over ten shared seeds. The two rates use different denominators, reviews and available disagreements, so they can rank policies differently. Panel counts average over seeds, which explains fractional totals.
- The [paired jackknife](results/deletions.csv) removes one PandaLM prompt at a time and reapplies both budgets. The interval holds the fitted tables, cutoffs, fold assignments and tie priorities fixed. It omits uncertainty from refitting or changing the judge panel. Only the planned PandaLM comparison has an interval. All other budget settings are exploratory.
- A recorded disagreement can reflect an ambiguous choice. No new human judgments were collected. The [blinded case audit](AUDIT.md) is pending.

## What makes a repeat useful?

Imagine two groups of grades. A highly disputed group has a 95% estimated chance of disagreeing with humans. A repeat leaves that estimate unchanged. The team would prioritise those grades either way. In another group, risk is 50% before a repeat. It becomes about 78% if the answer changes and 22% if it stays the same. Near a 50% review cutoff, learning the outcome could move a case across the boundary. The second group gets higher priority for **repeat requests**, even though its initial risk is lower.

The [hand calculation](PROTOCOL.md#learned-rule) gives the exact probabilities for the second group. The [tests](test_policy.py) check that a repeat has zero estimated value if both possible outcomes stay on the same side of the cutoff.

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

## Evidence and reproduction

The [evaluation run](https://github.com/Alidadesmyli/second-look/actions/runs/52559107663) used [revision 4057002](https://github.com/Alidadesmyli/second-look/tree/4057002) on Ubuntu 24.04 with Python 3.12.3 and Node 24.22.3. All 17 synthetic tests passed, the prepared inputs matched the V1 digests, and a one-fold budget check passed before the full replay. The independent checker reconstructed the primary differences and interval from the saved aggregates.

[Input checks](results/inputs.json) · [Batch counts](results/counts.csv) · [Full grid and judge results](results/summary.json) · [Prompt deletions](results/deletions.csv) · [Independent check](results/verification.json)

The [GitHub Actions workflow](../.github/workflows/second-look-v2.yml) runs only on manual dispatch. It uses a standard hosted Linux runner, read-only repository access, one job at a time and an eight-minute timeout. Confirm the available allowance before a run. There is no automatic publication.

- **synthetic** is the default selection. It runs only the Python test suite, without downloading a benchmark.
- **evaluate** runs those tests first, downloads the pinned public inputs, checks the prepared files against the unchanged V1 audit, then checks one fold before the full serial evaluation. The smoke check verifies budgets and does not report performance. The output is accepted only if the independent calculations agree. The workflow requests one day of retention for the aggregate results and offline HTML. Treat workflow logs and artifacts as public.

No inference service is required. Defer local runs on a machine under resource pressure.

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

### How to review a run

Check the revision and input hashes in `inputs.json`. Inspect the fold, seed, judge and budget counters in `counts.csv`. The two selective policies and their random control must have identical review and request counts per batch. The fixed references have different request costs. `summary.json` contains both grids and per-judge results for the planned budgets. `deletions.csv` contains the 164 PandaLM deletion gaps. `verification.json` records the independent calculation. Review `index.html` at both budget extremes before accepting the demo.

The aggregate checker independently verifies the arithmetic. It shares the exported batch counts and deletion gaps with the estimator. Separate synthetic tests compare the deletion shortcut against full replay. Neither check supplies a fresh benchmark or human annotations.

This study reuses the [DIAL release](https://huggingface.co/datasets/CSML/DIAL) by [Cai et al.](https://arxiv.org/abs/2609.31215). V1 and V2 use different eligibility rules and units of averaging. Their numerical estimates should not be subtracted as if the studies used identical cohorts.
