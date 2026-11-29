"""M1 knowledge-base modes and app-support helpers (src/knowledge_base.py). Offline; fake embedder; no API calls."""
import hashlib
import json
import shutil

import pytest

from src import knowledge_base as kb
from src.documents import extract_chunks
from src.rag import FALLBACK
from src.retrieval import VectorIndex


class FakeEmbedder:
    """Deterministic bag-of-words hashing vectors (no model download)."""
    def __call__(self, texts):
        out = []
        for t in texts:
            v = [0.0] * 64
            for w in t.lower().split():
                v[int(hashlib.md5(w.encode()).hexdigest(), 16) % 64] += 1.0
            out.append(v)
        return out


# ---------------------------------------------------------------- built-in knowledge base
def test_manifest_lists_and_verifies_five_documents():
    m = kb.load_manifest()
    assert [d['file'] for d in m['documents']] == ['motor_policy_schedule.pdf', 'motor_policy_wording.pdf', 'motor_addon_covers.pdf',
                                                   'motor_claims_procedure.pdf', 'motor_insurance_faq.pdf']
    assert kb.titles(m)['motor_insurance_faq.pdf'] == 'Motor Insurance FAQ'


def test_tampered_document_is_rejected(tmp_path):
    for f in kb.KB_DIR.iterdir():
        shutil.copy(f, tmp_path / f.name)
    (tmp_path / 'motor_insurance_faq.pdf').write_bytes(b'%PDF-1.4 tampered')
    with pytest.raises(kb.KnowledgeBaseError, match='modified'):
        kb.load_manifest(tmp_path)


def test_builtin_mode_loads_all_five_documents_with_page_metadata():
    files = kb.files_for('builtin_kb', uploads=[('evil.pdf', b'%PDF-1.4')])          # uploads are ignored in built-in mode
    assert [n for n, _ in files] == [d['file'] for d in kb.load_manifest()['documents']]
    chunks, per_doc = kb.build_chunks('builtin_kb', files)
    pages = {d['file']: d['pages'] for d in kb.load_manifest()['documents']}
    assert {d['file']: d['pages'] for d in per_doc} == pages and sum(pages.values()) == 27
    for c in chunks:
        assert c.file in pages and 1 <= c.page <= pages[c.file]


def test_builtin_mode_uses_variant_d_only():
    name, data = kb.files_for('builtin_kb')[1]
    chunks, _ = kb.build_chunks('builtin_kb', [(name, data)])
    assert chunks == extract_chunks(name, data, strip_layout=True, layout_options={'keep_disclaimer_copy': False})


def test_original_single_document_mode_is_unchanged_and_uncleaned():
    files = kb.files_for('original')
    assert [n for n, _ in files] == ['synthetic_motor_policy.pdf']
    chunks, per_doc = kb.build_chunks('original', files)
    assert chunks == extract_chunks(*files[0]) and per_doc[0]['pages'] == 3


def test_upload_mode_never_mixes_builtin_documents_and_is_not_cleaned():
    name, data = kb.files_for('builtin_kb')[1]
    files = kb.files_for('upload', [('my_policy.pdf', data)])
    assert [n for n, _ in files] == ['my_policy.pdf']
    chunks, _ = kb.build_chunks('upload', files)
    assert chunks == extract_chunks('my_policy.pdf', data)                          # no preprocessing for uploads


# ---------------------------------------------------------------- multi-document retrieval and metadata
def test_multi_document_retrieval_preserves_identity_page_and_order():
    chunks, _ = kb.build_chunks('builtin_kb', kb.files_for('builtin_kb'))
    index = VectorIndex(chunks, FakeEmbedder())
    try:
        assert index.count == len(chunks)
        for file in {c.file for c in chunks}:                                       # every document is indexed and retrievable
            target = next(c for c in chunks if c.file == file)
            got = index.search(target.text, k=4)
            assert got[0] == target and len(got) == 4                               # exact chunk first, metadata intact
            assert all(g in chunks for g in got)
    finally:
        index.close()


# ---------------------------------------------------------------- uploads, invalid documents
@pytest.mark.parametrize('uploads, msg', [
    ([], 'at least one'),
    ([('a.txt', b'%PDF-1.4')], 'not a PDF'),
    ([('a.pdf', b'')], 'empty'),
    ([('a.pdf', b'hello world')], 'valid PDF'),
    ([('a.pdf', b'%PDF-' + b'0' * (kb.MAX_UPLOAD_BYTES + 1))], '10 MB'),
    ([(f'{i}.pdf', b'%PDF-1.4') for i in range(6)], 'at most 5'),
    ([('A.pdf', b'%PDF-1.4'), ('a.PDF', b'%PDF-1.4')], 'unique'),
])
def test_invalid_uploads_rejected_with_safe_message(uploads, msg):
    with pytest.raises(kb.KnowledgeBaseError, match=msg):
        kb.validate_uploads(uploads)


def test_unreadable_pdf_gives_generic_message():
    with pytest.raises(kb.KnowledgeBaseError) as e:
        kb.build_chunks('upload', [('broken.pdf', b'%PDF-1.4 not really a pdf')])
    assert str(e.value) == 'broken.pdf could not be read as a PDF.'


def test_pdf_without_text_reports_ocr_limitation():
    import fitz
    doc = fitz.open()
    doc.new_page()
    data = doc.tobytes()
    with pytest.raises(kb.KnowledgeBaseError, match='No extractable text'):
        kb.build_chunks('upload', [('blank.pdf', data)])


# ---------------------------------------------------------------- signatures (duplicate indexing, stale index)
def test_index_signature_identifies_mode_and_content():
    files = kb.files_for('original')
    assert kb.index_signature('original', files) == kb.index_signature('original', kb.files_for('original'))
    assert kb.index_signature('original', files) != kb.index_signature('upload', files)
    assert kb.index_signature('upload', [('a.pdf', b'%PDF-1')]) != kb.index_signature('upload', [('a.pdf', b'%PDF-2')])


# ---------------------------------------------------------------- model configuration
@pytest.mark.parametrize('env, expected', [(None, 'openai/gpt-oss-120b'), ('', 'openai/gpt-oss-120b'), ('  ', 'openai/gpt-oss-120b'),
                                           ('openai/gpt-oss-20b', 'openai/gpt-oss-20b')])
def test_model_default_and_environment_override(env, expected):
    assert kb.resolve_model(env) == expected


def test_retired_model_is_no_longer_the_default():
    assert kb.DEFAULT_MODEL == 'openai/gpt-oss-120b' and 'llama-3.3-70b-versatile' not in kb.DEFAULT_MODEL


@pytest.mark.parametrize('bad', ['bad model!', 'GROQ_MODEL=openai/gpt-oss-120b', 'x' * 200])
def test_invalid_model_configuration_rejected(bad):
    with pytest.raises(kb.KnowledgeBaseError, match='not valid'):
        kb.resolve_model(bad)


# ---------------------------------------------------------------- safe error handling
class FakeErr(Exception):
    def __init__(self, msg, status_code=None, body=None):
        super().__init__(msg)
        self.status_code, self.body = status_code, body


def named(name, base=Exception):
    return type(name, (base,), {})


@pytest.mark.parametrize('exc, kind', [
    (named('APITimeoutError')('t'), 'TIMEOUT'),
    (FakeErr('slow down', 429), 'RATE_LIMIT'),
    (FakeErr('not found', 404), 'MODEL_UNAVAILABLE'),
    (FakeErr('bad', 400, {'error': {'code': 'model_decommissioned'}}), 'MODEL_UNAVAILABLE'),
    (FakeErr('denied', 401), 'AUTH'),
    (named('APIConnectionError')('down'), 'CONNECTION'),
    (FakeErr('json', 400, {'error': {'code': 'json_validate_failed'}}), 'FORMAT'),
    (RuntimeError('boom'), 'UNEXPECTED'),
])
def test_errors_are_classified_without_exposing_details(exc, kind):
    exc.args = (exc.args[0] + ' gsk_SECRETSECRETSECRET123456 Authorization: Bearer abc',)
    got, msg = kb.classify_error(exc)
    assert got == kind and 'gsk_' not in msg and 'Bearer' not in msg and 'boom' not in msg


# ---------------------------------------------------------------- answer states and source cards
def test_answer_state_keeps_existing_semantics():
    c = kb.files_for('original')
    chunk = kb.build_chunks('original', c)[0][0]
    assert kb.answer_state(FALLBACK, [], []) == 'NO_EVIDENCE'
    assert kb.answer_state(FALLBACK, [], [chunk]) == 'FALLBACK'
    assert kb.answer_state('The IDV is INR 600,000 [1].', [(1, chunk)], [chunk]) == 'ANSWERED'


def test_source_cards_map_citations_to_documents_and_pages():
    chunks, _ = kb.build_chunks('builtin_kb', kb.files_for('builtin_kb'))
    c1, c2 = chunks[0], chunks[-1]
    cards = kb.source_cards([(1, c1), (3, c2)], kb.titles())
    assert [x['citation'] for x in cards] == ['[1]', '[3]']
    assert cards[0]['document'] == 'Motor Policy Schedule' and cards[0]['page'] == c1.page and cards[0]['excerpt'] == c1.text
    assert cards[1]['file'] == c2.file and cards[1]['excerpt'] == c2.text                # wording unchanged


def test_safe_markdown_neutralises_links_and_formatting():
    out = kb.safe_markdown('Covered [1]. See [click](http://evil.example) **now** <b>x</b>')
    assert '\\[click\\]\\(http' in out and '\\*\\*now\\*\\*' in out and '\\<b\\>' in out


def test_question_length_bound():
    assert kb.MAX_QUESTION_CHARS == 1500
