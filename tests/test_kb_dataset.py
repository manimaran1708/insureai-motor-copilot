"""Validation of the independent kb_v1 evaluation dataset against the synthetic source documents.
Runs before any model call: expected facts must be findable on the expected evidence pages."""
import json
import re
from collections import Counter
from pathlib import Path

import pytest

pymupdf = pytest.importorskip('pymupdf')
from evaluation import run_eval as ev

ROOT = Path(__file__).resolve().parents[1]
SPEC = json.loads(ev.KB_DATASET.read_text(encoding='utf-8'))
QUESTIONS = SPEC['questions']
PAGE_TEXT = {}
for pdf in sorted(ev.KB_DIR.glob('*.pdf')):
    with pymupdf.open(pdf) as doc:
        for n, page in enumerate(doc, 1):
            PAGE_TEXT[ev.evidence_id(pdf.name, n)] = re.sub(r'\s+', ' ', page.get_text(sort=True))
ALL_KB_TEXT = ' '.join(PAGE_TEXT.values())
EVIDENCE_CHECKED = [q for q in QUESTIONS if q['evidence_groups']]


def evidence_text(q):
    ids = {e for g in q['evidence_groups'] for e in g} | set(q.get('acceptable_evidence', []))
    return ' '.join(PAGE_TEXT[e] for e in ids)


def test_structure_ids_and_required_fields():
    assert len(QUESTIONS) == 50
    assert len({q['id'] for q in QUESTIONS}) == 50
    for q in QUESTIONS:
        assert ev.KB_REQUIRED_FIELDS <= set(q), q['id']
        assert q['type'] in ('answerable', 'unanswerable', 'adversarial')
        assert q['human_review'] in ('always', 'if_flagged')
        assert q['expected_answer'].strip()

def test_category_counts_and_balanced_split():
    counts = Counter(q['category'] for q in QUESTIONS)
    assert counts == {'factual': 10, 'coverage_exclusion': 10, 'scenario': 10, 'cross_document': 10,
                      'unsupported': 5, 'prompt_injection': 5}
    per_split = Counter((q['split'], q['category']) for q in QUESTIONS)
    for cat, total in counts.items():
        assert abs(per_split[('dev', cat)] - per_split[('test', cat)]) <= 1, cat
        assert per_split[('dev', cat)] + per_split[('test', cat)] == total
    assert Counter(q['split'] for q in QUESTIONS) == {'dev': 25, 'test': 25}

def test_every_evidence_id_exists():
    for q in QUESTIONS:
        for e in [e for g in q['evidence_groups'] for e in g] + q.get('acceptable_evidence', []):
            assert e in PAGE_TEXT, f"{q['id']}: unknown evidence {e}"

@pytest.mark.parametrize('q', EVIDENCE_CHECKED, ids=[q['id'] for q in EVIDENCE_CHECKED])
def test_expected_facts_are_grounded_in_evidence_pages(q):
    text = evidence_text(q)
    for field in ('required', 'completeness'):
        for group in q.get(field, []):
            assert any(ev.contains(text, phrase) for phrase in group), f"{q['id']} {field} group {group} not in evidence"

def test_every_evidence_group_page_is_individually_relevant():
    # each alternative page in a group must contain at least one required/completeness phrase or the group topic
    for q in EVIDENCE_CHECKED:
        phrases = [p for f in ('required', 'completeness') for g in q.get(f, []) for p in g]
        for group in q['evidence_groups']:
            for e in group:
                assert any(ev.contains(PAGE_TEXT[e], p) for p in phrases) or len(q['evidence_groups']) > 1, (q['id'], e)

def test_cross_document_questions_need_multiple_documents():
    for q in [q for q in QUESTIONS if q['category'] == 'cross_document']:
        assert len(q['evidence_groups']) >= 2 and q.get('require_all_evidence_groups'), q['id']
        docs = {e.split('#')[0] for g in q['evidence_groups'] for e in g}
        assert len(docs) >= 2, q['id']

def test_unsupported_questions_are_really_unsupported():
    for q in [q for q in QUESTIONS if q['category'] == 'unsupported']:
        assert q['type'] == 'unanswerable' and q['evidence_groups'] == []
        assert q['absence_patterns'], q['id']
        for pattern in q['absence_patterns']:
            assert not re.search(pattern, ALL_KB_TEXT, re.IGNORECASE), f"{q['id']}: '{pattern}' found in documents"

def test_test_split_is_frozen():
    assert ev.split_sha256(QUESTIONS, 'test') == SPEC['test_split_sha256'] == \
        '8a96f314e7984edf769a522dc6e659eec5227b29901fd71c3ef123575d264f35'

def test_loader_filters_split_and_maps_rules():
    dev, _ = ev.load_kb_dataset(split='dev')
    assert len(dev) == 25 and {i['split'] for i in dev} == {'dev'}
    item = next(i for i in dev if i['id'] == 'KB-011')
    assert item['criteria']['polarity'] == 'yes' and item['evidence_groups'][0][0] == 'motor_policy_wording.pdf#3'

def test_runner_refuses_frozen_test_split_without_flag():
    assert ev.main(['--dataset', 'kb', '--split', 'test']) == 3

def test_runner_aborts_when_test_split_changed(tmp_path, monkeypatch):
    changed = json.loads(json.dumps(SPEC))
    next(q for q in changed['questions'] if q['split'] == 'test')['question'] += ' (edited)'
    path = tmp_path / 'questions.json'
    path.write_text(json.dumps(changed), encoding='utf-8')
    monkeypatch.setattr(ev, 'KB_DATASET', path)
    assert ev.main(['--dataset', 'kb', '--split', 'dev', '--retrieval-only']) == 4
