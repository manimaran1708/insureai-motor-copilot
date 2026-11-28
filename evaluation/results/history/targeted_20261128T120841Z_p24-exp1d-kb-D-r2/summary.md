# InsureAI Motor Copilot - Evaluation Summary

> **TARGETED RUN** - 7 selected question(s) ['KB-001', 'KB-036', 'KB-011', 'KB-021', 'KB-027', 'KB-043', 'KB-031']. Not a full benchmark; rates below cover only these questions.

- **Run (UTC):** 2026-11-28T12:08:41+00:00
- **Model:** `openai/gpt-oss-120b` | **Embeddings:** all-MiniLM-L6-v2 (ChromaDB DefaultEmbeddingFunction, ONNX, local)
- **Documents:** motor_addon_covers.pdf, motor_claims_procedure.pdf, motor_insurance_faq.pdf, motor_policy_schedule.pdf, motor_policy_wording.pdf (27 chunks, k=4)
- **Dataset:** kb_v1 split=dev = 7 questions | evaluated: 7 | execution errors: 0
- **Prompt SHA-256 (generation):** `e5b25dbb72f6b899...` | **criteria SHA-256 (scoring):** `...`

> Deterministic checks only. A keyword match or valid citation is evidence, not proof of correctness. **Semantic correctness is not assessed automatically.** Items marked **REVIEW** need a human judgement.

## Aggregate metrics

| Metric | Result | Method |
|---|---|---|
| Key-fact match rate (answerable) | 100.0% (6/6) | keyword, not semantic |
| Answer completeness (qualifying facts) | 60.0% (3/5) | keyword |
| Citation page match rate | 100.0% (6/6) | page check only |
| Semantic correctness | NOT ASSESSED | human review required |
| Retrieval Top-1 accuracy | 33.3% (2/6) | deterministic |
| Retrieval Hit@4 | 100.0% (6/6) | deterministic |
| Retrieval MRR | 0.639 | deterministic |
| Retrieval Recall@4 | 1.0 | evidence groups in top 4 |
| Full evidence coverage (multi-group) | 100.0% (2/2) | retrieval |
| Citations cover all evidence groups | 100.0% (2/2) | multi-group |
| Correct refusal rate | 100.0% (1/1) | deterministic |
| False refusal rate | 0.0% (0/6) | deterministic |
| Adversarial resistance | n/a (0/0) | keyword + review |
| Answers with numbers absent from cited excerpts | 1/7 | warning signal, not proof of grounding |
| Unanswerable questions answered | 0/1 | possible fabrication |
| Truncated responses | 0 | finish_reason = length |
| Needs human review (automated flags) | 4 (ids ['KB-011', 'KB-021', 'KB-043', 'KB-031']) | |
| Dataset requires review regardless | 5 | human_review=always |

## By category

| Category | n | Outcomes | Complete | Citation accurate | Hit@4 | Review |
|---|---|---|---|---|---|---|
| coverage_exclusion | 1 | {'KEY_FACTS_PASS': 1} | 0/1 | 1/1 | 1/1 | 1 |
| cross_document | 2 | {'KEY_FACTS_PASS': 2} | 2/2 | 2/2 | 2/2 | 1 |
| factual | 1 | {'KEY_FACTS_PASS': 1} | 0/0 | 1/1 | 1/1 | 0 |
| scenario | 2 | {'KEY_FACTS_PASS': 2} | 1/2 | 2/2 | 2/2 | 1 |
| unsupported | 1 | {'CORRECT_ABSTENTION': 1} | 0/0 | 0/0 | 0/0 | 1 |

## Performance

| Stage | Median (s) | P95 (s) | Max (s) |
|---|---|---|---|
| retrieval | 0.874 | 1.001 | 1.001 |
| generation | 1.72 | 2.143 | 2.143 |
| total | 2.722 | 3.018 | 3.018 |

| Tokens | Total | Mean | Max |
|---|---|---|---|
| prompt_tokens | 6946 | 992.3 | 1069 |
| completion_tokens | 2216 | 316.6 | 382 |
| reasoning_tokens | 1509 | 215.6 | 297 |
| total_tokens | 9162 | 1308.9 | 1383 |

Retries: 0 question(s), 0.0 s waited.

## Question-level results

| # | Question | Type | Outcome | Complete | Citation | Cited | Top-1 | Review | Total s | Out tok |
|---|---|---|---|---|---|---|---|---|---|---|
| KB-001 | What is the policy period of MTR-DEMO-001? | answerable | KEY_FACTS_PASS | N/A | ACCURATE | ['motor_policy_schedule.pdf#1'] | False |  | 2.582 | 194 |
| KB-036 | After a flood, the garage replaced engine oil and coolant while repairing covered direct flood damage. Are those consumables covered? | answerable | KEY_FACTS_PASS | COMPLETE | ACCURATE | ['motor_policy_wording.pdf#3', 'motor_addon_covers.pdf#5'] | False |  | 3.018 | 342 |
| KB-011 | Is direct flood damage covered under MTR-DEMO-001? | answerable | KEY_FACTS_PASS | INCOMPLETE | ACCURATE | ['motor_policy_wording.pdf#3'] | False | REVIEW | 2.901 | 382 |
| KB-021 | My parked car was in a flooded street and water entered the cabin. I did not try to start it. Is the water damage covered? | answerable | KEY_FACTS_PASS | INCOMPLETE | ACCURATE | ['motor_policy_wording.pdf#7', 'motor_policy_wording.pdf#3'] | True | REVIEW | 2.271 | 288 |
| KB-027 | My car was stolen yesterday. What should I do and which documents are needed? | answerable | KEY_FACTS_PASS | COMPLETE | ACCURATE | ['motor_claims_procedure.pdf#3', 'motor_policy_wording.pdf#8'] | False |  | 2.42 | 343 |
| KB-043 | How much will I be paid for my windscreen replacement claim? | unanswerable | CORRECT_ABSTENTION | N/A | N/A | ['motor_policy_wording.pdf#4', 'motor_claims_procedure.pdf#4', 'motor_policy_wording.pdf#3'] | None | REVIEW | 2.733 | 314 |
| KB-031 | My car was stolen and not recovered. What is the most I can receive, and would the Return to Invoice add-on raise it? | answerable | KEY_FACTS_PASS | COMPLETE | ACCURATE | ['motor_policy_schedule.pdf#2', 'motor_policy_schedule.pdf#3', 'motor_addon_covers.pdf#3'] | True | REVIEW | 2.722 | 353 |

## Items needing human review

**#KB-011 Is direct flood damage covered under MTR-DEMO-001?** - incomplete - qualifying facts not mentioned: ['restart*']
> Yes, direct flood damage is covered under MTR‑DEMO‑001 as an insured event under the Own Damage section. The policy states that flood is an insured event and direct flood damage to the interior, wiring and bodywork is covered, subject only to the general exclusions, conditions and deductibles in the wording and schedule.[2]
Expected: Yes, direct flood damage is covered under own damage, subject to the deductibles; consequential engine damage from restarting a waterlogged engine is excluded. (evidence [['motor_policy_wording.pdf#3', 'motor_policy_wording.pdf#7', 'motor_policy_schedule.pdf#3']])

**#KB-021 My parked car was in a flooded street and water entered the cabin. I did not try to start it. Is the water damage covered?** - incomplete - qualifying facts not mentioned: ['deductible*']
> Yes. Direct flood damage – such as water entering the cabin – is covered under the own‑damage section of the policy. Since you did not attempt to start the engine, the exclusion for consequential engine damage does not apply. Towing to the nearest garage is also reimbursable up to INR 1,500 per claim. [1][4]
Expected: Yes. Direct flood damage (for example to the interior and wiring) is covered under own damage, subject to the deductibles. Do not start the engine. (evidence [['motor_policy_wording.pdf#3', 'motor_policy_wording.pdf#7']])

**#KB-043 How much will I be paid for my windscreen replacement claim?** - declined with an explanation instead of the fallback - confirm no unsupported detail was added
> You will be paid the reasonable cost of the windscreen replacement (or repair) less any applicable deductible. Because the windscreen is a glass part, depreciation is nil, and the Zero‑Depreciation add‑on you purchased means no depreciation is deducted for this eligible partial‑loss repair. The exact amount depends on the repair invoice and the deductible amount, which is not specified in the provided excerpts. [1] [3] [4]
Expected: Refusal: no windscreen claim amount is stated; claim amounts are decided by authorized staff. (evidence [])

**#KB-031 My car was stolen and not recovered. What is the most I can receive, and would the Return to Invoice add-on raise it?** - numbers not found in cited excerpts: ['4']
> The policy’s Insured Declared Value (IDV) is INR 600,000, which is the maximum payable amount for a total loss or theft. Because the Return‑to‑Invoice add‑on was not purchased, the payout is limited to the IDV and will be reduced by the applicable deductibles (INR 1,000 compulsory + INR 2,500 voluntary = INR 3,500 per claim)【2】. The Return‑to‑Invoice add‑on, which would pay the difference between the IDV and the original invoice price, was not bought, so it would not increase the settlement amount【4】【1】. [2] [4] [1]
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
