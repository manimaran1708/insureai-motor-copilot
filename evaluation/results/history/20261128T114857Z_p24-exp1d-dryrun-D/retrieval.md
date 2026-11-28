# Retrieval benchmark

- **Run (UTC):** 2026-11-28T11:48:57+00:00 | split: dev | documents: 5 | chunks: 27 | k=4 | no Groq calls
- **Preprocessing:** {'mode': 'layout_conservative_1C', 'strip_repeated_lines': False, 'strip_layout': True, 'rule': 'remove only lines in the top/bottom 10% margin, repeated on >=60% of pages at a consistent position (spread <=0.02), without substantive policy signals; disclaimers keep their first occurrence; documents with >=3 pages and readable layout', 'words_total': 4161, 'words_removed': 1134, 'line_types_removed': 20, 'per_document': {'motor_addon_covers.pdf': {'words': 679, 'words_removed': 210, 'line_types_removed': 4, 'status': 'applied', 'kept_repeated_lines': 0}, 'motor_claims_procedure.pdf': {'words': 688, 'words_removed': 210, 'line_types_removed': 4, 'status': 'applied', 'kept_repeated_lines': 0}, 'motor_insurance_faq.pdf': {'words': 596, 'words_removed': 168, 'line_types_removed': 4, 'status': 'applied', 'kept_repeated_lines': 0}, 'motor_policy_schedule.pdf': {'words': 689, 'words_removed': 168, 'line_types_removed': 4, 'status': 'applied', 'kept_repeated_lines': 0}, 'motor_policy_wording.pdf': {'words': 1509, 'words_removed': 378, 'line_types_removed': 4, 'status': 'applied', 'kept_repeated_lines': 0}}, 'layout_options': {'keep_disclaimer_copy': False}}

| Scope | n | Top-1 | Hit@4 | MRR | Recall@4 | Full coverage (multi-group) |
|---|---|---|---|---|---|---|
| overall | 6 | 33.3% (2/6) | 100.0% (6/6) | 0.639 | 1.0 | 100.0% (2/2) |
| coverage_exclusion | 1 | 0.0% (0/1) | 100.0% (1/1) | 0.5 | 1.0 | n/a (0/0) |
| cross_document | 2 | 50.0% (1/2) | 100.0% (2/2) | 0.75 | 1.0 | 100.0% (2/2) |
| factual | 1 | 0.0% (0/1) | 100.0% (1/1) | 0.333 | 1.0 | n/a (0/0) |
| scenario | 2 | 50.0% (1/2) | 100.0% (2/2) | 0.75 | 1.0 | n/a (0/0) |
| unsupported | 0 | n/a (0/0) | n/a (0/0) | None | None | n/a (0/0) |

Latency median 0.3384 s, P95 2.1738 s

| ID | Category | Rank | Groups retrieved | Retrieved (top 4) |
|---|---|---|---|---|
| KB-001 | factual | 3 | 1/1 | motor_insurance_faq.pdf#4, motor_policy_wording.pdf#1, motor_policy_schedule.pdf#1, motor_addon_covers.pdf#2 |
| KB-036 | cross_document | 2 | 2/2 | motor_insurance_faq.pdf#2, motor_policy_wording.pdf#7, motor_policy_wording.pdf#3, motor_addon_covers.pdf#5 |
| KB-011 | coverage_exclusion | 2 | 1/1 | motor_insurance_faq.pdf#2, motor_policy_wording.pdf#3, motor_policy_wording.pdf#7, motor_addon_covers.pdf#3 |
| KB-021 | scenario | 1 | 1/1 | motor_policy_wording.pdf#7, motor_insurance_faq.pdf#2, motor_claims_procedure.pdf#5, motor_policy_wording.pdf#3 |
| KB-027 | scenario | 2 | 1/1 | motor_claims_procedure.pdf#2, motor_claims_procedure.pdf#3, motor_policy_wording.pdf#8, motor_policy_wording.pdf#6 |
| KB-043 | unsupported | None | None | motor_policy_wording.pdf#4, motor_policy_schedule.pdf#3, motor_claims_procedure.pdf#4, motor_policy_wording.pdf#3 |
| KB-031 | cross_document | 1 | 2/2 | motor_addon_covers.pdf#3, motor_policy_schedule.pdf#2, motor_claims_procedure.pdf#4, motor_policy_schedule.pdf#3 |
