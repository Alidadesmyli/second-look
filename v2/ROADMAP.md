# Second Look V2 · Spending a limited second-judgment budget

**Status · archived-data replay complete, blinded case audit pending.** The [report](README.md) shows a gain of 1.57 disagreements per 100 reviews for learned versus random repeat requests on PandaLM. The approximate 95% interval includes zero (−0.04 to +3.18). Version 1 is preserved at [65059d9](https://github.com/Alidadesmyli/second-look/tree/65059d9).

| Stage | Evidence |
| --- | --- |
| 01–02 | [Plan](https://github.com/Alidadesmyli/second-look/commit/159bf6a) and [protocol](https://github.com/Alidadesmyli/second-look/commit/38762e9) committed before implementation |
| 03–05 | [Input audit](results/inputs.json) covers 20,601 eligible PandaLM grades and 25,786 eligible MT-Bench grades with zero exact prompts shared across datasets |
| 06 | [Hosted run](https://github.com/Alidadesmyli/second-look/actions/runs/52559107663) passed 17 synthetic tests and the first-fold budget check for six policies |
| 07 | [71,280 aggregate rows](results/counts.csv) across nine budget pairs per dataset and [164 paired prompt deletions](results/deletions.csv) for the primary comparison |
| 08 | [Independent arithmetic checks](results/verification.json) passed. The [blinded review](AUDIT.md) awaits human annotation |
| 09 | [Report and reproduction commands](README.md) and [standalone dashboard](demo/index.html) with the two measured grids |

**Next research step.** Conduct the blinded case audit under the saved rubric. The existing study uses recorded preferences throughout. It cannot establish why individual reviewers would disagree with a judge.

## 1. Decision and boundaries

For every 1,000 initial AI grades, a team can afford up to 200 repeat judgments and 100 human reviews. Which 200 should it repeat with the answers reversed? The goal is to catch more disagreements with recorded human votes than random requests for the same cost. The original grade stays fixed. Reviewers cannot use the human answer when deciding which grade to review.

The main advance over V1 is a learned rule that estimates when more information can move a case into or out of the review queue. A case may be high risk yet already certain to receive review. An additional judgment on that case may add little.

**Resource priority.** The primary experiment on the development machine takes precedence. Limit local activity to editing, reading small files, repository operations and resource checks while on battery or under memory, thermal or CPU pressure. Do not start local fits, test runs, data preparation or browser sessions under those conditions. No local inference, parallel runs, environment changes, new datasets or background watchers. A hosted run is optional, requires an authorised execution environment and must stay within its included allowance. If neither route is available, mark execution as deferred and complete independent design, code and review tasks. Never interrupt another project.

## 2. Delivery sequence

### 01 · Plan and preserve the baseline

- [x] Confirm a clean starting revision and identify inputs without rerunning V1.
- [x] Establish the safety gate, ownership and execution order. Keep V2 code and artifacts separate.
- [x] Put this roadmap under version control before implementation.

**Exit check** — the roadmap can be reviewed on its own and V1 estimates, dashboards and scripts remain intact.

### 02 · Freeze the protocol

- [x] Define the [eligible population](PROTOCOL.md) using original information. Keep missing reverse responses in the pool and charge attempted requests.
- [x] Fix fold assignment by prompt, cross-benchmark overlap handling, policy inputs, smoothing, budgets, ties, seeds and the primary contrast before scoring.
- [x] Specify the comparison for each of three possible outcomes. A loss, a near tie and a gain should all be reportable.
- [x] Record which findings are exploratory. Both benchmarks have been examined in V1.

**Exit check** — an independent reader can reproduce one decision from a small count table. A saved protocol revision precedes scoring.

### 03 · Verify data boundaries

[Input checks and splitter](cohort.py) · [synthetic data checks](test_cohort.py) · [input audit](results/inputs.json)

- [x] Use the two existing derived CSVs and V1 digests. Check grid dimensions, canonical label vocabulary, plausible confidence, unique record and judge keys, prompt identity and consistent human labels.
- [x] Count excluded initial grades, missing repeats, exact prompt overlaps and eligible rows by judge. Publish only aggregate checks.
- [x] Split by exact prompt before fitting. Test that all answer pairs and judges for a prompt travel together. Exclude overlapping test prompts from transfer fitting.

**Exit check** — stop on changed input hashes, unexpected labels, missing grid cells or any train/test prompt overlap.

### 04 · Implement the replay simulator

[Simulator](policy.py) · [independent test cases](test_policy.py) · [batch counters](results/counts.csv)

- [x] Separate visible information, a repeat-response lookup and the scoring labels. Make requests from visible cases and fitted training counts only.
- [x] Enforce hard integer limits on each decision batch. Charge failed lookups, prevent duplicate calls and fill residual review slots with the common fallback ranking.
- [x] Save enough aggregate counters to check attempts, missing responses, reviews and hits. Use stable IDs only for tie resolution.
- [x] Check a tiny queue against hand calculations. Keep human labels outside the request interface. Verify that changing hidden responses leaves requests unchanged and changing only unrequested responses leaves the final queue unchanged.

**Exit check** — a hidden-label leak, an extra request or a budget violation must fail the tests.

### 05 · Fit the decision rule and controls

- [x] Implement the estimator for disagreement risk before and after a repeat from training counts by judge, original confidence and tie status.
- [x] Estimate the value of an additional judgment around the human review cutoff. Check zero information, no training examples and unavailable responses.
- [x] Compare the learned allocation with uniform random requests and low-confidence requests using the same final ranking. Include no requests, all requests and raw confidence as references.
- [x] Average common, predetermined tie-breaking seeds. Do not count them as independent observations.

**Exit check** — test by hand that a useful, uncertain repeat can outrank an uninformative high-risk case. The controls spend the same request budget.

### 06 · Validate before real-data evaluation

Static review tightened the malformed-input fixtures to reject the intended error, checked that unavailable repeats retain their cost, and added a [direct comparison](test_evaluate.py) between replaying all folds and replacing just the affected fold. The [run at 4057002](https://github.com/Alidadesmyli/second-look/actions/runs/52559107663) passed these checks on Ubuntu 24.04 with Python 3.12.3 and Node 24.22.3. The preflight used the first PandaLM fold for the alphabetically first judge. It took 0.22 seconds and peaked at 43,596 kB of resident memory. The serial evaluation took 27.36 seconds and peaked at 48,716 kB. These timings cover the replay commands only.

- [x] Run the synthetic tests in a safe environment. Check one real batch and its resource use before expanding. The first fold served as this check. The original plan called for the smallest batch, and the workflow did not compare batch sizes.
- [x] Independently verify the key formulas and budget accounting. Review the data flow for leakage, especially missing repeats and prompt reuse.
- [x] Record the source revision, execution environment and input digests. Stop on any failed gate. Correct issues in a separate commit and rerun affected checks.

**Exit check** — no benchmark result is presented as verified before the tests pass.

### 07 · Estimate the effect

- [x] Run grouped out-of-fold evaluation on PandaLM. Train only on eligible PandaLM prompts for the exploratory MT-Bench transfer check.
- [x] For each policy report disagreements per 100 reviews, fraction of disagreements found, actual reviews, attempted repeat calls and missing repeats. Show variation across original judges.
- [x] Estimate paired prompt-level uncertainty under the frozen protocol. Distinguish variability across prompts from random tie resolution and from model uncertainty.
- [x] Check the two-budget grid and mark all nonprimary combinations exploratory. Include the full-cost reference even if it loses.

**Exit check** — no tuning after viewing test outcomes. Equal-cost comparisons must reconcile and all reported metrics must have explicit denominators.

### 08 · Audit and challenge the findings

- [x] Independently recompute the primary contrast from batch-level counts. Check that reported attempts remain below capacity and that seed averaging preserves the paired design.
- [ ] Inspect cases where the policies choose different grades. Define a blind review rubric before revealing human votes. Keep raw text and working annotations local.
- [x] Separate automatic diagnostics from human annotation. If no human annotations exist, label the manual audit pending. Do not infer population frequency from selected cases.

**Exit check** — publish the limits of the check and distinguish implementation evidence from empirical claims.

### 09 · Explain and package

- [x] Provide a two-budget view showing human capacity, extra requests, yield and capture. Show only computed budget settings. Do not interpolate a result between settings.
- [x] Summarise the primary result and uncertainty, the strongest simple baseline, a failure case and practical limitations. Identify the conditions under which no second judgment is worth requesting.
- [x] Save reproducible commands, tests and a clear statement about the transfer data. Verify links, output provenance and the previous version.
- [x] Package the five aggregate results and standalone dashboard for publication. Report the checks that passed. Keep raw judgments and working notes private. Use no paid services.

**Exit check** — a reader can trace the headline comparison to saved counts, identify what remains untested and reproduce it without running an LLM.

## 3. Ownership and checkpoints

The lead maintains the protocol, integrates code and is solely responsible for authorising any execution and synchronising GitHub. A methods reviewer challenges assumptions. An implementation contributor works on an isolated module. A separate checker writes independent tests or reviews outputs without changing production logic. Work can proceed in parallel on separate files. Experiments run serially.

Git checkpoints cover the plan, frozen protocol, implementation and tests, then verified outcomes when available. Review each staged diff and confirm the upstream revision. Keep raw judgments, credentials, personal notes and machine-specific logs out of commits.

## 4. Beyond V2

A genuinely fresh benchmark belongs to a later validation study. Record its eligibility criteria before inspecting labels, check for prompt overlap and freeze the V2 rule before use. Price and latency claims also require separate evidence. A subsequent human study would need its own sampling protocol and annotations.
