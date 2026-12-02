// InsureAI Motor Copilot - browser smoke test for the real app (no AI calls: the only submitted question is whitespace,
// which the app rejects before retrieval). No npm packages: Node 22+ fetch/WebSocket + Edge/Chrome via DevTools Protocol.
//
// 1) start the app:   .\.venv\Scripts\python.exe -m streamlit run app.py --server.port 8765 --server.address localhost --server.headless true
//    public demo mode: $env:PUBLIC_DEMO = "true"; (same command)            - the test detects the mode itself
// 2) run:             node tests/browser/app_smoke.mjs
// Env: APP_URL (default http://localhost:8765), BROWSER_PATH, CDP_PORT (default 9351), SCREENSHOT_DIR (default tests/browser/output)
import { spawn } from 'node:child_process';
import { mkdtempSync, writeFileSync, rmSync, mkdirSync, existsSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const APP = process.env.APP_URL || 'http://localhost:8765';
const out = resolve(process.env.SCREENSHOT_DIR || join(here, 'output')); mkdirSync(out, { recursive: true });
const BROWSER = [process.env.BROWSER_PATH, 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe', 'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe',
  'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome', '/usr/bin/chromium']
  .filter(Boolean).find((p) => existsSync(p));
if (!BROWSER) { console.error('No Edge/Chrome found; set BROWSER_PATH'); process.exit(2); }
const PORT = Number(process.env.CDP_PORT || 9351), profile = mkdtempSync(join(tmpdir(), 'insureai-smoke-'));
const br = spawn(BROWSER, ['--headless=new', `--remote-debugging-port=${PORT}`, `--user-data-dir=${profile}`, '--no-first-run', '--no-default-browser-check',
  '--disable-extensions', '--disable-background-networking', '--disable-component-update', '--disable-sync', 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let ws, seq = 0; const pend = new Map(); const reqs = [], errs = [], res = [];
const send = (m, p = {}) => new Promise((ok) => { const id = ++seq; pend.set(id, ok); ws.send(JSON.stringify({ id, method: m, params: p })); });
const H = `const $ = (s, r = document) => r.querySelector(s); const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const vis = (e) => { if (!e) return false; const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== 'hidden'; };
  const sbBtn = (t) => $$('[data-testid="stSidebar"] button').find((b) => b.innerText.includes(t)); const ta = () => $('[data-testid="stChatInputTextArea"]');
  const metric = (l) => { const m = $$('[data-testid="stMetric"]').find((x) => x.innerText.includes(l)); return m ? m.querySelector('[data-testid="stMetricValue"]').innerText.trim() : null; };
  const txt = () => document.body.innerText;`;
const D = async (e) => { const r = await send('Runtime.evaluate', { expression: `(() => { ${H} ${e} })()`, returnByValue: true, awaitPromise: true }); if (r.exceptionDetails) throw new Error(e.slice(0, 60) + JSON.stringify(r.exceptionDetails.exception?.description)); return r.result.value; };
const wait = async (e, ms = 60000) => { const t = Date.now(); while (Date.now() - t < ms) { try { if (await D(`return !!(${e});`)) return true; } catch {} await sleep(250); } return false; };
const check = (n, ok, d = '') => { res.push(ok); console.log((ok ? 'PASS ' : 'FAIL ') + n + (d ? '  -- ' + d : '')); };
const click = async (e) => { const c = await D(`const x = ${e}; x.scrollIntoView({block:'center'}); const r = x.getBoundingClientRect(); return [r.left + r.width/2, r.top + r.height/2];`); for (const type of ['mousePressed', 'mouseReleased']) await send('Input.dispatchMouseEvent', { type, x: c[0], y: c[1], button: 'left', clickCount: 1 }); await sleep(250); };
const key = async (k, code, vk, text) => { await send('Input.dispatchKeyEvent', { type: 'keyDown', key: k, code, windowsVirtualKeyCode: vk, ...(text ? { text } : {}) }); await send('Input.dispatchKeyEvent', { type: 'keyUp', key: k, code, windowsVirtualKeyCode: vk }); };
const shot = async (n) => { const r = await send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false }); writeFileSync(join(out, n + '.png'), Buffer.from(r.data, 'base64')); };
const sidebar = async (open) => { await D(`const b = ${open ? `$('[data-testid="stExpandSidebarButton"]')` : `$('[data-testid="stSidebarCollapseButton"] button')`}; if (b) b.click();`); await sleep(700); };
const noOverflow = () => D(`return document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1 && !$$('main *').some((x) => vis(x) && x.getBoundingClientRect().right > innerWidth + 1);`);
try {
  let u; for (let i = 0; i < 50 && !u; i++) { try { u = (await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json()).find((t) => t.type === 'page')?.webSocketDebuggerUrl; } catch {} await sleep(200); }
  ws = new WebSocket(u); await new Promise((r) => ws.addEventListener('open', r));
  ws.addEventListener('message', (m) => { const x = JSON.parse(m.data); if (x.id && pend.has(x.id)) { pend.get(x.id)(x.result); pend.delete(x.id); }
    else if (x.method === 'Network.requestWillBeSent') reqs.push(x.params.request.url); else if (x.method === 'Runtime.exceptionThrown') errs.push(x.params.exceptionDetails.text);
    else if (x.method === 'Runtime.consoleAPICalled' && x.params.type === 'error') errs.push(JSON.stringify(x.params.args).slice(0, 160)); });
  await send('Network.enable'); await send('Runtime.enable'); await send('Page.enable');
  let mode = '';
  for (const [w, h, label] of [[1440, 900, 'desktop'], [390, 844, 'mobile']]) {
    const narrow = w < 1000;
    await send('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile: narrow });
    await send('Storage.clearDataForOrigin', { origin: APP, storageTypes: 'all' });
    await send('Page.navigate', { url: APP }); check(`${label}: app loads`, await wait(`ta() && metric('Questions processed') !== null`)); await sleep(1500);
    const pub = await D(`return txt().includes('Public demo');`); mode = pub ? 'public' : 'local';
    check(`${label}: navy brand bar with tags, title and description`, await D(`const b = $('.st-key-brand'); return !!b && getComputedStyle(b).backgroundColor === 'rgb(20, 46, 69)' && b.innerText.includes('InsureAI') && b.innerText.includes('Synthetic demo') && b.innerText.includes('Not production') && txt().includes('AI-assisted motor policy research') && txt().includes('Answers come only from retrieved policy excerpts');`));
    check(`${label}: safety notice, D08 label, D04 guidance, evidence inspector`, await D(`const t = txt(); return t.includes('Final claim decisions require authorized human review') && t.includes('Questions processed') && t.includes('Questions are limited to 1,500 characters.') && t.includes('Evidence inspector') && t.includes('Citation validation checks source references');`));
    const srcLink = `const a = $$('a').find((x) => x.innerText.includes('Source code on GitHub')); return !!a && vis(a) && a.href === 'https://github.com/manimaran1708/insureai-motor-copilot' && a.target === '_blank';`;
    check(`${label}: visible "Source code on GitHub" link to the public repository (AGPL source offer)`, await D(srcLink));
    check(`${label}: AGPL legal notice next to the source link (copyright, licence, no warranty)`, await D(`return txt().includes('Copyright (C) 2026 Manimaran') && txt().includes('GNU AGPL-3.0') && txt().includes('WITHOUT ANY WARRANTY');`));
    check(`${label}: developer toolbar hidden (no Deploy button)`, await D(`return !$$('button').some((b) => /^deploy$/i.test(b.innerText.trim()));`));
    if (label === 'desktop') await shot(`${mode}-desktop-1440x900_01_initial`);
    if (narrow) await sidebar(true);
    const radio = await D(`return $$('[data-testid="stSidebar"] [data-testid="stRadio"] label').map((l) => l.innerText.trim());`);
    if (pub) {
      check(`${label}: public demo - no custom upload mode, no API key field, limit caption`, !radio.some((r) => /upload/i.test(r)) && await D(`return !$$('[data-testid="stSidebar"] input[type="password"]').length && txt().includes('Custom PDF upload is disabled in this public demo') && /live questions left in this session/.test(txt());`), radio.join(' | '));
    } else {
      check(`${label}: local mode - custom upload mode available`, radio.some((r) => /upload my own pdfs/i.test(r)), radio.join(' | '));
    }
    check(`${label}: Load disabled before consent`, await D(`return sbBtn('Load knowledge base').disabled;`));
    await click(`$$('[data-testid="stSidebar"] [data-testid="stCheckbox"] label')[0]`);
    await wait(`!sbBtn('Load knowledge base').disabled`, 10000); await D(`sbBtn('Load knowledge base').click();`);
    check(`${label}: indexing -> "Already indexed" disabled, metrics 5/27/27/0`, await wait(`sbBtn('Already indexed') && sbBtn('Already indexed').disabled && metric('Documents') === '5' && metric('Pages') === '27' && metric('Text chunks') === '27' && metric('Questions processed') === '0'`, 180000));
    if (narrow) await sidebar(false);
    await sleep(900);
    if (label === 'desktop') await shot(`${mode}-desktop-1440x900_02_ready`); else await shot(`${mode}-mobile-390x844_02_ready`);
    if (!(await D(`return ta().disabled;`))) {
      await D(`ta().focus();`); await send('Input.insertText', { text: '   ' }); await key('Enter', 'Enter', 13, '\r');
      check(`${label}: whitespace question rejected before retrieval`, await wait(`txt().includes('Please enter a question.')`, 10000) && (await D(`return metric('Questions processed') === '0';`)));
    }
    check(`${label}: one composer inside the research column`, await D(`const c = $('[data-testid="stChatInput"]').getBoundingClientRect(); const cols = $$('[data-testid="stColumn"]').filter(vis);
      const r = cols.find((x) => x.innerText.includes('Policy research')).getBoundingClientRect(); return $$('[data-testid="stChatInputTextArea"]').length === 1 && c.left >= r.left - 1 && c.right <= r.right + 1;`));
    check(`${label}: no horizontal overflow`, await noOverflow());
    // archived examples (zero AI calls): label, exact archived answer, sources
    await click(`$$('[data-testid="stButtonGroup"] button, [role="radiogroup"] button, button').find((b) => b.innerText.trim() === 'Archived examples')`);
    check(`${label}: archived examples labelled and shown`, await wait(`txt().includes('Archived development result \u2014 not generated live.') && txt().includes('INR') && txt().includes('No accepted source references')`, 15000));
    check(`${label}: source link still visible in the archived view`, await D(srcLink));
    check(`${label}: archived view leaves the live counter unchanged`, await D(`return metric('Questions processed') === '0';`));
    if (label === 'desktop') {
      await click(`$$('[data-testid="stExpander"] summary').find((s) => s.innerText.includes('[1] Motor Policy Wording'))`); await sleep(500);
      await D(`$$('[data-testid="stChatMessage"]')[0].scrollIntoView({ block: 'start' });`); await sleep(400);
      await shot(`${mode}-desktop-1440x900_03_archived_example_with_evidence`);
    }
    check(`${label}: no horizontal overflow (archived view)`, await noOverflow());
  }
  const ext = [...new Set(reqs.filter((x) => !/^(https?|wss?):\/\/(localhost|127\.0\.0\.1)(:\d+)?\//.test(x) && !/^(data|blob|about):/.test(x)))];
  check('zero external network requests from the browser', ext.length === 0, ext.join(', '));
  check('zero browser console errors', errs.length === 0, errs.join(' | '));
  console.log(`mode tested: ${mode}`);
} catch (e) { check('harness error', false, String(e && e.stack || e)); }
finally { try { ws.close(); } catch {} br.kill(); await sleep(700); try { rmSync(profile, { recursive: true, force: true }); } catch {}
  console.log(`\n${res.filter(Boolean).length}/${res.length} checks passed`); process.exit(res.every(Boolean) ? 0 : 1); }
