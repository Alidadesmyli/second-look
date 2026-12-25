# Reproducing Second Look

## Fast path

Open [the standalone HTML](../demo/index.html) in a browser to explore every saved result. It needs no server, accounts or network. The [PDF](../output/pdf/Second-Look.pdf) contains the main comparison.

To recompute the analysis with the existing local inputs, run this from the project root on macOS.

```sh
/usr/sbin/taskpolicy -b /bin/sh scripts/reproduce.sh
```

On another system with a POSIX shell, use `sh scripts/reproduce.sh`. The script sets a CPU time ceiling of 25 seconds per child process and runs one step at a time. Background priority reduces the chance of contention on macOS. Neither measure guarantees zero contention.

## Fresh checkout

The tested analysis used Python 3.9.6, Node.js 25.8.1 and the locked [hyparquet](../package-lock.json) 1.35.3 reader. Node needs its built-in Zstandard decompressor. Python analysis uses only the standard library. The reporting script alone uses ReportLab.

```sh
npm ci --ignore-scripts --no-fund --no-audit
python3 -I -B scripts/fetch.py
sh scripts/reproduce.sh
```

The first two commands need network access on a fresh checkout. The four input files total 4,519,037 bytes. The [manifest](../data/sources.json) pins DIAL revision `5a37e7b13c0cf60d9974c5d278c2e8b2004c74fd` and their SHA-256 digests. Existing files are checked and left alone. There is no model download, key, API call for inference or access to another project.

The output directory includes the PDF. To regenerate it on macOS with ReportLab 4.4.10 and the system Georgia and Arial fonts, run `python3 scripts/brief.py` in an environment that already has ReportLab. The PDF generator uses aggregate result files only. It is independent of the analysis command.

## What happens in a run?

1. [Five tests](../tests/test_study.py) check direction, tied priorities, fractional capacity, missingness and prompt deletion.
2. [Prepare](../scripts/prepare.mjs) verifies hashes and selects the required Parquet columns. The benchmark provides the prompt, original answer identities and human vote. Each response must match the benchmark and its display order. The script maps the first displayed answer back to B when the order is swapped and checks the result against the source canonical label. It rejects duplicate keys. It retains an exact prompt digest, a record number, panel alias, human vote, two canonical verdicts and original confidence in the local CSV. The original source includes text that the scoring script does not use.
3. [Study](../scripts/study.py) schedules no workers. The CSV grid has one row per comparison and panel judge. Labels are `a`, `b`, `t` for tie or empty for unavailable. DIAL has three MT-Bench judgments marked `both_bad`, two original and one swapped. These are unavailable for this three-label task. Original confidence must be 1–5. Do not equate an absent response with agreement.
4. [Independent check](../scripts/independent.py) sorts priorities and uses rational arithmetic at the 10% boundary. The primary program instead accumulates counts in bins. Both methods share the prepared CSV, so the independent check tests the estimators, while the upstream assertions check the labels.
5. [Diagnostic](../scripts/diagnose.py) computes actual selection probabilities for each flag status and separates expected hits by human tie status. This exploratory check was added after the main results. It must reconstruct both original yields for every ordered pair.
6. [Verify](../scripts/verify.py) compares independent estimates, counts and wins, checks 240 policy-by-budget entries against the chart data and recomputes capture. It builds the single HTML file from [the template](../scripts/demo.html) and verified aggregates.

## Estimator

For each ordered judge pair, let *n* be the number of cases with all required signals. At review fraction *b*, the queue has *bn* slots in expectation. Work from highest to lowest priority. For a group of *m* tied cases, *d* disagreements and *r* remaining slots, the expected number of disagreements found in that group is `min(r, m) × d / m`. This is the mean over uniform tie breaks, including random rounding of a fractional last slot. The reference label enters the evaluation only after assigning priority.

- **Yield per 100 reviews** equals 100 times expected disagreements found divided by *bn*. Average these rates equally over the 462 ordered pairs.
- **Found per 100 initial grades** equals the mean yield times *b*.
- **Capture percentage** equals 100 times found per 100 initial grades divided by the mean random yield. This ratio of panel means weights each pair equally before division.
- **Uncertainty** uses the difference between the second-judge and reversal yields at 10%. For *G* prompt groups, let *Dg* be the recomputed panel difference excluding group *g*. The jackknife standard error is `sqrt((G−1)/G × sum((Dg − mean(Dg))²))`. The approximate interval is the full estimate plus or minus 1.96 standard errors. It covers prompt sampling under independent groups with fixed judges. It does not quantify uncertainty across new panels.

## Evidence map

| Output in [results](../results/) | Unit |
| --- | --- |
| [inputs.json](../results/inputs.json) | Counts of responses, missing slots, human ties, distinct prompts and prepared CSV hashes |
| [summary.json](../results/summary.json) | Mean yields at 10%, contrast, jackknife and decisive-only sensitivity |
| [independent.json](../results/independent.json) | Independent 10% results and coverage |
| [diagnostic.json](../results/diagnostic.json) | Human-tie and decisive contributions with the original queues fixed |
| [PandaLM pairs](../results/pandalm_pairs.csv) and [MT-Bench pairs](../results/mt_bench_pairs.csv) | One row per ordered pair. Hits in flag columns are counts before the review budget is applied |
| [PandaLM grades](../results/pandalm_primary.csv) and [MT-Bench grades](../results/mt_bench_primary.csv) | One row per original panel judge, averaged over partners |
| [PandaLM curve](../results/pandalm_curve.csv) and [MT-Bench curve](../results/mt_bench_curve.csv) | Four policies at each integer percentage from 1 to 30 |
| [PandaLM deletions](../results/pandalm_deletions.csv) and [MT-Bench deletions](../results/mt_bench_deletions.csv) | Contrast after deleting one prompt group, indexed by sorted digest |

The full offline reproduction on 26 December 2026 took 8.22 seconds on the project Mac at background priority. It regenerated identical bytes for all 13 files under results and the HTML demo. This is one local timing. Data acquisition, the separate PDF render and browser checks are outside that measurement.
