# InsureAI Motor Copilot - Copyright (C) 2026 Manimaran
# SPDX-License-Identifier: AGPL-3.0-only
# This program is free software: you can redistribute it and/or modify it under the terms of the GNU Affero General
# Public License version 3 as published by the Free Software Foundation. It is distributed WITHOUT ANY WARRANTY;
# see the LICENSE file. Source code: https://github.com/manimaran1708/insureai-motor-copilot
from pathlib import Path
import collections
import json
import os
import threading
import time
import streamlit as st
from dotenv import load_dotenv
from src.retrieval import VectorIndex
from src.rag import ask, FALLBACK
from src import knowledge_base as kb

load_dotenv(Path(__file__).parent / '.env')
st.set_page_config(page_title='InsureAI Motor Copilot', page_icon='🛡️', layout='wide')

NOTICE = 'AI-assisted policy research using synthetic documents. Final claim decisions require authorized human review.'
NOTICE_UPLOAD = ('AI-assisted document research. Upload only documents you are authorized to share. Questions and retrieved excerpts '
                 'are sent to the configured AI provider. Final claim decisions require authorized human review.')
ANSWER_NOTICE = ('AI-generated answers may omit relevant exclusions, conditions or limits. Review the cited excerpts and full policy '
                 'wording before relying on an answer.')
CITATION_NOTICE = 'Citation validation checks source references, not factual accuracy or completeness.'
SYNTHETIC_LABEL = 'Synthetic demonstration data - fictional policy MTR-DEMO-001. Not a real insurance contract.'
LIMIT_GUIDANCE = f'Questions are limited to {kb.MAX_QUESTION_CHARS:,} characters.'
SOURCE_URL = 'https://github.com/manimaran1708/insureai-motor-copilot'        # AGPL-3.0: corresponding source offered to every user
SUGGESTIONS = {
    'builtin_kb': ['What is the IDV of the insured vehicle?', 'Is direct flood damage covered under MTR-DEMO-001?',
                   'Which add-on covers were purchased?', 'How soon must I notify an accident?', 'What is the annual premium?'],
    'original': ['What is the compulsory own-damage deductible?', 'What documents are required for a claim?',
                 'Does the policy cover flood-related engine damage?', 'What is the annual premium?'],
    'upload': ['Ask about the documents you uploaded.'],
}


@st.cache_resource
def embedding_model():
    from chromadb.utils.embedding_functions import DefaultEmbeddingFunction
    return DefaultEmbeddingFunction()  # local ONNX MiniLM, first run downloads weights


def config(name, default=''):
    if os.getenv(name):
        return os.environ[name]
    try:
        return st.secrets.get(name, default)
    except (FileNotFoundError, KeyError):
        return default
    except Exception:            # malformed secrets file: never show its content
        return default


def config_flag(name):
    return str(config(name, '')).strip().lower() in ('1', 'true', 'yes', 'on')


def config_int(name, default):
    try:
        return max(0, int(str(config(name, default)).strip()))
    except ValueError:
        return default


# Public demo mode (off unless PUBLIC_DEMO is set in the environment or Streamlit secrets): synthetic knowledge bases only,
# no custom uploads, no API-key input, and live-call limits. Limits are in memory: they reset when the server restarts and
# are not shared between separate server instances, so they reduce accidental overuse but do not guarantee abuse prevention.
PUBLIC_DEMO = config_flag('PUBLIC_DEMO')
SESSION_LIMIT = config_int('PUBLIC_SESSION_LIMIT', 5)       # live provider attempts per visitor session
HOURLY_LIMIT = config_int('PUBLIC_HOURLY_LIMIT', 20)        # live provider attempts per rolling hour, all sessions
ARCHIVED_LABEL = 'Archived development result — not generated live.'


@st.cache_resource
def hourly_attempts():
    """Shared by all sessions of this server process; the lock makes the rolling-window counter concurrency-safe."""
    return {'lock': threading.Lock(), 'times': collections.deque()}


def reserve_live_call():
    """Public demo only. Checked BEFORE a provider call; the attempt is counted even if the call later fails.
    Returns a message when a limit is reached, else None."""
    if not PUBLIC_DEMO:
        return None
    if st.session_state.live_attempts >= SESSION_LIMIT:
        return (f'You have used the {SESSION_LIMIT} live questions available in this public demo session. '
                'Explore the archived examples, or run the app locally to continue.')
    store, now = hourly_attempts(), time.monotonic()
    with store['lock']:
        while store['times'] and now - store['times'][0] >= 3600:
            store['times'].popleft()
        if len(store['times']) >= HOURLY_LIMIT:
            return (f'The public demo has reached its limit of {HOURLY_LIMIT} live questions per hour. '
                    'Please try again later, or explore the archived examples.')
        store['times'].append(now)
    st.session_state.live_attempts += 1
    return None


@st.cache_data
def archived_examples():
    """Two verified archived results (KB-003, KB-041) with their exact excerpts. Never calls the AI provider."""
    path = Path(__file__).parent / 'data' / 'archived_examples.json'
    return json.loads(path.read_text(encoding='utf-8'))['examples']


def reset_index(reason=None):
    if st.session_state.index is not None:
        st.session_state.index.close()
    st.session_state.update(index=None, index_sig=None, index_mode=None, per_doc=[], history=[], notice=reason,
                            selected=None, flash=None)


for name, value in [('index', None), ('index_sig', None), ('index_mode', None), ('per_doc', []), ('history', []),
                    ('notice', None), ('titles', {}), ('selected', None), ('flash', None), ('live_attempts', 0)]:
    if name not in st.session_state:
        st.session_state[name] = value

st.html('<style>.st-key-brand { background:#142E45; color:#FFFFFF; border-radius:8px; padding:10px 18px; }</style>')
with st.container(key='brand', horizontal=True, vertical_alignment='center'):
    st.markdown('**InsureAI** | Motor Copilot')
    st.badge('Synthetic demo', color='gray')
    st.badge('Not production', color='orange')
    if PUBLIC_DEMO:
        st.badge('Public demo', color='blue')
st.title('AI-assisted motor policy research', anchor=False)
st.caption('Ask questions about synthetic motor insurance documents. Answers come only from retrieved policy excerpts, '
           'with numbered citations you can inspect in the Evidence inspector.')
with st.container(horizontal=True, vertical_alignment='center', key='source_row'):
    st.link_button('Source code on GitHub', SOURCE_URL, icon=':material/code:')
    st.caption('Copyright (C) 2026 Manimaran. Free software: you may use, modify and share it under the GNU AGPL-3.0, '
               'WITHOUT ANY WARRANTY. The licence and the complete corresponding source code are in the GitHub repository.')
notice_slot = st.empty()          # filled after the mode is known (mode-specific oversight notice)

with st.sidebar:
    st.header('Knowledge base')
    mode_options = [k for k in kb.MODES if not (PUBLIC_DEMO and k == 'upload')]
    mode_key = st.radio('Documents', mode_options, format_func=lambda k: kb.MODES[k].label, key='mode')
    if PUBLIC_DEMO and mode_key not in mode_options:            # logic-level guard: never accept uploads in public mode
        mode_key = 'builtin_kb'
    mode = kb.MODES[mode_key]
    if mode.synthetic:
        st.caption(SYNTHETIC_LABEL)
    uploads = []
    if PUBLIC_DEMO:
        st.caption('Custom PDF upload is disabled in this public demo. Run the app locally to index your own authorized PDFs.')
    if mode_key == 'upload' and not PUBLIC_DEMO:
        files = st.file_uploader('Approved PDFs (max 5, 10 MB each)', type=['pdf'], accept_multiple_files=True)
        uploads = [(f.name, f.getvalue()) for f in files or []]
        st.caption('Uploaded documents are indexed on their own, never mixed with the built-in documents, and are not cleaned.')
    approved = st.checkbox('I confirm these documents are safe to send to Groq (questions and retrieved excerpts are sent).')

    # --- stale-index protection: a different mode or a different upload set invalidates the current index
    if st.session_state.index is not None and st.session_state.index_mode != mode_key:
        reset_index('The knowledge base selection changed, so the previous index and answers were cleared.')
    current_sig = None
    try:
        if mode_key != 'upload' or uploads:
            current_sig = kb.index_signature(mode_key, kb.files_for(mode_key, uploads))
    except kb.KnowledgeBaseError as e:
        st.error(str(e))
    stale = st.session_state.index is not None and current_sig != st.session_state.index_sig
    index_valid = st.session_state.index is not None and current_sig is not None and not stale       # D01
    load_label = 'Already indexed' if index_valid else ('Load knowledge base' if mode.synthetic else 'Index documents')

    if st.button(load_label, type='primary', disabled=(not approved) or index_valid):
        try:
            files = kb.files_for(mode_key, uploads)
            sig = kb.index_signature(mode_key, files)
            if st.session_state.index is not None and sig == st.session_state.index_sig:
                st.info('Already indexed - nothing to rebuild.')
            else:
                with st.spinner('Indexing in progress: extracting text and building embeddings...'):
                    chunks, per_doc = kb.build_chunks(mode_key, files)
                    index = VectorIndex(chunks, embedding_model())
                reset_index()
                st.session_state.update(index=index, index_sig=sig, index_mode=mode_key, per_doc=per_doc,
                                        titles=kb.titles() if mode_key == 'builtin_kb' else {})
                stale = False
                st.session_state.kb_message = 'Knowledge base ready.'
                st.rerun()                               # D01: re-render so the button shows "Already indexed" at once
        except kb.KnowledgeBaseError as e:
            st.error(str(e))
        except Exception:
            st.error('Indexing failed. Check that the PDFs contain selectable text and that the embedding model can be loaded.')
    if st.session_state.get('kb_message'):
        st.success(st.session_state.pop('kb_message'))   # shown once, as before
    if st.button('Clear index and answers'):
        reset_index()
        st.rerun()                                       # D01: re-render so loading is offered again at once
    if st.session_state.notice:
        st.info(st.session_state.notice)
    st.divider()
    for d in st.session_state.per_doc:
        st.write('📄', st.session_state.titles.get(d['file'], d['file']), f"- {d['pages']} pages")
    show_debug = st.toggle('Show retrieved evidence (debug)', value=False)
    key = config('GROQ_API_KEY') or ('' if PUBLIC_DEMO else st.text_input('Groq API key', type='password'))
    if PUBLIC_DEMO:
        left_calls = max(0, SESSION_LIMIT - st.session_state.live_attempts)
        st.caption(f'Public demo: {left_calls} of {SESSION_LIMIT} live questions left in this session.')
    try:
        model = kb.resolve_model(config('GROQ_MODEL'))
        st.caption(f'Model: {model} (set GROQ_MODEL to override)')
    except kb.KnowledgeBaseError as e:
        model = None
        st.error(str(e))

notice_slot.warning(NOTICE if mode.synthetic else NOTICE_UPLOAD, icon='⚖️')
index = st.session_state.index
ready = index is not None and not stale
c1, c2, c3, c4 = st.columns(4)
c1.metric('Documents', len(st.session_state.per_doc))
c2.metric('Pages', sum(d['pages'] for d in st.session_state.per_doc))
c3.metric('Text chunks', index.count if index else 0)
c4.metric('Questions processed', len(st.session_state.history))   # D08


def select_source(sig, pos, cid):
    st.session_state.selected = (sig, pos, cid)      # identity = (index, answer, citation); never the citation number alone


def selected_source():
    """The selected (history entry, source card), or (None, None) when the selection is missing or stale."""
    sel = st.session_state.selected
    hist = st.session_state.history
    if not sel or sel[0] != st.session_state.index_sig or sel[1] >= len(hist) or hist[sel[1]]['sig'] != sel[0]:
        return None, None
    h = hist[sel[1]]
    card = next((c for c in h['cards'] if c['id'] == sel[2]), None)
    return (h, card) if card else (None, None)


session_used_up = PUBLIC_DEMO and st.session_state.live_attempts >= SESSION_LIMIT
can_ask = ready and bool(key) and approved and model is not None and not session_used_up
question = None
left, right = st.columns([3, 2], gap='medium')
with left:
    with st.container(horizontal=True, vertical_alignment='center'):
        st.subheader('Policy research', anchor=False)
        view = st.segmented_control('View', ['Live research', 'Archived examples'], default='Live research', required=True,
                                    key='view', label_visibility='collapsed')
    if view == 'Archived examples':                  # verified archived results; zero AI calls
      with st.container(border=True):
        st.info(ARCHIVED_LABEL + ' These two results were recorded during development testing with the same prompt and synthetic '
                'knowledge base. No AI call is made.', icon=':material/history:')
        for ex in archived_examples():
            with st.chat_message('user'):
                st.text(ex['question'])
            with st.chat_message('assistant'):
                st.badge(ARCHIVED_LABEL, color='gray')
                if ex['state'] == 'ANSWERED':
                    st.markdown(kb.safe_markdown(ex['answer']))
                else:
                    st.info(ex['answer'])
                    st.caption('The assistant only answers when it can cite the policy excerpts.')
                st.caption(ANSWER_NOTICE)
                if not ex['sources']:
                    st.markdown('**No accepted source references**')
                for s in ex['sources']:
                    with st.expander(f"[{s['n']}] {s['title']} - page {s['page']}"):
                        st.caption(s['file'])
                        st.text(s['excerpt'])           # exact archived excerpt, plain text
        st.caption(CITATION_NOTICE)
    else:
      with st.container(border=True):                # D09: research panel holds the conversation and the composer
        if index is None:
            st.info('Select a knowledge base in the sidebar, confirm, and load it to begin.')
        elif stale:
            st.warning('The selected documents changed. Index them again before asking questions.')
        elif not key:
            st.warning('Live answers are not available in this demo right now. Open the archived examples to see verified '
                       'results.' if PUBLIC_DEMO else 'Enter a Groq API key (or set GROQ_API_KEY) to generate answers.')
        elif session_used_up:
            st.info(f'You have used the {SESSION_LIMIT} live questions available in this public demo session. '
                    'Explore the archived examples, or run the app locally to continue.')
        for pos, h in enumerate(st.session_state.history):
            if h['sig'] != st.session_state.index_sig:
                continue                                 # never show answers from another index
            with st.chat_message('user'):
                st.text(h['question'])
            with st.chat_message('assistant'):
                if h['state'] == 'ANSWERED':
                    st.markdown(kb.safe_markdown(h['answer']))
                elif h['state'] == 'NO_EVIDENCE':
                    st.info('No relevant policy excerpts were found for this question.')
                else:
                    st.info(FALLBACK)
                    st.caption('The assistant only answers when it can cite the policy excerpts.')
                st.caption(ANSWER_NOTICE)                 # shown under every generated answer (no question classifier)
                st.caption(f"AI-assisted research, not a claim decision. Retrieval + generation: {h['elapsed']:.2f} s")
                if h['cards']:
                    st.caption('Supporting sources - select a citation to inspect the exact excerpt in the Evidence inspector.')
                for card in h['cards']:
                    on = st.session_state.selected == (h['sig'], pos, card['id'])
                    st.button(f"{card['citation']} {card['document']}, p. {card['page']}" + (' (selected)' if on else ''),
                              key=f"cite_{pos}_{card['id']}", type='primary' if on else 'secondary',
                              on_click=select_source, args=(h['sig'], pos, card['id']))
                if show_debug:
                    with st.expander('Retrieved evidence (debug)'):
                        for i, c in enumerate(h['retrieved'], 1):
                            st.text(f'[{i}] {c.file} / page {c.page}\n{c.text}')
        if st.session_state.flash:
            getattr(st, st.session_state.flash[0])(st.session_state.flash[1])
        st.caption('Try asking: ' + ' · '.join(SUGGESTIONS[mode_key]) + ' Each question is independent.')
        st.caption(LIMIT_GUIDANCE)                       # D04 visible guidance (native max_chars + submit-time checks)
        question = st.chat_input('Ask a policy question', disabled=not can_ask, max_chars=kb.MAX_QUESTION_CHARS)
with right:
    with st.container(border=True):
        st.subheader('Evidence inspector')
        if view == 'Archived examples':
            st.caption('Archived examples show their exact sources inline in the research panel.')
        sel_h, sel_card = selected_source()
        visible = [h for h in st.session_state.history if h['sig'] == st.session_state.index_sig]
        if sel_card:
            pos = st.session_state.selected[1]
            st.caption(f'Evidence for question {pos + 1}: "{sel_h["question"]}"')
            for card in sel_h['cards']:
                on = card['id'] == sel_card['id']
                st.button(f"{card['citation']} {card['document']} - page {card['page']}" + (' (selected)' if on else ''),
                          key=f"src_{pos}_{card['id']}", type='primary' if on else 'secondary', width='stretch',
                          on_click=select_source, args=(sel_h['sig'], pos, card['id']))
            st.markdown(f"**Selected source {sel_card['citation']}: {kb.safe_markdown(sel_card['document'])}**  \n"
                        f"Page {sel_card['page']} · {kb.safe_markdown(sel_card['file'])}")
            st.caption('Source excerpt - exact retrieved text (unaltered)')
            st.text(sel_card['excerpt'])                 # plain text: no Markdown/HTML interpretation of document text
        elif visible and not visible[-1]['cards']:
            st.markdown('**No supporting sources**')
            st.caption('No accepted source references are available for this response.')
        else:
            st.markdown('**No sources yet**')
            st.caption('Ask a policy question to inspect the cited excerpts here.')
        st.caption(CITATION_NOTICE)

if question is not None and can_ask:
    q = question.strip()
    if not q:
        st.session_state.flash = ('warning', 'Please enter a question.')
    elif len(q) > kb.MAX_QUESTION_CHARS:
        st.session_state.flash = ('warning', f'Questions are limited to {kb.MAX_QUESTION_CHARS} characters.')
    else:
        st.session_state.flash = None
        try:
            with st.spinner('Retrieving evidence and generating answer...'):
                start = time.perf_counter()
                retrieved = index.search(q)
                blocked = reserve_live_call() if retrieved else None      # public demo limits, before any provider call
                if blocked:
                    st.session_state.flash = ('warning', blocked)
                else:
                    answer, sources = ask(q, retrieved, key, model) if retrieved else (FALLBACK, [])
                    cards = kb.source_cards(sources, st.session_state.titles)
                    st.session_state.history.append({
                        'question': q, 'answer': answer, 'state': kb.answer_state(answer, sources, retrieved),
                        'cards': cards, 'retrieved': retrieved,
                        'elapsed': time.perf_counter() - start, 'sig': st.session_state.index_sig})
                    # first accepted source of the new answer is selected; none for fallback / no-evidence answers
                    st.session_state.selected = ((st.session_state.index_sig, len(st.session_state.history) - 1,
                                                  cards[0]['id']) if cards else None)
        except Exception as e:                       # never show raw exceptions, keys or request details
            st.session_state.flash = ('error', kb.classify_error(e)[1])
    st.rerun()                                       # re-render so the new answer appears above the composer
