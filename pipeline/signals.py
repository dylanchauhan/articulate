"""Frame-level acoustic measurements; no absolute loudness claims."""
from __future__ import annotations
import numpy as np

def extract_tracks(wav_path: str, floor_hz: int=75, ceiling_hz: int=500) -> tuple[np.ndarray,np.ndarray,np.ndarray]:
    try:
        import librosa, parselmouth
    except ImportError as exc: raise RuntimeError('Acoustic analysis requires librosa and praat-parselmouth.') from exc
    y,sr=librosa.load(wav_path,sr=16000,mono=True)
    hop=160; frame=640
    rms=librosa.feature.rms(y=y,frame_length=frame,hop_length=hop,center=True)[0]
    times=librosa.frames_to_time(np.arange(len(rms)),sr=sr,hop_length=hop)
    snd=parselmouth.Sound(y,sampling_frequency=sr)
    pitch=snd.to_pitch(time_step=.01,pitch_floor=floor_hz,pitch_ceiling=ceiling_hz)
    f0=np.array([pitch.get_value_at_time(float(t)) or np.nan for t in times])
    active=rms > max(float(np.percentile(rms,20)),1e-5)
    db=20*np.log10(np.maximum(rms,1e-8)); db=db-float(np.median(db[active])) if active.any() else db*0+np.nan
    return times,f0,db

def attach_word_signals(tokens, times, f0, db):
    import numpy as np
    for token in tokens:
        mask=(times>=token.start_s)&(times<=token.end_s)
        pitches=f0[mask]; pitches=pitches[np.isfinite(pitches)&(pitches>0)]
        levels=db[mask]; levels=levels[np.isfinite(levels)]
        token.f0_hz=float(np.median(pitches)) if len(pitches) else None
        token.rms_rel_db=float(np.median(levels)) if len(levels) else None
    return tokens
