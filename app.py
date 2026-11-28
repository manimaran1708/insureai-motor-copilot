from pathlib import Path
import os
import time
import streamlit as st
from dotenv import load_dotenv
from src.documents import extract_chunks
from src.retrieval import VectorIndex
from src.rag import ask

load_dotenv()
st.set_page_config(page_title='InsureAI Motor Copilot', page_icon='🛡️', layout='wide')
ROOT = Path(__file__).parent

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

st.title('InsureAI Motor Copilot')
st.caption('DOCUMENT INTELLIGENCE  /  MOTOR INSURANCE RESEARCH  /  MVP')
st.info('Use synthetic or approved public PDFs only. Retrieved excerpts and questions are sent to Groq when generating answers. Not an insurance decision system.')
for name, value in [('index',None),('history',[]),('files',[])]:
    if name not in st.session_state:
        st.session_state[name] = value

with st.sidebar:
    st.header('Knowledge base')
    key = config('GROQ_API_KEY') or st.text_input('Groq API key', type='password')
    model = st.text_input('Model ID', value=config('GROQ_MODEL','llama-3.3-70b-versatile'))
    sample = st.checkbox('Use synthetic sample policy', value=True)
    uploads = st.file_uploader('Add approved PDFs', type=['pdf'], accept_multiple_files=True)
    approved = st.checkbox('I confirm all documents are safe to send to Groq')
    if st.button('Index documents', type='primary', disabled=not approved):
        try:
            files = [(p.name,p.read_bytes()) for p in sorted((ROOT/'data').glob('*.pdf'))] if sample else []
            files += [(f.name,f.getvalue()) for f in uploads]
            if not files or len(files)>5 or len({n for n,b in files})!=len(files):
                raise ValueError('Select 1–5 PDFs with unique filenames.')
            with st.spinner('Extracting text and building embeddings…'):
                chunks = [c for n,b in files for c in extract_chunks(n,b)]
                index = VectorIndex(chunks, embedding_model())
                if st.session_state.index is not None:
                    st.session_state.index.close()
                st.session_state.index = index
                st.session_state.files = [n for n,b in files]
                st.session_state.history = []
            st.success('Knowledge base ready')
        except Exception as e:
            st.error(f'Indexing failed ({type(e).__name__}). Check PDF text, size, dependencies and internet access for model download.')
    if st.button('Clear indexed documents and chat'):
        if st.session_state.index is not None:
            st.session_state.index.close()
        st.session_state.index = None
        st.session_state.files = []
        st.session_state.history = []
    st.divider()
    for name in st.session_state.files:
        st.write('📄', name)

index = st.session_state.index
c1,c2,c3 = st.columns(3)
c1.metric('Indexed PDFs',len(st.session_state.files))
c2.metric('Text chunks',index.count if index else 0)
c3.metric('Questions answered',len(st.session_state.history))
left,right = st.columns([3,1])
with right:
    st.subheader('Try asking')
    st.write('What is the compulsory own-damage deductible?')
    st.write('What documents are required for a claim?')
    st.write('Does the policy cover flood-related engine damage?')
    st.write('What is the annual premium?')
    st.caption('Each question is independent. Sources can be inspected below each answer.')
with left:
    st.subheader('Policy assistant')
    if not index:
        st.write('Index the sample policy from the sidebar to begin.')
    question = st.chat_input('Ask a policy question', disabled=not index or not key or not approved, max_chars=1500)
    if index and not key:
        st.warning('Enter a Groq API key to generate answers.')
    if question and question.strip() and index and key and approved:
        try:
            with st.spinner('Retrieving evidence and generating answer…'):
                start = time.perf_counter()
                retrieved = index.search(question)
                answer,sources = ask(question,retrieved,key,model)
                st.session_state.history.append((question,answer,sources,retrieved,time.perf_counter()-start))
        except Exception as e:
            st.error(f'Question failed ({type(e).__name__}). Check key, model availability, rate limits and network.')
    for q,a,sources,retrieved,elapsed in st.session_state.history:
        with st.chat_message('user'):
            st.text(q)
        with st.chat_message('assistant'):
            st.text(a)
            st.caption(f'Retrieval + generation: {elapsed:.2f} seconds')
            for i,c in sources:
                with st.expander(f'[{i}] {c.file} — page {c.page}'):
                    st.text(c.text)
            with st.expander('Retrieved evidence (debug)'):
                for i,c in enumerate(retrieved,1):
                    st.text(f'[{i}] {c.file} / page {c.page}\n{c.text}')
