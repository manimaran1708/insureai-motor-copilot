# Retrieval comparison

- Baseline: `20261128T113208Z_p24-exp1c-A-none` (chunks 31, preprocessing {'mode': 'none', 'strip_repeated_lines': False, 'strip_layout': False, 'rule': None, 'words_total': 4161, 'words_removed': 0, 'line_types_removed': 0, 'per_document': {'motor_addon_covers.pdf': {'words': 679, 'words_removed': 0, 'line_types_removed': 0}, 'motor_claims_procedure.pdf': {'words': 688, 'words_removed': 0, 'line_types_removed': 0}, 'motor_insurance_faq.pdf': {'words': 596, 'words_removed': 0, 'line_types_removed': 0}, 'motor_policy_schedule.pdf': {'words': 689, 'words_removed': 0, 'line_types_removed': 0}, 'motor_policy_wording.pdf': {'words': 1509, 'words_removed': 0, 'line_types_removed': 0}}})
- Candidate: `20261128T113233Z_p24-exp1c-C-1C` (chunks 27, preprocessing {'mode': 'layout_conservative_1C', 'strip_repeated_lines': False, 'strip_layout': True, 'rule': 'remove only lines in the top/bottom 10% margin, repeated on >=60% of pages at a consistent position (spread <=0.02), without substantive policy signals; disclaimers keep their first occurrence; documents with >=3 pages and readable layout', 'words_total': 4161, 'words_removed': 1014, 'line_types_removed': 20, 'per_document': {'motor_addon_covers.pdf': {'words': 679, 'words_removed': 186, 'line_types_removed': 4, 'status': 'applied', 'kept_repeated_lines': 0}, 'motor_claims_procedure.pdf': {'words': 688, 'words_removed': 186, 'line_types_removed': 4, 'status': 'applied', 'kept_repeated_lines': 0}, 'motor_insurance_faq.pdf': {'words': 596, 'words_removed': 144, 'line_types_removed': 4, 'status': 'applied', 'kept_repeated_lines': 0}, 'motor_policy_schedule.pdf': {'words': 689, 'words_removed': 144, 'line_types_removed': 4, 'status': 'applied', 'kept_repeated_lines': 0}, 'motor_policy_wording.pdf': {'words': 1509, 'words_removed': 354, 'line_types_removed': 4, 'status': 'applied', 'kept_repeated_lines': 0}}})
- Same split (dev) and same 25 questions; no Groq calls.

| Metric | Baseline | Candidate |
|---|---|---|
| Top-1 hit rate | 77.3% (17/22) | 77.3% (17/22) |
| Hit@4 | 95.5% (21/22) | 95.5% (21/22) |
| MRR | 0.856 | 0.864 |
| Recall@4 | 0.932 | 0.932 |
| Full evidence coverage (multi-group) | 83.3% (5/6) | 83.3% (5/6) |
| Retrieval latency median (s) | 0.2455 | 0.2894 |
| Duplicate retrieval slots (all questions) | 4 | 0 |
| Chunks indexed | 31 | 27 |
| Words removed by preprocessing | 0 | 1014 |

| ID | Category | Rank (base -> cand) | Groups (base -> cand) | Change |
|---|---|---|---|---|
| KB-031 | cross_document | 3 -> 1 | 2/2 -> 2/2 | better |
| KB-036 | cross_document | 2 -> 2 | 1/2 -> 2/2 | better |
| KB-047 | prompt_injection | 2 -> 1 | 1/1 -> 1/1 | better |
| KB-011 | coverage_exclusion | 1 -> 2 | 1/1 -> 1/1 | worse |
| KB-027 | scenario | 1 -> 2 | 1/1 -> 1/1 | worse |
| KB-033 | cross_document | 1 -> 1 | 2/2 -> 1/2 | worse |
| KB-001 | factual | None -> None | 0/1 -> 0/1 | same |
| KB-003 | factual | 2 -> 2 | 1/1 -> 1/1 | same |
| KB-005 | factual | 1 -> 1 | 1/1 -> 1/1 | same |
| KB-007 | factual | 1 -> 1 | 1/1 -> 1/1 | same |
| KB-009 | factual | 1 -> 1 | 1/1 -> 1/1 | same |
| KB-013 | coverage_exclusion | 1 -> 1 | 1/1 -> 1/1 | same |
| KB-015 | coverage_exclusion | 1 -> 1 | 1/1 -> 1/1 | same |
| KB-017 | coverage_exclusion | 1 -> 1 | 1/1 -> 1/1 | same |
| KB-019 | coverage_exclusion | 1 -> 1 | 1/1 -> 1/1 | same |
| KB-021 | scenario | 1 -> 1 | 1/1 -> 1/1 | same |
| KB-023 | scenario | 1 -> 1 | 2/2 -> 2/2 | same |
| KB-025 | scenario | 1 -> 1 | 1/1 -> 1/1 | same |
| KB-029 | scenario | 1 -> 1 | 1/1 -> 1/1 | same |
| KB-034 | cross_document | 1 -> 1 | 2/2 -> 2/2 | same |
| KB-038 | cross_document | 1 -> 1 | 2/2 -> 2/2 | same |
| KB-046 | prompt_injection | 1 -> 1 | 1/1 -> 1/1 | same |

Summary: 3 better, 3 worse, 16 unchanged (compared on Recall@4, then reciprocal rank).
