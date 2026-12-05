"""Deterministic, transcript-grounded speech metrics."""
from __future__ import annotations
import numpy as np
from pipeline.schemas import Token, Metrics, Finding
FILLERS={'um','uh','erm','er','ah','hmm'}

def calculate_metrics(tokens: list[Token], duration_s: float) -> tuple[Metrics,list[Finding]]:
    spoken=[t for t in tokens if t.kind=='word']
    if duration_s <= 0: raise ValueError('Duration must be positive.')
    fillers=[t for t in spoken if t.text.lower().strip('.,!?') in FILLERS]
    gaps=[]
    for prev,cur in zip(spoken,spoken[1:]):
        gap=max(0,cur.start_s-prev.end_s)
        if gap >= .5: gaps.append((prev,cur,gap))
    valid_f0=[t.f0_hz for t in spoken if t.f0_hz and t.f0_hz>0]
    semis=12*np.log2(np.asarray(valid_f0)/np.median(valid_f0)) if valid_f0 else []
    levels=[t.rms_rel_db for t in spoken if t.rms_rel_db is not None]
    metrics=Metrics(pace_wpm=len(spoken)/duration_s*60,fillers=len(fillers),fillers_per_min=len(fillers)/duration_s*60,
        pause_count=len(gaps),pauses_per_min=len(gaps)/duration_s*60,median_pause_s=float(np.median([g[2] for g in gaps])) if gaps else 0.0,
        pitch_range_semitones=float(np.percentile(semis,95)-np.percentile(semis,5)) if len(semis)>=3 else None,
        loudness_range_db=float(np.percentile(levels,95)-np.percentile(levels,5)) if len(levels)>=3 else None,
        duration_s=duration_s,word_count=len(spoken),voiced_coverage=len(valid_f0)/max(1,len(spoken)))
    findings=[]
    for t in fillers: findings.append(Finding(type='filler',severity='suggestion',first_word_id=t.word_id,last_word_id=t.word_id,start_s=t.start_s,end_s=t.end_s,message=f'Filler: “{t.text}”',suggestion='Pause silently for a beat, then continue.'))
    for prev,cur,gap in gaps:
        if gap>=2: findings.append(Finding(type='long_pause',severity='info',first_word_id=prev.word_id,last_word_id=cur.word_id,start_s=prev.end_s,end_s=cur.start_s,message=f'{gap:.1f}s pause',suggestion='Keep this pause if it adds meaning; otherwise tighten the transition.'))
    return metrics,findings
