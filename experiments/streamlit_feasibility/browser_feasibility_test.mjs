// M3.3.1A Streamlit Option C (refined) - real-browser checks against the experiment server (simulated data, no AI).
// No dependencies: Node 22+ built-in fetch/WebSocket; Edge/Chrome via the Chrome DevTools Protocol; throwaway profile.
// Usage: start the experiment (see README.md), then from the repository root:
//   node experiments/streamlit_feasibility/browser_feasibility_test.mjs
// Env: APP_URL (default http://localhost:8502), BROWSER_PATH, CDP_PORT (default 9341), SCREENSHOT_DIR (default ./screenshots/refined)
// Required screenshots are taken at the page's NATIVE scroll position (no artificial scrolling); extra views are named *_scrolled.
// "PASS/FAIL" lines are requirements; "OBS" lines are measurements reported as observations.
import { spawn } from 'node:child_process';
import { mkdtempSync, writeFileSync, rmSync, mkdirSync, existsSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const root = resolve(here, '..', '..');
const APP = process.env.APP_URL || 'http://localhost:8502';
const outDir = resolve(process.env.SCREENSHOT_DIR || join(here, 'screenshots', 'd09'));
mkdirSync(outDir, { recursive: true });
const BROWSER = [process.env.BROWSER_PATH, 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
  'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe', 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome', '/usr/bin/chromium'].filter(Boolean).find((p) => existsSync(p));
if (!BROWSER) { console.error('No Edge/Chrome found; set BROWSER_PATH'); process.exit(2); }
const PORT = Number(process.env.CDP_PORT || 9341);
const profile = mkdtempSync(join(tmpdir(), 'st-feas-'));
const browser = spawn(BROWSER, ['--headless=new', `--remote-debugging-port=${PORT}`, `--user-data-dir=${profile}`, '--no-first-run',
  '--no-default-browser-check', '--disable-extensions', '--disable-background-networking', '--disable-component-update', '--disable-sync', 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let ws, seq = 0; const pending = new Map();
const send = (m, p = {}) => new Promise((res, rej) => { const id = ++seq; pending.set(id, { res, rej }); ws.send(JSON.stringify({ id, method: m, params: p })); });
const results = []; const obs = [];
const check = (name, ok, detail = '') => { results.push({ name, ok: !!ok, detail }); console.log((ok ? 'PASS ' : 'FAIL ') + name + (detail ? '  -- ' + detail : '')); };
const note = (name, value) => { obs.push({ name, value }); console.log('OBS  ' + name + ': ' + (typeof value === 'string' ? value : JSON.stringify(value))); };
const requests = []; const consoleErrors = [];
const raw = readFileSync(join(root, 'prototype', 'js', 'mock-data.js'), 'utf8');
const DATA = JSON.parse(raw.slice(raw.indexOf('{'), raw.lastIndexOf('}') + 1));
const S = DATA.strings, KB3 = DATA.scenarios.find((s) => s.id === 'KB-003'), KB41 = DATA.scenarios.find((s) => s.id === 'KB-041');
const EX2 = KB3.retrieved.find((r) => r.n === 2), Q3 = KB3.question, Q41 = KB41.question;
const LIMIT = 'Questions are limited to 1,500 characters.';

const HELPERS = `const $ = (s, r = document) => r.querySelector(s); const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const vis = (e) => { if (!e) return false; const r = e.getBoundingClientRect(); const cs = getComputedStyle(e); return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none' && !e.closest('[hidden]'); };
  const inView = (e) => { if (!vis(e)) return false; const r = e.getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight && r.left >= 0 && r.right <= innerWidth; };
  const key = (k) => $('.st-key-' + k); const btnOf = (k) => $('.st-key-' + k + ' button');
  const ta = () => $('[data-testid="stChatInputTextArea"]');
  const metric = (label) => { const p = $$('.st-key-kb_metrics p').find((x) => x.innerText.startsWith(label + ':')); return p ? p.innerText.slice(label.length + 1).trim() : null; };
  const instr = () => (key('instrumentation') || document.body).textContent;
  const calls = () => Number((/simulated_processing_calls=(\\d+)/.exec(instr()) || [0, -1])[1]);
  const visText = () => document.body.innerText;
  const countVis = (s) => visText().split(s).length - 1;
  const dlg = () => $('[role="dialog"]');
  const desc = (a) => a ? ((a.getAttribute('aria-label') || a.innerText || a.getAttribute('data-testid') || a.tagName) + '').trim().replace(/\\s+/g, ' ').slice(0, 40) + (a.closest('[role="dialog"]') ? ' [dialog]' : '') : 'none';`;
const D = async (expr) => { const r = await send('Runtime.evaluate', { expression: `(() => { ${HELPERS} ${expr} })()`, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) throw new Error(expr.slice(0, 80) + ' :: ' + JSON.stringify(r.exceptionDetails.exception && r.exceptionDetails.exception.description)); return r.result.value; };
const waitFor = async (expr, ms = 15000) => { const t0 = Date.now(); while (Date.now() - t0 < ms) { try { if (await D(`return !!(${expr});`)) { await sleep(250); return true; } } catch {} await sleep(150); } return false; };
const TXT = { Enter: '\r', ' ': ' ' };
const keyPress = async (k, code, vk, modifiers = 0) => { await send('Input.dispatchKeyEvent', { type: 'keyDown', key: k, code, windowsVirtualKeyCode: vk, modifiers, ...(TXT[k] ? { text: TXT[k] } : {}) }); await send('Input.dispatchKeyEvent', { type: 'keyUp', key: k, code, windowsVirtualKeyCode: vk, modifiers }); };
const typeInComposer = async (text) => { await D(`ta().focus();`); await keyPress('a', 'KeyA', 65, 2); await keyPress('Backspace', 'Backspace', 8); if (text) await send('Input.insertText', { text }); await sleep(150); };
const submit = async () => { await D(`ta().focus();`); await keyPress('Enter', 'Enter', 13); };
const realClick = async (expr) => { const c = await D(`const e = ${expr}; if (!e) return null; const r = e.getBoundingClientRect(); const dock = $('[data-testid="stBottom"]'); const lim = dock && !e.closest('[data-testid="stSidebar"]') ? dock.getBoundingClientRect().top : innerHeight; if (r.top < 0 || r.bottom > lim) { e.scrollIntoView({ block: 'center' }); } const q = e.getBoundingClientRect(); return [q.left + q.width / 2, q.top + q.height / 2];`);
  if (!c) throw new Error('realClick: not found ' + expr); for (const type of ['mousePressed', 'mouseReleased']) await send('Input.dispatchMouseEvent', { type, x: c[0], y: c[1], button: 'left', clickCount: 1 }); await sleep(120); };
const clickKey = (k) => D(`const b = btnOf('${k}'); if (!b) throw new Error('no button ${k}'); b.click(); return true;`);
const keyActivate = async (k) => { await D(`btnOf('${k}').focus({ preventScroll: true });`); await keyPress('Enter', 'Enter', 13); };
const axName = async (expr) => { const r = await send('Runtime.evaluate', { expression: `(() => { ${HELPERS} return ${expr}; })()` }); if (!r.result.objectId) return null; const ax = await send('Accessibility.getPartialAXTree', { objectId: r.result.objectId, fetchRelatives: false }); const n = (ax.nodes || []).find((x) => !x.ignored) || ax.nodes[0]; return n && n.name ? n.name.value : ''; };
const shot = async (name) => { const r = await send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false }); writeFileSync(join(outDir, name + '.png'), Buffer.from(r.data, 'base64')); };
const viewport = (w, h) => send('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile: w < 1000 });
const sidebarOpen = () => D(`const s = $('[data-testid="stSidebar"]'); if (!s) return false; const r = s.getBoundingClientRect(); return r.right > 40 && r.width > 100 && getComputedStyle(s).visibility !== 'hidden';`);
const toggleSidebar = async (open) => { if ((await sidebarOpen()) === open) return true;
  await D(`const b = ${open ? `$('[data-testid="stExpandSidebarButton"]')` : `$('[data-testid="stSidebarCollapseButton"] button')`}; if (b) b.click();`); await sleep(650); return (await sidebarOpen()) === open; };
const scrollerTop = () => D(`const s = $('[data-testid="stAppScrollToBottomContainer"]'); return s ? Math.round(s.scrollTop) : -1;`);

const CONTRAST = `const P = (c) => (c.match(/[\\d.]+/g) || [0,0,0,0]).map(Number);
  const lin = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
  const L = (c) => 0.2126 * lin(c[0]) + 0.7152 * lin(c[1]) + 0.0722 * lin(c[2]);
  const bgOf = (e) => { const ls = []; for (let n = e; n && n.nodeType === 1; n = n.parentElement) { const v = P(getComputedStyle(n).backgroundColor); const a = v.length > 3 ? v[3] : 1; if (a > 0) { ls.push([v[0], v[1], v[2], a]); if (a >= 1) break; } } let rgb = [255, 255, 255]; for (const l of ls.reverse()) rgb = rgb.map((c, i) => l[i] * l[3] + c * (1 - l[3])); return rgb; };
  const opac = (e) => { let o = 1; for (let n = e; n && n.nodeType === 1; n = n.parentElement) o *= parseFloat(getComputedStyle(n).opacity); return o; };
  const ratio = (a, b) => { const x = L(a), y = L(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  const fails = []; let n = 0;
  for (const e of $$('body *')) { const r = e.getBoundingClientRect(); if (!vis(e) || r.bottom < 0 || r.top > innerHeight || e.closest('button:disabled, textarea:disabled, [aria-disabled="true"], [disabled]')) continue;
    if (e.closest('[data-testid="stIconMaterial"], [data-testid="stSidebarCollapsedControl"]')) continue;            // icon ligatures are glyphs, not text
    if (![...e.childNodes].some((c) => c.nodeType === 3 && c.textContent.trim())) continue;
    const cs = getComputedStyle(e); const bg = bgOf(e); const f = P(cs.color); const fa = (f.length > 3 ? f[3] : 1) * opac(e); const fg = [0, 1, 2].map((i) => f[i] * fa + bg[i] * (1 - fa));
    const size = parseFloat(cs.fontSize), need = size >= 24 || (size >= 18.66 && parseInt(cs.fontWeight, 10) >= 700) ? 3 : 4.5; const q = ratio(fg, bg); n++;
    if (q < need) fails.push('"' + e.textContent.trim().slice(0, 30) + '" ' + q.toFixed(2)); }
  return { n, fails: [...new Set(fails)] };`;
const OVERFLOW = `const out = []; const W = innerWidth;
  if (document.documentElement.scrollWidth > document.documentElement.clientWidth + 1) out.push('page scrollWidth ' + document.documentElement.scrollWidth);
  for (const e of $$('main *, [role="dialog"] *')) { const r = e.getBoundingClientRect(); if (!vis(e) || r.width === 0) continue; if (r.right > W + 1) { out.push((e.getAttribute('data-testid') || e.className || e.tagName).toString().slice(0, 40) + ' right=' + Math.round(r.right)); if (out.length > 6) break; } }
  return out;`;
// visible bordered boxes with no text and no controls (e.g. a hidden column's border)
const EMPTY_BORDERS = `return $$('main *').filter((e) => { if (!vis(e) || e.closest('[inert]')) return false; const cs = getComputedStyle(e); const r = e.getBoundingClientRect();
  return parseFloat(cs.borderTopWidth) >= 1 && cs.borderTopStyle !== 'none' && r.height > 16 && r.width > 40 && !e.innerText.trim() && !e.querySelector('button, input, textarea, svg, img, [role]'); })
  .map((e) => (e.getAttribute('data-testid') || '-') + ' in ' + (e.parentElement.getAttribute('data-testid') || '-') + ' ' + Math.round(e.getBoundingClientRect().height) + 'px ' + getComputedStyle(e).position + ' ' + e.outerHTML.slice(0, 140)).slice(0, 5);`;
// nested scroll areas between an element and the page scroller / dialog
const NESTED_SCROLL = (sel, allowed = 0) => `const e = ${sel}; const out = []; for (let n = e.parentElement; n; n = n.parentElement) { const t = n.getAttribute('data-testid'); if (n.tagName === 'MAIN' || n.getAttribute('role') === 'dialog' || n === document.body) break;
  const cs = getComputedStyle(n); if (/(auto|scroll|hidden)/.test(cs.overflowY) && n.scrollHeight > n.clientHeight + 2) out.push((t || n.className || n.tagName).toString().slice(0, 40) + ' ' + n.clientHeight + '/' + n.scrollHeight); } return out.length > ${allowed} ? out : [];`;
const OVERLAP = `const isect = (a, b) => a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1;
  const targets = [...$$('[data-testid="stAlertContentWarning"]').filter(vis), ...$$('[class*="st-key-answer_"], [class*="st-key-fallback_"]').filter(vis)];
  const others = [...$$('.st-key-suggestions button'), ...$$('.st-key-evidence_panel').filter(vis), $('[data-testid="stChatInput"]')].filter((e) => e && vis(e));   // in-flow elements: must never overlap
  const out = []; for (const n of targets) for (const o of others) if (isect(n.getBoundingClientRect(), o.getBoundingClientRect())) out.push((o.innerText || o.getAttribute('data-testid') || o.className).toString().trim().slice(0, 30));
  return [...new Set(out)];`;
// docked composer: content scrolls beneath it; every answer notice must be scrollable to a position fully above the dock
const DOCK_REACH = `const main = $('main'), dock = $('[data-testid="stBottom"]'); if (!dock) return { ok: true, behind: [] };
  const notices = $$('[data-testid="stAlertContentWarning"]').filter(vis).filter((n) => n.innerText.includes(${JSON.stringify(S.answer_notice.slice(0, 30))}));
  const behind = notices.filter((n) => n.getBoundingClientRect().bottom > dock.getBoundingClientRect().top + 1).length;   // at the current (native) position
  const saved = main.scrollTop; let ok = true;
  for (const n of notices) { main.scrollTop += n.getBoundingClientRect().bottom - (dock.getBoundingClientRect().top - 12); const r = n.getBoundingClientRect(); if (r.bottom > dock.getBoundingClientRect().top + 1 || r.top < main.getBoundingClientRect().top - 1) ok = false; }
  main.scrollTop = saved; return { ok, behind, total: notices.length };`;
// D09: composer, suggestions and guidance contained in the research column; never under the evidence column
const D09 = `const R = key('research_panel'), E = key('evidence_panel'), C = $('[data-testid="stChatInput"]');
  if (!R || !C) return { ok: false, why: 'missing research panel or composer' };
  const rr = R.getBoundingClientRect(), cr = C.getBoundingClientRect(), inside = (b) => b.left >= rr.left - 1 && b.right <= rr.right + 1;
  const items = [C, ...$$('.st-key-suggestions button'), $$('[data-testid="stCaptionContainer"]').find((x) => x.innerText.includes('Questions are limited to 1,500 characters.'))].filter(Boolean);
  const outside = items.filter((e) => vis(e) && !inside(e.getBoundingClientRect())).map((e) => (e.innerText || e.getAttribute('data-testid')).slice(0, 24));
  const er = E && vis(E) ? E.getBoundingClientRect() : null;
  const underEvidence = !!er && cr.right > er.left + 1 && cr.left < er.right - 1;
  const h1 = $$('h1').find((x) => x.innerText.includes('Policy research')); const hl = h1 ? h1.getBoundingClientRect().left : null;
  let docked = false; for (let n = C; n; n = n.parentElement) { const ps = getComputedStyle(n).position; if (ps === 'fixed' || ps === 'sticky') docked = true; }
  return { ok: outside.length === 0 && !underEvidence, outside, underEvidence, padLeft: Math.round(cr.left - rr.left), padRight: Math.round(rr.right - cr.right),
    alignedWithTitle: hl === null ? null : Math.abs(cr.left - hl) <= 2, docked, bottomDock: !!$('[data-testid="stBottom"]') && vis($('[data-testid="stBottom"]')) };`;
const TARGETS = `const pick = { 'citation [1]': btnOf('cite_1_1') || null, 'small-screen citation [1]': btnOf('mcite_1_1'), 'inspector source button': $('[class*="st-key-src_"] button'),
    'Back to answer': btnOf('dlg_back'), 'dialog Close': dlg() && $$('button', dlg()).find((b) => /close/i.test(b.getAttribute('aria-label') || '')),
    'Load / Already indexed': btnOf('load_btn'), 'Clear index': btnOf('clear_btn'), 'suggestion': btnOf('sugg_0'),
    'composer send': $('[data-testid="stChatInputSubmitButton"]'), 'sidebar toggle': $('[data-testid="stExpandSidebarButton"]') || $('[data-testid="stSidebarCollapseButton"] button'),
    'consent checkbox row': $('.st-key-consent label') };
  const sb = $('[data-testid="stSidebar"]'); const sr = sb && sb.getBoundingClientRect(); const sbOpen = !!sr && sr.right > 40 && sr.width > 100;
  const out = {}; for (const [k, e] of Object.entries(pick)) { if (e && vis(e) && (sbOpen || !e.closest('[data-testid="stSidebar"]'))) { const r = e.getBoundingClientRect(); out[k] = Math.round(r.width) + 'x' + Math.round(r.height); } } return out;`;

async function load(variant, w, h, extra = '') {
  await viewport(w, h);
  await send('Storage.clearDataForOrigin', { origin: APP, storageTypes: 'all' });
  await send('Page.navigate', { url: `${APP}/?variant=${variant}${extra}` });
  const ok = await waitFor(`ta() && metric('Questions processed') !== null`, 30000);
  await sleep(1200); return ok;      // let the native scroll-to-bottom behaviour settle
}
async function common(tag, stage) {
  const o = await D(OVERFLOW); check(`${tag}: no horizontal overflow (${stage})`, o.length === 0, o.join(' | '));
  const e = await D(EMPTY_BORDERS); check(`${tag}: no empty bordered boxes (${stage})`, e.length === 0, e.join(' | '));
  check(`${tag}: exactly one composer (${stage})`, await D(`return $$('[data-testid="stChatInputTextArea"]').length === 1;`));
  const cut = await D(`return $$('main button, [role="dialog"] button').filter((b) => vis(b) && !b.closest('[inert]')).filter((b) => [b, ...b.querySelectorAll('*')].some((x) => x.scrollWidth > x.clientWidth + 1 && getComputedStyle(x).overflow !== 'visible')).map((b) => b.innerText.trim().slice(0, 30));`);
  check(`${tag}: no truncated button labels (${stage})`, cut.length === 0, cut.join(' | '));
}

async function flowC(w, h, label) {
  const tag = `C_${label}_${w}x${h}`; const narrow = w <= 1100, phone = w <= 640;
  check(`${tag}: app loads`, await load('C', w, h));
  // ---- F01 initial viewport, native position
  const f01 = await D(`return { brand: inView(key('brand')), title: inView($$('h1').find((x) => x.innerText.includes('Policy research'))), evidence: inView($$('h3').find((x) => x.innerText.includes('Evidence inspector'))),
    oversight: inView($$('[data-testid="stAlertContentWarning"]').find((x) => x.innerText.includes(${JSON.stringify(S.notice.slice(0, 30))}))), experiment: inView($$('main span, main p').filter(vis).find((x) => x.innerText.includes('Technical feasibility experiment — simulated data') && x.scrollWidth <= x.clientWidth + 1)) };`);
  note(`${tag} F01 initial viewport (in view)`, { ...f01, autoScrolledPx: await scrollerTop() });
  if (!narrow) check(`${tag}: F01 initial viewport shows brand, title, evidence heading and safety notices`, f01.brand && f01.title && f01.evidence && f01.oversight && f01.experiment, JSON.stringify(f01));
  await shot(`${label}-${w}x${h}_01_initial`);
  { const c = await D(CONTRAST); check(`${tag}: text contrast >= 4.5:1 (3:1 large) on the initial screen (incl. brand bar)`, c.fails.length === 0, c.n + ' text elements; ' + c.fails.slice(0, 8).join(' | ')); }
  if (phone) {   // native scroll-to-bottom hides the top on phones: labelled extra view of the top of the page
    await D(`$('main').scrollTop = 0;`); await sleep(400);
    { const c = await D(CONTRAST); check(`${tag}: text contrast at the top of the page (brand bar, notices)`, c.fails.length === 0, c.n + ' text elements; ' + c.fails.slice(0, 8).join(' | ')); }
    note(`${tag} top of page after manual scroll (in view)`, await D(`return { brand: inView(key('brand')), title: inView($$('h1').find((x) => x.innerText.includes('Policy research'))) };`));
    await shot(`${label}-${w}x${h}_01_initial_top_scrolled`);
  }
  check(`${tag}: D08 "Questions processed" readable, no "Questions answered"`, await D(`return metric('Questions processed') === '0' && !visText().includes('Questions answered') && $$('.st-key-kb_metrics p').every((p) => p.scrollWidth <= p.clientWidth + 1);`));
  check(`${tag}: D04 guidance visible`, await D(`return visText().includes(${JSON.stringify(LIMIT)});`));
  await common(tag, 'initial');
  check(`${tag}: before loading - Load and composer disabled`, await D(`return btnOf('load_btn').disabled && ta().disabled;`));
  check(`${tag}: knowledge base sidebar reachable`, await toggleSidebar(true));
  await realClick(`$('.st-key-consent label')`);
  check(`${tag}: consent enables "Load knowledge base"`, await waitFor(`!btnOf('load_btn').disabled && btnOf('load_btn').innerText.includes('Load knowledge base')`));
  await clickKey('load_btn');
  check(`${tag}: D01 valid index -> "Already indexed" disabled`, await waitFor(`btnOf('load_btn').innerText.includes('Already indexed') && btnOf('load_btn').disabled`));
  note(`${tag} touch targets with sidebar open (WxH px)`, await D(TARGETS));
  check(`${tag}: F04 metrics 5 / 27 / 27 / 0 all readable`, await D(`return [metric('Documents'), metric('Pages'), metric('Text chunks'), metric('Questions processed')].join('/') === '5/27/27/0';`));
  check(`${tag}: F03 ready state with 5 documents / 27 pages / 27 text chunks + simulated-indexing note`, await D(`const r = key('state_ready'); return !!r && ['5 documents', '27 pages', '27 text chunks', 'Simulated indexing'].every((s) => r.innerText.includes(s));`));
  if (narrow) await toggleSidebar(false);
  await waitFor(`!ta().disabled`); await sleep(900);
  if (label === 'desktop' || label === 'mobile') await shot(`${label}-${w}x${h}_02_ready`);
  await common(tag, 'ready');
  // ---- D04
  const c0 = await D(`return calls();`);
  await typeInComposer('   '); await submit(); await sleep(1200);
  check(`${tag}: D04 whitespace-only never reaches processing`, (await D(`return calls();`)) === c0);
  await typeInComposer(''); await submit(); await sleep(800);
  check(`${tag}: D04 empty never reaches processing`, (await D(`return calls();`)) === c0);
  await typeInComposer('y'.repeat(1600)); const pasteLen = await D(`return ta().value.length;`);
  await typeInComposer('y'.repeat(1490)); for (let i = 0; i < 20; i++) await send('Input.insertText', { text: 'z' }); await sleep(150);
  const typedLen = await D(`return ta().value.length;`);
  note(`${tag} D04 over-limit paste (1,600 chars) -> composer length`, pasteLen);
  check(`${tag}: D04 typing stops at 1,500; nothing over the limit can be entered`, typedLen === 1500 && pasteLen <= 1500, `typed ${typedLen}, paste ${pasteLen}`);
  await typeInComposer('');
  await clickKey('sugg_0');
  check(`${tag}: suggestion fills composer, not submitted`, await waitFor(`ta().value === ${JSON.stringify(Q3)}`) && (await D(`return metric('Questions processed') === '0' && calls() === ${c0};`)));
  await submit();
  check(`${tag}: archived KB-003 answer shown (exact text)`, await waitFor(`key('answer_1') && key('answer_1').innerText.trim() === ${JSON.stringify(KB3.answer)}`));
  await sleep(900);
  check(`${tag}: D03 "INR 3,500" bold`, await D(`const s = key('answer_1').querySelector('strong'); return !!s && /^INR.3,500$/u.test(s.textContent);`));
  check(`${tag}: answer notice visible once; citation notice ${phone ? 'not in page (dialog only)' : 'visible once'}`,
    await D(`return countVis(${JSON.stringify(S.answer_notice)}) === 1 && countVis(${JSON.stringify(S.citation_notice)}) === ${phone ? 0 : 1};`));
  { const ov = await D(OVERLAP); check(`${tag}: no in-page element overlaps the answer or notices (geometry)`, ov.length === 0, ov.join(' | ')); }
  { const dr = await D(DOCK_REACH); note(`${tag} answer notices partly behind the docked composer at the native position`, dr.behind + ' of ' + dr.total);
    check(`${tag}: every answer notice can be scrolled fully above the docked composer`, dr.ok, JSON.stringify(dr)); }
  await common(tag, 'answer');
  { const d = await D(D09); note(`${tag} D09 composer geometry`, d);
    check(`${tag}: D09 composer, suggestions and guidance inside the research column; not under the evidence column`, d.ok, JSON.stringify(d));
    check(`${tag}: D09 composer aligned with the workspace content edge (title)`, d.alignedWithTitle === true, JSON.stringify(d)); }
  note(`${tag} focus after keyboard submission`, await D(`return desc(document.activeElement);`));
  note(`${tag} touch targets (WxH px)`, await D(TARGETS));
  const ct = await D(CONTRAST); check(`${tag}: text contrast >= 4.5:1 (3:1 large) in viewport`, ct.fails.length === 0, ct.n + ' text elements; ' + ct.fails.slice(0, 8).join(' | '));
  if (phone) {
    await shot(`${label}-${w}x${h}_03_research_workspace`);
    check(`${tag}: desktop citation row + evidence panel hidden, small-screen row shown (no empty border)`, await D(`return !vis(btnOf('cite_1_2')) && !vis(key('evidence_panel')) && vis(btnOf('mcite_1_2'));`));
    note(`${tag} accessible name of small-screen citation (AX tree)`, await axName(`btnOf('mcite_1_2')`));
    await typeInComposer('draft kept through the dialog');
    const before = await D(`return [calls(), metric('Questions processed')].join('/');`);
    // ---- F10 keyboard activation of the evidence dialog
    await keyActivate('mcite_1_2');
    check(`${tag}: F10 keyboard Enter on citation [2] opens the evidence dialog`, await waitFor(`dlg() && key('excerpt_d') && key('excerpt_d').innerText.trim() === ${JSON.stringify(EX2.excerpt)}`, 8000));
    await sleep(400);
    check(`${tag}: F10 initial focus moves into the dialog`, await D(`return !!dlg() && dlg().contains(document.activeElement);`), await D(`return desc(document.activeElement);`));
    note(`${tag} F10 dialog semantics`, await D(`const d = dlg(); return { role: d.getAttribute('role'), ariaModal: d.getAttribute('aria-modal'), labelled: !!d.getAttribute('aria-labelledby'), name: (document.getElementById(d.getAttribute('aria-labelledby')) || {}).innerText };`));
    await shot(`${label}-${w}x${h}_03b_evidence_access`);
    const trail = []; for (let i = 0; i < 10; i++) { await keyPress('Tab', 'Tab', 9); trail.push(await D(`return dlg() && dlg().contains(document.activeElement);`)); }
    const back = []; for (let i = 0; i < 5; i++) { await keyPress('Tab', 'Tab', 9, 8); back.push(await D(`return dlg() && dlg().contains(document.activeElement);`)); }
    check(`${tag}: F10 Tab (10x) and Shift+Tab (5x) stay inside the dialog`, trail.every(Boolean) && back.every(Boolean), JSON.stringify({ trail, back }));
    check(`${tag}: F10 background blocked while open (hit test lands on dialog/backdrop)`, await D(`const e = document.elementFromPoint(4, innerHeight / 2); return !!e && (!!e.closest('[role="dialog"]') || !$('main').contains(e));`));
    check(`${tag}: F05 full excerpt + file + page + citation notice + developer details reachable in dialog`, await D(`const d = dlg(); return d.innerText.includes(${JSON.stringify(EX2.excerpt.slice(-40))}) && d.innerText.includes('motor_policy_schedule.pdf') && d.innerText.includes('Page 2') && d.innerText.includes(${JSON.stringify(S.citation_notice)}) && d.innerText.includes('Developer details');`));
    { const ns = await D(NESTED_SCROLL(`key('excerpt_d')`, 1)); check(`${tag}: F05 only the dialog's own scroll body around the excerpt (no nested area)`, ns.length === 0, ns.join(' | ')); }
    note(`${tag} background citation while dialog open (AX name; empty = hidden from assistive tech)`, await axName(`btnOf('mcite_1_2')`));
    note(`${tag} accessible names (AX tree)`, { back: await axName(`btnOf('dlg_back')`), close: await axName(`$$('button', dlg()).find((b) => /close/i.test(b.getAttribute('aria-label') || ''))`) });
    note(`${tag} touch targets in dialog (WxH px)`, await D(TARGETS));
    // Escape
    await keyPress('Escape', 'Escape', 27);
    check(`${tag}: F10 Escape closes the dialog`, await waitFor(`!dlg()`, 6000));
    note(`${tag} F10 focus after Escape`, await D(`return desc(document.activeElement);`));
    // native Close by keyboard
    await keyActivate('mcite_1_2'); await waitFor(`dlg()`, 8000); await sleep(400);
    await D(`$$('button', dlg()).find((b) => /close/i.test(b.getAttribute('aria-label') || '')).focus();`); await keyPress('Enter', 'Enter', 13);
    check(`${tag}: F10 native Close (keyboard) closes the dialog`, await waitFor(`!dlg()`, 6000));
    const afterClose = await D(`return desc(document.activeElement);`); note(`${tag} F10 focus after native Close`, afterClose);
    check(`${tag}: F10 focus returns to the originating citation after Close`, /\[2\]/.test(afterClose) && !afterClose.includes('[dialog]'), afterClose);
    // Back to answer by keyboard
    await keyActivate('mcite_1_2'); await waitFor(`dlg()`, 8000); await sleep(400);
    await keyActivate('dlg_back');
    check(`${tag}: F09 "Back to answer" closes the dialog`, await waitFor(`!dlg()`, 6000));
    note(`${tag} F09 focus after Back to answer`, await D(`return desc(document.activeElement);`));
    check(`${tag}: F09 no submission or processing; history, selection, index and draft preserved`,
      await D(`return [calls(), metric('Questions processed')].join('/') === ${JSON.stringify(before)} && btnOf('mcite_1_2').innerText.includes('(selected)') && btnOf('load_btn').innerText.includes('Already indexed') && ta().value === 'draft kept through the dialog';`),
      await D(`return [calls(), metric('Questions processed'), ta().value.slice(0, 30)].join(' / ');`));
  } else {
    await keyActivate('cite_1_2');
    check(`${tag}: citation [2] (keyboard) shows exact excerpt in the evidence column`, await waitFor(`key('excerpt_p') && key('excerpt_p').innerText.trim() === ${JSON.stringify(EX2.excerpt)}`));
    check(`${tag}: selected state in text, not colour only`, await D(`return btnOf('cite_1_2').innerText.includes('(selected)') && btnOf('cite_1_2').getAttribute('kind') === 'primary';`));
    await sleep(900);
    const evIn = await D(`const e = key('excerpt_p'); const r = e.getBoundingClientRect(); return r.top < innerHeight && r.bottom > 0;`);
    note(`${tag} excerpt visible at native position after citation click`, evIn);
    if (label === 'tablet') await shot(`${label}-${w}x${h}_03_research_workspace`);
    else await shot(`${label}-${w}x${h}_03_answer_evidence`);
    if (label === 'tablet') { await shot(`${label}-${w}x${h}_03b_evidence_access`); }
    if (!evIn) { await D(`key('excerpt_p').scrollIntoView({ block: 'start' });`); await sleep(300); await shot(`${label}-${w}x${h}_03_answer_evidence_scrolled`); }
    await realClick(`$('.st-key-evidence_panel [data-testid="stExpander"] summary')`); await sleep(500);
    { const ns = await D(NESTED_SCROLL(`key('excerpt_p')`)); check(`${tag}: F05 no nested scroll area around the excerpt`, ns.length === 0, ns.join(' | ')); }
    check(`${tag}: F05 excerpt, file, page, citation notice and developer details reachable`, await D(`const p = key('evidence_panel'); return p.innerText.includes(${JSON.stringify(EX2.excerpt.slice(-40))}) && p.innerText.includes('motor_policy_schedule.pdf') && p.innerText.includes('Page 2') && p.innerText.includes(${JSON.stringify(S.citation_notice)}) && $$('.st-key-evidence_panel [data-testid="stExpanderDetails"]').some((d) => d.innerText.includes(${JSON.stringify(KB3.retrieved[3].excerpt.slice(0, 40))}));`));
    note(`${tag} accessible names (AX tree)`, { citation: await axName(`btnOf('cite_1_2')`), send: await axName(`$('[data-testid="stChatInputSubmitButton"]')`) });
    if (label === 'tablet') {
      const wClosed = await D(`return [key('answer_1').getBoundingClientRect().width, key('excerpt_p').getBoundingClientRect().width].map(Math.round);`);
      await toggleSidebar(true);
      const wOpen = await D(`const s = $('[data-testid="stSidebar"]').getBoundingClientRect(); const a = key('answer_1').getBoundingClientRect(); return [Math.round(a.width), Math.round(key('excerpt_p').getBoundingClientRect().width), Math.round(s.width), a.left < s.right ? 'sidebar overlays content' : 'content pushed'];`);
      note(`${tag} F07 widths [answer, excerpt] sidebar closed`, wClosed); note(`${tag} F07 widths [answer, excerpt, sidebar, mode] sidebar open`, wOpen);
      await toggleSidebar(false);
    }
  }
  // ---- insufficient evidence + older answer
  await typeInComposer(Q41); await submit();
  check(`${tag}: KB-041 insufficient evidence state`, await waitFor(`key('fallback_2') && key('fallback_2').innerText.includes(${JSON.stringify(S.fallback)}) && !btnOf('cite_2_1')`));
  check(`${tag}: D08 answer + insufficient evidence = 2 Questions processed`, await waitFor(`metric('Questions processed') === '2'`));
  check(`${tag}: no earlier evidence shown for the insufficient-evidence result`, await D(`return document.body.textContent.includes('No supporting sources') && !key('excerpt_p');`));
  await sleep(900);
  if (label === 'desktop' || label === 'mobile') await shot(`${label}-${w}x${h}_04_insufficient_evidence`);
  await common(tag, 'insufficient evidence');
  if (phone) { await keyActivate('mcite_1_2'); check(`${tag}: older answer's [2] opens its evidence after the newer answer`, await waitFor(`dlg() && dlg().innerText.includes('Evidence for question 1')`, 8000)); await keyPress('Escape', 'Escape', 27); await waitFor(`!dlg()`, 6000); }
  else { await keyActivate('cite_1_2'); check(`${tag}: older answer's [2] selectable after the newer answer`, await waitFor(`key('excerpt_p') && visText().includes('Evidence for question 1')`)); }
  // ---- mode switch (D01) + draft across sidebar
  await typeInComposer('draft question kept?'); await toggleSidebar(true); if (narrow) await toggleSidebar(false);
  check(`${tag}: draft preserved across sidebar open/close`, await D(`return ta().value === 'draft question kept?';`));
  await toggleSidebar(true);
  await realClick(`$$('[data-testid="stRadio"] label').find((l) => l.innerText.includes('Original synthetic'))`);
  check(`${tag}: D01 mode change clears answers, re-enables Load`, await waitFor(`!key('answer_1') && btnOf('load_btn').innerText.includes('Load knowledge base') && !btnOf('load_btn').disabled && metric('Questions processed') === '0'`));
  if (narrow) await toggleSidebar(false);
}

async function longConversation(w, h, label) {   // D09: composer reachable after a long conversation; notices stay reachable
  const tag = `C_${label}_${w}x${h}_long`;
  await load('C', w, h); await toggleSidebar(true);
  await realClick(`$('.st-key-consent label')`); await waitFor(`!btnOf('load_btn').disabled`); await clickKey('load_btn'); await waitFor(`btnOf('load_btn').disabled`);
  if (w <= 1100) await toggleSidebar(false);
  await waitFor(`!ta().disabled`);
  for (let i = 0; i < 6; i++) { await typeInComposer(i % 2 ? Q41 : Q3); await submit(); await waitFor(`metric('Questions processed') === '${i + 1}'`, 15000); }
  check(`${tag}: 6 archived results processed, 6 answer notices present`, await D(`return metric('Questions processed') === '6' && $$('[data-testid="stAlertContentWarning"]').filter((n) => n.innerText.includes(${JSON.stringify(S.answer_notice.slice(0, 30))})).length === 6;`));
  note(`${tag} composer in view at native position after 6 answers`, await D(`return inView(ta());`));
  check(`${tag}: D09 composer reachable by scrolling and not covered`, await D(`const m = $('main'); m.scrollTop = m.scrollHeight; const r = ta().getBoundingClientRect(); const e = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return r.top >= 0 && r.bottom <= innerHeight && !!e && !!e.closest('[data-testid="stChatInput"]');`));
  check(`${tag}: every answer notice can be scrolled fully into view`, await D(`const m = $('main'); const ns = $$('[data-testid="stAlertContentWarning"]').filter((n) => n.innerText.includes(${JSON.stringify(S.answer_notice.slice(0, 30))}));
    return ns.every((n) => { m.scrollTop += n.getBoundingClientRect().top - m.getBoundingClientRect().top - 20; const r = n.getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight; });`));
  { const d = await D(D09); check(`${tag}: D09 containment holds after a long conversation`, d.ok, JSON.stringify(d)); }
  { const o = await D(OVERFLOW); check(`${tag}: no horizontal overflow after a long conversation`, o.length === 0, o.join(' | ')); }
  { const ov = await D(OVERLAP); check(`${tag}: no in-page overlap after a long conversation`, ov.length === 0, ov.join(' | ')); }
  check(`${tag}: exactly one composer after a long conversation`, await D(`return $$('[data-testid="stChatInputTextArea"]').length === 1;`));
  await typeInComposer(Q3); await submit();
  check(`${tag}: keyboard submission still works at the end of a long conversation`, await waitFor(`metric('Questions processed') === '7'`));
  await sleep(700); await shot(`${label}-${w}x${h}_05_long_conversation`);
}

async function hiddenControls(w, h, label) {   // M3.3.1B: hidden responsive citation rows are not focusable and not duplicated for assistive tech
  const tag = `C_${label}_${w}x${h}_hidden`;
  await load('C', w, h); await toggleSidebar(true);
  await realClick(`$('.st-key-consent label')`); await waitFor(`!btnOf('load_btn').disabled`); await clickKey('load_btn'); await waitFor(`btnOf('load_btn').disabled`);
  if (w <= 1100) await toggleSidebar(false);
  await waitFor(`!ta().disabled`); await typeInComposer(Q3); await submit(); await waitFor(`key('answer_1')`); await sleep(800);
  // accessibility tree: each citation must be exposed exactly once (visible row only)
  const doc = await send('DOM.getDocument', { depth: 0 });
  const axCount = async (name) => { const r = await send('Accessibility.queryAXTree', { nodeId: doc.root.nodeId, accessibleName: name, role: 'button' }); return (r.nodes || []).filter((n) => !n.ignored).length; };
  const c1 = await axCount('[1] Motor Policy Wording, p. 2 (selected)'), c2 = await axCount('[2] Motor Policy Schedule, p. 2');
  check(`${tag}: each citation exposed exactly once in the accessibility tree`, c1 === 1 && c2 === 1, `[1]=${c1}, [2]=${c2}`);
  // keyboard: Tab through the page; no focus stop may land on a hidden-row button, and each citation is reached once per cycle
  await D(`document.activeElement.blur();`);
  const stops = []; for (let i = 0; i < 45; i++) { await keyPress('Tab', 'Tab', 9);
    stops.push(await D(`const a = document.activeElement; const row = a.closest('[class*="st-key-cite_"], [class*="st-key-mcite_"]'); return { hiddenRow: !!row && !vis(a), cite: row ? (a.innerText.trim().startsWith('[2]') ? 2 : 1) : 0, name: desc(a) };`)); }
  const hiddenHits = stops.filter((s) => s.hiddenRow).length;
  const firstCycle = []; const seen = new Set(); for (const s of stops) { if (seen.has(s.name)) break; seen.add(s.name); firstCycle.push(s); }
  check(`${tag}: no keyboard focus on hidden responsive controls`, hiddenHits === 0, `hidden focus stops ${hiddenHits}`);
  check(`${tag}: each citation reached exactly once per Tab cycle`, firstCycle.filter((s) => s.cite === 1).length === 1 && firstCycle.filter((s) => s.cite === 2).length === 1, firstCycle.map((s) => s.name).join(' > ').slice(0, 300));
}

async function uploadsD01() {   // D01: changing the selected uploads invalidates "Already indexed"
  const tag = 'C_desktop_uploads';
  await load('C', 1440, 900); await toggleSidebar(true);
  await realClick(`$('.st-key-consent label')`); await waitFor(`!btnOf('load_btn').disabled`);
  await realClick(`$$('[data-testid="stRadio"] label').find((l) => l.innerText.includes('Upload my own'))`);
  check(`${tag}: upload mode without files -> Index disabled`, await waitFor(`btnOf('load_btn').innerText.includes(${JSON.stringify(DATA.buttons.index)}) && btnOf('load_btn').disabled`));
  await waitFor(`$('[data-testid="stSidebar"] input[type="file"]')`);
  const doc = await send('DOM.getDocument', { depth: -1 }); const q = await send('DOM.querySelector', { nodeId: doc.root.nodeId, selector: '[data-testid="stSidebar"] input[type="file"]' });
  await send('DOM.setFileInputFiles', { nodeId: q.nodeId, files: [join(root, 'data', 'synthetic_motor_policy.pdf')] });
  check(`${tag}: file selected -> Index enabled`, await waitFor(`!btnOf('load_btn').disabled && btnOf('load_btn').innerText.includes(${JSON.stringify(DATA.buttons.index)})`));
  await clickKey('load_btn');
  check(`${tag}: indexed -> "Already indexed" disabled`, await waitFor(`btnOf('load_btn').innerText.includes('Already indexed') && btnOf('load_btn').disabled`));
  await waitFor(`$('[data-testid="stSidebar"] input[type="file"]')`); await sleep(400);
  const q2 = await send('DOM.querySelector', { nodeId: (await send('DOM.getDocument', { depth: -1 })).root.nodeId, selector: '[data-testid="stSidebar"] input[type="file"]' });
  await send('DOM.setFileInputFiles', { nodeId: q2.nodeId, files: [join(root, 'data', 'knowledge_base', 'motor_insurance_faq.pdf')] });
  check(`${tag}: changed uploads -> Index re-enabled + stale warning + composer disabled`, await waitFor(`!btnOf('load_btn').disabled && btnOf('load_btn').innerText.includes(${JSON.stringify(DATA.buttons.index)}) && visText().includes(${JSON.stringify(S.stale)}) && ta().disabled`));
}

async function focusAudit() {   // investigate focus visibility: interactive vs non-interactive, real style change on focus
  await load('C', 1440, 900); await toggleSidebar(true);
  await realClick(`$('.st-key-consent label')`); await waitFor(`!btnOf('load_btn').disabled`); await clickKey('load_btn'); await waitFor(`!ta().disabled`);
  await typeInComposer(Q3); await submit(); await waitFor(`key('answer_1')`); await sleep(800);
  await D(`document.activeElement.blur();`);
  const stops = [];
  for (let i = 0; i < 60; i++) { await keyPress('Tab', 'Tab', 9);
    stops.push(await D(`const a = document.activeElement; const chain = []; for (let n = a, i = 0; n && i < 6; n = n.parentElement, i++) chain.push(n);
      const snap = () => chain.map((n) => { const c = getComputedStyle(n); return [c.outlineStyle, c.outlineWidth, c.outlineColor, c.boxShadow, c.borderTopColor, c.borderBottomColor, c.backgroundColor].join('|'); });
      const focused = snap(); a.blur(); const blurred = snap(); a.focus();
      const level = focused.findIndex((s, i) => s !== blurred[i]);
      const tag = a.tagName.toLowerCase(), role = a.getAttribute('role') || '';
      const interactive = /^(button|input|textarea|select|a|summary)$/.test(tag) || /^(button|tab|radio|checkbox|switch|link|menuitem)$/.test(role);
      return { name: desc(a), tag, role, testid: a.getAttribute('data-testid') || '', interactive, visibleChange: level >= 0, level };`)); }
  const uniq = [...new Map(stops.map((s) => [s.name + s.tag + s.testid, s])).values()];
  const inter = uniq.filter((s) => s.interactive), nonInter = uniq.filter((s) => !s.interactive);
  note('focus audit: unique Tab stops', uniq.length);
  note('focus audit: level of the visible change (0 = element itself, n = ancestor)', uniq.filter((s) => s.interactive).map((s) => s.name.slice(0, 24) + ':' + s.level));
  note('focus audit: interactive stops WITHOUT a visible focus change', inter.filter((s) => !s.visibleChange).map((s) => s.name + ' <' + s.tag + (s.role ? ' role=' + s.role : '') + '>'));
  note('focus audit: non-interactive focusable stops (scroll regions etc.)', nonInter.map((s) => s.name.slice(0, 30) + ' <' + s.tag + ' ' + s.testid + '> change=' + s.visibleChange));
  check('focus audit: every interactive control shows a visible focus change', inter.every((s) => s.visibleChange), inter.filter((s) => !s.visibleChange).map((s) => s.name).join(' | '));
  check('keyboard reaches consent, suggestion, composer and a citation', ['confirm', 'Total deductible', 'Ask about', '[1] Motor Policy Wording'].every((k) => uniq.some((s) => s.name.includes(k))), uniq.map((s) => s.name).join(' > ').slice(0, 400));
}

async function optionB() {      // native fallback: tabs on a phone
  const tag = 'B_mobile_390x844';
  check(`${tag}: app loads`, await load('B', 390, 844));
  await toggleSidebar(true); await realClick(`$('.st-key-consent label')`); await waitFor(`!btnOf('load_btn').disabled`); await clickKey('load_btn'); await waitFor(`btnOf('load_btn').disabled`); await toggleSidebar(false);
  await waitFor(`!ta().disabled`); await typeInComposer(Q3); await submit(); await waitFor(`key('answer_1')`);
  await keyActivate('cite_1_2');
  check(`${tag}: keyboard citation switches to the Evidence tab with the exact excerpt`, await waitFor(`$$('[role="tab"]').some((t) => t.getAttribute('aria-selected') === 'true' && t.innerText.includes('Evidence')) && key('excerpt_p') && vis(key('excerpt_p')) && key('excerpt_p').innerText.trim() === ${JSON.stringify(EX2.excerpt)}`, 8000));
  note(`${tag} focus after tab switch`, await D(`return desc(document.activeElement);`));
  await sleep(700); await shot('optionB-mobile-390x844_03b_evidence_tab');
  { const e = await D(EMPTY_BORDERS); check(`${tag}: no empty bordered boxes`, e.length === 0, e.join(' | ')); }
}

async function compactCitations() {   // F06: numbered buttons - accessible names
  await load('C', 1440, 900, '&cite=compact'); await toggleSidebar(true);
  await realClick(`$('.st-key-consent label')`); await waitFor(`!btnOf('load_btn').disabled`); await clickKey('load_btn'); await waitFor(`!ta().disabled`);
  await typeInComposer(Q3); await submit(); await waitFor(`key('answer_1')`); await sleep(900);
  const names = { first: await axName(`btnOf('cite_1_1')`), second: await axName(`btnOf('cite_1_2')`) };
  note('F06 compact citation accessible names (AX tree)', names);
  note('F06 compact citation size (WxH px)', await D(`return [btnOf('cite_1_1'), btnOf('cite_1_2')].map((b) => Math.round(b.getBoundingClientRect().width) + 'x' + Math.round(b.getBoundingClientRect().height));`));
  check('F06 compact buttons keep the selected state in their name', /selected/.test(names.first) && !/selected/.test(names.second), JSON.stringify(names));
  await shot('desktop-1440x900_03_compact_citations');
}

try {
  let wsUrl; for (let i = 0; i < 50 && !wsUrl; i++) { try { wsUrl = (await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json()).find((t) => t.type === 'page')?.webSocketDebuggerUrl; } catch {} await sleep(200); }
  ws = new WebSocket(wsUrl); await new Promise((r) => ws.addEventListener('open', r));
  ws.addEventListener('message', (m) => { const x = JSON.parse(m.data);
    if (x.id && pending.has(x.id)) { const p = pending.get(x.id); pending.delete(x.id); x.error ? p.rej(new Error(x.error.message)) : p.res(x.result); }
    else if (x.method === 'Network.requestWillBeSent') requests.push(x.params.request.url);
    else if (x.method === 'Network.webSocketCreated') requests.push(x.params.url);
    else if (x.method === 'Runtime.exceptionThrown') consoleErrors.push(x.params.exceptionDetails.text);
    else if (x.method === 'Runtime.consoleAPICalled' && x.params.type === 'error') consoleErrors.push(JSON.stringify(x.params.args).slice(0, 200)); });
  await send('Network.enable'); await send('Runtime.enable'); await send('Page.enable'); await send('DOM.enable'); await send('Accessibility.enable');
  const only = process.env.ONLY;     // e.g. ONLY=desktop for a quick diagnostic run (the full run executes everything)
  for (const [w, h, label] of [[1440, 900, 'desktop'], [1280, 800, 'compact'], [768, 1024, 'tablet'], [390, 844, 'mobile']]) if (!only || only === label) await flowC(w, h, label);
  if (only === 'focus') await focusAudit();
  if (!only) { await hiddenControls(1440, 900, 'desktop'); await hiddenControls(390, 844, 'mobile'); await longConversation(1440, 900, 'desktop'); await longConversation(390, 844, 'mobile'); await uploadsD01(); await focusAudit(); await optionB(); await compactCitations(); }
  const external = [...new Set(requests.filter((u) => !/^(https?|wss?):\/\/(localhost|127\.0\.0\.1)(:\d+)?\//.test(u) && !/^(data|blob|about):/.test(u)))];
  check('zero external network requests', external.length === 0, external.join(', '));
  check('zero browser console errors', consoleErrors.length === 0, consoleErrors.slice(0, 5).join(' | '));
} catch (e) { check('test harness error', false, String(e && e.stack || e)); }
finally {
  try { ws && ws.close(); } catch {}
  browser.kill(); await sleep(800); try { rmSync(profile, { recursive: true, force: true }); } catch {}
  writeFileSync(join(outDir, 'results.json'), JSON.stringify({ results, observations: obs }, null, 1));
  const failed = results.filter((r) => !r.ok);
  console.log(`\n${results.length - failed.length}/${results.length} checks passed; ${failed.length} failed; ${obs.length} observations`);
  process.exit(failed.length ? 1 : 0);
}
