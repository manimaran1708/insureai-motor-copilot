# Streamlit feasibility report - M3.3.1 (2026-11-29)

Status: feasibility only. `app.py` is unchanged and M3.3.2 has not started. All automated results below are actual runs.

> **M3.3.1A update (same day): read section 14 first.** M3.3.1A corrected four M3.3.1 findings:
> 1. **Dialog keyboard problems were a test artefact.** With real keyboard activation, focus enters the dialog, Tab is contained, the background is blocked, and Escape and Close work.
> 2. **"Contrast passed" was wrong.** The scan skipped faded elements: `st.caption` was 3.30-3.35:1 and the "Not production" badge 1.29:1 on navy. Both are fixed in the experiment theme.
> 3. **"46 of 60 focus styles" was a measurement error.** Every interactive control shows a visible focus change; the composer's is on its wrapper.
> 4. **The per-element overflow and empty-border scans were vacuous.** The `stMain` test id does not exist in 1.67; only the page-level check was effective. The scans now use `main`.
AI-assisted analysis: this is not a human accessibility audit and not WCAG certification.

## 1. Executive summary
- **The frozen V4.3 design can be built in Streamlit with good fidelity on desktop, compact desktop and tablet**, using a
  native sidebar, two native columns, keyed containers and the native docked `st.chat_input`.
- **Mobile is the hard part.** Python cannot know the screen width, and Streamlit has no drawer component.
  - The closest equivalent is a **right-side `st.dialog`**, swapped in on small screens by one CSS rule on documented `st-key-*` classes.
  - Its keyboard behaviour was weak in automated testing and **needs manual verification**.
- **Three items are not reproducible without fragile workarounds:**
  - V4.3's fixed desktop header (only the conversation scrolls)
  - viewport-sized scroll areas
  - 44 px controls everywhere
- **The approved decisions D01, D04 and D08 work natively.** D04's per-keystroke send state is not needed: native
  `max_chars` plus submission-time validation stop invalid input from ever reaching processing.
- **Recommendation: Option C (hybrid, minimal CSS), with conditions (section 9).** Option B (tabs) is the fully native
  fallback if the dialog fails manual keyboard testing.

## 2. Environment
| Item | Version / fact |
|---|---|
| Python | 3.11.9 (project venv) |
| Streamlit | **1.67.0** (installed; `requirements.txt` allows `>=1.40,<2`) |
| Node | 24.14.0 (test driver only) |
| Browser | Microsoft Edge 158.0.4370.45, headless, driven through the Chrome DevTools Protocol |
| Experiment | `experiments/streamlit_feasibility/` on `localhost:8502`; the owner's app on 8501 was not touched |

Capabilities verified in the installed version (signatures and documentation inspected, then exercised in the browser):

| Capability | Result |
|---|---|
| `st.chat_input` | `max_chars`, `disabled`, `key`, `on_submit` |
| Pre-filling `st.chat_input` | via `st.session_state[key]` (documented; fills without submitting) |
| `st.container` | `height` in px, `"content"` or `"stretch"`; `border`; `horizontal`; `key` |
| `st-key-<key>` CSS class | added to keyed elements (documented) |
| `st.columns(border=True)` | available |
| `st.tabs` | `key` + `on_change` (stateful; switchable from code: verified) |
| `st.dialog` | `position='left' / 'center' / 'right'`, `width`, `dismissible`, `on_dismiss` |
| Other widgets | `st.badge`, `st.metric(border=True)`, `st.space`, `st.segmented_control`, `st.pills` |
| Theme | `theme.*` incl. `theme.sidebar.*`, `borderColor`, `baseRadius`, `font`, named colours (`greenColor`, ...) |
| Sidebar width | **no setting.** The sidebar has a native drag-to-resize handle (`stSidebarResizeHandle`) |

## 3. Feasibility matrix
Viewports: desktop 1440x900 (D), compact desktop 1280x800 (CD), tablet 768x1024 (T), mobile 390x844 (M).

| # | V4.3 feature | Streamlit approach | Experiment result | D / CD | T | M | Accessibility | Maint. risk | Class | Decision |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Navy header with InsureAI brand | keyed `st.container` + `st.markdown`; navy via CSS on `.st-key-brand` | works; scrolls away with the page | ok | ok | ok | white on navy 13.9:1 | low (documented class) | CSS REQUIRED | adopt (1 rule) |
| 2 | "Synthetic demo" / "Not production" tags | `st.badge` (gray / orange) | works on all sizes | ok | ok | ok | native text | none | NATIVE | adopt |
| 3 | Fixed top header (never scrolls) | none; Streamlit's own toolbar is the only fixed bar | not reproducible: the docked chat input makes Streamlit scroll to the bottom | n/a | n/a | n/a | - | - | NOT RECOMMENDED | accept a scrolling head |
| 4 | Knowledge base left panel | `st.sidebar` | open at D/CD; **collapsed at T and M on first load**; reopen control present | ok | ok | ok | native toggle (28x28 px) | none | NATIVE | adopt |
| 5 | Panel width 300 px | none (user can drag-resize) | Streamlit default width | ~ | ~ | n/a | - | - | ADAPTED | accept default |
| 6 | 3 modes, consent, documents | `st.radio`, `st.checkbox`, `st.file_uploader` | works; mode change clears answers | ok | ok | ok | native labels | none | NATIVE | adopt |
| 7 | **D01** "Already indexed" disabled | `st.button(label, disabled=...)` from signature check | verified (AppTest + browser, 4 viewports) | ok | ok | ok | disabled state exposed natively | none | NATIVE | adopt |
| 8 | Clear index and answers | `st.button(type='tertiary', icon=':material/delete:')` | works | ok | ok | ok | text label | none | NATIVE | adopt |
| 9 | Four metrics in 2x2 + Indexed pill | `st.columns(2)` x2 + `st.metric(border=True)` + `st.badge` | works; long labels truncate ("Questions pr...") at 300 px sidebar | ~ | ok | ok | full label in DOM | low | ADAPTED | adopt; consider shorter label width |
| 10 | **D08** "Questions processed" | label change only; `len(history)` | verified: answer + insufficient evidence = 2 | ok | ok | ok | - | none | NATIVE | adopt |
| 11 | Indexed document list | `st.container(border=True)` per document | works | ok | ok | ok | text | none | NATIVE | adopt |
| 12 | Centre workspace + right evidence inspector | `st.columns([3, 2], border=True)` | three-panel at D/CD/T; **stacks at M** (evidence far below) | ok | ok | stacks | reading order = DOM order | low | NATIVE | adopt for >= 641 px |
| 13 | Independent scroll regions | `st.container(height=560)` | scroll works; **px height cannot follow the window**: the page also scrolls; on M a nested scroll box inside the page | ~ | ~ | poor | scroll boxes are focusable | low | ADAPTED | keep fixed heights; tune value |
| 14 | Viewport-sized scroll regions | CSS override of container height | **tested and rejected**: no effect on D, **content overlap on M** (caught by the geometry check) | fail | - | fail | - | high | NOT RECOMMENDED | do not use |
| 15 | Docked composer, one instance | top-level `st.chat_input` | exactly 1 composer at every size; no overlap of answer or notices (box-geometry check) | ok | ok | ok | native label = placeholder | none | NATIVE | adopt |
| 16 | Composer tied to the centre panel only | `st.chat_input` inside a column | not docked when nested (inline), so docked = full main width | ~ | ~ | ok | - | - | ADAPTED | accept full-width dock |
| 17 | Suggestion chips fill composer | `st.button` + `st.session_state['composer'] = q` | verified: fills, does not submit | ok | ok | ok | buttons 40 px tall | none | NATIVE | adopt |
| 18 | Mobile single chip row with fade | horizontal container wraps instead | wraps to 2 rows; no fade | ~ | ok | wraps | - | - | ADAPTED | accept wrapping |
| 19 | **D04** validation | `max_chars=1500` + server check (empty / whitespace / prerequisites) | verified: invalid input never reaches processing; typing stops at 1,500; **a 1,600-char paste is dropped entirely, with no message** | ok | ok | ok | no live error text | none | NATIVE | adopt + add caption "max 1,500 characters" |
| 20 | Send disabled per keystroke | not available | not attempted (no JS, as instructed) | - | - | - | - | - | NOT RECOMMENDED | rely on D04 |
| 21 | Processing indicator | `st.spinner` | works (simulated) | ok | ok | ok | text | none | NATIVE | adopt |
| 22 | Question / answer cards | `st.chat_message` (user and assistant avatars as Material icons) | works; default user avatar is a red icon -> set `avatar=':material/person:'` | ok | ok | ok | - | none | NATIVE | adopt |
| 23 | Exact answer + **INR 3,500** bold | escaped Markdown, only the figure wrapped in `**` | exact text verified; bold verified | ok | ok | ok | real `<strong>` | low | NATIVE | adopt (escape everything) |
| 24 | Inline coloured `[1][2]` markers | would need HTML | not attempted | - | - | - | - | - | NOT RECOMMENDED | keep plain markers |
| 25 | Citation buttons under each answer | `st.button` per citation, key `cite_{answer}_{n}`; selected = primary + check icon | identity (answer, citation) verified, incl. older answer after newer | ok | ok | via #26 | not colour-only (icon + kind) | low | NATIVE | adopt; descriptive labels |
| 26 | Evidence drawer on small screens | `st.dialog(position='right')`, shown via CSS swap of citation rows (<= 640 px) | opens with exact excerpt; Close visible; **focus did not move into the dialog, Escape did not close it, focus returned to page top** (scripted click) | - | - | ok* | **needs manual keyboard + screen-reader check** | medium (duplicate hidden widgets) | CSS REQUIRED | adopt only after manual check; else Option B |
| 27 | Tablet side drawer (420 px) | columns stay side by side at 768 | evidence column visible next to the answer (no drawer needed) | - | ok | - | - | none | ADAPTED | adopt |
| 28 | Source cards, page, file | `st.button(width='stretch')` + `st.markdown` | works | ok | ok | ok | text | none | NATIVE | adopt |
| 29 | Exact excerpt, long content | `st.text` in a bordered container | exact text verified; wraps; scrolls inside its panel | ok | ok | ok | plain text, no HTML | none | NATIVE | adopt |
| 30 | Developer details | `st.expander` | works | ok | ok | ok | native disclosure | none | NATIVE | adopt |
| 31 | Empty / insufficient-evidence states | `st.markdown` / `st.text` / `st.caption` | verified; no stale selection | ok | ok | ok | text | none | NATIVE | adopt |
| 32 | Neutral slate citation notice | keyed container + CSS (#F1F5F9 / #CBD5E1) | works; exactly one visible copy (panel, tab or dialog) | ok | ok | ok | - | low | CSS REQUIRED | adopt (1 rule) or `st.caption` (native) |
| 33 | Mandatory notices | `st.warning` (oversight, answer), caption (per-answer), notice (#32) | each visible once; never clipped | ok | ok | ok | text | none | NATIVE | adopt |
| 34 | "Archived result - not live" | `st.badge` | works | ok | ok | ok | - | none | NATIVE | prototype/experiment only; production shows live results |
| 35 | Theme tokens | `.streamlit/config.toml` theme keys | navy/teal/slate applied; system font applied | ok | ok | ok | - | none | NATIVE | adopt in M3.3.2 config |
| 36 | 44 px touch targets | not configurable | buttons 40 px; send 32 px; sidebar toggle 28 px | - | below | below | below target | - | NOT VERIFIED (CSS possible, untested) | decide |
| 37 | Tabs alternative (Option B) | `st.tabs(key=..., on_change='rerun')` | citation switches to Evidence tab automatically; excerpt visible on M | ok | ok | ok | native tabs | none | NATIVE | fallback |
| 38 | No external requests | local frontend | **`page_icon=':material/...'` fetched an icon from fonts.gstatic.com**; emoji icon (as in `app.py`) made no external request | ok | ok | ok | - | - | NATIVE | never use Material page icons |

## 4. Experiment architecture
- `feasibility_app.py` (single file):
  - Reads the frozen fixture `prototype/js/mock-data.js` (archived KB-003 / KB-041, exact excerpts, the app's notice strings). No production imports.
  - **Simulated state:** `index` (mode, signature, docs, totals), `history`, `selected = (answer_id, citation)`.
  - **Instrumentation:** `processing_calls`, `rejected`, `ai_provider_calls=0`, shown under "Experiment controls".
- **Layout variants** via `?variant=A|B|C`.
  - Variant C's CSS is 3 rules, all on `st-key-*` classes, documented in the file:
    1. the brand bar
    2. the neutral notice
    3. the small-screen swap (`@media (max-width: 640px)`)
- **Theme:** `experiments/streamlit_feasibility/.streamlit/config.toml`, used because Streamlit starts from that folder. Usage statistics are disabled.
- **Tests:**
  - `apptest_checks.py`: 54 headless checks, run for all 3 variants
  - `browser_feasibility_test.mjs`: 236 real-browser checks plus 32 recorded observations; viewport-only screenshots

## 5. Desktop, tablet and mobile observations
- **Desktop and compact desktop:**
  - The three panels read like V4.3: sidebar, answer, evidence side by side.
  - Citation selection updates the evidence column in view.
  - The page scrolls: on load Streamlit scrolls to the docked chat input, so the brand bar and title sit above the fold.
  - The docked composer spans the full main width, not only the centre column.
- **Tablet (768):**
  - The sidebar starts collapsed (reopen with the `>>` control).
  - The columns stay side by side, so the evidence is visible right after a citation click; no drawer is needed.
  - Fixed-height panels create inner scroll areas.
- **Mobile (390):**
  - Columns stack.
  - Variant A: after a citation click, the evidence is below the conversation and **not visible**.
  - Variant B: the click switches to the Evidence tab and the evidence **is visible**.
  - Variant C: the click opens a full-width right-side dialog with the evidence **visible**.
  - Remaining issues in C:
    - nested scrolling (the 560 px conversation box inside the page)
    - an empty bordered box where the hidden evidence column was (use bordered containers inside borderless columns instead)
    - suggestion buttons wrap to two rows
- **No horizontal overflow** at any size.
- Exactly one composer. Notices are shown once and never covered. No external requests in the final run. No console errors.

## 6. Approved decision verification
| Decision | Native implementation | Verified |
|---|---|---|
| **D01** Already indexed | label + `disabled` derived from `ready` (index present and signature unchanged); duplicate-index guard kept in the click handler | AppTest x3 variants; browser at 4 viewports + variants A/B. Re-enabled by Clear, mode change (verified) and document change (same signature rule) |
| **D04** validation | `st.chat_input(max_chars=1500, disabled=not can_ask)` + server-side check: empty, whitespace-only, over limit (defence in depth), prerequisites | whitespace/empty never reach processing (counter unchanged); typing stops at 1,500; AppTest shows the server never receives more than 1,500. **Gap:** an over-limit paste is silently dropped |
| **D08** Questions processed | label only; count `len(history)`, as `app.py` (answered + insufficient evidence + no evidence; errors are not appended) | answer + insufficient evidence = 2; no "Questions answered" anywhere |

## 7. Accessibility observations (automated + visual; manual testing still required)
- Text contrast scan (>= 4.5:1, 3:1 large) **passed** on every tested screen.
- **Selected citation** = primary button + check icon (not colour only); labels are descriptive ("[2] Motor Policy Schedule, p. 2").
- **Keyboard (desktop):**
  - Tab reaches the skip link, sidebar controls, suggestions, the composer and the scrollable regions.
  - 46 of 60 focused elements showed a visible focus style. The rest are mostly focusable scroll containers.
- **Dialog (scripted open):** focus did not move into it, Escape did not close it, and focus went back to the page top. Manual keyboard and screen-reader testing is needed before relying on it.
- **Touch targets:** standard buttons are 40 px tall, the chat send button 32 px, the sidebar toggle 28 px, so all are below 44 px.
- Disabled states are exposed natively (`disabled`); there is no inline reason text, so explanations are given by captions.
- Not tested: screen readers, zoom/reflow at 200-400 %, Windows High Contrast.

## 8. Known technical limitations
1. No viewport knowledge in Python. Responsive behaviour comes only from Streamlit's own breakpoints (sidebar collapse, column stacking) and CSS media queries.
2. No fixed workspace header. Fixed px scroll heights cannot follow the window, and CSS height overrides break layouts (tested).
3. No sidebar-width setting, no chip fade, no per-keystroke send state, no inline citation styling.
4. `st.chat_input` docks only at top level (full main width). Nested inside a column it renders inline.
5. The CSS relies on `st-key-*` classes (documented, stable). Internal `data-testid`/emotion classes are **not** used.
6. A Material `page_icon` causes an external request; use an emoji (as now).

## 9. Recommended implementation approach: Option C (hybrid, minimal CSS), with conditions
| Criterion | A native 3-panel | B sidebar + tabs | **C hybrid** |
|---|---|---|---|
| V4.3 visual fidelity | high (desktop), poor mobile evidence | medium (no side-by-side) | **high desktop/tablet, good mobile** |
| Responsive usability | mobile evidence hidden below | good on all sizes | good (dialog) |
| Backend preservation | full | full | full |
| Accessibility | native | native (best) | native + dialog to verify |
| Effort | low | low | medium |
| Maintainability | best | best | good (3 documented rules) |

**Conditions for C:**
1. CSS only on `st-key-*` classes, at most 4 rules, and never overriding container heights.
2. Use bordered containers inside borderless columns, to avoid the empty mobile box.
3. Pass a **manual keyboard and screen-reader check** of the right-side dialog. If it fails, use Option B's tab switching on all sizes, or inline evidence on mobile.
4. Add a caption under the composer: "Questions are limited to 1,500 characters."

## 10. Proposed M3.3.2 file changes (each needs approval)
- `app.py`:
  - a layout restructure (sidebar knowledge base, two columns, keyed containers)
  - D01, D04 caption, D08 rename
  - citation buttons with (answer, citation) selection
  - evidence panel, dialog, safe Markdown emphasis
  - the 3 CSS rules
- `src/knowledge_base.py` (optional): a pure helper for the D01 state and for D04 validation, so both can be unit-tested. Prompt, `validate()`, retrieval and embeddings are unchanged.
- `.streamlit/config.toml`: V4.3 theme tokens (needs separate approval; `primaryColor` changes from `#137C80` to `#0F766E`).
- Tests: update `tests/test_app_m1.py` and add `tests/test_app_m3.py` (AppTest); no change to evaluation code.

## 11. Existing tests affected by future UI changes
- **`tests/test_app_m1.py` (21 tests, AppTest of `app.py`):**
  - line 89 expects the "Already indexed" message text; it becomes the button label (D01)
  - lines 101 and 156 expect source cards as expanders; they become citation buttons plus an evidence panel
  - lines 183 and 185 expect the debug expander "Retrieved evidence (debug)"; it becomes the "Developer details" expander
  - line 214 expects the answer notice as a caption; it stays a caption or the test is updated if it becomes `st.warning`
- **`evaluation/app_smoke_harness.py`:** collects text from markdown/info/warning/caption/metric and expander labels; its expectations need the new labels.
- **Unaffected:** the evaluation suites, observability parity, the 579-test core, and the V4.3 prototype suite (frozen, independent).

## 12. Proposed application regression strategy
1. Keep `pytest` (579) green, and update the M1 app tests alongside the UI change in the same approved step.
2. Add AppTest coverage for:
   - D01 / D04 / D08
   - (answer, citation) identity, incl. an older answer after a newer one
   - mode change and stale-index clearing
   - exactly one composer; notices verbatim
3. Add a browser suite for the real app based on `browser_feasibility_test.mjs`, at the 4 viewports, with a mocked provider (no live calls). Include its geometry overlap check: box intersection, not hit-testing, which missed a real overlap.
4. Keep the V4.3 prototype suite as the visual reference; never weaken it.
5. Run the live smoke test (approved call budget) only after all offline checks pass.

## 13. Decisions requiring product-owner approval
1. Choose an option: C with its conditions (recommended), or B.
2. Accept the scrolling desktop header (the fixed V4.3 header is not reproducible natively).
3. Accept Streamlit's native control sizes (40 px; send 32 px), or approve a separate experiment on a 44 px CSS rule.
4. Accept a full-width docked composer and wrapping suggestion buttons.
5. Approve the D04 helper caption for the over-limit paste behaviour.
6. Approve the theme change in `.streamlit/config.toml` (M3.3.2).
7. Plan the manual keyboard and screen-reader check of `st.dialog` (needed for C).
8. Start M3.3.2 (`app.py` changes) - not started.

All 21 semantic findings (SR-001 to SR-021) remain OPEN. No live AI calls were made.

## 14. M3.3.1A - Option C refinement and accessibility verification (2026-11-29)
Scope: experiment, report and status only. `app.py`, `src/`, the tests, the prototype and the main config are unchanged. Zero AI calls.
Results come from scripted browser runs. **No manual or screen-reader testing was done.**

### 14.1 Test results (actual)
| Suite | Result |
|---|---|
| Feasibility AppTest (`apptest_checks.py`, variants A/B/C + compact citations) | **65/65** |
| Feasibility browser (`browser_feasibility_test.mjs`: C at 4 viewports, uploads, focus audit, Option B, compact citations) | **191/191** + 44 observations; 0 skipped |
| `pytest` | 579 passed |
| Frozen V4.3 prototype suite | 193/193 |

Detection checks (to prove the checks can fail):
- With the old theme, the initial-screen contrast check failed on "Not production" at 1.29:1.
- In M3.3.1, the geometry overlap check caught the rejected CSS height override.

### 14.2 F01-F10 before and after
| Item | Before (M3.3.1) | After (M3.3.1A) |
|---|---|---|
| F01 initial viewport | brand and title scrolled out of view. Cause: **Streamlit's chat layout (`stAppScrollToBottomContainer`) auto-scrolls to the bottom whenever the page is taller than the window** (410 px measured), made worse by 560 px fixed-height containers | no fixed heights; theme `paddingTop = "1rem"`; experiment disclosure moved into the brand bar plus one line; decorative eyebrow removed. **Desktop, compact and tablet: brand, title, evidence heading and notices all in view, with no scrolling.** Mobile: the native auto-scroll (~300 px) still applies, so the top is reached by normal scrolling (labelled `*_top_scrolled` screenshot). A fixed header is not possible without fragile CSS/JS |
| F02 containers | columns with borders + nested bordered boxes | plain columns; one bordered group per answer, evidence panel, metrics and document list; empty-border scan clean at every size |
| F03 empty / ready | large empty fixed-height box | compact bordered states; 3 steps kept; ready badges "5 documents / 27 pages / 27 text chunks" plus "Simulated indexing: ... nothing was extracted or embedded" |
| F04 metrics | `st.metric` truncated "Questions pr..." | four readable lines in one bordered group ("Questions processed: 2"); no truncation (checked) |
| F05 evidence | nested 560 px scroll box | no nested scroll areas (checked); full excerpt, file, page, notice and developer details reachable; the dialog has only its own scroll body |
| F06 compact citations | - | `?cite=compact` shows `[1] (selected)` / `[2]`, 105x44 / 44x44 px. **Accessible names are only "[1]" / "[2]" (`help=` adds no name or description).** Decision: **keep descriptive labels** ("[2] Motor Policy Schedule, p. 2 (selected)") |
| F07 tablet | - | sidebar closed: answer 338 px, excerpt 246 px (workable). **Sidebar open: the content is pushed, not overlaid; answer 158 px, excerpt 126 px (not practical).** Read with the sidebar closed (the native default at 768) |
| F08 colour | captions 3.3:1; orange badge 1.29:1 on navy | experiment theme `textColor = "#0F172A"` (captions are body text at 60 % opacity); opaque `orangeBackgroundColor #FEF3C7` / `orangeTextColor #7C2D12`; `grayTextColor #475569`. Contrast scan passes on all screens (incl. brand bar and dialog). Deviation: body text is darker than the `#334155` token |
| F09 Back to answer | - | native `st.button` in the dialog (`st.rerun()` closes it). Verified: no submission or processing; history, selection, index and **draft preserved**; focus returns to citation [2] |
| F10 dialog keyboard | reported failures | see 14.4 |

### 14.3 Final CSS rules (4; documented `st-key-*` classes only; no `data-testid` styling, no JS)
| Rule | Purpose | Risk |
|---|---|---|
| R1 `.st-key-brand {background:#142E45; color:#FFF; ...}` | navy identity bar | low |
| R2 `@media (max-width:640px) {.st-key-evidence_panel, [class*="st-key-cite_"] {display:none}}` | phones: evidence through the dialog | low-medium (depends on Streamlit's column stacking at 640 px) |
| R3 `@media (min-width:641px) {[class*="st-key-mcite_"] {display:none}}` | hide the phone citation row on wider screens | low (duplicate widgets are display:none, so not in the accessibility tree) |
| R4 `[class*="st-key-cite_"] button, ... {min-height:44px; min-width:44px}` | 44 px priority targets | low (targets the native `button` element inside keyed elements) |

**Pitfall found:** an HTML tag inside the CSS (even in a comment, e.g. "`<button>`") makes the browser sanitiser drop the **whole** style block, silently. Never write tags in `st.html` CSS.

### 14.4 Dialog accessibility (scripted keyboard tests, 390x844)
| Test | Result |
|---|---|
| Open by keyboard (Enter on the focused citation) | pass |
| Initial focus moves into the dialog | pass |
| Tab x10 / Shift+Tab x5 stay inside the dialog | pass |
| Background blocked: pointer hit test | pass |
| Background hidden from assistive technology (AX name of the background citation is empty while open) | pass |
| Escape closes | pass |
| Native Close (keyboard) closes; focus returns to the originating citation | pass |
| Back to answer closes; focus returns to the citation; draft, selection, index preserved; no processing | pass |
| Focus after **Escape** | **goes to the page top ("Skip to main content")**, not the citation |
| `aria-modal` attribute | **absent** (role="dialog", labelled "Evidence inspector") |
| Native Close button size | **18x18 px** (not styleable without private selectors) |

**Gate result: conditional pass.** Every blocking interaction works; Escape focus restoration and `aria-modal` are weaknesses.
- **Option B is not better on focus:** after its automatic tab switch, focus also goes to the page top.
- **Retain Option C**, subject to the manual Narrator checklist (14.6).

### 14.5 Touch targets (measured, WxH px)
| Control | Size | Note |
|---|---|---|
| Citation buttons | 274x44 (phone 270x44) | via R4 |
| Inspector source buttons | 340x44 / 246x55 | via R4 |
| Back to answer | 142x44 | via R4 |
| Load / Already indexed | 260x44 | via R4 |
| Clear index | 173x44 | via R4 |
| Suggestions | 125x44 | via R4 |
| Consent checkbox row (whole label clickable) | 260x63 | native |
| Composer send | **32x32** | not reachable without private selectors |
| Sidebar toggle | **28x28** | not reachable without private selectors |
| Dialog Close | **18x18** | not reachable without private selectors |

Sizes below 44 px are below the project's design target. They are not, by themselves, a WCAG AA failure: WCAG 2.2 SC 2.5.8 requires 24 px or spacing; the Close button needs manual review.

### 14.6 Manual accessibility checklist for the product owner (Windows, Edge, keyboard + Narrator)
Start the experiment, open `http://localhost:8502`, and press Ctrl+Win+Enter to turn Narrator on or off.
1. Tab from the top. Every focused control shows a visible outline or border. Narrator reads each name, e.g. "Load knowledge base, button, unavailable".
2. Tick the consent with Space, then select Load with Enter. Check that Narrator announces "Already indexed" and that the button is unavailable.
3. Type a question of only spaces and press Enter. Nothing is answered, and a warning appears.
4. Paste more than 1,500 characters. Note whether you understand why nothing appears; "Questions are limited to 1,500 characters" is shown under the suggestions.
5. Submit "What is the total deductible for each own-damage claim?". Narrator reads the answer, the "Archived result - not live" badge and the warning.
6. Tab to "[2] Motor Policy Schedule, p. 2" and press Enter. On desktop, the evidence column updates and Narrator reads "(selected)".
7. Phone width (Edge DevTools device mode, 390 px): Enter on the citation opens "Evidence inspector".
   - Narrator announces a dialog.
   - Scan mode (Caps Lock+Space) cannot reach the page behind it.
   - Tab cycles inside it.
8. In the dialog, check each way of leaving it:
   - Escape closes it. Note where focus goes; the known issue is the page top.
   - Reopen, then Close: focus returns to the citation.
   - Reopen, then "Back to answer": the same, and your draft question is still in the composer.
9. Check the sidebar toggle (28 px), the Send button (32 px) and the dialog Close (18 px) by touch on a real phone, if available.
10. Record any announcement that is missing, confusing or duplicated, especially the Material icon names (e.g. "delete", "keyboard_arrow_right") that may be read aloud.

### 14.7 Remaining limitations
- No fixed header; mobile opens at the native scroll-to-bottom position.
- After the user scrolls up, Streamlit stops following new answers, so the latest notice can sit partly behind the docked composer until scrolling. It is always reachable (checked).
- The tablet sidebar pushes the content.
- A 1,600-character paste is dropped silently (guidance caption shown).
- The dialog has three weaknesses: focus after Escape, no `aria-modal`, and an 18 px Close button.
- Compact numbered citations lack descriptive accessible names.
- Body text is darker than the token, so the 60 %-opacity captions pass.
- Duplicate citation widgets (one row per breakpoint, hidden with `display:none`).
- Not a WCAG audit.

### 14.8 Recommendation
**Retain Option C**, with these changes for M3.3.2:
- the 4 CSS rules above
- the M3.3.1A theme adjustments (textColor `#0F172A`, opaque orange badge, `paddingTop`, `grayTextColor`)
- descriptive citation labels with "(selected)"
- no fixed-height containers
- the dialog with "Back to answer"

Conditions:
- the manual checklist (14.6) is completed
- the Escape focus behaviour is accepted or tracked

Use **Option B** only if Narrator shows that the dialog is unusable; it has the same focus loss after its tab switch.

## 15. D09 - composer containment (2026-11-29; experiment only)
**Change:**
- Option C now renders the suggestions, the guidance caption and the single `st.chat_input` **inside the research column**, in one bordered research panel together with the heading and the conversation.
- The Evidence inspector keeps its own column and height.
- Variant B (tabs, no evidence column) keeps the top-level docked composer.

**Native behaviour found (actual measurements):**
| Item | Result |
|---|---|
| Composer, suggestions and guidance inside the research column | yes, at all 4 viewports and after a 6-answer conversation |
| Composer under the Evidence inspector | no |
| Aligned with the workspace content (title) edge | yes (within 2 px) |
| Docked to the bottom | **no**: `st.chat_input` nested in a container renders inline (no fixed or sticky position, no `stBottom` dock) |
| Composer in view at the native position after 6 answers | no; reachable by scrolling to the end, and not covered (hit test) |
| Keyboard submission | works, incl. at the end of a long conversation; focus stays in the composer after submitting |
| Draft and selected evidence through the dialog (Escape, Close, Back to answer) | preserved; no processing |
| D04 validation | unchanged (whitespace, empty and over-limit checks all pass) |
| Horizontal padding (native bordered container) | 16 px left/right at every size: **mobile target met; 24 px desktop/tablet target not met natively** |
| Duplicate composers, unintended processing, overflow, overlap | none (overlap check now includes the composer) |

**Regression found and fixed during D09:**
- The narrower research panel truncated the phone citation label, cutting "(selected)" so the selection showed by colour only.
- Fix: the phone citation buttons stack vertically at full width and wrap.
- A new check fails on any truncated button label.

**Results:** feasibility browser **231/231** (+54 observations), AppTest 65/65, `pytest` 579, V4.3 193/193. Run against a server started by Claude on port 8503. Screenshots: `experiments/streamlit_feasibility/screenshots/d09/` (git-ignored, viewport-only), including `*_05_long_conversation`.

**Limitations / decisions:**
- **Docking:** with containment, the composer is not docked. This follows the instruction to prioritise column containment and accessibility.
- **Padding:** the 24 px desktop/tablet padding needs a 5th CSS rule, e.g. `.st-key-research_panel { padding-inline: clamp(16px, 3.2vw, 24px) }`. Not added: it exceeds the 4-rule policy, so it needs owner approval.
- **Evidence column:** it does not follow page scrolling. After a long conversation, evidence for an older citation is shown at the top of the column.

## 16. M3.3.1B - final verification and freeze (2026-12-01)
**Approved MVP design decisions (product owner):**
- Option C hybrid.
- Composer inside the Policy research column, inline (not docked).
- Native 16 px padding; no 5th CSS rule.
- Non-sticky Evidence inspector accepted as an MVP limitation.
- Vertically stacked phone citation buttons.
- All safety notices and evidence transparency kept.

**New check:** hidden responsive controls are not focusable and not duplicated for assistive technology (desktop + mobile):
- AX tree: each citation exposed exactly once
- 0 Tab stops on hidden controls
- each citation reached once per Tab cycle

**Final automated results:**

| Suite | Result |
|---|---|
| Feasibility AppTest | 65/65 |
| Feasibility browser | 237/237 (+54 observations) |
| `pytest` | 579/579 |
| V4.3 prototype | 193/193 |
| **Total** | **1,074; 0 failed; 0 skipped** |

**Manual (product owner):**
- 10/10 earlier checklist (before D09)
- **6/6 targeted post-D09 checks** (composer keyboard use and submission; validation guidance; phone citation labels and selection announcement; dialog opening; Back and Close return navigation; draft and selection preservation)

These are human results. The automated checks are not manual testing, and neither is a WCAG audit.

**Status:** feasibility frozen. M3.3.2 (real `app.py`) is a separate, time-boxed step.

