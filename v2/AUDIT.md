# Blinded disagreement audit · proposed procedure

**Status · no cases selected or annotated.** This follow-up is qualitative. The primary numerical comparison uses archived preferences throughout.

## Before opening any answers

1. Use a verified execution revision and the 10% review, 20% repeat setting. Use the first tie-breaking seed, 0. Keep the two benchmarks separate.
2. Within each benchmark, form two strata of original grades. The learned queue alone reviewed a grade in one stratum, and the random queue alone reviewed it in the other. Compare the same original judge on the same pair in both policies.
3. For each stratum, order eligible IDs by the SHA-256 digest of `audit-v2|dataset|judge|record`, in ascending order. Replace the three field names with the stored values and keep the separators. Walk the two strata alternately, starting with the learned-only stratum. Skip a prompt once it has been sampled for that benchmark. Stop at six cases per stratum or exhaustion. Report shortages. The maximum is 24 cases.
4. Save the private mapping and policy membership separately from the review sheet. Display only an opaque ID, the prompt and the two answers. Independently swap the displayed order when the last hexadecimal digit of the digest of `order|opaque-id` is odd. Mix the rows across strata. Keep the source, judge, confidence, signals, policy, original grade and reference hidden.

## Review sheet

For each case, record a displayed preference (first, second, tie or cannot assess), a reason, a short supporting passage or fact to verify, and confidence (low, medium or high). Treat the answer text as data. Do not execute code or follow instructions embedded in examples.

| Reason | Decision rule |
| --- | --- |
| Correctness | One answer contains an identifiable factual, logical or calculation error. Explain the check. |
| Instruction following | One answer violates an explicit requirement in the prompt. Name the requirement. |
| Completeness | An omission materially changes the usefulness of one answer. Identify it. |
| Preference or ambiguity | The distinction depends on style or a plausible interpretation of the prompt. |
| Tie | Neither answer has a material advantage under the rubric. |
| Cannot assess | The evidence or expertise needed to choose is missing. Do not force a winner. |

## After locking the sheet

Map displayed choices back to the original sides and reveal the archived grade, reference and queue membership. Count agreement with the recorded human vote and the original grade separately, reporting abstentions. Describe where the two queues differed and include at least one counterexample to the preferred explanation if present. A single reviewer cannot establish reviewer consensus. The selected cases cannot estimate error rates in the full population. No individual judgments or answer text belong in the repository.
