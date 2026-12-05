"""Central settings and versioned measurement thresholds."""
from dataclasses import dataclass
import os

@dataclass(frozen=True)
class Settings:
    max_upload_mb: int = 100
    max_duration_s: int = 180
    sample_rate: int = 16000
    model_id: str = 'scribe_v3'
    pitch_floor_hz: int = 75
    pitch_ceiling_hz: int = 500
    min_score_coverage: float = .60
    analysis_version: str = 'metrics-1.2'  # 1.2: misspoken words (repeats, false starts, unclear)

SETTINGS = Settings(
    max_upload_mb=int(os.getenv('ARTICULATE_MAX_UPLOAD_MB','100')),
    max_duration_s=int(os.getenv('ARTICULATE_MAX_DURATION_S','180')),
    model_id=os.getenv('ELEVENLABS_MODEL_ID','scribe_v3'),
)
# Misspoken words (metrics-1.2). Deterministic, transcript-grounded proxies, not a judgement of correctness.
REPEAT_MAX_GAP_S = 0.5          # same word again within this gap = a stumble ("they're, they're"); slower = rhetorical
UNCLEAR_LOGPROB = -0.69         # transcriber gave the word < 50% probability = hard to make out

DIMENSIONS = {
    # score-1.1: vocal variety removed; remaining weights rebalanced to sum to 100
    'Speaking pace': (30, 35), 'Pause pattern': (30, 4),
    'Loudness dynamics': (20, 4), 'Clarity': (20, 3),  # fillers + misspoken words per minute, one-sided
}


@dataclass(frozen=True)
class CoachSettings:
    """Coached read: a stock ElevenLabs voice (never a clone) reading the user's words."""
    voice_id: str = 'JBFqnCBsd6RMkjVDRZzb'        # ElevenLabs premade voice
    model_id: str = 'eleven_multilingual_v2'
    sample_rate: int = 16000
    voice_base_wpm: float = 160.0                  # approx. pace of the stock voice at speed 1.0
    default_speed: float = 1.0
    min_speed: float = 0.7                          # ElevenLabs speed range
    max_speed: float = 1.2
    sentence_pause_s: float = 0.35
    added_pause_s: float = 0.8                      # where the "add a pause" cue fired
    max_chars: int = 5000


COACH = CoachSettings(voice_id=os.getenv('ARTICULATE_COACH_VOICE_ID', 'JBFqnCBsd6RMkjVDRZzb'),
                      model_id=os.getenv('ARTICULATE_COACH_MODEL_ID', 'eleven_multilingual_v2'))
