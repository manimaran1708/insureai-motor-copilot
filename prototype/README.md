# InsureAI Motor Copilot - Concept A UI prototype (M3.2)

A **standalone, simulated** HTML/CSS/JavaScript prototype of the approved *Concept A - Enterprise AI Research Workspace*, for
product-owner visual review. **It is not the application and does not replace the Streamlit app.**

## How to open it
**Option A** - double-click `prototype/index.html`. It opens in your browser from the file system and needs no server.

**Option B** - serve it locally (from the project folder, in PowerShell). Press `Ctrl+C` to stop:
```
.\.venv\Scripts\python.exe -m http.server 8765 --bind 127.0.0.1 --directory prototype
```
Then open http://127.0.0.1:8765/

## What is real and what is simulated
- **Simulated:** everything you click. No documents or questions are transmitted, no AI model is called, and there are no
  network requests (no CDNs, no web fonts).
- **Real (copied by a script, not retyped):** all UI wording, safety notices, mode labels and error messages come from `app.py`
  and `src/knowledge_base.py`. Document titles, page and chunk counts come from the synthetic knowledge base. The two answers
  are **archived development results** (KB-003 deductible answer; KB-041 annual premium -> the app's fallback). Their excerpts
  are exact chunk text verified by fingerprint. See `js/mock-data.js` (generated; do not edit by hand).
- **Only two questions return an answer** (the archived ones). Any other question shows an "outside the demonstration
  scenarios" message, with no invented answer.

## The four screens
| Screen | How to reach it |
|---|---|
| **01 - Initial workspace** | open the page, or **Reset** (top right of the workspace) |
| **02 - Knowledge base ready** | built-in mode -> tick the confirmation -> **Load knowledge base** (5 documents, 27 pages, 27 chunks) |
| **03 - Answer and evidence** | select **Total deductible** (chip or card) -> **Ask** -> use **[1] / [2]** under the answer or in the inspector |
| **04 - Fallback** | ask *"What is the annual premium for MTR-DEMO-001?"* -> the app's fallback text; no sources |

**Status: V4.3 - design frozen (M3.2 complete).** Browser regression tests: `tests/` (`node prototype/tests/browser-test.mjs`,
193/193 checks). The knowledge-base metric is **Questions processed**: archived answers plus insufficient-evidence results.

**V4.2 behaviour:** while the index is valid, the load button reads "Already indexed" and is disabled (clear the index,
switch mode or change uploads to load again). Send is enabled only for a non-empty question of at most 1,500 characters.
Review screenshots: `review/v4.3/` (local only, git-ignored).

**Prototype controls** (bottom of the Knowledge base panel, clearly labelled "prototype only"): simulate a missing API key, an invalid model setting, or an
error on the next answer (timeout, rate limit, model unavailable, rejected key, connection, format, unexpected).

## Design notes
- **Tokens:** `css/tokens.css` (colours, type scale, 4/8-pt spacing, radii). Layout and components: `css/styles.css`.
- **Font:** system font stack. Inter is not bundled (pending licence check and approval).
- **Icons:** inline SVG (decorative; every control has a text label). The Streamlit build will use Material Symbols (approved).
- **Layout (V4.1):** a full-height app shell. The page itself never scrolls; each column scrolls on its own, and the question
  composer is docked at the bottom of the workspace (exactly one composer, one evidence footer).
- **Responsive:**
  - **desktop (>= 1101 px):** three columns (narrower side columns at <= 1360 px)
  - **tablet and mobile (<= 1100 px):** a toolbar with **Knowledge base** and **Evidence** buttons; both panels open as drawers
    over a dimmed backdrop (Close button, Escape or backdrop tap closes; focus returns to where you were). Selecting a
    citation opens the evidence drawer. The question draft, conversation, index and selected citation are kept.
  - **mobile (<= 640 px):** full-width drawers; suggestion chips scroll sideways in one row
- **Evidence selection** is always keyed by (answer, citation number), so `[1]` of one answer never shows another answer's source.

## Not in scope / limitations
- This prototype does not prove that Streamlit can match every visual detail; see `docs/CONCEPT_A_FEASIBILITY.md`.
- The upload mode lists file names only and cannot answer questions.
- Accessibility has been checked as described in `PROJECT_STATUS.md` (section M3.2); it is not a formal WCAG audit.
