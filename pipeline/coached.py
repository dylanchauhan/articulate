"""Coached read: the user's own words re-voiced by a stock AI voice with the reference's pacing.

Pure planning and assembly live here; the ElevenLabs call is in pipeline/tts.py.
- fillers, repeated words and false starts are dropped from the audio (kept, crossed out, in the transcript)
- speaking speed is set from the reference pace
- a pause is inserted after every sentence (longer where an "add a pause" cue fired)
Word timings come only from the TTS alignment; nothing is estimated.
"""
from __future__ import annotations

import io
from dataclasses import dataclass

import numpy as np

from pipeline.config import COACH
from pipeline.cues import Annotation, _clean, sentences
from pipeline.metrics import FILLERS, misspoken
from pipeline.schemas import SpeechProfile, Token

COACH_VERSION = 'coached-1.2'  # 1.1: own-voice option; fillers kept (crossed out) in the transcript


@dataclass(frozen=True)
class Script:
    text: str
    words: list[tuple[int, int, int]]   # (word_id, char_start, char_end_exclusive) in text
    sentence_ends: list[int]            # word_id of each sentence's last spoken word
    pauses_s: dict[int, float]          # last word_id -> silence to insert after it
    speed: float


@dataclass(frozen=True)
class CoachedRead:
    wav: bytes
    profile: SpeechProfile              # user's words; spoken words carry coached timings
    cut_ids: frozenset[int] = frozenset()  # fillers kept in the transcript but not spoken


class AlignmentError(ValueError):
    pass


def plan(profile: SpeechProfile, ann: Annotation, reference_pace_wpm: float | None) -> Script:
    words = [t for t in profile.tokens if t.kind == 'word']
    parts, spans, ends, pauses = [], [], [], {}
    pos = 0
    stumbles = {w.word_id for w, kind in misspoken(words) if kind in ('repeat', 'false_start')}
    for sent in sentences(words):
        kept = [w for w in sent if _clean(w.text) not in FILLERS and w.word_id not in stumbles]
        if not kept:
            continue
        for w in kept:
            if parts:
                parts.append(' ')
                pos += 1
            spans.append((w.word_id, pos, pos + len(w.text)))
            parts.append(w.text)
            pos += len(w.text)
        last = kept[-1].word_id
        ends.append(last)
        cued = 'add_pause' in ann.after_cues.get(sent[-1].word_id, [])
        pauses[last] = COACH.added_pause_s if cued else COACH.sentence_pause_s
    if pos > COACH.max_chars:
        raise ValueError(f'This take is too long for a coached read ({pos} characters, limit {COACH.max_chars}).')
    speed = COACH.default_speed if not reference_pace_wpm else \
        float(np.clip(reference_pace_wpm / COACH.voice_base_wpm, COACH.min_speed, COACH.max_speed))
    return Script(''.join(parts), spans, ends, pauses, round(speed, 2))


def word_times(script: Script, alignment: dict) -> dict[int, tuple[float, float]]:
    chars = alignment.get('characters') or []
    starts = alignment.get('character_start_times_seconds') or []
    ends = alignment.get('character_end_times_seconds') or []
    if ''.join(chars) != script.text or not (len(chars) == len(starts) == len(ends)):
        raise AlignmentError('The voice service returned timings that do not match the script.')
    return {wid: (float(starts[a]), float(ends[b - 1])) for wid, a, b in script.words}


def assemble(script: Script, pcm16: bytes, alignment: dict, profile: SpeechProfile, sample_rate: int) -> CoachedRead:
    """Insert the planned pauses into the TTS audio and shift word timings to match."""
    import soundfile as sf
    audio = np.frombuffer(pcm16, dtype='<i2')
    times = word_times(script, alignment)
    order = [wid for wid, _, _ in script.words]
    chunks, shift, cursor, shifted = [], 0.0, 0, {}
    for i, wid in enumerate(order):
        s, e = times[wid]
        shifted[wid] = (s + shift, e + shift)
        if wid in script.pauses_s and i + 1 < len(order):
            cut = int(round((e + times[order[i + 1]][0]) / 2 * sample_rate))
            cut = max(cursor, min(cut, len(audio)))
            chunks += [audio[cursor:cut], np.zeros(int(script.pauses_s[wid] * sample_rate), dtype='<i2')]
            cursor, shift = cut, shift + script.pauses_s[wid]
    chunks.append(audio[cursor:])
    out = np.concatenate(chunks) if chunks else audio
    buf = io.BytesIO()
    sf.write(buf, out, sample_rate, format='WAV', subtype='PCM_16')
    tokens, cut = [], set()
    for t in profile.tokens:
        if t.kind != 'word':
            continue
        if t.word_id in shifted:
            tokens.append(Token(word_id=t.word_id, text=t.text, start_s=shifted[t.word_id][0], end_s=shifted[t.word_id][1]))
        else:   # filler: shown crossed out, never highlighted
            tokens.append(Token(word_id=t.word_id, text=t.text, start_s=0.0, end_s=0.0))
            cut.add(t.word_id)
    coached = profile.model_copy(update={'tokens': tokens, 'original_name': 'coached-read.wav',
                                         'duration_s': len(out) / sample_rate})
    return CoachedRead(buf.getvalue(), coached, frozenset(cut))
