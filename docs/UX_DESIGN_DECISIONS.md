# UX design decisions - Concept A, Enterprise Research Workspace

Recorded 2026-11-29 (product owner decisions). Status: the **visual concept and adaptations are approved**; detailed specifications
remain **provisional until the Figma design review and approval**. No UI implementation before that approval.
References: `docs/CONCEPT_A_FEASIBILITY.md`, `docs/FIGMA_DESIGN_REQUIREMENTS.md`, `docs/FIGMA_CONTENT_REFERENCE.md`.

## 1. Approved decisions
| # | Decision | Status |
|---|---|---|
| D1 | Concept A - Enterprise Research Workspace (knowledge base / research / evidence) | **approved** |
| D2 | Knowledge-base panel = **native collapsible Streamlit sidebar** (not a 22% column) | **approved** |
| D3 | Citation-to-evidence linking with **citation selector buttons or a segmented control** (inline `[n]` text is not clickable) | **approved** |
| D4 | **Evidence inspector collapse toggle** (layout switch on rerun, not an animated slide-out) | **approved** |
| D5 | **Native responsive stacking** (no custom breakpoints) | **approved** |
| D6 | **Material Symbols** instead of Lucide | **approved** |
| D7 | **Inter** typography preferred, with **locally bundled font files**; subject to licence verification (expected SIL OFL 1.1) and separate approval before any file is added | **pending** licence check and approval |
| D8 | **Minimal CSS only**; **no custom JavaScript**; **no framework migration** | **approved** |

## 2. Provisional visual specification (to be confirmed in Figma)
- **Colours:** Primary Navy `#142E45`, Accent Teal `#0F766E`, Background `#F1F5F9`, Surface `#FFFFFF`.
  - **Computed contrast:** navy 13.94:1 on white and 12.72:1 on `#F1F5F9`; teal 5.47:1 on white and 5.00:1 on `#F1F5F9`;
    white on teal 5.47:1. All pass AA for normal text.
  - Teal on `#F1F5F9` has little margin, so no lighter teal tints for text.
- **Type:** Inter (D7 pending); fallback to the Streamlit default sans-serif until approved.
- **Spacing:** 8-point system as a design guideline. Streamlit spacing is approximated (`gap`, padding), not pixel-exact.
- **Icons:** Material Symbols (D6).
- **Accessibility target:** WCAG 2.2 AA (contrast, keyboard reachability, focus visible, no colour-only status, target size
  >= 24 x 24 px).
- **Desktop proportions:** left 22% / centre 50% / right 28% are the design intent. In Streamlit the left panel is the sidebar
  (pixel width, user-resizable) and the main area is split about 64/36 (centre/evidence).

## 3. Design priority (screens)
| Order | Screen | Content source |
|---|---|---|
| **01** | Initial workspace (no knowledge base loaded) | `FIGMA_CONTENT_REFERENCE.md` sections 1-3 |
| **02** | Knowledge base ready | section 4 |
| **03** | Answer and evidence inspection | section 5 (archived KB-003 answer with its exact excerpts) |
| **04** | Fallback and no-evidence states | section 6 |

## 4. Frames and viewports (design and testing viewports - NOT guaranteed Streamlit breakpoints)
| Frame | Size | Use |
|---|---|---|
| Primary desktop design frame | **1440 x 900** | main design |
| Additional desktop verification | **1280 x 800** | check density and wrapping |
| Tablet design frame | **768 x 1024** | evidence below the answer (toggle), sidebar collapsed |
| Mobile design frame | **390 x 844** | Streamlit's automatic vertical stacking |

## 5. Non-negotiable behaviours (preserved exactly)
- **Existing application behaviours:** mode separation (synthetic built-in / original / upload; never mixed); confirmation gate;
  load/index on request only; no duplicate indexing; stale-index protection (a mode change clears the index and answers; changed
  uploads block questions); answers shown only for the current index; safe error messages; API key never shown.
- **All mandatory safety notices verbatim** (content reference, section 7).
- **Citation mapping:** each `[n]` in an answer maps to exactly one accepted source (document title, page, file).
- **Exact excerpts:** source text is shown **unaltered** (no summarising, trimming or rewording); long excerpts wrap and scroll.
- **Session-state protections:** the existing gates (`ready`, key, confirmation, valid model) and the reset/stale logic are
  unchanged.
- **Evidence selection identity:** a selected evidence item must be identified by **both the answer (history entry) and its
  citation ID**, never by the citation number alone. Every answer starts its own numbering at `[1]`, so `[1]` alone would show
  evidence from the wrong question. A selection that no longer matches the current index must be cleared.
- **Long content:** long answers and the safety notices must stay **accessible** (reachable by scrolling or expanding, keyboard
  and screen-reader accessible). They do not all have to fit at once in a fixed viewport, but no notice may be hidden behind an
  interaction the user is unlikely to perform, and the oversight banner and the per-answer completeness notice must not be
  removable.
- **Out of scope for the redesign:** prompt, citation validator, retrieval, backend, dependencies, framework.

## 6. Open items for the Figma review
1. Citation selector style: segmented control vs pills vs small buttons.
2. Default evidence selection (proposed: first citation of the latest answer) and the empty-panel copy.
3. Where the debug evidence lives (evidence panel tab vs sidebar toggle).
4. Whether suggestions become clickable (proposed functionality; today they are plain text).
5. D7: Inter licence verification and approval of the bundled font files.
6. Metrics placement (header strip vs sidebar).

## 7. V4.3 design freeze (M3.2 complete, 2026-11-29)
**Approved visual baseline:**
- the HTML prototype `prototype/` (V4.3) and its review screenshots (local, `prototype/review/v4.3/`)
- navy/teal/slate palette; system font; `--color-control-border #64748B`
- three-column desktop; tablet/mobile drawers; fixed desktop/tablet workspace header; mobile scrolling header
- one docked composer; compact mobile cards; neutral slate citation notice; no persistent "ready" notice
- "Archived result - not live" transparency (prototype only)

**Final corrections:**
- D07: no horizontal overflow inside the knowledge base panel; the metrics heading wraps
- D08: the metric is **Questions processed** (answers + insufficient-evidence results)

**Tests:**
- `node prototype/tests/browser-test.mjs`: 193/193 real-browser checks at 1440x900, 1280x800, 768x1024 and 390x844
- `pytest`: 579 passed
- not a formal WCAG audit: no screen-reader testing; focus containment relies on `inert`; the chip fade is not contrast-scanned

**Decisions carried into M3.3 (each `app.py` change needs approval):**
1. Rename the metric "Questions answered" -> "Questions processed" (`app.py` counts `len(history)`, which includes fallbacks).
2. "Already indexed" disabled load button (today the app shows an "Already indexed" message).
3. Send disabled for empty, whitespace-only or over-limit input (today the app validates on submit).
4. **D09 - composer containment (decided 2026-11-29, verified in the M3.3.1A experiment):**
   - Requirement: the suggestions, question input, send control and 1,500-character guidance sit inside the Policy research column, aligned with the conversation, never under the Evidence inspector. Exactly one composer.
   - Streamlit: `st.chat_input` placed inside the research column's bordered container renders **inline, not docked**. Containment and accessibility take priority over bottom docking. After a long conversation the composer is reached by scrolling to the end of the column.
   - Native horizontal padding is 16 px at every size: the mobile target is met; the 24 px desktop/tablet target is not. Meeting it needs one more CSS rule (beyond the 4-rule limit) and owner approval.
5. **Approved for the demonstration MVP (product owner, 2026-12-01):**
   - Option C hybrid.
   - Inline composer in the Policy research column (D09).
   - Native 16 px padding everywhere; no 5th CSS rule.
   - Non-sticky Evidence inspector (documented limitation).
   - Vertically stacked phone citation buttons.
   - All safety notices and evidence transparency kept.
   - No further visual refinement unless a critical functional issue is found.

**Streamlit implementation constraints** (see `docs/CONCEPT_A_FEASIBILITY.md`):
- Use native components and minimal CSS; no custom JavaScript; no framework change.
- **Knowledge base panel:** the native `st.sidebar` (collapsible on narrow screens) replaces the custom left drawer.
- **Evidence inspector:**
  - a right-hand column on wide screens
  - on narrow screens, Streamlit stacks columns: evidence below the answer, or a dialog/expander; the HTML side drawer, backdrop, `inert` and exact focus return are not reproducible natively
- **Scroll regions:**
  - independent column scrolling needs fixed-height containers
  - the docked composer maps to `st.chat_input`, but per-keystroke send-button validation is not available, so validate on submit
- **Not reproducible natively:** the mobile chip-row fade, keyboard chip scrolling and 44 px sizing of every control (only partly controllable via theme/CSS).
- **Must stay verbatim:** exact answers, excerpts, notices and consent wording; the evidence identity (answer, citation) rule (section 5).
- **Out of scope:** prompt, `validate()`, retrieval, embeddings and all RAG findings (SR-001 to SR-021 stay OPEN).

