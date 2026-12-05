"""Annotated transcript: reader-style lines, a cue legend and step-by-step improvements."""
from __future__ import annotations

import html

import streamlit as st

from pipeline.cues import LEGEND, Annotation
from pipeline.schemas import SpeechProfile

COLORS = {'filler': '#B07800', 'misspoke': '#C2185B', 'add_pause': '#9059FF', 'louder': '#E35F2C',
          'slow': '#0E8F8A', 'held': '#5F6470'}
SENTENCE_KINDS = ('slow',)
WORD_KINDS = ('filler', 'misspoke', 'louder')
MAX_STEPS = 8


def _mmss(s: float) -> str:
    return f'{int(s) // 60}:{int(s) % 60:02d}'


def _sym(kind: str) -> str:
    symbol, label, _ = LEGEND[kind]
    return f'<span class="sym" style="color:{COLORS[kind]}" title="{label}" aria-label="{label}">{symbol}</span>'


MEANING = {'filler': 'um / uh: pause silently instead', 'misspoke': 'repeated, cut off or unclear', 'add_pause': 'breathe between sentences',
           'louder': 'you trailed off at the end', 'slow': 'faster than your reference', 'held': 'a long pause (2 s+)'}


def legend_html(play_along: bool = False, coached: bool = False) -> str:
    items = ''.join(f'<span class="lg">{_sym(k)}<b>{LEGEND[k][1]}</b><span class="lgm">{MEANING[k]}</span></span>'
                    for k in LEGEND)
    if play_along:
        items += ('<span class="lg"><span class="now-swatch">word</span><b>Now speaking</b>'
                  '<span class="lgm">blue = already said</span></span>')
    if coached:
        items += ('<span class="lg"><span class="w cut">um</span><b>Cut</b>'
                  '<span class="lgm">skipped in the coached read</span></span>')
    return f'<div class="legend" role="note" aria-label="Legend: what the symbols mean"><b class="lgt">Legend</b>{items}</div>'


def legend() -> None:
    st.markdown(legend_html(), unsafe_allow_html=True)


def reader(profile: SpeechProfile, ann: Annotation) -> None:
    st.markdown(reader_html(profile, ann), unsafe_allow_html=True)


def reader_html(profile: SpeechProfile, ann: Annotation, cut: frozenset[int] = frozenset()) -> str:
    """Reader markup; each word carries data-s/data-e (seconds) for play-along highlighting."""
    lines, line = [], []
    current_sentence_kinds: set[str] = set()
    for t in profile.tokens:
        if t.kind == 'audio_event':
            line.append(f'<span class="evt">{html.escape(t.text)}</span>')
            continue
        if t.word_id in ann.sentence_starts:
            if line:
                lines.append((line, current_sentence_kinds))
            line = [f'<span class="ts">{_mmss(ann.sentence_starts[t.word_id])}</span>']
            current_sentence_kinds = set()
        kinds = ann.word_cues.get(t.word_id, [])
        current_sentence_kinds |= {k for k in kinds if k in SENTENCE_KINDS}
        classes = ' '.join(f'c-{k}' for k in kinds)
        sup = ''.join(_sym(k) for k in kinds if k in WORD_KINDS)
        label = ', '.join(LEGEND[k][1] for k in kinds)
        aria = f' aria-label="{html.escape(t.text)} ({label})"' if label else ''
        if t.word_id in cut:   # in the transcript, not in the coached audio: no timing, never highlighted
            line.append(f'<span class="w cut {classes}" title="Cut from the coached read" '
                        f'aria-label="{html.escape(t.text)} (cut from the coached read)">{html.escape(t.text)}</span>{sup}')
        else:
            line.append(f'<span class="w {classes}" data-s="{t.start_s:.2f}" data-e="{t.end_s:.2f}"{aria}>'
                        f'{html.escape(t.text)}</span>{sup}')
        line.extend(_sym(k) for k in ann.after_cues.get(t.word_id, []))
    if line:
        lines.append((line, current_sentence_kinds))
    body = ''.join(
        f'<div class="line">{"".join(_sym(k) for k in SENTENCE_KINDS if k in kinds)}{" ".join(parts)}</div>'
        for parts, kinds in lines)
    return f'<div class="card reader" role="document" aria-label="Your transcript">{body}</div>'


def _step_html(i: int, step) -> str:
    symbol, label, advice = LEGEND[step.kind]
    return (f'<div class="stepcard"><span class="stepnum">{i}</span>'
            f'<span class="sym big" style="color:{COLORS[step.kind]}">{symbol}</span>'
            f'<div><div><span class="pill blue">{_mmss(step.start_s)}</span> <b>{label}</b> · '
            f'<span class="muted">“{html.escape(step.excerpt)}”</span></div>'
            f'<div>{advice}</div></div></div>')


def steps(ann: Annotation) -> None:
    real = [s for s in ann.steps if s.kind != 'held']
    if not real:
        st.success('No delivery cues were flagged in this take. Try a longer passage or compare another take.')
        return
    st.markdown(''.join(_step_html(i, s) for i, s in enumerate(real[:MAX_STEPS], 1)), unsafe_allow_html=True)
    if len(real) > MAX_STEPS:
        with st.expander(f'{len(real) - MAX_STEPS} more'):
            st.markdown(''.join(_step_html(i, s) for i, s in enumerate(real[MAX_STEPS:], MAX_STEPS + 1)),
                        unsafe_allow_html=True)
