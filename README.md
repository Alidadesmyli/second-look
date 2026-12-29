# Second Look

**If people can check just one in ten AI grades, which grades should they see first?**

On MT-Bench, prioritizing cases where the AI judge changed its verdict after the answers switched places found an estimated **66 disagreements with human votes per 100 reviews**, compared with **45** for random selection. At a 10% review budget, even that strategy caught only **15% of all disagreements**.

[**Try the live demo**](https://alidadesmyli.github.io/second-look/?benchmark=mt_bench) · [Read the two-page research note](output/pdf/Second-Look.pdf) · [Check the protocol](docs/protocol.md) · [Reproduce the study](docs/reproduce.md)

**What if a second judgment is expensive?** In [Study 2](v2/README.md), I limited repeats to 20% of grades. A learned rule found 1.57 more disagreements per 100 human reviews than requesting repeats at random on PandaLM. The approximate 95% interval runs from −0.04 to +3.18, so the advantage is uncertain. [Change both budgets in the second demo](https://alidadesmyli.github.io/second-look/v2/).

## Study 1 · Choosing what people review

An AI judge compares two answers to the same question. A review team has time to inspect only a small fraction of its grades. This project tests four ways to spend that budget using existing judgments from [DIAL](https://huggingface.co/datasets/CSML/DIAL). The target is a disagreement between the **original** AI grade and the recorded human vote. A human vote expresses a preference and can itself be disputed.

## What paid off at 10% capacity?

The table shows expected disagreements found **per 100 human reviews**. A second judgment, when used, is obtained for every eligible case. It only changes the review priority. It never replaces the original grade.

| Put these cases first | AI judgments per case | PandaLM | MT-Bench |
| --- | ---: | ---: | ---: |
| The judge changes its verdict after the answers switch places | 2 | 57.37 | 65.95 |
| Another judge disagrees on the original order | 2 | 57.36 | 62.83 |
| The original judge reports low confidence | 1 | 50.97 | 56.85 |
| Random sample | 1 | 34.75 | 45.09 |

[Main estimates](results/summary.json) · [Independent recalculation](results/independent.json)

**If the team has only one judgment**, low confidence is already useful. On PandaLM it finds about 16 more disagreements per 100 reviews than random selection. The two extra-judgment strategies each find about six more than confidence alone. Equal numbers of calls can carry different financial and latency costs.

**If the team can afford a second judgment**, the data give no clear winner on PandaLM. Another judge minus reverse order is −0.01 per 100 reviews, with an approximate 95% interval of −1.77 to +1.76. On MT-Bench the gap is −3.11, with an interval of −4.57 to −1.66. A near-zero estimate does not establish equivalence.

**Most disagreements still go unchecked.** At 10% capacity, reversing order captures only [16.5% of all PandaLM disagreements](results/pandalm_curve.csv) and [14.6% on MT-Bench](results/mt_bench_curve.csv). Finding many disagreements inside the queue can coexist with missing many outside it.

## Why human ties matter

The [input audit](results/inputs.json) counts 103 human ties in 945 PandaLM comparisons and 357 in 1,199 MT-Bench comparisons. Two different checks help explain the result.

1. **Keep the queues fixed.** An [exploratory breakdown](results/diagnostic.json) splits the MT-Bench result by human vote after selection. Reversing order finds 4.63 more disagreements involving a human tie per 100 total reviews. Another judge finds 1.52 more involving a decisive human vote. The net advantage for reversal is 3.11. On PandaLM the two contributions almost cancel.
2. **Rebuild the queues.** The planned sensitivity check removes human ties first and spends 10% of the smaller pool. Another judge now leads by 1.58 per 100 on PandaLM and 0.43 on MT-Bench. These descriptive differences use human labels that a review team would lack at screening time. The exercise cannot show that ties caused the cross-benchmark difference.

The review budget matters too. In the [MT-Bench demo](https://alidadesmyli.github.io/second-look/?benchmark=mt_bench), move from 10% to 30%. At 30%, the second judge finds 60.20 disagreements per 100 reviews and reversal finds 59.37. This comparison is exploratory. The 10% result remains the planned test.

## What is being compared?

- **Evidence.** [Cai, Fan, Chen and Du (2026)](https://arxiv.org/abs/2609.31215) released AI judgments for both answer orders. The two selected benchmarks contain 92,774 recorded judgments across 2,144 answer pairs and 22 judge configurations. The source of each label is described in the [data documentation](https://github.com/JinHongDu-Lab/DIAL/blob/5a37e7b13c0cf60d9974c5d278c2e8b2004c74fd/data/README.md).
- **Contribution.** The analysis asks which signal is worth a human review slot. The [DIAL study](https://arxiv.org/abs/2609.31215) studies calibration and order effects. [Yagubyan (2026)](https://aclanthology.org/2026.groundlm-1.64/) studies repeated verdicts. Here the comparison holds the first grade, eligible cases and human review budget fixed within each ordered pair of judges.
- **Eligibility.** Each of 22 original judges is paired with all 21 other judges. Each ordered pair receives equal weight. Usable pool sizes range from 820 to 945 on PandaLM and 841 to 1,199 on MT-Bench. Missing responses can bias the comparison. A one-call policy in practice could cover some excluded cases.
- **Uncertainty.** Comparisons that share a prompt move together. The analysis deletes one exact prompt group at a time and recomputes both queues. The interval holds the judge panel fixed. The 462 ordered pairs reuse observations and are dependent. New prompts, model releases and repeated calls may behave differently. A reversal also changes the run, so a change alone does not isolate an order effect.
- **Variation.** Averaging over partners, another judge beats reversal for [10 of 22 original graders on PandaLM](results/pandalm_primary.csv) and [9 of 22 on MT-Bench](results/mt_bench_primary.csv). An average across this panel is a starting point for choosing a policy.

## Project files

Study 1 compares four review strategies. [Study 2](v2/README.md) asks which grades deserve a second judgment before anyone sees it. The two studies use different eligible cases and averaging rules. Compare policies within each study.

Both demos also run offline. Open the [first](demo/index.html) or [second](v2/demo/index.html) HTML file on GitHub, choose **Download raw file** and open the saved file in a browser.

| Start here | What it contains |
| --- | --- |
| [Roadmap](ROADMAP.md) | Completed checks and the [V2 implementation plan](v2/ROADMAP.md) |
| [Analysis plan](docs/protocol.md) | Local plan written before scoring, including the primary contrast and tie handling |
| [Reproduction guide](docs/reproduce.md) | Resource limits, source revision, commands and metric definitions |
| [Preparation](scripts/prepare.mjs) and [analysis](scripts/study.py) | Validation, eligibility, review queues and uncertainty |
| [Tests](tests/test_study.py) and [independent implementation](scripts/independent.py) | Hand examples and a second calculation using exact fractions |

## Data and attribution

This secondary analysis uses published labels. It involved no new model runs or reviewer recruitment. The [DIAL data card](https://huggingface.co/datasets/CSML/DIAL) lists [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) for the judgments. The public-facing outputs contain aggregate results. Raw data and record-level extracts are excluded from version control.
