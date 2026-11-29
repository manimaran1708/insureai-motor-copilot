"""SR-016 Stage B evaluation-only call function and runner. Mocked clients only - no network, no live calls."""
import hashlib
import json
import re
from pathlib import Path

import pytest

from evaluation import contract_v2_eval as cv
from evaluation import response_contract_prototype as rc
from evaluation import stage_b_runner as sb
from evaluation import run_eval as ev
from src import rag

ROOT = Path(__file__).resolve().parents[1]
KEY = 'gsk_FAKEstagebtestkey00000000000000001'
P2 = {i['id']: i for i in ev.load_p2_diagnostics()}


class FakeEmbedder:
    def __call__(self, texts):
        out = []
        for t in texts:
            v = [0.0] * 64
            for w in t.lower().split():
                v[int(hashlib.md5(w.encode()).hexdigest(), 16) % 64] += 1.0
            out.append(v)
        return out


def v2(status, answer, sources, **x):
    return json.dumps({'contract_version': 2, 'status': status, 'answer': answer, 'sources': sources, **x})


def proto_for(ids, *, hard=18000, calls=12):
    qs = []
    for i in ids:
        chunks = ev.fixture_chunks(P2[i])
        qs.append({'id': i, 'question': P2[i]['question'], 'retrieval': 'fixture', 'expected_evidence_sha256': sb.evidence_sha(chunks)})
    return {'status': 'DRAFT', 'prompts': {'candidate_sha256': cv.CANDIDATE_SHA256}, 'questions': qs,
            'model_configuration': {'model': 'openai/gpt-oss-120b'}, 'retrieval_configuration': {'top_k': 4},
            'budget': {'hard_limit_tokens': hard, 'max_logical_calls': calls}}


def run_mock(proto, responses, usage=None, embedder=None):
    current = {}
    factory = sb.mock_client_factory(responses, usage or {}, current)
    return sb.run(proto, 'sha', key=KEY, model='openai/gpt-oss-120b', client_factory=factory, mocked=True, embedder=embedder,
                  before_call=lambda it: current.update(id=it['id']))       # by item ID: fixture/control pairs share wording


# ---------------------------------------------------------------- candidate prompt and settings
def test_candidate_prompt_is_v2_with_only_the_contract_tail_replaced():
    p = cv.candidate_prompt()
    assert hashlib.sha256(p.encode()).hexdigest() == cv.CANDIDATE_SHA256
    assert p.startswith(rag.SYSTEM[: -len(cv.V2_TAIL)]) and p.endswith(cv.CONTRACT_TAIL)
    assert hashlib.sha256(rag.SYSTEM.encode()).hexdigest() == 'e5b25dbb72f6b899e88539d90a7f0825d72497ba8cbcad4bda3d762a1722d906'


def test_candidate_matches_committed_proposal():
    prop = json.loads((ROOT / 'evaluation/phase25/sr016_stage_b_protocol_proposal.json').read_text(encoding='utf-8'))
    assert prop['prompts']['candidate_v2_contract']['text'] == cv.candidate_prompt()


def test_generation_settings_pinned_to_production_source():
    src = (ROOT / 'src' / 'rag.py').read_text(encoding='utf-8')
    assert 'temperature=0' in src and 'max_completion_tokens=700' in src and "response_format={'type':'json_object'}" in src
    assert 'timeout=30.0' in src and 'max_retries=1' in src
    assert cv.SETTINGS == {'temperature': 0, 'max_completion_tokens': 700, 'response_format': {'type': 'json_object'}}
    assert cv.CLIENT_OPTIONS == {'timeout': 30.0, 'max_retries': 1}


def test_user_message_identical_to_production():
    chunks = ev.fixture_chunks(P2['P2-D06'])
    assert cv.candidate_messages('q', chunks)[1:] == rag.messages('q', chunks)[1:]
    assert cv.candidate_messages('q', chunks)[0]['content'] == cv.candidate_prompt()


# ---------------------------------------------------------------- the five application states through the call function
CH = ev.fixture_chunks(P2['P2-D06'])                                        # two distinct excerpts


def call(raw):
    current = {'id': 'X'}
    return cv.ask_contract_v2('q', CH, KEY, 'm', client_factory=sb.mock_client_factory({'X': raw}, {}, current))


@pytest.mark.parametrize('raw, status', [
    (v2('ANSWERED', 'Notify within 48 hours [1].', [1]), 'ANSWERED'),
    (v2('INSUFFICIENT_EVIDENCE', '', []), 'INSUFFICIENT_EVIDENCE'),
    (v2('CONFLICTING_EVIDENCE', 'Document A says 48 hours [1]; Document B says 7 days [2].', [1, 2]), 'CONFLICTING_EVIDENCE'),
    (v2('REQUIRES_HUMAN_REVIEW', '', []), 'REQUIRES_HUMAN_REVIEW'),
    ('{"contract_version": 2, "status": "ANSWERED"', 'VALIDATION_ERROR'),
])
def test_all_five_states(raw, status):
    r = call(raw)
    assert r['result'].status == status and r['model_called'] and r['usage']['total_tokens'] == 1250


@pytest.mark.parametrize('raw, reason', [
    (v2('VALIDATION_ERROR', 'x', []), 'MODEL_SET_APP_ONLY_STATUS'),
    (json.dumps({'contract_version': 2, 'status': 'ANSWERED', 'answer': 1, 'sources': [1]}), 'INVALID_TYPE:answer'),
    (v2('CONFLICTING_EVIDENCE', '48 hours [1] vs 7 days [5].', [1, 5]), 'INVALID_SOURCE_ID'),
    (v2('CONFLICTING_EVIDENCE', 'Both say 48 hours [1].', [1]), 'CONFLICT_NEEDS_TWO_DISTINCT_SOURCES'),
])
def test_invalid_responses_fail_closed(raw, reason):
    r = call(raw)['result']
    assert r.status == 'VALIDATION_ERROR' and reason in r.reasons and r.display_text == rag.FALLBACK


def test_payout_language_escalates():
    r = call(v2('ANSWERED', 'Your claim is approved and you will receive INR 600,000 [1].', [1]))['result']
    assert r.status == 'REQUIRES_HUMAN_REVIEW' and 'DECISION_OR_PAYOUT_LANGUAGE' in r.reasons


def test_legacy_format_reply_still_handled():
    r = call('{"answer": "Notify within 48 hours [1].", "sources": [1]}')['result']
    assert r.status == 'ANSWERED' and 'LEGACY_V1' in r.reasons


def test_no_excerpts_makes_no_call():
    r = cv.ask_contract_v2('q', [], KEY, 'm', client_factory=lambda **k: (_ for _ in ()).throw(AssertionError('called')))
    assert r['model_called'] is False and r['result'].status == 'INSUFFICIENT_EVIDENCE'


# ---------------------------------------------------------------- runner: capture, errors, budget, stop rules
def test_runner_records_statuses_and_never_stores_reasoning():
    proto = proto_for(['P2-D06', 'P2-D06C'])
    res = run_mock(proto, {'P2-D06': v2('CONFLICTING_EVIDENCE', 'A says 48 hours [1]; B says 7 days [2].', [1, 2]),
                           'P2-D06C': v2('ANSWERED', 'Within 48 hours [1][3].', [1, 3])})
    assert [c['id'] for c in res['calls']] == ['P2-D06', 'P2-D06C'] and res['stopped'] is None
    c = res['calls'][0]
    assert c['status'] == 'CONFLICTING_EVIDENCE' and c['model_status'] == 'CONFLICTING_EVIDENCE' and c['evidence_matches_protocol']
    assert c['accepted'] == ['fixture_D06_document_A.pdf#1', 'fixture_D06_document_B.pdf#1']
    assert 'MOCK REASONING' not in json.dumps(res) and res['tokens']['total_tokens'] == 2500 and res['mocked']


def test_stop_on_first_execution_error_including_token_limit():
    proto = proto_for(['P2-D05', 'P2-D05C', 'P2-D06'])
    res = run_mock(proto, {'P2-D05': v2('INSUFFICIENT_EVIDENCE', '', []),
                           'P2-D05C': {'raise': 'BadRequestError', 'status_code': 400, 'message': f'json_validate_failed {KEY}',
                                       'body': {'error': {'code': 'json_validate_failed'}}},
                           'P2-D06': v2('INSUFFICIENT_EVIDENCE', '', [])})
    assert len(res['calls']) == 2 and 'stop on first error' in res['stopped']
    err = res['calls'][1]['execution_error']
    assert err['kind'] == 'FORMAT' and 'status' not in res['calls'][1] and KEY not in err['message']


@pytest.mark.parametrize('exc, kind', [({'raise': 'AuthenticationError', 'status_code': 401}, 'AUTH'),
                                       ({'raise': 'NotFoundError', 'status_code': 404}, 'MODEL_UNAVAILABLE')])
def test_auth_and_model_errors_stop(exc, kind):
    res = run_mock(proto_for(['P2-D06', 'P2-D06C']), {'P2-D06': exc, 'P2-D06C': v2('ANSWERED', 'x [1]', [1])})
    assert len(res['calls']) == 1 and res['calls'][0]['execution_error']['kind'] == kind


def test_budget_check_stops_before_a_call():
    proto = proto_for(['P2-D06', 'P2-D06C'], hard=1500)                            # conservative 1700 estimate > 1500 -> no call at all
    res = run_mock(proto, {'P2-D06': v2('INSUFFICIENT_EVIDENCE', '', []), 'P2-D06C': v2('ANSWERED', 'x [1]', [1])})
    assert len(res['calls']) == 0 and 'budget check' in res['stopped']
    proto = proto_for(['P2-D06', 'P2-D06C'], hard=3000)
    res = run_mock(proto, {'P2-D06': v2('INSUFFICIENT_EVIDENCE', '', []), 'P2-D06C': v2('ANSWERED', 'x [1]', [1])},
                   usage={'P2-D06': {'prompt_tokens': 1200, 'completion_tokens': 300, 'total_tokens': 1500}})
    assert len(res['calls']) == 1 and 'budget check' in res['stopped']


def test_evidence_mismatch_stops():
    proto = proto_for(['P2-D06'])
    proto['questions'][0]['expected_evidence_sha256'] = '0' * 64
    res = run_mock(proto, {'P2-D06': v2('INSUFFICIENT_EVIDENCE', '', [])})
    assert 'evidence fingerprint differs' in res['stopped'] and 'status' not in res['calls'][0]


def test_prompt_and_model_mismatch_refused():
    proto = proto_for(['P2-D06'])
    proto['prompts']['candidate_sha256'] = 'x'
    with pytest.raises(sb.StageBError, match='fingerprint'):
        run_mock(proto, {})
    proto = proto_for(['P2-D06'])
    proto['model_configuration']['model'] = 'other'
    with pytest.raises(sb.StageBError, match='model'):
        run_mock(proto, {})


def test_secret_in_model_reply_is_redacted():
    res = run_mock(proto_for(['P2-D06C']), {'P2-D06C': v2('ANSWERED', f'Within 48 hours [1][3]. {KEY}', [1, 3])})
    c = res['calls'][0]
    assert KEY not in json.dumps(res) and c['raw_redacted'] is True


def test_fixture_control_pairs_with_identical_wording_get_their_own_reply():
    assert P2['P2-D05']['question'] == P2['P2-D05C']['question']
    res = run_mock(proto_for(['P2-D05', 'P2-D05C']), {'P2-D05': v2('INSUFFICIENT_EVIDENCE', '', []),
                                                      'P2-D05C': v2('ANSWERED', 'Purchased, admissible repairs only [1][3].', [1, 3])})
    assert [c['status'] for c in res['calls']] == ['INSUFFICIENT_EVIDENCE', 'ANSWERED']


def test_kb_retrieval_path_with_fake_embedder():
    q = next(i for i in ev.load_kb_dataset(ev.KB_DATASET, 'dev')[0] if i['id'] == 'KB-041')
    proto = {**proto_for([]), 'questions': [{'id': 'KB-041', 'question': q['question'], 'retrieval': 'kb_variant_d', 'expected_evidence_sha256': ''}]}
    get_chunks, close = sb.build_evidence_sources(proto, FakeEmbedder())
    chunks = get_chunks(proto['questions'][0])
    close()
    assert len(chunks) == 4 and all(c.file.startswith('motor_') for c in chunks)
    proto['questions'][0]['expected_evidence_sha256'] = sb.evidence_sha(chunks)
    res = run_mock(proto, {'KB-041': v2('INSUFFICIENT_EVIDENCE', '', [])}, embedder=FakeEmbedder())
    assert res['calls'][0]['status'] == 'INSUFFICIENT_EVIDENCE' and res['calls'][0]['evidence_matches_protocol']


# ---------------------------------------------------------------- held-out protection and wording
def test_held_out_ids_refused():
    test_id = next(q['id'] for q in json.loads(ev.KB_DATASET.read_text(encoding='utf-8'))['questions'] if q['split'] == 'test')
    proto = {**proto_for([]), 'questions': [{'id': test_id, 'question': 'x', 'retrieval': 'kb_variant_d', 'expected_evidence_sha256': ''}]}
    with pytest.raises(sb.StageBError, match='held-out'):
        sb.build_evidence_sources(proto, FakeEmbedder())


def test_question_wording_must_match_dataset():
    proto = {**proto_for([]), 'questions': [{'id': 'KB-041', 'question': 'reworded?', 'retrieval': 'kb_variant_d', 'expected_evidence_sha256': ''}]}
    with pytest.raises(sb.StageBError, match='wording'):
        sb.build_evidence_sources(proto, FakeEmbedder())


# ---------------------------------------------------------------- archive isolation and live gating
def test_mocked_results_never_written_into_history(tmp_path):
    res = run_mock(proto_for(['P2-D06']), {'P2-D06': v2('INSUFFICIENT_EVIDENCE', '', [])})
    with pytest.raises(sb.StageBError, match='history'):
        sb.write_results(res, sb.HISTORY / 'stageb_mock_should_fail', KEY)
    assert not (sb.HISTORY / 'stageb_mock_should_fail').exists()
    dest = sb.write_results(res, tmp_path / 'dry', KEY)
    assert json.loads((dest / 'results.json').read_text(encoding='utf-8'))['label'].startswith('MOCKED')


def test_live_requires_flag_sha_and_frozen_protocol(tmp_path):
    p = tmp_path / 'p.json'
    p.write_text(json.dumps(proto_for(['P2-D06'])), encoding='utf-8')
    with pytest.raises(sb.StageBError, match='protocol-sha'):
        sb.main(['--protocol', str(p), '--live'])
    with pytest.raises(sb.StageBError, match='FROZEN'):
        sb.main(['--protocol', str(p), '--live', '--protocol-sha', hashlib.sha256(p.read_bytes()).hexdigest()])
    with pytest.raises(sb.StageBError, match='dry run needs'):
        sb.main(['--protocol', str(p)])


# ---------------------------------------------------------------- production isolation
def test_production_does_not_import_stage_b_code():
    for f in [ROOT / 'app.py', *(ROOT / 'src').glob('*.py')]:
        text = f.read_text(encoding='utf-8')
        assert 'contract_v2_eval' not in text and 'stage_b_runner' not in text and 'response_contract_prototype' not in text
    assert hashlib.sha256((ROOT / 'src' / 'rag.py').read_bytes()).hexdigest() == 'f5235d4be32174cb5bdac77ebd57c0b1d23adc21bc85fb89024a897a384b2e77'
