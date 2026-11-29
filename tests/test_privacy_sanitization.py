"""SR-019: provider organisation/account identifiers are redacted before persistence. Fictional identifiers only; offline."""
import json
from types import SimpleNamespace as NS

import pytest

from evaluation import observability as ob
from evaluation import run_eval as ev
from evaluation import stage_b_runner as sb
from src import knowledge_base as kb

FAKE_ORG = 'org_FAKE0example0example0001'          # fictional, provider-shaped
FAKE_KEY = 'gsk_FAKEprivacytestkey000000000000001'
RATE_LIMIT_MSG = ("Error code: 429 - {'error': {'message': 'Rate limit reached for model `openai/gpt-oss-120b` in organization "
                  f"`{FAKE_ORG}` service tier `on_demand` on tokens per minute (TPM): Limit 8000, Used 6426, Requested 1605. "
                  "Please try again in 232ms.', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}")


def test_rate_limit_message_redacts_org_but_keeps_useful_detail():
    s = ob.sanitize(RATE_LIMIT_MSG, FAKE_KEY)
    assert FAKE_ORG not in s['text'] and s['redacted'] is True
    for keep in ('Error code: 429', 'Rate limit reached', 'openai/gpt-oss-120b', 'Limit 8000', 'rate_limit_exceeded', 'organization `'):
        assert keep in s['text'], keep


@pytest.mark.parametrize('text, secret', [
    ('project proj_FAKEexample000000000001 exceeded quota', 'proj_FAKEexample000000000001'),
    ('account acct_FAKEexample000000000002 suspended', 'acct_FAKEexample000000000002'),
    ('in organisation `acme-demo-team` limits apply', 'acme-demo-team'),
    ('in organization `FAKE-ORG-NAME` limits apply', 'FAKE-ORG-NAME'),
])
def test_other_provider_identifier_shapes(text, secret):
    assert secret not in ob.sanitize(text)['text']


@pytest.mark.parametrize('text', [f'key {FAKE_KEY}', 'Authorization: Bearer abcdefghijklmnop12345678', 'GROQ_API_KEY=somethingsecret'])
def test_existing_credential_redaction_preserved(text):
    s = ob.sanitize(text, FAKE_KEY)
    assert s['redacted'] and 'somethingsecret' not in s['text'] and FAKE_KEY not in s['text'] and 'abcdefghijklmnop12345678' not in s['text']


@pytest.mark.parametrize('text', ['Policy number MTR-DEMO-001 (fictional).', 'Registration DEMO-REG-0001, engine ENG-DEMO-0001.',
                                  'Claim reference CLM_2027_000123 was issued.', 'The insurer organisation reviews claims.',
                                  'Total deductible INR 3,500 per claim.', 'user_id is shown on the form'])
def test_policy_identifiers_and_ordinary_text_not_redacted(text):
    s = ob.sanitize(text)
    assert s['text'] == text and s['redacted'] is False


def test_benchmark_runner_error_field_no_longer_bypasses():
    assert ev.scrub(RATE_LIMIT_MSG + ' ' + FAKE_KEY, FAKE_KEY).count('***') == 1
    assert FAKE_ORG not in ev.scrub(RATE_LIMIT_MSG, FAKE_KEY)

    class Err(Exception):
        status_code = 429
    item = {i['question']: i for i in ev.load_dataset()}['What is the IDV?']

    def ask(*a):
        raise Err(RATE_LIMIT_MSG)
    r = ev.run_question(item, lambda q: [NS(file='a.pdf', page=1, text='x')], ask, FAKE_KEY, 'm', max_attempts=1)
    assert r['status'] == 'API_ERROR' and r['http_status'] == 429 and FAKE_ORG not in r['error'] and 'Rate limit reached' in r['error']


def test_stage_b_execution_error_message_redacted():
    p2 = {i['id']: i for i in ev.load_p2_diagnostics()}
    chunks = ev.fixture_chunks(p2['P2-D06'])
    proto = {'status': 'DRAFT', 'prompts': {'candidate_sha256': __import__('evaluation.contract_v2_eval', fromlist=['x']).CANDIDATE_SHA256},
             'questions': [{'id': 'P2-D06', 'question': p2['P2-D06']['question'], 'retrieval': 'fixture',
                            'expected_evidence_sha256': sb.evidence_sha(chunks)}],
             'model_configuration': {'model': 'openai/gpt-oss-120b'}, 'retrieval_configuration': {'top_k': 4},
             'budget': {'hard_limit_tokens': 18000, 'max_logical_calls': 12}}
    current = {}
    factory = sb.mock_client_factory({'P2-D06': {'raise': 'RateLimitError', 'status_code': 429, 'message': RATE_LIMIT_MSG}}, {}, current)
    res = sb.run(proto, 'sha', key=FAKE_KEY, model='openai/gpt-oss-120b', client_factory=factory, mocked=True,
                 before_call=lambda it: current.update(id=it['id']))
    err = res['calls'][0]['execution_error']
    assert err['kind'] == 'RATE_LIMIT' and err['http_status'] == 429 and FAKE_ORG not in json.dumps(res)


def test_app_error_messages_never_contain_provider_text():
    class Err(Exception):
        status_code = 429
    kind, msg = kb.classify_error(Err(RATE_LIMIT_MSG))
    assert kind == 'RATE_LIMIT' and FAKE_ORG not in msg and 'organization' not in msg
