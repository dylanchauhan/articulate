"""Bounded media validation and decoding."""
from __future__ import annotations
import hashlib, io, tempfile, wave
from pathlib import Path
from dataclasses import dataclass
from pipeline.config import SETTINGS

@dataclass
class Media:
    recording_id: str
    content_hash: str
    duration_s: float
    wav_path: str
    original_bytes: bytes
    media_type: str
    original_name: str

def ingest(data: bytes, name: str, media_type: str = '') -> Media:
    if not data: raise ValueError('The selected recording is empty.')
    if len(data) > SETTINGS.max_upload_mb * 1024 * 1024: raise ValueError(f'Upload exceeds {SETTINGS.max_upload_mb} MB.')
    suffix = Path(name).suffix.lower()
    allowed = {'.wav','.mp3','.m4a','.mp4','.mov'}
    if suffix not in allowed: raise ValueError('Use WAV, MP3, M4A, MP4 or MOV.')
    digest = hashlib.sha256(data).hexdigest()
    # PyAV handles audio and video consistently. WAV fallback keeps offline setup useful.
    wav_bytes = None
    try:
        import av
        container = av.open(io.BytesIO(data))
        audio = next((s for s in container.streams if s.type == 'audio'), None)
        if audio is None: raise ValueError('No audio track was found in this recording.')
        rate = audio.codec_context.sample_rate or audio.rate or 0
        declared_duration = float(audio.duration * audio.time_base) if audio.duration and audio.time_base else 0
        if declared_duration > SETTINGS.max_duration_s: raise ValueError(f'Recordings must be {SETTINGS.max_duration_s} seconds or shorter.')
        frames = []
        for frame in container.decode(audio):
            arr = frame.to_ndarray()
            # Scale integer PCM to [-1, 1] *before* mixing channels: mean() returns float64, which
            # previously skipped this scaling and clipped every int16 sample to ±1.
            if arr.dtype.kind in 'iu':
                info = __import__('numpy').iinfo(arr.dtype)
                arr = arr.astype('float32') / max(abs(int(info.min)), int(info.max))
            channels = len(frame.layout.channels) or 1
            if not frame.format.is_planar and channels > 1:
                arr = arr.reshape(-1, channels).mean(axis=1)  # packed: L R L R … in a single row
            elif arr.ndim == 2:
                arr = arr.mean(axis=0)                        # planar: one row per channel
            arr = arr.ravel()
            frames.extend(float(x) for x in arr)
            if rate and len(frames) / rate > SETTINGS.max_duration_s:
                raise ValueError(f'Recordings must be {SETTINGS.max_duration_s} seconds or shorter.')
        duration = len(frames) / rate if rate else float(container.duration or 0) / 1_000_000
        if duration <= 0: raise ValueError('Could not decode audio from this recording.')
        import numpy as np
        import librosa
        pcm = librosa.resample(np.asarray(frames,dtype=np.float32), orig_sr=rate, target_sr=SETTINGS.sample_rate)
        pcm = np.clip(pcm,-1,1)
        import soundfile as sf
        out=io.BytesIO(); sf.write(out,pcm,SETTINGS.sample_rate,format='WAV',subtype='PCM_16'); wav_bytes=out.getvalue()
    except ImportError:
        if suffix != '.wav': raise ValueError('Install the media dependencies to decode this format (PyAV, NumPy, librosa and soundfile).')
        try:
            with wave.open(io.BytesIO(data),'rb') as wav:
                duration=wav.getnframes()/wav.getframerate()
                if wav.getnchannels() == 0 or duration <= 0: raise ValueError('The WAV has no audio samples.')
            wav_bytes=data
        except wave.Error as exc: raise ValueError('Could not read this WAV file.') from exc
    if duration > SETTINGS.max_duration_s: raise ValueError(f'Recordings must be {SETTINGS.max_duration_s} seconds or shorter.')
    with tempfile.NamedTemporaryFile(prefix='articulate-',suffix='.wav',delete=False) as f:
        f.write(wav_bytes); wav_path=f.name
    return Media(digest[:16],digest,duration,wav_path,data,media_type or suffix.lstrip('.'),name)
