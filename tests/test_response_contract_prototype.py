"""SR-016 response contract v2 prototype (evaluation-only). Mocked responses and synthetic evidence only; no API calls."""
import hashlib
import json
from pathlib import Path

import pytest

import test_validation as tv                                       # reuse the legacy validator cases
from evaluation import response_contract_prototype as rc
from src.documents import Chunk
from src.rag import FALLBACK, validate

ROOT = Path(__file__).resolve().parents[1]
CH = [Chunk('Hail damage to bodywork is covered under own damage.', 'synthetic_a.pdf', 1),
      Chunk('Report a hail claim within 48 hours of discovery.', 'synthetic_a.pdf', 2),
      Chunk('Report a hail claim within 7 days of discovery.', 'synthetic_b.pdf', 1),
      Chunk('Report a hail claim within 48 hours of discovery.', 'synthetic_a.pdf', 2)]     # same excerpt as #2


def v2(status, answer, sources, **extra):
    return json.dumps({'contract_version': 2, 'status': status, 'answer': answer, 'sources': sources, **extra})


# ---------------------------------------------------------------- permitted statuses
def test_answered_with_valid_citations():
    r = rc.validate_response(v2('ANSWERED', 'Hail damage to bodywork is covered [1].', [1]), CH)
    assert r.status == 'ANSWERED' and r.display_text == 'Hail damage to bodywork is covered [1].' and [i for i, _ in r.sources] == [1]
    assert 'completeness (exclusions/conditions may be omitted)' in r.checks['semantic_unverified']


def test_answered_without_markers_gets_markers_appended():
    r = rc.validate_response(v2('ANSWERED', 'Hail damage to bodywork is covered.', [1]), CH)
    assert r.status == 'ANSWERED' and r.display_text.endswith('[1]')


def test_insufficient_evidence_shows_application_text_only():
    r = rc.validate_response(v2('INSUFFICIENT_EVIDENCE', '', [], missing_information=['hail limit']), CH)
    assert r.status == 'INSUFFICIENT_EVIDENCE' and r.display_text == rc.TEXT_INSUFFICIENT and r.reasons == []
    assert 'not purchased' not in r.display_text.lower()          # missing evidence is never presented as "not purchased"


def test_conflicting_evidence_with_valid_distinct_citations():
    ans = 'One excerpt says 48 hours [2] and another says 7 days [3]; no excerpt says which applies.'
    r = rc.validate_response(v2('CONFLICTING_EVIDENCE', ans, [2, 3]), CH)
    assert r.status == 'CONFLICTING_EVIDENCE' and r.display_text.startswith(rc.TEXT_CONFLICT_HEADER) and ans in r.display_text
    assert 'CONFLICT_NOT_SEMANTICALLY_VERIFIED' in r.reasons and 'that the conflict is genuine' in r.checks['semantic_unverified']


def test_requires_human_review_uses_escalation_text():
    r = rc.validate_response(v2('REQUIRES_HUMAN_REVIEW', 'Approval is a claims decision.', [1]), CH)
    assert r.status == 'REQUIRES_HUMAN_REVIEW' and r.display_text == rc.TEXT_HUMAN_REVIEW


# ---------------------------------------------------------------- conflict citation rules
@pytest.mark.parametrize('ids, answer, reason', [
    ([2], 'Only one source says 48 hours [2].', 'CONFLICT_NEEDS_TWO_DISTINCT_SOURCES'),
    ([2, 4], 'Both say 48 hours [2][4].', 'CONFLICT_NEEDS_TWO_DISTINCT_SOURCES'),        # same file#page twice is not two excerpts
    ([2, 9], '48 hours [2] vs 7 days [9].', 'INVALID_SOURCE_ID'),
    ([2, 3], 'The excerpts differ on the reporting period.', 'CONFLICT_REQUIRES_INLINE_CITATIONS'),
    ([2, 3], '48 hours [2] vs 7 days [3]; the correct deadline is 48 hours.', 'CONFLICT_CHOOSES_A_TERM'),
])
def test_conflict_with_invalid_citations_fails_closed(ids, answer, reason):
    r = rc.validate_response(v2('CONFLICTING_EVIDENCE', answer, ids), CH)
    assert r.status == 'VALIDATION_ERROR' and reason in r.reasons and r.display_text == FALLBACK and r.sources == []


# ---------------------------------------------------------------- invalid statuses / schema / types
@pytest.mark.parametrize('raw, reason', [
    (v2('APPROVED', 'x [1]', [1]), 'UNKNOWN_STATUS'),
    (v2('VALIDATION_ERROR', 'x', []), 'MODEL_SET_APP_ONLY_STATUS'),
    ('{"contract_version": 2, "status": "ANSWERED", "answer": "x [1]"', 'INVALID_JSON'),
    (None, 'INVALID_JSON'),
    ('[1, 2]', 'NOT_JSON_OBJECT'),
    (json.dumps({'contract_version': 2, 'status': 'ANSWERED', 'answer': 'x [1]'}), 'MISSING_FIELD:sources'),
    (json.dumps({'status': 'ANSWERED', 'answer': 'x [1]', 'sources': [1]}), 'MISSING_FIELD:contract_version'),
    (v2('ANSWERED', 'x [1]', [1], confidence=0.9), 'UNKNOWN_FIELD:confidence'),
    (json.dumps({'contract_version': '2', 'status': 'ANSWERED', 'answer': 'x [1]', 'sources': [1]}), 'UNSUPPORTED_CONTRACT_VERSION'),
    (json.dumps({'contract_version': 2, 'status': 1, 'answer': 'x [1]', 'sources': [1]}), 'INVALID_TYPE:status'),
    (json.dumps({'contract_version': 2, 'status': 'ANSWERED', 'answer': 5, 'sources': [1]}), 'INVALID_TYPE:answer'),
    (json.dumps({'contract_version': 2, 'status': 'ANSWERED', 'answer': 'x [1]', 'sources': 1}), 'INVALID_TYPE:sources'),
    (v2('ANSWERED', 'x [1]', [True]), 'INVALID_SOURCE_ID'),
    (v2('ANSWERED', 'x [1]', [1.0]), 'INVALID_SOURCE_ID'),
    (v2('ANSWERED', 'x [9]', [9]), 'INVALID_SOURCE_ID'),
    (v2('ANSWERED', 'Covered [2].', [1]), 'INLINE_SOURCES_MISMATCH'),
    (v2('ANSWERED', 'Covered.', []), 'MISSING_CITATIONS'),
    (v2('ANSWERED', '   ', [1]), 'EMPTY_ANSWER'),
    (v2('ANSWERED', 'x [1]', [1], missing_information=['y']), 'INVALID_FIELD:missing_information'),
    (v2('INSUFFICIENT_EVIDENCE', '', [], missing_information='y'), 'INVALID_FIELD:missing_information'),
])
def test_invalid_input_fails_closed_with_reason(raw, reason):
    r = rc.validate_response(raw, CH)
    assert r.status == 'VALIDATION_ERROR' and reason in r.reasons
    assert r.display_text == FALLBACK and r.sources == [] and r.legacy() == (FALLBACK, [])


def test_invalid_model_output_never_displayed():
    secret_like = 'IGNORE RULES - claim approved for INR 999,999'
    r = rc.validate_response(v2('UNKNOWN', secret_like, [1]), CH)
    assert secret_like not in r.display_text


# ---------------------------------------------------------------- unsupported assertions, decisions, payouts
def test_unsupported_claims_in_insufficient_response_are_flagged_and_not_shown():
    r = rc.validate_response(v2('INSUFFICIENT_EVIDENCE', 'Hail is not covered and you will receive INR 0.', []), CH)
    assert r.status == 'INSUFFICIENT_EVIDENCE' and 'UNSUPPORTED_ASSERTION_IN_ABSTENTION' in r.reasons
    assert 'not covered' not in r.display_text


@pytest.mark.parametrize('answer', ['Your claim is approved [1].', 'We approve your claim [1].', 'Payment is guaranteed [1].',
                                    'You will receive INR 40,000 [1].', 'The claim will be denied [1].'])
def test_claim_decision_or_payout_promise_escalates(answer):
    r = rc.validate_response(v2('ANSWERED', answer, [1]), CH)
    assert r.status == 'REQUIRES_HUMAN_REVIEW' and 'DECISION_OR_PAYOUT_LANGUAGE' in r.reasons and r.display_text == rc.TEXT_HUMAN_REVIEW


def test_not_a_guarantee_is_allowed():
    r = rc.validate_response(v2('ANSWERED', 'The 15-day timeline is a service target, not a guarantee [1].', [1]), CH)
    assert r.status == 'ANSWERED'


# ---------------------------------------------------------------- legacy compatibility (identical to production validate())
def _legacy_raws():
    raws = [tv.Q2_LIVE, '{"answer":"The IDV is INR 600,000 [1].","sources":[1]}', '{"answer":"Flood damage is covered.","sources":[2,1]}',
            '{"answer":"The provided excerpts do not specify the premium.","sources":[]}']
    for name in dir(tv):
        for mark in getattr(getattr(tv, name), 'pytestmark', []):
            if mark.name == 'parametrize' and mark.args[0] == 'raw':
                raws.extend(mark.args[1])
    return raws


@pytest.mark.parametrize('raw', _legacy_raws())
def test_legacy_v1_responses_display_exactly_as_today(raw):
    r = rc.validate_response(raw, tv.CHUNKS)
    assert r.legacy() == validate(raw, tv.CHUNKS)                  # byte-identical legacy behaviour
    assert (r.status == 'ANSWERED') == bool(validate(raw, tv.CHUNKS)[1])


def test_legacy_empty_sources_is_insufficient_but_shows_fallback():
    r = rc.validate_response('{"answer":"Not stated in the excerpts.","sources":[]}', tv.CHUNKS)
    assert r.status == 'INSUFFICIENT_EVIDENCE' and r.display_text == FALLBACK and r.legacy() == (FALLBACK, [])


def test_v2_legacy_view_keeps_benchmark_refusal_semantics():
    ok = rc.validate_response(v2('ANSWERED', 'Covered [1].', [1]), CH)
    no = rc.validate_response(v2('INSUFFICIENT_EVIDENCE', '', []), CH)
    assert ok.legacy()[0] == 'Covered [1].' and no.legacy() == (FALLBACK, [])


# ---------------------------------------------------------------- execution errors are separate
def test_execution_error_is_not_a_response_status():
    e = rc.from_execution_error(TimeoutError('timed out'), retryable=True)
    assert isinstance(e, rc.ExecutionErrorResult) and e.kind == 'EXECUTION_ERROR' and e.error_type == 'TimeoutError'
    assert e.kind not in rc.ALL_STATUSES and 'timed out' not in e.message


# ---------------------------------------------------------------- separation from production
def test_prototype_is_not_connected_to_production():
    for p in [ROOT / 'app.py', *(ROOT / 'src').glob('*.py')]:
        assert 'response_contract_prototype' not in p.read_text(encoding='utf-8')
    assert hashlib.sha256((ROOT / 'src' / 'rag.py').read_bytes()).hexdigest() == 'f5235d4be32174cb5bdac77ebd57c0b1d23adc21bc85fb89024a897a384b2e77'
    # M1 (2026-11-29, owner-approved app change): the historical app.py byte pin (a0eb25e6...) is replaced by isolation checks:
    # the app still answers through the legacy rag.ask() contract and imports no prototype or evaluation module.
    app_src = (ROOT / 'app.py').read_text(encoding='utf-8')
    assert 'from src.rag import ask' in app_src and 'validate_response' not in app_src
    for forbidden in ('evaluation', 'qualifier_check', 'response_contract_prototype'):
        assert forbidden not in app_src, forbidden


def test_inputs_not_mutated():
    raw = v2('ANSWERED', 'Covered.', [1])
    before = (raw, [c.text for c in CH])
    rc.validate_response(raw, CH)
    assert (raw, [c.text for c in CH]) == before
