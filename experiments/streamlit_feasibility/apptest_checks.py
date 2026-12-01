"""Headless logic checks for the feasibility experiment (Streamlit AppTest; no browser, no network, no AI).

Run from the repository root:  .venv\\Scripts\\python.exe experiments\\streamlit_feasibility\\apptest_checks.py
Deliberately NOT named test_*.py, so the project's pytest suite (579 tests) is unchanged.
"""
import sys
from pathlib import Path
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).with_name('feasibility_app.py'))
results = []


def check(name, ok, detail=''):
    results.append(ok)
    print(('PASS ' if ok else 'FAIL ') + name + (f'  -- {detail}' if detail and not ok else ''))


def fresh(variant='C'):
    at = AppTest.from_file(APP, default_timeout=30)
    at.query_params['variant'] = variant
    return at.run()


def btn(at, key):
    return next(b for b in at.button if b.key == key)


def metric(at, label):
    """F04: metrics are readable 'Label: **value**' lines (st.metric truncated 'Questions processed')."""
    for m in at.markdown:
        if m.value.startswith(label + ': **'):
            return m.value[len(label) + 4:-2]
    return None


def texts(at):
    return ' '.join(str(e.value) for kind in ('markdown', 'caption', 'text', 'info', 'warning') for e in getattr(at, kind))


for variant in ('A', 'B', 'C'):
    at = fresh(variant)
    check(f'{variant}: no exception on first run', not at.exception, str(at.exception))
    check(f'{variant}: D08 label "Questions processed" present, "Questions answered" absent',
          metric(at, 'Questions processed') == '0' and 'Questions answered' not in texts(at) and not at.metric)
    check(f'{variant}: D04 visible guidance "Questions are limited to 1,500 characters."', 'Questions are limited to 1,500 characters.' in texts(at))
    check(f'{variant}: load disabled before consent; composer disabled', btn(at, 'load_btn').disabled and at.chat_input[0].disabled)
    at.checkbox(key='consent').check().run()
    check(f'{variant}: consent enables "Load knowledge base"', not btn(at, 'load_btn').disabled and btn(at, 'load_btn').label == 'Load knowledge base')
    btn(at, 'load_btn').click().run()
    check(f'{variant}: D01 valid index -> "Already indexed" disabled', btn(at, 'load_btn').disabled and btn(at, 'load_btn').label == 'Already indexed')
    check(f'{variant}: metrics 5/27/27/0', [metric(at, k) for k in ('Documents', 'Pages', 'Text chunks', 'Questions processed')] == ['5', '27', '27', '0'])
    for raw, why in (('', 'empty'), ('   \n ', 'whitespace-only')):
        before = at.session_state['processing_calls']
        at.chat_input[0].set_value(raw).run()
        check(f'{variant}: D04 {why} rejected before processing', at.session_state['processing_calls'] == before and at.session_state['rejected'] >= 1)
    # Native max_chars: an over-limit value is truncated to 1,500 before the script sees it (validator = defence in depth)
    flash_before = at.session_state['processing_calls']
    at.chat_input[0].set_value('x' * 1501).run()
    check(f'{variant}: D04 over-limit input truncated to 1,500 by native max_chars (never > limit; not archived -> no answer)',
          at.session_state['processing_calls'] == flash_before + 1 and len(at.session_state['history']) == 0
          and 'outside' in at.session_state['flash'][1])
    at.button(key='sugg_0').click().run()
    check(f'{variant}: suggestion pre-populates the composer without submitting',
          at.chat_input[0].value == 'What is the total deductible for each own-damage claim?' and len(at.session_state['history']) == 0)
    q3 = 'What is the total deductible for each own-damage claim?'
    at.chat_input[0].set_value(q3).run()
    check(f'{variant}: archived KB-003 answer added; [1] selected by default', len(at.session_state['history']) == 1 and at.session_state['selected'] == (1, 1))
    check(f'{variant}: D03 "INR 3,500" wrapped in ** (all other characters escaped)', any('**INR' in m.value and '3,500**' in m.value for m in at.markdown))
    btn(at, 'cite_1_2').click().run()
    check(f'{variant}: citation identity (answer 1, [2]); selected state in label text', at.session_state['selected'] == (1, 2) and btn(at, 'cite_1_2').label.endswith('(selected)'))
    at.chat_input[0].set_value('What is the annual premium for MTR-DEMO-001?').run()
    check(f'{variant}: KB-041 insufficient evidence clears selection; 2 processed',
          at.session_state['selected'] is None and metric(at, 'Questions processed') == '2')
    check(f'{variant}: fallback evidence view shows no earlier evidence', 'No supporting sources' in texts(at) and not any(b.key and b.key.startswith('src_') for b in at.button))
    btn(at, 'cite_1_2').click().run()
    check(f'{variant}: older answer evidence selectable after newer answer', at.session_state['selected'] == (1, 2))
    at.chat_input[0].set_value('Is my car covered for hail?').run()
    check(f'{variant}: valid non-archived question processed but not counted (app counts successful results only)',
          len(at.session_state['history']) == 2)
    at.radio(key='mode').set_value('original').run()
    check(f'{variant}: mode change clears index + answers and re-enables loading',
          at.session_state['index'] is None and at.session_state['history'] == [] and btn(at, 'load_btn').label == 'Load knowledge base' and not btn(at, 'load_btn').disabled)
    at.toggle(key='sim_missing_key').set_value(True).run()
    btn(at, 'load_btn').click().run()
    check(f'{variant}: missing configuration disables the composer', at.chat_input[0].disabled)
    check(f'{variant}: no exception during the whole flow', not at.exception, str(at.exception))

# F06 compact citation labels (query parameter cite=compact)
at = AppTest.from_file(APP, default_timeout=30)
at.query_params['variant'] = 'C'; at.query_params['cite'] = 'compact'
at.run(); at.checkbox(key='consent').check().run(); btn(at, 'load_btn').click().run()
at.chat_input[0].set_value('What is the total deductible for each own-damage claim?').run()
check('C compact: citation labels "[1] (selected)" and "[2]"', [btn(at, 'cite_1_1').label, btn(at, 'cite_1_2').label] == ['[1] (selected)', '[2]'])
check('C compact: inspector keeps descriptive titles', any(b.key == 'src_1_1_p' and 'Motor Policy Wording' in b.label for b in at.button))

print(f'\n{sum(results)}/{len(results)} AppTest checks passed')
sys.exit(0 if all(results) else 1)
