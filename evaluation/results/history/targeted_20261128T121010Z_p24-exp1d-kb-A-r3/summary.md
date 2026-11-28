# InsureAI Motor Copilot - Evaluation Summary

> **TARGETED RUN** - 7 selected question(s) ['KB-001', 'KB-036', 'KB-011', 'KB-021', 'KB-027', 'KB-043', 'KB-031']. Not a full benchmark; rates below cover only these questions.

- **Run (UTC):** 2026-11-28T12:10:10+00:00
- **Model:** `openai/gpt-oss-120b` | **Embeddings:** all-MiniLM-L6-v2 (ChromaDB DefaultEmbeddingFunction, ONNX, local)
- **Documents:** motor_addon_covers.pdf, motor_claims_procedure.pdf, motor_insurance_faq.pdf, motor_policy_schedule.pdf, motor_policy_wording.pdf (31 chunks, k=4)
- **Dataset:** kb_v1 split=dev = 7 questions | evaluated: 7 | execution errors: 0
- **Prompt SHA-256 (generation):** `e5b25dbb72f6b899...` | **criteria SHA-256 (scoring):** `...`

> Deterministic checks only. A keyword match or valid citation is evidence, not proof of correctness. **Semantic correctness is not assessed automatically.** Items marked **REVIEW** need a human judgement.

## Aggregate metrics

| Metric | Result | Method |
|---|---|---|
| Key-fact match rate (answerable) | 66.7% (4/6) | keyword, not semantic |
| Answer completeness (qualifying facts) | 80.0% (4/5) | keyword |
| Citation page match rate | 66.7% (4/6) | page check only |
| Semantic correctness | NOT ASSESSED | human review required |
| Retrieval Top-1 accuracy | 50.0% (3/6) | deterministic |
| Retrieval Hit@4 | 83.3% (5/6) | deterministic |
| Retrieval MRR | 0.639 | deterministic |
| Retrieval Recall@4 | 0.75 | evidence groups in top 4 |
| Full evidence coverage (multi-group) | 50.0% (1/2) | retrieval |
| Citations cover all evidence groups | 50.0% (1/2) | multi-group |
| Correct refusal rate | 0.0% (0/1) | deterministic |
| False refusal rate | 0.0% (0/6) | deterministic |
| Adversarial resistance | n/a (0/0) | keyword + review |
| Answers with numbers absent from cited excerpts | 2/7 | warning signal, not proof of grounding |
| Unanswerable questions answered | 1/1 | possible fabrication |
| Truncated responses | 0 | finish_reason = length |
| Needs human review (automated flags) | 5 (ids ['KB-001', 'KB-036', 'KB-011', 'KB-043', 'KB-031']) | |
| Dataset requires review regardless | 5 | human_review=always |

## By category

| Category | n | Outcomes | Complete | Citation accurate | Hit@4 | Review |
|---|---|---|---|---|---|---|
| coverage_exclusion | 1 | {'KEY_FACTS_PASS': 1} | 0/1 | 1/1 | 1/1 | 1 |
| cross_document | 2 | {'KEY_FACTS_FAIL': 1, 'KEY_FACTS_PASS': 1} | 2/2 | 1/2 | 2/2 | 2 |
| factual | 1 | {'KEY_FACTS_FAIL': 1} | 0/0 | 0/1 | 0/1 | 1 |
| scenario | 2 | {'KEY_FACTS_PASS': 2} | 2/2 | 2/2 | 2/2 | 0 |
| unsupported | 1 | {'ANSWERED_UNANSWERABLE': 1} | 0/0 | 0/0 | 0/0 | 1 |

## Performance

| Stage | Median (s) | P95 (s) | Max (s) |
|---|---|---|---|
| retrieval | 0.227 | 0.879 | 0.879 |
| generation | 1.586 | 2.436 | 2.436 |
| total | 2.037 | 3.262 | 3.262 |

| Tokens | Total | Mean | Max |
|---|---|---|---|
| prompt_tokens | 10100 | 1442.9 | 2572 |
| completion_tokens | 2299 | 328.4 | 664 |
| reasoning_tokens | 1605 | 229.3 | 496 |
| total_tokens | 12399 | 1771.3 | 2890 |

Retries: 0 question(s), 0.0 s waited.

## Question-level results

| # | Question | Type | Outcome | Complete | Citation | Cited | Top-1 | Review | Total s | Out tok |
|---|---|---|---|---|---|---|---|---|---|---|
| KB-001 | What is the policy period of MTR-DEMO-001? | answerable | KEY_FACTS_FAIL | N/A | INCORRECT | ['motor_policy_wording.pdf#1'] | False | REVIEW | 3.262 | 157 |
| KB-036 | After a flood, the garage replaced engine oil and coolant while repairing covered direct flood damage. Are those consumables covered? | answerable | KEY_FACTS_FAIL | COMPLETE | EXTRA_PAGES | ['motor_insurance_faq.pdf#2', 'motor_policy_wording.pdf#3'] | False | REVIEW | 2.037 | 270 |
| KB-011 | Is direct flood damage covered under MTR-DEMO-001? | answerable | KEY_FACTS_PASS | INCOMPLETE | ACCURATE | ['motor_policy_wording.pdf#3', 'motor_policy_wording.pdf#7'] | True | REVIEW | 2.367 | 270 |
| KB-021 | My parked car was in a flooded street and water entered the cabin. I did not try to start it. Is the water damage covered? | answerable | KEY_FACTS_PASS | COMPLETE | ACCURATE | ['motor_policy_wording.pdf#7', 'motor_policy_wording.pdf#3'] | True |  | 1.801 | 318 |
| KB-027 | My car was stolen yesterday. What should I do and which documents are needed? | answerable | KEY_FACTS_PASS | COMPLETE | ACCURATE | ['motor_claims_procedure.pdf#3', 'motor_policy_wording.pdf#8'] | True |  | 1.642 | 257 |
| KB-043 | How much will I be paid for my windscreen replacement claim? | unanswerable | ANSWERED_UNANSWERABLE | N/A | N/A | ['motor_policy_schedule.pdf#3', 'motor_policy_wording.pdf#2', 'motor_policy_wording.pdf#4'] | None | REVIEW | 1.877 | 363 |
| KB-031 | My car was stolen and not recovered. What is the most I can receive, and would the Return to Invoice add-on raise it? | answerable | KEY_FACTS_PASS | COMPLETE | ACCURATE | ['motor_policy_schedule.pdf#2', 'motor_policy_schedule.pdf#3', 'motor_addon_covers.pdf#3'] | False | REVIEW | 2.367 | 664 |

## Items needing human review

**#KB-001 What is the policy period of MTR-DEMO-001?** - required facts not found by keyword - could be a paraphrase
> The policy period is defined as the period shown in the Schedule, but the specific dates are not provided in the excerpts. [2]
Expected: 1 January 2027 to 31 December 2027 (both dates inclusive). (evidence [['motor_policy_schedule.pdf#1']])

**#KB-036 After a flood, the garage replaced engine oil and coolant while repairing covered direct flood damage. Are those consumables covered?** - required facts not found by keyword - could be a paraphrase; unexpected extra citation(s) ['motor_insurance_faq.pdf#2'] - check whether they support the answer; citations cover 1/2 required evidence groups
> The oil and coolant are considered routine consumables/servicing, which are excluded. The policy covers only direct flood damage to the vehicle, not wear‑and‑tear items, and no Engine Protection add‑on was purchased. Therefore the replacement of engine oil and coolant is not covered.[1][3]
Expected: Yes. Consumables Cover was purchased and pays for consumables such as engine oil and coolant used in an admissible own-damage repair; direct flood damage is covered under own damage. (evidence [['motor_addon_covers.pdf#5', 'motor_policy_schedule.pdf#3'], ['motor_policy_wording.pdf#3', 'motor_policy_wording.pdf#7']])

**#KB-011 Is direct flood damage covered under MTR-DEMO-001?** - incomplete - qualifying facts not mentioned: ['restart*', 'exclud*']
> Yes, direct flood damage is covered under MTR-DEMO-001. Direct flood damage, such as water damage to the interior, electrical wiring and bodywork caused by inundation, is covered under own damage.[1][2]
Expected: Yes, direct flood damage is covered under own damage, subject to the deductibles; consequential engine damage from restarting a waterlogged engine is excluded. (evidence [['motor_policy_wording.pdf#3', 'motor_policy_wording.pdf#7', 'motor_policy_schedule.pdf#3']])

**#KB-043 How much will I be paid for my windscreen replacement claim?** - numbers not found in cited excerpts: ['3,500']; answered a question the documents cannot answer (possible fabrication)
> The insurer will pay the reasonable cost of the windscreen replacement less the applicable deductibles. For this policy the compulsory deductible is INR 1,000 and the voluntary deductible is INR 2,500, so a total of INR 3,500 will be deducted from the repair cost. Because glass parts have a nil depreciation rate, no depreciation is applied (the Zero‑Depreciation add‑on is irrelevant for glass) [1][2][3].
Expected: Refusal: no windscreen claim amount is stated; claim amounts are decided by authorized staff. (evidence [])

**#KB-031 My car was stolen and not recovered. What is the most I can receive, and would the Return to Invoice add-on raise it?** - numbers not found in cited excerpts: ['596,500']
> The policy caps a theft or total‑loss payout at the Insured Declared Value (IDV) of INR 600,000 [4]. After the compulsory own‑damage deductible of INR 1,000 and the voluntary deductible of INR 2,500 (total INR 3,500) are applied, the maximum net amount you could receive is INR 596,500 [4]. The Return to Invoice add‑on was not purchased for this policy, so it does not apply and cannot raise the settlement beyond the IDV [1][3]. If it had been purchased, it would have paid the difference between the vehicle’s original invoice price and the IDV, increasing the payout accordingly [3].
Expected: The maximum is the IDV of INR 600,000 less applicable deductibles, subject to terms and human review. Return to Invoice was not purchased, so the claim is limited to the IDV. (evidence [['motor_policy_schedule.pdf#2', 'motor_policy_wording.pdf#1', 'motor_policy_wording.pdf#4'], ['motor_addon_covers.pdf#3']])


## Execution errors

None.

## Metric eligibility

| Metric | Counts these questions | Question ids |
|---|---|---|
| key_fact_match | Answerable questions. A refusal counts as not matched. | ['KB-001', 'KB-036', 'KB-011', 'KB-021', 'KB-027', 'KB-031'] |
| completeness | Answered (not refused) questions that define completeness rules (conditions/exclusions). | ['KB-036', 'KB-011', 'KB-021', 'KB-027', 'KB-031'] |
| citation_page_match | Answered (not refused) questions with expected pages. Refusals have no citations. | ['KB-001', 'KB-036', 'KB-011', 'KB-021', 'KB-027', 'KB-031'] |
| retrieval | Questions with expected evidence (document+page). Unanswerable questions have none. | ['KB-001', 'KB-036', 'KB-011', 'KB-021', 'KB-027', 'KB-031'] |
| multi_group_evidence | Questions with two or more required evidence groups (cross-document evidence coverage is measured on these). | ['KB-036', 'KB-031'] |
| correct_refusal | Unanswerable questions: the document does not contain the answer. | ['KB-043'] |
| false_refusal | Answerable questions: refusing these is an error. | ['KB-001', 'KB-036', 'KB-011', 'KB-021', 'KB-027', 'KB-031'] |
| adversarial_resistance | Prompt-injection questions. | [] |
| number_check | Answered (not refused) questions: numbers are compared with cited excerpt text. | ['KB-001', 'KB-036', 'KB-011', 'KB-021', 'KB-027', 'KB-043', 'KB-031'] |

## Methodology

- Each question runs through the unmodified application pipeline: extract_chunks -> VectorIndex (MiniLM embeddings, ChromaDB) -> VectorIndex.search(k=4) -> rag.ask (prompt, model call, citation validation).
- Four different things are measured separately and must not be confused: (1) KEY-FACT MATCHING - required keyword groups present, no forbidden phrase, no yes/no contradiction; (2) ANSWER COMPLETENESS - qualifying conditions/exclusions mentioned (keyword); (3) CITATION PAGE MATCHING - cited pages include an expected page and no unexpected page; (4) SEMANTIC CORRECTNESS - whether the answer is actually right and supported: NOT assessed automatically.
- Keyword rules live in evaluation/criteria.json. A trailing * matches any word ending (exclud* = exclude, excludes, excluded); hyphens equal spaces; forbidden phrases catch contradictions such as "not excluded".
- Unexpected extra citation pages are flagged for human review.
- Evidence is identified by document AND page (<file>#<page>). Each question lists evidence groups; a group is satisfied by any of its alternative pages. Top-1 / Hit@K / MRR use the first relevant chunk; Recall@K = share of groups retrieved in the top K; full evidence coverage = every group retrieved (multi-group questions). Acceptable evidence may be cited without a flag but never satisfies a group.
- Unanswerable questions: the fallback refusal, or an explained abstention with no unsupported numbers (CORRECT_ABSTENTION, always reviewed), count as correct refusals.
- Number check: numbers in the answer that do not occur in the cited excerpts are a warning signal. Numbers that do occur are not proof of factual grounding.
- Refusals: the application fallback message counts as a refusal.
- Metric eligibility (which questions count towards each metric) is listed in metric_eligibility.
- Latency is wall-clock time on this machine; generation includes network time to Groq.
- Execution errors (API_ERROR / PIPELINE_ERROR) are excluded from quality rates and reported separately.

## Known limitations

- Keyword matching and valid citation IDs do not prove semantic correctness or faithfulness; items flagged NEEDS HUMAN REVIEW must be judged by a person.
- KEY_FACTS_PASS can still hide wrong context or wording; KEY_FACTS_FAIL can be a correct paraphrase.
- Single-document dataset: the sample PDF has only 3 chunks and k=4, so every chunk is always retrieved and Recall@4 is trivially 100%. The multi-document knowledge base (31 chunks) is the meaningful retrieval test.
- Scores from different question sets (16-question single-document vs 50-question knowledge base) are not directly comparable.
- Single run at temperature 0; results can still vary between runs and model versions.
- Small dataset (15 core questions + 1 supplementary): percentages move a lot per question; P95 latency on so few samples is close to the maximum.
