"""Speaker library: metrics-only reference profiles built offline from authorised clips.

A library profile stores aggregated delivery metrics and a downsampled pitch/loudness
contour. It never stores audio, transcripts or words. Profiles are built with
`scripts/build_profile.py` and loaded read-only by the app.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from pydantic import BaseModel, Field, HttpUrl

from pipeline.schemas import Metrics, SpeechProfile

LIBRARY_VERSION = 'library-1.0'
DEFAULT_DIR = Path(__file__).resolve().parents[1] / 'profiles'
CONTOUR_BINS = 240


class ProfileEntry(BaseModel):
    """Manifest entry describing a library speaker (editorial, not measured)."""
    id: str = Field(pattern=r'^[a-z0-9_]+$')
    display_name: str
    context: str
    source: str
    source_url: HttpUrl | None = None
    note: str = ''
    initials: str = Field(max_length=3)
    accent: str = '#1865F2'


class Contour(BaseModel):
    """Per-bin medians over the whole speech; null where nothing was measured."""
    time_s: list[float]
    pitch_st: list[float | None]      # semitones relative to the speaker's median voiced pitch
    loudness_db: list[float | None]   # dB relative to the clip's speech-active median


class BuiltProfile(BaseModel):
    id: str
    clip_count: int
    total_duration_s: float
    metrics: Metrics
    contour: Contour | None = None
    analysis_version: str
    library_version: str = LIBRARY_VERSION
    built_at: str


class LibraryItem(BaseModel):
    entry: ProfileEntry
    built: BuiltProfile | None = None   # None = listed but not analysed yet


# ------------------------------------------------------------------ aggregation (pure)
def _median_or_none(values: list[float | None]) -> float | None:
    vals = [v for v in values if v is not None]
    return float(np.median(vals)) if vals else None


def aggregate_metrics(clips: list[SpeechProfile]) -> Metrics:
    """Pool counts over total duration; use the median across clips for range-type metrics."""
    if not clips:
        raise ValueError('At least one analysed clip is required.')
    total = sum(c.duration_s for c in clips)
    words = sum(c.metrics.word_count for c in clips)
    fillers = sum(c.metrics.fillers or 0 for c in clips)
    slips = [c.metrics.misspoken for c in clips]
    pauses = sum(c.metrics.pause_count or 0 for c in clips)
    paused = [c.metrics.median_pause_s for c in clips if (c.metrics.pause_count or 0) > 0]
    return Metrics(
        pace_wpm=words / total * 60 if words else None,
        fillers=fillers, fillers_per_min=fillers / total * 60,
        misspoken=sum(slips) if None not in slips else None,
        misspoken_per_min=sum(slips) / total * 60 if None not in slips else None,
        pause_count=pauses, pauses_per_min=pauses / total * 60,
        median_pause_s=_median_or_none(paused) if paused else 0.0,
        pitch_range_semitones=_median_or_none([c.metrics.pitch_range_semitones for c in clips]),
        loudness_range_db=_median_or_none([c.metrics.loudness_range_db for c in clips]),
        duration_s=total, word_count=words,
        voiced_coverage=_median_or_none([c.metrics.voiced_coverage for c in clips]),
    )


def build_contour(clips: list[SpeechProfile], offsets: list[float], bins: int = CONTOUR_BINS) -> Contour | None:
    """Downsample per-word pitch (semitones vs overall median) and loudness onto one time axis."""
    points = []
    for clip, off in zip(clips, offsets):
        for t in clip.tokens:
            if t.kind == 'word':
                points.append((off + t.start_s, t.f0_hz if t.f0_hz and t.f0_hz > 0 else None, t.rms_rel_db))
    f0s = [p[1] for p in points if p[1] is not None]
    if not points or not f0s:
        return None
    ref = float(np.median(f0s))
    total = sum(c.duration_s for c in clips)
    edges = np.linspace(0, total, bins + 1)
    times, pitch, loud = [], [], []
    for lo, hi in zip(edges[:-1], edges[1:]):
        inside = [p for p in points if lo <= p[0] < hi]
        times.append(round(float((lo + hi) / 2), 2))
        ps = [12 * np.log2(p[1] / ref) for p in inside if p[1] is not None]
        ls = [p[2] for p in inside if p[2] is not None]
        pitch.append(round(float(np.median(ps)), 2) if ps else None)
        loud.append(round(float(np.median(ls)), 2) if ls else None)
    return Contour(time_s=times, pitch_st=pitch, loudness_db=loud)


def build_profile(entry_id: str, clips: list[SpeechProfile], offsets: list[float]) -> BuiltProfile:
    versions = {c.analysis_version for c in clips}
    if len(versions) != 1:
        raise ValueError(f'Clips use mixed analysis versions: {sorted(versions)}')
    return BuiltProfile(id=entry_id, clip_count=len(clips), total_duration_s=sum(c.duration_s for c in clips),
                        metrics=aggregate_metrics(clips), contour=build_contour(clips, offsets),
                        analysis_version=versions.pop(),
                        built_at=datetime.now(timezone.utc).replace(microsecond=0).isoformat())


# ------------------------------------------------------------------ storage + adapters
def library_dir() -> Path:
    return Path(os.getenv('ARTICULATE_LIBRARY_DIR') or DEFAULT_DIR)


def load_library(directory: Path | None = None) -> list[LibraryItem]:
    directory = directory or library_dir()
    manifest = directory / 'library.json'
    if not manifest.exists():
        return []
    items = []
    for raw in json.loads(manifest.read_text())['profiles']:
        entry = ProfileEntry.model_validate(raw)
        data = directory / f'{entry.id}.json'
        built = BuiltProfile.model_validate_json(data.read_text()) if data.exists() else None
        items.append(LibraryItem(entry=entry, built=built))
    return items


def save_built(profile: BuiltProfile, directory: Path | None = None) -> Path:
    directory = directory or library_dir()
    path = directory / f'{profile.id}.json'
    tmp = path.with_suffix('.json.tmp')
    tmp.write_text(profile.model_dump_json(indent=1))
    tmp.replace(path)  # atomic write
    return path


def to_speech_profile(item: LibraryItem) -> SpeechProfile:
    """Adapter so a library profile can be used anywhere a reference SpeechProfile is expected."""
    if item.built is None:
        raise ValueError(f'{item.entry.display_name} has not been analysed yet.')
    b = item.built
    return SpeechProfile(
        recording_id=f'library:{b.id}', content_hash=f'{b.id}:{b.built_at}', duration_s=b.total_duration_s,
        transcript='', tokens=[], metrics=b.metrics, findings=[],
        quality_notes=[f'Library profile measured from {b.clip_count} clip(s); metrics only.'],
        analysis_version=b.analysis_version, original_name=item.entry.display_name)
