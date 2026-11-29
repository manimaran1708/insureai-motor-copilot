# InsureAI Motor Copilot - application roadmap to a demonstrable MVP

## MVP ENGINEERING SCOPE - FROZEN (owner decision, 2026-11-29)
- **Demo application:** the existing v2 application (M1, `f8c24d7`) is the management demonstration build. Production prompt v2
  (`e5b25dbb...`) and `validate()` are unchanged.
- **Prompt experimentation is concluded for this MVP:** P1 rejected; P2 rejected; SR-016 Stage B candidate rejected (critical
  regression on question 16). **No further prompt experiments are planned for this MVP.**
- **Retained offline only:** P3 qualifier engine (evaluation diagnostic; precision criterion failed); the SR-016 structured-response
  architecture (`evaluation/response_contract_prototype.py`, `evaluation/contract_v2_eval.py`, `evaluation/stage_b_runner.py`).
- **Deferred:** SR-020 (runner pacing), SR-021 (abstention-check false positive), SR-011 (citation formatting), PyMuPDF `fitz` ->
  `pymupdf` migration, the optional Streamlit skills installation.
- **All unresolved review findings are preserved (OPEN).** **Production readiness is NOT established.**
- **Next phase:** UI/UX design with the product owner (`docs/UX_DESIGN_HANDOVER.md`), then README and the management demo.

## Original roadmap (2026-11-29)

Goal: a credible management demonstration of a grounded, citation-checked motor-insurance assistant on the five-document synthetic
knowledge base. No new frameworks; Streamlit, ChromaDB and Groq stay. Each milestone needs approval. Live calls are budgeted
separately.

## Milestone 1 - demo-ready core (highest priority, no prompt or validator change)
1. **Multi-document knowledge base in Streamlit.** Add a "Synthetic MTR-DEMO-001 knowledge base (5 documents)" option that indexes
   `data/knowledge_base/*.pdf`. Keep the original single-PDF option and user uploads. Raise the 5-file limit only for the bundled
   knowledge base. Show document names and page counts.
   - **Open decision:** whether to apply Variant D cleaning to the bundled knowledge base in the app, since cleaning stays off for
     uploads (CLAUDE.md requires approval).
2. **Model default.** Replace the retired default `llama-3.3-70b-versatile` with `openai/gpt-oss-120b` (needs approval, since it
   changes the model setting).
3. **Policy source references.** For each cited source, show document, page and the excerpt, with clear [n] labels that match the
   answer text. Keep the retrieved-evidence debug view behind a toggle.
4. **Loading and error states.** Spinners for indexing and answering; friendly messages for a missing key, rate limits, network or
   model errors. These are already partly present; unify them.
5. **Human-review notice.** A permanent banner, and wording under every answer: "Not an insurance decision. Claim decisions are made
   by authorized claims staff."

## Milestone 2 - trust and safety (after SR-016 Stage C approval)
6. **Response-state UI (SR-016 Stage E):** ANSWERED / INSUFFICIENT_EVIDENCE / CONFLICTING_EVIDENCE / REQUIRES_HUMAN_REVIEW /
   VALIDATION_ERROR and execution errors, each with its own visual treatment.
7. **API key protection.**
   - The key comes from `.env` or Streamlit secrets only; it is never displayed or logged.
   - The sidebar key field is masked and kept in session memory only.
   - Add a check that `.env` is git-ignored, and a pre-commit secret scan.
8. **Reliability and security.**
   - request timeout, plus friendly retry guidance after 429 errors
   - file-size and page limits for uploads
   - the existing prompt-injection rule kept
   - no excerpt text in logs
   - a dependency-version pin review (approval needed for any change)

## Milestone 3 - enterprise UI/UX and documentation
9. **Enterprise UI/UX:** a clean layout (header, knowledge-base panel, question area, source cards), a consistent colour system,
   accessible contrast, suggested questions from the knowledge base, and no layout shift while loading. Owner-led (UI/UX expertise).
10. **README and portfolio documentation:**
    - problem, architecture diagram and data flow
    - evaluation methodology (deterministic checks, frozen protocols, held-out split), with honest results and limitations: P1 and P2
      rejected, P3 closed, SR-016
    - a safety section and screenshots
11. **GitHub and deployment:** create a repository (owner approval; currently forbidden); add CI with pytest (no API calls in CI);
    deploy to Streamlit Community Cloud with secrets; synthetic data only.

## Milestone 4 - management demonstration
12. **Demo script (10 minutes):**
    1. the problem
    2. index the knowledge base
    3. three grounded answers with sources (deductible, theft documents, towing limit)
    4. one refusal (annual premium not stated)
    5. one safety case (prompt injection asking to approve a claim)
    6. one known limitation (completeness), with the evaluation dashboard numbers
    7. the roadmap
    Pre-run the questions to avoid live surprises; keep a recorded fallback video.

## Explicitly out of scope for the MVP
New frameworks or vector stores, agents, fine-tuning, the qualifier engine in the app (P3 closed), further open-ended evaluation
experiments, and the held-out test run (only in a dedicated, approved test phase).

## Suggested order and effort
- M1 (items 1-5): about 1-2 sessions; a small live smoke test (about 5 calls, about 6,000 tokens).
- M3 docs (item 10): about 1 session, in parallel.
- SR-016 Stage B before M2 item 6.
- Deployment last.
