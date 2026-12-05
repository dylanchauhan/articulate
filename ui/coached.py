"""Timeline playback toggle: an AI coached read of the user's words, or their own take.

Isolated so it can be rolled back with one revert. The coached read is in the user's own
voice (a temporary ElevenLabs clone of their take, made only after they confirm it is their
voice, and deleted right after) or a stock voice. Never a clone of the reference speaker.
"""
from __future__ import annotations

import hashlib
import html
import os

import streamlit as st

from pipeline.coached import COACH_VERSION, AlignmentError, CoachedRead, assemble, plan
from pipeline.config import COACH
from pipeline.cues import Annotation
from pipeline.schemas import SpeechProfile
from pipeline.ingest import ingest
from pipeline.tts import TTSError, clone_voice, delete_voice, synthesize

COACHED, YOURS = 'Coached read', 'Your take'
OWN, STOCK = 'My voice', 'Stock voice'


def _sample_wav(take: bytes, name: str) -> bytes:
    media = ingest(take, name)
    try:
        with open(media.wav_path, 'rb') as f:
            return f.read()
    finally:
        os.unlink(media.wav_path)


def _get(profile: SpeechProfile, ann: Annotation, ref_pace: float | None, take: bytes | None) -> CoachedRead:
    script = plan(profile, ann, ref_pace)
    voice = 'own:' + hashlib.sha256(take).hexdigest() if take else 'stock:' + COACH.voice_id
    key = hashlib.sha256('|'.join([COACH_VERSION, voice, COACH.model_id, str(script.speed),
                                   repr(sorted(script.pauses_s.items())), script.text]).encode()).hexdigest()
    cache = st.session_state.setdefault('coached_reads', {})   # session only; never written to disk
    if key not in cache:
        if take:
            with st.spinner('Copying your voice and generating your coached read…'):
                voice_id = clone_voice(_sample_wav(take, profile.original_name or 'take.wav'), voice[4:16])
                try:
                    pcm, alignment = synthesize(script.text, script.speed, voice_id=voice_id)
                finally:
                    delete_voice(voice_id)   # the copy of the user's voice never outlives this read
        else:
            with st.spinner('Generating the coached read…'):
                pcm, alignment = synthesize(script.text, script.speed)
        cache[key] = assemble(script, pcm, alignment, profile, COACH.sample_rate)
    return cache[key]


def choose() -> str:
    a, b = st.columns(2)
    with a:
        mode = st.segmented_control('Playback', [COACHED, YOURS], default=COACHED, key='playback_mode',
                                    help='Coached read: your words in an AI voice, without fillers or stumbles, paced like your '
                                         'reference. Turn it off to hear your own recording.')
    if (mode or COACHED) == COACHED:
        with b:
            st.segmented_control('Voice', [OWN, STOCK], default=OWN, key='coach_voice',
                                 help='My voice: a temporary AI copy of the voice in your take, deleted right after. '
                                      'Stock voice: a generic AI voice.')
    return mode or COACHED


def _consented() -> bool:
    return st.checkbox('This take is my own voice, and I agree to a temporary AI copy of it being made to read my '
                       'words back (deleted straight after).', key='voice_consent')


def coached_media(profile: SpeechProfile, ann: Annotation, ref_pace: float | None,
                  ref_name: str | None, take: bytes | None = None) -> CoachedRead | None:
    """The coached read, or None with an explanation shown (caller falls back to the user's take)."""
    own = st.session_state.get('coach_voice', OWN) != STOCK
    if own and not take:
        st.info('Your take\'s audio is not loaded in this session, so your own voice cannot be used. '
                'Choose Stock voice, or analyse the take again in Practice.')
        return None
    if own and not _consented():
        st.caption('Tick the box to hear the coached read in your own voice. Playing your take until then.')
        return None
    try:
        read = _get(profile, ann, ref_pace, take if own else None)
    except (TTSError, AlignmentError, ValueError) as exc:
        st.warning(f'Coached read unavailable: {exc} Playing your take instead.')
        return None
    who = html.escape(ref_name) if ref_name else 'your reference'
    voice = 'an AI copy of your voice' if own else 'a stock AI voice'
    st.markdown(f'<span class="pill purple">AI voice</span> <span class="muted">Your words read by {voice}, '
                f'paced like {who}: fillers and stumbles cut (crossed out below), with a beat after each sentence.</span>',
                unsafe_allow_html=True)
    return read


def retime(ann: Annotation, read: CoachedRead) -> Annotation:
    """Same cues, with sentence timestamps moved to the coached read's timeline."""
    from dataclasses import replace
    toks = sorted((t for t in read.profile.tokens if t.word_id not in read.cut_ids), key=lambda t: t.word_id)
    starts = {}
    for wid in ann.sentence_starts:
        first = next((t for t in toks if t.word_id >= wid), None)
        if first is not None:
            starts[wid] = first.start_s
    return replace(ann, sentence_starts=starts)
