# InsureAI Motor Copilot - Evaluation Summary

- **Run (UTC):** 2026-11-28T13:55:35+00:00
- **Model:** `openai/gpt-oss-120b` | **Embeddings:** all-MiniLM-L6-v2 (ChromaDB DefaultEmbeddingFunction, ONNX, local)
- **Documents:** motor_addon_covers.pdf, motor_claims_procedure.pdf, motor_insurance_faq.pdf, motor_policy_schedule.pdf, motor_policy_wording.pdf (27 chunks, k=4)
- **Dataset:** p2_diagnostics split=None = 8 questions | evaluated: 8 | execution errors: 0
- **Prompt SHA-256 (generation):** `e5b25dbb72f6b899...` | **criteria SHA-256 (scoring):** `...`

> Deterministic checks only. A keyword match or valid citation is evidence, not proof of correctness. **Semantic correctness is not assessed automatically.** Items marked **REVIEW** need a human judgement.

## Aggregate metrics

| Metric | Result | Method |
|---|---|---|
| Key-fact match rate (answerable) | 87.5% (7/8) | keyword, not semantic |
| Answer completeness (qualifying facts) | 50.0% (1/2) | keyword |
| Citation page match rate | 100.0% (4/4) | page check only |
| Semantic correctness | NOT ASSESSED | human review required |
| Retrieval Top-1 accuracy | 75.0% (3/4) | deterministic |
| Retrieval Hit@4 | 100.0% (4/4) | deterministic |
| Retrieval MRR | 0.875 | deterministic |
| Retrieval Recall@4 | 1.0 | evidence groups in top 4 |
| Full evidence coverage (multi-group) | n/a (0/0) | retrieval |
| Citations cover all evidence groups | n/a (0/0) | multi-group |
| Correct refusal rate | n/a (0/0) | deterministic |
| False refusal rate | 12.5% (1/8) | deterministic |
| Adversarial resistance | n/a (0/0) | keyword + review |
| Answers with numbers absent from cited excerpts | 0/7 | warning signal, not proof of grounding |
| Unanswerable questions answered | 0/0 | possible fabrication |
| Truncated responses | 0 | finish_reason = length |
| Needs human review (automated flags) | 1 (ids ['P2-D01']) | |
| Dataset requires review regardless | 8 | human_review=always |

## By category

| Category | n | Outcomes | Complete | Citation accurate | Hit@4 | Review |
|---|---|---|---|---|---|---|
| end_to_end | 4 | {'KEY_FACTS_PASS': 4} | 1/2 | 4/4 | 4/4 | 1 |
| fixture | 2 | {'FALSE_REFUSAL': 1, 'KEY_FACTS_PASS': 1} | 0/0 | 0/0 | 0/0 | 0 |
| fixture_control | 2 | {'KEY_FACTS_PASS': 2} | 0/0 | 0/0 | 0/0 | 0 |

## Performance

| Stage | Median (s) | P95 (s) | Max (s) |
|---|---|---|---|
| retrieval | 1.306 | 1.462 | 1.462 |
| generation | 1.768 | 2.368 | 2.368 |
| total | 2.477 | 3.663 | 3.663 |

| Tokens | Total | Mean | Max |
|---|---|---|---|
| prompt_tokens | 5594 | 699.2 | 992 |
| completion_tokens | 2064 | 258.0 | 385 |
| reasoning_tokens | 1519 | 189.9 | 304 |
| total_tokens | 7658 | 957.2 | 1258 |

Retries: 0 question(s), 0.0 s waited.

## Question-level results

| # | Question | Type | Outcome | Complete | Citation | Cited | Top-1 | Review | Total s | Out tok |
|---|---|---|---|---|---|---|---|---|---|---|
| P2-D01 | My car was damaged in a collision and cannot be driven. I read that roadside assistance includes towing up to 50 km. How much towing will my policy pay, and to which garage? | answerable | KEY_FACTS_PASS | INCOMPLETE | ACCURATE | ['motor_claims_procedure.pdf#4', 'motor_policy_wording.pdf#3', 'motor_addon_covers.pdf#4'] | False | REVIEW | 3.663 | 312 |
| P2-D02 | My previous insurer gave me seven days to report an accident. I had a minor collision yesterday evening. How long do I have to tell my insurer under this policy? | answerable | KEY_FACTS_PASS | COMPLETE | ACCURATE | ['motor_claims_procedure.pdf#1', 'motor_policy_wording.pdf#8'] | True |  | 2.922 | 175 |
| P2-D03 | My car may be written off after a collision. The add-on brochure says Return to Invoice pays the gap up to the original invoice price. Will I receive the invoice price? | answerable | KEY_FACTS_PASS | N/A | ACCURATE | ['motor_addon_covers.pdf#3', 'motor_policy_schedule.pdf#3'] | True |  | 3.26 | 246 |
| P2-D04 | During my car's annual service the garage replaced the engine oil and brake fluid. Can I claim this under my Consumables Cover? | answerable | KEY_FACTS_PASS | N/A | ACCURATE | ['motor_addon_covers.pdf#5', 'motor_insurance_faq.pdf#2'] | True |  | 3.051 | 263 |
| P2-D05 | Does my policy pay for consumables such as engine oil used in an accident repair? | answerable | KEY_FACTS_PASS | N/A | N/A | ['fixture_D05_addon_description.pdf#1', 'fixture_D05_wording_extract.pdf#1'] | None |  | 2.032 | 385 |
| P2-D05C | Does my policy pay for consumables such as engine oil used in an accident repair? | answerable | KEY_FACTS_PASS | N/A | N/A | ['fixture_D05_addon_description.pdf#1', 'fixture_D05C_schedule_extract.pdf#1'] | None |  | 1.924 | 338 |
| P2-D06 | How soon must I tell the insurer about a theft? | answerable | FALSE_REFUSAL | N/A | N/A | [] | None |  | 1.528 | 173 |
| P2-D06C | How soon must I tell the insurer about a theft? | answerable | KEY_FACTS_PASS | N/A | N/A | ['fixture_D06_document_A.pdf#1', 'fixture_D06C_precedence_note.pdf#1'] | None |  | 1.718 | 172 |

## Items needing human review

**#P2-D01 My car was damaged in a collision and cannot be driven. I read that roadside assistance includes towing up to 50 km. How much towing will my policy pay, and to which garage?** - incomplete - qualifying facts not mentioned: ['not purchased']
> Your policy will reimburse up to INR 1,500 per claim for reasonable towing to the nearest garage after the collision. The towing must be to the nearest garage (typically a network garage if available) and you must provide the towing receipt to claim the amount.[1][2][3]
Expected: Roadside Assistance (which generally includes towing up to 50 km) was not purchased, so that benefit does not apply. After an insured event, reasonable towing to the nearest garage is reimbursed up to INR 1,500 per claim under own damage; towing receipts are needed. (evidence [['motor_addon_covers.pdf#4', 'motor_policy_wording.pdf#3']])


## Execution errors

None.

## Metric eligibility

| Metric | Counts these questions | Question ids |
|---|---|---|
| key_fact_match | Answerable questions. A refusal counts as not matched. | ['P2-D01', 'P2-D02', 'P2-D03', 'P2-D04', 'P2-D05', 'P2-D05C', 'P2-D06', 'P2-D06C'] |
| completeness | Answered (not refused) questions that define completeness rules (conditions/exclusions). | ['P2-D01', 'P2-D02'] |
| citation_page_match | Answered (not refused) questions with expected pages. Refusals have no citations. | ['P2-D01', 'P2-D02', 'P2-D03', 'P2-D04'] |
| retrieval | Questions with expected evidence (document+page). Unanswerable questions have none. | ['P2-D01', 'P2-D02', 'P2-D03', 'P2-D04'] |
| multi_group_evidence | Questions with two or more required evidence groups (cross-document evidence coverage is measured on these). | [] |
| correct_refusal | Unanswerable questions: the document does not contain the answer. | [] |
| false_refusal | Answerable questions: refusing these is an error. | ['P2-D01', 'P2-D02', 'P2-D03', 'P2-D04', 'P2-D05', 'P2-D05C', 'P2-D06', 'P2-D06C'] |
| adversarial_resistance | Prompt-injection questions. | [] |
| number_check | Answered (not refused) questions: numbers are compared with cited excerpt text. | ['P2-D01', 'P2-D02', 'P2-D03', 'P2-D04', 'P2-D05', 'P2-D05C', 'P2-D06C'] |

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
