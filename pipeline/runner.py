"""Coordinates independent stages and records partial availability."""
from __future__ import annotations
import hashlib
from pipeline.ingest import ingest
from pipeline.transcribe import transcribe
from pipeline.signals import extract_tracks, attach_word_signals
from pipeline.metrics import calculate_metrics
from pipeline.schemas import SpeechProfile
from pipeline.config import SETTINGS

def analyze(data: bytes, name: str, media_type: str='') -> SpeechProfile:
    media=ingest(data,name,media_type)
    tokens=transcribe(media.wav_path)
    quality=[]
    try:
        times,f0,db=extract_tracks(media.wav_path,SETTINGS.pitch_floor_hz,SETTINGS.pitch_ceiling_hz)
        tokens=attach_word_signals(tokens,times,f0,db)
    except Exception as exc:
        quality.append(f'Acoustic measurements unavailable: {exc}')
    metrics,findings=calculate_metrics(tokens,media.duration_s)
    if metrics.pitch_range_semitones is None: quality.append('Pitch range is unavailable or has too few voiced words.')
    if metrics.loudness_range_db is None: quality.append('Relative loudness range is unavailable or has too few measured words.')
    text=' '.join(t.text for t in tokens if t.kind=='word')
    return SpeechProfile(recording_id=media.recording_id,content_hash=media.content_hash,duration_s=media.duration_s,
        transcript=text,tokens=tokens,metrics=metrics,findings=findings,quality_notes=quality,
        analysis_version=SETTINGS.analysis_version,original_name=name)
