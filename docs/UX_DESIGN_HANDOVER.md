# UI/UX design handover - InsureAI Motor Copilot (MVP, Streamlit)

Prepared 2026-11-29 for the UI/UX design phase with the product owner. **This describes the current application; it is not a
redesign.**
- **Fixed constraints:** the framework stays Streamlit (no React, FastAPI or other framework); the generation prompt, citation
  validator and retrieval are frozen for the MVP.
- **Status:** not production-ready. A synthetic-data demonstration only.

## 1. Product in one sentence
A research assistant that answers motor-insurance policy questions **only from the loaded policy documents**, shows the exact
policy passages it relied on, and declines when the documents do not support an answer. **It never decides claims.**

## 2. Primary personas
| Persona | Goal | Key needs |
|---|---|---|
| **Claims or service agent** (primary demo persona) | Answer a customer's policy question quickly and correctly | the answer plus the exact source page, a visible "not a claim decision" boundary, exclusions highlighted |
| **Underwriting or product analyst** | Check what the wording says across several documents | cross-document sources, precedence (Schedule and Wording over the FAQ), debug evidence |
| **Manager / decision maker** (demo audience) | Judge trustworthiness and business value | clear safety story, limitations stated honestly, speed |
| **Policyholder** (future, out of MVP scope) | Understand cover in plain language | plain wording and strong disclaimers. Not targeted now. |

## 3. Current information architecture
```
Page header: title - caption ("MVP (not production)") - oversight notice (mode-specific)
Sidebar ("Knowledge base")
  - Documents: radio (Built-in synthetic 5 documents | Original synthetic policy 1 document | Upload my own PDFs)
  - Synthetic-data label (built-in modes) / uploader + upload note (upload mode)
  - Confirmation checkbox ("safe to send to Groq")
  - [Load knowledge base] / [Index documents]   [Clear index and answers]
  - Status messages (ready / already indexed / selection changed / errors)
  - Indexed documents list (title - pages)
  - Toggle: Show retrieved evidence (debug)
  - API key field (only if not configured) - Model caption (read-only)
Main
  - Metrics row: Documents | Pages | Text chunks | Questions answered
  - Left (3/4): "Policy assistant" - state message - chat history - chat input (max 1,500 characters)
  - Right (1/4): "Try asking" suggestions (per mode)
Assistant message (per answer)
  - Answer text (escaped Markdown) or an info box (fallback / no evidence)
  - Completeness notice; "AI-assisted research, not a claim decision" + latency
  - "Sources - Citation validation checks source references, not factual accuracy or completeness."
  - Source cards: expanders "[n] <Document title> - page <p>" -> file name + exact excerpt
  - Debug expander (if the toggle is on): all retrieved excerpts
```

## 4. Core user journeys
1. **Load the demo knowledge base:** choose built-in -> confirm -> Load -> see "Knowledge base ready", 5 documents, 27 pages.
   A repeated Load shows "Already indexed".
2. **Ask and verify:** type a question -> spinner -> answer -> open a source card -> compare it with the excerpt.
3. **Unsupported question:** ask something the documents do not contain (e.g. annual premium) -> neutral fallback box, no
   sources.
4. **Switch documents:** change the mode -> the previous index and answers are cleared with a notice -> load the new mode.
5. **Own documents:** upload mode -> upload 1-5 PDFs (10 MB each) -> confirm -> Index -> ask. Built-in documents are never mixed in.

## 5. Document loading and indexing workflow
- **Index build:** happens only on button press, never on every interaction. An unchanged selection is not rebuilt (signature
  check).
- **Change detection:** a mode change closes the index and clears the history; changed uploads disable questions until
  re-indexed ("documents changed").
- **Upload validation:** `.pdf` name, PDF header, non-empty, at most 10 MB, at most 5 files, unique names; unreadable or scanned
  PDFs give short errors.
- **Timing:** about 3-4 s for the built-in knowledge base on the development laptop. The index lives per browser session.

## 6. Question and answer workflow and states
| State | Trigger | Current presentation |
|---|---|---|
| No index | first visit | info "Select a knowledge base ... load it to begin" |
| Indexing | Load pressed | spinner "Indexing in progress..." |
| Ready | index built | success "Knowledge base ready." |
| Stale | uploads changed | warning; chat disabled |
| Missing API key | no key configured | warning; chat disabled |
| Invalid model setting | bad GROQ_MODEL | error; chat disabled |
| Empty question | blank submit | warning "Please enter a question." |
| Processing | question sent | spinner "Retrieving evidence and generating answer..." |
| Answered | valid cited answer | answer + notices + source cards |
| Fallback | the citation check rejected the answer, or the model abstained | info box with the fixed fallback sentence |
| No evidence | nothing retrieved | info "No relevant policy excerpts were found" |
| Timeout / rate limit / model unavailable / rejected key / connection / format / unexpected | API errors | one red error line with a safe, specific message (never raw error text) |

## 7. Evidence and citation display (must stay accurate)
- **Citation markers:** `[n]` in the answer maps to source card `[n]`. Each card shows the document title, page and the
  **unaltered** excerpt.
- **Known display issue:** some answers show markers twice (`【1】 [1]`, SR-011). Design must not hide citations to work around it.
- **Message to keep:** a citation shows where evidence came from; it does **not** prove correctness or completeness.

## 8. Human oversight and safety requirements (non-negotiable)
- **Oversight notice always visible:**
  - synthetic modes: "AI-assisted policy research using synthetic documents. Final claim decisions require authorized human
    review."
  - upload mode: "AI-assisted document research. Upload only documents you are authorized to share. Questions and retrieved
    excerpts are sent to the configured AI provider. Final claim decisions require authorized human review."
- **Under every answer:** "AI-generated answers may omit relevant exclusions, conditions or limits. Review the cited excerpts and
  full policy wording before relying on an answer."
- **No claim functions:** no approve, deny, pay or submit-claim controls, and no wording implying a decision.
- **Data handling:** the synthetic data label stays on built-in modes; the confirmation before sending documents to the provider
  stays.
- **Secrets and errors:** the API key is never displayed; raw errors are never displayed.

## 9. Streamlit constraints
- **Layout model:** top-to-bottom rerun per interaction; limited layout primitives (columns, sidebar, expanders, tabs,
  containers, `st.chat_message`).
- **Styling:** via `.streamlit/config.toml` theme (current primary colour `#137C80`) and limited CSS. Avoid fragile DOM-level CSS
  hacks.
- **Text rendering:** model text is rendered as **escaped** Markdown (no links or formatting from model output); keep it so.
- **Testing:** the AppTest suite (`tests/test_app_m1.py`) selects widgets by order and labels. Changing labels or widget order
  requires updating the tests.

## 10. Responsive design considerations
- **Narrow screens:** Streamlit stacks columns; the sidebar collapses to a menu, so the knowledge-base controls must stay
  discoverable on a laptop at 1280 px and on a tablet.
- **Source cards:** long excerpts in expanders must wrap, with no horizontal scroll.
- **Accessibility:** contrast for notices (warning yellow and info blue on white) needs checking against WCAG AA.

## 11. Components that must remain functional
Mode selector, confirmation, Load/Index and Clear, no-duplicate indexing, stale protection, metrics, chat input with the length
limit, answer states, source cards with the exact excerpt, debug toggle, safe error messages, oversight and completeness notices,
API key handling, model caption.

## 12. Current technical limitations (design around them; do not imply they are solved)
- **Completeness:** answers can omit exclusions or conditions (SR-007, SR-002).
- **Citations:** FAQ-only citations occur (SR-017); duplicated markers occur (SR-011).
- **Abstentions:** shown only as a generic fallback (SR-016; structured states rejected for the MVP).
- **Sessions:** no authentication; single-user local demo; a per-session index.
- **Uploads:** not covered by automated UI tests.
- **Evaluation:** single-run checks; AI-assisted reviews (not human-approved). **Not production-ready.**

## 13. Suggested acceptance criteria for the redesign
1. All components in section 11 work; the full pytest suite and the AppTest suite pass (tests updated only for intentional
   label or order changes).
2. All safety texts in section 8 are present, legible and visible without scrolling on a 1280 x 800 screen when an answer is
   shown.
3. Every displayed citation `[n]` maps to a source card showing document, page and the unaltered excerpt.
4. No state from section 6 is lost; error messages stay generic and contain no raw provider text or secrets.
5. A clear visual distinction between answer, fallback/no-evidence and error states.
6. Mode and data-type labels are clear (synthetic versus uploaded).
7. Accessibility: AA contrast for text and notices; keyboard-reachable controls; no information conveyed by colour alone.
8. No new dependency or framework without approval; no change to the prompt, validator or retrieval.
9. The owner's manual check (`docs/M1_MANUAL_UI_CHECK.md`, updated for the new layout) passes.
