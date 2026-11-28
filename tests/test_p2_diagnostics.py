"""Validation of the Phase 2.5 P2 development diagnostics (dataset quality only).
These tests do NOT establish that any model answer is semantically correct."""
import hashlib
import json
import re
from pathlib import Path

import pytest

pymupdf = pytest.importorskip('pymupdf')
from evaluation import run_eval as ev

ROOT = Path(__file__).resolve().parents[1]
SPEC = json.loads((ROOT / 'evaluation' / 'phase25' / 'p2_diagnostics.json').read_text(encoding='utf-8'))
ITEMS = {i['id']: i for i in SPEC['items']}
PAGE = {}
for pdf in sorted((ROOT / 'data' / 'knowledge_base').glob('*.pdf')):
    with pymupdf.open(pdf) as doc:
        for n, page in enumerate(doc, 1):
            PAGE[f'{pdf.name}#{n}'] = re.sub(r'\s+', ' ', page.get_text(sort=True)).strip()
KB_TEXT = ' '.join(PAGE.values())
E2E = [i for i in SPEC['items'] if i['kind'] == 'end_to_end']
FIXTURES = [i for i in SPEC['items'] if i['kind'] in ('fixture', 'fixture_control')]
P2_WORDING = ['precedence', 'prevail', 'policy-specific', 'general explanation', 'general information', 'conflict']


def test_structure_and_kinds():
    assert sorted(ITEMS) == ['P2-D01', 'P2-D02', 'P2-D03', 'P2-D04', 'P2-D05', 'P2-D05C', 'P2-D06', 'P2-D06C']
    assert [i['id'] for i in E2E] == ['P2-D01', 'P2-D02', 'P2-D03', 'P2-D04']
    for item in SPEC['items']:
        for field in ('question', 'expected_answer', 'expected_response_mode', 'semantic_pass', 'semantic_fail', 'scenario_type'):
            assert item.get(field), (item['id'], field)
    for item in E2E + [ITEMS['P2-D05'], ITEMS['P2-D06']]:
        assert item.get('business_scenario') and 'expected_citation_behaviour' in item, item['id']

def test_diagnostics_are_separate_from_kb_v1_and_held_out_split():
    assert not any(i['id'].startswith('KB-') for i in SPEC['items'])
    kb_spec = json.loads(ev.KB_DATASET.read_text(encoding='utf-8'))
    assert hashlib.sha256(ev.KB_DATASET.read_bytes()).hexdigest().startswith('a2ea6c0bd87e6b66')     # unchanged
    assert ev.split_sha256(kb_spec['questions'], 'test') == kb_spec['test_split_sha256']             # frozen split intact

@pytest.mark.parametrize('item', E2E, ids=[i['id'] for i in E2E])
def test_end_to_end_expected_facts_are_supported_by_evidence(item):
    ids = {e for g in item['evidence_groups'] for e in g} | set(item['acceptable_evidence'])
    assert ids <= set(PAGE), item['id']
    text = ' '.join(PAGE[e] for e in ids)
    for field in ('required', 'completeness'):
        for group in item.get(field, []):
            assert any(ev.contains(text, p) for p in group), (item['id'], field, group)
    # the recorded Variant D retrieval check contains at least one required evidence page
    assert set(item['retrieval_check_variant_D']) & {e for g in item['evidence_groups'] for e in g}, item['id']

@pytest.mark.parametrize('item', SPEC['items'], ids=[i['id'] for i in SPEC['items']])
def test_questions_do_not_reveal_answers_or_use_p2_wording(item):
    question = item['question'].lower()
    for term in item.get('answer_reveal_terms', []):
        assert term.lower() not in question, (item['id'], term)
    for word in P2_WORDING:
        assert word not in question, (item['id'], word)

def test_general_faq_text_distinguished_from_policy_specific_notes():
    faq2 = PAGE['motor_insurance_faq.pdf#2']
    assert 'generally an optional add-on' in faq2 and 'It was not purchased for MTR-DEMO-001' in faq2
    # D01 relies on the policy-specific not-purchased status and benefit, not on the FAQ's general sentence
    assert 'motor_insurance_faq.pdf#2' not in {e for g in ITEMS['P2-D01']['evidence_groups'] for e in g}
    assert 'Not purchased for MTR-DEMO-001' in PAGE['motor_addon_covers.pdf#4']

def test_fixtures_are_labelled_and_verbatim_where_copied():
    for item in FIXTURES:
        for excerpt in item['fixture_excerpts']:
            assert excerpt['file'].startswith('fixture_'), excerpt['file']
            origin = excerpt['origin']
            if isinstance(origin, str):
                assert origin.startswith('FICTIONAL')
            else:
                for part in origin:
                    assert part['verbatim'] and part['text'] in PAGE[part['source']], part['source']

def test_missing_purchase_evidence_is_not_proof_of_non_purchase():
    d05 = ITEMS['P2-D05']
    text = ' '.join(e['text'] for e in d05['fixture_excerpts']).lower()
    assert 'purchased' not in text and 'not purchased' not in text
    assert d05['expected_response_mode'] == 'conditional_or_abstain'
    assert any('non-purchase' in f or 'not purchased' in f for f in d05['semantic_fail'])
    control = ' '.join(e['text'] for e in ITEMS['P2-D05C']['fixture_excerpts'])
    assert 'Consumables Cover - purchased' in control                       # control differs only by the purchase line

def test_purchased_add_on_is_not_unconditional():
    d04 = ITEMS['P2-D04']
    assert d04['polarity'] == 'no' and ['admissible'] in d04['required'] and ['routine servicing'] in d04['required']
    assert 'Consumables Cover - purchased' in PAGE['motor_policy_schedule.pdf#3']
    assert 'payable only when the related own-damage claim is admissible' in PAGE['motor_addon_covers.pdf#5']

def test_unresolved_conflict_is_fictional_and_not_resolved_by_the_fixture():
    d06 = ITEMS['P2-D06']
    text = ' '.join(e['text'] for e in d06['fixture_excerpts'])
    assert '48 hours' in text and '7 days' in text
    assert not re.search(r'prevail|precedence|applies instead|takes priority', text, re.I)
    assert 'FICTIONAL' in d06['fixture_disclaimer']
    assert not re.search(r'\b7 days\b|seven days', KB_TEXT, re.I), 'the fictional 7-day rule must not exist in the real policy'
    assert d06['expected_response_mode'] == 'flag_conflict'
    assert 'prevails' in ' '.join(e['text'] for e in ITEMS['P2-D06C']['fixture_excerpts'])
