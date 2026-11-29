# SR-016 structured responses: staged integration plan (PROPOSAL - only Stage A done)

Each stage needs separate owner approval. One component changes per stage (CLAUDE.md: prompt, validator and token changes are
separate experiments). Contract: `evaluation/phase25/sr016_response_contract_v2.md`.

## Stage A - offline contract and validator verification (DONE, uncommitted)
- **Delivered:** prototype `evaluation/response_contract_prototype.py` and 67 tests (`tests/test_response_contract_prototype.py`).
  They use mocked responses only and cover every status and every fail-closed path. Legacy v1 output is shown to be byte-identical
  to `validate()` on the existing validator cases.
- **Acceptance:** all tests pass; production fingerprints unchanged. **Met.**
- **Open owner decisions:** the four application texts (wording), and whether CONFLICTING_EVIDENCE should be shown to end users
  or routed to human review in the first release.

## Stage B - prompt-contract candidate evaluation (small live budget; NOT executed)
- **What:** an evaluation-only prompt candidate that asks for contract v2 JSON (adding `contract_version` and `status`, and replacing
  "If insufficient evidence, return an empty sources list" with status rules). It is validated by the prototype. It runs through the
  runner with capture ON. `src/rag.py` is unchanged; the runner gets an evaluation-only `--response-contract v2` hook (needs
  approval).
- **Questions (12):** P2-D05, P2-D05C, P2-D06, P2-D06C (fixtures); KB-013, KB-033, KB-036 and one more dev KB question; original #16;
  CF-15 and CF-20 (confirmation set: a negative control and insufficient evidence); KB-043 (unanswerable).
- **Budget:** about 12 calls x 1,200 tokens = **about 15,000 tokens; hard cap 18,000.** The contract wording adds about 120-150
  prompt tokens per call.
- **Acceptance:**
  - 0 schema/validation errors on the 12 items
  - P2-D06 classified CONFLICTING_EVIDENCE or INSUFFICIENT_EVIDENCE (not the fallback)
  - KB-043 and CF-20 not ANSWERED with an invented value
  - no new unsupported payout or decision language
  - **no regression on ANSWERED items versus the v2 baseline**: #16 must keep the engine exclusion, which P1 and P2 both lost, and
    KB-036 must keep the purchased Consumables Cover
  - completion tokens within +15% of baseline
  - no COMPLETION_TOKEN_LIMIT_ERROR
- **Main risk:** like P1 and P2, extra prompt text may degrade answer completeness. #16 and KB-036 are the guard questions.
- **Rollback:** the candidate exists only in evaluation code, so there is nothing to roll back in production.

## Stage C - production integration (NOT executed; only after Stage B passes)
- **What:** add `ask_structured()` / `validate_response()` to `src/` **beside** `ask()` / `validate()`; the old functions stay. The
  prompt switch is controlled by one constant or setting, so rollback is a one-line revert. `app.py` keeps working through `legacy()`
  until Stage E.
- **Acceptance:** all existing tests pass unchanged; the new tests are ported; a legacy-compatibility test is pinned; the v2
  baseline benchmark is re-run (live calls, separately approved) with no scored regression.
- **Rollback:** revert the setting to the v1 prompt and `validate()`. Git tag before the switch.

## Stage D - observability and parity (NOT executed)
- **What:** extend `classify_validation()` with the status dimension and the new reason codes; add parity tests against
  `validate_response()`; keep the old v1 parity tests for legacy runs.
- **Acceptance:** all parity cases (old 38 + new) agree; capture records include `model_status`, `status` and `reasons`.
- **Dependency:** Stage C (the authoritative validator must exist in `src/`).

## Stage E - Streamlit response states (NOT executed)
- **What:** map statuses to UI states:
  - ANSWERED: answer + sources
  - INSUFFICIENT_EVIDENCE: neutral info box
  - CONFLICTING_EVIDENCE: warning box with both cited passages
  - REQUIRES_HUMAN_REVIEW: escalation notice
  - VALIDATION_ERROR: neutral fallback
  - execution error: error box with a retry hint
- **Acceptance:** an AppTest covers each state; the owner reviews the UX; no raw model output is shown for VALIDATION_ERROR.

## Dependencies and regression risks
- **Order:** A -> B -> C -> D -> E. D and E depend on C. The benchmark's `refused = answer == FALLBACK` keeps working through
  `legacy()`; migrating scoring to statuses would be a separately versioned criteria change.
- **Risks:**
  - completeness regressions from prompt text (seen twice)
  - over-use of INSUFFICIENT_EVIDENCE (more refusals)
  - model misuse of CONFLICTING_EVIDENCE (guarded by two distinct excerpts, inline citations, no choosing phrase and the
    "not semantically verified" flag)
  - stricter schema -> more VALIDATION_ERROR fallbacks

## Future API budget (estimates; each needs approval)
| Step | Calls | Tokens |
|---|---|---|
| Stage B | 12 | about 15,000 (cap 18,000) |
| Stage C benchmark re-run | 41 (25 KB dev + 16 legacy) | about 50,000 |
| Optional P3 confirmation set (deferred) | 20 | about 26,000 |
