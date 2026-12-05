"""Versioned weighted similarity with missing-data coverage."""
import math
from pipeline.config import DIMENSIONS, SETTINGS
from pipeline.schemas import SpeechProfile, Comparison, Dimension, Recommendation

def score_dimension(name: str, ref: float, attempt: float, tolerance: float) -> float:
    distance=max(0.0,attempt-ref) if name=='Filler control' else abs(attempt-ref)
    return 100*math.exp(-((distance/tolerance)**2))

def compare(reference: SpeechProfile, attempt: SpeechProfile) -> Comparison:
    r,u=reference.metrics,attempt.metrics
    pairs=[('Speaking pace',r.pace_wpm,u.pace_wpm),('Pause pattern',r.pauses_per_min,u.pauses_per_min),('Vocal variety',r.pitch_range_semitones,u.pitch_range_semitones),('Loudness dynamics',r.loudness_range_db,u.loudness_range_db),('Filler control',r.fillers_per_min,u.fillers_per_min)]
    dims=[]; weighted=weight_sum=coverage=0.0
    for name,rv,uv in pairs:
        weight,tol=DIMENSIONS[name]
        if name == 'Pause pattern':
            parts=[]
            if rv is not None and uv is not None: parts.append(score_dimension(name,rv,uv,tol))
            if r.median_pause_s is not None and u.median_pause_s is not None: parts.append(score_dimension(name,r.median_pause_s,u.median_pause_s,.6))
            sim=sum(parts)/len(parts) if parts else None
        else:
            sim=score_dimension(name,rv,uv,tol) if rv is not None and uv is not None else None
        dims.append(Dimension(name=name,reference_value=rv,attempt_value=uv,similarity=sim,weight=weight/100))
        if sim is not None: weighted+=sim*weight;weight_sum+=weight;coverage+=weight/100
    score=weighted/weight_sum if weight_sum and coverage>=SETTINGS.min_score_coverage and min(r.word_count,u.word_count)>=5 else None
    recs=[]
    if u.fillers_per_min is not None and r.fillers_per_min is not None and u.fillers_per_min>r.fillers_per_min+.2:
        f=next((x for x in attempt.findings if x.type=='filler'),None)
        recs.append(Recommendation(title='Trade fillers for a quiet beat',evidence=f'{u.fillers_per_min:.1f} fillers/min vs {r.fillers_per_min:.1f} in the reference.',exercise='Read the marked sentence again; pause briefly where you would usually say “um”.',start_s=f.start_s if f else None))
    if u.pace_wpm is not None and r.pace_wpm is not None and u.pace_wpm>r.pace_wpm+35:
        recs.append(Recommendation(title='Give key phrases more room',evidence=f'{u.pace_wpm:.0f} WPM vs {r.pace_wpm:.0f} WPM in the reference.',exercise='Repeat the marked section at a measured pace, keeping a full breath between ideas.',start_s=attempt.tokens[0].start_s if attempt.tokens else None))
    if u.pitch_range_semitones is not None and r.pitch_range_semitones is not None and u.pitch_range_semitones+3<r.pitch_range_semitones:
        recs.append(Recommendation(title='Add contrast to one phrase',evidence=f'{u.pitch_range_semitones:.1f} semitones vs {r.pitch_range_semitones:.1f} in the reference.',exercise='Choose one important phrase and gently lift or lower your pitch on its key word.'))
    return Comparison(reference_id=reference.recording_id,attempt_id=attempt.recording_id,score=score,coverage=coverage,dimensions=dims,recommendations=recs[:3])
