"""Opt-in evaluation observability (--capture-raw-responses). Mocked responses only: no network, no Groq calls.
The production rag.ask()/validate() run unchanged against a fake Groq client wrapped by the real UsageRecorder."""
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

import test_validation as tv                                    # reuse the existing validator test cases
from evaluation import observability as ob
from evaluation import run_eval as ev
from src import rag
from src.documents import Chunk
from src.rag import FALLBACK, validate

ROOT = Path(__file__).resolve().parents[1]
KEY = 'gsk_FAKEobservabilitytestkey0000000001'                  # fake, secret-shaped test value
CHUNKS = tv.CHUNKS
IDV = {i['question']: i for i in ev.load_dataset()}['What is the IDV?']
P2 = {i['id']: i for i in ev.load_p2_diagnostics()}


class FakeAPIError(Exception):
    def __init__(self, msg, status_code=None, body=None):
        super().__init__(msg)
        self.status_code, self.body, self.response = status_code, body, NS(headers={})


@pytest.fixture
def fake_groq(monkeypatch):
    """Fake groq.Groq. Each create() returns the next queued raw content (or raises a queued exception).
    The message also carries a 'reasoning' field that must never be captured."""
    import groq
    queue, seen = [], []

    class FakeGroq:
        def __init__(self, *a, **kw):
            def create(**kwargs):
                seen.append(kwargs)
                nxt = queue.pop(0)
                if isinstance(nxt, Exception):
                    raise nxt
                return NS(choices=[NS(message=NS(content=nxt, reasoning='PRIVATE CHAIN OF THOUGHT'), finish_reason='stop')],
                          usage=NS(prompt_tokens=10, completion_tokens=5, total_tokens=15,
                                   completion_tokens_details=NS(reasoning_tokens=2)))
            self.chat = NS(completions=NS(create=create))

    monkeypatch.setattr(groq, 'Groq', FakeGroq)
    return queue, seen


def run_captured(fake_groq, raw, item=IDV, chunks=CHUNKS, key=KEY):
    queue, _ = fake_groq
    queue.append(raw)
    cap = ob.RawCapture('20260101T000000Z_unit', 'legacy', None, secret=key)
    with ev.UsageRecorder().patch() as recorder:
        result = ev.run_question(item, lambda q: chunks, rag.ask, key, 'm', recorder, capture=cap)
    return result, cap.records[-1]


def strip_volatile(r):
    return {k: v for k, v in r.items() if k not in ('started_utc', 'retrieval_latency_s', 'generation_latency_s', 'total_latency_s')}


# ---------------------------------------------------------------- 1. disabled by default
def test_capture_disabled_by_default():
    import inspect
    assert "'--capture-raw-responses', action='store_true'" in inspect.getsource(ev.main)   # store_true -> False unless given
    assert inspect.signature(ev.run_question).parameters['capture'].default is None
    assert inspect.signature(ev.run_diagnostic).parameters['capture'].default is None


def test_capture_requires_the_recorder():
    with pytest.raises(ValueError, match='UsageRecorder'):
        ev.run_question(IDV, lambda q: CHUNKS, rag.ask, KEY, 'm', None, capture=ob.RawCapture('r', 'legacy', None))


def test_no_capture_writes_no_file_and_no_meta_key(tmp_path):
    r = ev.run_question(IDV, lambda q: CHUNKS, lambda q, c, k, m: ('The IDV is INR 600,000 [1].', [(1, c[0])]), 'k', 'm')
    meta = {'timestamp_utc': '2026-01-01T00:00:00+00:00', 'model': 'm', 'embedding_model': 'e', 'document': 'd',
            'chunks': 3, 'k': 4, 'dataset': {'core': 1, 'supplementary': 0}, 'run_type': 'targeted', 'selected_ids': [r['id']]}
    dest = ev.write_reports([r], ev.aggregate([r]), meta, tmp_path, 'unit')
    assert not (dest / ob.RAW_FILE).exists()
    assert 'observability' not in json.loads((dest / 'manifest.json').read_text(encoding='utf-8'))


# ---------------------------------------------------------------- 2-8. capture and validation outcomes (real validate())
def test_successful_response_capture(fake_groq):
    raw = '{"answer":"The IDV is INR 600,000 [1].","sources":[1]}'
    result, rec = run_captured(fake_groq, raw)
    assert rec['raw_response'] == raw and rec['final_answer'] == result['answer'] == 'The IDV is INR 600,000 [1].'
    assert rec['accepted_source_ids'] == [1] and rec['validation_outcome'] == 'ACCEPTED'
    assert rec['validation_failure_reason'] is None and rec['fallback_used'] is False
    assert rec['classifier_agrees_with_validator'] and rec['validator_replay_matches_final']
    assert rec['prompt_sha256'] == hashlib.sha256(rag.SYSTEM.encode()).hexdigest()
    assert rec['evidence_sha256'] == result['retrieved_excerpts_sha256'] and rec['execution_mode'] == 'end_to_end'
    assert rec['run_id'] == '20260101T000000Z_unit' and rec['question_id'] == str(IDV['id']) and rec['dataset'] == 'legacy'
    assert rec['redacted'] is False and rec['truncated'] is False and rec['execution_error'] is None


@pytest.mark.parametrize('raw, reason', [
    ('not json', 'INVALID_JSON'),
    ('{"answer": "x"', 'INVALID_JSON'),
    ('[]', 'NOT_JSON_OBJECT'),
    ('null', 'NOT_JSON_OBJECT'),
    ('{"sources":[1]}', 'MISSING_ANSWER_KEY'),
    ('{"answer":"x [1]"}', 'MISSING_SOURCES_KEY'),
    ('{"answer":123,"sources":[1]}', 'INVALID_ANSWER_TYPE'),
    ('{"answer":"   ","sources":[1]}', 'EMPTY_ANSWER'),
    ('{"answer":"Covered [1].","sources":1}', 'INVALID_SOURCES_TYPE'),
    ('{"answer":"The premium is INR 12,500.","sources":[]}', 'EMPTY_SOURCES'),
    ('{"answer":"Covered [1].","sources":["1"]}', 'INVALID_SOURCE_ID'),
    ('{"answer":"Covered [1].","sources":[true]}', 'INVALID_SOURCE_ID'),
    ('{"answer":"Covered [1].","sources":[1.0]}', 'INVALID_SOURCE_ID'),
    ('{"answer":"Covered [4].","sources":[4]}', 'SOURCE_ID_OUT_OF_RANGE'),
    ('{"answer":"Covered [0].","sources":[0]}', 'SOURCE_ID_OUT_OF_RANGE'),
    ('{"answer":"The IDV is INR 600,000 [2].","sources":[1]}', 'INLINE_SOURCES_MISMATCH'),
    ('{"answer":"Covered [1].","sources":[1,2]}', 'INLINE_SOURCES_MISMATCH'),
])
def test_rejections_are_classified_and_answer_is_the_fallback(fake_groq, raw, reason):
    result, rec = run_captured(fake_groq, raw)
    assert result['answer'] == rec['final_answer'] == FALLBACK                   # the real validator decided
    assert rec['validation_outcome'] == 'REJECTED_FALLBACK' and rec['validation_failure_reason'] == reason
    assert rec['fallback_used'] is True and rec['accepted_source_ids'] == []
    assert rec['raw_response'] == raw and rec['classifier_agrees_with_validator']


def test_automatically_appended_citations_are_distinguished(fake_groq):
    result, rec = run_captured(fake_groq, tv.Q2_LIVE)
    assert rec['validation_outcome'] == 'ACCEPTED_CITATIONS_APPENDED' and rec['validation_failure_reason'] is None
    assert result['answer'].endswith('[1]') and rec['fallback_used'] is False
    assert json.loads(rec['raw_response'])['answer'] != rec['final_answer']       # raw text kept as the model wrote it


def test_informative_answer_with_empty_sources_is_visible(fake_groq):
    item = P2['P2-D06']
    raw = '{"answer":"The excerpts conflict: one says 48 hours, the other 7 days, and no rule resolves it.","sources":[]}'
    queue, _ = fake_groq
    queue.append(raw)
    cap = ob.RawCapture('r', 'p2diag', None, secret=KEY)
    with ev.UsageRecorder().patch() as recorder:
        r = ev.run_diagnostic(item, None, rag.ask, KEY, 'm', recorder, capture=cap)
    rec = cap.records[0]
    assert r['answer'] == FALLBACK and rec['execution_mode'] == 'fixture'
    assert rec['validation_failure_reason'] == 'EMPTY_SOURCES' and '48 hours' in rec['raw_response']
    assert rec['evidence_sha256'] == r['evidence_text_sha256']


def test_model_writing_the_fallback_itself_is_flagged(fake_groq):
    _, rec = run_captured(fake_groq, json.dumps({'answer': FALLBACK, 'sources': []}))
    assert rec['model_text_equals_fallback'] is True and rec['validation_failure_reason'] == 'EMPTY_SOURCES'


# ---------------------------------------------------------------- 9. parity with validate() on the existing cases
def _existing_validation_raws():
    raws = [tv.Q2_LIVE, '{"answer":"The insured declared value (IDV) is INR 600,000 [1].","sources":[1]}',
            '{"answer":"Flood damage is covered.","sources":[2,1]}',
            '{"answer":"Yes, direct flood damage is covered [1][2].","sources":[1,2]}',
            '{"answer":"Covered [2] under own damage [2].","sources":[2,2]}',
            '{"answer":"The annual premium is INR 12,500.","sources":[]}',
            '{"answer":"The provided excerpts do not specify the annual insurance premium.","sources":[]}']
    for name in dir(tv):
        for mark in getattr(getattr(tv, name), 'pytestmark', []):
            if mark.name == 'parametrize' and mark.args[0] == 'raw':
                raws.extend(mark.args[1])
    return raws


EXTRA = ['{"answer":"a [1] b [١]","sources":[1]}', '{"answer":"x","sources":[1,"2"]}', '{"answer":"x","sources":[2,9]}',
         '{"answer":"x [1]","sources":[1],"extra":true}', '"just a string"', '42', b'{"answer":"x [1]","sources":[1]}',
         '{"answer":"【1】 covered","sources":[1]}', '{"answer":"x [3] [1]","sources":[1,3]}', '', '{}']


@pytest.mark.parametrize('raw', _existing_validation_raws() + EXTRA)
def test_classifier_parity_with_validate(raw):
    answer, sources = validate(raw, CHUNKS)
    label, _ = ob.classify_validation(raw, len(CHUNKS))
    assert (label in ob.ACCEPTED) == bool(sources)
    assert (answer == FALLBACK) == (label not in ob.ACCEPTED)
    d = ob.diagnose(raw, CHUNKS, answer, [i for i, _ in sources])
    assert d['classifier_agrees_with_validator'] and d['validator_replay_matches_final']
    assert d['validation_outcome'] != 'VALIDATION_CLASSIFIER_DISAGREEMENT'


def test_parity_corpus_covers_every_label():
    labels = {ob.classify_validation(r, len(CHUNKS))[0] for r in _existing_validation_raws() + EXTRA + [None]}
    assert labels == set(ob.REJECTION_REASONS) | ob.ACCEPTED


def test_disagreement_is_reported_not_hidden():
    raw = '{"answer":"The IDV is INR 600,000 [1].","sources":[1]}'
    d = ob.diagnose(raw, CHUNKS, FALLBACK, [])                    # pretend the validator rejected an acceptable reply
    assert d['validation_outcome'] == 'VALIDATION_CLASSIFIER_DISAGREEMENT' and d['classifier_agrees_with_validator'] is False


def test_diagnostic_never_changes_the_final_answer(fake_groq):
    raw = '{"answer":"The IDV is INR 600,000 [2].","sources":[1]}'
    result, rec = run_captured(fake_groq, raw)
    assert result['answer'] == FALLBACK                           # unchanged production behaviour
    assert rec['final_answer'] == FALLBACK


# ---------------------------------------------------------------- 10-11. execution errors and partial responses
TOKEN_LIMIT = ("Error code: 400 - {'error': {'message': 'Failed to generate JSON.', 'code': 'json_validate_failed', "
               "'failed_generation': 'max completion tokens reached before generating a valid document'}}")


def test_execution_error_has_no_validation_label(fake_groq):
    queue, _ = fake_groq
    queue.append(FakeAPIError(f'model not found for key {KEY}', status_code=404))
    cap = ob.RawCapture('r', 'legacy', None, secret=KEY)
    with ev.UsageRecorder().patch() as recorder:
        result = ev.run_question(IDV, lambda q: CHUNKS, rag.ask, KEY, 'm', recorder, capture=cap)
    rec = cap.records[0]
    assert result['status'] == rec['status'] == 'API_ERROR'
    assert rec['validation_outcome'] == 'NOT_APPLICABLE_EXECUTION_ERROR' and rec['validation_failure_reason'] is None
    assert rec['final_answer'] is None and rec['accepted_source_ids'] is None and rec['fallback_used'] is None
    assert rec['execution_error']['phase'] == 'generation' and rec['execution_error']['http_status'] == 404
    assert KEY not in json.dumps(rec) and rec['execution_error']['message_redacted'] is True
    assert rec['partial_response_available'] is False and rec['raw_response'] is None          # nothing invented


def test_partial_response_captured_only_when_provider_returned_it(fake_groq):
    queue, _ = fake_groq
    body = {'error': {'code': 'json_validate_failed', 'failed_generation': '{"answer":"Partial text'}}
    queue.append(FakeAPIError(TOKEN_LIMIT, status_code=400, body=body))
    cap = ob.RawCapture('r', 'legacy', None, secret=KEY)
    with ev.UsageRecorder().patch() as recorder:
        result = ev.run_question(IDV, lambda q: CHUNKS, rag.ask, KEY, 'm', recorder, capture=cap)
    rec = cap.records[0]
    assert result['status'] == rec['status'] == 'COMPLETION_TOKEN_LIMIT_ERROR'
    assert rec['partial_response_available'] is True and rec['raw_response'] == '{"answer":"Partial text'
    assert rec['raw_response_source'] == 'provider_error_body.failed_generation'
    assert rec['validation_outcome'] == 'NOT_APPLICABLE_EXECUTION_ERROR'


def test_pipeline_error_recorded_with_retrieval_phase():
    cap = ob.RawCapture('r', 'legacy', None, secret=KEY)
    def broken(q):
        raise RuntimeError('index unavailable')
    r = ev.run_question(IDV, broken, None, KEY, 'm', ev.UsageRecorder(), capture=cap)
    assert r['status'] == 'PIPELINE_ERROR' and cap.records[0]['execution_error']['phase'] == 'retrieval'
    assert cap.records[0]['model_called'] is False and cap.records[0]['evidence_sha256'] is None


def test_capture_bug_never_breaks_the_run(fake_groq, monkeypatch):
    monkeypatch.setattr(ob.RawCapture, 'add_success', lambda *a: 1 / 0)
    result, rec = run_captured(fake_groq, '{"answer":"The IDV is INR 600,000 [1].","sources":[1]}')
    assert result['status'] == 'EVALUATED' and rec['status'] == 'CAPTURE_ERROR'


def test_no_model_call_when_no_excerpts():
    cap = ob.RawCapture('r', 'legacy', None, secret=KEY)
    r = ev.run_question(IDV, lambda q: [], rag.ask, KEY, 'm', ev.UsageRecorder(), capture=cap)
    assert r['answer'] == FALLBACK and cap.records[0]['validation_outcome'] == 'NO_MODEL_CALL'


# ---------------------------------------------------------------- 12-13. redaction and size limits
@pytest.mark.parametrize('text', [f'key {KEY} here', 'token gsk_abcdefghijklmnopqrstuvwxyz12', 'Authorization: Bearer abcdefghijklmnop12345678',
                                  'GROQ_API_KEY=somethingsecret', 'sk-proj-abcdefghijklmnopqrstuv', 'AKIAABCDEFGHIJKLMNOP'])
def test_secret_redaction(text):
    s = ob.sanitize(text, KEY)
    assert s['redacted'] is True and ob.REDACTED in s['text']
    for secret in (KEY, 'gsk_abcdefghijklmnopqrstuvwxyz12', 'abcdefghijklmnop12345678', 'somethingsecret',
                   'sk-proj-abcdefghijklmnopqrstuv', 'AKIAABCDEFGHIJKLMNOP'):
        assert secret not in s['text']


def test_policy_text_is_not_redacted():
    s = ob.sanitize('Notify within 48 hours [1]. Consumables Cover applies only to admissible repairs.', KEY)
    assert s['redacted'] is False


def test_secret_in_raw_response_and_answer_never_written(fake_groq, tmp_path):
    raw = json.dumps({'answer': f'The IDV is INR 600,000 [1]. {KEY}', 'sources': [1]})
    _, rec = run_captured(fake_groq, raw)
    assert rec['redacted'] is True and rec['raw_response_redacted'] and rec['final_answer_redacted']
    cap = ob.RawCapture('r', 'legacy', None, secret=KEY)
    cap.records.append(rec)
    text = cap.write(tmp_path).read_text(encoding='utf-8')
    assert KEY not in text and 'PRIVATE CHAIN OF THOUGHT' not in text and 'messages' not in text


def test_write_refuses_if_key_survives(tmp_path):
    cap = ob.RawCapture('r', 'legacy', None, secret=KEY)
    cap.records.append({'leak': KEY})
    with pytest.raises(RuntimeError, match='survived'):
        cap.write(tmp_path)
    assert not (tmp_path / ob.RAW_FILE).exists()


def test_size_limit_and_truncation_indicator(fake_groq):
    long_answer = 'Covered [1]. ' + 'x' * (ob.MAX_CHARS + 500)
    _, rec = run_captured(fake_groq, json.dumps({'answer': long_answer, 'sources': [1]}))
    assert rec['truncated'] is True and rec['raw_response_truncated'] is True
    assert len(rec['raw_response']) == ob.MAX_CHARS and rec['raw_response_original_chars'] > ob.MAX_CHARS
    assert rec['validation_outcome'] == 'ACCEPTED'                 # classified on the full text, not the cut copy


def test_reasoning_and_request_messages_never_captured(fake_groq):
    _, rec = run_captured(fake_groq, '{"answer":"The IDV is INR 600,000 [1].","sources":[1]}')
    blob = json.dumps(rec)
    assert 'PRIVATE CHAIN OF THOUGHT' not in blob and 'excerpts' not in blob and rag.SYSTEM[:40] not in blob


# ---------------------------------------------------------------- 14-15. synthetic-only and held-out protection
@pytest.mark.parametrize('dataset, split', [('legacy', None), ('kb', 'dev'), ('p2diag', None)])
def test_capture_allowed_on_synthetic_evaluation_data(dataset, split):
    ob.check_capture_allowed(dataset, split)


@pytest.mark.parametrize('kwargs', [dict(dataset='kb', split='test'), dict(dataset='uploads', split=None),
                                    dict(dataset='kb', split=None), dict(dataset='legacy', split=None, retrieval_only=True),
                                    dict(dataset='legacy', split=None, other_modes=('--rescore',))])
def test_capture_refused_elsewhere(kwargs):
    with pytest.raises(ob.CaptureNotAllowed):
        ob.check_capture_allowed(**kwargs)


@pytest.mark.parametrize('argv', [
    ['--dataset', 'kb', '--split', 'test', '--allow-test-split', '--capture-raw-responses'],
    ['--dataset', 'kb', '--split', 'dev', '--retrieval-only', '--capture-raw-responses'],
    ['--rescore', 'x.json', '--capture-raw-responses'],
])
def test_runner_refuses_capture_before_any_work(argv):
    assert ev.main(argv) == 5                                     # refused before loading, indexing or any call


def test_held_out_ids_still_refused_with_capture():
    test_id = next(q['id'] for q in json.loads(ev.KB_DATASET.read_text(encoding='utf-8'))['questions'] if q['split'] == 'test')
    with pytest.raises(ev.EvalDataError, match='frozen held-out'):
        ev.main(['--dataset', 'kb', '--split', 'dev', '--ids', f'KB-001,{test_id}', '--capture-raw-responses'])


# ---------------------------------------------------------------- 16-17. compatibility and identical results
@pytest.mark.parametrize('raw', ['{"answer":"The IDV is INR 600,000 [1].","sources":[1]}', tv.Q2_LIVE, 'not json',
                                 '{"answer":"x","sources":[]}', '{"answer":"Covered [4].","sources":[4]}'])
def test_identical_answers_and_scores_with_capture_on_and_off(fake_groq, raw):
    queue, _ = fake_groq
    queue.extend([raw, raw])
    with ev.UsageRecorder().patch() as recorder:
        off = ev.run_question(IDV, lambda q: CHUNKS, rag.ask, KEY, 'm', recorder)
    cap = ob.RawCapture('r', 'legacy', None, secret=KEY)
    with ev.UsageRecorder().patch() as recorder:
        on = ev.run_question(IDV, lambda q: CHUNKS, rag.ask, KEY, 'm', recorder, capture=cap)
    assert strip_volatile(off) == strip_volatile(on)
    assert ev.aggregate([off])['evaluated'] == ev.aggregate([on])['evaluated']


def test_request_unchanged_by_capture(fake_groq):
    _, seen = fake_groq
    run_captured(fake_groq, '{"answer":"The IDV is INR 600,000 [1].","sources":[1]}')
    req = seen[-1]
    assert req['temperature'] == 0 and req['max_completion_tokens'] == 700 and req['response_format'] == {'type': 'json_object'}
    assert req['messages'][0]['content'] == rag.SYSTEM


def test_existing_archived_benchmark_still_rescores(tmp_path):
    archived = sorted((ROOT / 'evaluation' / 'results' / 'history').glob('*_p25-step0-baseline-legacy-A/latest.json'))[0]
    dest = ev.rescore(archived, tmp_path, 'compat')
    old = {r['id']: r['outcome'] for r in json.loads(archived.read_text(encoding='utf-8'))['results']}
    new = {r['id']: r['outcome'] for r in json.loads((dest / 'latest.json').read_text(encoding='utf-8'))['results']}
    assert old == new and not (dest / ob.RAW_FILE).exists()


def test_diagnostic_file_is_never_overwritten(tmp_path):
    cap = ob.RawCapture('r', 'legacy', None, secret=KEY)
    cap.write(tmp_path)
    with pytest.raises(FileExistsError):
        cap.write(tmp_path)


def test_production_files_unchanged():
    assert hashlib.sha256(rag.SYSTEM.encode()).hexdigest() == 'e5b25dbb72f6b899e88539d90a7f0825d72497ba8cbcad4bda3d762a1722d906'
    assert hashlib.sha256((ROOT / 'src' / 'rag.py').read_bytes()).hexdigest() == 'f5235d4be32174cb5bdac77ebd57c0b1d23adc21bc85fb89024a897a384b2e77'
    # M1 (2026-11-29, owner-approved app change): the historical app.py byte pin (a0eb25e6...) is replaced by isolation checks.
    # The app must keep generating through the unchanged production rag.ask() and must not use evaluation/observability code.
    app_src = (ROOT / 'app.py').read_text(encoding='utf-8')
    assert 'from src.rag import ask' in app_src
    for forbidden in ('observability', 'run_eval', 'qualifier_check', 'response_contract_prototype', 'capture_raw'):
        assert forbidden not in app_src, forbidden
