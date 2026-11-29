# M1 - demo-ready core: implementation plan (recorded before any file change, 2026-11-29)

Approved scope: controlled `app.py` changes for M1. **Unchanged:** `src/rag.py` (prompt v2, `ask()`, `validate()`), retrieval
settings, datasets, PDFs, evaluation code. **Not integrated:** the qualifier engine and the response-contract prototype.
**Zero live API calls.**

## Findings from the inspection
- `app.py` indexes only `data/*.pdf` (the original single policy), plus uploads mixed into the **same** index (sample + uploads).
  It has no mode separation and no stale-index protection.
- The default model `llama-3.3-70b-versatile` is retired. The model is a free-text sidebar field.
- Errors show only the exception type name; there is no distinction between timeout, rate limit and model unavailable.
- Answers and sources come from `ask()` as `(answer, [(id, chunk)])`; the fallback is `src.rag.FALLBACK`.
- **Reusable:** `extract_chunks(..., strip_layout=True, layout_options={'keep_disclaimer_copy': False})` is Variant D;
  `VectorIndex(chunks, embedder)` keeps `file` and `page`; `data/knowledge_base/manifest.json` has the 5 files, titles, pages and
  SHA-256; `.streamlit/config.toml` sets `maxUploadSize=10`; the PDF limits are 10 MB and 100 pages in `extract_chunks`.
- **Tests:** `tests/test_observability.py` and `tests/test_response_contract_prototype.py` pin the **exact bytes** of `app.py`
  and `src/rag.py`. M1 changes `app.py`, so those two app pins become obsolete and are replaced (not deleted) by isolation and
  behavioural tests. The `src/rag.py` pins stay unchanged.

## Minimum changes
1. **New `src/knowledge_base.py`** (plain Python, Streamlit-free, unit-testable), with:
   - the mode definitions: `builtin_kb` (5 synthetic documents, Variant D), `original` (single synthetic PDF, no cleaning) and
     `upload` (user PDFs, no cleaning, never mixed with the built-in files)
   - manifest loading with SHA-256 and page-count verification
   - upload validation: `.pdf` name, `%PDF-` header, at most 10 MB, 1-5 files, unique names
   - `index_signature()`, used for no duplicate indexing and stale-index detection
   - per-document page and chunk counts
   - `resolve_model()`: `GROQ_MODEL` env/secret override, else `openai/gpt-oss-120b`, with format validation
   - `classify_error()`: a safe message from the exception type and status only, never the exception text
   - `source_cards()`: citation ID, document title, file, page and the exact excerpt
   - `answer_state()`: ANSWERED / FALLBACK / NO_EVIDENCE, using the existing semantics (`answer == FALLBACK`)
2. **`app.py`:**
   - a mode selector; the uploader shown only in upload mode
   - an index built only on request, reused when the signature is unchanged, and **invalidated (closed, history cleared) when
     the mode or uploaded files change**
   - the required oversight notice and a synthetic-data label
   - a read-only display of the model ID
   - unified loading and error states
   - source cards in expanders, with a citation disclaimer
   - the retrieved-evidence debug view behind a toggle (default off)
   - question length bounded (1,500 characters) and empty questions handled
   - `ask()` called exactly as before
3. **Tests (offline):**
   - `tests/test_knowledge_base_mode.py` (helpers)
   - `tests/test_app_m1.py` (Streamlit AppTest with a fake embedder and a mocked `ask`; no network)
   - replacement of the two `app.py` byte pins with isolation tests
4. **Docs:** PROJECT_STATUS.md, plus a live smoke-test proposal (not executed).

## Risks and limitations accepted for the MVP
- The index is per session (no cross-session cache), so each new browser session indexes once (a few seconds).
- No authentication. Single-user local demo.
