import pytest
from pipeline.schemas import Token
from pipeline.metrics import calculate_metrics
from pipeline.compare import score_dimension

def test_filler_pause_metrics_use_spoken_timing():
    tokens=[Token(word_id=0,text='Hello',start_s=0,end_s=.4),Token(word_id=1,text='um',start_s=.6,end_s=.8),Token(word_id=2,text='there.',start_s=1.5,end_s=2)]
    m,findings=calculate_metrics(tokens,3)
    assert m.word_count==3 and m.fillers==1 and m.pause_count==1
    assert round(m.median_pause_s,1)==.7
    assert len([f for f in findings if f.type=='filler'])==1

def test_score_is_deterministic_and_cleaner_fillers_not_penalized():
    assert score_dimension('Clarity',2,1,3)==100
    assert score_dimension('Speaking pace',100,100,35)==100
    assert score_dimension('Speaking pace',100,135,35)<100


def test_pause_similarity_uses_rate_and_duration_when_available():
    from pipeline.schemas import Metrics, SpeechProfile
    from pipeline.compare import compare
    def profile(recording_id, pauses):
        return SpeechProfile(recording_id=recording_id,content_hash=recording_id,duration_s=60,transcript='one two three four five',tokens=[],
            metrics=Metrics(pace_wpm=100,fillers_per_min=0,pauses_per_min=pauses,median_pause_s=1.0,pitch_range_semitones=4,loudness_range_db=5,duration_s=60,word_count=5))
    result=compare(profile('ref',2),profile('take',2))
    pause=next(d for d in result.dimensions if d.name=='Pause pattern')
    assert pause.similarity==100 and result.score is not None


def test_low_metric_coverage_suppresses_composite_score():
    from pipeline.schemas import Metrics, SpeechProfile
    from pipeline.compare import compare
    def profile(recording_id):
        return SpeechProfile(recording_id=recording_id,content_hash=recording_id,duration_s=60,transcript='',tokens=[],
            metrics=Metrics(pace_wpm=100,duration_s=60,word_count=5))
    result=compare(profile('ref'),profile('take'))
    assert result.coverage==pytest.approx(.30) and result.score is None  # pace only (score-1.1 weight)


def test_misspoken_repeats_false_starts_and_unclear_words():
    from pipeline.metrics import calculate_metrics, misspoken
    from pipeline.schemas import Token
    w = lambda i, text, s, e, c=None: Token(word_id=i, text=text, start_s=s, end_s=e, confidence=c)
    toks = [w(0, "they're,", 0, .2), w(1, "they're", .4, .6),          # quick repeat: stumble
            w(2, 'Hope,', 1, 1.3), w(3, 'hope', 2.3, 2.6),             # slow repeat: rhetorical, not flagged
            w(4, 'rec-', 3, 3.2), w(5, 'reclaim', 3.3, 3.7),           # false start
            w(6, 'darkness', 4, 4.5, -1.2), w(7, 'um', 5, 5.2, -2.0)]  # unclear; fillers never double-counted
    assert [(t.word_id, k) for t, k in misspoken(toks)] == [(0, 'repeat'), (4, 'false_start'), (6, 'unclear')]
    m, findings = calculate_metrics(toks, 60)
    assert m.misspoken == 3 and m.misspoken_per_min == 3 and m.fillers == 1
    assert sum(f.type == 'misspoken' for f in findings) == 3


def test_clarity_counts_fillers_and_misspoken_one_sided():
    from pipeline.compare import clarity_rate, compare
    from pipeline.schemas import Metrics, SpeechProfile
    def prof(rid, fillers, slips):
        return SpeechProfile(recording_id=rid, content_hash=rid, duration_s=60, transcript='', tokens=[],
                             metrics=Metrics(pace_wpm=140, fillers_per_min=fillers, misspoken_per_min=slips, pauses_per_min=8,
                                             median_pause_s=.6, loudness_range_db=12, duration_s=60, word_count=140))
    assert clarity_rate(prof('a', 1, 2).metrics) == 3
    ref = prof('ref', 0.5, 0)
    clean, slippy = compare(ref, prof('a', 0.5, 0)), compare(ref, prof('b', 0.5, 4))
    dim = lambda c: next(d for d in c.dimensions if d.name == 'Clarity').similarity
    assert dim(clean) == 100 and dim(slippy) < 50
    assert any('first time' in r.title for r in slippy.recommendations)


def test_volume_scores_a_typical_take_above_zero_against_a_dynamic_reference():
    """Regression: with a 4 dB tolerance every normal take scored ~0/100 on Volume."""
    from pipeline.compare import score_dimension
    from pipeline.config import DIMENSIONS
    tol = DIMENSIONS['Loudness dynamics'][1]
    assert score_dimension('Loudness dynamics', 14.7, 8.7, tol) > 50   # 6 dB gap
    assert score_dimension('Loudness dynamics', 14.7, 4.7, tol) < 25   # 10 dB gap still clearly low


def test_clarity_drops_for_a_few_extra_fillers_and_quoted_fillers_count():
    """Regression: a 3/min tolerance scored ~every take 100/100 on Clarity; '"Uh,' was missed."""
    from pipeline.compare import score_dimension
    from pipeline.config import DIMENSIONS
    from pipeline.metrics import calculate_metrics
    from pipeline.schemas import Token
    tol = DIMENSIONS['Clarity'][1]
    assert score_dimension('Clarity', 0.8, 2.0, tol) < 60 and score_dimension('Clarity', 0.8, 0.5, tol) == 100
    toks = [Token(word_id=i, text=t, start_s=i, end_s=i + .3) for i, t in enumerate(['"Uh,', 'well', 'um…', 'yes.'])]
    assert calculate_metrics(toks, 60)[0].fillers == 2
