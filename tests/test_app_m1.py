"""M1 Streamlit app behaviour via streamlit.testing AppTest. Offline: fake embedder, mocked rag.ask, .env loading disabled.
No live Groq calls. The real .env file is never read by these tests."""
import hashlib
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import src.rag as rag
import src.retrieval as retrieval

ROOT = Path(__file__).resolve().parents[1]
FAKE_KEY = 'gsk_FAKEapptestkey000000000000000001'


class FakeEmbedder:
    def __call__(self, texts):
        out = []
        for t in texts:
            v = [0.0] * 64
            for w in t.lower().split():
                v[int(hashlib.md5(w.encode()).hexdigest(), 16) % 64] += 1.0
            out.append(v)
        return out


@pytest.fixture
def app(monkeypatch):
    import chromadb.utils.embedding_functions as ef
    import dotenv
    calls, built = [], []
    monkeypatch.setattr(dotenv, 'load_dotenv', lambda *a, **k: False)       # never read the real .env in tests
    monkeypatch.setattr(ef, 'DefaultEmbeddingFunction', FakeEmbedder)
    original_init = retrieval.VectorIndex.__init__

    def counting_init(self, chunks, embedder):
        built.append(len(chunks))
        original_init(self, chunks, embedder)
    monkeypatch.setattr(retrieval.VectorIndex, '__init__', counting_init)
    monkeypatch.setenv('GROQ_API_KEY', FAKE_KEY)
    monkeypatch.delenv('GROQ_MODEL', raising=False)
    state = {'reply': None}

    def fake_ask(question, chunks, key, model):
        calls.append({'question': question, 'chunks': chunks, 'key': key, 'model': model})
        if isinstance(state['reply'], Exception):
            raise state['reply']
        return state['reply'] or (f'Answer from the excerpts [1].', [(1, chunks[0])])
    monkeypatch.setattr(rag, 'ask', fake_ask)
    at = AppTest.from_file(str(ROOT / 'app.py'), default_timeout=120)
    at.calls, at.built, at.state = calls, built, state
    return at


def load(at, mode='builtin_kb'):
    at.run()
    at.sidebar.radio[0].set_value(mode).run()
    at.sidebar.checkbox[0].check().run()
    at.sidebar.button[0].click().run()
    return at


def texts(at):
    return ' '.join(str(e.value) for kind in ('info', 'warning', 'error', 'success', 'caption', 'markdown')
                    for e in getattr(at, kind)) + ' '.join(str(e.value) for kind in ('info', 'warning', 'error', 'success', 'caption')
                                                           for e in getattr(at.sidebar, kind))


def test_app_starts_with_oversight_notice_and_no_index(app):
    app.run()
    assert not app.exception
    assert any('Final claim decisions require authorized human review' in w.value for w in app.warning)
    assert app.session_state['index'] is None


def test_builtin_knowledge_base_indexes_all_five_documents(app):
    load(app)
    assert not app.exception and app.built and len(app.built) == 1
    per_doc = app.session_state['per_doc']
    assert len(per_doc) == 5 and sum(d['pages'] for d in per_doc) == 27
    assert 'Synthetic demonstration data' in texts(app)


def test_no_duplicate_indexing(app):
    load(app)
    first = app.session_state['index']
    app.sidebar.button[0].click().run()
    assert len(app.built) == 1 and app.session_state['index'] is first
    assert 'Already indexed' in texts(app)


def test_question_uses_production_ask_with_default_model_and_source_cards(app):
    load(app)
    app.chat_input[0].set_value('Is direct flood damage covered?').run()
    assert len(app.calls) == 1
    call = app.calls[0]
    assert call['model'] == 'openai/gpt-oss-120b' and call['key'] == FAKE_KEY and len(call['chunks']) == 4
    h = app.session_state['history'][0]
    assert h['state'] == 'ANSWERED' and h['cards'][0]['citation'] == '[1]'
    assert h['cards'][0]['file'] == call['chunks'][0].file and h['cards'][0]['page'] == call['chunks'][0].page
    labels = [e.label for e in app.expander]
    assert any(l.startswith('[1] Motor ') and ' - page ' in l for l in labels)
    # SR safety notices (owner-approved wording): citation limits near the sources, completeness under the answer
    assert 'Citation validation checks source references, not factual accuracy or completeness.' in texts(app)
    assert 'AI-generated answers may omit relevant exclusions, conditions or limits.' in texts(app)
    assert FAKE_KEY not in texts(app)


def test_environment_model_override(app, monkeypatch):
    monkeypatch.setenv('GROQ_MODEL', 'openai/gpt-oss-20b')
    load(app)
    app.chat_input[0].set_value('What is the IDV?').run()
    assert app.calls[0]['model'] == 'openai/gpt-oss-20b'


def test_invalid_model_configuration_blocks_questions_safely(app, monkeypatch):
    monkeypatch.setenv('GROQ_MODEL', 'bad model!')
    load(app)
    assert 'not valid' in texts(app) and app.chat_input[0].disabled


def test_mode_switch_clears_index_and_answers(app):
    load(app)
    app.chat_input[0].set_value('What is the IDV?').run()
    assert app.session_state['history']
    app.sidebar.radio[0].set_value('original').run()
    assert app.session_state['index'] is None and app.session_state['history'] == []
    assert 'selection changed' in texts(app)
    app.sidebar.button[0].click().run()
    assert len(app.session_state['per_doc']) == 1 and app.session_state['per_doc'][0]['file'] == 'synthetic_motor_policy.pdf'


def test_single_document_mode_still_works(app):
    load(app, 'original')
    app.chat_input[0].set_value('What is the compulsory deductible?').run()
    assert {c.file for c in app.calls[0]['chunks']} == {'synthetic_motor_policy.pdf'}


def test_missing_api_key(app, monkeypatch):
    monkeypatch.delenv('GROQ_API_KEY')
    load(app)
    assert 'Enter a Groq API key' in texts(app) and app.chat_input[0].disabled


def test_empty_question_does_not_call_the_model(app):
    load(app)
    app.chat_input[0].set_value('    ').run()
    assert app.calls == [] and 'Please enter a question' in texts(app)


def test_existing_fallback_is_shown_unchanged(app):
    load(app)
    app.state['reply'] = (rag.FALLBACK, [])
    app.chat_input[0].set_value('What is the annual premium?').run()
    assert app.session_state['history'][0]['state'] == 'FALLBACK' and rag.FALLBACK in texts(app)
    assert not [e for e in app.expander if e.label.startswith('[')]                 # no source cards for a fallback


class FakeAPIError(Exception):
    def __init__(self, msg, status_code):
        super().__init__(msg)
        self.status_code = status_code


@pytest.mark.parametrize('exc, expected', [
    (FakeAPIError(f'rate limited for key {FAKE_KEY}', 429), 'rate limit'),
    (FakeAPIError('model llama is decommissioned', 404), 'model is not available'),
    (type('APITimeoutError', (Exception,), {})('timeout'), 'did not respond in time'),
    (RuntimeError(f'internal stack detail {FAKE_KEY}'), 'Something went wrong'),
])
def test_execution_errors_show_safe_messages_only(app, exc, expected):
    load(app)
    app.state['reply'] = exc
    app.chat_input[0].set_value('What is the IDV?').run()
    page = texts(app)
    assert expected in page and FAKE_KEY not in page and 'internal stack' not in page and 'decommissioned' not in page
    assert app.session_state['history'] == [] and not app.exception


def test_debug_evidence_hidden_by_default(app):
    load(app)
    app.chat_input[0].set_value('What is the IDV?').run()
    assert not [e for e in app.expander if e.label == 'Retrieved evidence (debug)']
    app.sidebar.toggle[0].set_value(True).run()
    assert [e for e in app.expander if e.label == 'Retrieved evidence (debug)']


def test_app_does_not_integrate_experimental_modules():
    src = (ROOT / 'app.py').read_text(encoding='utf-8')
    for name in ('qualifier_check', 'response_contract_prototype', 'evaluation', 'validate_response'):
        assert name not in src
    kb_src = (ROOT / 'src' / 'knowledge_base.py').read_text(encoding='utf-8')
    assert 'qualifier' not in kb_src and 'response_contract' not in kb_src


SYNTHETIC_NOTICE = 'AI-assisted policy research using synthetic documents. Final claim decisions require authorized human review.'
UPLOAD_NOTICE = ('AI-assisted document research. Upload only documents you are authorized to share. Questions and retrieved excerpts '
                 'are sent to the configured AI provider. Final claim decisions require authorized human review.')


@pytest.mark.parametrize('mode, notice', [('builtin_kb', SYNTHETIC_NOTICE), ('original', SYNTHETIC_NOTICE), ('upload', UPLOAD_NOTICE)])
def test_mode_specific_oversight_notice(app, mode, notice):
    app.run()
    app.sidebar.radio[0].set_value(mode).run()
    shown = [w.value for w in app.warning]
    assert notice in shown and len([w for w in shown if 'Final claim decisions' in w]) == 1


def test_completeness_notice_shown_for_every_generated_answer(app):
    load(app)
    app.chat_input[0].set_value('What is the IDV?').run()
    app.state['reply'] = (rag.FALLBACK, [])
    app.chat_input[0].set_value('What is the annual premium?').run()
    notices = [c.value for c in app.caption if c.value.startswith('AI-generated answers may omit')]
    assert len(notices) == 2                                                   # answered and fallback answers alike

