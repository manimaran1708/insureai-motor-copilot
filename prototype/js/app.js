/* InsureAI Motor Copilot - Concept A interaction prototype (vanilla JavaScript, simulated). V4.1 layout.
   Mirrors the real app rules: consent gate, load/clear, no duplicate indexing, mode change clears answers and evidence,
   stale uploads block questions, answers only from archived demo scenarios, evidence keyed by (answer, citation).
   Nothing is sent anywhere. All text is inserted with textContent (never innerHTML) so archived content stays exact. */
(function () {
  'use strict';
  const D = window.PROTOTYPE_DATA;
  const S = D.strings;
  const $ = (id) => document.getElementById(id);
  const scenarioByQuestion = new Map(D.scenarios.map((s) => [norm(s.question), s]));
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const narrowMQ = window.matchMedia('(max-width: 1100px)');      // same breakpoint as the CSS drawer layout
  const isNarrow = () => narrowMQ.matches;
  const fmt = (n) => Number(n).toLocaleString('en-US');

  // Short chip labels (UI copy only). The full question text is what fills the composer.
  const SHORT = {
    'What is the total deductible for each own-damage claim?': 'Total deductible',
    'What is the annual premium for MTR-DEMO-001?': 'Annual premium',
    'Is direct flood damage covered under MTR-DEMO-001?': 'Flood coverage',
    'Which add-on covers were purchased?': 'Included add-ons',
    'What is the compulsory own-damage deductible?': 'Compulsory deductible',
    'What documents are required for a claim?': 'Claim documents',
    'Does the policy cover flood-related engine damage?': 'Flood engine damage',
    'What is the annual premium?': 'Annual premium',
  };
  // Visual emphasis inside archived answers (wraps existing characters only; nothing is added or changed).
  const EMPHASIS = { 'KB-003': /INR[\s\u00A0\u202F]?3,500/ };
  const CARD_DESC = { 'KB-003': 'Explore own-damage deductibles.', 'KB-041': 'Explore available premium information.' };

  function norm(t) { return String(t).trim().replace(/\s+/g, ' ').toLowerCase(); }
  function el(tag, attrs, ...children) {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (k === 'class') node.className = v;
      else if (k === 'text') node.textContent = v;
      else if (k.startsWith('on')) node.addEventListener(k.slice(2), v);
      else if (v === true) node.setAttribute(k, '');
      else if (v !== false && v != null) node.setAttribute(k, v);
    }
    for (const c of children) if (c != null) node.append(c);
    return node;
  }
  function icon(name) {
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('class', 'icon'); svg.setAttribute('aria-hidden', 'true');
    const use = document.createElementNS('http://www.w3.org/2000/svg', 'use');
    use.setAttribute('href', '#i-' + name); svg.append(use);
    return svg;
  }
  function announce(msg) { $('announcer').textContent = ''; setTimeout(() => { $('announcer').textContent = msg; }, 30); }

  // ------------------------------------------------------------------ state
  const initial = () => ({
    mode: 'builtin_kb', consent: false, files: [], fileErrors: [],
    index: null,               // { mode, signature, docs, totals }
    history: [],               // [{ id, question, kind, answer, accepted, retrieved, elapsed, sig }]
    selected: null,            // { answerId, citation } - always both
    processing: false, error: null, status: null, notice: null,
    inspectorCollapsed: false, kbOpen: false, evOpen: false, nextId: 1,
  });
  let state = initial();
  let devOpen = false;         // developer-details disclosure stays open across re-renders
  let returnFocus = null;      // element that opened a drawer; focus goes back there on close

  const modeInfo = (k) => D.modes.find((m) => m.key === k);
  const signature = () => state.mode + '|' + state.files.map((f) => f.name + ':' + f.size).join(',');
  const stale = () => !!state.index && state.index.signature !== signature();
  const simMissingKey = () => $('simMissingKey').checked;
  const simInvalidModel = () => $('simInvalidModel').checked;
  const ready = () => !!state.index && !stale();
  const canAsk = () => ready() && state.consent && !simMissingKey() && !simInvalidModel() && !state.processing;
  const qText = () => $('question').value;
  const questionValid = () => qText().trim().length > 0 && qText().length <= D.uploadLimits.maxQuestionChars;
  const canSubmit = () => canAsk() && questionValid();
  const visibleHistory = () => state.history.filter((h) => state.index && h.sig === state.index.signature);

  // ------------------------------------------------------------------ actions
  function setMode(key) {
    if (key === state.mode) return;
    const hadIndex = !!state.index;
    state.mode = key; state.files = []; state.fileErrors = [];
    if (hadIndex) { clearIndex(); state.notice = S.mode_changed; }     // same rule as app.py reset_index()
    state.status = null; render(); announce('Knowledge base mode: ' + modeInfo(key).label);
  }
  function clearIndex() { state.index = null; state.history = []; state.selected = null; state.error = null; }
  function selectFiles(list) {
    const files = Array.from(list || []);
    const errors = [];
    if (files.length > D.uploadLimits.maxFiles) errors.push('Upload at most ' + D.uploadLimits.maxFiles + ' PDFs.');
    const seen = new Set();
    for (const f of files) {
      const lower = f.name.toLowerCase();
      if (!lower.endsWith('.pdf')) errors.push(f.name + ' is not a PDF file.');
      else if (f.size === 0) errors.push(f.name + ' is empty.');
      else if (f.size > D.uploadLimits.maxBytes) errors.push(f.name + ' exceeds 10 MB.');
      if (seen.has(lower)) errors.push('Each uploaded PDF needs a unique file name.');
      seen.add(lower);
    }
    state.files = files.map((f) => ({ name: f.name, size: f.size }));   // names and sizes only; contents never read
    state.fileErrors = errors; render();
  }
  function load() {
    if (!state.consent) return;
    if (state.mode === 'upload' && (state.files.length === 0 || state.fileErrors.length)) {
      state.status = { kind: 'error', text: state.files.length === 0 ? 'Upload at least one PDF.' : state.fileErrors[0] };
      render(); return;
    }
    const sig = signature();
    if (state.index && state.index.signature === sig) { state.status = { kind: 'info', text: S.already }; render(); announce(S.already); return; }
    state.status = { kind: 'loading', text: S.indexing }; render(); announce(S.indexing);
    setTimeout(() => {
      clearIndex();
      const docs = state.mode === 'upload'
        ? state.files.map((f) => ({ file: f.name, title: f.name, pages: null, chunks: null }))
        : D.documents[state.mode];
      const totals = state.mode === 'upload' ? { documents: docs.length, pages: null, chunks: null } : D.totals[state.mode];
      state.index = { mode: state.mode, signature: sig, docs, totals };
      state.status = { kind: 'success', text: S.ready }; state.notice = null;
      render(); announce(S.ready + ' ' + docs.length + ' documents.');
    }, reducedMotion ? 0 : 900);
  }
  function ask(text) {
    const q = text.trim();
    state.error = null;
    if (!q) { state.error = { kind: 'warning', text: S.empty_q }; render(); return; }
    if (q.length > D.uploadLimits.maxQuestionChars) { state.error = { kind: 'warning', text: S.too_long }; render(); return; }
    if (!canSubmit()) return;                    // send is disabled for empty, whitespace-only or over-limit input
    state.processing = true; render(); announce(S.answering);
    const askedSig = state.index.signature;
    setTimeout(() => {
      state.processing = false;
      if (!state.index || state.index.signature !== askedSig) { render(); return; }   // index cleared/changed meanwhile: drop the stale answer
      const failure = $('simError').value;
      if (failure) { state.error = { kind: 'error', text: D.errors[failure] }; render(); announce(D.errors[failure]); return; }
      const sc = state.mode === 'builtin_kb' ? scenarioByQuestion.get(norm(q)) : null;
      const id = state.nextId++;
      if (!sc) {
        state.history.push({ id, question: q, kind: 'UNSUPPORTED', sig: state.index.signature });
        state.selected = null;
      } else {
        state.history.push({ id, question: sc.question, kind: sc.state, answer: sc.answer, accepted: sc.accepted,
          retrieved: sc.retrieved, elapsed: sc.elapsed_s, scenario: sc.id, sig: state.index.signature });
        state.selected = sc.accepted.length ? { answerId: id, citation: sc.accepted[0] } : null;   // default: first accepted source
      }
      $('question').value = ''; render(); scrollConversationToEnd();
      announce(sc ? 'Answer ready.' : 'This question is outside the demonstration scenarios.');
    }, reducedMotion ? 0 : 1200);
  }
  function selectCitation(answerId, citation, fromInspector) {
    state.selected = { answerId, citation };
    // Narrow screens: evidence lives in a drawer - open it so the selection is visible, and return to the citation on close.
    if (isNarrow() && !fromInspector) { returnFocus = { answerId, citation }; state.evOpen = true; state.kbOpen = false; }
    render(); announce('Showing source [' + citation + '] for question ' + answerId + '.');
    if (isNarrow() && !fromInspector) $('inspectorHeading').focus({ preventScroll: true });
  }
  function reset() {
    state = initial(); returnFocus = null;
    $('consent').checked = false; $('simMissingKey').checked = false; $('simInvalidModel').checked = false; $('simError').value = '';
    $('question').value = ''; $('fileInput').value = '';
    render(); announce('Prototype reset.');
  }
  function openKb() {
    if (isNarrow()) { state.kbOpen = true; state.evOpen = false; returnFocus = $('kbToggle'); render(); $('kbHeading').focus(); }
    else { const r = document.querySelector('#modeOptions input:checked'); if (r) r.focus(); }
  }
  function closeDrawers() {
    const wasEv = state.evOpen, wasKb = state.kbOpen;
    if (!wasEv && !wasKb) return;
    state.kbOpen = false; state.evOpen = false; render();
    let target = null;
    if (returnFocus && returnFocus.answerId) target = document.querySelector('.msg-assistant[data-answer-id="' + returnFocus.answerId + '"] .citation-btn[data-n="' + returnFocus.citation + '"]');
    else if (returnFocus instanceof HTMLElement && document.contains(returnFocus)) target = returnFocus;
    (target || (wasEv ? $('evidenceToggle') : $('kbToggle'))).focus();
    returnFocus = null;
  }
  // Desktop/tablet: only the conversation scrolls. Mobile: the whole workspace scrolls (heading included) above a sticky composer.
  function scroller() { return getComputedStyle($('workspaceScroll')).overflowY === 'auto' ? $('workspaceScroll') : $('workspace'); }
  function scrollConversationToEnd() {
    // Scroll only the conversation column (scrollIntoView would also scroll the page and push the header away on mobile).
    const sc = scroller(); const cards = $('workspaceScroll').querySelectorAll('.turn'); const last = cards[cards.length - 1];
    if (!last) return;
    const top = last.getBoundingClientRect().top - sc.getBoundingClientRect().top + sc.scrollTop - 8;
    sc.scrollTo({ top, behavior: reducedMotion ? 'auto' : 'smooth' });
  }

  // ------------------------------------------------------------------ rendering
  function notice(kind, text, iconName) {
    return el('div', { class: 'notice notice-' + kind, role: kind === 'error' ? 'alert' : 'note' }, icon(iconName || 'info'), el('p', { text }));
  }
  function splitLabel(label) {      // "Built-in synthetic demo knowledge base (5 documents)" -> title + sub-line (same words)
    const m = /^(.*?)\s*\(([^)]+)\)$/.exec(label);
    return m ? [m[1], m[2]] : [label, 'Prototype file selection only'];
  }
  function indexedPill(dot) {
    return ready() ? el('span', { class: 'pill pill-ok' + (dot ? ' pill-dot' : ''), text: 'Indexed' })
      : el('span', { class: 'pill pill-muted' + (dot ? ' pill-dot' : ''), text: stale() ? 'Re-index needed' : 'Not indexed' });
  }
  function renderKb() {
    const box = $('modeOptions'); box.replaceChildren();
    for (const m of D.modes) {
      const [title, sub] = splitLabel(m.label);
      const input = el('input', { type: 'radio', name: 'mode', value: m.key, id: 'mode-' + m.key, checked: m.key === state.mode,
        onchange: () => setMode(m.key) });
      box.append(el('label', { class: 'mode-option', for: 'mode-' + m.key }, input,
        el('span', {}, el('span', { class: 'mode-title', text: title }), el('span', { class: 'mode-sub', text: sub }))));
    }
    const mi = modeInfo(state.mode);
    const dl0 = $('dataLabel'); dl0.replaceChildren(icon('shield'), el('span', { text: mi.synthetic ? S.synthetic_label : 'Your documents - confirm they are approved for processing.' }));
    $('uploadBlock').hidden = state.mode !== 'upload';
    $('uploadLabel').textContent = S.uploader; $('uploadNote').textContent = S.upload_note;
    const fl = $('fileList'); fl.replaceChildren();
    for (const f of state.files) fl.append(el('li', { class: 'file-item' }, icon('doc'), el('span', { text: f.name + ' (' + Math.ceil(f.size / 1024) + ' KB)' })));
    for (const e of state.fileErrors) fl.append(el('li', { class: 'file-item bad' }, icon('alert'), el('span', { text: e })));
    $('consentText').textContent = S.confirm;
    // V4.2 prototype decision: a valid index disables loading (duplicate-index protection in load() is kept as well).
    $('loadBtn').textContent = ready() ? 'Already indexed' : (mi.synthetic ? D.buttons.load : D.buttons.index);
    $('loadBtn').disabled = !state.consent || ready();
    $('clearText').textContent = D.buttons.clear;
    $('clearBtn').classList.toggle('danger', !!state.index);
    $('loadHint').textContent = !state.consent ? 'Tick the confirmation to enable loading.' : '';
    const st = $('kbStatus'); st.replaceChildren();
    if (state.notice) st.append(notice('info', state.notice));
    // A valid index is already shown by the Indexed pill, the "Already indexed" button and the workspace; the success
    // message is announced to screen readers rather than kept as a persistent notice (saves panel height, V4.2 D02).
    if (state.status && !(state.status.kind === 'success' && ready())) {
      if (state.status.kind === 'loading') st.append(el('div', { class: 'processing', role: 'status' }, el('span', { class: 'spinner', 'aria-hidden': 'true' }), el('span', { text: state.status.text })));
      else st.append(notice(state.status.kind, state.status.text, state.status.kind === 'success' ? 'check' : state.status.kind === 'error' ? 'alert' : 'info'));
    }
    if (stale()) st.append(notice('warning', S.stale, 'alert'));
    $('metricsPill').replaceChildren(indexedPill(false));
    $('kbToggleStatus').replaceChildren(indexedPill(true));
    const dl = $('docList'); dl.replaceChildren();
    if (!state.index) dl.append(el('li', { class: 'support', text: 'No documents indexed.' }));
    else for (const d of state.index.docs) {
      const meta = d.pages == null ? 'Simulated - not processed in this prototype' : d.pages + ' pages · ' + d.chunks + ' chunks';
      dl.append(el('li', { class: 'doc-item', title: d.file }, icon('doc'),
        el('div', { class: 'doc-body' }, el('div', { class: 'doc-title', text: d.title }), el('div', { class: 'doc-meta', text: meta })),
        el('span', { class: 'ok-dot', 'aria-label': 'Indexed', role: 'img' }, icon('check'))));
    }
    const t = state.index ? state.index.totals : { documents: 0, pages: 0, chunks: 0 };
    const answered = state.history.filter((h) => h.kind !== 'UNSUPPORTED').length;
    const m = $('metrics'); m.replaceChildren();
    // D08: counts every processed archived question (answers and insufficient-evidence fallbacks), as app.py counts
    // len(history); prototype-only "not simulated" messages are excluded. Label renamed to match (counting unchanged).
    for (const [k, v] of [['Documents', t.documents], ['Pages', t.pages], ['Text chunks', t.chunks], ['Questions processed', answered]])
      m.append(el('div', { class: 'metric' }, el('dt', { text: k }), el('dd', { text: v == null ? 'n/a' : String(v) })));
    $('modelInfo').textContent = simInvalidModel() ? S.invalid_model : S.model_caption + ' - simulated, no model is called.';
  }
  function heroSetup(mi) {
    const steps = [
      ['01', 'doc', 'Select documents', 'Choose a knowledge base mode in the Knowledge base panel.'],
      ['02', 'shield', 'Confirm sharing', 'Tick the confirmation checkbox.'],
      ['03', 'check', 'Load knowledge base', 'Select "' + (mi.synthetic ? D.buttons.load : D.buttons.index) + '".'],
    ];
    const ol = el('ol', { class: 'steps' });
    for (const [n, ic, title, desc] of steps) ol.append(el('li', { class: 'step-card' },
      el('div', { class: 'step-top' }, el('span', { class: 'num', text: n }), el('span', { class: 'step-icon' }, icon(ic))),
      el('h3', { text: title }), el('p', { class: 'support', text: desc })));
    return el('div', { class: 'hero onboarding' },
      el('span', { class: 'hero-icon' }, icon('library')), el('p', { class: 'eyebrow', text: 'Workspace setup' }),
      el('h2', { text: 'Start with your knowledge base' }), el('p', { class: 'subtitle', text: S.empty }), ol,
      el('button', { type: 'button', class: 'pill-btn', onclick: openKb }, el('span', { text: 'Begin in the Knowledge base panel' }), icon('back')));
  }
  function heroReady() {
    const t = state.index.totals;
    const stats = [fmt(t.documents) + ' documents'];
    if (t.pages != null) stats.push(fmt(t.pages) + ' pages', fmt(t.chunks) + ' text chunks');
    const hero = el('div', { class: 'hero' },
      el('span', { class: 'hero-icon' }, icon('library')), el('p', { class: 'eyebrow', text: 'Knowledge base ready' }),
      el('h2', { text: 'Ready to research' }),
      el('p', { class: 'subtitle', text: 'Your documents have been indexed. Ask a question to begin exploring policy evidence.' }),
      el('p', { class: 'stats-pill', text: stats.join('  ·  ') }),
      el('p', { class: 'support', text: 'The status confirms successful simulated indexing only. It does not guarantee the accuracy of future AI answers.' }));
    if (state.mode === 'builtin_kb') {
      const enabled = canAsk();
      hero.append(el('p', { class: 'eyebrow suggest-head', text: 'Start with an archived demonstration question' }));
      const ul = el('ul', { class: 'suggest-grid' });
      D.scenarios.forEach((s, i) => ul.append(el('li', {}, el('button', { type: 'button', class: 'suggest-card', disabled: !enabled,
        'aria-label': 'Use question: ' + s.question, onclick: () => fill(s.question) },
        el('span', { class: 'num', text: String(i + 1).padStart(2, '0') }),
        el('span', {}, el('span', { class: 's-title', text: SHORT[s.question] || s.question }), el('span', { class: 'support', style: 'display:block', text: CARD_DESC[s.id] || s.question })),
        el('span', { class: 'arrow' }, icon('arrow'))))));
      hero.append(ul);
    } else {
      hero.append(el('p', { class: 'support', text: 'Prototype: archived answers exist only for the built-in knowledge base.' }));
    }
    return hero;
  }
  function answerText(text, scenarioId) {      // same characters as the archive; markers and key figure are only wrapped for styling
    const p = el('p', { class: 'answer-text' });
    const em = EMPHASIS[scenarioId];
    let emphasised = false;
    const plain = (s) => {
      const m = em && !emphasised ? em.exec(s) : null;
      if (!m) return [document.createTextNode(s)];
      emphasised = true;
      return [document.createTextNode(s.slice(0, m.index)), el('strong', { class: 'answer-em', text: m[0] }), document.createTextNode(s.slice(m.index + m[0].length))];
    };
    for (const part of String(text).split(/(\[\d+\])/)) if (part) p.append(...(/^\[\d+\]$/.test(part) ? [el('span', { class: 'inline-cite', text: part })] : plain(part)));
    return p;
  }
  function renderConversation() {
    const conv = $('conversation'); conv.replaceChildren();
    const mi = modeInfo(state.mode);
    $('oversightText').textContent = mi.synthetic ? S.notice : S.notice_upload;
    const hist = visibleHistory();
    if (!state.index) conv.append(heroSetup(mi));
    else if (!hist.length && !state.processing) conv.append(heroReady());
    for (const h of hist) {
      const turn = el('div', { class: 'turn' });
      turn.append(el('div', { class: 'msg-user-wrap' }, el('span', { class: 'who', 'aria-hidden': 'true', text: 'You' }),
        el('p', { class: 'msg-user' }, el('span', { class: 'visually-hidden', text: 'You asked: ' }), document.createTextNode(h.question))));
      const card = el('article', { class: 'msg-assistant' + (state.selected && state.selected.answerId === h.id ? ' is-selected' : ''),
        'aria-label': 'Answer to question ' + h.id, 'data-answer-id': String(h.id) });
      if (h.kind === 'UNSUPPORTED') {
        card.append(el('div', { class: 'fallback-card' }, icon('info'), el('h3', { text: 'Not simulated' }),
          el('p', { text: 'This question is outside the prototype\'s demonstration scenarios, so no answer is shown. No AI response is generated in this prototype; try one of the archived demonstration questions.' })));
      } else if (h.kind === 'FALLBACK') {
        card.append(el('div', { class: 'fallback-card' }, icon('info'), el('h3', { text: 'Insufficient evidence' }),
          el('p', { text: S.fallback }), el('p', { class: 'support', text: S.fallback_caption }),
          el('p', {}, el('strong', { text: 'No accepted source references' }))));
      } else {
        card.append(answerText(h.answer, h.scenario));
        const cites = el('div', { class: 'citations', role: 'group', 'aria-label': 'Sources for this answer' });
        for (const n of h.accepted) {
          const src = h.retrieved.find((r) => r.n === n);
          const pressed = !!state.selected && state.selected.answerId === h.id && state.selected.citation === n;
          cites.append(el('button', { type: 'button', class: 'citation-btn', 'data-n': String(n), 'aria-pressed': String(pressed),
            'aria-label': 'Source ' + n + ': ' + src.title + ', page ' + src.page, text: '[' + n + ']', onclick: () => selectCitation(h.id, n) }));
        }
        card.append(el('div', { class: 'answer-foot' },
          el('div', {}, el('strong', { text: 'Supporting sources' }), el('span', { class: 'support', text: 'Select a citation to inspect evidence.' })), cites));
      }
      const body = el('div', { class: 'assistant-body' },
        el('div', { class: 'assistant-meta' }, el('div', { class: 'row-between' }, el('p', { class: 'who', text: 'InsureAI assistant' }),
          el('span', { class: 'pill pill-archived', text: h.kind === 'UNSUPPORTED' ? 'Prototype message' : 'Archived result - not live' })),
          el('p', { class: 'support', text: 'AI-assisted policy research' })), card);
      if (h.kind !== 'UNSUPPORTED') {
        body.append(notice('warning', S.answer_notice, 'shield'),
          el('p', { class: 'caption-line' }, el('strong', {}, icon('shield'), el('span', { text: S.per_answer_caption })),
            el('span', { text: 'Retrieval + generation: ' + h.elapsed.toFixed(2) + ' s (archived run).' })));
      }
      turn.append(el('div', { class: 'assistant' }, el('span', { class: 'avatar', 'aria-hidden': 'true' }, icon('shield')), body));
      conv.append(turn);
    }
    if (state.processing) conv.append(el('div', { class: 'processing', role: 'status' }, el('span', { class: 'spinner', 'aria-hidden': 'true' }), el('span', { text: S.answering }),
      el('span', { class: 'support', text: '(simulated - loading an archived result; no AI call)' })));
  }
  function fill(q) { $('question').value = q; $('question').focus(); renderComposerCount(); announce('Question added to the composer. Select Ask to submit.'); }
  function renderComposer() {
    const cs = $('composerState'); cs.replaceChildren();
    if (state.error) cs.append(notice(state.error.kind, state.error.text, 'alert'));
    if (!state.index) { /* the setup state in the conversation explains what to do */ }
    else if (stale()) cs.append(notice('warning', S.stale, 'alert'));
    else if (simMissingKey()) cs.append(notice('warning', S.nokey, 'alert'));
    else if (simInvalidModel()) cs.append(notice('error', S.invalid_model, 'alert'));
    else if (!state.consent) cs.append(notice('neutral', 'Questions are disabled until the confirmation checkbox is ticked.'));
    const enabled = canAsk();
    $('question').disabled = !enabled;
    $('question').placeholder = state.index ? 'Ask about policy coverage, exclusions or deductibles...' : 'Load a knowledge base to begin';
    renderComposerCount();
    const sg = $('suggestions'); sg.replaceChildren();
    const list = state.mode === 'builtin_kb'
      ? [D.scenarios[0].question, 'Is direct flood damage covered under MTR-DEMO-001?', 'Which add-on covers were purchased?', D.scenarios[1].question]
      : (D.suggestions[state.mode] || []).filter((q) => q.endsWith('?'));
    for (const q of list) sg.append(el('button', { type: 'button', class: 'chip', disabled: !enabled, title: q,
      'aria-label': 'Suggested question: ' + q, text: SHORT[q] || q, onclick: () => fill(q) }));
    requestAnimationFrame(updateChipHint);
  }
  function renderComposerCount() {
    const n = qText().length, over = n > D.uploadLimits.maxQuestionChars;
    $('charCount').textContent = fmt(n) + ' / ' + fmt(D.uploadLimits.maxQuestionChars);
    $('charCount').classList.toggle('over', over);
    $('limitMsg').hidden = !over; $('limitMsg').textContent = over ? S.too_long : '';
    $('askBtn').disabled = !canSubmit();       // enabled only when a valid question can actually be submitted
  }
  function updateChipHint() {
    const sg = $('suggestions');
    sg.classList.toggle('has-more', sg.scrollWidth - sg.clientWidth - sg.scrollLeft > 2);
  }
  function emptyState(title, text) {
    return el('div', { class: 'empty-state' }, el('span', { class: 'empty-icon' }, icon('doc')), el('h3', { text: title }), el('p', { class: 'support', text }));
  }
  function renderInspector() {
    const body = $('inspectorBody'); body.replaceChildren();
    const narrow = isNarrow();
    const collapsed = state.inspectorCollapsed && !narrow;
    $('layout').classList.toggle('inspector-collapsed', state.inspectorCollapsed);
    body.hidden = collapsed;
    const tg = $('inspectorToggle');
    tg.setAttribute('aria-expanded', String(narrow ? state.evOpen : !collapsed));
    tg.setAttribute('aria-label', narrow ? 'Close evidence inspector' : collapsed ? 'Expand evidence inspector' : 'Collapse evidence inspector');
    tg.querySelector('use').setAttribute('href', narrow ? '#i-close' : '#i-panel');
    $('inspectorToggleText').textContent = narrow ? 'Close' : collapsed ? 'Expand' : 'Collapse';
    $('inspectorFoot').replaceChildren(notice('slate', S.citation_notice));     // exactly one evidence footer
    const hist = visibleHistory();
    const h = state.selected && hist.find((x) => x.id === state.selected.answerId);
    if (!h) {
      const latest = hist[hist.length - 1];
      if (!state.index) body.append(emptyState('No sources yet', 'Load a knowledge base and ask a supported question to inspect evidence.'));
      else if (!latest) body.append(emptyState('No sources yet', 'Ask a supported policy question to inspect the retrieved evidence.'));
      else body.append(emptyState('No supporting sources', 'No accepted source references are available for this response.'));
      return;
    }
    body.append(el('button', { type: 'button', class: 'btn btn-secondary back-to-answer', onclick: closeDrawers }, icon('back'), el('span', { text: 'Back to answer' })));
    body.append(el('p', { class: 'support', text: 'Evidence for question ' + h.id + ': "' + h.question + '"' }));
    body.append(el('div', { class: 'section-title' }, el('h3', { class: 'h-component', text: 'Supporting sources' }),
      el('p', { class: 'support', text: h.accepted.length + ' accepted source reference' + (h.accepted.length === 1 ? '' : 's') })));
    const list = el('ul', { class: 'source-list' });
    for (const n of h.accepted) {
      const src = h.retrieved.find((r) => r.n === n);
      const pressed = state.selected.citation === n;
      list.append(el('li', {}, el('button', { type: 'button', class: 'source-btn', 'aria-pressed': String(pressed), onclick: () => selectCitation(h.id, n, true) },
        el('span', { class: 'src-num', text: '[' + n + ']' }),
        el('span', {}, el('span', { class: 'src-title', text: src.title }), el('span', { class: 'src-meta', text: 'Page ' + src.page + ' · ' + (modeInfo(state.mode).synthetic ? 'Synthetic PDF' : 'PDF') })),
        pressed ? el('span', { class: 'pill selected-pill' }, icon('check'), el('span', { text: 'Selected' })) : el('span'))));
    }
    body.append(list);
    const sel = h.retrieved.find((r) => r.n === state.selected.citation);
    body.append(el('section', { class: 'source-card', 'aria-labelledby': 'selHeading' },
      el('div', {}, el('p', { class: 'eyebrow', text: 'Selected source [' + sel.n + ']' }),
        el('div', { class: 'row-between' }, el('h3', { class: 'h-component', id: 'selHeading', text: sel.title }), el('span', { class: 'support', text: 'Page ' + sel.page }))),
      el('div', { class: 'excerpt-label' }, el('span', { class: 'label', text: 'Source excerpt' }), el('span', { class: 'ok', text: 'exact excerpt (unaltered)' })),
      el('pre', { class: 'excerpt', 'aria-label': 'Source excerpt from ' + sel.file + ', page ' + sel.page, text: sel.excerpt }),
      el('p', { class: 'support', text: sel.file })));
    const dev = el('details', { class: 'dev-details', open: devOpen, ontoggle: (e) => { devOpen = e.target.open; } }, el('summary', { text: 'Developer details: all retrieved excerpts (' + h.retrieved.length + ')' }));
    for (const r of h.retrieved) dev.append(el('p', { class: 'dev-item-label', text: '[' + r.n + '] ' + r.file + ' / page ' + r.page + (h.accepted.includes(r.n) ? ' - accepted' : ' - not cited') }),
      el('pre', { class: 'excerpt', text: r.excerpt }));
    body.append(dev);
  }
  function renderDrawers() {
    const narrow = isNarrow();
    if (!narrow) { state.kbOpen = false; state.evOpen = false; }
    $('kbPanel').classList.toggle('open', state.kbOpen);
    $('inspector').classList.toggle('open', state.evOpen);
    $('kbToggle').setAttribute('aria-expanded', String(state.kbOpen));
    $('evidenceToggle').setAttribute('aria-expanded', String(state.evOpen));
    const modal = narrow && (state.kbOpen || state.evOpen);
    $('drawerBackdrop').hidden = !modal;
    // Background is inert while a drawer is open (focus cannot leave the drawer; screen readers ignore the page behind).
    for (const n of document.querySelectorAll('.app-header, .sub-toolbar, #workspace, .skip-link')) n.inert = modal;
    $('kbPanel').inert = modal && !state.kbOpen;
    $('inspector').inert = modal && !state.evOpen;
    for (const [id, open] of [['kbPanel', state.kbOpen], ['inspector', state.evOpen]]) {
      const p = $(id);
      if (narrow && open) { p.setAttribute('role', 'dialog'); p.setAttribute('aria-modal', 'true'); }
      else { p.removeAttribute('role'); p.removeAttribute('aria-modal'); }
    }
  }
  function render() { renderDrawers(); renderKb(); renderConversation(); renderComposer(); renderInspector(); }

  // ------------------------------------------------------------------ wiring
  $('brandTitle').textContent = S.title;
  for (const k of Object.keys(D.errors)) $('simError').append(el('option', { value: k, text: k.replace('_', ' ').toLowerCase() }));
  $('consent').addEventListener('change', (e) => { state.consent = e.target.checked; render(); });
  $('loadBtn').addEventListener('click', load);
  $('clearBtn').addEventListener('click', () => { clearIndex(); state.status = null; state.notice = null; render(); announce('Index and answers cleared.'); });
  $('fileInput').addEventListener('change', (e) => selectFiles(e.target.files));
  $('askForm').addEventListener('submit', (e) => { e.preventDefault(); if (canSubmit()) ask(qText()); });
  $('question').addEventListener('input', renderComposerCount);
  $('question').addEventListener('keydown', (e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); if (canSubmit()) ask(qText()); } });
  $('suggestions').addEventListener('scroll', updateChipHint, { passive: true });
  // Keyboard focus on a partly hidden chip does not scroll the row by itself: bring the chip fully into view, clear of the fade.
  $('suggestions').addEventListener('focusin', (e) => {
    const c = e.target.closest('.chip'); if (!c) return;
    const sg = $('suggestions'), r = c.getBoundingClientRect(), b = sg.getBoundingClientRect(), pad = c.nextElementSibling ? 56 : 16;
    if (r.right > b.right - pad) sg.scrollLeft += r.right - b.right + pad;
    else if (r.left < b.left + 16) sg.scrollLeft -= b.left + 16 - r.left;
  });
  window.addEventListener('resize', updateChipHint);
  $('inspectorToggle').addEventListener('click', () => {
    if (isNarrow()) { closeDrawers(); return; }
    state.inspectorCollapsed = !state.inspectorCollapsed; render(); $('inspectorToggle').focus();
  });
  $('kbToggle').addEventListener('click', () => { if (state.kbOpen) closeDrawers(); else openKb(); });
  $('evidenceToggle').addEventListener('click', () => {
    if (state.evOpen) { closeDrawers(); return; }
    state.evOpen = true; state.kbOpen = false; returnFocus = $('evidenceToggle'); render(); $('inspectorHeading').focus();
  });
  $('kbClose').addEventListener('click', closeDrawers);
  $('drawerBackdrop').addEventListener('click', closeDrawers);
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && (state.kbOpen || state.evOpen)) closeDrawers(); });
  narrowMQ.addEventListener('change', () => { state.kbOpen = false; state.evOpen = false; returnFocus = null; render(); });   // never leave the page inert after resizing
  for (const id of ['simMissingKey', 'simInvalidModel']) $(id).addEventListener('change', render);
  $('resetBtn').addEventListener('click', reset);
  render();
  // expose a tiny read-only hook for automated checks
  window.__prototype = { get state() { return JSON.parse(JSON.stringify(state)); } };
})();
