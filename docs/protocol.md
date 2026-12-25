# Analysis plan · version 1

Written on 26 December 2026 before calculating policy results. This is a local plan for secondary analysis of public data. It has no external preregistration. Log any changes below.

## Decision and primary comparison

A grader already picked answer A, answer B, or a tie. Which decisions should humans check? Hold that original-order decision fixed. A disagreement means its canonical label differs from the published human label. This measures agreement with a recorded preference. It does not establish factual error, human infallibility, or the effect of actual human intervention.

Use DIAL's PandaLM comparisons as the primary dataset and its first-turn MT-Bench comparisons as a separate replication. Both use the same judging study. Analyse them separately. Use the same frozen procedure for both.

The primary contrast is **another judge minus reversed order in disagreements found per 100 reviews at 10% capacity**. Both use one additional recorded judgment per item. One may expose shared blind spots less often than the other. Neither is assumed to win. Equal call counts need not imply equal prices. Confidence and random selection are one-call alternatives.

## Cohort and budget

- Use every ordered pair of distinct panel judges. For each pair, the first is the original grader. The other supplies a second opinion in the original order. Never choose the second judge based on agreement with humans.
- Within each pair, use the same comparisons for every policy. Require a human verdict, an original verdict and confidence from 1 to 5, a swapped verdict for the first judge, and an original verdict for the second judge. Validate displayed choices against canonical labels and orders. Reject duplicates and inconsistent human labels. Document missingness, label mappings and coverage. Include ties as a third outcome. Exclude unknown labels. Repeat with decisive human votes only.
- Each pair gets exactly the stated fraction of its eligible pool in expectation. Prioritise (i) disagreement with the other judge, (ii) disagreement with the same judge after reversing answer order and mapping back, (iii) lower original confidence, or (iv) random selection. Break equal priorities uniformly in expectation, including fractional capacity. No human labels enter priorities. With too few flags fill the remaining slots uniformly from unflagged decisions.
- Report mean yield per 100 reviews over ordered pairs with equal weights, plus disagreements found per 100 initial decisions and the fraction of disagreements captured. Define the latter as the ratio of the two panel means, found and available per 100 decisions. Do not treat ordered pairs as independent observations. Secondary checks cover 5%, 20%, and the 1–30% range for the demonstration. Report variation across original judges and include contrary results.
- Assess primary contrast uncertainty by deleting each distinct prompt group in turn, recalculating the 10% queues and forming a paired cluster jackknife standard error and approximate normal 95% interval. Keep the panel fixed. Group comparisons by exact prompt text within a dataset using a digest. This describes sample sensitivity under independent prompt groups and cannot quantify model sampling variation. Report the number of groups. Check sensitivity to ties by retaining decisive human votes only.

## Checks and reporting

Use a hand-worked boundary tie, direction checks, and an independent recomputation from the saved inputs. Check if any baseline performs just as well with fewer judgments. Report whole-panel averages, differences in percentage points, eligible counts and limits. Avoid generalising to other judge panels, new tasks, or production performance. Swapping answers changes the run as well as the order, so a change alone does not isolate a causal position effect.

## Sources

- [DIAL data documentation](https://github.com/JinHongDu-Lab/DIAL/blob/5a37e7b13c0cf60d9974c5d278c2e8b2004c74fd/data/README.md) and [dataset card](https://huggingface.co/datasets/CSML/DIAL)
- [DIAL paper](https://arxiv.org/abs/2609.31215) and [a repeated-judgment study](https://aclanthology.org/2026.groundlm-1.64/)

## Changes after the plan

None so far.
