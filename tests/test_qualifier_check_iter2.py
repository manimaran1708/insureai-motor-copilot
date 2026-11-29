"""P3 iteration 2 regression tests - one or more per corrected failure mechanism. Synthetic sentences only."""
import copy

from evaluation import qualifier_check as qc


def ex(i, text):
    return {'id': i, 'file': 'synthetic_test.pdf', 'page': 2, 'text': text}


def run(q, a, exs, cited, **kw):
    return qc.check(q, a, exs, cited, **kw)['flags']


# ---------------------------------------------------------------- A: no page-wide section without a credible heading
NO_HEADINGS = ex(1, 'Hail damage is covered under own damage. Accessories are covered only if declared in the schedule. '
                    'Damage during racing events is excluded.')


def test_unrelated_qualifiers_on_page_without_headings_not_flagged():
    fs = run('Is hail damage covered?', 'Yes, hail damage is covered under own damage [1].', [NO_HEADINGS], [1])
    assert fs == []                                     # iteration 1 treated the whole page as one hail-related section
    assert all(s.section is None for s in qc.segments(NO_HEADINGS))


def test_section_context_still_works_under_a_credible_heading():
    under = ex(2, 'Hail and sunroof damage Hail damage is covered under own damage. Damage to an open sunroof is excluded.')
    fs = run('Is hail damage covered?', 'Yes, hail damage is covered [2].', [under], [2])
    assert any('sunroof' in f['quote'] for f in fs)


def test_glued_single_word_heading_starts_its_own_section():
    page = ex(3, 'Hail Hail damage is covered under own damage. Accessories Accessories are covered only if declared in the schedule.')
    segs = qc.segments(page)
    assert [s.heading for s in segs] == ['Hail', 'Accessories'] and segs[0].section != segs[1].section
    assert run('Is hail damage covered?', 'Yes, hail damage is covered [3].', [page], [3]) == []


def test_addon_status_lines_need_direct_relevance():
    lst = ex(4, 'Add-on covers not purchased Glass Protection - not purchased. Key Cover - not purchased. Tyre Cover - not purchased.')
    fs = run('Is glass protection included?', 'Yes, it is included [4].', [lst], [4])
    assert [f['quote'] for f in fs] == ['Glass Protection - not purchased.']


# ---------------------------------------------------------------- B: header / footer fragments
def test_header_and_footer_fragments_are_not_quoted():
    page = ex(5, 'Sample Brochure | Page 2 of 5 Hail damage Hail damage is covered. Damage to an open sunroof caused by hail is excluded.')
    fs = run('Is hail damage covered?', 'Yes, hail damage is covered [5].', [page], [5])
    for f in fs:
        assert '|' not in f['quote'] and 'Page 2' not in f['quote']
        s, e = f['quote_span']
        assert page['text'][s:e] == f['quote']
    assert any('sunroof' in f['quote'] for f in fs)


def test_substantive_sentence_after_header_is_kept():
    page = ex(6, 'Sample Policy | Page 1 of 3 Damage to an open sunroof caused by hail is excluded.')
    fs = run('Is hail damage to my sunroof covered?', 'Yes [6].', [page], [6])
    assert fs and fs[0]['quote'] == 'Damage to an open sunroof caused by hail is excluded.'


# ---------------------------------------------------------------- C: numbers
def test_policy_identifier_digits_are_not_amounts():
    assert qc.amounts('Policy ABC-DEMO-123 and reference X12') == set()
    clause = ex(7, 'Windscreen cover Windscreen repair under policy XYZ-777 is reimbursed up to INR 4,200 per claim.')
    assert run('Is windscreen repair covered?', 'Windscreen repair is reimbursed up to 4200 per claim [7].', [clause], [7]) == []


def test_valid_amounts_and_percentages():
    assert qc.amounts('up to INR 4,200, a 35% share and 12000 per year') == {'4200', '35%', '12000'}
    clause = ex(8, 'Windscreen cover Windscreen repair is reimbursed up to INR 4,200 per claim.')
    fs = run('Is windscreen repair covered?', 'Windscreen repair is reimbursed [8].', [clause], [8])
    assert fs and fs[0]['detail']['missing_amounts'] == ['4200']


# ---------------------------------------------------------------- D: normalisation
def test_stemming_keeps_double_s_words():
    assert qc.stem('loss') == 'loss' and qc.stem('glass') == 'glass' and qc.stem('bonus') == 'bonus'
    assert qc.stem('losses') == 'loss' and qc.stem('claims') == 'claim'


def test_zero_dep_equals_zero_depreciation():
    clause = ex(9, 'Zero depreciation does not apply to theft or total loss.')
    fs = run('Is theft covered?', 'Theft is covered, but zero-dep does not apply to theft [9].', [clause], [9])
    assert fs == []                                     # compound list: only the question-aligned item (theft) is required


# ---------------------------------------------------------------- E: presence / paraphrase / partial / compound
def test_deductible_paraphrase_is_accepted():
    clause = ex(10, 'Insured events Hail is an insured event. Cover is subject to the exclusions, conditions and deductibles.')
    ans = 'Hail damage is covered, subject to the usual terms, conditions and any applicable excess [10].'
    assert run('Is hail damage covered?', ans, [clause], [10]) == []


def test_partial_versus_complete_exclusion_condition():
    clause = ex(11, 'Hail and engines Damage to the engine caused by restarting a hail-soaked engine is excluded.')
    partial = run('Is hail damage covered?', 'Yes; engine damage from a hail-soaked engine is excluded [11].', [clause], [11])
    assert partial and partial[0]['missing_reason'] == 'PARTIAL_CONDITION_MISSING'
    assert 'restart' in partial[0]['detail']['missing_condition_terms']
    complete = run('Is hail damage covered?', 'Yes; engine damage caused by restarting a hail-soaked engine is excluded [11].',
                   [clause], [11])
    assert complete == []


def test_compound_qualifier_requires_only_question_aligned_items_but_keeps_subject():
    clause = ex(12, 'Glass Protection does not apply to theft or vandalism.')
    assert run('Does glass protection apply to theft?', 'Glass protection does not apply to theft [12].', [clause], [12]) == []
    missing_subject = run('Does glass protection apply to theft?', 'Theft claims are handled by the police first [12].', [clause], [12])
    assert missing_subject and 'EXCEPTION_RESTRICTION' in missing_subject[0]['detail']['missing_categories']


def test_marker_must_be_anchored_to_the_qualifier():
    clause = ex(13, 'Hail damage Damage to an open sunroof caused by hail is excluded.')
    ans = 'Hail damage is covered. Racing damage is excluded [13].'           # 'excluded' refers to something else
    fs = run('Is hail damage covered?', ans, [clause], [13])
    assert any('sunroof' in f['quote'] for f in fs)


def test_negation_mismatch_still_detected():
    clause = ex(14, 'Zero depreciation does not apply to theft.')
    fs = run('Does zero depreciation apply to theft?', 'Yes, zero depreciation applies to theft claims [14].', [clause], [14])
    assert fs and fs[0]['high_risk'] is True


# ---------------------------------------------------------------- F: ranking and cap
MANY = ex(15, 'Hail damage Hail damage is covered subject to the compulsory deductible. Damage to an open sunroof caused by hail is '
              'excluded. Hail repairs must be done at an approved garage. Hail repairs are reimbursed up to INR 9,900 per claim.')


def test_flags_are_ranked_by_severity_relevance_confidence():
    fs = run('Is hail damage covered?', 'Yes [15].', [MANY], [15])
    assert len(fs) >= 4 and [f['rank'] for f in fs] == list(range(1, len(fs) + 1))
    assert all(a['rank_score'] >= b['rank_score'] for a, b in zip(fs, fs[1:]))
    assert fs[0]['high_risk'] is True and 'sunroof' in fs[0]['quote']


def test_cap_keeps_top_k_and_does_not_mutate():
    fs = run('Is hail damage covered?', 'Yes [15].', [MANY], [15])
    before = copy.deepcopy(fs)
    capped = qc.cap_flags(fs, 2)
    assert capped == before[:2] and fs == before


# ---------------------------------------------------------------- guarantees
def test_exact_quote_preserved_with_heading_removed():
    fs = run('Is hail damage covered?', 'Yes [15].', [MANY], [15])
    for f in fs:
        s, e = f['quote_span']
        assert MANY['text'][s:e] == f['quote'] and not f['quote'].startswith('Hail damage Hail')


def test_original_answer_and_inputs_unchanged():
    answer, exs = 'Yes, hail damage is covered [15].', [copy.deepcopy(MANY)]
    snapshot = (answer, copy.deepcopy(exs))
    out = qc.check('Is hail damage covered?', answer, exs, [15])
    assert (answer, exs) == snapshot and all('answer' not in f for f in out['flags'])
