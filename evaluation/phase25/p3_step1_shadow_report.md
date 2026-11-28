# P3 Step 1 - offline shadow-mode qualifier detection: iteration 1 report

> **Owner decision (2026-11-28):** accepted as an **evaluation-only experiment**. **The precision acceptance criterion FAILED**
> (24.9% strict / 30.9% lenient vs >= 80%). **Not approved for production or app integration.** Iteration 2 and the SR-016
> response-status design are pending approval.
>
> **Metric reconciliation note (documentation fix, results file unchanged):** the 221 cited-scope flags break down as
> 41 target flags on known omissions (TP) + 6 target flags on complete records (wrong) + 14 RELEVANT_OMISSION + 6 ALREADY_STATED
> + 43 AMBIGUOUS + 111 IRRELEVANT = 221. Strict precision = (41 + 14) / 221 = 24.9%. An earlier version of the "Flags per target record"
> row below omitted the 6 wrong target flags. Still open: the cited-plus-uncited scope has 203 extra flags (160 targets, 43 controls)
> that were not reviewed individually, so that scope's precision is only a lower bound.

Status: evaluation only, 2026-11-28. **No API calls, no app/prompt/validator/retrieval change.** The engine is not imported by `src/` or
`app.py`. Labels and verdicts are AI-assisted (Claude), **not human-approved**. All 18 findings stay OPEN.

## Frozen inputs
- **Protocol:** `evaluation/phase25/p3_step1_protocol.json` (SHA-256 `9bafb59f...`), frozen before the engine existed.
- **Records:** `evaluation/phase25/p3_step1_records.json` (`8758118d...`).
  - **55 target records:** 41 known omissions and 14 records complete on their target fact.
    - Evidence: 41 `EXACT_FINGERPRINT`, 13 `PAGE_LEVEL_SINGLE_CHUNK` (exact), 1 `PAGE_LEVEL_AMBIGUOUS`.
  - **36 negative controls** (all `EXACT_FINGERPRINT`): the other questions of the Step 0 dev and original-PDF runs. No held-out data.
- **Engine:** `evaluation/qualifier_check.py`, iteration 1, SHA-256 `8120d8c5...`. **Run once**; no rule was changed after seeing results.

## How the engine works (transparent rules)
1. **Scope.** Only the cited excerpts are checked. An optional second pass also checks uncited excerpts, and those flags are marked
   "supplied but not cited". Invalid citation IDs are ignored, with a warning.
2. **Segmentation.** Sentences end at `. ! ?`, and clauses are split at `;`. Each quote keeps its exact character span in the
   excerpt. Headings glued to sentences by the flattened PDF text are detected where a capitalised word follows a lowercase content
   word; they start a new "section".
3. **Qualifier categories.** Regex rules detect:
   - `EXCLUSION`, `EXCEPTION_RESTRICTION` and `ADDON_STATUS` (purchased / not purchased)
   - `DEDUCTIBLE`, `MONETARY_LIMIT`, `COVERAGE_CONDITION` and `ELIGIBILITY`
   A positive purchase status is informational and never flagged.
4. **Relevance.**
   - **HIGH:** the sentence shares a topic term with the question, directly or through a small generic motor-insurance concept
     lexicon (e.g. flood/water/waterlogged, towing/roadside, deductible/excess).
   - **MEDIUM:** another sentence in the same section shares one. This is allowed only for cover-removing or conditioning
     qualifiers.
   - Otherwise the sentence is rejected as irrelevant.
5. **Already in the answer?** Checked per category:
   - a deterministic marker in the answer (e.g. "not covered" counts as an exclusion, "excess" as a deductible)
   - at least 50% of the qualifier's own terms present
   - every amount present (1,500 = 1500)
   - every condition term between a causal word and the trigger present ("from **restarting** a waterlogged engine is excluded")
   - hyphenation normalised ("water-logged" = "waterlogged")
6. **Negation mismatch.** For cover-removing qualifiers, the answer sentence with the same terms has the opposite polarity.
7. **Output.** A `POTENTIAL_MISSING_QUALIFIER` flag with:
   - the exact quote, its span, file, page and citation ID
   - categories, high-risk flag, relevance level and basis, missing reason (`QUALIFIER_NOT_IN_ANSWER`, `PARTIAL_CONDITION_MISSING`
     or `NEGATION_MISMATCH`) and detail
   - confidence and an uncertainty list
   Duplicate sentences are merged, listing all their citation IDs. A separate `NO_PURCHASE_EVIDENCE` advisory is raised when the
   answer relies on an add-on whose purchase status appears in no excerpt. The answer is never changed.

## Results (iteration 1, primary = cited scope)

| Metric | Result | Exploratory target |
|---|---|---|
| Recall (target omissions detected) | **40/41 = 97.6%** | >= 80%: met |
| Precision, strict (AMBIGUOUS = wrong) | **55/221 = 24.9%** | >= 80%: **not met** |
| Precision, lenient (AMBIGUOUS excluded) | 30.9% | **not met** |
| F1 (strict) | 0.40 | |
| High-risk exclusion/limitation omissions (#16, #4, KB-011) | **26/27 detected**, 1 missed | |
| Complete records flagged on their target fact | **6/14** (wrong flags) | |
| Flags per target record | 4.0 (221 flags: 41 target TP, 6 target on complete records, 14 other relevant omissions, 6 already stated, 43 ambiguous, 111 irrelevant) | |
| Negative controls (36 dev records) | 122 flags (3.4 per record): 3 relevant, 15 already stated, 33 ambiguous, 71 irrelevant | |
| Runtime | mean 5.2 ms per record (max 13.8 ms); 415 ms for all 91 records | |

- **Detection by category** (target omissions): EXCLUSION 19/19, EXCEPTION 7/7, DEDUCTIBLE 8/8, COVERAGE_CONDITION 8/8,
  MONETARY_LIMIT 6/6, ADDON_STATUS 1/1. The 1 miss had no flag at all.
- **Secondary (cited + uncited) scope:** recall 41/41, but 7.0 flags per record. Its extra uncited flags were not reviewed one by
  one, so its precision is a lower bound.
- These are single runs on a selected, non-blind sample, so they **do not demonstrate generalisation**.

## Examples
**Successful detections**
- **#16, Step 0 (prompt v2):** the answer said "consequential engine damage from a water-logged engine is excluded". The flag:
  `PARTIAL_CONDITION_MISSING`, quote "Consequential engine damage from restarting a waterlogged engine is excluded;"
  (synthetic_motor_policy.pdf p2, [1]), `missing_condition_terms: ["restart"]`. That is exactly SR-002.
- **KB-013, Step 0:** `MONETARY_LIMIT`, quote "Towing Reasonable towing charges to the nearest garage after an insured event are
  reimbursed up to INR 1,500 per claim under own damage." (wording p3, [3]), `missing_amounts: ["1500"]`, HIGH relevance via
  towing/roadside.
- **#4, Step 0:** `EXCEPTION_RESTRICTION`, quote "Zero depreciation does not apply to theft or total loss." (p2, [1]), high-risk,
  HIGH confidence.

**Unsuccessful detections**
- **False negative:** KB-011, 1D D-r2. The restart sentence was supplied but **not cited**, so cited-only scope cannot see it. The
  uncited pass finds it.
- **Wrong target flags on complete answers (presence check too strict):**
  - **KB-021 x4:** "Coverage is subject to the usual policy terms, conditions and any applicable deductibles". Term coverage was 0.4
    because the answer says "terms" where the source says "exclusions".
  - **#4 P1-r1:** "zero-dep ... does not apply to theft". Flagged because "total loss" is absent.
  - **P2-D01 Stage 2:** "does not include the optional Roadside-Assistance add-on". The flagged quote begins with a heading, so its
    subject terms were not found.
- **Irrelevant flags (the main precision problem):**
  - **Section relevance on pages without detectable headings.** The Schedule add-on list, FAQ pages and the Accessories paragraph
    collapse into one "section". For example "Accessories are covered only if declared in the Schedule." is flagged for flood
    questions, and every "X - not purchased" line for a roadside question.
  - **Headers glued to the first sentence.** "Motor Insurance | Sample Policy MTR-DEMO-001 ... Normal wear and tear ... are
    excluded" is flagged for a commercial-use question.
- **Bugs found:**
  - the policy-number digits "001" are treated as an amount, so KB-003 ("INR 1,000") is flagged as missing an amount
  - "loss" is stemmed to "los"

## Recommendation: **B. Revise the heuristic**
Recall is high, including 26/27 high-risk exclusions, and the flags pinpoint real omissions with exact quotes. But at 25-31%
precision and about 4 flags per answer, it would bury the real omissions in noise. It is not ready for independent confirmation
(option A), and it should not be integrated into the app. It is not rejected (option C), because the true positives are precise and
explainable.

**Proposed iteration 2 changes (not implemented):**
1. Use same-section relevance only when the section has a real detected heading; otherwise require direct relevance.
2. Strip header and footer patterns (`| Page n of m`, the policy-number line) before segmentation.
3. Ignore digits inside identifiers (`ABC-123`), and fix the `-ss` stemming.
4. In the presence check, accept the qualifier when the answer has the category marker and all amounts and condition terms. Use
   term coverage only to grade confidence, not to decide.
5. Rank flags (high-risk + HIGH relevance first) and cap low-confidence flags.

Because iteration 2 would be designed after seeing these 55 records, its score on them must be reported as a separate, **non-independent**
iteration. Confirmation needs **new dev-only records**, for example a fresh set of archived or newly written dev questions, frozen
before running.

## Limitations
- The sample was selected for known omissions, and the engine designer had seen these records (not blind). The concept lexicon was
  informed by them.
- Labels are AI-assisted, not human-approved. AMBIGUOUS is common: many qualifiers are related but not clearly required.
- One target record is `PAGE_LEVEL_AMBIGUOUS`. Cited IDs are derived from file#page, which is approximate for repeated pages.
- Mixed prompts (v1, v2, rejected P1/P2 candidates) and preprocessing variants. There is no statistical claim.
- Rule-based English heuristics cannot judge semantic sufficiency, so flags stay "potential".
