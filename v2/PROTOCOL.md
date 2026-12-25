# V2 analysis plan · selective repeat judgments

**Design fixed before V2 scoring, 26 December 2026.** This is a local plan for secondary analysis. Both datasets informed V1. A successful result here would justify external validation.

## Population and claim

For a fixed original judge, the unit is an answer pair. A hit means the original grade disagrees with the recorded human vote, counting ties as a distinct third class. A repeat presents the same pair in reverse order to the same judge. The original grade stays fixed even if the repeat changes it. We estimate the value of deciding **where to request more information**, separately from the value of the final risk ranking.

Use the V1 [input hashes](../results/inputs.json) and canonical grades in the prepared grid. An eligible case has an original grade A, B or tie and integer confidence 1–5. Every comparison must have a valid human reference for evaluation. Reject an invalid reference rather than silently filtering by its value. Missing initial responses and unusable initial grades are excluded. Missing or unusable repeats stay in every policy's eligible set. A requested but unavailable repeat consumes one request and leaves the original risk unchanged.

The primary estimate is the difference **learned allocation minus uniform random allocation** in disagreements per 100 human reviews on PandaLM. Fix at most 20% repeat requests and 10% human review. Estimate a prompt-level interval. If the interval spans zero, report the direction and uncertainty without claiming an advantage. If below zero, report the loss. A positive interval supports an advantage in this replay setting only. Report the low-confidence allocation beside the primary estimate even when it performs better.

## Splits and information

1. Sort distinct PandaLM prompt digests lexicographically and assign their zero-based ranks modulo five. Every answer pair and judge attached to a prompt belongs to that fold. Fit anew on the four other folds. Predict the held-out fold only. Assert no shared prompt and once-only coverage.
2. For transfer fit on PandaLM after dropping any training prompt also in MT-Bench. Evaluate MT-Bench in one batch per judge. Report overlap counts. Never refit on MT-Bench. Transfer is exploratory and shares the original data collection process.
3. At request time, allow original judge, tie status and confidence. The original answer side is used only to compare canonical outcomes. Stable record identifiers serve only to break ties and draw a uniform allocation. Keep the prompt digest for grouping. The scoring code alone reads test human labels. The replay reveals only requested repeat verdicts.
4. Within each judge and evaluation fold of size n, allocate floor(n × request percentage / 100) calls and floor(n × review percentage / 100) reviews. Fail if a batch has no review slots. Budgets cannot pass between judges or folds. Report the achieved fractions after rounding.

## Learned rule

Use a small conditional probability table. One cell contains a judge's training cases with the same confidence and the same original tie status. No hyperparameter search. In a cell, let N be the training count, V the number with usable repeats, F the number of these where the canonical choice flips and S = V − F. Let E, Ef and Es count disagreements with humans in all N rows, flipped rows and stable rows respectively.

- Fallback risk q = (E + 1) / (N + 2). An empty cell has q = 0.5.
- Risk after a flip qf = (Ef + 4q) / (F + 4). After a stable answer qs = (Es + 4q) / (S + 4).
- Estimated availability a = V / N, or zero when N = 0. Flip probability given availability p = F / V, or zero if V = 0.
- Risk without a repeat r = a × (p × qf + (1 − p) × qs) + (1 − a) × q. Use r for unrequested cases and failed requests. A valid requested repeat replaces r with qf or qs.
- For each judge, calculate cutoff t from descending training risks r, using the last occupied training slot at the specified review rate, with a minimum of one. If training is empty, use 0.5. No held-out scores enter the cutoff.
- Define h(x) = max(x − t, 0). Rank requests by a × [p × h(qf) + (1 − p) × h(qs) − h(p × qf + (1 − p) × qs)]. This measures the expected gain from distinguishing the two usable outcomes at a fixed cutoff, discounted for missing replies. It assigns no benefit to learning that a reply is unavailable. It is an approximation to the value of reordering a finite queue. Clamp floating-point noise below 1e-12 to zero.

**Hand check.** With N = V = 10, F = S = 5, Ef = 5 and Es = 0, q = r = 0.5, qf = 7/9, qs = 2/9. At t = 0.5 the acquisition score is 5/36. A cell with identical conditional risks gets zero even if its original risk is high.

## Controls and metrics

- Compare learned, uniform random and low-confidence requests using the same final ranking by updated risk. The reference policies are no requests using r, all requests using the same updating rule, and raw low-confidence review without requests. Full access is a cost reference, not a guaranteed upper bound.
- Average seeds 0 through 9. Use separate deterministic pseudorandom priorities for request ties and review ties. Within a batch and seed share each set of priorities across policies. Break any residual tie by record ID. Use uniform request priorities for random allocation. Count each case at most once per stage. Additional calls measure attempts, not dollars or latency.
- Pool held-out folds within each judge. Compute 100 × hits / reviews and 100 × hits / available disagreements, then average the judge rates equally over the panel and seeds. If a judge has no disagreements, exclude that judge only from capture and report the count. Report raw attempts, missing replies, review slots and hits as totals across judges averaged over seeds. Judges and seeds are dependent.
- For the primary contrast, remove one prompt group at a time across the panel and reapply both budgets in affected batches, with fitted tables, fold assignment, cutoff and tie priorities fixed. Reuse unchanged batches. Use the paired jackknife standard error sqrt((G−1)/G × sum((Dg − mean(Dg))²)) for G deletion estimates Dg. Report the full gap ± 1.96 standard errors. This approximate interval conditions on the fitted policies and prompt grouping. It omits refitting and new-judge variability. Do not treat repeated seeds as extra prompts.
- Exploratory grid for both datasets covers human review at 5%, 10% and 20% and repeat allocation at 10%, 20% and 40%. Report cost references at each human capacity. Never select a new primary point from this grid.

## Audit and reporting

Check that selection is invariant to hidden outcomes and that an unrequested verdict cannot affect the final queue. Verify the headline arithmetic from aggregate counts with a separate implementation. Report missingness, judge variation and negative results. Keep row-level responses, prompt text and raw annotations out of Git. A blind manual audit requires actual reviewers and a separate rubric. No automated output counts as a manual review.

## Amendments

Record dated amendments and the stage at which they were made. Preserve the original Git revision. No V2 outcomes were consulted in preparing this plan.
