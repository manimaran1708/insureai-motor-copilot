"""Phase 2.4 Experiment 1: optional removal of repeated header/footer lines before chunking/embedding."""
import re
from pathlib import Path

import pytest

pymupdf = pytest.importorskip('pymupdf')
from src.documents import Chunk, extract_chunks, repeated_lines

ROOT = Path(__file__).resolve().parents[1]
PDFS = [ROOT / 'data' / 'synthetic_motor_policy.pdf'] + sorted((ROOT / 'data' / 'knowledge_base').glob('*.pdf'))
BOILERPLATE = ['SYNTHETIC DOCUMENT - Sample Insurer', 'SYNTHETIC - fictional data', '(fictional) | Page',
               'SYNTHETIC ONLY - Not an actual insurance contract', 'Fictional portfolio data']


def original_algorithm(path, size=180, overlap=35):
    """Exact copy of extract_chunks before Phase 2.4, used as the regression reference."""
    chunks = []
    with pymupdf.open(path) as doc:
        for number, page in enumerate(doc, 1):
            words = page.get_text(sort=True).split()
            for start in range(0, len(words), size - overlap):
                chunks.append(Chunk(' '.join(words[start:start + size]), path.name, number))
                if start + size >= len(words):
                    break
    return chunks


@pytest.mark.parametrize('path', PDFS, ids=[p.name for p in PDFS])
def test_default_behaviour_identical_to_original_algorithm(path):
    assert extract_chunks(path.name, path.read_bytes()) == original_algorithm(path)
    assert extract_chunks(path.name, path.read_bytes(), strip_repeated=False) == original_algorithm(path)


def test_repeated_lines_detects_headers_ignoring_page_numbers():
    pages = [['Header Co', 'Policy facts A', 'Page 1 of 3'],
             ['Header Co', 'Policy facts B', 'Page 2 of 3'],
             ['Header Co', 'Policy facts C', 'Page 3 of 3']]
    assert repeated_lines(pages) == {'Header Co', 'Page # of #'}


def test_repeated_lines_ignores_short_documents_and_rare_lines():
    assert repeated_lines([['Only page', 'Header']]) == set()                     # 1 page: never strip
    assert repeated_lines([['H', 'a'], ['H', 'b']]) == set()                       # 2 pages: never strip
    pages = [['H', 'x'], ['H', 'x'], ['H', 'y'], ['H', 'z'], ['H', 'w']]
    assert repeated_lines(pages) == {'H'}                                          # 'x' on 2/5 pages is kept


@pytest.mark.parametrize('path', PDFS, ids=[p.name for p in PDFS])
def test_stripped_chunks_have_no_boilerplate_and_keep_page_mapping(path):
    stripped = extract_chunks(path.name, path.read_bytes(), strip_repeated=True)
    with pymupdf.open(path) as doc:
        page_words = [' '.join(p.get_text(sort=True).split()) for p in doc]
    assert {c.page for c in stripped} == set(range(1, len(page_words) + 1)), 'every page still yields a chunk'
    for c in stripped:
        assert c.file == path.name
        assert not any(b in c.text for b in BOILERPLATE), (c.file, c.page)
        for word in c.text.split():                                                # every word comes from its page
            assert word in page_words[c.page - 1].split(), (c.file, c.page, word)


@pytest.mark.parametrize('path', PDFS, ids=[p.name for p in PDFS])
def test_stripping_removes_only_repeated_lines(path):
    with pymupdf.open(path) as doc:
        pages = [p.get_text(sort=True).splitlines() for p in doc]
    removed = repeated_lines(pages)
    key = lambda line: re.sub(r'\d+', '#', ' '.join(line.split()))
    kept_words = [w for lines in pages for line in lines if key(line) not in removed for w in line.split()]
    stripped = extract_chunks(path.name, path.read_bytes(), strip_repeated=True)
    # with overlap, chunk text repeats some words; the set of words must equal the kept content exactly
    assert set(w for c in stripped for w in c.text.split()) == set(kept_words)


def test_policy_facts_survive_stripping():
    text = ' '.join(c.text for p in PDFS for c in extract_chunks(p.name, p.read_bytes(), strip_repeated=True))
    for fact in ['INR 600,000', 'INR 1,000 per claim', 'within 48 hours', '1 January 2027 to 31 December 2027',
                 'Consequential engine damage from restarting a waterlogged engine is excluded',
                 'Consumables Cover - purchased', 'DEMO-REG-0001']:
        assert fact in text, fact
    assert 'MTR-DEMO-001' in text            # still present where it is real content (policy details)
