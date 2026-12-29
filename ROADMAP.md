# Second Look research roadmap

**Both benchmark studies have been run and checked.** [Version 2 results](v2/README.md) follow a separate [protocol](v2/PROTOCOL.md). A blinded human audit and an independent external test remain open.

## Version 1 · Which grades deserve human review?

| Step | Evidence | Status |
| --- | --- | --- |
| 1. Define the decision | Hold the original grade fixed and let people inspect 10% of the eligible grades. | Complete |
| 2. Specify the comparison | The [analysis plan](docs/protocol.md) specifies another judge minus reverse order, uniform tie breaking and prompt-level uncertainty. | Complete |
| 3. Check the records | The [input audit](results/inputs.json) covers both answer orders, 22 judges and 92,774 recorded judgments. | Complete |
| 4. Test the scoring rules | [Hand examples](tests/test_study.py) check eligibility, direction, ties, fractional capacity and prompt deletion. | Complete |
| 5. Estimate the difference | [PandaLM and MT-Bench results](results/summary.json) include the planned check on decisive human votes. | Complete |
| 6. Check the calculation | [Independent implementation](scripts/independent.py) agreed on all eight 10% yields to within 1e-10. | Complete |
| 7. Build the [offline demo](demo/index.html) | Checked both datasets, the 30% endpoint and reset to 10%. | Complete |
| 8. Report and reproduce | The [research note](output/pdf/Second-Look.pdf) reports results and limits. [Reproduction instructions](docs/reproduce.md) include source checks and resource limits. | Complete |

### Evidence history

- The local plan preceded scoring on 26 December 2026. Its initial SHA-256 was `451819556ac8ba34666d8de1b6b1e00c332adc18e1242cf1e5f69ecdbdfa2889`. This was a local record without external preregistration.
- The [fixed-queue breakdown](results/diagnostic.json) was added **after** observing the sensitivity to tied human votes. It explains how the observed difference splits across outcomes. It cannot establish why the two datasets differ.
- The original offline rerun reproduced all 13 aggregate files and the dashboard byte for byte. The dashboard and PDF subsequently received editorial updates. The numerical estimates remain unchanged.

## Version 2 · When is a second judgment worth requesting?

The [automated run](https://github.com/Alidadesmyli/second-look/actions/runs/52559107663) completed the replay and its arithmetic checks. The [estimated difference](v2/results/verification.json) on PandaLM is +1.57 per 100 reviews, with an approximate 95% interval of −0.04 to +3.18. See the [interactive results](https://alidadesmyli.github.io/second-look/v2/) and [remaining work](v2/ROADMAP.md).

**Question.** Suppose people still review 100 of every 1,000 grades, but the system can request only 200 additional judgments. Can it recover more disagreements than spending those 200 requests at random?

The first study uses a second judgment for every eligible case under the two-call policies. The new decision is which cases merit that expense. Existing verdicts let the experiment simulate the choice by hiding unrequested judgments.

1. **Write a separate protocol.** Fix 10% human capacity and 20% extra judgments. Start with reversed order as the extra judgment. Specify eligible cases, rounding, fallback for a missing second grade, tied scores and how to count actual requests. Freeze the primary difference in disagreements per 100 human reviews against random allocation of the same extra calls.
2. **Build a small simulator.** Expose only the original grade, its confidence and original judge identity before a request. Hide human votes at prediction time. Reveal a reversed verdict only when requested. A test should alter every hidden outcome and confirm that the first-stage choices stay unchanged.
3. **Compare simple policies fairly.** Allocate requests at random, by low confidence, or by estimated improvement from a second judgment. Fit a small lookup table or regularised model using training prompts only. Use the same rule for constructing the final review queue across allocation policies. Include confidence alone and reversal for every case as cost references. A full-budget method need not perform best.
4. **Test generalisation.** Keep every comparison for a prompt in the same fold. Use PandaLM for development and MT-Bench as an already-explored transfer check. Both informed the initial analysis. Reserve a compatible, independently collected dataset for a fresh test after freezing the policy. State the limitation if none is available.
5. **Audit the failures.** Inspect a small, blinded sample of cases where the policies choose different grades. Record a rubric and decisions before revealing the archived labels. Separate ambiguity, ties and clear mistakes. This qualitative sample cannot estimate population prevalence.
6. **Report the trade-off.** Show yield, capture, actual extra judgments and uncertainty grouped by prompt. Show a negative finding if a simple rule performs as well as a learned policy. Release the simulator, tests and a two-budget demo alongside the unchanged version 1 baseline.

### Practical limits

Run the simulation in small serial batches using saved judgments. Begin with a hand-checked example and measure its cost before extending it. The proposed study needs no new LLM calls or GPU training. Dollar-cost claims would require separate evidence on prices and token usage.
