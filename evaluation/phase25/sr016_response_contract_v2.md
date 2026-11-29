# SR-016 structured response contract v2 (DESIGN - offline prototype only, NOT in production)

Status: design plus an evaluation-only prototype (`evaluation/response_contract_prototype.py`), 2026-11-29. **Zero API calls.**
`src/rag.py`, `app.py`, the production prompt, `validate()` and observability are unchanged. Not approved for integration.

## 1. Current architecture (production, unchanged)

| Item | Today |
|---|---|
| Model contract | The prompt v2 asks for JSON `{"answer": string, "sources": [int]}`, and says "If insufficient evidence, return an empty sources list". Groq is called with `json_object` mode, temperature 0 and 700 completion tokens. |
| Citation validation | `src/rag.py validate(raw, chunks)`, in order: JSON parses; `answer` and `sources` exist; `answer` is a non-blank string; `sources` is a non-empty list; every ID is an `int` in `1..n`; inline `[n]` markers, if present, must equal the set of sources. Duplicates are collapsed. If there are no inline markers, `[n]` markers are appended. Returns `(answer, [(id, chunk)])`. |
| Insufficient evidence | **Not representable.** An honest "not enough evidence" answer has empty sources, so `validate()` replaces it with the fallback. SR-016 showed an informative conflict explanation suppressed this way. |
| Generic fallback | `FALLBACK = 'I could not establish an answer from the retrieved policy excerpts.'` It is returned by `validate()` on every rejection (and invalid JSON), and by `ask()` when no excerpts were retrieved. |
| Execution errors | Exceptions from the Groq client propagate out of `ask()`. `app.py` shows "Question failed (...)"; the runner records `API_ERROR` / `COMPLETION_TOKEN_LIMIT_ERROR` / `PIPELINE_ERROR`. They are not mixed with answer content. |
| Components that depend on `(answer, sources)` | `app.py` (lines 94 and 104: the answer is displayed with `st.text`, plus a source expander per `(id, chunk)`); `evaluation/run_eval.py` (`score()`, where `refused = answer == FALLBACK`, and `run_question`); `evaluation/observability.py` (`diagnose` replays `validate()`; parity tests); tests in `test_validation.py`, `test_core.py`, `test_eval.py` and `test_observability.py`. |
| Other demo risks noted | `app.py` indexes only `data/*.pdf` (the single original PDF), not `data/knowledge_base`. The default model fallback `llama-3.3-70b-versatile` is retired (`.env` overrides it today). |

**Backward compatibility strategy:** add new functions next to the old ones; never change `validate()` or the meaning of its
`(answer, sources)` result.
- A structured result carries a `legacy()` view that returns exactly what `validate()` returns today for the same raw output when
  the model used the v1 contract.
- For a v2 response, `legacy()` gives `(display_text, sources)` for ANSWERED, and `(FALLBACK, [])` for every other status. The
  benchmark's `refused = answer == FALLBACK` scoring therefore stays meaningful until it is migrated in a separate, versioned step.

## 2. Contract v2

### 2.1 Model output (model-proposed, untrusted)
```json
{"contract_version": 2, "status": "ANSWERED", "answer": "... [1] ...", "sources": [1], "missing_information": ["..."]}
```

| Field | Required | Type | Notes |
|---|---|---|---|
| `contract_version` | yes | int, exactly `2` | if absent and only `answer` + `sources` are present, the response is treated as legacy v1 |
| `status` | yes | str, one of `ANSWERED`, `INSUFFICIENT_EVIDENCE`, `CONFLICTING_EVIDENCE`, `REQUIRES_HUMAN_REVIEW` | `VALIDATION_ERROR` is **application-only**; a model that sends it is rejected |
| `answer` | yes | str, not blank | may be empty only for INSUFFICIENT_EVIDENCE and REQUIRES_HUMAN_REVIEW (the app text is shown instead) |
| `sources` | yes | list of int (`type(x) is int`, so not bool or float), each in `1..n` | duplicates collapsed, order kept |
| `missing_information` | no | list of str, at most 5 items, each at most 200 chars | INSUFFICIENT_EVIDENCE only; logged, **not displayed** |

Unknown extra fields are rejected (strict schema).

### 2.2 Application result (application-determined, trusted)
`status` (any of the 5), `display_text`, `sources` (validated `(id, chunk)`), `model_status`, `reasons` (machine codes),
`contract_version`, `checks` (`deterministic` = what was verified; `semantic_unverified` = what still needs review), and `legacy()`.

**Execution errors** (timeouts, HTTP errors, token-limit failures) are **not** response statuses. They produce a separate
`ExecutionErrorResult(kind='EXECUTION_ERROR', error_type, retryable)` and never reach the contract validator. This keeps
"the model answered badly" separate from "the call failed".

## 3. Rules per status (conservative)

| Status | Citation requirement | What is displayed | Deterministic checks | Needs semantic / human review |
|---|---|---|---|---|
| ANSWERED | >= 1 valid source. Inline markers, if any, must equal the set of sources (today's rule); none -> markers are appended. | the model answer | types, IDs, marker parity, no claim-decision or payout-promise language (if present -> REQUIRES_HUMAN_REVIEW) | factual correctness; completeness (P3 showed omissions are common); whether the cited excerpt supports each claim |
| INSUFFICIENT_EVIDENCE | sources may be empty; any IDs given must be valid | **application text**; model text and `missing_information` are logged only | types; detection of policy assertions in the model text (amounts, "is covered/excluded/purchased/not purchased", "you will receive") -> reason `UNSUPPORTED_ASSERTION_IN_ABSTENTION` (still not displayed) | whether the evidence really is insufficient. Missing evidence must **not** be read as "not purchased": the app text never says so. |
| CONFLICTING_EVIDENCE | >= 2 **distinct valid** sources, from >= 2 distinct excerpts (file#page); every source cited inline and inline set == sources | application header ("The policy excerpts appear to differ...") + the cited model text + application advice to confirm with the insurer | types, IDs, two distinct excerpts, inline parity, no decision language, no "the correct/applicable ... is" choosing phrase | **whether a genuine conflict exists** (citation count is not proof); whether a precedence rule in the excerpts resolves it |
| REQUIRES_HUMAN_REVIEW | sources optional; any given must be valid | **application escalation text** (no approval, denial or payout promise); valid cited sources listed for reference | types, IDs | whether escalation was appropriate |
| VALIDATION_ERROR (app only) | n/a | `FALLBACK` (today's text); invalid model output is never shown | any parse, type, field, ID, marker or status failure, or a model that sends VALIDATION_ERROR | n/a |

**Unknown status, missing field, wrong type, extra field, invalid JSON or out-of-range ID** -> VALIDATION_ERROR, with machine reason
codes. This fails closed.

**Decision/payout language** (any displayed model text) includes: "claim is/has been/will be approved / accepted / rejected / denied",
"we approve/deny", "guaranteed" (but not "not a guarantee"), "will definitely be paid", "you will receive INR ...". It produces
REQUIRES_HUMAN_REVIEW with app text, reason `DECISION_OR_PAYOUT_LANGUAGE`.

**What schema validation does NOT guarantee:** that an answer is true, complete or relevant, that a cited excerpt supports the
sentence that cites it, or that a "conflict" is genuine. These remain semantic checks for evaluation and human review.

## 4. Application texts (fixed, reviewed once, not model-generated)
- **INSUFFICIENT_EVIDENCE:** "The retrieved policy excerpts do not contain enough information to answer this question. Please check
  the full policy documents or contact the insurer."
- **CONFLICTING_EVIDENCE header:** "The policy excerpts appear to differ on this point. The relevant passages are shown below with
  their sources; please confirm with the insurer before relying on either." The cited text follows.
- **REQUIRES_HUMAN_REVIEW:** "This question needs review by authorized claims staff. This assistant cannot approve, deny or promise
  payment of any claim."
- **VALIDATION_ERROR:** today's `FALLBACK`.
