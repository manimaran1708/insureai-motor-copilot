"""Validation of the synthetic multi-document knowledge base (Phase 2.3): readability, numbering, metadata,
chunk-to-page mapping, cross-document consistency and absence of real personal data."""
import hashlib
import json
import re
from pathlib import Path

import pytest

pymupdf = pytest.importorskip('pymupdf')
from src.documents import extract_chunks

ROOT = Path(__file__).resolve().parents[1]
KB = ROOT / 'data' / 'knowledge_base'
EXPECTED = {'motor_policy_schedule.pdf': ('Motor Policy Schedule', 4),
            'motor_policy_wording.pdf': ('Motor Policy Wording', 9),
            'motor_addon_covers.pdf': ('Motor Add-on Covers', 5),
            'motor_claims_procedure.pdf': ('Motor Claims Procedure', 5),
            'motor_insurance_faq.pdf': ('Motor Insurance FAQ', 4)}
ORIGINAL_SHA256 = 'd68b36dd933cf1a79fa5894e2e38fed478cdd834cde36ce143f0701575f8eaea'   # Phase 2.2 baseline manifest


def flat(text):
    return re.sub(r'\s+', ' ', text).strip()


def page_texts(name):
    with pymupdf.open(KB / name) as doc:
        return [flat(p.get_text(sort=True)) for p in doc]   # same extraction mode as src/documents.py


PAGES = {name: page_texts(name) for name in EXPECTED}
ALL_TEXT = ' '.join(t for pages in PAGES.values() for t in pages)


def test_inventory_and_page_counts():
    assert sorted(p.name for p in KB.glob('*.pdf')) == sorted(EXPECTED)
    for name, (_, pages) in EXPECTED.items():
        assert len(PAGES[name]) == pages, name
    assert sum(len(p) for p in PAGES.values()) == 27

def test_manifest_matches_files():
    manifest = json.loads((KB / 'manifest.json').read_text(encoding='utf-8'))
    for entry in manifest['documents']:
        assert entry['sha256'] == hashlib.sha256((KB / entry['file']).read_bytes()).hexdigest()
        assert entry['pages'] == EXPECTED[entry['file']][1]

def test_metadata_marks_documents_synthetic():
    for name, (title, _) in EXPECTED.items():
        with pymupdf.open(KB / name) as doc:
            assert doc.metadata['title'] == f'{title} (synthetic)'
            assert 'Synthetic' in doc.metadata['subject'] and 'not insurance advice' in doc.metadata['subject']
            assert not doc.needs_pass

def test_every_page_marked_synthetic_and_numbered():
    for name, (title, n) in EXPECTED.items():
        for i, text in enumerate(PAGES[name], 1):
            assert text.startswith('SYNTHETIC DOCUMENT'), (name, i)
            assert f'{title} | Policy MTR-DEMO-001 (fictional) | Page {i} of {n}' in text, (name, i)
            assert 'not insurance advice' in text

def test_chunks_map_to_correct_document_and_page():
    for name, (_, n) in EXPECTED.items():
        chunks = extract_chunks(name, (KB / name).read_bytes())
        assert {c.page for c in chunks} == set(range(1, n + 1)), 'every page must yield at least one chunk'
        for c in chunks:
            assert c.file == name
            assert c.text in PAGES[name][c.page - 1], f'chunk text not found on {name} page {c.page}'

def test_original_policy_pdf_unchanged():
    assert hashlib.sha256((ROOT / 'data' / 'synthetic_motor_policy.pdf').read_bytes()).hexdigest() == ORIGINAL_SHA256

def test_original_policy_facts_carried_over():
    for fact in ['Insured declared value (IDV) of the vehicle: INR 600,000',
                 'Compulsory own-damage deductible: INR 1,000 per claim',
                 'Voluntary deductible: INR 2,500 per claim, in addition to the compulsory deductible',
                 'Accidental collision, fire, theft and flood damage are covered',
                 'maximum two eligible claims per policy year',
                 'Direct flood damage is covered under own damage',
                 'Consequential engine damage from restarting a waterlogged engine is excluded',
                 'Zero Depreciation does not apply to theft or total loss',
                 'within 48 hours of discovering an accident or theft',
                 'Engine protection is not included', 'No specific liability limit',
                 'police report is required where applicable', 'Cooperate with the authorized investigator',
                 'subject to network garage availability', 'final repair invoices and payment receipts']:
        assert fact.lower() in ALL_TEXT.lower(), fact

def test_amounts_percentages_and_years_are_consistent():
    amounts = set(re.findall(r'INR ([\d,]+)', ALL_TEXT))
    assert amounts == {'600,000', '1,000', '2,500', '3,500', '1,500,000', '1,500', '50,000'}
    assert set(re.findall(r'(\d+)%', ALL_TEXT)) == {'20', '50', '30', '5', '10', '15', '25', '75'}
    assert set(re.findall(r'\b(20\d\d)\b', ALL_TEXT)) == {'2024', '2027'}
    assert set(re.findall(r'(\d+) hours', ALL_TEXT)) == {'48'}, 'only one reporting period may appear'
    assert set(re.findall(r'\bMTR-[A-Z]+-\d+\b', ALL_TEXT)) == {'MTR-DEMO-001'}
    for name in EXPECTED:
        assert 'MTR-DEMO-001' in ' '.join(PAGES[name])

def test_addon_purchase_status_never_contradicts():
    purchased = ['Zero Depreciation', 'Consumables Cover']
    not_purchased = ['Engine Protection', 'Roadside Assistance', 'Return to Invoice', 'Key Replacement']
    for addon in purchased:
        assert f'{addon} - purchased' in ALL_TEXT and f'{addon} - not purchased' not in ALL_TEXT
    for addon in not_purchased:
        assert f'{addon} - not purchased' in ALL_TEXT and f'{addon} - purchased' not in ALL_TEXT
        assert not re.search(rf'{addon}[^.]*\bis purchased', ALL_TEXT), addon

def test_general_information_is_labelled_and_precedence_defined():
    faq = PAGES['motor_insurance_faq.pdf']
    assert 'It is not policy-specific' in faq[0] and 'prevail over this FAQ' in faq[0]
    assert 'Where they differ, the Motor Policy Schedule and the Motor Policy Wording prevail' in faq[3]
    assert 'Order of precedence' in PAGES['motor_policy_schedule.pdf'][3]
    assert 'Schedule and the Policy Wording prevail' in PAGES['motor_addon_covers.pdf'][0]

def test_no_real_personal_or_contact_data():
    assert re.findall(r'[\w.+-]+@[\w-]+\.[\w.]+', ALL_TEXT) == []
    assert set(re.findall(r'\b[\w-]+(?:\.[\w-]+)+\.(?:com|in|org|net|co)\b', ALL_TEXT)) == set()
    assert set(re.findall(r'\d{7,}', ALL_TEXT.replace(',', ''))) == {'1500000'}   # only the PA sum insured
    assert 'claims.example.invalid' in ALL_TEXT          # reserved, non-resolvable domain
