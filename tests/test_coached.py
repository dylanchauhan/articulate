import io

import numpy as np
import pytest
import soundfile as sf

from pipeline.coached import AlignmentError, assemble, plan, word_times
from pipeline.config import COACH
from pipeline.cues import annotate
from tests.test_cues import prof

SR = COACH.sample_rate


def _take():
    # "So um we won today." then no gap before "Then rest." -> add_pause cue after "today."
    return prof([('So', 0, .3, 150, 0), ('um', .4, .6, 150, 0), ('we', .7, .9, 160, 0), ('won', 1.0, 1.2, 170, 0),
                 ('today.', 1.3, 1.6, 140, -9), ('Then', 1.65, 1.9, 150, 0), ('rest.', 2.0, 2.3, 150, 0)])


def _fake_tts(text, dt=.05):
    n = len(text)
    align = {'characters': list(text), 'character_start_times_seconds': [i * dt for i in range(n)],
             'character_end_times_seconds': [(i + 1) * dt for i in range(n)]}
    return np.ones(int(n * dt * SR), dtype='<i2').tobytes(), align


def test_plan_drops_fillers_paces_like_reference_and_adds_pauses():
    p = _take()
    s = plan(p, annotate(p), reference_pace_wpm=140)
    assert s.text == 'So we won today. Then rest.'
    assert 1 not in [w for w, _, _ in s.words]                  # "um" removed
    assert s.pauses_s[4] == COACH.added_pause_s                 # cue fired after "today."
    assert s.speed == pytest.approx(140 / COACH.voice_base_wpm, abs=.01)
    assert plan(p, annotate(p), 400).speed == COACH.max_speed   # clamped to the service range


def test_mismatched_alignment_is_rejected_not_guessed():
    p = _take()
    s = plan(p, annotate(p), None)
    _, align = _fake_tts(s.text)
    align['characters'] = align['characters'][:-1]
    with pytest.raises(AlignmentError):
        word_times(s, align)


def test_assemble_inserts_pause_and_shifts_later_words():
    p = _take()
    s = plan(p, annotate(p), None)
    pcm, align = _fake_tts(s.text)
    read = assemble(s, pcm, align, p, SR)
    times = {t.word_id: (t.start_s, t.end_s) for t in read.profile.tokens if t.word_id not in read.cut_ids}
    assert set(times) == {0, 2, 3, 4, 5, 6}                     # every spoken word timed
    assert read.cut_ids == {1}                                  # "um" cut from the audio…
    assert [t.text for t in read.profile.tokens] == ['So', 'um', 'we', 'won', 'today.', 'Then', 'rest.']  # …but kept in text
    raw = word_times(s, align)
    assert times[4] == pytest.approx(raw[4])                    # before the pause: unchanged
    assert times[5][0] == pytest.approx(raw[5][0] + COACH.added_pause_s)
    audio, sr = sf.read(io.BytesIO(read.wav))
    assert sr == SR and len(audio) / sr == pytest.approx(len(pcm) / 2 / SR + COACH.added_pause_s, abs=.01)
    assert read.profile.duration_s == pytest.approx(len(audio) / sr)


def test_retime_moves_sentence_starts_to_coached_timeline():
    from ui.coached import retime
    p = _take()
    ann = annotate(p)
    s = plan(p, ann, None)
    pcm, align = _fake_tts(s.text)
    read = assemble(s, pcm, align, p, SR)
    times = {t.word_id: t.start_s for t in read.profile.tokens}
    new = retime(ann, read)
    assert new.sentence_starts == {0: times[0], 5: times[5]} and new.word_cues == ann.word_cues


def test_cut_filler_is_crossed_out_and_never_highlighted():
    from ui.transcript import reader_html
    p = _take()
    ann = annotate(p)
    s = plan(p, ann, None)
    pcm, align = _fake_tts(s.text)
    read = assemble(s, pcm, align, p, SR)
    html = reader_html(read.profile, ann, read.cut_ids)
    um = html[html.index('>um<') - 200:html.index('>um<')]
    assert 'w cut' in um and 'data-s' not in um.split('<span')[-1]
    assert html.count('data-s=') == 6


def test_coached_read_cuts_stumbles_but_keeps_them_in_text():
    p = prof([("They're,", 0, .2, 150, 0), ("they're", .4, .6, 150, 0), ('great.', .7, 1.0, 150, 0)])
    ann = annotate(p)
    assert 'misspoke' in ann.word_cues[0]
    s = plan(p, ann, None)
    assert s.text == "they're great."
    read = assemble(s, *_fake_tts(s.text), p, SR)
    assert read.cut_ids == {0} and len(read.profile.tokens) == 3
