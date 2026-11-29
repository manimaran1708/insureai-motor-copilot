"""Opt-in evaluation observability (Phase 2.5): raw model responses and citation-validation diagnostics.

Evaluation layer only. Nothing here changes how an answer is produced:
- src/rag.ask() and src/rag.validate() are imported and called unchanged; validate() stays authoritative.
- The raw response content is read from UsageRecorder.last (a pass-through observer) AFTER ask() returns.
- classify_validation() is a read-only mirror of validate()'s rules. It only explains, and never edits, the answer.
- Records go to a separate raw_responses.jsonl in the run's history folder; the benchmark results are untouched.

Never stored: model reasoning text, request messages, HTTP headers, API keys. All persisted text is sanitised.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from src.rag import FALLBACK, SYSTEM, validate

SCHEMA_VERSION = 1
RAW_FILE = 'raw_responses.jsonl'
MAX_CHARS = 8000          # 700 completion tokens is roughly 3,000-3,500 characters; 8,000 leaves headroom
REDACTED = '[REDACTED]'

# Capture is only allowed on synthetic evaluation data (owner decision, Phase 2.5 observability).
ALLOWED_DATASETS = {'legacy': None, 'kb': {'dev'}, 'p2diag': None}

# Secret shapes removed before anything is written (in addition to the actual API key value).
SECRET_PATTERNS = [
    re.compile(r'gsk_[A-Za-z0-9]{16,}'),                                    # Groq API keys
    re.compile(r'\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{16,}'),                  # OpenAI / Anthropic style keys
    re.compile(r'\bAKIA[0-9A-Z]{16}\b'),                                     # AWS access key IDs
    re.compile(r'(?i)\bbearer\s+[A-Za-z0-9._~+/=-]{16,}'),                   # bearer tokens
    re.compile(r'(?i)\bauthorization\s*[:=]\s*\S+(?:\s+\S+)?'),             # authorization headers
    re.compile(r'(?i)\b(?:GROQ_API_KEY|api[_-]?key)\s*[:=]\s*["\']?[^\s"\',}]+'),  # key=value assignments
]
# SR-019: provider account identifiers in error messages (e.g. "... in organization `org_...` ..."). Narrow on purpose:
# prefixed provider IDs only, and a back-ticked value right after the word organization/organisation (the word is kept).
PROVIDER_ID_PATTERNS = [
    (re.compile(r'\b(?:org|proj|acct|user)_[A-Za-z0-9]{12,}\b'), REDACTED),
    (re.compile(r'(?i)(\borgani[sz]ation\s+)`[^`\s]{1,100}`'), r'\1`' + REDACTED + '`'),
]


def redact_provider_ids(text):
    """Remove provider organisation/account identifiers; leaves policy numbers such as ABC-DEMO-001 untouched."""
    for pattern, repl in PROVIDER_ID_PATTERNS:
        text = pattern.sub(repl, text)
    return text

ACCEPTED = {'ACCEPTED', 'ACCEPTED_CITATIONS_APPENDED'}
REJECTION_REASONS = ('NO_RESPONSE_CONTENT', 'INVALID_JSON', 'NOT_JSON_OBJECT', 'MISSING_ANSWER_KEY',
                     'MISSING_SOURCES_KEY', 'INVALID_ANSWER_TYPE', 'EMPTY_ANSWER', 'INVALID_SOURCES_TYPE',
                     'EMPTY_SOURCES', 'INVALID_SOURCE_ID', 'SOURCE_ID_OUT_OF_RANGE', 'INLINE_SOURCES_MISMATCH')


class CaptureNotAllowed(Exception):
    """Raw response capture was requested for a dataset or execution context that is not approved."""


def check_capture_allowed(dataset, split=None, *, retrieval_only=False, other_modes=()):
    """Raise CaptureNotAllowed unless this is an approved synthetic evaluation run that calls the model."""
    if dataset not in ALLOWED_DATASETS:
        raise CaptureNotAllowed(f'raw response capture is not allowed for dataset {dataset!r}')
    splits = ALLOWED_DATASETS[dataset]
    if splits is not None and split not in splits:
        raise CaptureNotAllowed(f'raw response capture is only allowed for the {sorted(splits)} split of {dataset!r} '
                                f'(the held-out test split is never captured)')
    if retrieval_only:
        raise CaptureNotAllowed('raw response capture needs model calls; it cannot be combined with --retrieval-only')
    if other_modes:
        raise CaptureNotAllowed(f'raw response capture cannot be combined with {", ".join(other_modes)}')


def sanitize(text, secret='', limit=MAX_CHARS):
    """Redact the real key and secret-shaped strings, then cap the length.
    Returns a dict; the hash is of the redacted, untruncated text (never of text containing a secret)."""
    if text is None:
        return {'text': None, 'redacted': False, 'truncated': False, 'original_chars': 0, 'sha256': None}
    text = str(text)
    clean = text.replace(secret, REDACTED) if secret else text
    for pattern in SECRET_PATTERNS:
        clean = pattern.sub(REDACTED, clean)
    clean = redact_provider_ids(clean)
    out = {'redacted': clean != text, 'original_chars': len(text),
           'sha256': hashlib.sha256(clean.encode('utf-8')).hexdigest()}
    out['truncated'] = len(clean) > limit
    out['text'] = clean[:limit] if out['truncated'] else clean
    return out


def classify_validation(raw, n_chunks):
    """Read-only explanation of src/rag.validate(raw, chunks). Mirrors its checks in the same order:
    json.loads -> obj['answer'], obj['sources'] -> answer str / non-blank -> sources list / non-empty ->
    every ID an int (type() is int, so bool/float/str fail) in 1..n -> inline [n] set equals sources set (if any).
    Returns (label, detail). Label is ACCEPTED, ACCEPTED_CITATIONS_APPENDED or one of REJECTION_REASONS."""
    if not isinstance(raw, (str, bytes, bytearray)):
        return 'NO_RESPONSE_CONTENT', f'response content is {type(raw).__name__}'
    try:
        obj = json.loads(raw)
    except ValueError as e:
        return 'INVALID_JSON', type(e).__name__
    if not isinstance(obj, dict):
        return 'NOT_JSON_OBJECT', f'top-level JSON is {type(obj).__name__}'
    if 'answer' not in obj:
        return 'MISSING_ANSWER_KEY', None
    if 'sources' not in obj:
        return 'MISSING_SOURCES_KEY', None
    answer, ids = obj['answer'], obj['sources']
    if not isinstance(answer, str):
        return 'INVALID_ANSWER_TYPE', f'answer is {type(answer).__name__}'
    if not answer.strip():
        return 'EMPTY_ANSWER', None
    if not isinstance(ids, list):
        return 'INVALID_SOURCES_TYPE', f'sources is {type(ids).__name__}'
    if not ids:
        return 'EMPTY_SOURCES', None
    for i in ids:                                   # validate() uses any(): the first offending ID decides
        if type(i) is not int:
            return 'INVALID_SOURCE_ID', f'{i!r} is {type(i).__name__}, not int'
        if not 1 <= i <= n_chunks:
            return 'SOURCE_ID_OUT_OF_RANGE', f'{i} not in 1..{n_chunks}'
    inline = {int(i) for i in re.findall(r'\[(\d+)\]', answer)}
    if inline and inline != set(ids):
        return 'INLINE_SOURCES_MISMATCH', f'inline {sorted(inline)} vs sources {sorted(set(ids))}'
    return ('ACCEPTED', None) if inline else ('ACCEPTED_CITATIONS_APPENDED', None)


def model_answer_text(raw):
    """The 'answer' string the model wrote (before validation), if the content is a JSON object with one."""
    try:
        obj = json.loads(raw)
        return obj.get('answer') if isinstance(obj, dict) and isinstance(obj.get('answer'), str) else None
    except (TypeError, ValueError):
        return None


def diagnose(raw, chunks, final_answer, final_source_ids):
    """Compare the classifier with the real validator for one response. Never changes the final answer.
    Returns validation fields for the diagnostic record."""
    label, detail = classify_validation(raw, len(chunks))
    replay_answer, replay_sources = validate(raw, chunks)               # authoritative, pure, deterministic
    replay_ids = [i for i, _ in replay_sources]
    replay_matches = replay_answer == final_answer and replay_ids == list(final_source_ids)
    rejected_by_validator = not final_source_ids                        # an accepted answer always has >= 1 source
    agrees = (label not in ACCEPTED) == rejected_by_validator
    if agrees and label == 'ACCEPTED_CITATIONS_APPENDED':
        agrees = final_answer != model_answer_text(raw)
    if not (agrees and replay_matches):
        outcome = 'VALIDATION_CLASSIFIER_DISAGREEMENT'
    elif label in ACCEPTED:
        outcome = label
    else:
        outcome = 'REJECTED_FALLBACK'
    return {'validation_outcome': outcome,
            'validation_failure_reason': None if label in ACCEPTED else label,
            'validation_detail': detail,
            'classifier_label': label,
            'classifier_agrees_with_validator': agrees,
            'validator_replay_matches_final': replay_matches,
            'fallback_used': final_answer == FALLBACK and not final_source_ids,
            'model_text_equals_fallback': model_answer_text(raw) == FALLBACK}


def response_content(response):
    """Only message.content is read. Reasoning fields and request data are never touched."""
    try:
        return response.choices[0].message.content
    except (AttributeError, IndexError, TypeError):
        return None


def partial_from_error(exc):
    """Partial generation text only if the provider already returned it in the error body (Groq json_validate_failed
    puts it in error.failed_generation). Nothing is reconstructed; returns None when unavailable."""
    body = getattr(exc, 'body', None)
    if isinstance(body, dict):
        err = body.get('error', body)
        if isinstance(err, dict) and isinstance(err.get('failed_generation'), str):
            return err['failed_generation']
    return None


def prompt_sha256():
    return hashlib.sha256(SYSTEM.encode()).hexdigest()


class RawCapture:
    """Collects one diagnostic record per question; written once, exclusively, into the history folder."""

    def __init__(self, run_id, dataset, split, secret=''):
        self.run_id, self.dataset, self.split, self._secret = run_id, dataset, split, secret
        self.prompt_sha256 = prompt_sha256()
        self.records = []

    def _base(self, item, evidence_sha256, attempts):
        kind = item.get('kind')
        return {'schema_version': SCHEMA_VERSION, 'run_id': self.run_id, 'question_id': str(item.get('id')),
                'dataset': self.dataset, 'split': self.split,
                'execution_mode': 'fixture' if kind in ('fixture', 'fixture_control') else 'end_to_end',
                'prompt_sha256': self.prompt_sha256, 'evidence_sha256': evidence_sha256, 'attempts': attempts}

    def _text(self, prefix, text):
        s = sanitize(text, self._secret)
        return {prefix: s['text'], f'{prefix}_redacted': s['redacted'], f'{prefix}_truncated': s['truncated'],
                f'{prefix}_original_chars': s['original_chars'], f'{prefix}_sha256': s['sha256']}

    def _finish(self, rec):
        rec['redacted'] = any(v for k, v in rec.items() if k.endswith('_redacted'))
        rec['truncated'] = any(v for k, v in rec.items() if k.endswith('_truncated'))
        self.records.append(rec)
        return rec

    def add_success(self, item, chunks, response, answer, sources, evidence_sha256, attempts):
        """Called after ask() returned. response is UsageRecorder.last (None if ask() made no model call)."""
        ids = [i for i, _ in sources]
        rec = {**self._base(item, evidence_sha256, attempts), 'status': 'EVALUATED', 'execution_error': None,
               'model_called': response is not None}
        raw = response_content(response) if response is not None else None
        rec.update(self._text('raw_response', raw))
        rec.update(self._text('final_answer', answer))
        rec['accepted_source_ids'] = ids
        if response is None:                         # ask() returns FALLBACK without a call when there are no excerpts
            rec.update({'validation_outcome': 'NO_MODEL_CALL', 'validation_failure_reason': None,
                        'validation_detail': 'no excerpts were supplied, so ask() returned the fallback without a call',
                        'fallback_used': answer == FALLBACK and not ids})
        else:
            rec.update(diagnose(raw, chunks, answer, ids))
        return self._finish(rec)

    def add_error(self, item, status, exc, evidence_sha256, attempts, phase):
        """Execution failure (API/pipeline/token limit). No validation label: validation never ran."""
        rec = {**self._base(item, evidence_sha256, attempts), 'status': status, 'model_called': phase == 'generation',
               'execution_error': {'phase': phase, 'status': status, 'error_type': type(exc).__name__,
                                   'http_status': getattr(exc, 'status_code', None)}}
        msg = sanitize(str(exc), self._secret, limit=2000)
        rec['execution_error'].update(message=msg['text'], message_redacted=msg['redacted'], message_truncated=msg['truncated'])
        partial = partial_from_error(exc)
        rec.update(self._text('raw_response', partial))
        rec['raw_response_source'] = 'provider_error_body.failed_generation' if partial is not None else None
        rec['partial_response_available'] = partial is not None
        rec.update(self._text('final_answer', None))
        rec.update({'accepted_source_ids': None, 'validation_outcome': 'NOT_APPLICABLE_EXECUTION_ERROR',
                    'validation_failure_reason': None, 'fallback_used': None})
        rec['redacted'] = rec['execution_error']['message_redacted'] or rec['raw_response_redacted']
        rec['truncated'] = rec['execution_error']['message_truncated'] or rec['raw_response_truncated']
        self.records.append(rec)
        return rec

    def add_capture_failure(self, item, exc):
        """A bug in capture must never break or alter the evaluation; it is recorded instead."""
        rec = {**self._base(item, None, None), 'status': 'CAPTURE_ERROR', 'model_called': None,
               'execution_error': {'phase': 'capture', 'error_type': type(exc).__name__,
                                   'message': sanitize(str(exc), self._secret, limit=500)['text']},
               'validation_outcome': 'NOT_RECORDED', 'redacted': None, 'truncated': None}
        self.records.append(rec)
        return rec

    def summary(self):
        counts = {}
        for r in self.records:
            counts[r['validation_outcome']] = counts.get(r['validation_outcome'], 0) + 1
        return {'enabled': True, 'file': RAW_FILE, 'schema_version': SCHEMA_VERSION, 'run_id': self.run_id,
                'records': len(self.records), 'validation_outcomes': dict(sorted(counts.items())),
                'disagreements': sum(r['validation_outcome'] == 'VALIDATION_CLASSIFIER_DISAGREEMENT' for r in self.records),
                'redacted_records': sum(bool(r.get('redacted')) for r in self.records),
                'truncated_records': sum(bool(r.get('truncated')) for r in self.records)}

    def write(self, directory):
        """Exclusive create: refuses to overwrite an existing diagnostic file. Final secret check before writing."""
        path = Path(directory) / RAW_FILE
        lines = [json.dumps(r, ensure_ascii=False, sort_keys=True) for r in self.records]
        blob = '\n'.join(lines)
        if self._secret and self._secret in blob:
            raise RuntimeError('refusing to write diagnostic records: the API key value survived sanitisation')
        with open(path, 'x', encoding='utf-8') as f:
            f.write(blob + ('\n' if lines else ''))
        return path
