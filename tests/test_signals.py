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
