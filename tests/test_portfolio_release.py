"""Portfolio release: PUBLIC_DEMO safeguards, live-call limits and archived examples.
Offline only: reuses the M1 AppTest fixture (fake embedder, mocked rag.ask, .env loading disabled). No live Groq calls."""
import json

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

import src.rag as rag
from test_app_m1 import FakeAPIError, ROOT, app, load, texts   # noqa: F401  (app is a pytest fixture)

ARCHIVED_LABEL = 'Archived development result — not generated live.'
EXAMPLES = json.loads((ROOT / 'data' / 'archived_examples.json').read_text(encoding='utf-8'))['examples']


@pytest.fixture(autouse=True)
def fresh_limits():
    st.cache_resource.clear()            # the rolling-hour counter is a shared cache resource; start every test empty
    yield
    st.cache_resource.clear()


def public(monkeypatch, session=5, hourly=20):
    monkeypatch.setenv('PUBLIC_DEMO', 'true')
    monkeypatch.setenv('PUBLIC_SESSION_LIMIT', str(session))
    monkeypatch.setenv('PUBLIC_HOURLY_LIMIT', str(hourly))


def ask_n(at, n, question='What is the IDV?'):
    for i in range(n):
        at.chat_input[0].set_value(f'{question} ({i})').run()


# ---------------------------------------------------------------- configuration and uploads
def test_public_demo_is_off_by_default_and_local_upload_remains_available(app):
    app.run()
    assert 'upload' in app.sidebar.radio[0].options or 'Upload my own PDFs' in app.sidebar.radio[0].options
    app.sidebar.radio[0].set_value('upload').run()
    assert len(app.sidebar.get('file_uploader')) == 1 and not app.exception


def test_public_demo_hides_upload_mode(app, monkeypatch):
    public(monkeypatch)
    app.run()
    options = ' '.join(str(o) for o in app.sidebar.radio[0].options)
    assert 'Upload' not in options and 'upload' not in options
    assert not app.sidebar.get('file_uploader')
    assert 'Custom PDF upload is disabled in this public demo' in texts(app)
    assert any('Public demo' in str(b.proto) for b in app.get('badge')) or 'Public demo' in texts(app)


def test_public_demo_rejects_upload_mode_at_logic_level(app, monkeypatch):
    public(monkeypatch)
    app.session_state['mode'] = 'upload'                 # forged state: must still never index uploads
    app.run()
    assert not app.exception and not app.sidebar.get('file_uploader')
    app.sidebar.checkbox[0].check().run()
    app.sidebar.button[0].click().run()
    assert app.session_state['index_mode'] == 'builtin_kb'


def test_public_demo_hides_api_key_input(app, monkeypatch):
    public(monkeypatch)
    monkeypatch.delenv('GROQ_API_KEY')
    load(app)
    assert not app.sidebar.text_input                    # no key field for visitors
    assert 'Live answers are not available in this demo right now' in texts(app) and app.chat_input[0].disabled


def test_local_mode_still_offers_api_key_input(app, monkeypatch):
    monkeypatch.delenv('GROQ_API_KEY')
    load(app)
    assert len(app.sidebar.text_input) == 1


# ---------------------------------------------------------------- live-call limits
def test_session_limit_checked_before_provider_call(app, monkeypatch):
    public(monkeypatch, session=2)
    load(app)
    ask_n(app, 2)
    assert len(app.calls) == 2 and app.session_state['live_attempts'] == 2
    assert app.chat_input[0].disabled and 'You have used the 2 live questions' in texts(app)


def test_failed_provider_attempts_count_against_the_session_limit(app, monkeypatch):
    public(monkeypatch, session=1)
    load(app)
    app.state['reply'] = FakeAPIError('rate limited', 429)
    app.chat_input[0].set_value('What is the IDV?').run()
    assert len(app.calls) == 1 and app.session_state['live_attempts'] == 1 and app.session_state['history'] == []
    assert app.chat_input[0].disabled                    # the failed attempt used the only allowed call


def test_application_wide_hourly_limit_spans_sessions(app, monkeypatch):
    public(monkeypatch, session=5, hourly=2)
    load(app)
    ask_n(app, 2)
    assert len(app.calls) == 2
    other = AppTest.from_file(str(ROOT / 'app.py'), default_timeout=120)   # a second visitor, same server process
    load(other)
    other.chat_input[0].set_value('Which add-on covers were purchased?').run()
    assert len(app.calls) == 2                            # blocked before any provider call
    assert 'reached its limit of 2 live questions per hour' in texts(other)
    assert other.session_state['live_attempts'] == 0 and other.session_state['history'] == []


def test_limits_do_not_apply_outside_public_demo(app):
    load(app)
    ask_n(app, 6)
    assert len(app.calls) == 6 and not app.chat_input[0].disabled


# ---------------------------------------------------------------- archived examples
def _open_archived(at):
    at.segmented_control(key='view').set_value('Archived examples').run()
    return at


def test_archived_examples_make_zero_api_calls_and_need_no_key(app, monkeypatch):
    monkeypatch.delenv('GROQ_API_KEY')
    app.run()                                            # no knowledge base loaded, no key
    _open_archived(app)
    assert app.calls == [] and not app.exception
    page = texts(app)
    assert ARCHIVED_LABEL in page
    kb3 = next(e for e in EXAMPLES if e['id'] == 'KB-003')
    kb41 = next(e for e in EXAMPLES if e['id'] == 'KB-041')
    assert [t.value for t in app.text if t.value == kb3['question']] and [t.value for t in app.text if t.value == kb41['question']]
    shown_excerpts = [t.value for t in app.text]
    assert all(s['excerpt'] in shown_excerpts for s in kb3['sources'])           # exact archived excerpts
    assert kb41['answer'] == rag.FALLBACK and rag.FALLBACK in page and 'No accepted source references' in page
    assert [e.label for e in app.expander if e.label.startswith('[')] == [f"[{s['n']}] {s['title']} - page {s['page']}" for s in kb3['sources']]


def test_archived_examples_keep_safety_notices(app):
    app.run()
    _open_archived(app)
    page = texts(app)
    assert 'Final claim decisions require authorized human review' in page
    assert len([c for c in app.caption if c.value.startswith('AI-generated answers may omit')]) == 2
    assert 'Citation validation checks source references, not factual accuracy or completeness.' in page


def test_archived_examples_available_in_public_demo_when_limit_reached(app, monkeypatch):
    public(monkeypatch, session=1)
    load(app)
    ask_n(app, 1)
    _open_archived(app)
    assert len(app.calls) == 1 and ARCHIVED_LABEL in texts(app)


def test_archived_data_matches_the_verified_archive_records():
    assert [e['id'] for e in EXAMPLES] == ['KB-003', 'KB-041']
    kb3 = EXAMPLES[0]
    assert kb3['state'] == 'ANSWERED' and 'INR' in kb3['answer'] and '3,500' in kb3['answer'] and kb3['accepted'] == [1, 2]
    assert [s['file'] for s in kb3['sources']] == ['motor_policy_wording.pdf', 'motor_policy_schedule.pdf']
    assert EXAMPLES[1]['state'] == 'FALLBACK' and EXAMPLES[1]['sources'] == []


# ---------------------------------------------------------------- branding and existing behaviour
def test_brand_header_and_description(app):
    app.run()
    assert any('**InsureAI** | Motor Copilot' == m.value for m in app.markdown)
    assert 'Answers come only from retrieved policy excerpts' in texts(app)
    assert not (ROOT / 'app.py').read_text(encoding='utf-8').count('<button')    # no HTML tags inside the CSS block


def test_live_citation_selection_still_works_in_public_demo(app, monkeypatch):
    public(monkeypatch)
    load(app)
    app.chat_input[0].set_value('What is the IDV?').run()
    assert app.session_state['selected'] == (app.session_state['index_sig'], 0, 1)
    assert app.calls[0]['chunks'][0].text in [t.value for t in app.text]


# ---------------------------------------------------------------- AGPL source offer (visible source-code link)
SOURCE_URL = 'https://github.com/manimaran1708/insureai-motor-copilot'


def _source_links(at):
    return [b for b in at.get('link_button') if b.proto.label == 'Source code on GitHub']


def test_source_code_link_visible_in_live_and_archived_views(app):
    app.run()
    links = _source_links(app)
    assert len(links) == 1 and links[0].proto.url == SOURCE_URL
    assert 'Copyright (C) 2026 Manimaran' in texts(app) and 'GNU AGPL-3.0' in texts(app) and 'WITHOUT ANY WARRANTY' in texts(app) and 'corresponding source code' in texts(app)
    _open_archived(app)
    assert len(_source_links(app)) == 1 and _source_links(app)[0].proto.url == SOURCE_URL


def test_source_code_link_present_in_public_demo(app, monkeypatch):
    public(monkeypatch)
    load(app)
    assert len(_source_links(app)) == 1 and _source_links(app)[0].proto.url == SOURCE_URL
    assert 'Final claim decisions require authorized human review' in texts(app)


def test_licence_files_are_agpl():
    lic = (ROOT / 'LICENSE').read_text(encoding='utf-8')
    assert lic.lstrip().startswith('GNU AFFERO GENERAL PUBLIC LICENSE') and 'Version 3, 19 November 2007' in lic
    assert 'END OF TERMS AND CONDITIONS' in lic and 'MIT License' not in lic
    head = (ROOT / 'app.py').read_text(encoding='utf-8').splitlines()[:3]
    assert head[0].endswith('Copyright (C) 2026 Manimaran') and head[1] == '# SPDX-License-Identifier: AGPL-3.0-only'
