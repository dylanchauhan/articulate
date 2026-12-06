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
    analysis_version: str = 'metrics-1.4'  # 1.2: misspoken; 1.3: loudness 10th–90th pct; 1.4: fillers ignore quotes/dashes

SETTINGS = Settings(
    max_upload_mb=int(os.getenv('ARTICULATE_MAX_UPLOAD_MB','100')),
    max_duration_s=int(os.getenv('ARTICULATE_MAX_DURATION_S','180')),
    model_id=os.getenv('ELEVENLABS_MODEL_ID','scribe_v3'),
)
# Misspoken words (metrics-1.2). Deterministic, transcript-grounded proxies, not a judgement of correctness.
REPEAT_MAX_GAP_S = 0.5          # same word again within this gap = a stumble ("they're, they're"); slower = rhetorical
UNCLEAR_LOGPROB = -0.69         # transcriber gave the word < 50% probability = hard to make out

LOUDNESS_RANGE_PCT = (10, 90)   # metrics-1.3: robust to a few very quiet or very loud words

DIMENSIONS = {
    # score-1.1: vocal variety removed; remaining weights rebalanced to sum to 100
    'Speaking pace': (30, 35), 'Pause pattern': (30, 4),
    'Loudness dynamics': (20, 8),  # score-1.3: 4 dB scored any normal take ~0 vs a dynamic reference
    'Clarity': (20, 1.5),          # (fillers + misspoken)/min above the reference, one-sided; score-1.4 (was 3: ~always 100)
}

