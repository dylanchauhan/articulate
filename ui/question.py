"""Practice page: 'Need something to say?' random question card with a suggested structure."""
from __future__ import annotations

import html

import streamlit as st

from pipeline.questions import CATEGORIES, pick

ANY = 'Any type'


def _new():
    cat = st.session_state.get('question_type', ANY)
    prev = st.session_state.get('practice_question')
    st.session_state.practice_question = pick(None if cat == ANY else cat, prev.text if prev else None)


def render() -> None:
    a, b = st.columns([1, 1], vertical_alignment='bottom')
    a.selectbox('Question type', [ANY] + [c.name for c in CATEGORIES], key='question_type')
    b.button('🎲 New question', width='stretch', key='new_question', on_click=_new)
    q = st.session_state.get('practice_question')
    if not q:
        st.caption('Not sure what to say? Get a random question and answer it out loud.')
        return
    steps = ''.join(f'<li><b>{html.escape(s)}</b></li>' for s in q.category.steps)
    st.markdown(f'<div class="card lesson"><span class="pill purple">{html.escape(q.category.name)}</span> '
                f'<span class="pill blue">aim for {q.category.seconds}</span>'
                f'<h3 style="margin:.5rem 0">{html.escape(q.text)}</h3>'
                f'<p class="muted" style="margin:.2rem 0">Try the <b>{html.escape(q.category.framework)}</b> structure:</p>'
                f'<ol class="qsteps">{steps}</ol></div>', unsafe_allow_html=True)
