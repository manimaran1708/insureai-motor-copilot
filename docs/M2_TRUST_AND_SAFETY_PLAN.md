# M2 trust-and-safety plan (PROPOSAL - nothing implemented; each step needs approval)

**Starting point:** M1 (`f8c24d7`) plus the live smoke test (`87ff3f4`): 6/6 integration gates passed. The known answer limitations
are SR-007 (flood restart exclusion omitted), SR-011 (duplicate citation markers), SR-016 (honest abstentions shown as the generic
fallback) and SR-017 (FAQ-only citations). **Not production-ready.** The qualifier engine (P3) stays closed and is not integrated.
No new P1, P2 or P3 prompt optimisation.

## 1. Minimal implementation sequence

| # | Step | Component | Live calls | Depends on |
|---|---|---|---|---|
| 1 | **SR-016 Stage B**: contract-v2 prompt candidate, evaluation only | evaluation code (candidate prompt, validate_response) | 12, about 15k tokens (cap 18k) | approval of `evaluation/phase25/sr016_stage_b_protocol_proposal.json` and its prerequisites |
| 2 | **Structured response states in production** (Stage C): `ask_structured()` / `validate_response()` beside the legacy functions; prompt switch by one setting; `legacy()` keeps the benchmark and the old callers working | `src/` | 0 (offline tests) + a separately approved benchmark re-run | Stage B pass |
| 3 | **Informative insufficient-evidence and conflict handling** (comes with step 2): application texts; conflicts need >= 2 distinct cited excerpts, flagged "not semantically verified" | `src/` | covered by step 2 | step 2 |
| 4 | **Human-review escalation** (comes with step 2): claim-decision or payout language -> REQUIRES_HUMAN_REVIEW with fixed escalation text | `src/` | covered by step 2 | step 2 |
| 5 | **Observability parity** (Stage D): status dimension in `classify_validation()`; new parity cases | evaluation code | 0 | step 2 |
| 6 | **Response-state UI** (Stage E): info box (insufficient), warning box with both cited passages (conflict), escalation notice (human review), neutral fallback (validation error), error box (execution) | `app.py` | 0 (AppTest) + owner browser check | step 2 |
| 7 | **SR-011 citation formatting**, separate validator experiment: normalise consistent `【n】` markers; acceptance decisions unchanged | `src/rag.py validate()` | 0 (offline replay of 257 archived answers) | independent; schedule after step 2, or before step 1 to keep Stage B clean |
| 8 | **Coverage-completeness safety communication** (UI text only): see section 2 | `app.py` | 0 | can be done with step 6 |

**Why this order:** structured states fix the clearest trust gap (SR-016) and unlock steps 3, 4 and 6. Citation formatting is
kept separate so its effect can be measured on its own. Completeness (SR-007) is not "fixed" by a prompt (P1 and P2 regressed it);
it is communicated honestly instead.

## 2. Application safety review (current UI; no change yet)

| Topic | Current | Gap | Minimal recommendation (UI/UX phase) |
|---|---|---|---|
| Synthetic data | caption under the mode selector; the notice says "synthetic documents" | the upload mode shares the same notice although uploads may not be synthetic | mode-specific banner text: built-in = "synthetic demonstration data"; upload = "your documents - confirm they are approved for processing" |
| Research vs decisions | top notice + "AI-assisted research, not a claim decision" under every answer | adequate | keep; move into a consistent answer footer component |
| Possible missing conditions or exclusions | not communicated | **main gap** (SR-007: the flood restart exclusion was omitted in live answers) | add under coverage answers: "Coverage answers may not list every exclusion or condition. Open the cited sources and check the full policy wording." Show it when the question asks about cover (simple keyword rule, display only) or always. |
| Limits of citation validation | caption "a citation does not guarantee..." | adequate wording, low visibility | keep the text; place it next to the source cards heading ("Sources (verify before relying)") |
| Human review requirements | top notice | no specific path for claim or payout questions | comes with structured states (REQUIRES_HUMAN_REVIEW escalation text) |
| Errors and abstentions | safe messages; the generic fallback | abstentions are uninformative (SR-016) | comes with structured states (INSUFFICIENT_EVIDENCE text) |

## 3. Maintenance backlog (deferred)
- **PyMuPDF `fitz` deprecation.** The warning "The `fitz` API is deprecated..." appears in every run. Usages:
  `src/documents.py` (import and 2 x `fitz.open`) and `tests/test_knowledge_base_mode.py` (1 test). `pymupdf` 1.28.2 is already
  installed, so the migration needs no new dependency.
  - **Plan:**
    1. Replace `import fitz` with `import pymupdf` and `fitz.open` with `pymupdf.open` (same API).
    2. Run the full suite (527).
    3. Confirm chunk equality for all 6 PDFs and all 3 cleaning variants (A, 1A, D): byte-identical chunk lists and the same
       `boilerplate_report`.
    4. Re-run the retrieval-only dev evaluation (zero API) and compare it with the latest retrieval archive (identical metrics expected).
    5. Run the M1 AppTest suite.
  - **Risk:** low; the module is an alias. Rollback is a one-line revert.
- **Optional Streamlit skills installation (separate future decision):** not installed. Decide during the UI/UX phase whether
  the extra tooling is worth it; it would need approval as a new dependency.

## 4. Known limitations carried into M2
Single-run evaluations; AI-assisted verdicts (not human-approved); answer completeness is unreliable; FAQ-only citations; no
authentication; per-session index; upload UI not covered by AppTest; a possible hidden SDK retry.
