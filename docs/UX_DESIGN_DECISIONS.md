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
