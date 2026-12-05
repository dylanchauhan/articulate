"""ElevenLabs text-to-speech adapter (stock voice, character timestamps). No voice cloning."""
from __future__ import annotations

import base64
import os

import requests

from pipeline.config import COACH


class TTSError(RuntimeError):
    pass


def synthesize(text: str, speed: float, api_key: str | None = None) -> tuple[bytes, dict]:
    """Return (raw 16-bit PCM at COACH.sample_rate, character alignment)."""
    key = api_key or os.getenv('ELEVENLABS_API_KEY')
    if not key:
        raise TTSError('Add ELEVENLABS_API_KEY to .env to hear a coached read.')
    try:
        r = requests.post(f'https://api.elevenlabs.io/v1/text-to-speech/{COACH.voice_id}/with-timestamps',
                          params={'output_format': f'pcm_{COACH.sample_rate}'}, headers={'xi-api-key': key},
                          json={'text': text, 'model_id': COACH.model_id, 'voice_settings': {'speed': speed}},
                          timeout=120)
    except requests.RequestException as exc:
        raise TTSError(f'Voice service error: {exc}') from exc
    if r.status_code in (401, 403):
        detail = r.json().get('detail', {}) if r.headers.get('content-type', '').startswith('application/json') else {}
        if isinstance(detail, dict) and detail.get('status') == 'missing_permissions':
            raise TTSError('Your ElevenLabs API key lacks the Text to Speech permission. Enable it for this key in '
                           'the ElevenLabs dashboard (Developers → API keys), then try again.')
        raise TTSError('The ElevenLabs API key was rejected.')
    if not r.ok:
        raise TTSError(f'Voice service returned {r.status_code}.')
    data = r.json()
    return base64.b64decode(data['audio_base64']), data.get('alignment') or {}
