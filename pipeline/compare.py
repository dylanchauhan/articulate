"""Versioned weighted similarity with missing-data coverage."""
import math
from pipeline.config import DIMENSIONS, SETTINGS
from pipeline.schemas import SpeechProfile, Comparison, Dimension, Recommendation

def score_dimension(name: str, ref: float, attempt: float, tolerance: float) -> float:
    distance=max(0.0,attempt-ref) if name=='Clarity' else abs(attempt-ref)
    return 100*math.exp(-((distance/tolerance)**2))

def clarity_rate(m) -> float | None:
    """Fillers plus misspoken words per minute (None if fillers are unmeasured)."""
    return None if m.fillers_per_min is None else m.fillers_per_min + (m.misspoken_per_min or 0.0)

def compare(reference: SpeechProfile, attempt: SpeechProfile) -> Comparison:
    r,u=reference.metrics,attempt.metrics
    pairs=[('Speaking pace',r.pace_wpm,u.pace_wpm),('Pause pattern',r.pauses_per_min,u.pauses_per_min),('Loudness dynamics',r.loudness_range_db,u.loudness_range_db),('Clarity',clarity_rate(r),clarity_rate(u))]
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
    if u.misspoken_per_min is not None and u.misspoken_per_min>(r.misspoken_per_min or 0)+.5:
        f=next((x for x in attempt.findings if x.type=='misspoken'),None)
        recs.append(Recommendation(title='Land each word the first time',evidence=f'{u.misspoken_per_min:.1f} misspoken words/min vs {(r.misspoken_per_min or 0):.1f} in the reference.',exercise='Replay the marked moment, then say that sentence slowly once, finishing every word.',start_s=f.start_s if f else None))
    return Comparison(reference_id=reference.recording_id,attempt_id=attempt.recording_id,score=score,coverage=coverage,dimensions=dims,recommendations=recs[:3])
