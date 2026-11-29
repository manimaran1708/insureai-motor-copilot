# Figma design requirements - Concept A, Enterprise Research Workspace (for the product owner)

Status: requirements for the owner-led Figma process. **The visual concept is approved; detailed specifications are provisional
until the Figma review.** No high-fidelity design or implementation by engineering before the owner approves the design.
- **Technical frame:** `docs/CONCEPT_A_FEASIBILITY.md`. Design for what Streamlit can render. Items marked *(adapted)* follow
  that assessment.
- **Approved direction:** light theme; Primary Navy `#142E45`, Accent Teal `#0F766E`, Background `#F1F5F9`, Surface `#FFFFFF`;
  Inter; 8-point spacing as a guideline; icons Lucide-style (Material Symbols as the implementation equivalent, *(adapted)*);
  WCAG 2.2 AA.

## 1. Screen inventory
| # | Screen / state | Purpose |
|---|---|---|
| S1 | **Workspace - empty** (no knowledge base loaded) | first visit; guides the user to load documents |
| S2 | **Workspace - indexing** | loading progress |
| S3 | **Workspace - ready, no questions yet** | suggestions, document summary |
| S4 | **Workspace - conversation with an answer and evidence** | main research view (three panels) |
| S5 | **Workspace - fallback / no-evidence answer** | the assistant declined; no sources |
| S6 | **Workspace - error state** | timeout, rate limit, model unavailable, rejected key, connection, format, unexpected |
| S7 | **Upload mode** (own documents) | uploader, validation errors, upload-specific notice |
| S8 | **Mode switched / stale index** | the selection changed; the previous answers were cleared, or a re-index is needed |
| S9 | **Missing API key / invalid model configuration** | setup states; chat disabled |
| S10 | **Tablet layout** of S4 | evidence below the answer (toggle) |
| S11 | **Mobile layout** of S4 | stacked panels |

## 2. Component inventory
| Component | Variants / states | Notes |
|---|---|---|
| App header | title, "MVP (not production)" tag | must not imply production readiness |
| **Oversight notice banner** | synthetic / upload wording | always visible (section 4) |
| Knowledge-base panel *(sidebar, adapted)* | collapsed / expanded | mode selector, data label, uploader (upload mode), confirmation, Load/Index (primary), Clear (secondary), status line, document list |
| Mode selector | 3 options | built-in (5 documents) / original (1) / upload |
| Document list item | indexed, with title + pages (+ chunks) | status badge |
| Status message | ready / already indexed / selection changed / error | |
| Metrics strip | Documents, Pages, Text chunks, Questions answered | |
| Suggestions list | per mode | the questions are examples, not buttons today (making them clickable is a proposal) |
| Chat message - user | | plain text |
| **Answer card - answered** | text + completeness notice + oversight caption + latency + citation selector | answer text rendered as plain/escaped text |
| **Answer card - fallback** | neutral info style | fixed fallback sentence; no sources |
| **Answer card - no evidence** | neutral info style | |
| Error message | one line, safe text | never raw provider text |
| **Citation selector** *(adapted)* | [1] [2] [3] segmented control or pills | selects the source shown in the evidence panel |
| **Evidence panel** | empty ("Select a citation") / showing a source card / collapsed *(toggle)* | independent scroll |
| **Source card** | collapsed: `[n] Document title - page p`; expanded: file name + exact excerpt | heading "Sources - Citation validation checks source references, not factual accuracy or completeness." |
| Debug evidence | off by default (toggle) | for analysts; can live in the evidence panel |
| Question input | enabled / disabled (with a reason) | 1,500-character limit; placeholder "Ask a policy question" |
| Spinner / progress | indexing; answering | |

## 3. User journeys (to design end to end)
1. **Load the demo knowledge base:** S1 -> choose built-in -> confirm -> Load -> S2 -> S3 (5 documents, 27 pages).
2. **Ask and inspect evidence:** S3 -> question -> spinner -> S4 -> select citation [1] -> the evidence panel shows the card ->
   expand the excerpt -> compare.
3. **Unsupported question:** -> S5 (fallback), with no evidence shown.
4. **Error and recovery:** -> S6 -> retry later (no automatic retry).
5. **Switch documents:** S4 -> change mode -> S8 (cleared) -> load the new mode.
6. **Own documents:** S7 -> upload 1-5 PDFs -> validation feedback -> confirm -> index -> ask.
7. **Setup problems:** S9 (missing key / bad model) -> clear guidance; chat disabled.

## 4. Required safety notices (exact wording; must be visible and legible)
- **Synthetic modes (banner):** "AI-assisted policy research using synthetic documents. Final claim decisions require authorized
  human review."
- **Upload mode (banner):** "AI-assisted document research. Upload only documents you are authorized to share. Questions and
  retrieved excerpts are sent to the configured AI provider. Final claim decisions require authorized human review."
- **Under every generated answer:** "AI-generated answers may omit relevant exclusions, conditions or limits. Review the cited
  excerpts and full policy wording before relying on an answer."
- **Sources heading:** "Citation validation checks source references, not factual accuracy or completeness."
- **Per answer caption:** "AI-assisted research, not a claim decision."
- **Built-in data label:** "Synthetic demonstration data - fictional policy MTR-DEMO-001. Not a real insurance contract."
- **Prohibited:** approve, deny, pay or submit-claim controls; "verified", "guaranteed" or "approved" language; hiding citations.

## 5. Evidence inspection behaviour
- **Citation mapping:** each answer exposes its accepted citations `[n]`. Selecting one shows that source card in the evidence
  panel (document title, page, file, **unaltered** excerpt).
- **Default selection:** the first citation of the most recent answer.
- **No sources:** fallback, no-evidence and error states show "No sources for this answer".
- **Excerpt display:** wraps, with no horizontal scroll; long excerpts scroll inside the panel.
- **Panel modes:** a toggle collapses the evidence panel; on tablet and mobile, evidence appears below the answer.
- **Known display issue:** duplicated markers (SR-011). Do not design around it by hiding markers.

## 6. Responsive breakpoints (Streamlit-realistic)
| Range | Layout |
|---|---|
| **Desktop >= 1280 px** | sidebar (about 300 px, collapsible) + centre (about 64% of the main area) + evidence (about 36%) |
| **Small desktop / tablet 768-1279 px** | sidebar collapsed by default; centre + evidence side by side if space allows, otherwise evidence below the answer (toggle) |
| **Mobile < 768 px** | Streamlit stacks everything vertically; the sidebar becomes a menu; the evidence card sits under each answer |

Exact pixel breakpoints, drag-resizable panels and animated slide-outs are **not available** (see the feasibility document).

## 7. Functional acceptance criteria (for design sign-off and later implementation)
1. Every screen in section 1 is designed, including the empty, loading, error, fallback, stale and setup states.
2. All safety notices in section 4 appear verbatim, meet AA contrast, and are visible without scrolling at 1280 x 800 when an
   answer is shown.
3. Every citation `[n]` maps to one source card with document, page and the unaltered excerpt. Evidence shown always belongs to
   the current knowledge base.
4. Mode separation is visible (synthetic vs uploaded data). Switching modes clearly communicates the reset.
5. The question input shows *why* it is disabled (no knowledge base, stale, missing key, invalid model, confirmation missing).
6. Errors are one-line, specific and safe; no raw provider text, keys or account identifiers.
7. Accessibility: WCAG 2.2 AA contrast (including teal and navy on `#F1F5F9` and `#FFFFFF`), keyboard reachability,
   focus-visible, no colour-only status, target size >= 24 x 24 px.
8. Feasible in Streamlit 1.67 per `docs/CONCEPT_A_FEASIBILITY.md`; no new framework; no backend, prompt or retrieval change; any
   new static asset (e.g. Inter font files) listed for approval.
9. Every existing function keeps working (`docs/UX_DESIGN_HANDOVER.md` section 11). AppTests are updated with stable widget keys.

## 8. Existing vs proposed (to avoid over-promising in the demo)
- **Existing today:**
  - mode separation, stale protection, metrics, chat, answer states
  - source cards in expanders, the debug toggle, safe errors, all safety notices
- **Proposed in Concept A:**
  - the three-panel layout and the evidence panel with a citation selector
  - the collapsible evidence panel, status badges, clickable suggestions, theme, typography and icons
