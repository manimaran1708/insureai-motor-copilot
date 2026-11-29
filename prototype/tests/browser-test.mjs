// InsureAI Motor Copilot - prototype browser regression suite (V4.3).
// Drives a real Chromium-based browser (Microsoft Edge or Google Chrome) through the Chrome DevTools Protocol.
// No dependencies: Node 22+ built-in fetch / WebSocket. Throwaway browser profile, deleted afterwards.
// Records every network request (must stay local) and console errors. Screenshots are viewport-only (never stitched).
//
// Usage (from the repository root):  node prototype/tests/browser-test.mjs
// Options (environment variables):
//   BROWSER_PATH    path to msedge / chrome executable (default: first found in common install locations)
//   CDP_PORT        DevTools port (default 9333)
//   SCREENSHOT_DIR  folder for all run screenshots (default prototype/review/runs/latest)
//   REVIEW_DIR      folder for the named review screenshots (default prototype/review/v4.3)
import { spawn } from 'node:child_process';
import { mkdtempSync, writeFileSync, rmSync, mkdirSync, existsSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve, dirname } from 'node:path';
import { pathToFileURL, fileURLToPath } from 'node:url';

const projectDir = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..');
const outDir = resolve(process.env.SCREENSHOT_DIR || join(projectDir, 'prototype', 'review', 'runs', 'latest'));
mkdirSync(outDir, { recursive: true });
const CANDIDATES = [
  process.env.BROWSER_PATH,
  'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
  'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe',
  'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
  '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/usr/bin/microsoft-edge', '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser',
].filter(Boolean);
const BROWSER = CANDIDATES.find((p) => existsSync(p));
if (!BROWSER) { console.error('No Edge/Chrome executable found. Set BROWSER_PATH.'); process.exit(2); }
const PORT = Number(process.env.CDP_PORT || 9333);
const profile = mkdtempSync(join(tmpdir(), 'proto-browser-'));
const edge = spawn(BROWSER, ['--headless=new', `--remote-debugging-port=${PORT}`, `--user-data-dir=${profile}`, '--no-first-run',
  '--no-default-browser-check', '--disable-extensions', '--disable-background-networking', '--disable-component-update',
  '--disable-sync', '--metrics-recording-only', 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let ws, seq = 0; const pending = new Map();
async function connect() {
  for (let i = 0; i < 50; i++) {
    try { const list = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json(); const pg = list.find((t) => t.type === 'page'); if (pg) return pg.webSocketDebuggerUrl; } catch {}
    await sleep(200);
  }
  throw new Error('Edge did not start');
}
const send = (method, params = {}) => new Promise((res, rej) => { const id = ++seq; pending.set(id, { res, rej }); ws.send(JSON.stringify({ id, method, params })); });
const evaluate = async (expr) => { const r = await send('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails)); return r.result.value; };
const REVIEW = {"S01_initial_desktop_1440x900": "desktop-1440x900_01_initial-workspace", "S02_ready_desktop_1440x900": "desktop-1440x900_02_knowledge-base-ready", "S03b_evidence_desktop_1440x900": "desktop-1440x900_03_answer-and-evidence", "S04_fallback_desktop_1440x900": "desktop-1440x900_04_insufficient-evidence", "S03_answer_tablet_768x1024": "tablet-768x1024_03_conversation-drawers-closed", "S03b_evidence_tablet_768x1024": "tablet-768x1024_03b_evidence-drawer", "S01_initial_mobile_390x844": "mobile-390x844_01_initial-workspace", "S01b_kb_drawer_mobile_390x844": "mobile-390x844_01b_knowledge-base-drawer", "S03_answer_mobile_390x844": "mobile-390x844_03_ai-answer", "S03b_evidence_mobile_390x844": "mobile-390x844_03b_evidence-drawer", "S04_fallback_mobile_390x844": "mobile-390x844_04_insufficient-evidence"};
const reviewSaved = [];
const results = []; const check = (name, ok, detail = '') => { results.push({ name, ok: !!ok, detail }); console.log((ok ? 'PASS ' : 'FAIL ') + name + (detail ? '  -- ' + detail : '')); };

const reviewDir = resolve(process.env.REVIEW_DIR || join(projectDir, 'prototype', 'review', 'v4.3')); mkdirSync(reviewDir, { recursive: true });
const url = pathToFileURL(join(projectDir, 'prototype', 'index.html')).href;
const requests = []; const consoleErrors = [];
try {
  ws = new WebSocket(await connect());
  await new Promise((r) => ws.addEventListener('open', r));
  ws.addEventListener('message', (m) => {
    const msg = JSON.parse(m.data);
    if (msg.id && pending.has(msg.id)) { const p = pending.get(msg.id); pending.delete(msg.id); msg.error ? p.rej(new Error(msg.error.message)) : p.res(msg.result); }
    else if (msg.method === 'Network.requestWillBeSent') requests.push(msg.params.request.url);
    else if (msg.method === 'Runtime.exceptionThrown') consoleErrors.push(msg.params.exceptionDetails.text + ' ' + JSON.stringify(msg.params.exceptionDetails.exception && msg.params.exceptionDetails.exception.description));
    else if (msg.method === 'Runtime.consoleAPICalled' && msg.params.type === 'error') consoleErrors.push(JSON.stringify(msg.params.args));
  });
  await send('Network.enable'); await send('Runtime.enable'); await send('Page.enable'); await send('DOM.enable');
  const D = (expr) => evaluate(`(() => { const $ = (s) => document.querySelector(s); const $$ = (s) => [...document.querySelectorAll(s)]; const scrollerOf = (e) => { let s = e.parentElement; while (s && !(/(auto|scroll)/.test(getComputedStyle(s).overflowY) && s.scrollHeight > s.clientHeight)) s = s.parentElement; return s; }; const inCol = (e) => { const sc = scrollerOf(e); if (sc) sc.scrollTop += e.getBoundingClientRect().top - sc.getBoundingClientRect().top - 8; }; const wsScroller = () => getComputedStyle($('#workspaceScroll')).overflowY === 'auto' ? $('#workspaceScroll') : $('#workspace'); const setQ = (v) => { const q = $('#question'); q.value = v; q.dispatchEvent(new Event('input', { bubbles: true })); }; ${expr} })()`);
  const pageScrollOk = () => D(`return scrollY === 0 && document.scrollingElement.scrollTop === 0 && $('.app-header').getBoundingClientRect().top === 0;`);
  const pageScrollFails = [];
  const shot = async (name) => { if (!(await pageScrollOk())) pageScrollFails.push(name); const r = await send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false }); const png = Buffer.from(r.data, 'base64'); writeFileSync(join(outDir, name + '.png'), png); if (REVIEW[name]) { writeFileSync(join(reviewDir, REVIEW[name] + '.png'), png); reviewSaved.push(REVIEW[name] + '.png'); } };
  const viewport = (w, h, mobile = false) => send('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile });
  const load = async () => { await send('Page.navigate', { url }); await sleep(800); };
  const overflow = () => D(`return document.documentElement.scrollWidth - document.documentElement.clientWidth;`);
  const key = async (k, code, vk) => { await send('Input.dispatchKeyEvent', { type: 'keyDown', key: k, code, windowsVirtualKeyCode: vk }); await send('Input.dispatchKeyEvent', { type: 'keyUp', key: k, code, windowsVirtualKeyCode: vk }); };
  const count = (s) => `(document.body.textContent.split(${JSON.stringify(s)}).length - 1)`;


  const CONTRAST = `
    const P = (c) => (c.match(/[\\d.]+/g) || [0,0,0,0]).map(Number);
    const lin = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    const L = (rgb) => 0.2126 * lin(rgb[0]) + 0.7152 * lin(rgb[1]) + 0.0722 * lin(rgb[2]);
    const bgOf = (e) => { const layers = []; for (let n = e; n && n.nodeType === 1; n = n.parentElement) { const v = P(getComputedStyle(n).backgroundColor); const a = v.length > 3 ? v[3] : 1; if (a > 0) { layers.push([v[0], v[1], v[2], a]); if (a >= 1) break; } }
      let rgb = [255, 255, 255]; for (const l of layers.reverse()) rgb = rgb.map((c, i) => l[i] * l[3] + c * (1 - l[3])); return rgb; };
    const ratio = (a, b) => { const x = L(a), y = L(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
    const vis = (e) => { const r = e.getBoundingClientRect(); const cs = getComputedStyle(e); return r.width > 0 && r.height > 0 && r.bottom > 0 && r.top < innerHeight && cs.visibility === 'visible' && !e.closest('.visually-hidden') && !e.closest('[inert]'); };
    const fails = []; let checked = 0;
    for (const e of document.querySelectorAll('body *')) {
      if (!vis(e) || e.closest('button:disabled, textarea:disabled, .chip:disabled')) continue;
      if (![...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim())) continue;
      const cs = getComputedStyle(e); const bg = bgOf(e); const fc = P(cs.color); const fa = fc.length > 3 ? fc[3] : 1;
      const fg = [0, 1, 2].map((i) => fc[i] * fa + bg[i] * (1 - fa));
      const size = parseFloat(cs.fontSize), bold = parseInt(cs.fontWeight, 10) >= 700;
      const need = size >= 24 || (size >= 18.66 && bold) ? 3 : 4.5; const r = ratio(fg, bg); checked++;
      if (r < need) fails.push((e.id || e.className || e.tagName) + ' "' + e.textContent.trim().slice(0, 30) + '" ' + r.toFixed(2));
    }
    const borderFails = [];
    for (const e of document.querySelectorAll('textarea:enabled, .chip:enabled, .citation-btn, .square-btn, .source-btn, .mode-options, .btn-secondary:enabled')) {
      if (!vis(e)) continue; const cs = getComputedStyle(e); const r = ratio(P(cs.borderTopColor), bgOf(e.parentElement));
      if (r < 3) borderFails.push((e.id || e.className) + ' ' + r.toFixed(2));
    }
    return { checked, fails, borderFails };`;
  const TARGETS = `
    const small = [];
    for (const e of document.querySelectorAll('button, summary, select')) {
      const r = e.getBoundingClientRect(); const cs = getComputedStyle(e);
      if (e.id === 'drawerBackdrop' || r.width === 0 || cs.visibility !== 'visible' || e.closest('[inert]') || r.bottom < 0 || r.top > innerHeight) continue;
      if (r.height < 43.5 || r.width < 43.5) small.push((e.id || e.className || e.tagName) + ' ' + Math.round(r.width) + 'x' + Math.round(r.height));
    }
    return small;`;

  const PANEL_OVERFLOW = `const out = [];
    for (const id of ['kbPanel', 'workspace', 'workspaceScroll', 'inspector', 'inspectorBody', 'inspectorFoot']) { const e = document.getElementById(id); if (e.scrollWidth > e.clientWidth + 1) out.push(id + ' scrollWidth ' + e.scrollWidth + ' > ' + e.clientWidth); }
    const p = $('#kbPanel'), pr = p.getBoundingClientRect(), L0 = pr.left + p.clientLeft, R0 = L0 + p.clientWidth;
    for (const e of [...$$('#metrics .metric'), $('#metricsHeading'), $('#metricsPill'), ...$$('#kbPanel .kb-section'), $('#modeOptions')]) { const r = e.getBoundingClientRect(); if (r.left < L0 - 1 || r.right > R0 + 1) out.push((e.id || e.className) + ' ' + Math.round(r.left) + '-' + Math.round(r.right) + ' outside ' + Math.round(L0) + '-' + Math.round(R0)); }
    for (const e of $$('#metrics dt, #metrics dd, #metricsHeading')) if (e.scrollWidth > e.clientWidth + 1) out.push('clipped text: ' + e.textContent);
    return out;`;

  // ---------------- functional flow at 1440 x 900
  await viewport(1440, 900); await load();
  const data = await D(`return window.PROTOTYPE_DATA;`);
  const kb3 = data.scenarios.find((s) => s.id === 'KB-003'), kb41 = data.scenarios.find((s) => s.id === 'KB-041');
  const ex1 = kb3.retrieved.find((r) => r.n === 1), ex2 = kb3.retrieved.find((r) => r.n === 2);
  check('01 opens; title present', await D(`return document.title.includes('prototype') && $('#brandTitle').textContent === 'InsureAI Motor Copilot';`));
  check('D08 metric labels: Documents, Pages, Text chunks, Questions processed', (await D(`return $$('#metrics dt').map(d=>d.textContent).join('|');`)) === 'Documents|Pages|Text chunks|Questions processed');
  check('01 metrics all zero', (await D(`return $$('#metrics dd').map(d=>d.textContent).join(',');`)) === '0,0,0,0');
  check('01 consent unchecked, Load disabled', await D(`return !$('#consent').checked && $('#loadBtn').disabled;`));
  check('01 composer and suggestions disabled', await D(`return $('#question').disabled && $('#askBtn').disabled && $$('#suggestions .chip').length === 4 && $$('#suggestions .chip').every(c=>c.disabled);`));
  await D(`setQ('hello');`);
  check('D04 send disabled while knowledge base not ready (even with text)', await D(`return $('#askBtn').disabled;`));
  await D(`setQ('');`);
  check('01 inspector empty state', (await D(`return $('#inspectorBody').textContent;`)).includes('No sources yet'));
  check('01 next action explained (app text + 3 steps)', (await D(`return $('#conversation').textContent;`)).includes(data.strings.empty) && (await D(`return $$('.step-card').length;`)) === 3);
  check('notice: synthetic oversight verbatim', (await D(`return $('#oversightText').textContent;`)) === data.strings.notice);
  check('mode labels keep the app wording', (await D(`return $$('.mode-option').map(l=>l.querySelector('.mode-title').textContent+' ('+l.querySelector('.mode-sub').textContent+')');`)).slice(0, 2).join('|') === data.modes.slice(0, 2).map((m) => m.label).join('|'));
  check('synthetic data label verbatim', (await D(`return $('#dataLabel').textContent;`)) === data.strings.synthetic_label);
  await D(`$('#consent').click();`); await sleep(100);
  check('02 consent enables Load', await D(`return !$('#loadBtn').disabled;`));
  await D(`$('#loadBtn').click();`); await sleep(1300);
  check('02 metrics 5/27/27/0', (await D(`return $$('#metrics dd').map(d=>d.textContent).join(',');`)) === '5,27,27,0');
  const titles = await D(`return $$('#docList .doc-title').map(d=>d.textContent);`);
  check('02 five document titles', JSON.stringify(titles) === JSON.stringify(data.documents.builtin_kb.map((d) => d.title)), titles.join(' | '));
  check('02 composer enabled; ready state shown', await D(`return !$('#question').disabled && $('#conversation').textContent.includes('Ready to research') && $('.stats-pill').textContent.includes('27 text chunks');`));
  check('D01 valid index: Load disabled and labelled "Already indexed"', await D(`return $('#loadBtn').disabled && $('#loadBtn').textContent === 'Already indexed';`));
  await D(`$('#loadBtn').click();`); await sleep(200);
  check('D01 duplicate-index protection: clicking does not rebuild', (await D(`return window.__prototype.state.index && $('#loadBtn').textContent === 'Already indexed';`)) && !(await D(`return $('#kbStatus').textContent.includes(${JSON.stringify(data.strings.indexing)});`)));
  await D(`$('#clearBtn').click();`); await sleep(100);
  check('D01 clearing the index re-enables "Load knowledge base"', await D(`return !$('#loadBtn').disabled && $('#loadBtn').textContent === 'Load knowledge base' && $('#askBtn').disabled;`));
  await D(`$('#consent').click();`); await sleep(50);
  check('D01 re-enable still requires the confirmation', await D(`return $('#loadBtn').disabled;`));
  await D(`$('#consent').click(); $('#loadBtn').click();`); await sleep(1300);
  check('D01 re-index -> "Already indexed" again', await D(`return $('#loadBtn').disabled && $('#loadBtn').textContent === 'Already indexed';`));
  check('D02 all four metrics visible without scrolling (1440x900)', await D(`const p=$('#kbPanel'); p.scrollTop=0; const pb=p.getBoundingClientRect().bottom; return $$('#metrics .metric').every(m => m.getBoundingClientRect().bottom <= pb);`),
        await D(`return 'last metric bottom ' + Math.round($$('#metrics .metric')[3].getBoundingClientRect().bottom) + ' / panel bottom ' + Math.round($('#kbPanel').getBoundingClientRect().bottom);`));
  check('D02 knowledge base panel still scrolls to the document list', await D(`const p=$('#kbPanel'); const ok = getComputedStyle(p).overflowY === 'auto' && p.scrollHeight > p.clientHeight; p.scrollTop = p.scrollHeight; const last=$$('#docList .doc-item').pop().getBoundingClientRect(); const r = ok && last.bottom <= p.getBoundingClientRect().bottom + 1; p.scrollTop = 0; return r;`));
  check('D04 empty question: send disabled', await D(`setQ(''); return $('#askBtn').disabled;`));
  check('D04 whitespace-only: send disabled', await D(`setQ('   \\n  '); return $('#askBtn').disabled;`));
  await D(`$('#askBtn').click(); $('#question').focus();`); await key('Enter', 'Enter', 13); await sleep(200);
  check('D04 whitespace-only: pointer + Enter do not submit', await D(`const s=window.__prototype.state; return s.history.length === 0 && !s.processing && !$('#conversation').textContent.includes(${JSON.stringify(data.strings.answering)});`));
  await D(`setQ('x'.repeat(1501));`); await sleep(50);
  check('D04 over 1,500 characters: send disabled + limit message + counter flagged', await D(`return $('#askBtn').disabled && !$('#limitMsg').hidden && $('#limitMsg').textContent === ${JSON.stringify(data.strings.too_long)} && $('#charCount').classList.contains('over');`));
  await D(`$('#question').focus();`); await key('Enter', 'Enter', 13); await sleep(200);
  check('D04 over-limit: Enter does not submit', await D(`return window.__prototype.state.history.length === 0 && !window.__prototype.state.processing;`));
  const sendOff = await D(`setQ(''); return getComputedStyle($('#askBtn')).backgroundColor;`);
  const sendOn = await D(`setQ('ok?'); return getComputedStyle($('#askBtn')).backgroundColor;`);
  check('D04 valid question: send enabled with a distinct visual state', await D(`return !$('#askBtn').disabled && $('#limitMsg').hidden;`) && sendOn !== sendOff, sendOff + ' -> ' + sendOn);
  await D(`setQ('');`);
  await D(`$$('#suggestions .chip')[0].click();`); await sleep(150);
  check('03 chip populates composer only (full question)', await D(`return $('#question').value;`) === kb3.question && (await D(`return window.__prototype.state.history.length;`)) === 0);
  await D(`setQ(''); $$('.suggest-card')[0].click();`); await sleep(150);
  check('03 suggestion card populates composer only', await D(`return $('#question').value;`) === kb3.question && (await D(`return window.__prototype.state.history.length;`)) === 0);
  await D(`$('#askBtn').click();`); await sleep(150);
  check('03 processing state shown', (await D(`return $('#conversation').textContent;`)).includes(data.strings.answering));
  await sleep(1500);
  check('03 archived answer shown EXACTLY', (await D(`return $('.answer-text').textContent;`)) === kb3.answer);
  check('03 citation controls [1] [2]', (await D(`return $$('.citation-btn').map(b=>b.textContent).join(' ');`)) === '[1] [2]');
  check('03 default = first accepted source, exact excerpt', (await D(`return $('#inspectorBody .source-card pre').textContent;`)) === ex1.excerpt
        && (await D(`return $('#selHeading').textContent;`)) === ex1.title && (await D(`return $('#inspectorBody .source-card .eyebrow').textContent;`)) === 'Selected source [1]');
  check('notice: answer completeness verbatim, once per answer', (await D(`return $$('.assistant-body .notice p').map(p=>p.textContent);`)).includes(data.strings.answer_notice) && (await D(`return ${count(data.strings.answer_notice)};`)) === 1);
  check('notice: citation limitation verbatim, exactly one footer', (await D(`return $('#inspectorFoot').textContent;`)) === data.strings.citation_notice && (await D(`return ${count(data.strings.citation_notice)};`)) === 1);
  check('D03 "INR 3,500" bold; answer characters unchanged', await D(`const s=$('.answer-text .answer-em'); return !!s && /^INR.3,500$/u.test(s.textContent) && parseInt(getComputedStyle(s).fontWeight, 10) >= 700 && $$('.answer-text .answer-em').length === 1;`) && (await D(`return $('.answer-text').textContent;`)) === kb3.answer);
  check('D04 composer cleared after answer -> send disabled again', await D(`return $('#question').value === '' && $('#askBtn').disabled;`));
  check('D05 citation notice neutral slate (#F1F5F9 / #CBD5E1 / #334155), wording exact', await D(`const n=$('#inspectorFoot .notice'), c=getComputedStyle(n); return c.backgroundColor === 'rgb(241, 245, 249)' && c.borderTopColor === 'rgb(203, 213, 225)' && c.color === 'rgb(51, 65, 85)' && n.textContent === ${JSON.stringify(data.strings.citation_notice)};`));
  check('exact-excerpt label neutral text colour', await D(`return getComputedStyle($('.excerpt-label .ok')).color === 'rgb(51, 65, 85)';`));
  check('transparency: archived answer labelled "not live"', await D(`return $('.assistant-meta').textContent.includes('Archived result - not live') && $('.sim-banner').textContent.includes('not live generation');`));
  check('transparency: app consent wording kept + prototype note', (await D(`return $('#consentText').textContent;`)) === data.strings.confirm && (await D(`return $('#consentProto').textContent.includes('nothing is sent');`)));
  check('per-answer caption verbatim', (await D(`return $('.caption-line').textContent;`)).includes(data.strings.per_answer_caption));
  check('03 developer details collapsed by default', await D(`return !$('.dev-details').open;`));
  check('upload block hidden in built-in mode', await D(`return getComputedStyle($('#uploadBlock')).display === 'none';`));
  check('composer docked and fully visible (1440x900)', await D(`const r=$('#question').getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight;`));
  await D(`$$('.citation-btn')[1].click();`); await sleep(150);
  check('03 selecting [2] shows Schedule p2 exact excerpt + Selected badge', (await D(`return $('#inspectorBody .source-card pre').textContent;`)) === ex2.excerpt
        && (await D(`return $$('.citation-btn')[1].getAttribute('aria-pressed');`)) === 'true' && (await D(`return $$('.source-btn')[1].textContent.includes('Selected') && !$$('.source-btn')[0].textContent.includes('Selected');`)));
  await D(`$('.dev-details summary').click();`); await sleep(100);
  check('03 developer details expand (4 retrieved excerpts), no nested scroll', await D(`return $('.dev-details').open && $$('.dev-details pre').length === 4 && $$('.dev-details pre').every(p => p.scrollHeight <= p.clientHeight + 1);`));
  await D(`$$('.source-btn')[0].click();`); await sleep(100);
  check('developer details stay open while switching source', await D(`return $('.dev-details').open;`));
  await D(`$('.dev-details summary').click();`); await sleep(50);
  // fallback
  await D(`setQ(${JSON.stringify(kb41.question)}); $('#askBtn').click();`); await sleep(1600);
  const lastTurn = await D(`const c=$$('.turn'); return c[c.length-1].textContent;`);
  check('04 insufficient-evidence state, no citation controls', lastTurn.includes('Insufficient evidence') && lastTurn.includes(data.strings.fallback) && (await D(`const c=$$('.msg-assistant'); return c[c.length-1].querySelectorAll('.citation-btn').length;`)) === 0);
  check('04 evidence cleared (no fabricated sources)', (await D(`return $('#inspectorBody').textContent;`)).includes('No accepted source references are available') && (await D(`return $$('#inspectorBody .source-card').length;`)) === 0);
  check('04 completeness + oversight still visible', lastTurn.includes(data.strings.answer_notice) && (await D(`return $('#oversightText').textContent;`)) === data.strings.notice);
  check('04 no premium figure invented', !/INR\s?[\d,]+/.test(lastTurn));
  check('D08 one answer + one insufficient-evidence = 2 Questions processed (counting unchanged)', (await D(`return $$('#metrics .metric').map(m=>m.querySelector('dt').textContent+'='+m.querySelector('dd').textContent).pop();`)) === 'Questions processed=2' && !(await D(`return $('#kbPanel').textContent.includes('Questions answered');`)));
  check('04 latest answer scrolled into view above the composer', await D(`const t=$$('.turn'); const r=t[t.length-1].getBoundingClientRect(), c=$('.composer').getBoundingClientRect(); return r.top >= 0 && r.top < c.top;`));
  await D(`$$('.msg-assistant')[0].querySelectorAll('.citation-btn')[1].click();`); await sleep(150);
  check('evidence scoped to its own answer', (await D(`return $('#inspectorBody').textContent;`)).includes('question 1') && (await D(`return $('#inspectorBody .source-card pre').textContent;`)) === ex2.excerpt);
  await D(`setQ('Is my car covered for hail?'); $('#askBtn').click();`); await sleep(1600);
  check('unsupported question: no fabricated answer', (await D(`const c=$$('.msg-assistant'); return c[c.length-1].textContent;`)).includes('outside the prototype') && (await D(`return $$('.answer-text').length;`)) === 1);
  await D(`$('#simError').value = 'RATE_LIMIT';`);
  await D(`setQ(${JSON.stringify(kb3.question)}); $('#askBtn').click();`); await sleep(1600);
  check('error state: existing message verbatim', (await D(`return $('#composerState').textContent;`)).includes(data.errors.RATE_LIMIT));
  await D(`$('#simError').value = '';`);
  await D(`$('.proto-controls').open = true; $('#simMissingKey').click();`); await sleep(100);
  check('missing key disables composer with explanation', await D(`return $('#question').disabled && $('#composerState').textContent.includes(${JSON.stringify(data.strings.nokey)});`));
  await D(`$('#simMissingKey').click(); $('.proto-controls').open = false;`); await sleep(100);
  await D(`$('#inspectorToggle').click();`); await sleep(100);
  check('inspector collapses (desktop)', await D(`return $('#inspectorBody').hidden && $('#inspectorToggle').getAttribute('aria-expanded') === 'false' && $('#inspector').getBoundingClientRect().width < 80;`));
  await shot('desktop_inspector_collapsed_1440x900');
  await D(`$('#inspectorToggle').click();`); await sleep(100);
  await D(`$('#mode-original').click();`); await sleep(150);
  check('mode change clears answers and evidence', await D(`return window.__prototype.state.history.length === 0 && window.__prototype.state.selected === null && $$('.msg-assistant').length === 0;`)
        && (await D(`return $('#kbStatus').textContent;`)).includes(data.strings.mode_changed));
  check('D01 mode switch re-enables loading', await D(`return !$('#loadBtn').disabled && $('#loadBtn').textContent === 'Load knowledge base';`));
  await D(`$('#loadBtn').click();`); await sleep(1300);
  check('original mode: 1 document / 3 pages', (await D(`return $$('#metrics dd').map(d=>d.textContent).join(',');`)) === '1,3,3,0');
  await D(`$('#mode-upload').click();`); await sleep(150);
  check('upload notice verbatim', (await D(`return $('#oversightText').textContent;`)) === data.strings.notice_upload);
  const doc = await send('DOM.getDocument'); const q = await send('DOM.querySelector', { nodeId: doc.root.nodeId, selector: '#fileInput' });
  await send('DOM.setFileInputFiles', { nodeId: q.nodeId, files: [join(projectDir, 'data', 'synthetic_motor_policy.pdf')] }); await sleep(200);
  await D(`$('#loadBtn').click();`); await sleep(1300);
  check('upload mode indexes file names only', (await D(`return $('#docList').textContent;`)).includes('Simulated - not processed'));
  await send('DOM.setFileInputFiles', { nodeId: q.nodeId, files: [join(projectDir, 'data', 'knowledge_base', 'motor_insurance_faq.pdf')] }); await sleep(200);
  check('D01 changed documents re-enable indexing', await D(`return !$('#loadBtn').disabled && $('#loadBtn').textContent === ${JSON.stringify(data.buttons.index)};`));
  check('changed uploads -> stale, questions blocked', await D(`return $('#question').disabled && $('#composerState').textContent.includes(${JSON.stringify(data.strings.stale)});`));
  await shot('desktop_upload_stale_1440x900');
  await D(`$('#resetBtn').click();`); await sleep(150);
  check('reset returns to screen 01', (await D(`return $$('#metrics dd').map(d=>d.textContent).join(',');`)) === '0,0,0,0' && await D(`return $('#mode-builtin_kb').checked && !$('#consent').checked;`));

  // ---------------- accessibility smoke checks (automated, not a full audit)
  const a11y = await D(`
    const unnamed = $$('button, input, select, textarea, [role=button]').filter(e => {
      const label = e.labels && e.labels.length ? [...e.labels].map(l=>l.textContent).join('') : '';
      const name = (e.getAttribute('aria-label') || label || e.textContent || e.getAttribute('title') || '').trim();
      return !name && e.type !== 'hidden'; }).map(e => e.id || e.className);
    return { unnamed, landmarks: { header: !!$('header'), main: !!$('main'), asides: $$('aside').length }, h1: $$('h1').length,
             live: !!$('[aria-live]'), lang: document.documentElement.lang };`);
  check('a11y: every control has an accessible name', a11y.unnamed.length === 0, a11y.unnamed.join(','));
  check('a11y: landmarks + one h1 + lang + live region', a11y.landmarks.header && a11y.landmarks.main && a11y.landmarks.asides === 2 && a11y.h1 === 1 && a11y.live && a11y.lang === 'en');
  await D(`document.activeElement.blur();`);
  const order = [];
  for (let i = 0; i < 25; i++) { await key('Tab', 'Tab', 9); order.push(await D(`const a=document.activeElement; return a.id || a.className || a.tagName;`)); }
  check('a11y: keyboard reaches skip links, modes, consent', order.includes('consent') && order.some((o) => String(o).includes('skip-link')) && order.includes('mode-builtin_kb'), order.slice(0, 12).join(' > '));
  await send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-reduced-motion', value: 'reduce' }] }); await load();
  check('reduced motion: animations disabled', (await D(`const s=document.createElement('span'); s.className='spinner'; document.body.append(s); const n=getComputedStyle(s).animationName; s.remove(); return n;`)) === 'none');
  await send('Emulation.setEmulatedMedia', { features: [] });

  // ---------------- responsive: 4 screens x 4 viewports, viewport-only screenshots + layout defect checks
  for (const [w, h, mob, label] of [[1440, 900, false, 'desktop'], [1280, 800, false, 'small-desktop'], [768, 1024, true, 'tablet'], [390, 844, true, 'mobile']]) {
    await viewport(w, h, mob); await load();
    const narrow = w <= 1100;
    const tag = `${label}_${w}x${h}`;
    check(`${label}: app shell = viewport height, no page scroll`, await D(`return Math.abs($('#appShell').getBoundingClientRect().height - innerHeight) <= 1 && document.documentElement.scrollHeight <= innerHeight + 1;`));
    check(`${label}: no horizontal overflow (screen 01)`, (await overflow()) <= 0, 'overflow px ' + (await overflow()));
    check(`${label}: header text does not overlap tags (every visible brand part)`, await D(`const a=$('.header-tags').getBoundingClientRect(); return [...$('.brand').children].filter(c => c.getBoundingClientRect().width > 1).every(c => c.getBoundingClientRect().right <= a.left) && a.right <= innerWidth;`));
    check(`${label}: exactly one composer and one evidence footer`, await D(`return $$('textarea').length === 1 && $$('.composer').length === 1 && $$('.inspector-foot').length === 1;`));
    await shot(`S01_initial_${tag}`);
    { const o = await D(PANEL_OVERFLOW); check(`${label}: D07 no horizontal overflow inside any panel; metrics fit (initial)`, o.length === 0, o.join(' | ')); }
    const c01 = await D(CONTRAST);
    check(`${label}: text contrast >= 4.5:1 (3:1 large) on screen 01`, c01.fails.length === 0, c01.checked + ' text elements; ' + c01.fails.join(' | '));
    if (label === 'mobile') {
      const m = await D(`return { cards: $$('.step-card').map(c => Math.round(c.getBoundingClientRect().height)), hero: Math.round($('.hero').getBoundingClientRect().height), icons: $$('.step-card .step-icon').length, texts: $$('.step-card').every(c => c.querySelector('h3').textContent && c.querySelector('p').textContent) };`);
      check('mobile: onboarding cards compact (<= 72px each), titles and text kept', m.cards.every((x) => x <= 72) && m.texts, JSON.stringify(m));
    }
    if (narrow) {
      check(`${label}: toolbar toggles visible`, await D(`return getComputedStyle($('.sub-toolbar')).display !== 'none' && $('#kbToggle').getBoundingClientRect().width > 0 && $('#evidenceToggle').getBoundingClientRect().width > 0;`));
      await D(`$('#question').focus();`);
      await D(`$('#kbToggle').click();`); await sleep(350);
      check(`${label}: KB drawer opens as modal (backdrop, inert background, close visible)`, await D(`const c=$('#kbClose').getBoundingClientRect(); return $('#kbPanel').classList.contains('open') && getComputedStyle($('#kbPanel')).visibility === 'visible' && !$('#drawerBackdrop').hidden && $('#workspace').inert && $('#kbPanel').getAttribute('aria-modal') === 'true' && c.width > 0 && c.top >= 0 && c.right <= innerWidth && document.activeElement.id === 'kbHeading';`));
      await D(`$('#consent').click();`); await sleep(50);
      await shot(`S01b_kb_drawer_${tag}`);
      const esc = [];
      for (let i = 0; i < 30; i++) { await key('Tab', 'Tab', 9); const w = await D(`const a=document.activeElement; return $('#kbPanel').contains(a) || a === document.body ? '' : (a.id || a.className || a.tagName);`); if (w) esc.push(w); }
      check(`${label}: focus stays in the KB drawer (30 Tab presses; background inert)`, esc.length === 0, esc.join(','));
      const tk = await D(TARGETS);
      check(`${label}: KB drawer controls >= 44px`, tk.length === 0, tk.join(', '));
      await D(`$('#loadBtn').click();`); await sleep(1300);
      await key('Escape', 'Escape', 27); await sleep(350);
      check(`${label}: Escape closes KB drawer, focus returns to toggle, page not inert`, await D(`return !$('#kbPanel').classList.contains('open') && document.activeElement.id === 'kbToggle' && !$('#workspace').inert && $('#drawerBackdrop').hidden;`));
    } else {
      await D(`$('#consent').click(); $('#loadBtn').click();`); await sleep(1300);
    }
    await shot(`S02_ready_${tag}`);
    { const o = await D(PANEL_OVERFLOW); check(`${label}: D07 no horizontal overflow inside any panel; metrics fit (indexed)`, o.length === 0, o.join(' | ')); }
    if (label === 'mobile') {
      check('mobile: chips row signals more suggestions (fade)', await D(`return $('#suggestions').classList.contains('has-more') && $('#suggestions').scrollWidth > $('#suggestions').clientWidth;`));
      const reach = await D(`const sg=$('#suggestions'); const res=[]; for (const c of $$('#suggestions .chip')) { c.focus(); const r=c.getBoundingClientRect(), b=sg.getBoundingClientRect(); res.push(r.left >= b.left - 1 && r.right <= b.right + 1 && document.activeElement === c); } return res;`);
      await sleep(150);
      check('mobile: all 4 chips reachable by keyboard focus (row scrolls them into view)', reach.length === 4 && reach.every(Boolean), JSON.stringify(reach));
      check('mobile: fade removed at the end of the row; last chip tappable', await D(`const c=$$('#suggestions .chip').pop(); const r=c.getBoundingClientRect(); const e=document.elementFromPoint(r.left + r.width/2, r.top + r.height/2); return !$('#suggestions').classList.contains('has-more') && e === c;`));
      await D(`document.activeElement.blur(); $('#suggestions').scrollLeft = 0;`); await sleep(100);
    }
    await D(`setQ(${JSON.stringify(kb3.question)}); $('#askBtn').click();`); await sleep(1700);
    check(`${label}: no horizontal overflow (screen 03)`, (await overflow()) <= 0, 'overflow px ' + (await overflow()));
    check(`${label}: oversight + answer notices present once`, (await D(`return $('#oversightText').textContent;`)) === data.strings.notice && (await D(`return ${count(data.strings.answer_notice)};`)) === 1 && (await D(`return ${count(data.strings.citation_notice)};`)) === 1);
    check(`${label}: composer docked inside viewport, no overlap with conversation`, await D(`const c=$('.composer').getBoundingClientRect(), qq=$('#question').getBoundingClientRect();
      const inView = qq.top >= 0 && qq.bottom <= innerHeight && c.bottom <= innerHeight + 1;
      if (wsScroller() === $('#workspace')) return inView && getComputedStyle($('.composer')).position === 'sticky' && getComputedStyle($('.composer')).backgroundColor === 'rgb(255, 255, 255)';
      return inView && c.top >= $('#workspaceScroll').getBoundingClientRect().bottom - 1;`));
    if (label === 'mobile') {
      check('mobile: heading + top notice scroll away; composer stays docked', await D(`const w=$('#workspace'); w.scrollTop = 0; const h0=$('.workspace-head').getBoundingClientRect().top, c0=$('.composer').getBoundingClientRect().bottom; w.scrollTop = 250; const h1=$('.workspace-head').getBoundingClientRect().top, c1=$('.composer').getBoundingClientRect().bottom; w.scrollTop = 0; return h1 < h0 - 200 && Math.abs(c1 - c0) <= 1;`));
    } else {
      check(`${label}: heading, subtitle and notice fixed outside the conversation scroll`, await D(`const hd=$('.workspace-head'), sc=$('#workspaceScroll'); const t0=hd.getBoundingClientRect().top; sc.scrollTop = sc.scrollHeight; const t1=hd.getBoundingClientRect().top; const ok = hd.parentElement.id === 'workspace' && t0 === t1 && hd.getBoundingClientRect().bottom <= sc.getBoundingClientRect().top + 1 && hd.contains($('#oversightNotice')); sc.scrollTop = 0; return ok;`));
    }
    await D(`wsScroller().scrollTop = 0;`); await sleep(100);
    await D(`inCol($('.turn'));`); await sleep(100);
    await shot(`S03_answer_${tag}`);
    const c03 = await D(CONTRAST);
    check(`${label}: text contrast on screen 03 (answer)`, c03.fails.length === 0, c03.checked + ' text elements; ' + c03.fails.join(' | '));
    check(`${label}: control borders >= 3:1`, c03.borderFails.length === 0, c03.borderFails.join(' | '));
    if (narrow) { const tg = await D(TARGETS); check(`${label}: visible controls >= 44px (screen 03)`, tg.length === 0, tg.join(', ')); }
    check(`${label}: citation buttons not obscured`, await D(`return $$('.citation-btn').every(b => { inCol(b); const r=b.getBoundingClientRect(); const e=document.elementFromPoint(r.left + r.width/2, r.top + r.height/2); return e === b || b.contains(e); });`));
    check(`${label}: answer notice reachable above composer`, await D(`const sc=wsScroller(); sc.scrollTop = sc.scrollHeight; const n=$('.assistant-body .notice').getBoundingClientRect(), c=$('.composer').getBoundingClientRect(); return n.bottom <= c.top && n.top >= sc.getBoundingClientRect().top - 1;`));
    await D(`inCol($('.turn'));`); await sleep(100);
    await D(`$$('.citation-btn')[1].click();`); await sleep(400);
    if (narrow) {
      check(`${label}: citation [2] opens evidence drawer with exact excerpt`, await D(`return $('#inspector').classList.contains('open') && getComputedStyle($('#inspector')).visibility === 'visible' && $('#inspectorBody .source-card pre').textContent === ${JSON.stringify(ex2.excerpt)} && document.activeElement.id === 'inspectorHeading' && $('#workspace').inert;`));
      if (label === 'tablet') check('tablet: evidence drawer ~420px wide', await D(`return Math.round($('#inspector').getBoundingClientRect().width) === 420;`));
      check(`${label}: evidence drawer close control visible`, await D(`const r=$('#inspectorToggle').getBoundingClientRect(); return r.width > 0 && r.top >= 0 && r.right <= innerWidth && $('#inspectorToggle').getAttribute('aria-label') === 'Close evidence inspector';`));
    } else {
      check(`${label}: citation [2] updates inspector in place`, await D(`return $('#inspectorBody .source-card pre').textContent === ${JSON.stringify(ex2.excerpt)};`));
    }
    await shot(`S03b_evidence_${tag}`);
    await D(`$('.dev-details summary').click();`); await sleep(150);
    check(`${label}: developer details not clipped (no nested scroll; last excerpt reachable)`, await D(`const b=$('#inspectorBody'); b.scrollTop = b.scrollHeight; const pres=$$('.dev-details pre'); const last=pres[pres.length-1].getBoundingClientRect(), br=b.getBoundingClientRect();
      return pres.every(p => p.scrollHeight <= p.clientHeight + 1) && last.bottom <= br.bottom + 1;`));
    if (label === 'mobile') await shot(`S03c_dev_details_${tag}`);
    await D(`$('.dev-details summary').click();`); await sleep(50);
    if (narrow) {
      const ce = await D(CONTRAST);
      check(`${label}: text contrast in open evidence drawer`, ce.fails.length === 0, ce.checked + ' text elements; ' + ce.fails.join(' | '));
      const te = await D(TARGETS);
      check(`${label}: evidence drawer controls >= 44px`, te.length === 0, te.join(', '));
      await D(`$('#inspectorBody').scrollTop = 0; $('.back-to-answer').click();`); await sleep(350);
      check(`${label}: "Back to answer" closes drawer, focus to citation [2]`, await D(`const a=document.activeElement; return !$('#inspector').classList.contains('open') && a.classList.contains('citation-btn') && a.dataset.n === '2' && !$('#workspace').inert;`));
      await D(`$$('.citation-btn')[1].click();`); await sleep(350);
      await D(`$('#inspectorToggle').click();`); await sleep(350);
      check(`${label}: Close button closes drawer, focus to citation [2]`, await D(`const a=document.activeElement; return !$('#inspector').classList.contains('open') && a.classList.contains('citation-btn') && a.dataset.n === '2';`));
      await D(`$$('.citation-btn')[1].click();`); await sleep(350);
      await key('Escape', 'Escape', 27); await sleep(350);
      check(`${label}: closing evidence returns focus to citation [2]`, await D(`const a=document.activeElement; return !$('#inspector').classList.contains('open') && a.classList.contains('citation-btn') && a.dataset.n === '2' && !$('#workspace').inert;`));
    }
    if (narrow) {
      await D(`setQ('${label} draft');`);
      await D(`$('#kbToggle').click();`); await sleep(350); await key('Escape', 'Escape', 27); await sleep(350);
      await D(`$('#evidenceToggle').click();`); await sleep(350); await D(`$('#inspectorToggle').click();`); await sleep(350);
      check(`${label}: draft, conversation and selected citation kept through both drawers`, await D(`const s=window.__prototype.state; return $('#question').value === '${label} draft' && s.history.length === 1 && s.selected && s.selected.citation === 2 && $$('.citation-btn')[1].getAttribute('aria-pressed') === 'true';`));
    }
    await D(`setQ(${JSON.stringify(kb41.question)}); $('#askBtn').click();`); await sleep(1700);
    await shot(`S04_fallback_${tag}`);
    { const o = await D(PANEL_OVERFLOW); check(`${label}: D07 no panel overflow after insufficient evidence`, o.length === 0, o.join(' | '));
      check(`${label}: D08 metric reads Questions processed = 2`, (await D(`const m=$$('#metrics .metric')[3]; return m.querySelector('dt').textContent + '=' + m.querySelector('dd').textContent;`)) === 'Questions processed=2'); }
    check(`${label}: insufficient-evidence state visible above composer`, await D(`const t=$$('.turn'); const r=t[t.length-1].querySelector('.fallback-card').getBoundingClientRect(), c=$('.composer').getBoundingClientRect(); return r.top >= 0 && r.bottom <= c.top;`));
    if (narrow) {
      await D(`$('#evidenceToggle').click();`); await sleep(350);
      await shot(`S04b_evidence_empty_${tag}`);
      check(`${label}: evidence drawer shows no-sources state for fallback`, await D(`return $('#inspectorBody').textContent.includes('No supporting sources');`));
      await D(`$('#drawerBackdrop').click();`); await sleep(350);
      check(`${label}: backdrop tap closes drawer`, await D(`return !$('#inspector').classList.contains('open') && $('#drawerBackdrop').hidden;`));
    }
  }

  // ---------------- state preservation across drawers + resizing through all viewports
  await viewport(390, 844, true); await load();
  await D(`$('#consent').click(); $('#loadBtn').click();`); await sleep(1300);
  await D(`setQ(${JSON.stringify(kb3.question)}); $('#askBtn').click();`); await sleep(1700);
  await D(`$$('.citation-btn')[1].click();`); await sleep(300);
  await key('Escape', 'Escape', 27); await sleep(300);
  await D(`setQ('unsent draft');`);
  await D(`$('#kbToggle').click();`); await sleep(300); await D(`$('#kbClose').click();`); await sleep(300);
  await D(`$('#kbToggle').click();`); await sleep(300);
  for (const [w, h, mob] of [[768, 1024, true], [1440, 900, false], [1280, 800, false], [390, 844, true]]) { await viewport(w, h, mob); await sleep(350); }
  const kept = await D(`const s = window.__prototype.state; return { draft: $('#question').value, history: s.history.length, sel: s.selected, index: !!s.index, consent: s.consent, kbOpen: s.kbOpen, inert: $('#workspace').inert, backdrop: $('#drawerBackdrop').hidden };`);
  check('state preserved across drawers + resizes (draft, conversation, index, citation)', kept.draft === 'unsent draft' && kept.history === 1 && kept.sel && kept.sel.citation === 2 && kept.index && kept.consent, JSON.stringify(kept));
  check('resize across breakpoint closes drawers and never leaves page inert', !kept.kbOpen && !kept.inert && kept.backdrop, JSON.stringify(kept));

  check('review screenshots saved (11, viewport-only)', reviewSaved.length === 11, reviewSaved.join(', '));
  check('page never scrolls: header stays at top on every screenshot', pageScrollFails.length === 0, pageScrollFails.join(', '));
  const external = requests.filter((u) => !u.startsWith('file://') && !u.startsWith('data:') && u !== 'about:blank');
  check('no external network requests', external.length === 0, external.join(', '));
  check('no console errors', consoleErrors.length === 0, consoleErrors.join(' | '));
} catch (e) { check('test harness error', false, String(e && e.stack || e)); }
finally {
  try { ws && ws.close(); } catch {}
  edge.kill(); await sleep(800); try { rmSync(profile, { recursive: true, force: true }); } catch {}
  const failed = results.filter((r) => !r.ok);
  writeFileSync(join(outDir, 'results.json'), JSON.stringify({ results, requests: requests.length }, null, 1));
  console.log(`\n${results.length - failed.length}/${results.length} checks passed`);
  process.exit(failed.length ? 1 : 0);
}
