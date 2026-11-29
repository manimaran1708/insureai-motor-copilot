"""M1 live APPLICATION-PATH smoke test harness (evaluation-only; isolated from production; not imported by app.py or src/).

Drives the real app.py with streamlit AppTest: built-in knowledge base, the app's own loading/indexing/retrieval, and the
production src.rag.ask(). Observation only: a pass-through spy around rag.ask, the existing UsageRecorder (token usage) and
the existing observability sanitise/diagnose helpers. It never prints configuration or credentials.
Usage (needs explicit approval - makes live Groq calls):  python -m evaluation.app_smoke_harness evaluation/phase25/m1_live_smoke_protocol.json
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SECRET_SHAPES = re.compile(r'gsk_[A-Za-z0-9]{16,}|\bBearer\s+[A-Za-z0-9._-]{16,}|authorization\s*:', re.I)


def rendered_text(at):
    parts = []
    for scope in (at, at.sidebar):
        for kind in ('markdown', 'info', 'warning', 'error', 'success', 'caption', 'text', 'metric'):
            try:
                parts += [str(getattr(e, 'value', '')) for e in getattr(scope, kind)]
            except Exception:
                pass
    parts += [e.label for e in at.expander]
    return '\n'.join(parts)


def main(protocol_path):
    from streamlit.testing.v1 import AppTest
    import src.rag as rag
    from src import knowledge_base as kb
    from evaluation.run_eval import UsageRecorder, extract_usage
    from evaluation.observability import sanitize, diagnose, response_content

    proto_file = Path(protocol_path)
    proto = json.loads(proto_file.read_text(encoding='utf-8'))
    assert hashlib.sha256(rag.SYSTEM.encode()).hexdigest() == proto['prompt']['sha256'], 'prompt changed'
    budget, max_calls = proto['budget']['hard_budget_tokens'], proto['budget']['max_logical_calls']
    manifest_files = set(proto['knowledge_base']['documents'])
    started = datetime.now(timezone.utc)
    spy_log = []
    real_ask = rag.ask

    def spy(question, chunks, key, model):
        rec = {'question': question, 'chunks': list(chunks), 'model': model}
        t0 = time.perf_counter()
        try:
            rec['result'] = real_ask(question, chunks, key, model)
            return rec['result']
        except Exception as e:                                   # recorded, then re-raised so the app handles it as usual
            rec['error_type'], rec['status'] = type(e).__name__, getattr(e, 'status_code', None)
            rec['error_kind'] = kb.classify_error(e)[0]
            raise
        finally:
            rec['latency_s'] = round(time.perf_counter() - t0, 3)
            spy_log.append(rec)
    rag.ask = spy

    out = {'protocol': {'file': proto_file.as_posix(), 'sha256': hashlib.sha256(proto_file.read_bytes()).hexdigest()},
           'test_type': proto['test_type'], 'started_utc': started.isoformat(timespec='seconds'), 'calls': [], 'stopped': None}
    used, largest, secret = 0, 0, ''
    try:
        with UsageRecorder().patch() as recorder:
            at = AppTest.from_file(str(ROOT / 'app.py'), default_timeout=300)
            at.run()
            secret = os.environ.get('GROQ_API_KEY', '')              # loaded by the app itself; used only for exposure checks
            model = kb.resolve_model(os.environ.get('GROQ_MODEL'))
            out['pre_checks'] = {'api_key_configured': bool(secret), 'resolved_model': model}
            if model != 'openai/gpt-oss-120b' or not secret:
                out['stopped'] = 'pre-check failed (model differs from frozen model or no key configured) - no call made'
                return out, secret
            at.sidebar.checkbox[0].check().run()
            at.sidebar.button[0].click().run()
            per_doc = at.session_state['per_doc']
            idx = at.session_state['index']
            out['index'] = {'mode': at.session_state['index_mode'], 'documents': len(per_doc), 'pages': sum(d['pages'] for d in per_doc),
                            'chunks': idx.count if idx else 0, 'per_doc': per_doc}
            if (out['index']['mode'], out['index']['documents'], out['index']['pages'], out['index']['chunks']) != ('builtin_kb', 5, 27, 27):
                out['stopped'] = 'knowledge base not as frozen - no call made'
                return out, secret
            for n, q in enumerate(proto['questions'][:max_calls]):
                est = max(1700, int(1.3 * largest))
                if used + est > budget:
                    out['stopped'] = f'budget check: used {used} + estimate {est} > {budget}'
                    break
                before = len(spy_log)
                recorder.last = None
                at.chat_input[0].set_value(q['question']).run()
                rec = spy_log[before] if len(spy_log) > before else None
                page = rendered_text(at)
                exposure = bool(secret and secret in page) or bool(SECRET_SHAPES.search(page))
                usage = extract_usage(recorder.last)
                hist = at.session_state['history']
                h = hist[-1] if hist and hist[-1]['question'] == q['question'] else None
                retrieved = [f'{c.file}#{c.page}' for c in (rec or {}).get('chunks', [])]
                call = {'id': q['id'], 'question': q['question'], 'retrieved': retrieved, 'latency_s': (rec or {}).get('latency_s'),
                        'usage': usage, 'request_params': recorder.last_params, 'app_exception': bool(at.exception),
                        'credential_exposure_in_page': exposure}
                if rec and 'result' in rec:
                    answer, sources = rec['result']
                    raw = response_content(recorder.last)
                    call.update(answer=answer, accepted=[f'{c.file}#{c.page}' for _, c in sources],
                                raw_response=sanitize(raw, secret), validation=diagnose(raw, rec['chunks'], answer, [i for i, _ in sources]),
                                app_state=h['state'] if h else None,
                                cards=[{k: v for k, v in c.items() if k != 'excerpt'} | {'excerpt_sha256': hashlib.sha256(c['excerpt'].encode()).hexdigest()}
                                       for c in (h['cards'] if h else [])],
                                cards_match_sources=bool(h) and h['cards'] == kb.source_cards(sources, at.session_state['titles']),
                                cards_from_retrieved=bool(h) and all(any(c['file'] == x.file and c['page'] == x.page and c['excerpt'] == x.text
                                                                         for x in rec['chunks']) for c in h['cards']),
                                mixed_kb=any(r.split('#')[0] not in manifest_files for r in retrieved))
                else:
                    call.update(execution_error={k: (rec or {}).get(k) for k in ('error_type', 'status', 'error_kind')})
                out['calls'].append(call)
                total = usage.get('total_tokens') or 0
                used += total
                largest = max(largest, total)
                if exposure:
                    out['stopped'] = 'credential exposure detected'
                    break
                if 'execution_error' in call or call['app_exception']:
                    out['stopped'] = f"execution error ({call.get('execution_error', {}).get('error_kind', 'app exception')}) - no retry"
                    break
                if call.get('mixed_kb'):
                    out['stopped'] = 'mixed knowledge-base content'
                    break
    finally:
        rag.ask = real_ask
        out['logical_calls'] = len(spy_log)
        out['total_tokens'] = used
        out['sdk_retry_note'] = 'rag.ask uses the Groq SDK with max_retries=1; an internal SDK retry cannot be observed by this harness'
        out['finished_utc'] = datetime.now(timezone.utc).isoformat(timespec='seconds')
        if 'at' in locals():
            try:
                if at.session_state['index'] is not None:
                    at.session_state['index'].close()
            except Exception:
                pass
    return out, secret


def write(result, secret):
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    dest = ROOT / 'evaluation' / 'results' / 'history' / f'appsmoke_{stamp}_m1-live-smoke'
    blob = json.dumps(result, indent=2, ensure_ascii=False, default=str)
    if (secret and secret in blob) or SECRET_SHAPES.search(blob):
        raise RuntimeError('refusing to write results: a credential-like string is present')
    dest.mkdir(parents=True, exist_ok=False)
    (dest / 'results.json').write_text(blob + '\n', encoding='utf-8')
    return dest


if __name__ == '__main__':
    res = main(sys.argv[1])
    result, secret = (res if isinstance(res, tuple) else (res, ''))
    path = write(result, secret)
    print('results written to', path)
    print(json.dumps({k: result.get(k) for k in ('pre_checks', 'index', 'logical_calls', 'total_tokens', 'stopped')}, indent=1, default=str))
    for c in result['calls']:
        print(f"{c['id']}: tokens={c['usage'].get('total_tokens')} latency={c['latency_s']} state={c.get('app_state')} "
              f"validation={c.get('validation', {}).get('validation_outcome')} accepted={c.get('accepted')} "
              f"exposure={c['credential_exposure_in_page']} error={c.get('execution_error')}")
