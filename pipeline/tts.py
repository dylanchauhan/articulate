"""ElevenLabs text-to-speech adapter: character-timestamped speech, plus a temporary clone of the
user's own voice (created per coached read and deleted immediately after)."""
from __future__ import annotations

import base64
import os

import requests

from pipeline.config import COACH


class TTSError(RuntimeError):
    pass


def _key(api_key: str | None) -> str:
    key = api_key or os.getenv('ELEVENLABS_API_KEY')
    if not key:
        raise TTSError('Add ELEVENLABS_API_KEY to .env to hear a coached read.')
    return key


def _auth_error(r: requests.Response, permission: str) -> TTSError:
    detail = r.json().get('detail', {}) if r.headers.get('content-type', '').startswith('application/json') else {}
    if isinstance(detail, dict) and detail.get('status') == 'missing_permissions':
        return TTSError(f'Your ElevenLabs API key lacks the {permission} permission. Enable it for this key in '
                        'the ElevenLabs dashboard (Developers → API keys), then try again.')
    if isinstance(detail, dict) and detail.get('message'):
        return TTSError(f'ElevenLabs refused the request: {detail["message"]}')
    return TTSError('The ElevenLabs API key was rejected.')


def synthesize(text: str, speed: float, voice_id: str | None = None, api_key: str | None = None) -> tuple[bytes, dict]:
    """Return (raw 16-bit PCM at COACH.sample_rate, character alignment)."""
    key = _key(api_key)
    try:
        r = requests.post(f'https://api.elevenlabs.io/v1/text-to-speech/{voice_id or COACH.voice_id}/with-timestamps',
                          params={'output_format': f'pcm_{COACH.sample_rate}'}, headers={'xi-api-key': key},
                          json={'text': text, 'model_id': COACH.model_id, 'voice_settings': {'speed': speed}},
                          timeout=120)
    except requests.RequestException as exc:
        raise TTSError(f'Voice service error: {exc}') from exc
    if r.status_code in (401, 403):
        raise _auth_error(r, 'Text to Speech')
    if not r.ok:
        raise TTSError(f'Voice service returned {r.status_code}.')
    data = r.json()
    return base64.b64decode(data['audio_base64']), data.get('alignment') or {}


def clone_voice(sample_wav: bytes, label: str, api_key: str | None = None) -> str:
    """Create a temporary instant voice clone from the user's own take; returns its voice_id."""
    key = _key(api_key)
    try:
        r = requests.post('https://api.elevenlabs.io/v1/voices/add', headers={'xi-api-key': key},
                          data={'name': f'articulate-temp-{label}', 'description': 'Temporary; deleted after one coached read.'},
                          files=[('files', ('take.wav', sample_wav, 'audio/wav'))], timeout=120)
    except requests.RequestException as exc:
        raise TTSError(f'Voice service error: {exc}') from exc
    if r.status_code in (401, 403):
        raise _auth_error(r, 'Voices (write)')
    if not r.ok:
        raise TTSError(f'Could not copy your voice (ElevenLabs returned {r.status_code}; instant voice cloning needs a '
                       'paid ElevenLabs plan).')
    return r.json()['voice_id']


def delete_voice(voice_id: str, api_key: str | None = None) -> bool:
    try:
        r = requests.delete(f'https://api.elevenlabs.io/v1/voices/{voice_id}', headers={'xi-api-key': _key(api_key)},
                            timeout=30)
        return r.ok
    except requests.RequestException:
        return False
