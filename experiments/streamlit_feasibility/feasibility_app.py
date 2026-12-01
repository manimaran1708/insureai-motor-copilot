"""M3.3.1A - Streamlit technical feasibility experiment, Option C refined (SIMULATED DATA ONLY).

This is NOT the production application and does not import any production module (no src/, no app.py).
- No AI provider client exists here, so no AI request can be made.
- No .env is loaded, no embedding model is created, no vector index is built, nothing is written.
- Answers and excerpts come from the frozen V4.3 prototype fixture (prototype/js/mock-data.js), generated from archived
  development results (KB-003 answered, KB-041 insufficient evidence).

Run from this folder so that its own .streamlit/config.toml (theme) is used:
    ..\\..\\.venv\\Scripts\\python.exe -m streamlit run feasibility_app.py --server.port 8502 --server.address localhost

Query parameters:
    ?variant=C (default)  hybrid: native layout + 4 documented CSS rules; small screens open evidence in st.dialog
    ?variant=B            native fallback: st.tabs (Research | Evidence), no CSS
    ?variant=A            native three-panel without CSS (comparison only)
    ?cite=compact         numbered [1] [2] citation buttons (F06 experiment; default = descriptive labels)
"""
import json
import re
import time
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / 'prototype' / 'js' / 'mock-data.js'
EXPERIMENT_LABEL = 'Technical feasibility experiment — simulated data'
LIMIT_GUIDANCE = 'Questions are limited to 1,500 characters.'


@st.cache_data
def load_fixture():
    text = FIXTURE.read_text(encoding='utf-8')
    return json.loads(text[text.index('{'):text.rindex('}') + 1])


D = load_fixture()
S = D['strings']
MAX_Q = D['uploadLimits']['maxQuestionChars']          # 1500, same limit as the app
SCENARIOS = {re.sub(r'\s+', ' ', s['question'].strip().lower()): s for s in D['scenarios']}
MODE_INFO = {m['key']: m for m in D['modes']}
SHORT = {D['scenarios'][0]['question']: 'Total deductible', D['scenarios'][1]['question']: 'Annual premium',
         'Is direct flood damage covered under MTR-DEMO-001?': 'Flood coverage', 'Which add-on covers were purchased?': 'Included add-ons'}
EMPHASIS = {'KB-003': re.compile(r'INR[\s  ]?3,500')}

st.set_page_config(page_title='Streamlit feasibility experiment', page_icon='🛡️', layout='wide', initial_sidebar_state='auto')
variant = st.query_params.get('variant', 'C').upper()
variant = variant if variant in ('A', 'B', 'C') else 'C'
compact = st.query_params.get('cite', '') == 'compact'

# ------------------------------------------------------------------ state (simulated)
for k, v in dict(index=None, history=[], selected=None, next_id=1, notice=None, flash=None,
                 processing_calls=0, rejected=0, open_dialog=False).items():
    st.session_state.setdefault(k, v)
ss = st.session_state


def signature(mode, uploads):
    return mode + '|' + ','.join(f'{n}:{s}' for n, s in uploads)


def clear_index():
    ss.update(index=None, history=[], selected=None, flash=None)


def on_mode_change():
    if ss.index is not None:                      # same rule as app.py: a different mode invalidates index + answers
        clear_index()
        ss.notice = S['mode_changed']


def select(answer_id, n, open_dialog=False):
    ss.selected = (answer_id, n)                  # identity = (answer, citation), never the citation number alone
    if variant == 'B':
        ss.view = 'Evidence'                      # programmatic tab switch (verified in M3.3.1)
    ss.open_dialog = open_dialog


def use_suggestion(q):
    ss.composer = q                               # pre-populates st.chat_input without submitting


def md_escape(text):
    return re.sub(r'([\\`*_{}\[\]()#+\-.!|<>~$:])', r'\\\1', text)


def answer_markdown(h):
    """Archived answer as safe Markdown: every character escaped; only the key figure is wrapped in ** for emphasis."""
    m = EMPHASIS.get(h['scenario'])
    m = m.search(h['answer']) if m else None
    if not m:
        return md_escape(h['answer'])
    a = h['answer']
    return md_escape(a[:m.start()]) + '**' + md_escape(m.group(0)) + '**' + md_escape(a[m.end():])


def validate_question(raw, can_ask):
    """D04: submission-time validation. Returns an error message, or None when the question may be processed."""
    if not can_ask:
        return 'Questions are disabled until the knowledge base is ready and all prerequisites are met.'
    if raw is None or not raw.strip():
        return S['empty_q']
    if len(raw) > MAX_Q:
        return S['too_long']
    return None


def process(q):
    """Simulated processing: archived results for the two archived questions only. No AI call exists."""
    ss.processing_calls += 1
    sc = SCENARIOS.get(re.sub(r'\s+', ' ', q.strip().lower())) if ss.index['mode'] == 'builtin_kb' else None
    if sc is None:
        ss.flash = ('info', "This question is outside the experiment's archived scenarios, so no answer is shown. "
                            'No AI response is generated in this experiment.')
        return
    hid = ss.next_id
    ss.next_id += 1
    ss.history.append(dict(id=hid, question=sc['question'], kind=sc['state'], answer=sc['answer'], accepted=sc['accepted'],
                           retrieved=sc['retrieved'], elapsed=sc['elapsed_s'], scenario=sc['id'], sig=ss.index['sig']))
    ss.selected = (hid, sc['accepted'][0]) if sc['accepted'] else None    # no evidence carried over to a fallback


# ------------------------------------------------------------------ CSS: at most 4 rules, documented st-key-* classes only
if variant == 'C':
    st.html("""<style>
/* R1 brand bar: navy identity strip (text inherits white) */
.st-key-brand { background:#142E45; color:#FFFFFF; border-radius:8px; padding:8px 16px; }
/* R2 small screens: hide the stacked evidence panel and the desktop citation row (evidence opens in st.dialog) */
@media (max-width: 640px) { .st-key-evidence_panel, [class*="st-key-cite_"] { display:none; } }
/* R3 wider screens: hide the small-screen citation row */
@media (min-width: 641px) { [class*="st-key-mcite_"] { display:none; } }
/* R4 44 px minimum height for priority controls (native button elements inside keyed elements; never write HTML tags inside this CSS, the sanitiser then drops the whole block) */
[class*="st-key-cite_"] button, [class*="st-key-mcite_"] button, [class*="st-key-src_"] button, .st-key-dlg_back button,
.st-key-load_btn button, .st-key-clear_btn button, [class*="st-key-sugg_"] button { min-height:44px; min-width:44px; }
</style>""")

# ------------------------------------------------------------------ sidebar: knowledge base (simulated)
with st.sidebar:
    st.caption('RESEARCH SOURCES')
    st.header('Knowledge base', anchor=False)
    mode = st.radio('Knowledge base mode', list(MODE_INFO), format_func=lambda k: MODE_INFO[k]['label'], key='mode',
                    on_change=on_mode_change)
    synthetic = MODE_INFO[mode]['synthetic']
    if synthetic:
        st.caption(':material/verified_user: ' + S['synthetic_label'])
    uploads = []
    if mode == 'upload':
        files = st.file_uploader(S['uploader'], type=['pdf'], accept_multiple_files=True)
        uploads = [(f.name, f.size) for f in files or []]          # names and sizes only; contents are never read
        st.caption('Experiment: files are listed by name only; their contents are never read or sent.')
    consent = st.checkbox(S['confirm'], key='consent')
    st.caption('Experiment only: nothing is sent.')
    sig = signature(mode, uploads)
    stale = ss.index is not None and ss.index['sig'] != sig
    ready = ss.index is not None and not stale
    needs_files = mode == 'upload' and not uploads
    # D01: a valid index disables loading and is labelled "Already indexed"
    label = 'Already indexed' if ready else (D['buttons']['load'] if synthetic else D['buttons']['index'])
    if st.button(label, key='load_btn', type='primary', disabled=(not consent) or ready or needs_files, width='stretch'):
        if ss.index is not None and ss.index['sig'] == sig:      # duplicate-index guard kept as well
            st.info(S['already'])
        else:
            with st.spinner('Simulated indexing - no documents are processed in this experiment...'):
                time.sleep(0.3)
            clear_index()
            docs = ([dict(file=n, title=n, pages=None, chunks=None) for n, _ in uploads] if mode == 'upload'
                    else D['documents'][mode])
            totals = (dict(documents=len(docs), pages=None, chunks=None) if mode == 'upload' else D['totals'][mode])
            ss.index = dict(mode=mode, sig=sig, docs=docs, totals=totals)
            ss.notice = None
            st.rerun()
    if not consent:
        st.caption('Tick the confirmation to enable loading.')
    if st.button(D['buttons']['clear'], key='clear_btn', type='tertiary', icon=':material/delete:'):
        clear_index()
        ss.notice = None
        st.rerun()
    if ss.notice:
        st.info(ss.notice)
    if stale:
        st.warning(S['stale'])

    # F04: one bordered group, one readable line per metric (labels never truncate); D08 counting = len(history)
    head = st.container(horizontal=True, vertical_alignment='center')
    head.markdown('**Knowledge base metrics**')
    head.badge('Indexed' if ready else 'Not indexed', color='green' if ready else 'gray')
    t = ss.index['totals'] if ss.index else dict(documents=0, pages=0, chunks=0)
    with st.container(border=True, key='kb_metrics'):
        for lbl, val in (('Documents', t['documents']), ('Pages', t['pages']), ('Text chunks', t['chunks']),
                         ('Questions processed', len(ss.history))):
            st.markdown(f"{lbl}: **{'n/a' if val is None else val}**")
    st.markdown('**Indexed documents**')
    if not ss.index:
        st.caption('No documents indexed.')
    else:
        with st.container(border=True, key='doc_list'):
            for d in ss.index['docs']:
                meta = 'simulated, not processed' if d['pages'] is None else f"{d['pages']} pages · {d['chunks']} chunks"
                st.markdown(f":material/description: {md_escape(d['title'])}  \n:gray[{meta}]")
    st.caption('Configuration: simulated. No API key is read and no model is called.')
    with st.expander('Experiment controls'):
        st.caption(f"Layout variant {variant}; citations {'compact' if compact else 'descriptive'} "
                   '(?variant=A|B|C, ?cite=compact)')
        missing_key = st.toggle('Simulate missing API key', key='sim_missing_key')
        with st.container(key='instrumentation'):
            st.text(f"simulated_processing_calls={ss.processing_calls} rejected={ss.rejected} ai_provider_calls=0")

can_ask = ready and consent and not missing_key

# ------------------------------------------------------------------ header + workspace head (F01: compact, no fixed heights)
with st.container(key='brand', horizontal=True, vertical_alignment='center'):
    st.markdown('**InsureAI** | Motor Copilot')
    st.badge('Synthetic demo', color='gray')
    st.badge('Not production', color='orange')
    st.badge('Experiment', color='blue', icon=':material/science:')     # short badge: the long label truncated at 390 px
st.markdown(f':gray[**{EXPERIMENT_LABEL}.** Nothing is sent to an AI provider; answers are archived development results, '
            'not live generation.]')


def workspace_head():                              # F01: decorative eyebrow removed to fit 1280 x 800
    st.title('Policy research', anchor=False)
    st.warning(S['notice'] if synthetic else S['notice_upload'], icon=':material/shield:')


def visible_history():
    return [h for h in ss.history if ss.index and h['sig'] == ss.index['sig']]


def cite_label(src, n, on):
    base = f'[{n}]' if compact else f"[{n}] {src['title']}, p. {src['page']}"
    return base + (' (selected)' if on else '')         # selected state in text, not only colour


def conversation():
    hist = visible_history()
    if not ss.index:                                    # F03: compact initial state, three steps kept
        with st.container(border=True, key='state_initial'):
            st.subheader('Start with your knowledge base', anchor=False)
            st.markdown(f"{md_escape(S['empty'])}\n\n1. **Select documents** - choose a knowledge base mode.\n"
                        '2. **Confirm sharing** - tick the confirmation.\n3. **Load knowledge base**.')
    elif not hist:                                      # F03: ready state with the simulated-index distinction
        with st.container(border=True, key='state_ready'):
            st.subheader('Ready to research', anchor=False)
            tt = ss.index['totals']
            with st.container(horizontal=True):
                st.badge(f"{tt['documents']} documents", color='green')
                if tt['pages'] is not None:
                    st.badge(f"{tt['pages']} pages", color='green')
                    st.badge(f"{tt['chunks']} text chunks", color='green')
            st.caption('Simulated indexing: the experiment shows archived document counts; nothing was extracted or '
                       'embedded. The status does not guarantee the accuracy of future AI answers.')
    for h in hist:
        with st.chat_message('user', avatar=':material/person:'):
            st.text(h['question'])
        with st.chat_message('assistant', avatar=':material/shield:'):
            st.badge('Archived result - not live', color='gray')
            with st.container(border=True):
                if h['kind'] == 'ANSWERED':
                    with st.container(key=f"answer_{h['id']}"):
                        st.markdown(answer_markdown(h))
                    st.caption('Supporting sources - select a citation to inspect evidence.')
                    for prefix, dialog in (('cite', False), ('mcite', True)):
                        if prefix == 'mcite' and variant != 'C':
                            continue
                        with st.container(horizontal=(prefix == 'cite'), key=f"{prefix}_{h['id']}"):   # phone row stacks: one full-width button per line
                            for n in h['accepted']:
                                src = next(r for r in h['retrieved'] if r['n'] == n)
                                on = ss.selected == (h['id'], n)
                                # phone row: full width so long labels wrap instead of truncating "(selected)"
                                st.button(cite_label(src, n, on), key=f"{prefix}_{h['id']}_{n}", width='stretch' if prefix == 'mcite' else 'content',
                                          type='primary' if on else 'secondary', on_click=select, args=(h['id'], n, dialog))
                else:
                    with st.container(key=f"fallback_{h['id']}"):
                        st.markdown('**Insufficient evidence**')
                        st.text(S['fallback'])
                        st.caption(S['fallback_caption'])
                        st.markdown('**No accepted source references**')
            st.warning(S['answer_notice'], icon=':material/shield:')
            st.caption(f"{S['per_answer_caption']} Archived run: {h['elapsed']:.2f} s (not a live timing).")
    if ss.flash:
        getattr(st, ss.flash[0])(ss.flash[1])


def evidence_body(where):
    """Evidence view; where = 'p' (panel/tab) or 'd' (dialog). One citation notice per view, no nested scroll areas."""
    hist = visible_history()
    h = next((x for x in hist if ss.selected and x['id'] == ss.selected[0]), None)
    if not h:
        st.markdown('**No sources yet**' if not hist else '**No supporting sources**')
        st.caption('Load a knowledge base and ask a supported question to inspect evidence.' if not ss.index
                   else 'Ask a supported policy question to inspect the retrieved evidence.' if not hist
                   else 'No accepted source references are available for this response.')
    else:
        n_sel = ss.selected[1]
        st.caption(f'Evidence for question {h["id"]}: "{h["question"]}"')
        st.markdown(f"**Supporting sources** · {len(h['accepted'])} accepted source references")
        for n in h['accepted']:
            src = next(r for r in h['retrieved'] if r['n'] == n)
            on = n == n_sel
            st.button(f"[{n}] {src['title']} · Page {src['page']}" + (' (selected)' if on else ''), key=f"src_{h['id']}_{n}_{where}",
                      type='primary' if on else 'secondary', width='stretch', on_click=select, args=(h['id'], n, False))
        sel = next(r for r in h['retrieved'] if r['n'] == n_sel)
        st.markdown(f"**Selected source [{sel['n']}]: {md_escape(sel['title'])}**  \nPage {sel['page']} · {md_escape(sel['file'])}")
        st.caption('Source excerpt - exact excerpt (unaltered)')
        with st.container(key=f'excerpt_{where}'):
            st.text(sel['excerpt'])
        with st.expander(f"Developer details: all retrieved excerpts ({len(h['retrieved'])})"):
            for r in h['retrieved']:
                st.caption(f"[{r['n']}] {r['file']} / page {r['page']}" + (' - accepted' if r['n'] in h['accepted'] else ' - not cited'))
                st.text(r['excerpt'])
    with st.container(key=f"citation_notice_{where}"):
        st.caption(':material/info: ' + S['citation_notice'])      # neutral caption, not a success treatment


@st.dialog('Evidence inspector', width='medium', position='right', on_dismiss='ignore')
def evidence_dialog():
    if st.button('Back to answer', key='dlg_back', icon=':material/arrow_back:'):
        st.rerun()                                  # closes the dialog; no submission, no processing
    evidence_body('d')


def composer_block():
    """Suggestions, guidance and the single st.chat_input. D09: rendered inside the research column for A/C
    (native inline placement - not docked); top level (natively docked) for the tabs variant B."""
    with st.container(horizontal=True, key='suggestions'):
        qs = ([D['scenarios'][0]['question'], 'Is direct flood damage covered under MTR-DEMO-001?', 'Which add-on covers were purchased?',
               D['scenarios'][1]['question']] if mode == 'builtin_kb' else [q for q in D['suggestions'][mode] if q.endswith('?')])
        for i, q in enumerate(qs):
            st.button(SHORT.get(q, q), key=f'sugg_{i}', help=q, disabled=not can_ask, on_click=use_suggestion, args=(q,))
    if missing_key and ready:
        st.warning(S['nokey'])
    st.caption(LIMIT_GUIDANCE)                       # D04 visible guidance (native max_chars, checked on submit)
    return st.chat_input('Ask about policy coverage, exclusions or deductibles...' if ss.index else 'Load a knowledge base to begin',
                         key='composer', max_chars=MAX_Q, disabled=not can_ask)


if variant in ('A', 'C'):
    left, right = st.columns([3, 2], gap='medium')
    with left:
        # D09: one bordered research panel holds the head, the conversation and the composer (native padding)
        with st.container(border=True, key='research_panel'):
            workspace_head()
            conversation()
            question = composer_block()
    with right:
        with st.container(border=True, key='evidence_panel'):
            st.caption('SOURCE REVIEW')
            st.subheader('Evidence inspector', anchor=False)
            evidence_body('p')
else:
    workspace_head()
    research, evidence = st.tabs(['Research', 'Evidence'], key='view', on_change='rerun')
    with research:
        conversation()
    with evidence:
        evidence_body('p')
    question = composer_block()

if variant == 'C' and ss.open_dialog:
    ss.open_dialog = False
    evidence_dialog()

if question is not None:
    error = validate_question(question, can_ask)
    if error:
        ss.rejected += 1
        ss.flash = ('warning', error)               # invalid input never reaches process()
    else:
        ss.flash = None
        with st.spinner(S['answering'] + ' (simulated - archived result, no AI call)'):
            time.sleep(0.4)
            process(question)
    st.rerun()
