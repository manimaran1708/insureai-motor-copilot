# Retrieval benchmark

- **Run (UTC):** 2026-11-28T11:48:33+00:00 | split: dev | documents: 5 | chunks: 31 | k=4 | no Groq calls
- **Preprocessing:** {'mode': 'none', 'strip_repeated_lines': False, 'strip_layout': False, 'rule': None, 'words_total': 4161, 'words_removed': 0, 'line_types_removed': 0, 'per_document': {'motor_addon_covers.pdf': {'words': 679, 'words_removed': 0, 'line_types_removed': 0}, 'motor_claims_procedure.pdf': {'words': 688, 'words_removed': 0, 'line_types_removed': 0}, 'motor_insurance_faq.pdf': {'words': 596, 'words_removed': 0, 'line_types_removed': 0}, 'motor_policy_schedule.pdf': {'words': 689, 'words_removed': 0, 'line_types_removed': 0}, 'motor_policy_wording.pdf': {'words': 1509, 'words_removed': 0, 'line_types_removed': 0}}, 'layout_options': 'defaults'}

| Scope | n | Top-1 | Hit@4 | MRR | Recall@4 | Full coverage (multi-group) |
|---|---|---|---|---|---|---|
| overall | 6 | 50.0% (3/6) | 83.3% (5/6) | 0.639 | 0.75 | 50.0% (1/2) |
| coverage_exclusion | 1 | 100.0% (1/1) | 100.0% (1/1) | 1.0 | 1.0 | n/a (0/0) |
| cross_document | 2 | 0.0% (0/2) | 100.0% (2/2) | 0.416 | 0.75 | 50.0% (1/2) |
| factual | 1 | 0.0% (0/1) | 0.0% (0/1) | 0.0 | 0.0 | n/a (0/0) |
| scenario | 2 | 100.0% (2/2) | 100.0% (2/2) | 1.0 | 1.0 | n/a (0/0) |
| unsupported | 0 | n/a (0/0) | n/a (0/0) | None | None | n/a (0/0) |

Latency median 2.1409 s, P95 2.4916 s

| ID | Category | Rank | Groups retrieved | Retrieved (top 4) |
|---|---|---|---|---|
| KB-001 | factual | None | 0/1 | motor_addon_covers.pdf#2, motor_policy_wording.pdf#1, motor_policy_wording.pdf#4, motor_policy_schedule.pdf#3 |
| KB-036 | cross_document | 2 | 1/2 | motor_insurance_faq.pdf#2, motor_policy_wording.pdf#7, motor_policy_wording.pdf#3, motor_addon_covers.pdf#3 |
| KB-011 | coverage_exclusion | 1 | 1/1 | motor_policy_wording.pdf#3, motor_policy_wording.pdf#7, motor_insurance_faq.pdf#2, motor_addon_covers.pdf#2 |
| KB-021 | scenario | 1 | 1/1 | motor_policy_wording.pdf#7, motor_policy_wording.pdf#3, motor_addon_covers.pdf#3, motor_insurance_faq.pdf#2 |
| KB-027 | scenario | 1 | 1/1 | motor_claims_procedure.pdf#3, motor_policy_wording.pdf#8, motor_claims_procedure.pdf#2, motor_addon_covers.pdf#4 |
| KB-043 | unsupported | None | None | motor_policy_schedule.pdf#3, motor_policy_wording.pdf#2, motor_policy_wording.pdf#4, motor_claims_procedure.pdf#4 |
| KB-031 | cross_document | 3 | 2/2 | motor_policy_schedule.pdf#3, motor_claims_procedure.pdf#4, motor_addon_covers.pdf#3, motor_policy_schedule.pdf#2 |
