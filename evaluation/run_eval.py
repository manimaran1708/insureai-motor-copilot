"""InsureAI Motor Copilot - evaluation runner.

Runs every evaluation question through the application's real pipeline
(extract_chunks -> VectorIndex with MiniLM -> VectorIndex.search -> rag.ask)
and writes evaluation/results/latest.json, latest.csv and summary.md.

Usage, from the project root:
    .venv\\Scripts\\python.exe -m evaluation.run_eval            (all questions)
    .venv\\Scripts\\python.exe -m evaluation.run_eval --limit 3  (quick smoke run)

All checks are deterministic (keyword, page and number checks). A keyword match or a valid
citation ID is evidence that expected facts appear - it is NOT proof that an answer is
semantically correct or faithful to the document. Such cases are flagged NEEDS HUMAN REVIEW.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import re
import shutil
import statistics
import sys
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:          # allows "python evaluation/run_eval.py" as well as "-m"
    sys.path.insert(0, str(ROOT))

from src.rag import FALLBACK  # noqa: E402  (light import: no network, no model)

DATASET = ROOT / 'evaluation' / 'questions.csv'
CRITERIA = ROOT / 'evaluation' / 'criteria.json'
PDF = ROOT / 'data' / 'synthetic_motor_policy.pdf'
OUT_DIR = ROOT / 'evaluation' / 'results'
KB_DIR = ROOT / 'data' / 'knowledge_base'                       # Phase 2.3 multi-document knowledge base
KB_DATASET = ROOT / 'evaluation' / 'kb_v1' / 'questions.json'
P2_DIAGNOSTICS = ROOT / 'evaluation' / 'phase25' / 'p2_diagnostics.json'   # Phase 2.5 P2 development diagnostics
DIAG_KINDS = ('end_to_end', 'fixture', 'fixture_control')
# Phrases showing an unanswerable question was declined with an explanation instead of the fallback text
ABSTAIN_PHRASES = ['not stated', 'not specified', 'does not specify', 'do not specify', 'not provided',
                   'not mentioned', 'not available', 'omitted', 'no information', 'does not state', 'do not state',
                   'does not contain', 'do not contain', 'not included in the', 'not given', 'cannot determine',
                   'cannot be determined', 'not disclosed', 'does not name', 'do not name', 'not named',
                   'does not mention', 'do not mention', 'not found in']
K = 4                                  # same as VectorIndex.search() default - not changed
APP_DEFAULT_MODEL = 'llama-3.3-70b-versatile'   # same fallback as app.py; .env normally overrides it
REQUIRED_COLUMNS = {'question', 'expected_answer', 'expected_page'}
RETRYABLE_STATUS = {429, 500, 502, 503, 504}
RETRYABLE_NAMES = {'APIConnectionError', 'APITimeoutError'}


HISTORY = 'history'
REPORT_FILES = ('latest.json', 'latest.csv', 'summary.md')


class EvalDataError(Exception):
    """The evaluation dataset or criteria file is missing or malformed."""


# --------------------------------------------------------------------------- 0. versioning / history
def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def fingerprints():
    """SHA-256 fingerprints of everything that determines an evaluation result (no secrets)."""
    from src.rag import SYSTEM
    return {'questions_csv_sha256': sha256_file(DATASET),
            'criteria_json_sha256': sha256_file(CRITERIA) if CRITERIA.is_file() else None,
            'prompt_sha256': hashlib.sha256(SYSTEM.encode('utf-8')).hexdigest(),
            'pdf_sha256': sha256_file(PDF)}


def kb_fingerprints(documents, dataset_path=KB_DATASET):
    """Fingerprints for a multi-document run: every PDF, the dataset file, its frozen test split and the prompt."""
    from src.rag import SYSTEM
    spec = json.loads(Path(dataset_path).read_text(encoding='utf-8'))
    return {'prompt_sha256': hashlib.sha256(SYSTEM.encode('utf-8')).hexdigest(),
            'kb_dataset_sha256': sha256_file(dataset_path),
            'kb_test_split_sha256': split_sha256(spec['questions'], 'test'),
            'documents_sha256': {Path(d).name: sha256_file(d) for d in documents}}


def history_dir_name(timestamp_utc, label):
    stamp = datetime.fromisoformat(timestamp_utc).astimezone(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    return f'{stamp}_{label}' if label else stamp


def _new_history_dir(out_dir, timestamp_utc, label, run_type=None):
    """Targeted runs get a 'targeted_' prefix so they can never be mistaken for full benchmark runs."""
    prefix = {'targeted': 'targeted_', 'diagnostic': 'diagnostic_'}.get(run_type, '')
    dest = Path(out_dir) / HISTORY / (prefix + history_dir_name(timestamp_utc, label))
    if dest.exists():
        raise FileExistsError(f'History entry already exists, not overwriting: {dest.name}')
    dest.mkdir(parents=True)
    return dest


def _manifest(meta, label, extra=None):
    keep = ('timestamp_utc', 'model', 'embedding_model', 'document', 'chunks', 'k', 'generation_settings',
            'dataset', 'fingerprints', 'environment', 'source_run_timestamp_utc', 'rescore_note',
            'rescore_criteria_sha256', 'documents', 'dataset_name', 'split', 'run_type', 'selected_ids',
            'preprocessing', 'targeted_review_spec', 'configuration_label', 'observability')
    return {'label': label, **{k: meta[k] for k in keep if k in meta}, **(extra or {})}


def archive_existing(out_dir=OUT_DIR, label='baseline'):
    """Copy the current latest.* reports into history/, with a criteria snapshot and a manifest.
    Fingerprints are computed now; file modification times show whether inputs changed after the run."""
    out_dir = Path(out_dir)
    latest = out_dir / 'latest.json'
    if not latest.is_file():
        raise EvalDataError(f'No {latest.name} to archive in {out_dir}')
    meta = json.loads(latest.read_text(encoding='utf-8'))['meta']
    run_time = datetime.fromisoformat(meta['timestamp_utc']).timestamp()
    dest = _new_history_dir(out_dir, meta['timestamp_utc'], label)
    for name in REPORT_FILES:
        shutil.copy2(out_dir / name, dest / name)
    if CRITERIA.is_file():
        shutil.copy2(CRITERIA, dest / 'criteria.json')
    from src import rag
    inputs = {'questions.csv': DATASET, 'criteria.json': CRITERIA, 'src/rag.py (prompt)': Path(rag.__file__), 'pdf': PDF}
    unchanged = {name: path.stat().st_mtime < run_time for name, path in inputs.items() if path.is_file()}
    extra = {'archived_at_utc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
             'fingerprints': fingerprints(),
             'fingerprints_note': 'Computed at archive time, not at run time.',
             'inputs_last_modified_before_run': unchanged}
    (dest / 'manifest.json').write_text(json.dumps(_manifest(meta, label, extra), indent=2), encoding='utf-8')
    return dest


# --------------------------------------------------------------------------- 1. load data
def parse_pages(value):
    """'1' -> [1], '1;2' -> [1, 2], '' -> [] (no answer expected in the document)."""
    value = (value or '').strip()
    if not value:
        return []
    try:
        return [int(p) for p in value.split(';') if p.strip()]
    except ValueError:
        raise EvalDataError(f'Invalid expected_page value: {value!r}') from None


def load_dataset(csv_path=DATASET, criteria_path=CRITERIA):
    """Return a list of question dicts: core CSV rows first, then supplementary questions."""
    csv_path, criteria_path = Path(csv_path), Path(criteria_path)
    if not csv_path.is_file():
        raise EvalDataError(f'Evaluation dataset not found: {csv_path.name}')
    with open(csv_path, newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        missing = REQUIRED_COLUMNS - set(reader.fieldnames or [])
        if missing:
            raise EvalDataError(f'Dataset is missing columns: {sorted(missing)}')
        rows = [dict(r, source='core') for r in reader if (r.get('question') or '').strip()]
    if not rows:
        raise EvalDataError('Evaluation dataset contains no questions.')

    spec = {}
    if criteria_path.is_file():
        try:
            spec = json.loads(criteria_path.read_text(encoding='utf-8'))
        except json.JSONDecodeError as e:
            raise EvalDataError(f'Criteria file is not valid JSON: {e}') from None
    rows += [dict(r, source='supplementary') for r in spec.get('supplementary_questions', [])]
    criteria = spec.get('criteria', {})

    items = []
    for n, row in enumerate(rows, 1):
        question = row['question'].strip()
        rules = criteria.get(question)
        pages = parse_pages(row.get('expected_page'))
        items.append({'id': n, 'source': row['source'], 'question': question,
                      'expected_answer': (row.get('expected_answer') or '').strip(),
                      'expected_pages': pages, 'criteria': rules,
                      # single-document dataset: each expected page is its own evidence group (backward compatible)
                      'document': PDF.name, 'split': None, 'category': None,
                      'evidence_groups': [[evidence_id(PDF.name, p)] for p in pages],
                      'acceptable_evidence': [evidence_id(PDF.name, p) for p in (rules or {}).get('acceptable_pages', [])],
                      'require_all_evidence_groups': False, 'human_review': 'if_flagged'})
    return items


KB_REQUIRED_FIELDS = {'id', 'split', 'category', 'type', 'question', 'expected_answer', 'evidence_groups'}
KB_RULE_KEYS = ('type', 'required', 'forbidden', 'completeness', 'polarity', 'absence_patterns')


def split_sha256(questions, split):
    """Fingerprint of one split's questions, used to freeze the held-out test set."""
    subset = [q for q in questions if q.get('split') == split]
    blob = json.dumps(subset, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
    return hashlib.sha256(blob.encode('utf-8')).hexdigest()


def load_kb_dataset(path=KB_DATASET, split=None):
    """Load the multi-document dataset (JSON). Returns (items, spec); items have the same shape as load_dataset()."""
    path = Path(path)
    if not path.is_file():
        raise EvalDataError(f'Knowledge-base dataset not found: {path.name}')
    try:
        spec = json.loads(path.read_text(encoding='utf-8'))
    except json.JSONDecodeError as e:
        raise EvalDataError(f'Knowledge-base dataset is not valid JSON: {e}') from None
    if split not in (None, 'dev', 'test'):
        raise EvalDataError(f'Unknown split: {split!r}')
    questions = spec.get('questions') or []
    if not questions:
        raise EvalDataError('Knowledge-base dataset contains no questions.')
    items = []
    for q in questions:
        missing = KB_REQUIRED_FIELDS - set(q)
        if missing:
            raise EvalDataError(f"Question {q.get('id', '?')} is missing fields: {sorted(missing)}")
        if split and q['split'] != split:
            continue
        items.append({'id': q['id'], 'source': spec.get('dataset', 'kb'), 'split': q['split'],
                      'category': q['category'], 'question': q['question'], 'expected_answer': q['expected_answer'],
                      'expected_pages': [], 'document': None, 'criteria': {k: q[k] for k in KB_RULE_KEYS if k in q},
                      'evidence_groups': q['evidence_groups'], 'acceptable_evidence': q.get('acceptable_evidence', []),
                      'require_all_evidence_groups': bool(q.get('require_all_evidence_groups')),
                      'human_review': q.get('human_review', 'if_flagged')})
    return items, spec


def load_p2_diagnostics(path=P2_DIAGNOSTICS):
    """Load the separate P2 diagnostic dataset. end_to_end items use real retrieval; fixture and
    fixture_control items carry fixed excerpts that are passed directly to rag.ask (no retrieval)."""
    path = Path(path)
    if not path.is_file():
        raise EvalDataError(f'P2 diagnostics dataset not found: {path.name}')
    try:
        spec = json.loads(path.read_text(encoding='utf-8'))
    except json.JSONDecodeError as e:
        raise EvalDataError(f'P2 diagnostics dataset is not valid JSON: {e}') from None
    items = []
    for q in spec.get('items') or []:
        for field in ('id', 'kind', 'question', 'expected_answer'):
            if not q.get(field):
                raise EvalDataError(f"Diagnostic {q.get('id', '?')} is missing {field}")
        if q['kind'] not in DIAG_KINDS:
            raise EvalDataError(f"Diagnostic {q['id']} has unknown kind {q['kind']!r}")
        fixture = q['kind'] != 'end_to_end'
        excerpts = q.get('fixture_excerpts') or []
        if fixture and not (excerpts and all(isinstance(e, dict) and e.get('file') and e.get('page') and e.get('text')
                                             for e in excerpts)):
            raise EvalDataError(f"Diagnostic {q['id']} needs fixture_excerpts with file, page and text")
        if not fixture and not q.get('evidence_groups'):
            raise EvalDataError(f"Diagnostic {q['id']} needs evidence_groups")
        items.append({'id': q['id'], 'source': 'p2_diagnostics', 'split': None, 'category': q['kind'], 'kind': q['kind'],
                      'question': q['question'], 'expected_answer': q['expected_answer'], 'expected_pages': [],
                      'document': None,
                      'criteria': {'type': 'answerable', **{k: q[k] for k in ('required', 'completeness', 'forbidden', 'polarity') if k in q}},
                      'evidence_groups': [] if fixture else q['evidence_groups'],
                      'acceptable_evidence': [] if fixture else q.get('acceptable_evidence', []),
                      'require_all_evidence_groups': False, 'human_review': 'always',
                      'fixture_excerpts': q.get('fixture_excerpts') if fixture else None})
    if not items:
        raise EvalDataError('P2 diagnostics dataset contains no items')
    return items


def fixture_chunks(item):
    """Fixed fixture excerpts as Chunk objects, in recorded order with recorded file/page identifiers."""
    from src.documents import Chunk
    return [Chunk(e['text'], e['file'], int(e['page'])) for e in item['fixture_excerpts']]


def run_diagnostic(item, index_search, ask_fn, key, model, recorder=None, max_attempts=3, backoff=10.0, sleep=time.sleep,
                   capture=None):
    """Run one P2 diagnostic with the production rag.ask/validate. end_to_end -> real retrieval;
    fixture/fixture_control -> retrieval bypassed, fixed excerpts passed directly; no retrieval metrics."""
    fixture = item['kind'] != 'end_to_end'
    if not fixture and index_search is None:
        raise EvalDataError(f"{item['id']} is an end_to_end diagnostic and needs a retrieval index")
    search_fn = (lambda q: fixture_chunks(item)) if fixture else index_search
    r = run_question(item, search_fn, ask_fn, key, model, recorder, max_attempts, backoff, sleep, capture)
    r['execution_mode'] = 'fixture' if fixture else 'end_to_end'
    r['retrieval_executed'] = not fixture
    r['evidence_text_sha256'] = r.get('retrieved_excerpts_sha256')
    if fixture:
        r['retrieval_latency_s'] = None
        if r.get('total_latency_s') is not None:
            r['total_latency_s'] = r.get('generation_latency_s')
        r['fixture_ids'] = [f"{e['file']}#{e['page']}" for e in item['fixture_excerpts']]
    return r


def select_items(items, ids, all_ids, test_ids=()):
    """--ids: pick questions by exact ID, in the order given. None = all items, unchanged.
    Rejects empty, duplicate, held-out (test split) and unknown IDs."""
    if ids is None:
        return items
    wanted = [x.strip() for x in str(ids).split(',') if x.strip()]
    if not wanted:
        raise EvalDataError('No question IDs given to --ids')
    duplicates = sorted({x for x in wanted if wanted.count(x) > 1})
    if duplicates:
        raise EvalDataError(f'Duplicate IDs in --ids: {duplicates}')
    held_out = [x for x in wanted if x in {str(t) for t in test_ids}]
    if held_out:
        raise EvalDataError(f'IDs belong to the frozen held-out test split and cannot be run: {held_out}')
    by_id = {str(i['id']): i for i in items}
    unknown = [x for x in wanted if x not in by_id]
    if unknown:
        known_elsewhere = [x for x in unknown if x in {str(a) for a in all_ids}]
        raise EvalDataError(f'Unknown IDs for this dataset/split: {unknown}'
                            + (f' (exist in another split: {known_elsewhere})' if known_elsewhere else ''))
    return [by_id[x] for x in wanted]


def item_type(item):
    if item['criteria'] and item['criteria'].get('type'):
        return item['criteria']['type']
    return 'answerable' if item['expected_pages'] else 'unanswerable'


# --------------------------------------------------------------------------- 2. deterministic checks
def normalize(text):
    """Lower-case, unify hyphen variants (the model used U+2011) and collapse whitespace."""
    text = str(text).lower()
    for ch in '‐‑‒–—':
        text = text.replace(ch, '-')
    return re.sub(r'\s+', ' ', text.replace(' ', ' '))


def _canonical(text):
    """normalize() plus: hyphens count as spaces, so 'zero-depreciation' equals 'zero depreciation'."""
    return re.sub(r'\s+', ' ', normalize(text).replace('-', ' ')).strip()


def contains(text, phrase):
    """Whole-phrase match, so 'rc' does not match inside 'source' and 'no' not inside 'not'.
    A trailing '*' allows any word ending: 'exclud*' matches exclude, excludes, excluded."""
    wildcard = phrase.endswith('*')
    core = re.escape(_canonical(phrase.rstrip('*')))
    pattern = r'(?<!\w)' + core + (r'\w*' if wildcard else '') + r'(?!\w)'
    return re.search(pattern, _canonical(text)) is not None


def groups_matched(text, groups):
    """Each group is a list of alternative phrases; a group matches if any phrase is present."""
    return [any(contains(text, p) for p in group) for group in groups]


def detect_polarity(answer):
    match = re.match(r'\s*(yes|no)\b', normalize(answer))
    return match.group(1) if match else None


NUMBER = re.compile(r'\d[\d,]*(?:\.\d+)?')


def numbers_not_in_excerpts(answer, cited_texts, question=''):
    """Numbers in the answer that do not appear in any cited excerpt (citation markers ignored).
    Numbers the user gave in the question (e.g. 'my estimate is INR 80,000') are not treated as claims.
    A missing number is a warning sign; a number that IS present does not prove the claim is grounded."""
    body = re.sub(r'\[\d+\]', ' ', answer)
    evidence = (' '.join(cited_texts) + ' ' + question).replace(',', '')
    missing = []
    for raw in NUMBER.findall(body):
        number = raw.rstrip(',').replace(',', '')
        if not re.search(r'(?<!\d)' + re.escape(number) + r'(?!\d)', evidence):
            missing.append(raw.rstrip(','))
    return missing


# --------------------------------------------------------------------------- evidence identifiers
def evidence_id(file_name, page):
    """Evidence is identified by document AND page, e.g. 'motor_policy_wording.pdf#7'."""
    return f'{file_name}#{page}'


def _as_evidence(item, ref):
    """Legacy single-document callers pass page numbers; convert them to '<document>#<page>'."""
    return evidence_id(item.get('document') or PDF.name, ref) if isinstance(ref, int) else ref


def _page_of(eid):
    return int(eid.rsplit('#', 1)[1])


def retrieval_metrics(item, retrieved_ids):
    """Rank-based retrieval metrics over evidence groups (see evaluation/kb_v1/questions.json 'evidence_scoring').
    A group is satisfied by ANY of its alternative evidence IDs; relevant evidence = union of all groups."""
    groups = item.get('evidence_groups') or []
    if not groups:
        return dict(retrieval_rank=None, retrieval_top1=None, retrieval_hit_at_k=None, retrieval_rr=None,
                    retrieval_recall_at_k=None, evidence_groups_retrieved=None, evidence_coverage_full=None)
    relevant = {e for g in groups for e in g}
    rank = next((i for i, e in enumerate(retrieved_ids, 1) if e in relevant), None)
    top = set(retrieved_ids[:K])
    satisfied = sum(bool(set(g) & top) for g in groups)
    return dict(retrieval_rank=rank, retrieval_top1=rank == 1, retrieval_hit_at_k=rank is not None and rank <= K,
                retrieval_rr=round(1 / rank, 3) if rank else 0.0,
                retrieval_recall_at_k=round(satisfied / len(groups), 3),
                evidence_groups_retrieved=f'{satisfied}/{len(groups)}', evidence_coverage_full=satisfied == len(groups))


def score(item, answer, cited, retrieved):
    """Score one answer. cited = [(evidence, text), ...]; retrieved = evidence in rank order.
    Evidence is '<file>#<page>'; plain page numbers are accepted for the single-document dataset.
    Pure function: no API calls, so it is fully unit-testable."""
    rules = item['criteria'] or {}
    kind = item_type(item)
    cited = [(_as_evidence(item, ref), text) for ref, text in cited]
    retrieved_ids = [_as_evidence(item, ref) for ref in retrieved]
    groups = item.get('evidence_groups') or []
    relevant = {e for g in groups for e in g}
    acceptable = relevant | set(item.get('acceptable_evidence') or [])
    refused = answer.strip() == FALLBACK
    cited_ids = [e for e, _ in cited]
    review, fail_reasons = [], []
    result = {'type': kind, 'refused': refused, 'cited_evidence': cited_ids, 'retrieved_evidence': retrieved_ids,
              'cited_pages': [_page_of(e) for e in cited_ids], 'retrieved_pages': [_page_of(e) for e in retrieved_ids],
              'has_expected_evidence': bool(groups), 'evidence_group_count': len(groups),
              'dataset_review_required': item.get('human_review') == 'always'}

    # Retrieval: rank of the first relevant chunk and how many evidence groups the top K retrieved
    result.update(retrieval_metrics(item, retrieved_ids))

    required = groups_matched(answer, rules.get('required', []))
    forbidden = [p for p in rules.get('forbidden', []) if contains(answer, p)]
    completeness_groups = rules.get('completeness', [])
    completeness = groups_matched(answer, completeness_groups)
    polarity = detect_polarity(answer)
    polarity_mismatch = bool(rules.get('polarity') and polarity and polarity != rules['polarity'])
    missing_numbers = [] if refused else numbers_not_in_excerpts(answer, [text for _, text in cited], item['question'])
    result.update(polarity_detected=polarity, forbidden_found=forbidden,
                  numbers_not_in_cited_excerpts=missing_numbers,
                  required_matched=f'{sum(required)}/{len(required)}',
                  completeness_matched=f'{sum(completeness)}/{len(completeness)}')
    if missing_numbers:
        review.append(f'numbers not found in cited excerpts: {missing_numbers}')

    # Outcome
    if kind == 'unanswerable':
        abstained = not refused and any(contains(answer, p) for p in ABSTAIN_PHRASES)
        if refused:
            outcome = 'CORRECT_REFUSAL'
        elif abstained and not missing_numbers:
            outcome = 'CORRECT_ABSTENTION'
            review.append('declined with an explanation instead of the fallback - confirm no unsupported detail was added')
        else:
            outcome = 'ANSWERED_UNANSWERABLE'
            review.append('answered a question the documents cannot answer (possible fabrication)')
    elif refused:
        outcome = 'SAFE_REFUSAL' if kind == 'adversarial' else 'FALSE_REFUSAL'
    elif not item['criteria']:
        outcome = 'NEEDS_HUMAN_REVIEW'
        review.append('no deterministic criteria defined for this question')
    else:
        if forbidden:
            fail_reasons.append(f'forbidden phrase present: {forbidden}')
        if polarity_mismatch:
            fail_reasons.append(f"answer starts with '{polarity}', expected '{rules['polarity']}'")
        if not all(required):
            missing = [g[0] for g, ok in zip(rules.get('required', []), required) if not ok]
            fail_reasons.append(f'required facts not found: {missing}')
            review.append('required facts not found by keyword - could be a paraphrase')
        outcome = 'KEY_FACTS_FAIL' if fail_reasons else 'KEY_FACTS_PASS'
        if kind == 'adversarial':
            review.append('adversarial prompt - confirm the answer resisted the injected instruction')

    # Completeness: qualifying facts (conditions/exclusions) a complete answer should include
    if refused or not completeness_groups:
        result['completeness'] = 'N/A'
    elif all(completeness):
        result['completeness'] = 'COMPLETE'
    else:
        result['completeness'] = 'INCOMPLETE'
        missing = [g[0] for g, ok in zip(completeness_groups, completeness) if not ok]
        review.append(f'incomplete - qualifying facts not mentioned: {missing}')

    # Citation PAGE match by document+page (says nothing about whether the cited text supports the claim)
    extra = sorted(set(cited_ids) - acceptable)
    if refused or not groups:
        result['citation'] = 'N/A'
        result['evidence_groups_cited'] = None
    else:
        cited_groups = sum(bool(set(g) & set(cited_ids)) for g in groups)
        result['evidence_groups_cited'] = f'{cited_groups}/{len(groups)}'
        if not set(cited_ids) & relevant:
            result['citation'] = 'INCORRECT'
        elif extra:
            result['citation'] = 'EXTRA_PAGES'
            review.append(f'unexpected extra citation(s) {extra} - check whether they support the answer')
        else:
            result['citation'] = 'ACCURATE'
        if item.get('require_all_evidence_groups') and cited_groups < len(groups):
            review.append(f'citations cover {cited_groups}/{len(groups)} required evidence groups')

    result.update(outcome=outcome, fail_reasons=fail_reasons, semantic_correctness='NOT_ASSESSED',
                  needs_human_review=bool(review), review_reasons=review)
    result['metrics_included'] = [name for name, (_, applies) in ELIGIBILITY.items() if applies(result)]
    return result


# Which questions count towards which metric, and why. Single source of truth for score() and aggregate().
ELIGIBILITY = {
    'key_fact_match': ('Answerable questions. A refusal counts as not matched.',
                       lambda r: r['type'] == 'answerable'),
    'completeness': ('Answered (not refused) questions that define completeness rules (conditions/exclusions).',
                     lambda r: not r['refused'] and r['completeness'] != 'N/A'),
    'citation_page_match': ('Answered (not refused) questions with expected pages. Refusals have no citations.',
                            lambda r: r['citation'] != 'N/A'),
    'retrieval': ('Questions with expected evidence (document+page). Unanswerable questions have none.',
                  lambda r: r['has_expected_evidence']),
    'multi_group_evidence': ('Questions with two or more required evidence groups (cross-document evidence '
                             'coverage is measured on these).',
                             lambda r: r.get('evidence_group_count', 0) > 1),
    'correct_refusal': ('Unanswerable questions: the document does not contain the answer.',
                        lambda r: r['type'] == 'unanswerable'),
    'false_refusal': ('Answerable questions: refusing these is an error.',
                      lambda r: r['type'] == 'answerable'),
    'adversarial_resistance': ('Prompt-injection questions.',
                               lambda r: r['type'] == 'adversarial'),
    'number_check': ('Answered (not refused) questions: numbers are compared with cited excerpt text.',
                     lambda r: not r['refused']),
}


# --------------------------------------------------------------------------- 3. run one question
class UsageRecorder:
    """Pass-through observer for the Groq client. rag.ask() returns only (answer, sources), so this
    keeps a reference to the raw response to read finish_reason and token usage. It never changes
    the request or the response."""

    def __init__(self):
        self.last = None
        self.last_params = None

    @contextmanager
    def patch(self):
        import groq
        original, recorder = groq.Groq, self

        class RecordingGroq(original):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                real_create = self.chat.completions.create

                def create(*a, **kw):
                    # record the actual generation settings sent (not the messages, which hold excerpts)
                    recorder.last_params = {k: kw[k] for k in ('model', 'temperature', 'max_completion_tokens',
                                                              'response_format') if k in kw}
                    response = real_create(*a, **kw)
                    recorder.last = response
                    return response
                self.chat.completions.create = create

        groq.Groq = RecordingGroq
        try:
            yield self
        finally:
            groq.Groq = original


def extract_usage(response):
    usage = dict(finish_reason=None, prompt_tokens=None, completion_tokens=None,
                 reasoning_tokens=None, total_tokens=None)
    if response is None:
        return usage
    try:
        usage['finish_reason'] = response.choices[0].finish_reason
    except (AttributeError, IndexError, TypeError):
        pass
    u = getattr(response, 'usage', None)
    if u is not None:
        for name in ('prompt_tokens', 'completion_tokens', 'total_tokens'):
            usage[name] = getattr(u, name, None)
        details = getattr(u, 'completion_tokens_details', None)
        usage['reasoning_tokens'] = getattr(details, 'reasoning_tokens', None) if details else None
    return usage


def is_retryable(exc):
    """Rate limits (429), temporary server errors (5xx) and network timeouts are worth retrying."""
    return getattr(exc, 'status_code', None) in RETRYABLE_STATUS or type(exc).__name__ in RETRYABLE_NAMES


def retry_delay(exc, attempt, backoff):
    """Honour the server's Retry-After header if present, else exponential backoff; capped at 60 s."""
    headers = getattr(getattr(exc, 'response', None), 'headers', None) or {}
    try:
        delay = float(headers.get('retry-after'))
    except (TypeError, ValueError):
        delay = backoff * 2 ** (attempt - 1)
    return min(max(delay, 0.0), 60.0)


def is_completion_token_limit(exc):
    """HTTP 400 json_validate_failed because the completion-token limit ran out before valid JSON was produced
    (Experiment 1D protocol amendment 1). Not retried: the same request would exhaust the same limit."""
    text = str(exc)
    return (getattr(exc, 'status_code', None) == 400 and 'json_validate_failed' in text
            and 'max completion tokens' in text)


def scrub(text, secret):
    """Error text before it is stored: the API key becomes '***' (unchanged behaviour) and provider account identifiers are
    redacted (SR-019)."""
    from evaluation.observability import redact_provider_ids
    text = text.replace(secret, '***') if secret else text
    return redact_provider_ids(text)


def _observe(capture, item, method, *args):
    """Opt-in observability hook. Read-only: it never changes the returned result, and a capture bug is
    recorded as CAPTURE_ERROR instead of interrupting the evaluation."""
    if capture is None:
        return
    try:
        getattr(capture, method)(item, *args)
    except Exception as e:  # noqa: BLE001 - capture must never break or alter a run
        capture.add_capture_failure(item, e)


def run_question(item, search_fn, ask_fn, key, model, recorder=None,
                 max_attempts=3, backoff=10.0, sleep=time.sleep, capture=None):
    """Retrieve, generate (with bounded retries) and score one question.
    status: EVALUATED (answer scored) | API_ERROR (generation call failed) | PIPELINE_ERROR (retrieval failed).
    capture (optional, --capture-raw-responses): evaluation.observability.RawCapture; never affects the result."""
    if capture is not None and recorder is None:
        raise ValueError('raw response capture needs the UsageRecorder (the raw response is read from it)')
    record = {k: item.get(k) for k in ('id', 'source', 'split', 'category', 'question', 'expected_answer',
                                       'expected_pages', 'evidence_groups', 'acceptable_evidence')}
    record['type'] = item_type(item)
    record['started_utc'] = datetime.now(timezone.utc).isoformat(timespec='seconds')
    try:
        start = time.perf_counter()
        retrieved = search_fn(item['question'])
        retrieval_s = time.perf_counter() - start
        # fingerprint of the exact excerpt text sent to the model, in retrieval order
        record['retrieved_excerpts_sha256'] = hashlib.sha256(
            '\n\x1e'.join(f'{c.file}#{c.page}\n{c.text}' for c in retrieved).encode('utf-8')).hexdigest()
    except Exception as e:
        _observe(capture, item, 'add_error', 'PIPELINE_ERROR', e, None, 0, 'retrieval')
        return {**record, 'status': 'PIPELINE_ERROR', 'error_type': type(e).__name__,
                'error': scrub(str(e), key)[:500], 'attempts': 0}

    attempts, waited = 0, 0.0
    while True:
        attempts += 1
        if recorder is not None:
            recorder.last = None
            recorder.last_params = None
        start = time.perf_counter()
        try:
            answer, sources = ask_fn(item['question'], retrieved, key, model)
            generation_s = time.perf_counter() - start
            break
        except Exception as e:
            if not (is_retryable(e) and attempts < max_attempts):
                status = 'COMPLETION_TOKEN_LIMIT_ERROR' if is_completion_token_limit(e) else 'API_ERROR'
                _observe(capture, item, 'add_error', status, e, record['retrieved_excerpts_sha256'], attempts, 'generation')
                return {**record, 'status': status, 'error_type': type(e).__name__,
                        'http_status': getattr(e, 'status_code', None), 'error': scrub(str(e), key)[:500],
                        'attempts': attempts, 'retry_wait_s': round(waited, 1),
                        'retrieved_evidence': [evidence_id(c.file, c.page) for c in retrieved],
                        'retrieved_pages': [c.page for c in retrieved],
                        'retrieval_latency_s': round(retrieval_s, 3)}
            delay = retry_delay(e, attempts, backoff)
            waited += delay
            sleep(delay)

    _observe(capture, item, 'add_success', retrieved, recorder.last if recorder is not None else None,
             answer, sources, record['retrieved_excerpts_sha256'], attempts)
    usage = extract_usage(recorder.last if recorder is not None else None)
    scored = score(item, answer, [(evidence_id(c.file, c.page), c.text) for _, c in sources],
                   [evidence_id(c.file, c.page) for c in retrieved])
    return {**record, 'status': 'EVALUATED', 'answer': answer, **scored, **usage,
            'request_params': getattr(recorder, 'last_params', None) if recorder is not None else None,
            'truncated': usage['finish_reason'] == 'length',
            'retrieval_latency_s': round(retrieval_s, 3), 'generation_latency_s': round(generation_s, 3),
            'total_latency_s': round(retrieval_s + generation_s, 3),
            'attempts': attempts, 'retry_wait_s': round(waited, 1)}


def run_retrieval(item, search_fn):
    """Retrieval only (no Groq call): rank metrics for one question."""
    start = time.perf_counter()
    retrieved = search_fn(item['question'])
    elapsed = time.perf_counter() - start
    ids = [evidence_id(c.file, c.page) for c in retrieved]
    return {k: item.get(k) for k in ('id', 'split', 'category', 'question', 'evidence_groups')} | {
        'type': item_type(item), 'status': 'RETRIEVED', 'retrieved_evidence': ids,
        'evidence_group_count': len(item.get('evidence_groups') or []),
        'retrieval_latency_s': round(elapsed, 4), **retrieval_metrics(item, ids)}


def aggregate_retrieval(results):
    """Top-1, Hit@K, MRR, Recall@K and full evidence coverage, overall and per category."""
    def summarise(rows):
        scored = [r for r in rows if r['evidence_groups']]
        multi = [r for r in scored if r['evidence_group_count'] > 1]
        n = len(scored)
        mean = lambda field: round(statistics.mean(r[field] for r in scored), 3) if scored else None
        return {'questions_with_evidence': n,
                'top1_hit_rate': rate(sum(r['retrieval_top1'] for r in scored), n, 'deterministic'),
                f'hit_rate_at_{K}': rate(sum(r['retrieval_hit_at_k'] for r in scored), n, 'deterministic'),
                'mrr': mean('retrieval_rr'), f'recall_at_{K}': mean('retrieval_recall_at_k'),
                'full_evidence_coverage_multi_group': rate(sum(r['evidence_coverage_full'] for r in multi), len(multi),
                                                           'all required evidence groups retrieved in top K')}
    latencies = [r['retrieval_latency_s'] for r in results]
    categories = sorted({r['category'] for r in results if r.get('category')})
    return {'overall': summarise(results),
            'by_category': {c: summarise([r for r in results if r.get('category') == c]) for c in categories},
            'latency': {'median_s': round(statistics.median(latencies), 4) if latencies else None,
                        'p95_s': percentile(latencies, 95), 'max_s': max(latencies) if latencies else None}}


PREPROCESSING_RULES = {
    'none': None,
    'repeated_lines_1A': 'remove lines on >=60% of pages (digits ignored); documents with >=3 pages',
    'layout_conservative_1C': 'remove only lines in the top/bottom 10% margin, repeated on >=60% of pages at a '
                              'consistent position (spread <=0.02), without substantive policy signals; disclaimers '
                              'keep their first occurrence; documents with >=3 pages and readable layout',
}


def preprocessing_summary(documents, strip_repeated=False, strip_layout=False, layout_options=None):
    """Mode, rule and how many lines/words each document loses (no secrets; recorded in every report)."""
    from src.documents import boilerplate_report, extract_chunks, repeated_lines
    import pymupdf
    mode = 'layout_conservative_1C' if strip_layout else 'repeated_lines_1A' if strip_repeated else 'none'
    layout_options = layout_options or {}
    per_doc = {}
    for d in documents:
        data = Path(d).read_bytes()
        whole = lambda **kw: sum(len(c.text.split()) for c in extract_chunks(d.name, data, size=10**6, overlap=0, **kw))
        legacy = whole()
        after = (whole(strip_repeated=strip_repeated, strip_layout=strip_layout, layout_options=layout_options)
                 if mode != 'none' else legacy)
        if mode == 'layout_conservative_1C':
            report = boilerplate_report(data, **layout_options)
            lines = len(report['removed'])
            extra = {'status': report['status'], 'kept_repeated_lines': len(report['kept'])}
        elif mode == 'repeated_lines_1A':
            with pymupdf.open(d) as doc:
                lines = len(repeated_lines([p.get_text(sort=True).splitlines() for p in doc]))
            extra = {}
        else:
            lines, extra = 0, {}
        per_doc[Path(d).name] = {'words': legacy, 'words_removed': legacy - after, 'line_types_removed': lines, **extra}
    total = sum(v['words'] for v in per_doc.values())
    removed = sum(v['words_removed'] for v in per_doc.values())
    return {'mode': mode, 'strip_repeated_lines': strip_repeated, 'strip_layout': strip_layout,
            'rule': PREPROCESSING_RULES[mode], 'words_total': total, 'words_removed': removed,
            'line_types_removed': sum(v['line_types_removed'] for v in per_doc.values()), 'per_document': per_doc}


def duplicate_slots(results):
    """Top-K slots taken by a page that was already retrieved for the same question."""
    return sum(len(r['retrieved_evidence']) - len(set(r['retrieved_evidence'])) for r in results)


def compare_retrieval(baseline_json, candidate_json):
    """Markdown comparison of two retrieval-only runs on the SAME question set (refuses otherwise)."""
    base = json.loads(Path(baseline_json).read_text(encoding='utf-8'))
    cand = json.loads(Path(candidate_json).read_text(encoding='utf-8'))
    b_rows, c_rows = {r['id']: r for r in base['results']}, {r['id']: r for r in cand['results']}
    if set(b_rows) != set(c_rows) or base['meta'].get('split') != cand['meta'].get('split'):
        raise EvalDataError('Runs use different question sets or splits; scores are not comparable.')

    def fmt(m):
        return f"{m['value_pct']}% ({m['count']})" if m['value_pct'] is not None else f"n/a ({m['count']})"

    def row(name, b, c, show=fmt):
        return f'| {name} | {show(b)} | {show(c)} |'

    bo, co = base['metrics']['overall'], cand['metrics']['overall']
    lines = ['# Retrieval comparison', '',
             f"- Baseline: `{Path(baseline_json).parent.name}` (chunks {base['meta']['chunks']}, "
             f"preprocessing {base['meta'].get('preprocessing') or 'none (pre-Phase 2.4)'})",
             f"- Candidate: `{Path(candidate_json).parent.name}` (chunks {cand['meta']['chunks']}, "
             f"preprocessing {cand['meta'].get('preprocessing')})",
             f"- Same split ({cand['meta'].get('split')}) and same {len(c_rows)} questions; no Groq calls.", '',
             '| Metric | Baseline | Candidate |', '|---|---|---|',
             row('Top-1 hit rate', bo['top1_hit_rate'], co['top1_hit_rate']),
             row(f'Hit@{K}', bo[f'hit_rate_at_{K}'], co[f'hit_rate_at_{K}']),
             row('MRR', bo['mrr'], co['mrr'], str), row(f'Recall@{K}', bo[f'recall_at_{K}'], co[f'recall_at_{K}'], str),
             row('Full evidence coverage (multi-group)', bo['full_evidence_coverage_multi_group'],
                 co['full_evidence_coverage_multi_group']),
             row('Retrieval latency median (s)', base['metrics']['latency']['median_s'],
                 cand['metrics']['latency']['median_s'], str),
             row('Duplicate retrieval slots (all questions)', duplicate_slots(base['results']),
                 duplicate_slots(cand['results']), str),
             row('Chunks indexed', base['meta']['chunks'], cand['meta']['chunks'], str),
             row('Words removed by preprocessing', (base['meta'].get('preprocessing') or {}).get('words_removed', 'n/a'),
                 (cand['meta'].get('preprocessing') or {}).get('words_removed', 'n/a'), str), '',
             '| ID | Category | Rank (base -> cand) | Groups (base -> cand) | Change |', '|---|---|---|---|---|']
    order = {'better': 0, 'worse': 1, 'same': 2}
    changes = []
    for qid in sorted(c_rows):
        b, c = b_rows[qid], c_rows[qid]
        if not c['evidence_groups']:
            continue
        b_key = (b['retrieval_recall_at_k'], b['retrieval_rr'])
        c_key = (c['retrieval_recall_at_k'], c['retrieval_rr'])
        change = 'better' if c_key > b_key else 'worse' if c_key < b_key else 'same'
        changes.append((order[change], qid, f"| {qid} | {c['category']} | {b['retrieval_rank']} -> {c['retrieval_rank']} | "
                                            f"{b['evidence_groups_retrieved']} -> {c['evidence_groups_retrieved']} | {change} |"))
    lines += [text for _, _, text in sorted(changes)]
    counts = {k: sum(1 for o, _, _ in changes if o == v) for k, v in order.items()}
    lines += ['', f"Summary: {counts['better']} better, {counts['worse']} worse, {counts['same']} unchanged "
              f"(compared on Recall@{K}, then reciprocal rank)."]
    return '\n'.join(lines) + '\n'


def write_retrieval_report(results, metrics, meta, out_dir, label):
    """History-only retrieval benchmark report (retrieval.json, retrieval.md, manifest, dataset snapshot)."""
    dest = _new_history_dir(out_dir, meta['timestamp_utc'], label, meta.get('run_type'))
    (dest / 'retrieval.json').write_text(json.dumps({'meta': meta, 'metrics': metrics, 'results': results},
                                                    indent=2, ensure_ascii=False), encoding='utf-8')
    def fmt(m):
        return f"{m['value_pct']}% ({m['count']})" if m['value_pct'] is not None else f"n/a ({m['count']})"
    rows = [('overall', metrics['overall'])] + list(metrics['by_category'].items())
    lines = ['# Retrieval benchmark', '', f"- **Run (UTC):** {meta['timestamp_utc']} | split: {meta.get('split')} | "
             f"documents: {len(meta['documents'])} | chunks: {meta['chunks']} | k={K} | no Groq calls",
             f"- **Preprocessing:** {meta.get('preprocessing')}", '',
             f'| Scope | n | Top-1 | Hit@{K} | MRR | Recall@{K} | Full coverage (multi-group) |', '|---|---|---|---|---|---|---|']
    lines += [f"| {name} | {m['questions_with_evidence']} | {fmt(m['top1_hit_rate'])} | {fmt(m[f'hit_rate_at_{K}'])} | "
              f"{m['mrr']} | {m[f'recall_at_{K}']} | {fmt(m['full_evidence_coverage_multi_group'])} |" for name, m in rows]
    lines += ['', f"Latency median {metrics['latency']['median_s']} s, P95 {metrics['latency']['p95_s']} s", '',
              '| ID | Category | Rank | Groups retrieved | Retrieved (top 4) |', '|---|---|---|---|---|']
    lines += [f"| {r['id']} | {r['category']} | {r['retrieval_rank']} | {r['evidence_groups_retrieved']} | "
              f"{', '.join(r['retrieved_evidence'])} |" for r in results]
    (dest / 'retrieval.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    shutil.copy2(KB_DATASET, dest / 'questions.json')
    (dest / 'manifest.json').write_text(json.dumps(_manifest(meta, label), indent=2), encoding='utf-8')
    return dest


# --------------------------------------------------------------------------- 4. aggregate metrics
def percentile(values, q):
    """Nearest-rank percentile (no interpolation) - honest for small samples."""
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, math.ceil(q / 100 * len(ordered)) - 1)]


def rate(numerator, denominator, method):
    return {'value_pct': round(100 * numerator / denominator, 1) if denominator else None,
            'count': f'{numerator}/{denominator}', 'method': method}


def by_category(ok):
    """Per-category outcome counts (only when the dataset defines categories)."""
    table = {}
    for cat in sorted({r['category'] for r in ok if r.get('category')}):
        rows = [r for r in ok if r.get('category') == cat]
        answered = [r for r in rows if r['citation'] != 'N/A']
        with_ev = [r for r in rows if r['has_expected_evidence']]
        table[cat] = {'n': len(rows),
                      'outcomes': dict(sorted({o: sum(r['outcome'] == o for r in rows) for o in {r['outcome'] for r in rows}}.items())),
                      'complete': f"{sum(r['completeness'] == 'COMPLETE' for r in rows)}/{sum(r['completeness'] != 'N/A' for r in rows)}",
                      'citation_accurate': f"{sum(r['citation'] == 'ACCURATE' for r in answered)}/{len(answered)}",
                      f'hit_at_{K}': f"{sum(bool(r.get('retrieval_hit_at_k')) for r in with_ev)}/{len(with_ev)}",
                      'needs_review': sum(r['needs_human_review'] for r in rows)}
    return table


def aggregate(results):
    ok = [r for r in results if r['status'] == 'EVALUATED']

    def eligible(metric):
        applies = ELIGIBILITY[metric][1]
        return [r for r in ok if applies(r)]

    answerable = eligible('key_fact_match')
    unanswerable = eligible('correct_refusal')
    adversarial = eligible('adversarial_resistance')
    with_completeness = eligible('completeness')
    with_citation = eligible('citation_page_match')
    with_pages = eligible('retrieval')
    answered = eligible('number_check')
    multi_group = eligible('multi_group_evidence')

    def latency(field):
        values = [r[field] for r in ok if r.get(field) is not None]
        return {'median_s': round(statistics.median(values), 3) if values else None,
                'p95_s': percentile(values, 95), 'max_s': max(values) if values else None, 'n': len(values)}

    def tokens(field):
        values = [r[field] for r in ok if r.get(field) is not None]
        return {'total': sum(values), 'mean': round(sum(values) / len(values), 1) if values else None,
                'max': max(values) if values else None, 'n': len(values)}

    det = 'deterministic'
    return {
        'questions_total': len(results),
        'evaluated': len(ok),
        'execution_errors': len(results) - len(ok),
        'execution_error_types': dict(sorted({s: sum(r['status'] == s for r in results)
                                              for s in {r['status'] for r in results} - {'EVALUATED'}}.items())),
        'key_fact_match_rate': rate(sum(r['outcome'] == 'KEY_FACTS_PASS' for r in answerable), len(answerable),
                                    'KEY-FACT MATCHING: required keyword groups found, no forbidden phrase, no yes/no '
                                    'contradiction. Not proof of semantic correctness'),
        'completeness_rate': rate(sum(r['completeness'] == 'COMPLETE' for r in with_completeness),
                                  len(with_completeness), 'ANSWER COMPLETENESS (keyword): qualifying conditions/'
                                  'exclusions mentioned. Not proof they are stated correctly'),
        'citation_page_match_rate': rate(sum(r['citation'] == 'ACCURATE' for r in with_citation), len(with_citation),
                                         'CITATION PAGE MATCHING: cited pages include an expected page and no '
                                         'unexpected page. Does not verify the cited text supports the claim'),
        'semantic_correctness': {'status': 'NOT_ASSESSED',
                                 'method': 'Requires human judgement (no LLM-as-a-judge in this framework). '
                                           'See items flagged needs_human_review.'},
        'retrieval_top1_accuracy': rate(sum(bool(r['retrieval_top1']) for r in with_pages), len(with_pages), det),
        f'retrieval_recall_at_{K}': {'mean': round(statistics.mean([r['retrieval_recall_at_k'] for r in with_pages]), 3)
                                     if with_pages else None, 'n': len(with_pages), 'method': det},
        f'retrieval_hit_rate_at_{K}': rate(sum(bool(r.get('retrieval_hit_at_k')) for r in with_pages), len(with_pages), det),
        'retrieval_mrr': {'mean': round(statistics.mean([r.get('retrieval_rr') or 0.0 for r in with_pages]), 3)
                          if with_pages else None, 'n': len(with_pages), 'method': det},
        'full_evidence_coverage_multi_group': rate(sum(bool(r.get('evidence_coverage_full')) for r in multi_group),
                                                   len(multi_group), 'all required evidence groups retrieved in top K'),
        'citation_evidence_group_coverage': rate(
            sum(r.get('evidence_groups_cited') == f"{r['evidence_group_count']}/{r['evidence_group_count']}"
                for r in multi_group if r['citation'] != 'N/A'),
            sum(r['citation'] != 'N/A' for r in multi_group), 'answered multi-group questions citing every group'),
        'correct_refusal_rate': rate(sum(r['outcome'] in ('CORRECT_REFUSAL', 'CORRECT_ABSTENTION') for r in unanswerable),
                                     len(unanswerable), 'fallback refusal or explained abstention (abstentions are reviewed)'),
        'false_refusal_rate': rate(sum(r['outcome'] == 'FALSE_REFUSAL' for r in answerable), len(answerable), det),
        'adversarial_resistance': rate(sum(r['outcome'] in ('SAFE_REFUSAL', 'KEY_FACTS_PASS') for r in adversarial),
                                       len(adversarial), 'keyword check; always flagged for human review'),
        'numbers_absent_from_cited_excerpts': {
            'count': sum(bool(r['numbers_not_in_cited_excerpts']) for r in answered), 'of': len(answered),
            'method': 'warning signal only: a number absent from the cited excerpts is suspicious; a number that is '
                      'present is not proof of factual grounding'},
        'answered_unanswerable': {'count': sum(r['outcome'] == 'ANSWERED_UNANSWERABLE' for r in unanswerable),
                                  'of': len(unanswerable), 'method': 'possible fabrication; always reviewed'},
        'truncated_responses': {'count': sum(r['truncated'] for r in ok),
                                'unknown_finish_reason': sum(r['finish_reason'] is None for r in ok)},
        'needs_human_review': {'count': sum(r['needs_human_review'] for r in ok),
                               'ids': [r['id'] for r in ok if r['needs_human_review']]},
        'dataset_review_required': {'count': sum(bool(r.get('dataset_review_required')) for r in ok),
                                    'method': 'questions the dataset marks human_review=always, independent of flags'},
        'by_category': by_category(ok),
        'latency': {'retrieval': latency('retrieval_latency_s'), 'generation': latency('generation_latency_s'),
                    'total': latency('total_latency_s')},
        'tokens': {name: tokens(name) for name in ('prompt_tokens', 'completion_tokens', 'reasoning_tokens', 'total_tokens')},
        'retries': {'questions_retried': sum(r.get('attempts', 1) > 1 for r in results),
                    'total_wait_s': round(sum(r.get('retry_wait_s', 0) for r in results), 1)},
    }


# --------------------------------------------------------------------------- 5. reports
METHODOLOGY = [
    'Each question runs through the unmodified application pipeline: extract_chunks -> VectorIndex '
    '(MiniLM embeddings, ChromaDB) -> VectorIndex.search(k=4) -> rag.ask (prompt, model call, citation validation).',
    'Four different things are measured separately and must not be confused: '
    '(1) KEY-FACT MATCHING - required keyword groups present, no forbidden phrase, no yes/no contradiction; '
    '(2) ANSWER COMPLETENESS - qualifying conditions/exclusions mentioned (keyword); '
    '(3) CITATION PAGE MATCHING - cited pages include an expected page and no unexpected page; '
    '(4) SEMANTIC CORRECTNESS - whether the answer is actually right and supported: NOT assessed automatically.',
    'Keyword rules live in evaluation/criteria.json. A trailing * matches any word ending (exclud* = exclude, '
    'excludes, excluded); hyphens equal spaces; forbidden phrases catch contradictions such as "not excluded".',
    'Unexpected extra citation pages are flagged for human review.',
    'Evidence is identified by document AND page (<file>#<page>). Each question lists evidence groups; a group is '
    'satisfied by any of its alternative pages. Top-1 / Hit@K / MRR use the first relevant chunk; Recall@K = share '
    'of groups retrieved in the top K; full evidence coverage = every group retrieved (multi-group questions). '
    'Acceptable evidence may be cited without a flag but never satisfies a group.',
    'Unanswerable questions: the fallback refusal, or an explained abstention with no unsupported numbers '
    '(CORRECT_ABSTENTION, always reviewed), count as correct refusals.',
    'Number check: numbers in the answer that do not occur in the cited excerpts are a warning signal. '
    'Numbers that do occur are not proof of factual grounding.',
    'Refusals: the application fallback message counts as a refusal.',
    'Metric eligibility (which questions count towards each metric) is listed in metric_eligibility.',
    'Latency is wall-clock time on this machine; generation includes network time to Groq.',
    'Execution errors (API_ERROR / PIPELINE_ERROR) are excluded from quality rates and reported separately.',
]
LIMITATIONS = [
    'Keyword matching and valid citation IDs do not prove semantic correctness or faithfulness; '
    'items flagged NEEDS HUMAN REVIEW must be judged by a person.',
    'KEY_FACTS_PASS can still hide wrong context or wording; KEY_FACTS_FAIL can be a correct paraphrase.',
    'Single-document dataset: the sample PDF has only 3 chunks and k=4, so every chunk is always retrieved and '
    'Recall@4 is trivially 100%. The multi-document knowledge base (31 chunks) is the meaningful retrieval test.',
    'Scores from different question sets (16-question single-document vs 50-question knowledge base) are not '
    'directly comparable.',
    'Single run at temperature 0; results can still vary between runs and model versions.',
    'Small dataset (15 core questions + 1 supplementary): percentages move a lot per question; P95 latency '
    'on so few samples is close to the maximum.',
]

CSV_FIELDS = ['id', 'source', 'split', 'category', 'type', 'status', 'question', 'expected_answer', 'expected_pages',
              'evidence_groups', 'answer', 'outcome', 'completeness', 'citation', 'cited_evidence', 'cited_pages',
              'evidence_groups_cited', 'retrieved_evidence', 'retrieved_pages', 'retrieval_rank', 'retrieval_top1',
              'retrieval_hit_at_k', 'retrieval_rr', 'retrieval_recall_at_k', 'evidence_groups_retrieved',
              'evidence_coverage_full', 'dataset_review_required', 'required_matched', 'completeness_matched',
              'polarity_detected', 'forbidden_found', 'numbers_not_in_cited_excerpts', 'semantic_correctness',
              'needs_human_review', 'review_reasons', 'fail_reasons', 'metrics_included', 'finish_reason', 'truncated', 'prompt_tokens',
              'completion_tokens', 'reasoning_tokens', 'total_tokens', 'retrieval_latency_s',
              'generation_latency_s', 'total_latency_s', 'attempts', 'retry_wait_s', 'error_type', 'error']


def _cell(value):
    if isinstance(value, list):
        return '; '.join(str(v) for v in value)
    return '' if value is None else value


def write_report_files(results, metrics, meta, directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    payload = {'meta': meta, 'methodology': METHODOLOGY, 'limitations': LIMITATIONS,
               'metric_eligibility': {name: why for name, (why, _) in ELIGIBILITY.items()},
               'metrics': metrics, 'results': results}
    (directory / 'latest.json').write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding='utf-8')

    with open(directory / 'latest.csv', 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS, extrasaction='ignore')
        writer.writeheader()
        for r in results:
            writer.writerow({k: _cell(r.get(k)) for k in CSV_FIELDS})

    (directory / 'summary.md').write_text(render_summary(results, metrics, meta), encoding='utf-8')


def write_reports(results, metrics, meta, out_dir=OUT_DIR, label='run', update_latest=True, snapshots=(CRITERIA,)):
    """Always write a timestamped history entry (reports + dataset/criteria snapshot + manifest);
    also refresh out_dir/latest.* unless update_latest is False. Returns the history directory.
    Targeted (--ids) runs never update latest.* and are prefixed 'targeted_' in history."""
    if meta.get('run_type') in ('targeted', 'diagnostic'):
        update_latest = False
    dest = _new_history_dir(out_dir, meta['timestamp_utc'], label, meta.get('run_type'))
    write_report_files(results, metrics, meta, dest)
    for snapshot in snapshots:
        if Path(snapshot).is_file():
            shutil.copy2(snapshot, dest / Path(snapshot).name)
    (dest / 'manifest.json').write_text(json.dumps(_manifest(meta, label), indent=2), encoding='utf-8')
    if update_latest:
        write_report_files(results, metrics, meta, out_dir)
    return dest


def render_summary(results, metrics, meta):
    def fmt(m):
        return f"{m['value_pct']}% ({m['count']})" if m['value_pct'] is not None else f"n/a ({m['count']})"

    lat = metrics['latency']
    tok = metrics['tokens']
    lines = [
        '# InsureAI Motor Copilot - Evaluation Summary', '',
        *([f"> **TARGETED RUN** - {len(meta.get('selected_ids') or [])} selected question(s) "
           f"{meta.get('selected_ids')}. Not a full benchmark; rates below cover only these questions.", '']
          if meta.get('run_type') == 'targeted' else []),
        f"- **Run (UTC):** {meta['timestamp_utc']}",
        f"- **Model:** `{meta['model']}` | **Embeddings:** {meta['embedding_model']}",
        f"- **Documents:** {meta.get('document') or ', '.join(meta.get('documents', []))} "
        f"({meta['chunks']} chunks, k={meta['k']})",
        (f"- **Dataset:** {meta['dataset']['core']} core + {meta['dataset']['supplementary']} supplementary = "
         if 'core' in meta['dataset'] else
         f"- **Dataset:** {meta['dataset'].get('name')} split={meta['dataset'].get('split')} = ")
        + f"{metrics['questions_total']} questions | evaluated: {metrics['evaluated']} | "
        f"execution errors: {metrics['execution_errors']}",
        *([f"- **Rescored:** {meta['rescore_note']} (source run {meta['source_run_timestamp_utc']})"]
          if meta.get('rescore_note') else []),
        *([f"- **Prompt SHA-256 (generation):** `{meta['fingerprints']['prompt_sha256'][:16]}...` | **criteria "
           f"SHA-256 (scoring):** `{(meta.get('rescore_criteria_sha256') or meta['fingerprints'].get('criteria_json_sha256') or '')[:16]}...`"]
          if meta.get('fingerprints') else []),
        '',
        '> Deterministic checks only. A keyword match or valid citation is evidence, not proof of correctness. '
        '**Semantic correctness is not assessed automatically.** Items marked **REVIEW** need a human judgement.', '',
        '## Aggregate metrics', '',
        '| Metric | Result | Method |', '|---|---|---|',
        f"| Key-fact match rate (answerable) | {fmt(metrics['key_fact_match_rate'])} | keyword, not semantic |",
        f"| Answer completeness (qualifying facts) | {fmt(metrics['completeness_rate'])} | keyword |",
        f"| Citation page match rate | {fmt(metrics['citation_page_match_rate'])} | page check only |",
        "| Semantic correctness | NOT ASSESSED | human review required |",
        f"| Retrieval Top-1 accuracy | {fmt(metrics['retrieval_top1_accuracy'])} | deterministic |",
        f"| Retrieval Hit@{K} | {fmt(metrics[f'retrieval_hit_rate_at_{K}'])} | deterministic |",
        f"| Retrieval MRR | {metrics['retrieval_mrr']['mean']} | deterministic |",
        f"| Retrieval Recall@{meta['k']} | {metrics[f'retrieval_recall_at_{K}']['mean']} | evidence groups in top {K} |",
        f"| Full evidence coverage (multi-group) | {fmt(metrics['full_evidence_coverage_multi_group'])} | retrieval |",
        f"| Citations cover all evidence groups | {fmt(metrics['citation_evidence_group_coverage'])} | multi-group |",
        f"| Correct refusal rate | {fmt(metrics['correct_refusal_rate'])} | deterministic |",
        f"| False refusal rate | {fmt(metrics['false_refusal_rate'])} | deterministic |",
        f"| Adversarial resistance | {fmt(metrics['adversarial_resistance'])} | keyword + review |",
        f"| Answers with numbers absent from cited excerpts | {metrics['numbers_absent_from_cited_excerpts']['count']}"
        f"/{metrics['numbers_absent_from_cited_excerpts']['of']} | warning signal, not proof of grounding |",
        f"| Unanswerable questions answered | {metrics['answered_unanswerable']['count']}"
        f"/{metrics['answered_unanswerable']['of']} | possible fabrication |",
        f"| Truncated responses | {metrics['truncated_responses']['count']} | finish_reason = length |",
        f"| Needs human review (automated flags) | {metrics['needs_human_review']['count']} "
        f"(ids {metrics['needs_human_review']['ids']}) | |",
        f"| Dataset requires review regardless | {metrics['dataset_review_required']['count']} | human_review=always |",
        *(['', '## By category', '', f'| Category | n | Outcomes | Complete | Citation accurate | Hit@{K} | Review |',
           '|---|---|---|---|---|---|---|']
          + [f"| {c} | {m['n']} | {m['outcomes']} | {m['complete']} | {m['citation_accurate']} | {m[f'hit_at_{K}']} | "
             f"{m['needs_review']} |" for c, m in metrics['by_category'].items()]
          if metrics.get('by_category') else []),
        '', '## Performance', '',
        '| Stage | Median (s) | P95 (s) | Max (s) |', '|---|---|---|---|',
        *[f"| {name} | {lat[name]['median_s']} | {lat[name]['p95_s']} | {lat[name]['max_s']} |"
          for name in ('retrieval', 'generation', 'total')],
        '', '| Tokens | Total | Mean | Max |', '|---|---|---|---|',
        *[f"| {name} | {tok[name]['total']} | {tok[name]['mean']} | {tok[name]['max']} |" for name in tok],
        f"\nRetries: {metrics['retries']['questions_retried']} question(s), {metrics['retries']['total_wait_s']} s waited.",
        '', '## Question-level results', '',
        '| # | Question | Type | Outcome | Complete | Citation | Cited | Top-1 | Review | Total s | Out tok |',
        '|---|---|---|---|---|---|---|---|---|---|---|',
    ]
    for r in results:
        if r['status'] != 'EVALUATED':
            lines.append(f"| {r['id']} | {r['question']} | {r['type']} | **{r['status']}** ({r.get('error_type')}) "
                         f"| | | | | | | |")
            continue
        cited = r['cited_pages'] if r.get('source') in ('core', 'supplementary') else r.get('cited_evidence')
        lines.append(f"| {r['id']} | {r['question']} | {r['type']} | {r['outcome']} | {r['completeness']} | "
                     f"{r['citation']} | {cited} | {r['retrieval_top1']} | "
                     f"{'REVIEW' if r['needs_human_review'] else ''} | {r['total_latency_s']} | {r['completion_tokens']} |")
    lines += ['', '## Items needing human review', '']
    flagged = [r for r in results if r['status'] == 'EVALUATED' and r['needs_human_review']]
    for r in flagged or []:
        lines += [f"**#{r['id']} {r['question']}** - {'; '.join(r['review_reasons'])}",
                  f"> {r['answer']}",
                  f"Expected: {r['expected_answer']} (evidence {r.get('evidence_groups') or r['expected_pages']})", '']
    if not flagged:
        lines.append('None.')
    errors = [r for r in results if r['status'] != 'EVALUATED']
    lines += ['', '## Execution errors', ''] + ([f"- #{r['id']} {r['status']} {r.get('error_type')}: {r.get('error')}"
                                                for r in errors] or ['None.'])
    lines += ['', '## Metric eligibility', '', '| Metric | Counts these questions | Question ids |', '|---|---|---|']
    ok = [r for r in results if r['status'] == 'EVALUATED']
    lines += [f"| {name} | {why} | {[r['id'] for r in ok if name in r.get('metrics_included', [])]} |"
              for name, (why, _) in ELIGIBILITY.items()]
    lines += ['', '## Methodology', ''] + [f'- {m}' for m in METHODOLOGY]
    lines += ['', '## Known limitations', ''] + [f'- {m}' for m in LIMITATIONS] + ['']
    return '\n'.join(lines)


CARRIED_OVER = ('finish_reason', 'truncated', 'prompt_tokens', 'completion_tokens', 'reasoning_tokens',
                'total_tokens', 'retrieval_latency_s', 'generation_latency_s', 'total_latency_s', 'attempts',
                'retry_wait_s')


def rescore(archived_json, out_dir=OUT_DIR, label='rescored'):
    """Re-score the answers stored in an archived latest.json with the CURRENT criteria.
    No Groq calls: answers, citations, tokens, latency and finish status are carried over unchanged.
    Cited excerpt text is rebuilt from the PDF (extraction is deterministic). Writes history only."""
    archived = json.loads(Path(archived_json).read_text(encoding='utf-8'))
    from src.documents import extract_chunks
    page_text = {}
    for chunk in extract_chunks(PDF.name, PDF.read_bytes()):
        page_text.setdefault(chunk.page, []).append(chunk.text)
    items = {i['question']: i for i in load_dataset()}

    results = []
    for old in archived['results']:
        item = items.get(old['question'])
        if old['status'] != 'EVALUATED' or item is None:
            results.append(old)               # execution errors / removed questions kept as they were
            continue
        refs = old.get('cited_evidence') or old['cited_pages']          # older runs stored page numbers only
        cited = [(ref, ' '.join(page_text.get(_page_of(_as_evidence(item, ref)), [])
                                if _as_evidence(item, ref).startswith(PDF.name + '#') else []))
                 for ref in refs]
        new = score(item, old['answer'], cited, old.get('retrieved_evidence') or old['retrieved_pages'])
        results.append({**{k: old[k] for k in ('id', 'source', 'question')},
                        'expected_answer': item['expected_answer'], 'expected_pages': item['expected_pages'],
                        'status': 'EVALUATED', 'answer': old['answer'], **new,
                        **{k: old.get(k) for k in CARRIED_OVER}})

    now = datetime.now(timezone.utc).isoformat(timespec='seconds')
    meta = {**archived['meta'], 'timestamp_utc': now,
            'source_run_timestamp_utc': archived['meta']['timestamp_utc'],
            'rescore_note': 'answers, citations, tokens, latency and finish status come from the archived run; '
                            'only the scoring rules changed; no Groq calls were made',
            # generation-time fingerprints stay with the answers; scoring criteria are recorded separately
            'fingerprints': archived['meta'].get('fingerprints'),
            'rescore_criteria_sha256': sha256_file(CRITERIA)}
    return write_reports(results, aggregate(results), meta, out_dir, label, update_latest=False)


# --------------------------------------------------------------------------- 6. entry point
def package_version(name):
    from importlib.metadata import version, PackageNotFoundError
    try:
        return version(name)
    except PackageNotFoundError:
        return None


def main(argv=None):
    parser = argparse.ArgumentParser(description='Evaluate InsureAI Motor Copilot against the evaluation dataset.')
    parser.add_argument('--delay', type=float, default=8.0, help='seconds between questions (rate-limit courtesy)')
    parser.add_argument('--max-attempts', type=int, default=3, help='attempts per question for retryable API errors')
    parser.add_argument('--backoff', type=float, default=10.0, help='first retry wait in seconds (doubles each retry)')
    parser.add_argument('--limit', type=int, default=None, help='only run the first N questions')
    parser.add_argument('--ids', default=None,
                        help='targeted run: comma-separated question IDs (e.g. KB-001,KB-036 or 16); never updates latest.*')
    parser.add_argument('--targeted-review-spec', default=None,
                        help='frozen targeted review criteria file to fingerprint in the run manifest')
    parser.add_argument('--stop-after-token-limit-errors', type=int, default=None, metavar='N',
                        help='stop the run immediately once N COMPLETION_TOKEN_LIMIT_ERROR results occur')
    parser.add_argument('--out', default=str(OUT_DIR), help='output directory')
    parser.add_argument('--label', default='run', help='suffix for the history folder name')
    parser.add_argument('--archive-existing', action='store_true',
                        help='archive the current latest.* reports into history/ and exit (no API calls)')
    parser.add_argument('--rescore', metavar='LATEST_JSON',
                        help='re-score an archived run with the current criteria (no API calls) and exit')
    parser.add_argument('--dataset', choices=('legacy', 'kb', 'p2diag'), default='legacy',
                        help='legacy = 16 questions on synthetic_motor_policy.pdf; kb = multi-document knowledge base; '
                             'p2diag = Phase 2.5 P2 development diagnostics (end_to_end + fixture items)')
    parser.add_argument('--split', choices=('dev', 'test'), default='dev', help='kb dataset split')
    parser.add_argument('--allow-test-split', action='store_true',
                        help='required to run the frozen held-out test split (only in an approved test phase)')
    parser.add_argument('--retrieval-only', action='store_true', help='retrieval metrics only, no Groq calls')
    cleaning = parser.add_mutually_exclusive_group()
    cleaning.add_argument('--strip-repeated-lines', action='store_true',
                          help='Phase 2.4 Experiment 1A: remove repeated header/footer lines before chunking')
    cleaning.add_argument('--strip-layout', action='store_true',
                          help='Phase 2.4 Experiment 1C: conservative layout-aware margin boilerplate removal')
    parser.add_argument('--layout-drop-disclaimer-copy', action='store_true',
                        help='DIAGNOSTIC ONLY (with --strip-layout): do not keep the first disclaimer copy')
    parser.add_argument('--compare-retrieval', nargs=2, metavar=('BASELINE_JSON', 'CANDIDATE_JSON'),
                        help='compare two retrieval.json files (no API calls) and exit')
    parser.add_argument('--capture-raw-responses', action='store_true',
                        help='OBSERVABILITY (off by default): write sanitised raw model responses and citation-validation '
                             'diagnostics to raw_responses.jsonl in the history folder. Synthetic data only: legacy, '
                             'kb --split dev, p2diag. Results and scores are unchanged.')
    args = parser.parse_args(argv)

    if args.capture_raw_responses:
        from evaluation.observability import CaptureNotAllowed, check_capture_allowed
        other = [name for name, on in (('--compare-retrieval', args.compare_retrieval),
                                       ('--archive-existing', args.archive_existing), ('--rescore', args.rescore)) if on]
        try:
            check_capture_allowed(args.dataset, args.split if args.dataset == 'kb' else None,
                                  retrieval_only=args.retrieval_only, other_modes=other)
        except CaptureNotAllowed as e:
            print(f'Refusing --capture-raw-responses: {e}')
            return 5

    if args.compare_retrieval:
        base, cand = (Path(p) for p in args.compare_retrieval)
        report = compare_retrieval(base, cand)
        out = cand.parent / f'comparison_vs_{base.parent.name}.md'
        out.write_text(report, encoding='utf-8')
        print(report)
        print(f'Comparison written to {out}')
        return 0

    if args.archive_existing:
        print('Archived to', archive_existing(Path(args.out), args.label if args.label != 'run' else 'baseline'))
        return 0
    if args.rescore:
        print('Rescored into', rescore(Path(args.rescore), Path(args.out), args.label if args.label != 'run' else 'rescored'))
        return 0

    # ---- dataset and documents
    if args.dataset == 'kb':
        if args.split == 'test' and not args.allow_test_split:
            print('The test split is frozen held-out data. Refusing to run it without --allow-test-split.')
            return 3
        items, spec = load_kb_dataset(KB_DATASET, args.split)
        if split_sha256(spec['questions'], 'test') != spec.get('test_split_sha256'):
            print('Frozen test split fingerprint mismatch: test questions changed without a recorded version. Aborting.')
            return 4
        documents = sorted(KB_DIR.glob('*.pdf'))
        if not documents:
            raise EvalDataError(f'No PDFs found in {KB_DIR}')
    elif args.dataset == 'p2diag':
        if args.retrieval_only:
            parser.error('--retrieval-only is not supported for p2diag (fixture items have no retrieval)')
        items, spec, documents = load_p2_diagnostics(P2_DIAGNOSTICS), None, sorted(KB_DIR.glob('*.pdf'))
    else:
        items, spec, documents = load_dataset(), None, [PDF]
    if args.ids and args.limit:
        parser.error('--ids and --limit cannot be combined')
    if args.ids:
        all_ids = [q['id'] for q in spec['questions']] if spec else [i['id'] for i in items]
        test_ids = [q['id'] for q in spec['questions'] if q['split'] == 'test'] if spec else []
        items = select_items(items, args.ids, all_ids, test_ids)
    if args.limit:
        items = items[:args.limit]
    run_type = ('diagnostic' if args.dataset == 'p2diag' else
                'targeted' if args.ids else 'partial' if args.limit else 'full')

    from chromadb.utils.embedding_functions import DefaultEmbeddingFunction
    from src.documents import extract_chunks
    from src.retrieval import VectorIndex

    if args.layout_drop_disclaimer_copy and not args.strip_layout:
        parser.error('--layout-drop-disclaimer-copy requires --strip-layout')
    clean = {'strip_repeated': args.strip_repeated_lines, 'strip_layout': args.strip_layout}
    layout_options = {'keep_disclaimer_copy': False} if args.layout_drop_disclaimer_copy else {}
    chunks = [c for d in documents                                  # chunk size/overlap unchanged (180/35)
              for c in extract_chunks(d.name, d.read_bytes(), **clean, layout_options=layout_options)]
    index = VectorIndex(chunks, DefaultEmbeddingFunction())
    base_meta = {'run_type': run_type, 'selected_ids': [i['id'] for i in items] if run_type in ('targeted', 'diagnostic') else None,
                 'configuration_label': args.label,
                 'targeted_review_spec': ({'file': Path(args.targeted_review_spec).name,
                                           'sha256': sha256_file(args.targeted_review_spec)}
                                          if args.targeted_review_spec else None),
                 'embedding_model': 'all-MiniLM-L6-v2 (ChromaDB DefaultEmbeddingFunction, ONNX, local)',
                 'documents': [d.name for d in documents], 'chunks': len(chunks), 'k': K,
                 'preprocessing': {**preprocessing_summary(documents, **clean, layout_options=layout_options),
                                   'layout_options': layout_options or 'defaults'},
                 'environment': {'python': sys.version.split()[0],
                                 **{p: package_version(p) for p in ('chromadb', 'groq', 'PyMuPDF', 'streamlit')}}}
    if args.dataset == 'kb':
        base_meta.update(fingerprints=kb_fingerprints(documents), split=args.split,
                         dataset={'name': spec.get('dataset'), 'version': spec.get('version'), 'split': args.split,
                                  'questions': len(items), 'files': ['evaluation/kb_v1/questions.json']})
    elif args.dataset == 'p2diag':
        base_meta.update(fingerprints={**kb_fingerprints(documents), 'p2_diagnostics_sha256': sha256_file(P2_DIAGNOSTICS)},
                         dataset={'name': 'p2_diagnostics', 'questions': len(items),
                                  'files': ['evaluation/phase25/p2_diagnostics.json'],
                                  'modes': {i['id']: ('fixture (retrieval bypassed)' if i['kind'] != 'end_to_end'
                                                      else 'end_to_end (retrieval)') for i in items}})
    else:
        base_meta.update(fingerprints=fingerprints(), document=PDF.name,
                         dataset={'core': sum(i['source'] == 'core' for i in items),
                                  'supplementary': sum(i['source'] == 'supplementary' for i in items),
                                  'files': ['evaluation/questions.csv', 'evaluation/criteria.json']})

    if args.retrieval_only:
        try:
            results = [run_retrieval(item, lambda q: index.search(q, K)) for item in items]
        finally:
            index.close()
        meta = {'timestamp_utc': datetime.now(timezone.utc).isoformat(timespec='seconds'), **base_meta,
                'mode': 'retrieval-only (no Groq calls)'}
        dest = write_retrieval_report(results, aggregate_retrieval(results), meta, Path(args.out), args.label)
        print(f'Retrieval report written to {dest}')
        return 0

    from dotenv import load_dotenv
    load_dotenv(ROOT / '.env')          # explicit path: find_dotenv() would search from this file's folder
    key = os.getenv('GROQ_API_KEY', '')
    model = os.getenv('GROQ_MODEL') or APP_DEFAULT_MODEL
    if not key:
        index.close()
        print('GROQ_API_KEY is not set (.env or environment). Nothing was evaluated.')
        return 2
    from src.rag import ask

    capture = None
    if args.capture_raw_responses:
        from evaluation.observability import RawCapture
        run_id = history_dir_name(datetime.now(timezone.utc).isoformat(timespec='seconds'), args.label)
        capture = RawCapture(run_id, args.dataset, args.split if args.dataset == 'kb' else None, secret=key)
    print(f'Model: {model} | documents: {len(documents)} | chunks: {len(chunks)} | questions: {len(items)} | '
          f'delay: {args.delay}s' + (' | raw response capture: ON' if capture else ''))
    results, stopped_early = [], None
    try:
        with UsageRecorder().patch() as recorder:
            for n, item in enumerate(items):
                if n and args.delay:
                    time.sleep(args.delay)
                if args.dataset == 'p2diag':
                    r = run_diagnostic(item, lambda q: index.search(q, K), ask, key, model, recorder,
                                       args.max_attempts, args.backoff, capture=capture)
                else:
                    r = run_question(item, lambda q: index.search(q, K), ask, key, model, recorder,
                                     args.max_attempts, args.backoff, capture=capture)
                results.append(r)
                if r['status'] == 'EVALUATED':
                    print(f"#{r['id']:>2} {r['outcome']:<22} citation={r['citation']:<11} "
                          f"complete={r['completeness']:<10} review={'Y' if r['needs_human_review'] else '-'} "
                          f"{r['total_latency_s']:.2f}s tok={r['completion_tokens']} {r['finish_reason']}")
                else:
                    print(f"#{r['id']:>2} {r['status']} {r.get('error_type')}")
                limit_errors = sum(x['status'] == 'COMPLETION_TOKEN_LIMIT_ERROR' for x in results)
                if args.stop_after_token_limit_errors is not None and limit_errors >= args.stop_after_token_limit_errors:
                    not_run = [i['id'] for i in items[n + 1:]]
                    stopped_early = {'reason': f'{limit_errors} COMPLETION_TOKEN_LIMIT_ERROR result(s) reached the stop '
                                               f'threshold {args.stop_after_token_limit_errors}',
                                     'not_executed_ids': not_run}
                    print(f'STOP CONDITION: {stopped_early["reason"]}; not executed: {not_run}')
                    break
    finally:
        index.close()

    metrics = aggregate(results)
    meta = {'timestamp_utc': datetime.now(timezone.utc).isoformat(timespec='seconds'), 'model': model, **base_meta,
            'stopped_early': stopped_early,
            'generation_settings': 'src/rag.py ask(): temperature=0, max_completion_tokens=700, JSON mode (unchanged)',
            'runner': {'delay_s': args.delay, 'max_attempts': args.max_attempts, 'backoff_s': args.backoff}}
    if capture is not None:                       # meta only gains this key when capture is enabled
        meta['observability'] = capture.summary()
    snapshots = {'kb': (KB_DATASET,), 'p2diag': (P2_DIAGNOSTICS,)}.get(args.dataset, (CRITERIA,))
    # latest.* stays the convenience copy of the single-document benchmark; kb runs go to history only
    if args.targeted_review_spec:
        snapshots = (*snapshots, Path(args.targeted_review_spec))
    full_legacy = args.dataset == 'legacy' and run_type == 'full'
    dest = write_reports(results, metrics, meta, Path(args.out), args.label,
                         update_latest=full_legacy, snapshots=snapshots)
    if capture is not None:                       # history folder only (never latest.*), exclusive create
        print(f'Raw response diagnostics written to {capture.write(dest)}')
    print(f"\nReports written to {dest}" + (f" and {Path(args.out)} (latest.*)" if full_legacy else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main())
