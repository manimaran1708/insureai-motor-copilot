# P3 iteration 2 - bounded offline refinement: report

Status: evaluation only, 2026-11-29. **Zero API calls; no app, prompt, validator, retrieval, dataset or PDF change.** These are
**NON-INDEPENDENT development results**: iteration 2 was designed after seeing iteration 1 on the same 55 records. Labels are
inherited from iteration 1, or fresh and AI-assisted (Claude); **not human-approved**. All 18 findings stay OPEN.

- **Protocol:** `evaluation/phase25/p3_iter2_protocol.json` (SHA-256 `2fad6ab1...`), frozen before the engine was modified. It
  includes the reconciled iteration-1 baseline.
- **Engine:** `evaluation/qualifier_check.py` iteration 2 (`c80200cc...`); iteration 1 (`8120d8c5...`) is preserved in commit `a1b99ac`.
- **Results:** `evaluation/phase25/p3_iter2_results.json`. Run once; no rule was changed after seeing the results.

## 1. Iteration 1 reconciliation (frozen results, not modified)
- **Recall is record-level:** 40/41 records. The miss is KB-011 1D D-r2, where the restart excerpt was supplied but not cited.
- **True positives are flag-level:** 41 target flags. One record (P2-D01 Stage 1) had two matching flags, because two excerpts
  state the Roadside Assistance status.
- **High-risk:** 26/27 (#16 11/11, #4 7/7, KB-011 8/9).
- **Categories:** per-category counts sum to 49 for 40 records, because 9 records carry two categories on one flag: 8 KB-021
  condition+deductible and P2-D01 add-on+limit.
- **All 221 flags:** 41 TP + 6 target flags on complete records + 14 relevant + 6 already stated + 43 ambiguous + 111 irrelevant.
- **Precision and F1:**
  - strict = 55/221 = **24.9%**
  - lenient = 55/178 = **30.9%**
  - F1 = **0.397**, which mixes flag-level precision with record-level recall
- **The 6 wrong target flags:** KB-021 x4 (paraphrased deductible condition), #4 P1-r1 ("or total loss" not repeated), and P2-D01
  Stage 2 (heading-led quote).
- **Unresolved by instruction:** 76 AMBIGUOUS labels and 203 unreviewed uncited flags. These remain documented limitations.

## 2. Changes (as frozen)
- **A. Credible-heading sections only.** A new rule detects short glued headings ("Accessories Accessories are..."). Sentences
  under no credible heading need direct relevance. Add-on status lines always need direct relevance.
- **B. Glued heading/header/footer separated from the quoted body.** The quote is still an exact substring (span recorded).
  Page furniture disqualifies a heading.
- **C. Amounts ignore identifier digits.** Percentages are supported, and 4,321 = 4321.
- **D. Stemming keeps "loss/glass/bonus".** "zero-dep" matches depreciation.
- **E. Presence check.** The marker must be anchored to the qualifier's own terms in the same answer sentence, and all amounts,
  all causal-condition terms and (for exclusions/exceptions) the subject must be present. For compound lists, only the item the
  question is about is required. Term coverage now sets confidence only. The broad "only" marker was removed.
- **F. Ranking.** Flags are ranked by severity + relevance + confidence, with a top-3 display cap. Primary metrics are uncapped.

## 3. Results (cited scope = primary)

| | Iteration 1 | Iteration 2 (uncapped) | Iteration 2 (top-3 cap) |
|---|---|---|---|
| Known omissions detected (record recall) | 40/41 (97.6%) | **40/41 (97.6%)** | 40/41 |
| Strict precision | 24.9% (55/221) | **50.0% (50/100)** | 52.6% (50/95) |
| Lenient precision | 30.9% | **69.4%** (50/72) | 74.6% |
| F1 (strict) | 0.40 | **0.66** | 0.68 |
| High-risk exclusions detected | 26/27 | **26/27** | 26/27 |
| Complete records wrongly flagged on target | 6/14 | **1/14** | 1/14 |
| Flags per record | 4.02 | **1.82** | 1.73 |
| Flag breakdown | 41 TP / 6 FP target / 14 R / 6 AS / 43 A / 111 I | 41 TP / 1 FP target / 9 R / 0 AS / **28 A** / **21 I** | |
| Negative controls (36): flags per record | 3.39 (122) | **2.22** (80: 42 I, 26 A, 11 AS, 1 R) | 1.75 (63) |
| Runtime | 5.2 ms per record | 7.0 ms per record (max 53 ms, first call) | |

R = relevant omission, AS = already stated, A = ambiguous, I = irrelevant.

- **Exploratory targets:**
  - recall >= 80%: **met**
  - no missed *cited* high-risk exclusion: **met** (the one miss was uncited)
  - strict precision >= 80%: **not met (50%)**
- **Secondary (cited + uncited):**
  - recall 41/41, high-risk 27/27
  - 170 flags, of which 110 new uncited flags were not reviewed
  - precision lower bound 30% (51/170)

## 4. Remaining errors
- **False negative (1):** KB-011 1D D-r2, an uncited excerpt. Only the uncited pass finds it.
- **Wrong target flag (1):** P2-D01 Stage 2. A heading containing "(not purchased ...)" is glued to a description sentence, so the
  answer's "does not include the optional Roadside-Assistance add-on" is not anchored to that sentence's terms.
- **Remaining wrong/ambiguous target flags (49):**
  - **#16 "engine protection is not included." x16 (AMBIGUOUS):** same section as the flood text. It is related, but it is not a
    qualifier of flood cover.
  - **KB-011 x23 (12 "Accessories..." IRRELEVANT, 11 "Engine protection is not included under MTR-DEMO-001." AMBIGUOUS).** **Root
    cause found after the run: the question's policy identifier "MTR-DEMO-001" becomes the topic token `mtrdemo001`, which "matches"
    any sentence or section mentioning the policy number.** This single defect accounts for about half of the remaining wrong or
    ambiguous target flags. It is **not fixed** (that would be repeated tuning); it is documented for any future iteration.
  - **Other:** KB-013 routine-servicing x5 (IRRELEVANT); P2-D01 cashless-payment and general-condition sentences x4; KB-021 restart x1.
- **Controls:** 26 AMBIGUOUS mostly reflect add-on complements and related settlement details; these need a human decision.

## 5. Recommendation: **B. Retain the qualifier engine as an evaluation-only diagnostic**
- **What improved:** precision doubled (25% -> 50%) and warnings fell by more than half, with recall and high-risk detection
  unchanged.
- **Why not more refinement:** 50% is still substantially below the 80% target, the result is non-independent, and about half of
  the remaining noise comes from relatedness judgements (AMBIGUOUS) that rules cannot settle reliably.
- **Why not A:** a live confirmation run (option A) is not justified yet.
- **Why not C:** the engine is useful offline, to find high-risk omissions with exact quotes when reviewing evaluation runs.
- **Next:** move on with application development rather than another open-ended refinement cycle. The frozen confirmation dataset
  (`evaluation/p3_confirm_v1/questions.json`) stays available for any future, separately approved iteration or for evaluating app
  answer completeness.
