"""SR-016 Stage B runner - evaluation-only, opt-in. Does not modify or reuse the benchmark scoring in run_eval.py.

Default = MOCKED dry run (no network). Live mode needs --live, a FROZEN protocol and its exact SHA-256 (--protocol-sha).
Order, questions, fixtures, retrieval and evidence fingerprints come from the frozen protocol. Stops on the first execution error
(including a completion-token-limit failure), on a budget-check failure, on an evidence/prompt fingerprint mismatch, on a model
mismatch, and on credential exposure. Results go to evaluation/results/history/stageb_<UTC>_<label>/ (live only); mocked runs
can never write into history.
Usage:
  python -m evaluation.stage_b_runner --protocol <file> --mock-responses <json> --out <dir>            (dry run)
  python -m evaluation.stage_b_runner --protocol <file> --protocol-sha <sha> --live --label <name>     (live; approval required)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace as NS

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

HISTORY = ROOT / 'evaluation' / 'results' / 'history'
SECRET_SHAPES = re.compile(r'gsk_[A-Za-z0-9]{16,}|\bBearer\s+[A-Za-z0-9._-]{16,}', re.I)


class StageBError(Exception):
    """Refusal before or during a run (message is safe to show)."""


def evidence_sha(chunks):
    return hashlib.sha256('\n\x1e'.join(f'{c.file}#{c.page}\n{c.text}' for c in chunks).encode('utf-8')).hexdigest()


def load_protocol(path, expected_sha=None, require_frozen=False):
    p = Path(path)
    data = p.read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    if expected_sha is not None and sha != expected_sha:
        raise StageBError('protocol fingerprint mismatch')
    proto = json.loads(data.decode('utf-8'))
    if require_frozen and proto.get('status') != 'FROZEN':
        raise StageBError('live execution requires a FROZEN protocol')
    return proto, sha


def build_evidence_sources(proto, embedder=None):
    """Retrieval and fixtures exactly as the frozen protocol states; returns (get_chunks(item) -> chunks, close())."""
    from src import knowledge_base as kb
    from src.retrieval import VectorIndex
    from evaluation import run_eval as ev
    dev_ids = {i['id'] for i in ev.load_kb_dataset(ev.KB_DATASET, 'dev')[0]}          # held-out split is never loaded
    dev_q = {i['id']: i['question'] for i in ev.load_kb_dataset(ev.KB_DATASET, 'dev')[0]}
    p2 = {i['id']: i for i in ev.load_p2_diagnostics()}
    legacy = {str(i['id']): i for i in ev.load_dataset()}
    for it in proto['questions']:
        if it['retrieval'] == 'kb_variant_d':
            if it['id'] not in dev_ids:
                raise StageBError(f"{it['id']} is not a development question (held-out protection)")
            if dev_q[it['id']] != it['question']:
                raise StageBError(f"{it['id']} wording differs from the dataset")
        elif it['retrieval'] == 'fixture':
            if it['id'] not in p2 or p2[it['id']]['question'] != it['question']:
                raise StageBError(f"{it['id']} fixture/question mismatch")
        elif it['retrieval'] == 'original_variant_a':
            if legacy.get(it['id'], {}).get('question') != it['question']:
                raise StageBError(f"{it['id']} legacy question mismatch")
        else:
            raise StageBError(f"unknown retrieval mode {it['retrieval']}")
    if embedder is None:
        from chromadb.utils.embedding_functions import DefaultEmbeddingFunction
        embedder = DefaultEmbeddingFunction()
    indexes = {}

    def index_for(mode):
        if mode not in indexes:
            key = {'kb_variant_d': 'builtin_kb', 'original_variant_a': 'original'}[mode]
            chunks, _ = kb.build_chunks(key, kb.files_for(key))
            indexes[mode] = VectorIndex(chunks, embedder)
        return indexes[mode]

    def get_chunks(it):
        if it['retrieval'] == 'fixture':
            return ev.fixture_chunks(p2[it['id']])
        return index_for(it['retrieval']).search(it['question'], proto['retrieval_configuration']['top_k'])

    def close():
        for ix in indexes.values():
            ix.close()
    return get_chunks, close


def mock_client_factory(responses, usage_by_id, current):
    """Offline client: returns canned raw content and usage for the current question id. Never touches the network."""
    def factory(api_key=None, **_):
        def create(**kwargs):
            qid = current['id']
            r = responses[qid]
            if isinstance(r, dict) and r.get('raise'):
                exc = type(r['raise'], (Exception,), {})(r.get('message', 'mock error'))
                exc.status_code = r.get('status_code')
                exc.body = r.get('body')
                raise exc
            u = usage_by_id.get(qid, {'prompt_tokens': 1000, 'completion_tokens': 250, 'total_tokens': 1250})
            return NS(choices=[NS(message=NS(content=r, reasoning='MOCK REASONING - must never be stored'), finish_reason='stop')],
                      usage=NS(completion_tokens_details=NS(reasoning_tokens=u.get('reasoning_tokens')), **{k: v for k, v in u.items() if k != 'reasoning_tokens'}))
        return NS(chat=NS(completions=NS(create=create)))
    return factory


def run(proto, proto_sha, *, key, model, client_factory=None, mocked=True, embedder=None, ask_fn=None, before_call=None):
    """before_call(item) is an optional hook (mocked runs use it to select the canned reply by item ID, never by question text,
    because fixture/control pairs share identical wording)."""
    from src import knowledge_base as kb
    from evaluation import contract_v2_eval as cv
    from evaluation.observability import sanitize
    ask_fn = ask_fn or cv.ask_contract_v2
    if hashlib.sha256(cv.candidate_prompt().encode()).hexdigest() != proto['prompts']['candidate_sha256']:
        raise StageBError('candidate prompt fingerprint differs from the protocol')
    if model != proto['model_configuration']['model']:
        raise StageBError('resolved model differs from the frozen model')
    budget = proto['budget']['hard_limit_tokens']
    out = {'mocked': mocked, 'label': 'MOCKED DRY RUN - not model performance' if mocked else 'LIVE',
           'protocol_sha256': proto_sha, 'prompt_sha256': proto['prompts']['candidate_sha256'],
           'started_utc': datetime.now(timezone.utc).isoformat(timespec='seconds'), 'calls': [], 'stopped': None}
    used = largest = 0
    get_chunks, close = build_evidence_sources(proto, embedder)
    try:
        for it in proto['questions'][: proto['budget']['max_logical_calls']]:
            est = max(1700, int(1.3 * largest))
            if used + est > budget:
                out['stopped'] = f'budget check: used {used} + estimate {est} > {budget}'
                break
            chunks = get_chunks(it)
            ev_sha = evidence_sha(chunks)
            rec = {'id': it['id'], 'retrieval': it['retrieval'], 'evidence_sha256': ev_sha,
                   'evidence_matches_protocol': ev_sha == it['expected_evidence_sha256'],
                   'retrieved': [f'{c.file}#{c.page}' for c in chunks]}
            if not rec['evidence_matches_protocol']:
                out['calls'].append(rec)
                out['stopped'] = f"evidence fingerprint differs for {it['id']}"
                break
            if before_call:
                before_call(it)
            try:
                r = ask_fn(it['question'], chunks, key, model, client_factory=client_factory)
            except Exception as e:                                   # execution error: recorded separately, never a response status
                kind, _ = kb.classify_error(e)
                rec['execution_error'] = {'error_type': type(e).__name__, 'http_status': getattr(e, 'status_code', None), 'kind': kind,
                                          'message': sanitize(str(e), key, limit=300)['text']}
                out['calls'].append(rec)
                out['stopped'] = f'execution error ({kind}) on {it["id"]} - stop on first error'
                break
            res = r['result']
            raw = sanitize(r['raw'], key)
            display = sanitize(res.display_text, key)
            rec.update(model_status=res.model_status, status=res.status, reasons=res.reasons, contract_version=res.contract_version,
                       raw_response=raw['text'], raw_redacted=raw['redacted'], raw_truncated=raw['truncated'],
                       display_text=display['text'], accepted=[f'{c.file}#{c.page}' for _, c in res.sources],
                       accepted_ids=[i for i, _ in res.sources], checks=res.checks, usage=r['usage'], latency_s=r['latency_s'],
                       request_settings=r['request_settings'])
            out['calls'].append(rec)
            total = (r['usage'] or {}).get('total_tokens') or 0
            used += total
            largest = max(largest, total)
            blob = json.dumps(rec, default=str)
            if (key and key in blob) or SECRET_SHAPES.search(blob):
                out['stopped'] = 'credential exposure detected'
                break
    finally:
        close()
        out['logical_calls'] = sum(1 for c in out['calls'] if 'usage' in c or 'execution_error' in c)
        out['tokens'] = {k: sum((c.get('usage') or {}).get(k) or 0 for c in out['calls']) for k in ('prompt_tokens', 'completion_tokens', 'total_tokens')}
        out['sdk_retry_note'] = 'Groq SDK max_retries=1 inside the call; an internal SDK retry cannot be observed or counted'
        out['finished_utc'] = datetime.now(timezone.utc).isoformat(timespec='seconds')
    return out


def write_results(result, dest, key=''):
    dest = Path(dest)
    if result['mocked'] and HISTORY in dest.resolve().parents or (result['mocked'] and dest.resolve() == HISTORY):
        raise StageBError('mocked dry-run results must not be written into the evaluation history')
    blob = json.dumps(result, indent=2, ensure_ascii=False, default=str)
    if (key and key in blob) or 'MOCK REASONING' in blob:
        raise StageBError('refusing to write: credential or reasoning content present')
    dest.mkdir(parents=True, exist_ok=False)
    (dest / 'results.json').write_text(blob + '\n', encoding='utf-8')
    return dest


def main(argv=None):
    ap = argparse.ArgumentParser(description='SR-016 Stage B runner (evaluation-only)')
    ap.add_argument('--protocol', required=True)
    ap.add_argument('--protocol-sha')
    ap.add_argument('--live', action='store_true')
    ap.add_argument('--mock-responses')
    ap.add_argument('--out')
    ap.add_argument('--label', default='sr016-stage-b')
    a = ap.parse_args(argv)
    if a.live:
        if not a.protocol_sha:
            raise StageBError('--live requires --protocol-sha (the frozen fingerprint)')
        proto, sha = load_protocol(a.protocol, a.protocol_sha, require_frozen=True)
        from dotenv import load_dotenv
        from src import knowledge_base as kb
        load_dotenv(ROOT / '.env')
        key = os.getenv('GROQ_API_KEY', '')
        if not key:
            raise StageBError('GROQ_API_KEY is not configured')
        res = run(proto, sha, key=key, model=kb.resolve_model(os.getenv('GROQ_MODEL')), mocked=False)
        stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
        dest = write_results(res, HISTORY / f'stageb_{stamp}_{a.label}', key)
    else:
        if not a.mock_responses or not a.out:
            raise StageBError('dry run needs --mock-responses and --out (live runs need --live)')
        proto, sha = load_protocol(a.protocol)
        mock = json.loads(Path(a.mock_responses).read_text(encoding='utf-8'))
        current = {}
        factory = mock_client_factory(mock['responses'], mock.get('usage', {}), current)
        res = run(proto, sha, key='gsk_FAKEdryrunstagebkey000000000001', model=proto['model_configuration']['model'],
                  client_factory=factory, mocked=True, before_call=lambda it: current.update(id=it['id']))
        dest = write_results(res, a.out, 'gsk_FAKEdryrunstagebkey000000000001')
    print('results written to', dest)
    print(json.dumps({k: res[k] for k in ('label', 'logical_calls', 'tokens', 'stopped')}, indent=1))
    for c in res['calls']:
        print(f"{c['id']:8} {c['retrieval']:18} evidence_ok={c['evidence_matches_protocol']} status={c.get('status')} "
              f"model_status={c.get('model_status')} reasons={c.get('reasons')} error={c.get('execution_error', {}).get('kind') if c.get('execution_error') else None}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
