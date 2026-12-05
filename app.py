"""Articulate — reference-led speech coaching (Streamlit shell)."""
from __future__ import annotations

import hashlib
import html
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from pipeline.compare import compare
from pipeline.cues import annotate
from pipeline.progress import comparable_takes, focus_next, trends
from pipeline.runner import analyze
from pipeline.schemas import SpeechProfile
from storage import SessionStore
from ui import coached, home, library, playalong, progress_cards, question, transcript
from ui.components import (HOME, SessionSummary, empty_state, heading, next_step, register_pages, sidebar,
                           stepper)
from ui.theme import SERIES, TOKENS, apply_theme, plotly_layout

load_dotenv(Path(__file__).with_name('.env'))
st.set_page_config(page_title='Articulate · Speak like the people who inspire you', page_icon='🎙️', layout='wide',
                   initial_sidebar_state='expanded')
apply_theme()

UNITS = {'Speaking pace': 'WPM', 'Pause pattern': '/min', 'Loudness dynamics': 'dB',
         'Clarity': '/min'}


def init_state():
    for key, default in [('reference', None), ('references', {}), ('attempt_reference_ids', {}), ('attempts', []),
                         ('active_attempt', None), ('last_error', None), ('reference_name', None)]:
        st.session_state.setdefault(key, default)
    st.session_state.setdefault('store', SessionStore())


def summary() -> SessionSummary:
    comp = st.session_state.get('comparison')
    return SessionSummary(reference_name=st.session_state.reference_name,
                          has_reference=st.session_state.reference is not None,
                          attempts=len(st.session_state.attempts),
                          latest_score=comp.score if comp is not None else None)


def active_attempt() -> SpeechProfile | None:
    return next((p for p in st.session_state.attempts if p.recording_id == st.session_state.active_attempt), None)


def profile_metrics(p: SpeechProfile):
    m = p.metrics
    cols = st.columns(4)
    for col, label, val, fmt in zip(cols, ['Pace', 'Loudness range', 'Fillers', 'Pauses'],
                                    [m.pace_wpm, m.loudness_range_db, m.fillers_per_min, m.pauses_per_min],
                                    ['{:.0f} WPM', '{:.1f} dB', '{:.1f}/min', '{:.1f}/min']):
        col.metric(label, '—' if val is None else fmt.format(val))


def run_analysis(uploaded, slot):
    if not uploaded:
        return None
    data = uploaded.getvalue()
    digest = hashlib.sha256(data).hexdigest()
    st.session_state[f'{slot}_audio'] = data
    cache = st.session_state.setdefault('analysis_cache', {})
    key = (slot, digest)
    if key in cache:
        return cache[key]
    with st.spinner('Listening closely… transcribing and measuring delivery'):
        try:
            p = analyze(data, uploaded.name, uploaded.type)
            cache[key] = p
            st.session_state.store.save(p)
            return p
        except Exception as exc:
            st.error(str(exc))
            return None


def _play(data, name):
    st.video(data) if name.lower().endswith(('.mp4', '.mov')) else st.audio(data)


# ------------------------------------------------------------------ views
def practice(s: SessionSummary):
    stepper('Practice', s)
    heading('Step 1 · Practice room', 'Learn from a voice you admire',
            'Add a reference speaker, then record your own take. Your voice stays yours.')
    left, right = st.columns([1, 1], gap='large')
    with left:
        done = '<span class="pill green">✓ Ready</span>' if st.session_state.reference else '<span class="pill blue">Start here</span>'
        st.markdown(f'<div class="card"><span class="num">1</span> {done}<h3>Choose your inspiration</h3>'
                    '<p class="muted">Pick a speaker from the library, or upload your own clip (up to 3 minutes, one main speaker).</p></div>',
                    unsafe_allow_html=True)
        source = st.radio('Reference source', ['Speaker library', 'Upload your own'], horizontal=True,
                          key='reference_source', label_visibility='collapsed')
        if source == 'Speaker library':
            library.picker()
        else:
            ref_name = st.text_input('Speaker name', placeholder='e.g. a mentor or a speaker you admire')
            ref_file = st.file_uploader('Reference recording', type=['wav', 'mp3', 'm4a', 'mp4', 'mov'], key='reference_upload')
            if ref_file and st.button('Analyze reference', type='primary', width='stretch'):
                p = run_analysis(ref_file, 'reference')
                if p:
                    st.session_state.reference = p
                    st.session_state.references[p.recording_id] = p
                    st.session_state.active_reference_id = p.recording_id
                    st.session_state.reference_name = ref_name.strip() or 'Reference speaker'
                    st.success(f'Reference analysed · {st.session_state.reference_name}')
        if st.session_state.reference:
            m = st.session_state.reference.metrics
            st.caption(f'✓ Reference ready · {html.escape(st.session_state.reference_name or "Reference")} · '
                       f'{m.duration_s:.0f}s · {m.word_count} words · kept for every retry')
            if st.session_state.get('reference_audio'):
                _play(st.session_state.reference_audio, st.session_state.reference.original_name)
    with right:
        st.markdown('<div class="card"><span class="num">2</span><h3>Record your take</h3>'
                    '<p class="muted">Try a similar passage in your own words, or answer a random question. Analysis starts only when you press the button.</p></div>',
                    unsafe_allow_html=True)
        with st.expander('💬 Need something to say? Get a random question', expanded=True):
            question.render()
        tab_up, tab_mic = st.tabs(['Upload a recording', 'Record here'])
        with tab_up:
            attempt = st.file_uploader('Your recording', type=['wav', 'mp3', 'm4a', 'mp4', 'mov'], key='attempt_upload')
        with tab_mic:
            attempt = st.audio_input('Record your speech') or attempt
        if st.button('Analyze my speech', type='primary', width='stretch', key='analyze_attempt'):
            if not st.session_state.reference:
                st.warning('Add and analyse a reference recording first (step 1 on the left).')
            elif not attempt:
                st.warning('Add or record your take to begin.')
            else:
                p = run_analysis(attempt, 'attempt')
                if p:
                    st.session_state.attempts.append(p)
                    st.session_state.active_attempt = p.recording_id
                    st.session_state.attempt_reference_ids[p.recording_id] = st.session_state.reference.recording_id
                    st.session_state.comparison = compare(st.session_state.reference, p)
                    st.session_state.store.save(p, st.session_state.comparison)
                    st.success('Your lesson is ready.')
    if st.session_state.attempts:
        next_step('See your analysis →', 'Analysis', key='next_practice')
    else:
        st.markdown('<p class="muted" style="font-size:.9rem">🔒 Private by default · audio is analysed on demand '
                    'and kept in this browser session only.</p>', unsafe_allow_html=True)


def _dimension_rows(result) -> str:
    rows = []
    for d in result.dimensions:
        unit = UNITS.get(d.name, '')
        fmt = (lambda v: '—' if v is None else (f'{v:.0f}' if unit == 'WPM' else f'{v:.1f}'))
        if d.similarity is None:
            bar, score = '<div class="bar"></div>', '<span class="muted">n/a</span>'
        else:
            color = TOKENS['success'] if d.similarity >= 70 else (TOKENS['primary'] if d.similarity >= 40 else TOKENS['warning'])
            bar = f'<div class="bar"><i style="width:{d.similarity:.0f}%;background:{color}"></i></div>'
            score = f'{d.similarity:.0f}'
        rows.append(f'<div class="dim"><div><div class="name">{html.escape(d.name)}</div>'
                    f'<div class="vals">You {fmt(d.attempt_value)} · Ref {fmt(d.reference_value)} {unit}</div></div>'
                    f'{bar}<div class="score">{score}</div></div>')
    return '<div class="card">' + ''.join(rows) + '</div>'


def analysis(s: SessionSummary):
    stepper('Analysis', s)
    heading('Step 2 · Your analysis', 'Technique, with the evidence',
            'A transparent comparison of measured delivery patterns. It is not a rating of your voice.')
    attempt = active_attempt()
    ref = st.session_state.references.get(st.session_state.attempt_reference_ids.get(st.session_state.active_attempt),
                                          st.session_state.reference)
    if not ref or not attempt:
        empty_state('🎧', 'Record your take first',
                    'Add a reference and your own recording in Practice. Your comparison and lessons will appear here.',
                    'Go to Practice', 'Practice', key='empty_analysis')
        return
    st.session_state.setdefault('visited', set()).add('Analysis')
    result = compare(ref, attempt)
    a, b, c = st.columns(3)
    a.metric('Delivery similarity', '—' if result.score is None else f'{result.score:.0f}%')
    b.metric('Metric coverage', f'{result.coverage:.0%}')
    c.metric('Words analysed', attempt.metrics.word_count)
    if result.score is None:
        st.info('Not enough measurable evidence for an overall score. See which dimensions are missing below.')
    measured = [d for d in result.dimensions if d.similarity is not None]
    if measured:
        best = max(measured, key=lambda d: d.similarity)
        st.markdown(f'<span class="pill green">Closest match: {html.escape(best.name)}</span>', unsafe_allow_html=True)
    st.caption('Similarity describes measured delivery techniques against this reference. Coverage is the share of '
               'weighted dimensions available in both recordings.')

    st.subheader('Your delivery beside the reference')
    st.markdown(_dimension_rows(result), unsafe_allow_html=True)

    st.subheader('Your lessons')
    if result.recommendations:
        for i, rec in enumerate(result.recommendations, 1):
            when = f' <span class="pill amber">at {rec.start_s:.1f}s</span>' if rec.start_s is not None else ''
            st.markdown(f'<div class="card lesson"><span class="pill blue">Lesson {i} · Try this</span>{when}'
                        f'<h3>{html.escape(rec.title)}</h3>'
                        f'<div class="label">What we measured</div><p>{html.escape(rec.evidence)}</p>'
                        f'<div class="label">Practise</div><p class="muted">{html.escape(rec.exercise)}</p></div>',
                        unsafe_allow_html=True)
    else:
        st.success('No clear delivery gap is supported by the available measurements. Try another take to confirm.')
    with st.expander('Your raw measurements'):
        profile_metrics(attempt)
    next_step('Find the moments in your timeline →', 'Timeline', key='next_analysis')


def timeline(s: SessionSummary):
    stepper('Timeline', s)
    heading('Step 3 · Speech timeline', 'Hear the moments that matter',
            'Play your take, read your transcript and work through the cues step by step.')
    p = active_attempt()
    if not p:
        empty_state('⏱️', 'Your timeline is waiting', 'Analyse a take in Practice to see its transcript and moments here.',
                    'Go to Practice', 'Practice', key='empty_timeline')
        return
    st.session_state.setdefault('visited', set()).add('Timeline')
    audio = st.session_state.get('attempt_audio')
    ref_id = st.session_state.attempt_reference_ids.get(p.recording_id)
    ref = st.session_state.references.get(ref_id)
    ann = annotate(p, ref.metrics.pace_wpm if ref else None)
    st.subheader('Your transcript')
    st.caption('Read it like a script. Symbols mark where your delivery could change.')
    show_p, show_audio, mime, show_ann, cut = p, audio, None, ann, frozenset()
    if coached.choose() == coached.COACHED and p.tokens:  # AI coached read (toggle off = your take)
        read = coached.coached_media(p, ann, ref.metrics.pace_wpm if ref else None, st.session_state.reference_name,
                                     take=audio)
        if read is not None:
            show_p, show_audio, mime, show_ann, cut = read.profile, read.wav, 'audio/wav', coached.retime(ann, read), read.cut_ids
    if not playalong.render(show_p, show_ann, show_audio, mime=mime, cut=cut):  # play-along (legend pinned inside); falls back below
        if audio:
            _play(audio, p.original_name)
        else:
            st.caption('Upload or record a take in Practice to load its playback in this session.')
        transcript.legend()
        transcript.reader(p, ann)
    st.subheader('Step by step')
    transcript.steps(ann)
    st.subheader('Pitch, loudness and pace')
    if p.tokens:
        from plotly.subplots import make_subplots
        import plotly.graph_objects as go
        words = [t for t in p.tokens if t.kind == 'word']
        fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=.12,
                            subplot_titles=('Pitch · Hz', 'Relative loudness · dB', 'Speaking pace · WPM'))
        fig.add_trace(go.Scatter(x=[t.start_s for t in words], y=[t.f0_hz for t in words], name='Pitch',
                                 mode='lines+markers', connectgaps=False, line={'color': SERIES['pitch']}), row=1, col=1)
        fig.add_trace(go.Scatter(x=[t.start_s for t in words], y=[t.rms_rel_db for t in words], name='Relative loudness',
                                 mode='lines+markers', connectgaps=False, line={'color': SERIES['loudness']}), row=2, col=1)
        pace_x, pace_y = [], []
        for center in range(10, int(p.duration_s) + 1, 5):
            count = sum(1 for t in words if center - 10 <= t.start_s < center + 10)
            pace_x.append(center)
            pace_y.append(count * 3.0)
        if words and not pace_x:
            pace_x, pace_y = [p.duration_s / 2], [p.metrics.pace_wpm]
        fig.add_trace(go.Scatter(x=pace_x, y=pace_y, name='20s rolling pace', mode='lines+markers',
                                 line={'color': SERIES['pace']}), row=3, col=1)
        plotly_layout(fig, 520)
        fig.update_xaxes(title_text='Time · seconds', row=3, col=1)
        st.plotly_chart(fig, width='stretch')
    next_step('Try another take →', 'Practice', key='next_timeline', secondary=('Check progress', 'Progress'))


def progress(s: SessionSummary):
    stepper('Progress', s)
    heading('Step 4 · Your progress', 'Small changes add up', 'Every point below comes from an analysed take in this session.')
    attempts = st.session_state.attempts
    if not attempts:
        empty_state('📈', 'No takes yet', 'Each take you analyse adds a point here, compared against the same reference.',
                    'Record your first take', 'Practice', key='empty_progress')
        return
    import pandas as pd
    ref_ids = st.session_state.attempt_reference_ids
    takes = comparable_takes(attempts, ref_ids)
    ref = st.session_state.references.get(ref_ids.get(attempts[-1].recording_id))
    badge = '<span class="pill green">🏅 First take done</span>' if len(attempts) == 1 else \
        f'<span class="pill purple">🔥 {len(attempts)} takes practised</span>'
    ref_label = html.escape(st.session_state.reference_name or 'your reference') if ref else 'your reference'
    st.markdown(f'{badge} <span class="pill blue">vs {ref_label}</span>', unsafe_allow_html=True)
    if len(takes) < len(attempts):
        st.caption(f'Showing {len(takes)} of {len(attempts)} takes: only takes compared with the same reference and '
                   'analysis version are tracked together.')
    if ref and takes:
        ts = trends(takes, ref)
        st.subheader('By category')
        st.caption('Match = how close each part of your delivery is to the reference (0–100). Cues = how often that '
                   'tip was flagged in your transcript, per minute; fewer is better.')
        progress_cards.render(ts)
        progress_cards.focus(focus_next(ts))
    rows = []
    for i, p in takes:
        result = compare(ref, p) if ref else None
        rows.append({'Take': i, 'Similarity': result.score if result else None})
    frame = pd.DataFrame(rows)
    if len(frame) and frame['Similarity'].notna().any():
        import plotly.express as px
        st.subheader('Overall')
        fig = px.line(frame.dropna(subset=['Similarity']), x='Take', y='Similarity', markers=True,
                      title='Delivery similarity · same reference')
        fig.update_traces(line_color=TOKENS['primary'])
        fig.update_xaxes(dtick=1)
        plotly_layout(fig, 320)
        st.plotly_chart(fig, width='stretch')
    with st.expander('All takes (raw measurements)'):
        st.dataframe(pd.DataFrame([{'Take': i, 'File': p.original_name, 'Pace (WPM)': p.metrics.pace_wpm,
                                    'Pauses/min': p.metrics.pauses_per_min,
                                    'Loudness range (dB)': p.metrics.loudness_range_db, 'Fillers/min': p.metrics.fillers_per_min,
                                    'Misspoken/min': p.metrics.misspoken_per_min}
                                   for i, p in enumerate(attempts, 1)]), width='stretch', hide_index=True)
    st.caption('Session data clears when this browser session ends.')
    next_step('Record another take →', 'Practice', key='next_progress')


# ------------------------------------------------------------------ shell
def _page(name: str, view):
    """Wrap a view so each page records its name and renders with the current session summary."""
    def run():
        st.session_state.view = name
        if name == HOME:
            home.render()
        else:
            view(summary())
    run.__name__ = name.lower()
    return st.Page(run, title=name, url_path=name.lower(), default=name == HOME)


init_state()
PAGES = {name: _page(name, view) for name, view in [(HOME, None), ('Practice', practice), ('Analysis', analysis),
                                                     ('Timeline', timeline), ('Progress', progress)]}
register_pages(PAGES)
st.navigation(list(PAGES.values()), position='hidden').run()  # each view gets its own URL, so Back works
sidebar(summary())  # rendered last so it reflects any analysis completed in this run
