"""P3 Step 1 qualifier detection (evaluation-only, shadow mode). Synthetic sentences only - not taken from the policy PDFs."""
import copy
import inspect
import re

import pytest

from evaluation import qualifier_check as qc


def ex(i, text, file='synthetic_test.pdf', page=1):
    return {'id': i, 'file': file, 'page': page, 'text': text}


HAIL = ex(1, 'Hail damage Hail damage to the bodywork is covered under own damage. Damage to the sunroof caused by hail while '
             'the sunroof is left open is excluded. Hail claims are subject to the compulsory deductible.')
GLASS = ex(2, 'Windscreen cover Windscreen repair is reimbursed up to INR 4,200 per claim. Glass claims must be reported within 3 days.')
KEYS = ex(3, 'Key replacement The Key Replacement Cover add-on was not purchased under this policy. Lost keys are not covered.')
UNRELATED = ex(4, 'Racing events Damage while taking part in a racing event is excluded. Pet injuries are not covered.')


def flags(question, answer, excerpts, cited, **kw):
    return qc.check(question, answer, excerpts, cited, **kw)['flags']


def quotes(fs):
    return [f['quote'] for f in fs]


# ---------------------------------------------------------------- detection of missing qualifiers
def test_missing_exclusion_detected():
    fs = flags('Is hail damage covered?', 'Yes, hail damage to the bodywork is covered under own damage [1].', [HAIL], [1])
    f = next(f for f in fs if 'sunroof' in f['quote'])
    assert f['label'] == qc.FLAG and 'EXCLUSION' in f['categories'] and f['high_risk'] is True
    assert f['citation_id'] == 1 and f['cited'] is True and f['source_file'] == 'synthetic_test.pdf' and f['source_page'] == 1


def test_missing_deductible_detected():
    fs = flags('Is hail damage covered?', 'Yes, hail damage is covered; the sunroof exclusion applies when hail enters an open '
               'sunroof, which is excluded [1].', [HAIL], [1])
    assert any('deductible' in q for q in quotes(fs))
    f = next(f for f in fs if 'deductible' in f['quote'])
    assert 'DEDUCTIBLE' in f['detail']['missing_categories']


def test_missing_monetary_limit_detected():
    fs = flags('Is my windscreen repair covered?', 'Yes, windscreen repair is reimbursed [2]. Report glass claims within 3 days, '
               'as you must.', [GLASS], [2])
    f = next(f for f in fs if '4,200' in f['quote'])
    assert 'MONETARY_LIMIT' in f['categories'] and f['detail']['missing_amounts'] == ['4200']


def test_missing_addon_restriction_detected():
    fs = flags('Does my key replacement cover pay for lost keys?', 'Lost keys are not covered [3].', [KEYS], [3])
    f = next(f for f in fs if 'not purchased' in f['quote'])
    assert 'ADDON_STATUS' in f['detail']['missing_categories'] and f['high_risk'] is True


# ---------------------------------------------------------------- qualifier already present / equivalent wording
def test_qualifier_already_present_is_not_flagged():
    ans = ('Hail damage to the bodywork is covered, subject to the compulsory deductible. Damage to the sunroof caused by hail '
           'while the sunroof is left open is excluded [1].')
    assert flags('Is hail damage covered?', ans, [HAIL], [1]) == []


def test_equivalent_wording_hyphenation_and_synonyms():
    ans = ('Hail cover applies, subject to the compulsory excess; sun-roof damage from hail while the sun roof is left open is '
           'not covered [1].')
    fs = flags('Is hail damage covered?', ans, [HAIL], [1])
    assert fs == [], fs          # 'excess' == deductible, 'not covered' == excluded, 'sun-roof'/'sun roof' == sunroof


def test_negation_mismatch_flagged():
    ans = 'Hail damage is covered, subject to the compulsory deductible, and sunroof damage caused by hail while the sunroof is left open is covered too [1].'
    fs = flags('Is hail damage covered?', ans, [HAIL], [1])
    f = next(f for f in fs if 'sunroof' in f['quote'])
    assert f['detail']['negation_mismatch'] is True and f['high_risk'] is True


def test_partial_condition_omission():
    ans = 'Hail damage is covered subject to the compulsory deductible; damage to the sunroof is excluded [1].'
    fs = flags('Is hail damage covered?', ans, [HAIL], [1])
    f = next(f for f in fs if 'sunroof' in f['quote'])
    assert f['missing_reason'] == 'PARTIAL_CONDITION_MISSING'
    assert {'left', 'open'} <= set(f['detail']['missing_condition_terms'])    # the 'while left open' condition was dropped


# ---------------------------------------------------------------- relevance
def test_unrelated_qualifier_rejected():
    fs = flags('Is hail damage covered?', 'Yes, hail damage is covered subject to the compulsory deductible [1][2]. The sunroof '
               'damage caused by hail while the sunroof is left open is excluded.', [HAIL, UNRELATED], [1, 4])   # unrelated excerpt is cited
    assert not any('racing' in q.lower() or 'pet' in q.lower() for q in quotes(fs))


def test_unrelated_exclusion_in_same_excerpt_rejected():
    mixed = ex(5, 'Hail damage Hail damage is covered under own damage. Racing events Damage during racing events is excluded.')
    fs = flags('Is hail damage covered?', 'Yes, hail damage is covered [5].', [mixed], [5])
    assert not any('racing' in q.lower() for q in quotes(fs))


def test_multiple_qualifiers_in_one_sentence_and_excerpt():
    multi = ex(6, 'Hail damage Hail repairs are subject to the deductible; hail damage to open convertibles is excluded.')
    fs = flags('Is hail damage covered?', 'Yes, hail repairs are covered [6].', [multi], [6])
    cats = {c for f in fs for c in f['detail']['missing_categories']}
    assert len(fs) == 2 and {'DEDUCTIBLE', 'EXCLUSION'} <= cats       # clause split at ';' gives one flag per clause


def test_duplicate_flags_merged():
    dup = ex(7, HAIL['text'], page=1)
    fs = flags('Is hail damage covered?', 'Yes, hail damage to the bodywork is covered [1][7].', [HAIL, dup], [1, 7])
    sunroof = [f for f in fs if 'sunroof' in f['quote']]
    assert len(sunroof) == 1 and sunroof[0]['citation_ids'] == [1, 7]


# ---------------------------------------------------------------- inputs and guarantees
def test_invalid_or_absent_citation_ids():
    out = qc.check('Is hail damage covered?', 'Yes [9].', [HAIL], [9, '1', True])
    assert out['flags'] == [] and len(out['warnings']) == 3


def test_empty_evidence():
    out = qc.check('Is hail damage covered?', 'Yes.', [], [])
    assert out['flags'] == [] and any('no evidence' in w for w in out['warnings'])


def test_uncited_scope_is_separate_and_marked():
    assert flags('Is hail damage covered?', 'Yes, covered.', [HAIL], []) == []
    fs = flags('Is hail damage covered?', 'Yes, covered.', [HAIL], [], include_uncited=True)
    assert fs and all(f['cited'] is False and any('not cited' in u for u in f['uncertainty']) for f in fs)


def test_exact_quotation_preserved():
    fs = flags('Is hail damage covered?', 'Yes, hail damage is covered [1].', [HAIL], [1])
    for f in fs:
        s, e = f['quote_span']
        assert HAIL['text'][s:e] == f['quote'] and f['quote'] in HAIL['text']


def test_original_answer_and_inputs_unchanged():
    answer, excerpts, cited = 'Yes, hail damage is covered [1].', [copy.deepcopy(HAIL)], [1]
    before = (answer, copy.deepcopy(excerpts), list(cited))
    out = qc.check('Is hail damage covered?', answer, excerpts, cited)
    assert (answer, excerpts, cited) == before
    assert 'answer' not in out and all('answer' not in f for f in out['flags'])     # nothing rewritten or appended


def test_flags_are_potential_not_confirmed():
    fs = flags('Is hail damage covered?', 'Yes [1].', [HAIL], [1])
    assert fs and all(f['label'] == 'POTENTIAL_MISSING_QUALIFIER' for f in fs)
    assert all(f['confidence'] in ('HIGH', 'MEDIUM', 'LOW') and isinstance(f['uncertainty'], list) for f in fs)


def test_missing_purchase_evidence_advisory():
    desc = ex(8, 'Tyre Protection What it pays Tyre Protection pays for tyre replacement after a puncture.')
    out = qc.check('Will my tyre be replaced?', 'Yes, Tyre Protection covers tyre replacement [8].', [desc], [8])
    assert out['advisories'] and out['advisories'][0]['label'] == 'NO_PURCHASE_EVIDENCE'
    bought = ex(9, 'Tyre Protection was purchased for this policy.')
    out2 = qc.check('Will my tyre be replaced?', 'Yes, Tyre Protection covers tyre replacement [8].', [desc, bought], [8])
    assert out2['advisories'] == []


def test_no_question_specific_hardcoding():
    src = inspect.getsource(qc)
    assert not re.search(r'KB-\d|P2-D|SR-0|MTR-DEMO|1,500|1,000|600,000|2,500', src)
    assert not re.search(r'motor_policy|synthetic_motor_policy|knowledge_base|questions\.json', src)


def test_engine_not_imported_by_production_code():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    for p in [root / 'app.py', *(root / 'src').glob('*.py')]:
        assert 'qualifier_check' not in p.read_text(encoding='utf-8')
