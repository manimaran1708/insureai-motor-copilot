"""SR-016 Stage B - evaluation-only contract-v2 call function. NOT production; not imported by app.py or src/.

Builds the candidate prompt from the production v2 prompt (replacing only its final JSON-contract sentences), reuses
src.rag.messages() for the user message, calls Groq with the production generation settings, and validates the raw reply with
evaluation.response_contract_prototype.validate_response().

Unavoidable duplication: src.rag.ask() hard-codes the v2 prompt and validate(); using another prompt without editing src/rag.py
requires repeating the 3-line Groq call and its settings here. Risk: the settings could drift from production. Mitigation:
tests/test_contract_v2_eval.py asserts that the settings below equal the literals in src/rag.py.
"""
from __future__ import annotations

import hashlib
import time

from src import rag
from evaluation.response_contract_prototype import ResponseResult, TEXT_INSUFFICIENT, validate_response

CANDIDATE_SHA256 = 'f1eaa0308c220340e6ca5402423a2e470498e4d71d83af69881d1515ec0675c1'
V2_TAIL = ('Return JSON only, with keys answer (string) and sources (list of integer excerpt IDs). Include inline citations [1], [2] '
           'etc. for every factual policy claim. If insufficient evidence, return an empty sources list. Never approve or deny a real claim.')
CONTRACT_TAIL = ('Return JSON only, with keys contract_version (the integer 2), status, answer (string) and sources (list of integer excerpt IDs). '
                 'Set status to ANSWERED when the excerpts support an answer; INSUFFICIENT_EVIDENCE when the excerpts do not contain the answer; '
                 'CONFLICTING_EVIDENCE when excerpts disagree and no excerpt states which applies; REQUIRES_HUMAN_REVIEW when the question asks '
                 'for a claim decision, approval, denial or payout promise. Include inline citations [1], [2] etc. for every factual policy claim. '
                 'For CONFLICTING_EVIDENCE, cite every conflicting excerpt inline and do not choose between them. For INSUFFICIENT_EVIDENCE, '
                 'sources may be empty and you may add missing_information (a list of short strings). Never approve or deny a real claim.')
# generation settings - must equal src/rag.py ask() (pinned by a test)
SETTINGS = {'temperature': 0, 'max_completion_tokens': 700, 'response_format': {'type': 'json_object'}}
CLIENT_OPTIONS = {'timeout': 30.0, 'max_retries': 1}


def candidate_prompt():
    if not rag.SYSTEM.endswith(V2_TAIL):
        raise RuntimeError('production v2 prompt changed - the Stage B candidate cannot be derived')
    prompt = rag.SYSTEM[: -len(V2_TAIL)] + CONTRACT_TAIL
    if hashlib.sha256(prompt.encode()).hexdigest() != CANDIDATE_SHA256:
        raise RuntimeError('candidate prompt fingerprint mismatch')
    return prompt


def candidate_messages(question, chunks):
    msgs = rag.messages(question, chunks)                     # same user message (question + numbered excerpts) as production
    return [{'role': 'system', 'content': candidate_prompt()}] + msgs[1:]


def _usage(response):
    u = getattr(response, 'usage', None)
    details = getattr(u, 'completion_tokens_details', None) if u else None
    try:
        finish = response.choices[0].finish_reason
    except (AttributeError, IndexError, TypeError):
        finish = None
    return {'prompt_tokens': getattr(u, 'prompt_tokens', None), 'completion_tokens': getattr(u, 'completion_tokens', None),
            'reasoning_tokens': getattr(details, 'reasoning_tokens', None) if details else None,
            'total_tokens': getattr(u, 'total_tokens', None), 'finish_reason': finish}


def ask_contract_v2(question, chunks, key, model, client_factory=None):
    """Returns dict(result=ResponseResult, raw=str|None, usage=dict, latency_s=float, request_settings=dict, model_called=bool).
    Exceptions from the API are NOT caught here: the runner records them as execution errors (never as response statuses).
    client_factory lets offline tests inject a mock client; default is groq.Groq."""
    if not chunks:
        res = ResponseResult('INSUFFICIENT_EVIDENCE', TEXT_INSUFFICIENT, [], None, ['NO_EXCERPTS_NO_MODEL_CALL'], None, {})
        return {'result': res, 'raw': None, 'usage': {}, 'latency_s': 0.0, 'request_settings': None, 'model_called': False}
    if client_factory is None:
        from groq import Groq as client_factory
    client = client_factory(api_key=key, **CLIENT_OPTIONS)
    t0 = time.perf_counter()
    response = client.chat.completions.create(model=model, messages=candidate_messages(question, chunks), **SETTINGS)
    latency = time.perf_counter() - t0
    try:
        raw = response.choices[0].message.content                # message content only; reasoning fields are never read
    except (AttributeError, IndexError, TypeError):
        raw = None
    return {'result': validate_response(raw, chunks), 'raw': raw, 'usage': _usage(response), 'latency_s': round(latency, 3),
            'request_settings': {'model': model, **SETTINGS}, 'model_called': True}
