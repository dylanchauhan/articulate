import io
import wave
import numpy as np
from pipeline.ingest import ingest
from pipeline.signals import extract_tracks


def test_ingest_and_pitch_track_measure_synthetic_tone():
    sample_rate=16000
    time=np.arange(sample_rate,dtype=np.float32)/sample_rate
    pcm=(.2*np.sin(2*np.pi*210*time)*32767).astype('<i2')
    buffer=io.BytesIO()
    with wave.open(buffer,'wb') as wav:
        wav.setnchannels(1);wav.setsampwidth(2);wav.setframerate(sample_rate);wav.writeframes(pcm.tobytes())
    media=ingest(buffer.getvalue(),'tone.wav','audio/wav')
    times,f0,relative_db=extract_tracks(media.wav_path)
    assert len(times)>0
    assert 195<float(np.nanmedian(f0))<225
    assert np.isfinite(relative_db).any()


def _wav(pcm_float, sample_rate=16000, channels=1):
    pcm = (pcm_float * 32767).astype('<i2')
    if channels == 2:
        pcm = np.repeat(pcm, 2)
    buffer = io.BytesIO()
    with wave.open(buffer, 'wb') as wav:
        wav.setnchannels(channels); wav.setsampwidth(2); wav.setframerate(sample_rate); wav.writeframes(pcm.tobytes())
    return buffer.getvalue()


def test_ingest_preserves_amplitude_and_relative_loudness_of_int16_wav():
    """Regression: int16 WAV samples were clipped to ±1 before scaling, flattening loudness."""
    import soundfile as sf
    sr = 16000
    t = np.arange(sr * 2, dtype=np.float32) / sr
    amp = np.where(t < 1, 0.05, 0.2).astype(np.float32)          # 12 dB step
    for channels in (1, 2):
        media = ingest(_wav(amp * np.sin(2 * np.pi * 200 * t), sr, channels), 'step.wav', 'audio/wav')
        decoded, _ = sf.read(media.wav_path)
        assert 0.18 < np.abs(decoded).max() < 0.22                 # amplitude preserved, not normalised or clipped
        times, _, rel_db = extract_tracks(media.wav_path)
        quiet = np.nanmedian(rel_db[(times > 0.2) & (times < 0.8)])
        loud = np.nanmedian(rel_db[(times > 1.2) & (times < 1.8)])
        assert 10.5 < loud - quiet < 13.5
