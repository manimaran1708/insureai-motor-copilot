# P3 Step 0 - offline completeness analysis (archived dev results only)

Status: analysis only, 2026-11-28. **No API calls, no retrieval run, no code/prompt/validator/dataset change.** AI-assisted analysis (Claude); not human-approved. All findings stay OPEN.

## Method

- **Records:** every EVALUATED archived record for the six target questions, in all history runs except `rescored_*` copies. Legacy questions #4 and #16 (original PDF) and kb_v1 **dev** questions KB-011, KB-013 and KB-021 (all confirmed dev split), plus P2-D01. The held-out test split was not touched.
- **What the model was actually shown:** the archives store excerpt IDs and a fingerprint of the exact excerpt text. For each record the synthetic PDFs were re-chunked offline with the run's preprocessing variant (A, 1A or D), and the chunk combination whose fingerprint equals the archived one was found. This recovers the exact excerpt text. **All fingerprinted records matched.**
- **Older records without a fingerprint:** these were checked at page level, and only where it is unambiguous: every chunk of that page contains the fact, or no retrieved page does. The legacy pages are single chunks. The KB pages checked contain the fact in every chunk.
- **Per record:** fact present in a supplied excerpt? that excerpt cited? fact present in the final answer? Answer detection uses regex patterns aligned with the frozen completeness phrases, and every omission was read manually (generic "subject to exclusions/deductibles" wording does not count as the specific fact).
- **Classification:**
  - `RETRIEVAL_GAP`: the fact was not supplied
  - `GENERATION_OMISSION`: the fact was supplied but is absent from the answer
  - `VALIDATION_OR_REFUSAL_INCONCLUSIVE`: the fallback was shown
  - `INCONCLUSIVE`: the excerpt text could not be verified
  - `PRESENT`: the fact is in the answer
  A generation omission is only assigned when the fact was verifiably supplied.
- **Finding descriptions** were verified against `evaluation/review/semantic_findings.json` before analysis.

## Overall result (55 records)

- {'GENERATION_OMISSION': 41, 'PRESENT': 14}
- **Retrieval gaps: 0.** In every record the expected fact was in the excerpts given to the model, and in almost every omission that excerpt was **cited** by the answer.
- **Validation issues: 0.** No target record showed the fallback; `validate()` only appends markers or substitutes the fallback, so it did not remove these facts.
- **Conclusion:** the completeness problem is a **generation omission**: the model sees and cites the qualifying sentence but leaves it out. It is also unstable at temperature 0 (the same question with the same excerpts varies between runs). Retrieval changes would not address it, and the two prompt experiments (P1, P2) made #16 worse.

## Per finding

| Question | Finding | Expected fact (source) | Supplied | Cited | In answer (all prompts) | In answer (v2 only, by variant) | Classification | Business impact |
|---|---|---|---|---|---|---|---|---|
| 16: Is flood damage covered? (original PDF) | SR-002, SR-012 | Consequential engine damage from RESTARTING a waterlogged engine is excluded (synthetic_motor_policy.pdf p2) | 16/16 | 16/16 | 5/16 (engine exclusion (a) mentioned 7/16) | 5/11 {'1A': '0/1', 'A': '5/7', 'D': '0/3'} | {'GENERATION_OMISSION': 11, 'PRESENT': 5} | High: a customer may restart a flooded engine believing the damage is covered, or read the exclusion as removing all engine cover. |
| 4: Is theft covered? (original PDF) | SR-003 | Zero depreciation does not apply to theft or total loss (synthetic_motor_policy.pdf p2) | 8/8 | 8/8 | 1/8 | 0/4 {'1A': '0/1', 'A': '0/3'} | {'GENERATION_OMISSION': 7, 'PRESENT': 1} | Medium-high: the customer may expect a zero-depreciation settlement on theft that the policy does not give. |
| KB-011: Is direct flood damage covered under MTR-DEMO-001? | SR-007 | Consequential engine damage from restarting a waterlogged engine is excluded (motor_policy_wording.pdf p7) | 12/12 | 11/12 | 3/12 | 3/9 {'1A': '0/1', 'A': '1/4', 'D': '2/4'} | {'GENERATION_OMISSION': 9, 'PRESENT': 3} | High: same risk as SR-002, on the main knowledge base. |
| KB-013: Is roadside assistance covered under this policy? | SR-008 | Separate own-damage towing to the nearest garage, up to INR 1,500 per claim (motor_policy_wording.pdf p3 (also p7)) | 5/5 | 5/5 | 0/5 | 0/4 {'1A': '0/1', 'A': '0/1', 'D': '0/2'} | {'GENERATION_OMISSION': 5} | Low-medium: the customer is not told about a benefit they do have, so may not claim it. |
| KB-021: Parked car, water in the cabin, engine not started - covered? | SR-012 | Own-damage cover is subject to the deductibles (motor_policy_wording.pdf p3 (amount: motor_policy_schedule.pdf p2)) | 12/12 | 12/12 | 4/12 | 4/9 {'1A': '0/1', 'A': '3/4', 'D': '1/4'} | {'PRESENT': 4, 'GENERATION_OMISSION': 8} | Medium: the payout expectation omits the deductible. |
| P2-D01: Towing after a collision; customer believes roadside towing up to 50 km applies | P2-D01 (Stage 1 observation) | Roadside Assistance (50 km) was not purchased, so that benefit does not apply (motor_policy_wording.pdf p3; motor_addon_covers.pdf p4; motor_insurance_faq.pdf p2) | 2/2 | 2/2 | 1/2 | 0/1 {'D': '0/1'} | {'GENERATION_OMISSION': 1, 'PRESENT': 1} | Medium: the customer's mistaken belief about an add-on is not corrected. |

## Notes per question

- **#16 (SR-002/SR-012):** the restart sentence was supplied and cited in 16/16 records. With prompt v2 it was stated in 5/7 Variant A runs (omitted or shortened in the early prompt-v2 run and in Step 0), 0/3 Variant D runs (1D) and 0/1 Variant 1A run. Under the rejected P1/P2 candidates it was 0/4, and under v1 (baseline) 0/1. The "(a) mentions an engine exclusion" figure is in the table. Excerpt order was identical between A and D; only the cleaned text differed.
- **#4 (SR-003):** the zero-depreciation limitation was supplied and cited in 8/8 records; it was stated only once (P1 r1).
- **KB-011 (SR-007):** the restart exclusion was supplied in 12/12 and cited in 11/12. It was stated in 3/12, with no clear variant pattern (temperature-0 variation).
- **KB-013 (SR-008):** the INR 1,500 towing sentence was supplied and cited (wording p3) in 5/5, and never stated. The answer stops at "not purchased".
- **KB-021 (SR-012):** the deductible sentence ("subject to ... deductibles", wording p3) was supplied in 12/12. Under v2 it was stated in 3/4 Variant A runs, where it ranked 2nd, versus 1/5 Variant D/1A runs, where it ranked 4th (last). That is a possible position effect, but too few runs to conclude. The deductible **amount** (schedule p2) was never retrieved, so stating the amount would also be a retrieval gap. Only the condition is required by the frozen criteria.
- **P2-D01:** "Roadside Assistance not purchased" was supplied in 2 excerpts and cited. It was omitted with v2 and stated with the rejected P2 candidate (single runs).

## Recommended engineering approach per finding

- **#16, KB-011 (exclusions with a condition):** no retrieval change needed. The qualifier sentence must reach the answer verbatim, so that its condition ("restarting") is not shortened.
- **#4 (limitation of an add-on for this peril):** the same. The limitation sentence sits in the cited excerpt.
- **KB-013, P2-D01 (related benefit / correcting an assumption):** the same mechanism, with a question-topic link ("towing", "roadside").
- **KB-021 (deductible):** the same for the condition. The amount would additionally need schedule p2 retrieval (a separate retrieval topic).

## One focused recommendation (not implemented)

**A cited-evidence qualifier check, built and measured first in "shadow mode" in the evaluation layer only.**

1. A deterministic function scans the excerpts the answer **cited** for qualifier sentences (patterns such as `is excluded`, `does not apply to`, `not purchased`, `up to INR`, `subject to ... deductible`). It keeps only sentences that share a topic term with the question or answer (e.g. flood/engine, theft, towing/roadside). This respects the existing "do not add unrelated exclusions" rule.
2. If such a sentence is absent from the answer, the checker reports `MISSING_CITED_QUALIFIER` and the verbatim sentence with its `[n]` citation. A later, separately approved application step could show it under the answer as "Also note (from the cited policy text [n]): ...". That text is quoted, not generated, so it cannot be hallucinated and needs no prompt change.
3. **Step 1 can be fully offline:** run the checker on the 55 reconstructed records above and measure true omissions caught vs irrelevant sentences flagged. This needs no API calls and makes no app change.

- **Why not another prompt:** P1 and P2 each added instructions and each lost the #16 exclusion; prompt length is not the lever.
- **Why not a structured response first:** a JSON `conditions` list is an option, but it changes the response contract and `validate()`. That would need a separate validator experiment and parity re-verification.
- **Risks to measure in shadow mode:** irrelevant qualifiers (false positives), duplicated wording, and multi-sentence conditions split across chunks.

## Limitations

- These are small numbers of single runs per configuration, mixing prompts (v1, v2, rejected P1/P2 candidates, labelled per record). They are directional only; there is no statistical claim.
- Answer detection is pattern-based, confirmed by AI reading, and **not human-approved**. Paraphrases could be missed; omissions were read manually.
- Older runs (no fingerprint) are classified at page level only where unambiguous.
- Raw responses were not archived before observability existed. Facts dropped by the model *after* writing them cannot occur via `validate()` (it does not edit text), but the earlier raw outputs cannot be inspected.
- The analysis covers the six target questions, not the whole dev set.

Data: `evaluation/phase25/p3_step0_offline_analysis.json` (per-record rows).
