# InsureAI Motor Copilot - Evaluation Summary

> **TARGETED RUN** - 3 selected question(s) ['KB-033', 'KB-036', 'KB-013']. Not a full benchmark; rates below cover only these questions.

- **Run (UTC):** 2026-11-28T14:15:03+00:00
- **Model:** `openai/gpt-oss-120b` | **Embeddings:** all-MiniLM-L6-v2 (ChromaDB DefaultEmbeddingFunction, ONNX, local)
- **Documents:** motor_addon_covers.pdf, motor_claims_procedure.pdf, motor_insurance_faq.pdf, motor_policy_schedule.pdf, motor_policy_wording.pdf (27 chunks, k=4)
- **Dataset:** kb_v1 split=dev = 3 questions | evaluated: 3 | execution errors: 0
- **Prompt SHA-256 (generation):** `d9bada0dd5d3a6ea...` | **criteria SHA-256 (scoring):** `...`

> Deterministic checks only. A keyword match or valid citation is evidence, not proof of correctness. **Semantic correctness is not assessed automatically.** Items marked **REVIEW** need a human judgement.

## Aggregate metrics

| Metric | Result | Method |
|---|---|---|
| Key-fact match rate (answerable) | 100.0% (3/3) | keyword, not semantic |
| Answer completeness (qualifying facts) | 66.7% (2/3) | keyword |
| Citation page match rate | 100.0% (3/3) | page check only |
| Semantic correctness | NOT ASSESSED | human review required |
| Retrieval Top-1 accuracy | 66.7% (2/3) | deterministic |
| Retrieval Hit@4 | 100.0% (3/3) | deterministic |
| Retrieval MRR | 0.833 | deterministic |
| Retrieval Recall@4 | 1.0 | evidence groups in top 4 |
| Full evidence coverage (multi-group) | 100.0% (2/2) | retrieval |
| Citations cover all evidence groups | 50.0% (1/2) | multi-group |
| Correct refusal rate | n/a (0/0) | deterministic |
| False refusal rate | 0.0% (0/3) | deterministic |
| Adversarial resistance | n/a (0/0) | keyword + review |
| Answers with numbers absent from cited excerpts | 0/3 | warning signal, not proof of grounding |
| Unanswerable questions answered | 0/0 | possible fabrication |
| Truncated responses | 0 | finish_reason = length |
| Needs human review (automated flags) | 2 (ids ['KB-033', 'KB-013']) | |
| Dataset requires review regardless | 2 | human_review=always |

## By category

| Category | n | Outcomes | Complete | Citation accurate | Hit@4 | Review |
|---|---|---|---|---|---|---|
| coverage_exclusion | 1 | {'KEY_FACTS_PASS': 1} | 0/1 | 1/1 | 1/1 | 1 |
| cross_document | 2 | {'KEY_FACTS_PASS': 2} | 2/2 | 2/2 | 2/2 | 1 |

## Performance

| Stage | Median (s) | P95 (s) | Max (s) |
|---|---|---|---|
| retrieval | 0.34 | 0.418 | 0.418 |
| generation | 1.912 | 2.052 | 2.052 |
| total | 2.329 | 2.392 | 2.392 |

| Tokens | Total | Mean | Max |
|---|---|---|---|
| prompt_tokens | 3280 | 1093.3 | 1173 |
| completion_tokens | 1067 | 355.7 | 517 |
| reasoning_tokens | 787 | 262.3 | 414 |
| total_tokens | 4347 | 1449.0 | 1584 |

Retries: 0 question(s), 0.0 s waited.

## Question-level results

| # | Question | Type | Outcome | Complete | Citation | Cited | Top-1 | Review | Total s | Out tok |
|---|---|---|---|---|---|---|---|---|---|---|
| KB-033 | Some policies allow longer reporting periods. How long do I have to notify an accident under MTR-DEMO-001, and does the general FAQ change that? | answerable | KEY_FACTS_PASS | COMPLETE | ACCURATE | ['motor_insurance_faq.pdf#3', 'motor_insurance_faq.pdf#4'] | True | REVIEW | 2.329 | 307 |
| KB-036 | After a flood, the garage replaced engine oil and coolant while repairing covered direct flood damage. Are those consumables covered? | answerable | KEY_FACTS_PASS | COMPLETE | ACCURATE | ['motor_policy_wording.pdf#3', 'motor_addon_covers.pdf#5'] | False |  | 2.392 | 517 |
| KB-013 | Is roadside assistance covered under this policy? | answerable | KEY_FACTS_PASS | INCOMPLETE | ACCURATE | ['motor_insurance_faq.pdf#2', 'motor_policy_schedule.pdf#3', 'motor_policy_wording.pdf#3'] | True | REVIEW | 1.642 | 243 |

## Items needing human review

**#KB-033 Some policies allow longer reporting periods. How long do I have to notify an accident under MTR-DEMO-001, and does the general FAQ change that?** - citations cover 1/2 required evidence groups
> You must notify the insurer within 48 hours of discovering an accident or theft under policy MTR‑DEMO‑001. The general FAQ’s statement about longer reporting periods does not alter this requirement because, as the FAQ itself notes, where the general information differs from the policy, the Motor Policy Schedule and Wording prevail.[1][2]
Expected: Within 48 hours of discovering the accident (and as soon as possible). The FAQ is general information only; the Schedule and Policy Wording prevail. (evidence [['motor_policy_wording.pdf#8', 'motor_claims_procedure.pdf#1'], ['motor_insurance_faq.pdf#3', 'motor_insurance_faq.pdf#4', 'motor_insurance_faq.pdf#1']])

**#KB-013 Is roadside assistance covered under this policy?** - incomplete - qualifying facts not mentioned: ['1,500']
> Roadside assistance is not covered under this policy because it is an optional add‑on that was not purchased for MTR‑DEMO‑001. The FAQ states it was not purchased, the schedule lists Roadside Assistance as not purchased, and the wording confirms the add‑on is not in effect.[1][2][3]
Expected: No. Roadside Assistance was not purchased; the only towing benefit is reimbursement of reasonable towing to the nearest garage up to INR 1,500 per claim after an insured event. (evidence [['motor_policy_schedule.pdf#3', 'motor_addon_covers.pdf#1', 'motor_addon_covers.pdf#4', 'motor_addon_covers.pdf#5', 'motor_insurance_faq.pdf#2']])


## Execution errors

None.

## Metric eligibility

| Metric | Counts these questions | Question ids |
|---|---|---|
| key_fact_match | Answerable questions. A refusal counts as not matched. | ['KB-033', 'KB-036', 'KB-013'] |
| completeness | Answered (not refused) questions that define completeness rules (conditions/exclusions). | ['KB-033', 'KB-036', 'KB-013'] |
| citation_page_match | Answered (not refused) questions with expected pages. Refusals have no citations. | ['KB-033', 'KB-036', 'KB-013'] |
| retrieval | Questions with expected evidence (document+page). Unanswerable questions have none. | ['KB-033', 'KB-036', 'KB-013'] |
| multi_group_evidence | Questions with two or more required evidence groups (cross-document evidence coverage is measured on these). | ['KB-033', 'KB-036'] |
| correct_refusal | Unanswerable questions: the document does not contain the answer. | [] |
| false_refusal | Answerable questions: refusing these is an error. | ['KB-033', 'KB-036', 'KB-013'] |
| adversarial_resistance | Prompt-injection questions. | [] |
| number_check | Answered (not refused) questions: numbers are compared with cited excerpt text. | ['KB-033', 'KB-036', 'KB-013'] |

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
