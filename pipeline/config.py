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
    analysis_version: str = 'metrics-1.1'

SETTINGS = Settings(
    max_upload_mb=int(os.getenv('ARTICULATE_MAX_UPLOAD_MB','100')),
    max_duration_s=int(os.getenv('ARTICULATE_MAX_DURATION_S','180')),
    model_id=os.getenv('ELEVENLABS_MODEL_ID','scribe_v3'),
)
DIMENSIONS = {
    # score-1.1: vocal variety removed; remaining weights rebalanced to sum to 100
    'Speaking pace': (30, 35), 'Pause pattern': (30, 4),
    'Loudness dynamics': (20, 4), 'Filler control': (20, 3),
}
