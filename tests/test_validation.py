"""Regression tests for rag.validate() citation handling.
Raw strings marked 'live' are exact openai/gpt-oss-120b replies recorded during the Phase 1 integration run."""
import pytest
from src.documents import Chunk
from src.rag import validate, FALLBACK

# Three excerpts like the synthetic policy: excerpt ID n -> page n
CHUNKS = [Chunk('IDV INR 600,000. Compulsory own-damage deductible INR 1,000 per claim.', 'policy.pdf', 1),
          Chunk('Direct flood damage is covered under own damage.', 'policy.pdf', 2),
          Chunk('Theft claim: claim form, policy details, RC, police FIR and keys.', 'policy.pdf', 3)]

def pages(sources):
    return [c.page for _, c in sources]


# 1. Matching inline citations and source IDs (live Q1)
def test_matching_inline_citation_and_sources():
    answer, sources = validate('{"answer":"The insured declared value (IDV) is INR 600,000 [1].","sources":[1]}', CHUNKS)
    assert answer == 'The insured declared value (IDV) is INR 600,000 [1].'
    assert pages(sources) == [1]


# 2. Valid source IDs but no inline citation markers (exact live Q2 reply that was wrongly rejected)
Q2_LIVE = '{"answer":"The compulsory own‑damage deductible is INR 1,000 per claim.","sources":[1]}'

def test_missing_inline_citations_accepted_with_visible_markers():
    answer, sources = validate(Q2_LIVE, CHUNKS)
    assert answer != FALLBACK
    assert answer.startswith('The compulsory own‑damage deductible is INR 1,000 per claim.')
    assert answer.endswith('[1]')            # the accepted source is made visible in the answer text
    assert pages(sources) == [1]

def test_missing_inline_citations_multiple_sources_all_made_visible():
    answer, sources = validate('{"answer":"Flood damage is covered.","sources":[2,1]}', CHUNKS)
    assert answer.endswith('[2] [1]')
    assert pages(sources) == [2, 1]


# 3. Inline citations contradict the sources list
@pytest.mark.parametrize('raw', [
    '{"answer":"The IDV is INR 600,000 [2].","sources":[1]}',          # cites 2, lists 1
    '{"answer":"Covered [1] and excluded [3].","sources":[1]}',        # cites an extra ID not listed
    '{"answer":"Covered [1].","sources":[1,2]}',                       # lists an ID never cited inline
])
def test_contradictory_citations_rejected(raw):
    assert validate(raw, CHUNKS) == (FALLBACK, [])


# 4. Invalid or nonexistent source IDs
@pytest.mark.parametrize('raw', [
    '{"answer":"Covered [4].","sources":[4]}',        # only 3 excerpts exist
    '{"answer":"Covered [0].","sources":[0]}',        # IDs start at 1
    '{"answer":"Covered.","sources":[4]}',            # nonexistent ID with no inline marker
    '{"answer":"Covered [1].","sources":["1"]}',      # string, not integer
    '{"answer":"Covered [1].","sources":[true]}',     # boolean, not integer
    '{"answer":"Covered [1].","sources":[1.0]}',      # float, not integer
    '{"answer":"Covered [1].","sources":1}',          # not a list
])
def test_invalid_source_ids_rejected(raw):
    assert validate(raw, CHUNKS) == (FALLBACK, [])


# 5. Factual-sounding answer with no sources must not be shown
def test_factual_answer_without_sources_rejected():
    assert validate('{"answer":"The annual premium is INR 12,500.","sources":[]}', CHUNKS) == (FALLBACK, [])


# 6. Explicit insufficient-information response (exact live Q5 reply) -> safe fallback, no sources
def test_insufficient_information_returns_safe_fallback():
    raw = '{"answer":"The provided excerpts do not specify the annual insurance premium.","sources":[]}'
    assert validate(raw, CHUNKS) == (FALLBACK, [])


# 7. Malformed or wrongly shaped JSON
@pytest.mark.parametrize('raw', ['not json', '{"answer": "x"', '[]', 'null', '{"answer":"x [1]"}', '{"sources":[1]}', None])
def test_malformed_json_rejected(raw):
    assert validate(raw, CHUNKS) == (FALLBACK, [])


# 8. Empty or non-string answer
@pytest.mark.parametrize('raw', ['{"answer":"","sources":[1]}', '{"answer":"   ","sources":[1]}', '{"answer":123,"sources":[1]}'])
def test_empty_answer_rejected(raw):
    assert validate(raw, CHUNKS) == (FALLBACK, [])


# 9. Multiple valid citations (live Q3 format "[1][2]"), duplicates collapsed, order kept
def test_multiple_valid_citations():
    raw = '{"answer":"Yes, direct flood damage is covered [1][2].","sources":[1,2]}'
    answer, sources = validate(raw, CHUNKS)
    assert answer == 'Yes, direct flood damage is covered [1][2].'
    assert pages(sources) == [1, 2]

def test_duplicate_source_ids_collapsed():
    answer, sources = validate('{"answer":"Covered [2] under own damage [2].","sources":[2,2]}', CHUNKS)
    assert pages(sources) == [2]
