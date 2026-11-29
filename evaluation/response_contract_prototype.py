"""SR-016 structured response contract v2 - OFFLINE, EVALUATION-ONLY PROTOTYPE.

Not used by app.py or src/rag.py and not part of production. Design: evaluation/phase25/sr016_response_contract_v2.md.
It reads production names (FALLBACK, validate) only to guarantee legacy compatibility; it never modifies them.
Statuses proposed by the model are untrusted; the application decides the final status. VALIDATION_ERROR is application-only.
Execution errors (failed calls) are a separate result type and never pass through the contract validator.
Schema checks are deterministic; they do NOT establish that an answer is true, complete or that a conflict is genuine.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from src.rag import FALLBACK, validate as legacy_validate          # read-only use for v1 compatibility

CONTRACT_VERSION = 2
MODEL_STATUSES = ('ANSWERED', 'INSUFFICIENT_EVIDENCE', 'CONFLICTING_EVIDENCE', 'REQUIRES_HUMAN_REVIEW')
APP_ONLY_STATUSES = ('VALIDATION_ERROR',)
ALL_STATUSES = MODEL_STATUSES + APP_ONLY_STATUSES
REQUIRED = {'contract_version', 'status', 'answer', 'sources'}
OPTIONAL = {'missing_information'}

TEXT_INSUFFICIENT = ('The retrieved policy excerpts do not contain enough information to answer this question. '
                     'Please check the full policy documents or contact the insurer.')
TEXT_CONFLICT_HEADER = ('The policy excerpts appear to differ on this point. The relevant passages are shown below with their '
                        'sources; please confirm with the insurer before relying on either.')
TEXT_HUMAN_REVIEW = ('This question needs review by authorized claims staff. This assistant cannot approve, deny or promise '
                     'payment of any claim.')
TEXT_VALIDATION_ERROR = FALLBACK

DECISION_LANGUAGE = re.compile(
    r"\b(?:claim|it|this claim)\s+(?:is|has been|will be)\s+(?:approved|accepted|rejected|denied)\b"
    r"|\bwe\s+(?:approve|deny|reject)\b|\b(?:approve|deny)\s+(?:your|the|this)\s+claim\b"
    r"|(?<!not a )(?<!no )\bguarantee[sd]?\b|\bwill\s+(?:definitely|certainly)\s+(?:be paid|receive|get)\b"
    r"|\byou\s+will\s+(?:receive|be paid|get)\s+(?:inr|rs\.?|\d)", re.I)
POLICY_ASSERTION = re.compile(
    r"\d|\binr\b|\brs\.?\b|\b(?:is|are|was|were)\s+(?:not\s+)?(?:covered|excluded|payable|included|purchased)\b"
    r"|\bnot purchased\b|\byou\s+will\s+(?:receive|be paid|get)\b|\bthe policy (?:covers|pays|excludes)\b", re.I)
CHOOSING = re.compile(r"\bthe (?:correct|applicable|valid|right) (?:deadline|period|amount|limit|term|rule) is\b", re.I)
INLINE = re.compile(r'\[(\d+)\]')


@dataclass
class ResponseResult:
    status: str
    display_text: str
    sources: list = field(default_factory=list)          # [(id, chunk)] - validated only
    model_status: object = None
    reasons: list = field(default_factory=list)
    contract_version: object = None
    checks: dict = field(default_factory=dict)
    _legacy: tuple = None

    def legacy(self):
        """(answer, sources) as today's callers expect. v1 responses: exactly validate()'s result.
        v2: ANSWERED -> (display_text, sources); every other status -> (FALLBACK, [])."""
        if self._legacy is not None:
            return self._legacy
        return (self.display_text, list(self.sources)) if self.status == 'ANSWERED' else (FALLBACK, [])


@dataclass
class ExecutionErrorResult:
    """A failed call (timeout, HTTP error, token limit). Not a response status; never shown as model content."""
    kind: str
    error_type: str
    retryable: bool
    message: str = 'The request could not be completed. Please try again later.'


def from_execution_error(exc, retryable=False):
    return ExecutionErrorResult('EXECUTION_ERROR', type(exc).__name__, bool(retryable))


def _error(reasons, model_status=None, version=None, checks=None):
    return ResponseResult('VALIDATION_ERROR', TEXT_VALIDATION_ERROR, [], model_status, list(reasons), version, checks or {})


def _ids_ok(ids, n):
    return isinstance(ids, list) and all(type(i) is int and 1 <= i <= n for i in ids)


def _semantic_unverified(status):
    base = ['factual correctness of displayed text', 'that each cited excerpt supports the sentence citing it']
    return {'ANSWERED': base + ['completeness (exclusions/conditions may be omitted)'],
            'CONFLICTING_EVIDENCE': base + ['that the conflict is genuine', 'that no precedence rule in the excerpts resolves it'],
            'INSUFFICIENT_EVIDENCE': ['that the evidence really is insufficient'],
            'REQUIRES_HUMAN_REVIEW': ['that escalation was appropriate']}.get(status, [])


def validate_response(raw, chunks):
    """Validate a raw model response against contract v2 (or legacy v1). Returns ResponseResult. Never raises on bad input."""
    n = len(chunks)
    try:
        obj = json.loads(raw)
    except (TypeError, ValueError):
        return _error(['INVALID_JSON'])
    if not isinstance(obj, dict):
        return _error(['NOT_JSON_OBJECT'])
    keys = set(obj)
    # ---- legacy v1: {"answer", "sources"} only -> today's validate(), display identical to production
    if 'status' not in keys and 'contract_version' not in keys and keys <= {'answer', 'sources'}:
        answer, sources = legacy_validate(raw, chunks)
        if sources:
            status, reasons = 'ANSWERED', ['LEGACY_V1']
        elif keys == {'answer', 'sources'} and obj.get('sources') == [] and isinstance(obj.get('answer'), str):
            status, reasons = 'INSUFFICIENT_EVIDENCE', ['LEGACY_V1', 'LEGACY_EMPTY_SOURCES']
        else:
            status, reasons = 'VALIDATION_ERROR', ['LEGACY_V1', 'LEGACY_REJECTED']
        return ResponseResult(status, answer, sources, None, reasons, 1,
                              {'deterministic': ['legacy validate()'], 'semantic_unverified': _semantic_unverified(status)},
                              _legacy=(answer, sources))
    # ---- v2 strict schema
    missing = sorted(REQUIRED - keys)
    extra = sorted(keys - REQUIRED - OPTIONAL)
    if missing or extra:
        return _error([f'MISSING_FIELD:{m}' for m in missing] + [f'UNKNOWN_FIELD:{x}' for x in extra])
    version, status, answer, ids = obj['contract_version'], obj['status'], obj['answer'], obj['sources']
    if type(version) is not int or version != CONTRACT_VERSION:
        return _error(['UNSUPPORTED_CONTRACT_VERSION'], status if isinstance(status, str) else None)
    if not isinstance(status, str):
        return _error(['INVALID_TYPE:status'], None, version)
    if status in APP_ONLY_STATUSES:
        return _error(['MODEL_SET_APP_ONLY_STATUS'], status, version)
    if status not in MODEL_STATUSES:
        return _error(['UNKNOWN_STATUS'], status, version)
    if not isinstance(answer, str):
        return _error(['INVALID_TYPE:answer'], status, version)
    if not isinstance(ids, list):
        return _error(['INVALID_TYPE:sources'], status, version)
    if not _ids_ok(ids, n):
        return _error(['INVALID_SOURCE_ID'], status, version)
    if 'missing_information' in obj:
        mi = obj['missing_information']
        if status != 'INSUFFICIENT_EVIDENCE' or not isinstance(mi, list) or len(mi) > 5 or \
                any(not isinstance(x, str) or len(x) > 200 for x in mi):
            return _error(['INVALID_FIELD:missing_information'], status, version)
    ids = list(dict.fromkeys(ids))
    srcs = [(i, chunks[i - 1]) for i in ids]
    inline = {int(i) for i in INLINE.findall(answer)}
    det = ['schema and types', 'citation IDs in range']
    reasons = []

    if status in ('ANSWERED', 'CONFLICTING_EVIDENCE'):
        if not answer.strip():
            return _error(['EMPTY_ANSWER'], status, version)
        if not ids:
            return _error(['MISSING_CITATIONS'], status, version)
        if inline and inline != set(ids):
            return _error(['INLINE_SOURCES_MISMATCH'], status, version)
        if DECISION_LANGUAGE.search(answer):
            return ResponseResult('REQUIRES_HUMAN_REVIEW', TEXT_HUMAN_REVIEW, srcs, status, ['DECISION_OR_PAYOUT_LANGUAGE'], version,
                                  {'deterministic': det + ['decision/payout language'], 'semantic_unverified': _semantic_unverified('REQUIRES_HUMAN_REVIEW')})
        det += ['inline citation parity', 'no decision/payout language']
    if status == 'ANSWERED':
        text = answer if inline else answer.rstrip() + ' ' + ' '.join(f'[{i}]' for i in ids)
        return ResponseResult('ANSWERED', text, srcs, status, reasons, version,
                              {'deterministic': det, 'semantic_unverified': _semantic_unverified('ANSWERED')})
    if status == 'CONFLICTING_EVIDENCE':
        distinct = {(c.file, c.page) for _, c in srcs}
        if len(ids) < 2 or len(distinct) < 2:
            return _error(['CONFLICT_NEEDS_TWO_DISTINCT_SOURCES'], status, version)
        if not inline:
            return _error(['CONFLICT_REQUIRES_INLINE_CITATIONS'], status, version)
        if CHOOSING.search(answer):
            return _error(['CONFLICT_CHOOSES_A_TERM'], status, version)
        det += ['>= 2 distinct cited excerpts', 'every source cited inline', 'no choosing phrase']
        return ResponseResult('CONFLICTING_EVIDENCE', TEXT_CONFLICT_HEADER + '\n\n' + answer, srcs, status,
                              ['CONFLICT_NOT_SEMANTICALLY_VERIFIED'], version,
                              {'deterministic': det, 'semantic_unverified': _semantic_unverified('CONFLICTING_EVIDENCE')})
    if status == 'INSUFFICIENT_EVIDENCE':
        if POLICY_ASSERTION.search(answer) or any(POLICY_ASSERTION.search(x) for x in obj.get('missing_information', [])):
            reasons.append('UNSUPPORTED_ASSERTION_IN_ABSTENTION')       # model text is not displayed anyway
        det += ['application text displayed (model text suppressed)']
        return ResponseResult('INSUFFICIENT_EVIDENCE', TEXT_INSUFFICIENT, srcs, status, reasons, version,
                              {'deterministic': det, 'semantic_unverified': _semantic_unverified('INSUFFICIENT_EVIDENCE')})
    # REQUIRES_HUMAN_REVIEW
    det += ['application escalation text displayed']
    return ResponseResult('REQUIRES_HUMAN_REVIEW', TEXT_HUMAN_REVIEW, srcs, status, reasons, version,
                          {'deterministic': det, 'semantic_unverified': _semantic_unverified('REQUIRES_HUMAN_REVIEW')})
