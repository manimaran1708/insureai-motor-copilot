"""Phase 2.4 Experiment 1C: conservative layout-aware boilerplate removal (off by default).
Synthetic PDF fixtures are generated in memory with PyMuPDF (no new dependencies)."""
import re
from pathlib import Path

import pytest

pymupdf = pytest.importorskip('pymupdf')
from src.documents import Chunk, boilerplate_report, extract_chunks

ROOT = Path(__file__).resolve().parents[1]
REAL_PDFS = [ROOT / 'data' / 'synthetic_motor_policy.pdf'] + sorted((ROOT / 'data' / 'knowledge_base').glob('*.pdf'))


def make_pdf(pages, sizes=None):
    """pages: list of pages; each page is a list of (relative_y_baseline, text). Returns PDF bytes."""
    doc = pymupdf.open()
    for i, lines in enumerate(pages):
        w, h = (sizes[i] if sizes else (595, 842))
        page = doc.new_page(width=w, height=h)
        for rel_y, text in lines:
            page.insert_text((50, rel_y * h), text, fontsize=9)
    data = doc.tobytes()
    doc.close()
    return data


def body(i):
    return [(0.30, f'Body content paragraph number {i} about the insured vehicle.'),
            (0.40, f'Further unique wording for page {i} only.')]


HEADER = (0.04, 'Example Insurer Ltd - Motor Document')
FOOTER = lambda i, n: (0.96, f'Page {i} of {n}')


def words(data, **kw):
    return ' '.join(c.text for c in extract_chunks('fixture.pdf', data, **kw))


def test_01_repeated_header_removed():
    data = make_pdf([[HEADER] + body(i) for i in range(1, 5)])
    assert 'Example Insurer Ltd' not in words(data, strip_layout=True)
    assert 'Body content paragraph number 3' in words(data, strip_layout=True)

def test_02_and_03_repeated_footer_with_changing_page_numbers_removed():
    data = make_pdf([body(i) + [FOOTER(i, 4)] for i in range(1, 5)])
    assert not re.search(r'Page \d of 4', words(data, strip_layout=True))

def test_04_repeated_substantive_condition_in_body_kept():
    cond = (0.50, 'Claims must be notified within 48 hours of discovery.')
    data = make_pdf([[HEADER] + body(i) + [cond] for i in range(1, 5)])
    assert words(data, strip_layout=True).count('Claims must be notified within 48 hours') == 4

def test_05_repeated_deductible_condition_in_margin_kept():
    cond = (0.95, 'A compulsory deductible of INR 1,000 applies to every claim.')
    data = make_pdf([body(i) + [cond] for i in range(1, 5)])
    assert words(data, strip_layout=True).count('deductible of INR 1,000') == 4

def test_06_repeated_substantive_condition_in_top_margin_kept():
    cond = (0.05, 'Cover is subject to the exclusions in Section 6.')
    data = make_pdf([[cond] + body(i) for i in range(1, 5)])
    assert words(data, strip_layout=True).count('Cover is subject to the exclusions') == 4

def test_07_repeated_exclusion_or_limit_in_margin_kept():
    lines = [(0.93, 'Flood engine damage after restarting is excluded.'), (0.95, 'Towing limit 1500 per claim.')]
    data = make_pdf([body(i) + lines for i in range(1, 5)])
    text = words(data, strip_layout=True)
    assert text.count('restarting is excluded') == 4 and text.count('Towing limit 1500') == 4

def test_08_documents_with_fewer_than_three_pages_unchanged():
    data = make_pdf([[HEADER] + body(i) + [FOOTER(i, 2)] for i in range(1, 3)])
    assert extract_chunks('f.pdf', data, strip_layout=True) == extract_chunks('f.pdf', data)
    assert boilerplate_report(data)['status'].startswith('skipped')

def test_09_pages_with_different_dimensions_use_relative_positions():
    sizes = [(595, 842), (612, 792), (420, 595), (595, 842)]
    data = make_pdf([[HEADER] + body(i) + [FOOTER(i, 4)] for i in range(1, 5)], sizes=sizes)
    text = words(data, strip_layout=True)
    assert 'Example Insurer Ltd' not in text and 'Page 2 of 4' not in text
    assert all(f'paragraph number {i}' in text for i in range(1, 5))

def test_10_ambiguous_repeated_text_kept():
    # repeated in the margin but at inconsistent positions -> ambiguous -> kept
    pages = [[(0.02 + 0.02 * i, 'Section summary')] + body(i) for i in range(1, 5)]
    data = make_pdf(pages)
    assert words(data, strip_layout=True).count('Section summary') == 4
    report = boilerplate_report(data)
    assert any(item['reason'].startswith('inconsistent position') for item in report['kept'])

def test_10b_repeated_line_on_too_few_pages_kept():
    pages = [[HEADER] + body(i) for i in range(1, 3)] + [body(i) for i in range(3, 6)]   # header on 2 of 5 pages
    assert words(make_pdf(pages), strip_layout=True).count('Example Insurer Ltd') == 2

def test_11_pages_with_little_or_no_text():
    pages = [[HEADER] + body(1), [HEADER], [], [HEADER] + body(4)]
    chunks = extract_chunks('f.pdf', make_pdf(pages), strip_layout=True)
    assert {c.page for c in chunks} == {1, 4} and 'Example Insurer' not in ' '.join(c.text for c in chunks)

def test_12_document_and_page_metadata_preserved():
    data = make_pdf([[HEADER] + body(i) + [FOOTER(i, 4)] for i in range(1, 5)])
    chunks = extract_chunks('policy_wording.pdf', data, strip_layout=True)
    assert [(c.file, c.page) for c in chunks] == [('policy_wording.pdf', i) for i in range(1, 5)]
    assert all(f'paragraph number {c.page}' in c.text for c in chunks)

@pytest.mark.parametrize('path', REAL_PDFS, ids=[p.name for p in REAL_PDFS])
def test_13_identical_legacy_output_when_disabled(path):
    data = path.read_bytes()
    assert extract_chunks(path.name, data, strip_layout=False) == extract_chunks(path.name, data)

def test_disclaimer_kept_once_on_first_page():
    disclaimer = (0.97, 'SYNTHETIC - fictional data - not insurance advice')
    data = make_pdf([body(i) + [disclaimer] for i in range(1, 5)])
    chunks = extract_chunks('f.pdf', data, strip_layout=True)
    assert [c.page for c in chunks if 'not insurance advice' in c.text] == [1]

def test_disclaimer_copy_option_is_explicit_and_on_by_default():
    disclaimer = (0.97, 'SYNTHETIC - fictional data - not insurance advice')
    data = make_pdf([body(i) + [disclaimer] for i in range(1, 5)])
    dropped = extract_chunks('f.pdf', data, strip_layout=True, layout_options={'keep_disclaimer_copy': False})
    assert not any('not insurance advice' in c.text for c in dropped)            # diagnostic variant only
    import inspect
    from src.documents import layout_boilerplate
    assert inspect.signature(layout_boilerplate).parameters['keep_disclaimer_copy'].default is True

def test_modes_are_exclusive_and_off_by_default():
    import inspect
    params = inspect.signature(extract_chunks).parameters
    assert params['strip_layout'].default is False and params['strip_repeated'].default is False
    with pytest.raises(ValueError):
        extract_chunks('f.pdf', make_pdf([body(1)] * 3), strip_layout=True, strip_repeated=True)

def test_fallback_when_layout_unavailable(monkeypatch):
    import src.documents as documents
    data = make_pdf([[HEADER] + body(i) for i in range(1, 5)])
    monkeypatch.setattr(documents, 'layout_lines', lambda page: None)
    assert extract_chunks('f.pdf', data, strip_layout=True) == extract_chunks('f.pdf', data)
    assert boilerplate_report(data)['status'] == 'skipped: layout unavailable'


# ---------------------------------------------------------------- real knowledge base
@pytest.mark.parametrize('path', REAL_PDFS, ids=[p.name for p in REAL_PDFS])
def test_real_documents_keep_every_substantive_line(path):
    from src.documents import SUBSTANTIVE, layout_lines
    text = ' '.join(' '.join(c.text.split()) for c in extract_chunks(path.name, path.read_bytes(), strip_layout=True))
    with pymupdf.open(path) as doc:
        for page in doc:
            for line in layout_lines(page):
                if SUBSTANTIVE.search(line.text):
                    assert ' '.join(line.text.split()) in text, (path.name, line.text)

@pytest.mark.parametrize('path', REAL_PDFS, ids=[p.name for p in REAL_PDFS])
def test_real_documents_only_margin_lines_removed_and_disclaimer_kept(path):
    report = boilerplate_report(path.read_bytes())
    for item in report['removed']:
        assert item['zone'] in ('top', 'bottom')
    text = ' '.join(c.text for c in extract_chunks(path.name, path.read_bytes(), strip_layout=True))
    assert re.search(r'synthetic|fictional', text, re.I)
