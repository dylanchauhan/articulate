"""Versioned data contracts for speech analysis."""
from __future__ import annotations
from typing import Literal
from pydantic import BaseModel, Field

class Token(BaseModel):
    word_id: int
    text: str
    kind: Literal['word','audio_event'] = 'word'
    start_s: float = Field(ge=0)
    end_s: float = Field(ge=0)
    confidence: float | None = None
    f0_hz: float | None = None
    rms_rel_db: float | None = None

class Finding(BaseModel):
    type: str
    severity: Literal['info','suggestion','attention']
    first_word_id: int | None = None
    last_word_id: int | None = None
    start_s: float
    end_s: float
    message: str
    suggestion: str
    source: str = 'metrics'

class Metrics(BaseModel):
    pace_wpm: float | None = None
    fillers: int | None = None
    fillers_per_min: float | None = None
    misspoken: int | None = None
    misspoken_per_min: float | None = None
    pause_count: int | None = None
    pauses_per_min: float | None = None
    median_pause_s: float | None = None
    pitch_range_semitones: float | None = None
    loudness_range_db: float | None = None
    duration_s: float
    word_count: int
    voiced_coverage: float | None = None

class SpeechProfile(BaseModel):
    recording_id: str
    content_hash: str
    duration_s: float
    transcript: str
    tokens: list[Token]
    metrics: Metrics
    findings: list[Finding] = []
    quality_notes: list[str] = []
    schema_version: str = '1.0'
    analysis_version: str = 'metrics-1.0'
    original_name: str = ''

class Dimension(BaseModel):
    name: str
    reference_value: float | None
    attempt_value: float | None
    similarity: float | None
    weight: float

class Recommendation(BaseModel):
    title: str
    evidence: str
    exercise: str
    start_s: float | None = None

class Comparison(BaseModel):
    reference_id: str
    attempt_id: str
    score: float | None
    coverage: float
    dimensions: list[Dimension]
    recommendations: list[Recommendation]
    score_version: str = 'score-1.4'  # 1.1: vocal variety removed; 1.2: Clarity = fillers + misspoken; 1.3: loudness tolerance 8 dB; 1.4: clarity tolerance 1.5/min
    comparable: bool = True
