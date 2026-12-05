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
    assert score_dimension('Filler control',2,1,3)==100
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
