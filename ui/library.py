"""Speaker-library picker: profile cards with a monogram avatar and a measured 'voice shape'."""
from __future__ import annotations

import html

import streamlit as st

from pipeline.config import SETTINGS
from pipeline.library import LibraryItem, load_library, to_speech_profile
from ui.theme import SERIES, TOKENS, plotly_layout


def avatar(initials: str, accent: str, size: int = 72) -> str:
    """Decorative monogram with a waveform ring. Uses no likeness or photo."""
    bars = ''.join(
        f'<rect x="{6 + i * 7.4:.1f}" y="{size - 16 - h}" width="4" height="{h}" rx="2" fill="#fff" opacity=".55"/>'
        for i, h in enumerate([6, 11, 16, 9, 13, 7, 12, 5]))
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 {size} {size}" aria-hidden="true">'
            f'<defs><linearGradient id="g{initials}" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="{accent}"/><stop offset="1" stop-color="{TOKENS["highlight"]}"/></linearGradient></defs>'
            f'<rect width="{size}" height="{size}" rx="{size // 4}" fill="url(#g{initials})"/>{bars}'
            f'<text x="50%" y="46%" text-anchor="middle" dominant-baseline="middle" font-family="Nunito" font-weight="900" '
            f'font-size="{size // 2.6:.0f}" fill="#fff">{html.escape(initials)}</text></svg>')


def voice_shape(item: LibraryItem):
    """Plotly figure of the measured loudness contour across the speech, or None."""
    c = item.built.contour if item.built else None
    if not c or not any(v is not None for v in c.loudness_db):
        return None
    import plotly.graph_objects as go
    fig = go.Figure(go.Scatter(x=[t / 60 for t in c.time_s], y=c.loudness_db, mode='lines', connectgaps=False,
                               line={'color': SERIES['loudness'], 'width': 2.5}, fill='tozeroy',
                               fillcolor='rgba(24,101,242,.10)', hovertemplate='%{x:.1f} min · %{y:+.1f} dB<extra></extra>'))
    plotly_layout(fig, 150)
    fig.update_layout(margin=dict(l=4, r=4, t=6, b=4))
    fig.update_xaxes(title=None, ticksuffix=' min', showgrid=False)
    fig.update_yaxes(title=None, ticksuffix=' dB', zeroline=True, zerolinecolor=TOKENS['line'])
    return fig


def _stats(item: LibraryItem) -> str:
    m = item.built.metrics
    fmt = lambda v, f: '—' if v is None else f.format(v)  # noqa: E731
    tiles = [('Pace', fmt(m.pace_wpm, '{:.0f}'), 'WPM'), ('Pauses', fmt(m.pauses_per_min, '{:.1f}'), '/min'),
             ('Volume range', fmt(m.loudness_range_db, '{:.1f}'), 'dB'), ('Fillers', fmt(m.fillers_per_min, '{:.1f}'), '/min')]
    return '<div class="stats">' + ''.join(
        f'<div><b>{v}</b><span>{u}</span><small>{k}</small></div>' for k, v, u in tiles) + '</div>'


def _select(item: LibraryItem) -> None:
    p = to_speech_profile(item)
    st.session_state.reference = p
    st.session_state.references[p.recording_id] = p
    st.session_state.active_reference_id = p.recording_id
    st.session_state.reference_name = item.entry.display_name
    st.session_state.reference_audio = None  # library profiles carry no audio


def picker() -> None:
    items = load_library()
    if not items:
        st.info('The speaker library is empty. Upload your own reference instead.')
        return
    selected = st.session_state.reference.recording_id if st.session_state.reference else None
    for item in items:
        e = item.entry
        built = item.built
        stale = built is not None and built.analysis_version != SETTINGS.analysis_version
        if built is None:
            badge = '<span class="pill amber">Not analysed yet</span>'
        elif stale:
            badge = '<span class="pill amber">Needs re-analysis</span>'
        else:
            badge = f'<span class="pill green">{built.total_duration_s / 60:.1f} min measured</span>'
        with st.container(border=True):
            a, b = st.columns([1, 4], vertical_alignment='center')
            a.markdown(avatar(e.initials, e.accent), unsafe_allow_html=True)
            b.markdown(f'<h3 style="margin:0">{html.escape(e.display_name)}</h3>'
                       f'<div class="muted">{html.escape(e.context)}</div>{badge}', unsafe_allow_html=True)
            if built and not stale:
                st.markdown(_stats(item), unsafe_allow_html=True)
                fig = voice_shape(item)
                if fig is not None:
                    st.caption('Energy shape · relative loudness across the speech')
                    st.plotly_chart(fig, width='stretch', config={'displayModeBar': False}, key=f'shape_{e.id}')
                is_sel = selected == f'library:{e.id}'
                st.button('✓ Selected as your reference' if is_sel else f'Use {e.display_name} as my reference',
                          type='secondary' if is_sel else 'primary', width='stretch', key=f'use_{e.id}',
                          disabled=is_sel, on_click=_select, args=(item,))
            else:
                st.caption('This profile needs to be measured before it can be used: add an ElevenLabs key to `.env`, '
                           f'then run `python scripts/build_profile.py <audio> --id {e.id}`.')
            st.caption(f'{html.escape(e.source)} {html.escape(e.note)}')
            if e.source_url:
                st.link_button('Watch the source recording', str(e.source_url))
