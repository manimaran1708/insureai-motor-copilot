# Prototype browser regression tests

`browser-test.mjs` checks the standalone HTML prototype (`prototype/index.html`) in a **real browser**. It does not use
the RAG backend, makes **no AI calls** and needs **no npm packages**.

## Prerequisites
- **Node.js 22 or newer** (uses the built-in `fetch` and `WebSocket`). Check with `node --version`.
- **Microsoft Edge or Google Chrome** (any recent Chromium-based browser). The script looks in the usual install
  locations on Windows, macOS and Linux. If yours is elsewhere, set `BROWSER_PATH`.
- Nothing else: no `npm install`, no server. The page is opened from the file system.

## Run (from the repository root)
```powershell
node prototype/tests/browser-test.mjs
```
Optional settings (environment variables):

| Variable | Meaning | Default |
|---|---|---|
| `BROWSER_PATH` | path to `msedge` / `chrome` | first one found |
| `CDP_PORT` | DevTools port used to drive the browser | `9333` |
| `SCREENSHOT_DIR` | all screenshots from the run, plus `results.json` | `prototype/review/runs/latest` |
| `REVIEW_DIR` | the 11 named review screenshots | `prototype/review/v4.3` |

Example: `$env:BROWSER_PATH = "C:\Path\To\chrome.exe"; node prototype/tests/browser-test.mjs`

## What it does
1. Starts the browser headless with a **throwaway profile** (deleted afterwards), and connects through the Chrome DevTools Protocol.
2. Runs the functional flow at 1440x900:
   - consent gate; load and "Already indexed"; clear; mode switch; stale uploads
   - send-button rules: empty, whitespace-only, over 1,500 characters; Enter and click
   - the exact archived KB-003 answer and excerpts; citation switching; developer details
   - KB-041 insufficient evidence; unsupported question; simulated errors; reset
3. Checks accessibility:
   - accessible names, landmarks, keyboard order, reduced motion
   - text contrast (at least 4.5:1, or 3:1 for large text) and control borders (at least 3:1)
   - 44 px touch targets at touch widths; drawer focus containment
4. Runs every screen at **1440x900, 1280x800, 768x1024 and 390x844**:
   - page and **per-panel** horizontal overflow; metrics fit (D07); "Questions processed" label and count (D08)
   - exactly one composer and one evidence footer; notices shown once
   - docked composer; drawers (Close, Back to answer, Escape, backdrop) and focus return
   - draft and citation preservation; chip row behaviour on mobile
5. Fails if **any network request leaves the machine** or any **console error** occurs.

Screenshots are **viewport-only** (`captureBeyondViewport: false`), never stitched full-page images. The folder
`prototype/review/` is git-ignored, so screenshots stay local.

## Expected output
One `PASS` or `FAIL` line per check, then a summary. For the V4.3 freeze:
```
193/193 checks passed
```
The exit code is `0` when everything passes and `1` otherwise. A failed check is never skipped: it prints
`FAIL <name> -- <details>`. `results.json` in `SCREENSHOT_DIR` lists every check.

A whole run takes about 2-3 minutes. If the port is busy, set `CDP_PORT` to another free port.
