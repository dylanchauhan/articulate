"""Timeline playback toggle: an AI coached read of the user's words, or their own take.

Isolated so it can be rolled back with one revert. The coached read uses a stock
ElevenLabs voice, never a clone of the reference speaker, and is labelled as AI.
"""
from __future__ import annotations

import hashlib
import html

import streamlit as st

from pipeline.coached import COACH_VERSION, AlignmentError, CoachedRead, assemble, plan
from pipeline.config import COACH
from pipeline.cues import Annotation
from pipeline.schemas import SpeechProfile
from pipeline.tts import TTSError, synthesize

COACHED, YOURS = 'Coached read', 'Your take'


def _get(profile: SpeechProfile, ann: Annotation, ref_pace: float | None) -> CoachedRead:
    script = plan(profile, ann, ref_pace)
    key = hashlib.sha256('|'.join([COACH_VERSION, COACH.voice_id, COACH.model_id, str(script.speed),
                                   repr(sorted(script.pauses_s.items())), script.text]).encode()).hexdigest()
    cache = st.session_state.setdefault('coached_reads', {})   # session only; never written to disk
    if key not in cache:
        with st.spinner('Generating the coached read…'):
            pcm, alignment = synthesize(script.text, script.speed)
            cache[key] = assemble(script, pcm, alignment, profile, COACH.sample_rate)
    return cache[key]


def choose() -> str:
    mode = st.segmented_control('Playback', [COACHED, YOURS], default=COACHED, key='playback_mode',
                                help='Coached read: your words in an AI voice, without fillers, paced like your '
                                     'reference. Turn it off to hear your own recording.')
    return mode or COACHED


def coached_media(profile: SpeechProfile, ann: Annotation, ref_pace: float | None,
                  ref_name: str | None) -> CoachedRead | None:
    """The coached read, or None with an explanation shown (caller falls back to the user's take)."""
    try:
        read = _get(profile, ann, ref_pace)
    except (TTSError, AlignmentError, ValueError) as exc:
        st.warning(f'Coached read unavailable: {exc} Playing your take instead.')
        return None
    who = html.escape(ref_name) if ref_name else 'your reference'
    st.markdown(f'<span class="pill purple">AI voice</span> <span class="muted">Your words read by a stock AI '
                f'voice, not {who}: fillers removed, paced like {who}, with a beat after each sentence.</span>',
                unsafe_allow_html=True)
    return read


def retime(ann: Annotation, read: CoachedRead) -> Annotation:
    """Same cues, with sentence timestamps moved to the coached read's timeline."""
    from dataclasses import replace
    toks = sorted(read.profile.tokens, key=lambda t: t.word_id)
    starts = {}
    for wid in ann.sentence_starts:
        first = next((t for t in toks if t.word_id >= wid), None)
        if first is not None:
            starts[wid] = first.start_s
    return replace(ann, sentence_starts=starts)
