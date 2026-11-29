# Concept A - Enterprise Research Workspace: technical feasibility (Streamlit 1.67.0)

Assessment only, 2026-11-29. Nothing is implemented. The framework stays Streamlit; backend, prompt and retrieval are frozen.
Capabilities were checked against the installed library (`st.columns(spec, gap, vertical_alignment, border, width)`,
`st.container(border, height, horizontal, gap, ...)`, `st.segmented_control`, `st.pills`, `st.popover`, `st.dialog`, `st.status`,
`st.toast`, `st.badge`, `st.fragment`, and theme options incl. `fontFaces`, `baseRadius`, `borderColor`, `sidebar.*`).
**Legend:** **N** supported natively, **L** supported with limited customisation, **W** requires a workaround, **X** not
recommended within Streamlit.

## 1. Existing application (what exists today)

### 1.1 Components and responsibilities
| Component | Responsibility | Changes in a redesign? |
|---|---|---|
| `src/documents.py` | PDF text extraction, page-local chunks, optional Variant D cleaning | **no** (backend) |
| `src/retrieval.py` | `VectorIndex` (ChromaDB, MiniLM), `search(k=4)` | **no** |
| `src/rag.py` | prompt v2, `ask()`, `validate()`, `FALLBACK` | **no** (frozen) |
| `src/knowledge_base.py` | modes, manifest checks, upload validation, index signature, model resolution, safe error messages, answer state, source-card data, Markdown escaping | **no** logic change; the UI only consumes its outputs |
| `app.py` | the whole UI: header and notices, sidebar controls, metrics, chat, answer rendering, source cards, debug view | **yes** - this is the redesign surface |
| `.streamlit/config.toml` | theme (primary `#137C80`, background `#FFFFFF`, secondary `#F0F5F7`, text `#172B3A`), `maxUploadSize=10` | **yes** (theme) |

### 1.2 Current Streamlit layout structure
`set_page_config(layout='wide')`. The page runs top to bottom on every interaction:
1. title, caption, and the notice placeholder (mode-specific notice filled later in the run)
2. `st.sidebar`: mode radio (`key='mode'`), label or uploader, confirmation checkbox, Load/Index button, Clear button, status
   messages, document list, debug toggle, API key field (only if not configured), model caption
3. metrics row: `st.columns(4)`
4. `st.columns([3, 1])`: left = "Policy assistant" with state messages, `st.chat_input`, and the history rendered with
   `st.chat_message`; right = "Try asking" suggestions
5. per answer: answer or info box, completeness notice, oversight caption and latency, "Sources" heading, source-card expanders,
   optional debug expander

**Note:** `st.chat_input` is created *inside* the left column, so it renders inline at that position (not pinned to the bottom).
New answers appear below it in the history loop.

### 1.3 Interaction and session-state dependencies
- `st.session_state`: `index` (VectorIndex), `index_sig`, `index_mode`, `per_doc`, `history` (list of {question, answer, state,
  cards, retrieved, elapsed, sig}), `notice`, `titles`, `mode` (radio widget key).
- **Chain:**
  1. The mode radio, on change, makes `reset_index()` clear everything.
  2. `current_sig` is recomputed each rerun; it reads the selected files.
  3. `stale` is true when the signature differs from `index_sig`.
  4. The confirmation checkbox gates the Load button and the chat.
  5. `can_ask = ready and key and approved and model` gates `st.chat_input`.
  6. History is shown only when `entry.sig == index_sig`.
- `embedding_model()` is `@st.cache_resource` (shared across sessions). The index is per session; a browser refresh starts a new
  session, so the index is rebuilt.
- **Redesign rule:** these gates and the reset/stale logic must be preserved exactly. Only *where* widgets are placed changes.

### 1.4 AppTest dependencies (tests that will need updating if widgets move)
- `tests/test_app_m1.py` selects **by position inside the sidebar**: `at.sidebar.radio[0]`, `at.sidebar.checkbox[0]`,
  `at.sidebar.button[0]` (Load), `at.sidebar.toggle[0]` (debug); and `at.chat_input[0]`.
- It also checks texts in warning, info, caption and markdown, expander labels starting `[1] Motor ... - page`, and the exact
  safety notice wording.
- `evaluation/app_smoke_harness.py` uses `at.sidebar.checkbox[0]` and `at.sidebar.button[0]`.
- **Recommendation:** give every widget a stable `key` during the redesign, and switch the tests to key-based selection
  (`at.checkbox(key=...)`), so later layout changes do not break tests. Isolation tests (`app.py` imports only `src.rag.ask`)
  must keep passing.

### 1.5 Redesignable without backend changes
Layout, panel structure, theme and typography, notice styling, source-card presentation, document list and status display,
empty/loading/error state styling, suggestions, metrics, labels and microcopy. The wording of the safety texts is fixed.

## 2. Feasibility of Concept A (proposed)

| Feature | Rating | How in Streamlit | Notes and risks |
|---|---|---|---|
| **Left knowledge-base panel, collapsible** | **N** (as `st.sidebar`) / **X** (as a 22% column) | keep the knowledge base in `st.sidebar`: native collapse, user-resizable, `initial_sidebar_state` | a 22% *column* cannot collapse natively. The sidebar gives collapse, but its width is pixel-based (default about 300 px, user-draggable), not 22% |
| **Centre research workspace (50%)** | **N** | main area `st.columns([50, 28], gap='medium')` -> about 64% / 36% of the main area, roughly 50/28 of the full width when the sidebar is open | exact percentages relative to the whole window are not achievable |
| **Right evidence inspector (28%)** | **L** | right column with `st.container(height=..., border=True)` (independent scroll) | showing evidence for the *selected* answer needs a selector (below) |
| **Click a citation to inspect its source** | **W** | inline `[n]` text cannot be clickable. Use `st.segmented_control` / `st.pills` / small buttons "[1] [2] [3]" under each answer -> `session_state.selected` -> the right panel renders that card | each click reruns the script; wrap the inspector in `st.fragment` to limit reruns |
| **Collapse or hide the right panel** | **W** | a `st.toggle("Show evidence panel")` switches between a 2-column and a 1-column layout | not an animated slide-out; a layout switch on rerun |
| **Document status indicators** | **N** / **L** | `st.badge`, `st.status`, `st.metric`, icons via `:material/...:` | per-document "indexed / pages / chunks" exists; colour badges use the theme palette |
| **Source cards + expandable excerpts** | **N** | `st.container(border=True)` + `st.expander` / `st.popover`; exact excerpt via `st.text` | keep the excerpt unaltered and escaped |
| **Question input in the centre panel** | **L** | `st.chat_input` inside the centre column renders inline; a bottom-pinned position is only available at main-page level | an inline input with history above or below needs ordering care; a sticky input inside a column is not native |
| **Loading, empty, error, fallback states** | **N** | `st.spinner`, `st.status`, `st.info` / `st.warning` / `st.error`, `st.toast`, containers | custom illustrations only as static images |
| **Desktop (>= 1280 px)** | **N** | sidebar + two columns | |
| **Tablet (768-1279 px)** | **L** | columns stay side by side until the narrow-screen threshold; the sidebar auto-collapses on small screens | three-panel reading width becomes tight; recommend a default "evidence below answer" option on tablet (user toggle) |
| **Mobile (< 768 px)** | **L** | Streamlit stacks columns vertically automatically; the sidebar becomes a menu | no custom breakpoints; acceptable as "read-only friendly", not optimised |
| **Custom breakpoints / pixel-exact layouts / drag-resizable panels** | **X** | - | would need custom CSS or JS components; fragile across Streamlit upgrades |
| **Theme colours (navy, teal, slate background, white surface)** | **L** | `config.toml`: `primaryColor=#0F766E`, `textColor=#142E45`, `backgroundColor=#F1F5F9`, `secondaryBackgroundColor`, `sidebar.backgroundColor=#FFFFFF`, `borderColor`, `baseRadius` | white cards on a slate page rely on bordered containers; exact card fills may need limited CSS |
| **Typography: Inter** | **L** | `theme.fontFaces` + `theme.font`: bundle Inter font files under `static/` (no new Python dependency; licence OFL) or a hosted font URL (an external request; privacy) | bundling preferred |
| **8-point spacing system** | **W** | `gap=` (small/medium/large), container padding, theme `paddingTop/Bottom` | fine-grained spacing needs custom CSS; treat 8 pt as a design guideline, not pixel-exact |
| **Lucide icons** | **W** | not built in; Streamlit ships Material Symbols (`:material/description:`). Lucide needs inline SVG via `st.html` / `st.markdown` | recommendation: Material Symbols in the MVP for consistency and accessibility, Lucide-style chosen to match |
| **WCAG 2.2 AA** | **L** | native widgets have labels and keyboard support; we control contrast (computed: navy `#142E45` 13.94:1 on white and 12.72:1 on `#F1F5F9`; teal `#0F766E` 5.47:1 on white and 5.00:1 on `#F1F5F9`; white text on teal 5.47:1 - all pass AA (>= 4.5:1) for normal text; teal on `#F1F5F9` has little margin, so avoid lighter teal tints for text), focus order = script order | custom HTML would need its own ARIA; target size and focus-visible need a manual audit |
| **Session-state preservation** | **N** | `st.session_state` survives reruns; a selected-citation state is simple to add | a browser refresh starts a new session (index rebuilt in about 4 s); no persistence across sessions (by design) |

**Overall:** Concept A is **feasible in Streamlit with adaptations.**
- **Adaptation 1:** the knowledge-base panel should be the native **sidebar**, not a 22% column.
- **Adaptation 2:** citation-to-evidence linking uses **buttons or a segmented control**, not clickable inline text.
- **Adaptation 3:** the right panel collapses through a **toggle**.
- **Adaptation 4:** responsiveness follows Streamlit's automatic stacking, with no custom breakpoints.
- **Adaptation 5:** icons should be **Material Symbols** unless the owner accepts inline-SVG Lucide.

Every item above can be done **without backend changes and without new Python dependencies**. Inter font files would be a new
static asset (owner approval).
