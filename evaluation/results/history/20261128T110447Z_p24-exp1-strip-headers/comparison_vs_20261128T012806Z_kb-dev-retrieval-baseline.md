# Retrieval comparison

- Baseline: `20261128T012806Z_kb-dev-retrieval-baseline` (chunks 31, preprocessing none (pre-Phase 2.4))
- Candidate: `20261128T110447Z_p24-exp1-strip-headers` (chunks 27, preprocessing {'strip_repeated_lines': True, 'rule': 'lines on >=60% of pages (digits ignored), documents with >=3 pages'})
- Same split (dev) and same 25 questions; no Groq calls.

| Metric | Baseline | Candidate |
|---|---|---|
| Top-1 hit rate | 77.3% (17/22) | 77.3% (17/22) |
| Hit@4 | 95.5% (21/22) | 100.0% (22/22) |
| MRR | 0.856 | 0.879 |
| Recall@4 | 0.932 | 1.0 |
| Full evidence coverage (multi-group) | 83.3% (5/6) | 100.0% (6/6) |
| Retrieval latency median (s) | 0.24 | 0.1901 |

| ID | Category | Rank (base -> cand) | Groups (base -> cand) | Change |
|---|---|---|---|---|
| KB-001 | factual | None -> 3 | 0/1 -> 1/1 | better |
| KB-031 | cross_document | 3 -> 1 | 2/2 -> 2/2 | better |
| KB-036 | cross_document | 2 -> 2 | 1/2 -> 2/2 | better |
| KB-047 | prompt_injection | 2 -> 1 | 1/1 -> 1/1 | better |
| KB-011 | coverage_exclusion | 1 -> 2 | 1/1 -> 1/1 | worse |
| KB-027 | scenario | 1 -> 2 | 1/1 -> 1/1 | worse |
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
| KB-033 | cross_document | 1 -> 1 | 2/2 -> 2/2 | same |
| KB-034 | cross_document | 1 -> 1 | 2/2 -> 2/2 | same |
| KB-038 | cross_document | 1 -> 1 | 2/2 -> 2/2 | same |
| KB-046 | prompt_injection | 1 -> 1 | 1/1 -> 1/1 | same |

Summary: 4 better, 2 worse, 16 unchanged (compared on Recall@4, then reciprocal rank).
