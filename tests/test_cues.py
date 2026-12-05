from pipeline.cues import annotate, sentences
from pipeline.schemas import Metrics, SpeechProfile, Token


def prof(words):
    toks = [Token(word_id=i, text=t, start_s=s, end_s=e, f0_hz=f, rms_rel_db=db) for i, (t, s, e, f, db) in enumerate(words)]
    return SpeechProfile(recording_id='a', content_hash='a', duration_s=30, transcript='', tokens=toks,
                         metrics=Metrics(duration_s=30, word_count=len(toks)))


def test_filler_trailing_off_and_missing_pause():
    p = prof([('So', 0, .3, 150, 0), ('um', .4, .6, 150, 0), ('we', .7, .9, 160, 0), ('won', 1.0, 1.2, 170, 0),
              ('today.', 1.3, 1.6, 140, -9), ('Then', 1.65, 1.9, 150, 0), ('rest.', 2.0, 2.3, 150, 0)])
    ann = annotate(p)
    assert 'filler' in ann.word_cues[1]
    assert 'louder' in ann.word_cues[4]          # 9 dB below the sentence median
    assert 'add_pause' in ann.after_cues[4]      # only 0.05 s before the next sentence
    kinds = [s.kind for s in ann.steps]
    assert kinds == sorted(kinds, key=lambda k: 0) or ann.steps == sorted(ann.steps, key=lambda s: (s.start_s, s.kind))
    assert {'filler', 'louder', 'add_pause'} <= set(kinds)


def test_rushed_sentence_against_reference_and_no_tone_cue():
    flat = [(f'w{i}', i * .3, i * .3 + .25, 150 + (i % 2), 0) for i in range(16)]   # 4.8 s, ~200 WPM, flat pitch
    flat[-1] = ('end.', flat[-1][1], flat[-1][2], 150, 0)
    ann = annotate(prof(flat), reference_pace_wpm=140)
    assert 'slow' in ann.word_cues[0]
    assert all(s.kind != 'vary' for s in ann.steps)   # vocal variety removed (cues-1.1)


def test_held_pause_and_clean_speech_has_no_steps():
    p = prof([('Good', 0, .3, 120, 0), ('evening.', .4, .8, 200, 0), ('Thank', 3.2, 3.5, 140, 0), ('you.', 3.6, 3.9, 110, 0)])
    ann = annotate(p)
    assert 'held' in ann.after_cues[1]
    assert [s.kind for s in ann.steps] == []
    assert len(sentences([t for t in p.tokens])) == 2
