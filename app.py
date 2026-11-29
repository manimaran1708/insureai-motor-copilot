from pathlib import Path
import os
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


def reset_index(reason=None):
    if st.session_state.index is not None:
        st.session_state.index.close()
    st.session_state.update(index=None, index_sig=None, index_mode=None, per_doc=[], history=[], notice=reason)


for name, value in [('index', None), ('index_sig', None), ('index_mode', None), ('per_doc', []), ('history', []),
                    ('notice', None), ('titles', {})]:
    if name not in st.session_state:
        st.session_state[name] = value

st.title('InsureAI Motor Copilot')
st.caption('DOCUMENT INTELLIGENCE  /  MOTOR INSURANCE RESEARCH  /  MVP (not production)')
notice_slot = st.empty()          # filled after the mode is known (mode-specific oversight notice)

with st.sidebar:
    st.header('Knowledge base')
    mode_key = st.radio('Documents', list(kb.MODES), format_func=lambda k: kb.MODES[k].label, key='mode')
    mode = kb.MODES[mode_key]
    if mode.synthetic:
        st.caption(SYNTHETIC_LABEL)
    uploads = []
    if mode_key == 'upload':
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

    if st.button('Load knowledge base' if mode.synthetic else 'Index documents', type='primary', disabled=not approved):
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
                st.success('Knowledge base ready.')
        except kb.KnowledgeBaseError as e:
            st.error(str(e))
        except Exception:
            st.error('Indexing failed. Check that the PDFs contain selectable text and that the embedding model can be loaded.')
    if st.button('Clear index and answers'):
        reset_index()
    if st.session_state.notice:
        st.info(st.session_state.notice)
    st.divider()
    for d in st.session_state.per_doc:
        st.write('📄', st.session_state.titles.get(d['file'], d['file']), f"- {d['pages']} pages")
    show_debug = st.toggle('Show retrieved evidence (debug)', value=False)
    key = config('GROQ_API_KEY') or st.text_input('Groq API key', type='password')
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
c4.metric('Questions answered', len(st.session_state.history))
left, right = st.columns([3, 1])
with right:
    st.subheader('Try asking')
    for s in SUGGESTIONS[mode_key]:
        st.write(s)
    st.caption('Each question is independent. Sources can be inspected below each answer.')
with left:
    st.subheader('Policy assistant')
    if index is None:
        st.info('Select a knowledge base in the sidebar, confirm, and load it to begin.')
    elif stale:
        st.warning('The selected documents changed. Index them again before asking questions.')
    elif not key:
        st.warning('Enter a Groq API key (or set GROQ_API_KEY) to generate answers.')
    can_ask = ready and bool(key) and approved and model is not None
    question = st.chat_input('Ask a policy question', disabled=not can_ask, max_chars=kb.MAX_QUESTION_CHARS)
    if question is not None and can_ask:
        q = question.strip()
        if not q:
            st.warning('Please enter a question.')
        elif len(q) > kb.MAX_QUESTION_CHARS:
            st.warning(f'Questions are limited to {kb.MAX_QUESTION_CHARS} characters.')
        else:
            try:
                with st.spinner('Retrieving evidence and generating answer...'):
                    start = time.perf_counter()
                    retrieved = index.search(q)
                    answer, sources = ask(q, retrieved, key, model) if retrieved else (FALLBACK, [])
                    st.session_state.history.append({
                        'question': q, 'answer': answer, 'state': kb.answer_state(answer, sources, retrieved),
                        'cards': kb.source_cards(sources, st.session_state.titles), 'retrieved': retrieved,
                        'elapsed': time.perf_counter() - start, 'sig': st.session_state.index_sig})
            except Exception as e:                       # never show raw exceptions, keys or request details
                st.error(kb.classify_error(e)[1])
    for h in st.session_state.history:
        if h['sig'] != st.session_state.index_sig:
            continue                                     # never show answers from another index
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
            st.caption(ANSWER_NOTICE)                     # shown under every generated answer (no question classifier)
            st.caption(f"AI-assisted research, not a claim decision. Retrieval + generation: {h['elapsed']:.2f} s")
            if h['cards']:
                st.markdown(f"**Sources** - {CITATION_NOTICE}")
            for card in h['cards']:
                with st.expander(f"{card['citation']} {card['document']} - page {card['page']}"):
                    st.caption(card['file'])
                    st.text(card['excerpt'])
            if show_debug:
                with st.expander('Retrieved evidence (debug)'):
                    for i, c in enumerate(h['retrieved'], 1):
                        st.text(f'[{i}] {c.file} / page {c.page}\n{c.text}')
