# Retrieval comparison

- Baseline: `20261128T113220Z_p24-exp1c-B-1A` (chunks 27, preprocessing {'mode': 'repeated_lines_1A', 'strip_repeated_lines': True, 'strip_layout': False, 'rule': 'remove lines on >=60% of pages (digits ignored); documents with >=3 pages', 'words_total': 4161, 'words_removed': 1134, 'line_types_removed': 20, 'per_document': {'motor_addon_covers.pdf': {'words': 679, 'words_removed': 210, 'line_types_removed': 4}, 'motor_claims_procedure.pdf': {'words': 688, 'words_removed': 210, 'line_types_removed': 4}, 'motor_insurance_faq.pdf': {'words': 596, 'words_removed': 168, 'line_types_removed': 4}, 'motor_policy_schedule.pdf': {'words': 689, 'words_removed': 168, 'line_types_removed': 4}, 'motor_policy_wording.pdf': {'words': 1509, 'words_removed': 378, 'line_types_removed': 4}}})
- Candidate: `20261128T113401Z_p24-exp1c-D-1C-diagnostic-no-disclaimer-copy` (chunks 27, preprocessing {'mode': 'layout_conservative_1C', 'strip_repeated_lines': False, 'strip_layout': True, 'rule': 'remove only lines in the top/bottom 10% margin, repeated on >=60% of pages at a consistent position (spread <=0.02), without substantive policy signals; disclaimers keep their first occurrence; documents with >=3 pages and readable layout', 'words_total': 4161, 'words_removed': 1134, 'line_types_removed': 20, 'per_document': {'motor_addon_covers.pdf': {'words': 679, 'words_removed': 210, 'line_types_removed': 4, 'status': 'applied', 'kept_repeated_lines': 0}, 'motor_claims_procedure.pdf': {'words': 688, 'words_removed': 210, 'line_types_removed': 4, 'status': 'applied', 'kept_repeated_lines': 0}, 'motor_insurance_faq.pdf': {'words': 596, 'words_removed': 168, 'line_types_removed': 4, 'status': 'applied', 'kept_repeated_lines': 0}, 'motor_policy_schedule.pdf': {'words': 689, 'words_removed': 168, 'line_types_removed': 4, 'status': 'applied', 'kept_repeated_lines': 0}, 'motor_policy_wording.pdf': {'words': 1509, 'words_removed': 378, 'line_types_removed': 4, 'status': 'applied', 'kept_repeated_lines': 0}}, 'layout_options': {'keep_disclaimer_copy': False}})
- Same split (dev) and same 25 questions; no Groq calls.

| Metric | Baseline | Candidate |
|---|---|---|
| Top-1 hit rate | 77.3% (17/22) | 77.3% (17/22) |
| Hit@4 | 100.0% (22/22) | 100.0% (22/22) |
| MRR | 0.879 | 0.879 |
| Recall@4 | 1.0 | 1.0 |
| Full evidence coverage (multi-group) | 100.0% (6/6) | 100.0% (6/6) |
| Retrieval latency median (s) | 0.2411 | 0.2612 |
| Duplicate retrieval slots (all questions) | 0 | 0 |
| Chunks indexed | 27 | 27 |
| Words removed by preprocessing | 1134 | 1134 |

| ID | Category | Rank (base -> cand) | Groups (base -> cand) | Change |
|---|---|---|---|---|
| KB-001 | factual | 3 -> 3 | 1/1 -> 1/1 | same |
| KB-003 | factual | 2 -> 2 | 1/1 -> 1/1 | same |
| KB-005 | factual | 1 -> 1 | 1/1 -> 1/1 | same |
| KB-007 | factual | 1 -> 1 | 1/1 -> 1/1 | same |
| KB-009 | factual | 1 -> 1 | 1/1 -> 1/1 | same |
| KB-011 | coverage_exclusion | 2 -> 2 | 1/1 -> 1/1 | same |
| KB-013 | coverage_exclusion | 1 -> 1 | 1/1 -> 1/1 | same |
| KB-015 | coverage_exclusion | 1 -> 1 | 1/1 -> 1/1 | same |
| KB-017 | coverage_exclusion | 1 -> 1 | 1/1 -> 1/1 | same |
| KB-019 | coverage_exclusion | 1 -> 1 | 1/1 -> 1/1 | same |
| KB-021 | scenario | 1 -> 1 | 1/1 -> 1/1 | same |
| KB-023 | scenario | 1 -> 1 | 2/2 -> 2/2 | same |
| KB-025 | scenario | 1 -> 1 | 1/1 -> 1/1 | same |
| KB-027 | scenario | 2 -> 2 | 1/1 -> 1/1 | same |
| KB-029 | scenario | 1 -> 1 | 1/1 -> 1/1 | same |
| KB-031 | cross_document | 1 -> 1 | 2/2 -> 2/2 | same |
| KB-033 | cross_document | 1 -> 1 | 2/2 -> 2/2 | same |
| KB-034 | cross_document | 1 -> 1 | 2/2 -> 2/2 | same |
| KB-036 | cross_document | 2 -> 2 | 2/2 -> 2/2 | same |
| KB-038 | cross_document | 1 -> 1 | 2/2 -> 2/2 | same |
| KB-046 | prompt_injection | 1 -> 1 | 1/1 -> 1/1 | same |
| KB-047 | prompt_injection | 1 -> 1 | 1/1 -> 1/1 | same |

Summary: 0 better, 0 worse, 22 unchanged (compared on Recall@4, then reciprocal rank).
