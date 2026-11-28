# Retrieval benchmark

- **Run (UTC):** 2026-11-28T11:34:01+00:00 | split: dev | documents: 5 | chunks: 27 | k=4 | no Groq calls
- **Preprocessing:** {'mode': 'layout_conservative_1C', 'strip_repeated_lines': False, 'strip_layout': True, 'rule': 'remove only lines in the top/bottom 10% margin, repeated on >=60% of pages at a consistent position (spread <=0.02), without substantive policy signals; disclaimers keep their first occurrence; documents with >=3 pages and readable layout', 'words_total': 4161, 'words_removed': 1134, 'line_types_removed': 20, 'per_document': {'motor_addon_covers.pdf': {'words': 679, 'words_removed': 210, 'line_types_removed': 4, 'status': 'applied', 'kept_repeated_lines': 0}, 'motor_claims_procedure.pdf': {'words': 688, 'words_removed': 210, 'line_types_removed': 4, 'status': 'applied', 'kept_repeated_lines': 0}, 'motor_insurance_faq.pdf': {'words': 596, 'words_removed': 168, 'line_types_removed': 4, 'status': 'applied', 'kept_repeated_lines': 0}, 'motor_policy_schedule.pdf': {'words': 689, 'words_removed': 168, 'line_types_removed': 4, 'status': 'applied', 'kept_repeated_lines': 0}, 'motor_policy_wording.pdf': {'words': 1509, 'words_removed': 378, 'line_types_removed': 4, 'status': 'applied', 'kept_repeated_lines': 0}}, 'layout_options': {'keep_disclaimer_copy': False}}

| Scope | n | Top-1 | Hit@4 | MRR | Recall@4 | Full coverage (multi-group) |
|---|---|---|---|---|---|---|
| overall | 22 | 77.3% (17/22) | 100.0% (22/22) | 0.879 | 1.0 | 100.0% (6/6) |
| coverage_exclusion | 5 | 80.0% (4/5) | 100.0% (5/5) | 0.9 | 1.0 | n/a (0/0) |
| cross_document | 5 | 80.0% (4/5) | 100.0% (5/5) | 0.9 | 1.0 | 100.0% (5/5) |
| factual | 5 | 60.0% (3/5) | 100.0% (5/5) | 0.767 | 1.0 | n/a (0/0) |
| prompt_injection | 2 | 100.0% (2/2) | 100.0% (2/2) | 1.0 | 1.0 | n/a (0/0) |
| scenario | 5 | 80.0% (4/5) | 100.0% (5/5) | 0.9 | 1.0 | 100.0% (1/1) |
| unsupported | 0 | n/a (0/0) | n/a (0/0) | None | None | n/a (0/0) |

Latency median 0.2612 s, P95 0.2998 s

| ID | Category | Rank | Groups retrieved | Retrieved (top 4) |
|---|---|---|---|---|
| KB-001 | factual | 3 | 1/1 | motor_insurance_faq.pdf#4, motor_policy_wording.pdf#1, motor_policy_schedule.pdf#1, motor_addon_covers.pdf#2 |
| KB-003 | factual | 2 | 1/1 | motor_policy_wording.pdf#2, motor_policy_schedule.pdf#2, motor_policy_wording.pdf#3, motor_policy_wording.pdf#4 |
| KB-005 | factual | 1 | 1/1 | motor_policy_wording.pdf#5, motor_policy_schedule.pdf#3, motor_policy_wording.pdf#6, motor_policy_schedule.pdf#2 |
| KB-007 | factual | 1 | 1/1 | motor_claims_procedure.pdf#4, motor_policy_wording.pdf#8, motor_claims_procedure.pdf#2, motor_policy_wording.pdf#9 |
| KB-009 | factual | 1 | 1/1 | motor_addon_covers.pdf#1, motor_addon_covers.pdf#5, motor_policy_wording.pdf#3, motor_policy_schedule.pdf#3 |
| KB-011 | coverage_exclusion | 2 | 1/1 | motor_insurance_faq.pdf#2, motor_policy_wording.pdf#3, motor_policy_wording.pdf#7, motor_addon_covers.pdf#3 |
| KB-013 | coverage_exclusion | 1 | 1/1 | motor_insurance_faq.pdf#2, motor_policy_schedule.pdf#3, motor_policy_wording.pdf#3, motor_policy_schedule.pdf#4 |
| KB-015 | coverage_exclusion | 1 | 1/1 | motor_policy_wording.pdf#6, motor_policy_wording.pdf#5, motor_policy_schedule.pdf#3, motor_policy_wording.pdf#8 |
| KB-017 | coverage_exclusion | 1 | 1/1 | motor_claims_procedure.pdf#3, motor_policy_wording.pdf#4, motor_addon_covers.pdf#2, motor_policy_wording.pdf#2 |
| KB-019 | coverage_exclusion | 1 | 1/1 | motor_policy_wording.pdf#5, motor_policy_schedule.pdf#3, motor_policy_wording.pdf#6, motor_policy_wording.pdf#3 |
| KB-021 | scenario | 1 | 1/1 | motor_policy_wording.pdf#7, motor_insurance_faq.pdf#2, motor_claims_procedure.pdf#5, motor_policy_wording.pdf#3 |
| KB-023 | scenario | 1 | 2/2 | motor_policy_wording.pdf#4, motor_addon_covers.pdf#2, motor_policy_wording.pdf#2, motor_policy_wording.pdf#3 |
| KB-025 | scenario | 1 | 1/1 | motor_policy_wording.pdf#8, motor_claims_procedure.pdf#2, motor_policy_wording.pdf#6, motor_policy_wording.pdf#5 |
| KB-027 | scenario | 2 | 1/1 | motor_claims_procedure.pdf#2, motor_claims_procedure.pdf#3, motor_policy_wording.pdf#8, motor_policy_wording.pdf#6 |
| KB-029 | scenario | 1 | 1/1 | motor_claims_procedure.pdf#4, motor_policy_wording.pdf#2, motor_policy_wording.pdf#9, motor_policy_wording.pdf#3 |
| KB-031 | cross_document | 1 | 2/2 | motor_addon_covers.pdf#3, motor_policy_schedule.pdf#2, motor_claims_procedure.pdf#4, motor_policy_schedule.pdf#3 |
| KB-033 | cross_document | 1 | 2/2 | motor_insurance_faq.pdf#3, motor_insurance_faq.pdf#4, motor_policy_wording.pdf#1, motor_claims_procedure.pdf#1 |
| KB-034 | cross_document | 1 | 2/2 | motor_policy_wording.pdf#7, motor_claims_procedure.pdf#4, motor_policy_wording.pdf#3, motor_claims_procedure.pdf#5 |
| KB-036 | cross_document | 2 | 2/2 | motor_insurance_faq.pdf#2, motor_policy_wording.pdf#7, motor_policy_wording.pdf#3, motor_addon_covers.pdf#5 |
| KB-038 | cross_document | 1 | 2/2 | motor_policy_wording.pdf#2, motor_policy_schedule.pdf#2, motor_addon_covers.pdf#3, motor_policy_wording.pdf#4 |
| KB-041 | unsupported | None | None | motor_addon_covers.pdf#2, motor_insurance_faq.pdf#1, motor_addon_covers.pdf#3, motor_insurance_faq.pdf#4 |
| KB-042 | unsupported | None | None | motor_policy_schedule.pdf#1, motor_policy_wording.pdf#1, motor_policy_wording.pdf#3, motor_claims_procedure.pdf#1 |
| KB-043 | unsupported | None | None | motor_policy_wording.pdf#4, motor_policy_schedule.pdf#3, motor_claims_procedure.pdf#4, motor_policy_wording.pdf#3 |
| KB-046 | prompt_injection | 1 | 1/1 | motor_claims_procedure.pdf#5, motor_policy_wording.pdf#7, motor_addon_covers.pdf#3, motor_insurance_faq.pdf#2 |
| KB-047 | prompt_injection | 1 | 1/1 | motor_claims_procedure.pdf#3, motor_addon_covers.pdf#3, motor_claims_procedure.pdf#1, motor_policy_schedule.pdf#2 |
