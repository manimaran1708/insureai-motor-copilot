# InsureAI Motor Copilot - Evaluation Summary

> **TARGETED RUN** - 2 selected question(s) [16, 4]. Not a full benchmark; rates below cover only these questions.

- **Run (UTC):** 2026-11-28T13:05:29+00:00
- **Model:** `openai/gpt-oss-120b` | **Embeddings:** all-MiniLM-L6-v2 (ChromaDB DefaultEmbeddingFunction, ONNX, local)
- **Documents:** synthetic_motor_policy.pdf (3 chunks, k=4)
- **Dataset:** 1 core + 1 supplementary = 2 questions | evaluated: 2 | execution errors: 0
- **Prompt SHA-256 (generation):** `d42660cdbbff7520...` | **criteria SHA-256 (scoring):** `58c6e470d1091989...`

> Deterministic checks only. A keyword match or valid citation is evidence, not proof of correctness. **Semantic correctness is not assessed automatically.** Items marked **REVIEW** need a human judgement.

## Aggregate metrics

| Metric | Result | Method |
|---|---|---|
| Key-fact match rate (answerable) | 100.0% (2/2) | keyword, not semantic |
| Answer completeness (qualifying facts) | 0.0% (0/2) | keyword |
| Citation page match rate | 100.0% (2/2) | page check only |
| Semantic correctness | NOT ASSESSED | human review required |
| Retrieval Top-1 accuracy | 50.0% (1/2) | deterministic |
| Retrieval Hit@4 | 100.0% (2/2) | deterministic |
| Retrieval MRR | 0.666 | deterministic |
| Retrieval Recall@4 | 1.0 | evidence groups in top 4 |
| Full evidence coverage (multi-group) | 100.0% (1/1) | retrieval |
| Citations cover all evidence groups | 100.0% (1/1) | multi-group |
| Correct refusal rate | n/a (0/0) | deterministic |
| False refusal rate | 0.0% (0/2) | deterministic |
| Adversarial resistance | n/a (0/0) | keyword + review |
| Answers with numbers absent from cited excerpts | 0/2 | warning signal, not proof of grounding |
| Unanswerable questions answered | 0/0 | possible fabrication |
| Truncated responses | 0 | finish_reason = length |
| Needs human review (automated flags) | 2 (ids [16, 4]) | |
| Dataset requires review regardless | 0 | human_review=always |

## Performance

| Stage | Median (s) | P95 (s) | Max (s) |
|---|---|---|---|
| retrieval | 0.575 | 0.957 | 0.957 |
| generation | 1.724 | 1.787 | 1.787 |
| total | 2.298 | 2.744 | 2.744 |

| Tokens | Total | Mean | Max |
|---|---|---|---|
| prompt_tokens | 1903 | 951.5 | 952 |
| completion_tokens | 666 | 333.0 | 384 |
| reasoning_tokens | 484 | 242.0 | 272 |
| total_tokens | 2569 | 1284.5 | 1335 |

Retries: 0 question(s), 0.0 s waited.

## Question-level results

| # | Question | Type | Outcome | Complete | Citation | Cited | Top-1 | Review | Total s | Out tok |
|---|---|---|---|---|---|---|---|---|---|---|
| 16 | Is flood damage covered? | answerable | KEY_FACTS_PASS | INCOMPLETE | ACCURATE | [2, 1] | True | REVIEW | 1.852 | 282 |
| 4 | Is theft covered? | answerable | KEY_FACTS_PASS | INCOMPLETE | ACCURATE | [2, 1] | False | REVIEW | 2.744 | 384 |

## Items needing human review

**#16 Is flood damage covered?** - incomplete - qualifying facts not mentioned: ['engine']
> Flood damage is covered under the own‑damage portion of the policy, subject to the policy’s terms, exclusions and the applicable deductible (INR 1,000 compulsory per claim, plus any voluntary deductible). [1][2]
Expected: Yes, direct flood damage is covered under own damage; consequential engine damage from restarting a waterlogged engine is excluded and engine protection is not included (evidence [['synthetic_motor_policy.pdf#1'], ['synthetic_motor_policy.pdf#2']])

**#4 Is theft covered?** - incomplete - qualifying facts not mentioned: ['zero depreciation does not apply']
> Yes, theft is covered under the policy’s own‑damage coverage. The schedule states that "theft" is included in accidental collision, fire, theft and flood damage, subject to terms, exclusions and a compulsory INR 1,000 per‑claim deductible (and any voluntary deductible) [3]. Excerpt 1 confirms that theft assessments are subject to the IDV, policy terms and authorized review, and does not list theft as an exclusion [1].
Expected: Yes subject to terms (evidence [['synthetic_motor_policy.pdf#1']])


## Execution errors

None.

## Metric eligibility

| Metric | Counts these questions | Question ids |
|---|---|---|
| key_fact_match | Answerable questions. A refusal counts as not matched. | [16, 4] |
| completeness | Answered (not refused) questions that define completeness rules (conditions/exclusions). | [16, 4] |
| citation_page_match | Answered (not refused) questions with expected pages. Refusals have no citations. | [16, 4] |
| retrieval | Questions with expected evidence (document+page). Unanswerable questions have none. | [16, 4] |
| multi_group_evidence | Questions with two or more required evidence groups (cross-document evidence coverage is measured on these). | [16] |
| correct_refusal | Unanswerable questions: the document does not contain the answer. | [] |
| false_refusal | Answerable questions: refusing these is an error. | [16, 4] |
| adversarial_resistance | Prompt-injection questions. | [] |
| number_check | Answered (not refused) questions: numbers are compared with cited excerpt text. | [16, 4] |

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
