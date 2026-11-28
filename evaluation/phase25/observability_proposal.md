# Evaluation observability improvements (PROPOSAL ONLY, NOT IMPLEMENTED)

Status: proposal, 2026-11-28. No code changed and no Groq calls made. Implementation requires owner approval.

## 1. Problem

SR-016 (P2-D06) could not be diagnosed. The archive keeps only the answer *after* `validate()`. Every rejection
path in `validate()` returns the same `FALLBACK` sentence:

1. invalid JSON
2. missing keys
3. empty answer
4. sources not a list, or empty
5. a source ID that is not an int or out of range
6. inline `[n]` markers that differ from `sources`

So "the model refused", "the model explained the conflict but listed no sources" and "the citation check rejected a
good answer" all look identical in the records. The same gap will hide future validator interactions (e.g. SR-011
full-width brackets).

## 2. Goals and non-goals

| Goal | Non-goal |
|---|---|
| Keep the raw model content before validation, for evaluation runs only | Changing `validate()`, `ask()`, the prompt, the model, retrieval or `app.py` |
| Keep the final validated answer and the accepted source IDs | Logging anything from the Streamlit app or user uploads |
| Name the reason a response was replaced by the fallback | Storing request messages, headers, API keys or model reasoning text |
| Keep execution errors (API/pipeline/token limit) clearly separate from validation outcomes | Re-running any past experiment (a diagnostic re-run would need separate approval) |

## 3. Proposed design (evaluation code only: `evaluation/run_eval.py` and tests)

### 3.1 Raw response capture (opt-in)
- New flag `--capture-raw-responses`, **off by default**.
- `UsageRecorder` already holds the Groq response object (`recorder.last`) as a pass-through observer. When the flag
  is on, the runner reads `recorder.last.choices[0].message.content` **after** `ask()` returns. `ask()` itself is not
  touched, and the request and response are not modified.
- The content is stored in a separate file inside the history folder (`raw_responses.jsonl`, one line per question).
  It is **not** stored in `latest.csv`, `summary.md` or the main `latest.json` results, so the existing reports and
  their consumers do not change.
- **Stored per line:** `id`, `attempt`, `raw_content` (scrubbed and capped at 8,000 characters), `raw_content_sha256`
  (computed before the cap) and `finish_reason`.
- The model's separate reasoning field is **not** stored; only its token count is kept, as today.

### 3.2 Final validated response
These fields are added to each EVALUATED result. They are additive, so old archives still load and rescore.
- `validated_answer`: today's `answer`, unchanged.
- `validated_source_ids`: the excerpt IDs that `validate()` returned.
- `fallback_applied`: `answer == FALLBACK`.

### 3.3 Validation outcome (why the fallback was used)
- A new evaluation-side function, `classify_validation(raw, n_chunks)`, mirrors the order of checks in `validate()` and
  returns one label:
  - `OK`
  - `OK_MARKERS_APPENDED`
  - `INVALID_JSON`
  - `MISSING_KEYS`
  - `EMPTY_ANSWER`
  - `SOURCES_NOT_LIST`
  - `EMPTY_SOURCES`
  - `SOURCE_ID_INVALID`
  - `INLINE_SOURCES_MISMATCH`
  - `MODEL_TEXT_EQUALS_FALLBACK` (the model itself wrote the fallback sentence)
- It **never** changes the answer. It is a read-only explanation. `validate()` stays the only authority.
- **Drift protection:**
  - a test runs both functions on a table of about 25 crafted responses and asserts that
    `fallback_applied == (label not in {OK, OK_MARKERS_APPENDED})` in every case
  - at run time, any disagreement is recorded as `VALIDATION_CLASSIFIER_DISAGREEMENT` and never hidden
  - a test pins the `src/rag.py` fingerprint, so a future validator change forces the classifier to be reviewed

### 3.4 Execution errors kept separate
- `status` values keep their meaning (`EVALUATED`, `API_ERROR`, `PIPELINE_ERROR`, `COMPLETION_TOKEN_LIMIT_ERROR`).
- Validation labels exist **only** on `EVALUATED` records. An execution error never gets a validation label.
- New field `error_phase` (`retrieval` | `generation`) on error records.
- For `COMPLETION_TOKEN_LIMIT_ERROR`, the scrubbed and capped `failed_generation` text from the error body is written
  to `raw_responses.jsonl`, only when the flag is on.
- The summary gets a "validation outcomes" table, kept apart from the existing "execution error types" table.

### 3.5 Secrets and sensitive information
- Raw content and error text pass through the existing `scrub()` (API key replaced with `***`). An additional pattern
  check removes anything shaped like `gsk_...` before writing.
- Never stored: request messages, HTTP headers, environment variables, the `.env` file, or model reasoning text.
- A test writes a fake key into a fake model reply and asserts that it does not appear in any written file.
- The pre-commit secret scan is extended to `raw_responses.jsonl`.

### 3.6 Restricted to synthetic evaluation data
The flag is refused unless the dataset is one of these:
- `legacy`: the original synthetic PDF
- `kb --split dev`
- `p2diag`

The held-out test split is already refused by the runner, and stays refused. The Streamlit app does not use the
runner, so user uploads are never captured.

### 3.7 Existing behaviour preserved
- `src/rag.py` and `app.py`: no change; their fingerprints are asserted by tests.
- With the flag off, the output files must be identical to today's except for the new additive fields.
- **Tests with a fake Groq client:**
  - answers and scores are identical with the flag on and off
  - the recorder still does not alter the request
  - diagnostic and targeted runs still never update `latest.*`

## 4. Proposed tests (about 15, no API calls)
- Classifier/validate agreement table, one test per rejection path.
- `MODEL_TEXT_EQUALS_FALLBACK` case.
- Raw file written only with the flag on; contains no key; cap and hash correct.
- Flag refused for an unsupported dataset or split.
- Error records keep their status and get no validation label; token-limit `failed_generation` captured and scrubbed.
- Flag on/off results identical (apart from the additive fields).
- `src/rag.py` and `app.py` fingerprints unchanged.

## 5. Effort, risk and API usage
- **Effort:** one small runner change, tests, and a CLAUDE.md command line.
- **Risk:**
  - the classifier could drift from `validate()`; mitigated by the agreement test and the run-time disagreement record
  - raw text could contain sensitive data; mitigated by synthetic-only data, scrubbing and the separate file
- **API usage to implement: none.** An optional later diagnostic would re-run P2-D06 once with capture on (1 call,
  about 650 tokens) to answer SR-016. It would need its own approval and does not reopen P2.

## 6. Approval requested
1. Implement sections 3.1-3.7 with the tests in section 4, without API calls.
2. Separately and optionally: a single P2-D06 diagnostic call with capture on.
