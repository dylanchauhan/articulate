"""Word-level delivery cues for the annotated transcript (pure, deterministic).

Every cue is derived from measured token timings and relative loudness, using the
provisional thresholds in ARCHITECTURE.md §03. Cues are suggestions, not verdicts.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from pipeline.metrics import FILLERS, misspoken
from pipeline.schemas import SpeechProfile, Token

CUES_VERSION = 'cues-1.2'  # 1.1: monotone ('vary') cue removed; 1.2: misspoken cue
SENTENCE_GAP_S = 1.5        # split sentences at long gaps as well as punctuation
ADD_PAUSE_MAX_GAP_S = 0.25  # sentence end followed by less than this → suggest a pause
LONG_PAUSE_S = 2.0
TRAIL_DB = 6.0              # last word this far below the rest of the sentence → trailing off
FAST_RATIO = 1.25           # sentence pace above reference (or own median) × this → slow down

# kind -> (symbol, label, advice)
LEGEND = {
    'filler': ('✕', 'Filler word', 'Drop the filler. Take a silent breath instead.'),
    'misspoke': ('↺', 'Misspoken', 'You stumbled here. Slow down and say it once, cleanly.'),
    'add_pause': ('‖', 'Add a pause', 'Pause for a beat after this sentence before moving on.'),
    'louder': ('▲', 'Finish strong', 'Keep your volume up through the last word.'),
    'slow': ('»', 'Slow down', 'This sentence was rushed. Give the words more room.'),
    'held': ('⋯', 'Held pause', 'A long pause. Fine for emphasis, but check that it was intentional.'),
}


@dataclass(frozen=True)
class Step:
    kind: str
    start_s: float
    first_word_id: int
    last_word_id: int
    excerpt: str


@dataclass
class Annotation:
    word_cues: dict[int, list[str]] = field(default_factory=dict)   # word_id -> kinds on that word
    after_cues: dict[int, list[str]] = field(default_factory=dict)  # word_id -> markers after that word
    sentence_starts: dict[int, float] = field(default_factory=dict)  # first word_id -> start time
    steps: list[Step] = field(default_factory=list)


def _clean(text: str) -> str:
    return text.lower().strip('.,!?;:"\'-—–… ')


def sentences(words: list[Token]) -> list[list[Token]]:
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        if nxt is None or w.text.rstrip('"\'').endswith(('.', '?', '!')) or nxt.start_s - w.end_s >= SENTENCE_GAP_S:
            out.append(cur)
            cur = []
    return out


def _excerpt(ws: list[Token], n: int = 6) -> str:
    text = ' '.join(w.text for w in ws[:n])
    return text + (' …' if len(ws) > n else '')


def annotate(profile: SpeechProfile, reference_pace_wpm: float | None = None) -> Annotation:
    words = [t for t in profile.tokens if t.kind == 'word']
    ann = Annotation()
    if not words:
        return ann

    def add(target: dict, wid: int, kind: str):
        target.setdefault(wid, [])
        if kind not in target[wid]:
            target[wid].append(kind)

    sents = sentences(words)
    paces = []
    for s in sents:
        dur = s[-1].end_s - s[0].start_s
        paces.append(len(s) / dur * 60 if dur > 1.0 and len(s) >= 4 else None)
    own = [p for p in paces if p is not None]
    base = reference_pace_wpm or (float(np.median(own)) if own else None)

    for si, s in enumerate(sents):
        ann.sentence_starts[s[0].word_id] = s[0].start_s
        # rushed sentence
        if base and paces[si] is not None and paces[si] > base * FAST_RATIO:
            for w in s:
                add(ann.word_cues, w.word_id, 'slow')
            ann.steps.append(Step('slow', s[0].start_s, s[0].word_id, s[-1].word_id, _excerpt(s)))
        # trailing off at the end of the sentence
        levels = [w.rms_rel_db for w in s]
        if len(s) >= 4 and levels[-1] is not None:
            earlier = [v for v in levels[:-1] if v is not None]
            if len(earlier) >= 3 and float(np.median(earlier)) - levels[-1] > TRAIL_DB:
                add(ann.word_cues, s[-1].word_id, 'louder')
                ann.steps.append(Step('louder', s[-1].start_s, s[-1].word_id, s[-1].word_id, s[-1].text))
        # no breath between sentences
        nxt = sents[si + 1][0] if si + 1 < len(sents) else None
        if nxt is not None and s[-1].text.rstrip('"\'').endswith(('.', '?', '!')) and nxt.start_s - s[-1].end_s < ADD_PAUSE_MAX_GAP_S:
            add(ann.after_cues, s[-1].word_id, 'add_pause')
            ann.steps.append(Step('add_pause', s[-1].end_s, s[-1].word_id, nxt.word_id, f'{s[-1].text} → {nxt.text}'))

    for prev, cur in zip(words, words[1:]):
        if cur.start_s - prev.end_s >= LONG_PAUSE_S:
            add(ann.after_cues, prev.word_id, 'held')
    for w in words:
        if _clean(w.text) in FILLERS:
            add(ann.word_cues, w.word_id, 'filler')
            ann.steps.append(Step('filler', w.start_s, w.word_id, w.word_id, w.text))

    for w, _kind in misspoken(words):
        add(ann.word_cues, w.word_id, 'misspoke')
        ann.steps.append(Step('misspoke', w.start_s, w.word_id, w.word_id, w.text))

    ann.steps.sort(key=lambda s: (s.start_s, s.kind))
    return ann
