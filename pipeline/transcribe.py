"""ElevenLabs Scribe batch transcription adapter."""
from __future__ import annotations
import os, requests
from pipeline.config import SETTINGS
from pipeline.schemas import Token

class TranscriptionError(RuntimeError): pass

def transcribe(wav_path: str, api_key: str | None = None) -> list[Token]:
    key=api_key or os.getenv('ELEVENLABS_API_KEY')
    if not key: raise TranscriptionError('Add ELEVENLABS_API_KEY to .env to transcribe recordings.')
    try:
        with open(wav_path,'rb') as audio:
            response=requests.post('https://api.elevenlabs.io/v1/speech-to-text',
                headers={'xi-api-key':key},
                data={'model_id':SETTINGS.model_id,'tag_audio_events':'true','timestamps_granularity':'word','diarize':'false','num_speakers':'1','no_verbatim':'false'},
                files={'file':(os.path.basename(wav_path),audio,'audio/wav')},timeout=(15,180))
        response.raise_for_status(); payload=response.json()
    except requests.RequestException as exc: raise TranscriptionError(f'Transcription service error: {exc}') from exc
    tokens=[]
    for item in payload.get('words',[]):
        start=item.get('start'); end=item.get('end'); text=item.get('text','').strip()
        if not text or start is None or end is None: continue
        kind='audio_event' if item.get('type') not in (None,'word') else 'word'
        tokens.append(Token(word_id=len(tokens),text=text,kind=kind,start_s=float(start),end_s=float(end),confidence=item.get('logprob')))
    if not tokens: raise TranscriptionError('Scribe returned no word-level timings for this recording.')
    return tokens
