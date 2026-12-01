# M3.3.1 / M3.3.1A Streamlit feasibility experiment (simulated data)

A small, separate Streamlit page that tests whether the frozen V4.3 design can be built with the **installed
Streamlit 1.67.0**. It is **not** the production app:
- It does not import `app.py` or `src/`, and does not read `.env`.
- There is no AI provider client. It builds no embedding model or vector index, and writes nothing.
- Answers and excerpts are the archived KB-003 / KB-041 results, read from the frozen prototype fixture `prototype/js/mock-data.js`.
- The page shows the label "Technical feasibility experiment — simulated data".

## Files
| File | Purpose |
|---|---|
| `feasibility_app.py` | the experiment. Option C (default) plus comparison variants via `?variant=` and `?cite=compact` |
| `.streamlit/config.toml` | the experiment's own theme (V4.3 tokens + accessibility adjustments); used only because Streamlit is started **from this folder**. The project config is untouched. Usage statistics are disabled |
| `apptest_checks.py` | headless logic checks (Streamlit AppTest) - not named `test_*.py`, so the main pytest suite is unchanged |
| `browser_feasibility_test.mjs` | real-browser checks + observations + viewport-only screenshots (no npm packages) |
| `.gitignore` | keeps `screenshots/` out of Git |

## Run
```powershell
# 1) start the experiment (from this folder, on a free port; 8501 is the owner's app)
cd experiments\streamlit_feasibility
..\..\.venv\Scripts\python.exe -m streamlit run feasibility_app.py --server.port 8502 --server.address localhost
# open http://localhost:8502/            (Option C)
#      http://localhost:8502/?variant=B  (native tabs fallback)   ?cite=compact  (numbered citation buttons)

# 2) in another terminal, from the repository root
.\.venv\Scripts\python.exe experiments\streamlit_feasibility\apptest_checks.py      # result: 65/65
node experiments/streamlit_feasibility/browser_feasibility_test.mjs                   # M3.3.1B result: 237/237 (+54 observations)
```
- Browser test settings:
  - `APP_URL` (default `http://localhost:8502`), `BROWSER_PATH`, `CDP_PORT` (default 9341)
  - `SCREENSHOT_DIR` (default `screenshots/d09/`; the M3.3.1A set is in `screenshots/refined/`)
  - `ONLY=desktop|compact|tablet|mobile|focus` for a quick partial run; the full run is the reference
- Required screenshots are taken at the page's **native** scroll position. Extra views are named `*_scrolled`.
- Theme edits are hot-reloaded by Streamlit (no restart needed).
- Stop the experiment with Ctrl+C in its terminal.

## CSS rules (Option C) - 4 rules, documented `st-key-*` classes only
1. `.st-key-brand`: navy brand bar.
2. `@media (max-width: 640px)`: hide the stacked evidence panel and the desktop citation row.
3. `@media (min-width: 641px)`: hide the small-screen citation row (which opens `st.dialog(position="right")`).
4. 44 px minimum size for the buttons inside the keyed citation, source, Back, Load, Clear and suggestion elements.

**Never write an HTML tag (even inside a CSS comment) in the `st.html` style block.** The browser's sanitiser then drops the whole block silently.

**D09:** in Option C the composer (suggestions, guidance, `st.chat_input`) is inside the research column. It renders inline, not docked.

Findings: `docs/STREAMLIT_FEASIBILITY_REPORT.md` (section 14 = M3.3.1A, section 15 = D09).
