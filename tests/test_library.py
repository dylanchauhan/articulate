import json
import sys
from pathlib import Path

import numpy as np
import pytest

from pipeline.compare import compare
from pipeline.config import SETTINGS
from pipeline.library import (BuiltProfile, LibraryItem, ProfileEntry, aggregate_metrics, build_profile,
                              load_library, save_built, to_speech_profile)
from pipeline.schemas import Metrics, SpeechProfile, Token

sys.path.insert(0, str(Path(__file__).parents[1] / 'scripts'))
from build_profile import split_points  # noqa: E402


def clip(duration, words, fillers, pauses, med_pause, pitch, loud, f0=150.0):
    toks = [Token(word_id=i, text='w', start_s=i * 0.5, end_s=i * 0.5 + 0.3, f0_hz=f0 * (1 + 0.05 * (i % 3)),
                  rms_rel_db=-1.0) for i in range(6)]
    return SpeechProfile(recording_id=f'c{duration}', content_hash='x', duration_s=duration, transcript='', tokens=toks,
                         metrics=Metrics(pace_wpm=words / duration * 60, fillers=fillers, fillers_per_min=fillers / duration * 60,
                                         pause_count=pauses, pauses_per_min=pauses / duration * 60, median_pause_s=med_pause,
                                         pitch_range_semitones=pitch, loudness_range_db=loud, duration_s=duration,
                                         word_count=words, voiced_coverage=0.9),
                         analysis_version=SETTINGS.analysis_version)


def test_aggregate_pools_counts_and_takes_median_of_ranges():
    m = aggregate_metrics([clip(120, 300, 2, 20, 0.6, 8.0, 10.0), clip(60, 150, 0, 10, 0.8, 6.0, None)])
    assert m.pace_wpm == pytest.approx(450 / 180 * 60)
    assert m.fillers_per_min == pytest.approx(2 / 180 * 60)
    assert m.pauses_per_min == pytest.approx(30 / 180 * 60)
    assert m.pitch_range_semitones == pytest.approx(7.0)
    assert m.loudness_range_db == pytest.approx(10.0)  # missing values ignored, never zero-filled
    assert m.duration_s == 180 and m.word_count == 450


def test_aggregate_rejects_empty():
    with pytest.raises(ValueError):
        aggregate_metrics([])


def test_build_profile_contour_and_versions():
    a, b = clip(10, 20, 0, 1, 0.6, 5.0, 8.0), clip(10, 20, 0, 1, 0.6, 5.0, 8.0, f0=200.0)
    p = build_profile('demo', [a, b], [0.0, 10.0])
    assert p.clip_count == 2 and p.contour is not None
    assert len(p.contour.time_s) == len(p.contour.pitch_st) == len(p.contour.loudness_db)
    assert any(v is None for v in p.contour.pitch_st)  # empty bins stay null
    b.analysis_version = 'other'
    with pytest.raises(ValueError):
        build_profile('demo', [a, b], [0.0, 10.0])


def test_library_roundtrip_and_adapter(tmp_path):
    (tmp_path / 'library.json').write_text(json.dumps({'profiles': [
        {'id': 'demo', 'display_name': 'Demo Speaker', 'context': 'test', 'source': 'synthetic', 'initials': 'DS'},
        {'id': 'pending', 'display_name': 'Pending', 'context': 'test', 'source': 'synthetic', 'initials': 'P'}]}))
    save_built(build_profile('demo', [clip(60, 150, 1, 8, 0.7, 7.5, 9.0)], [0.0]), tmp_path)
    items = {i.entry.id: i for i in load_library(tmp_path)}
    assert items['pending'].built is None
    with pytest.raises(ValueError):
        to_speech_profile(items['pending'])
    ref = to_speech_profile(items['demo'])
    assert ref.recording_id == 'library:demo' and ref.tokens == [] and ref.transcript == ''
    result = compare(ref, clip(60, 180, 4, 3, 0.4, 4.0, 6.0))
    assert result.score is not None and result.coverage == pytest.approx(1.0)


def test_split_points_respect_limit_and_prefer_silence():
    sr = 1000
    pcm = np.ones(sr * 400, dtype=np.float32) * 0.5
    pcm[sr * 165: sr * 166] = 0.0  # a quiet second inside the search window
    ends = split_points(pcm, sr, max_s=170)
    starts = [0] + ends[:-1]
    assert ends[-1] == len(pcm)
    assert all((e - s) / sr <= 170 for s, e in zip(starts, ends))
    assert 165 <= ends[0] / sr <= 166


def test_every_listed_profile_is_built_current_and_metrics_only():
    """Every manifest entry must ship a committed, current, metrics-only profile."""
    from pipeline.library import DEFAULT_DIR
    items = load_library(DEFAULT_DIR)
    assert items, 'profiles/library.json lists no profiles'
    for item in items:
        assert item.built is not None, f'{item.entry.id}: run scripts/build_profile.py and commit profiles/{item.entry.id}.json'
        assert item.built.analysis_version == SETTINGS.analysis_version, f'{item.entry.id}: rebuild for {SETTINGS.analysis_version}'
        raw = json.loads((DEFAULT_DIR / f'{item.entry.id}.json').read_text())
        assert not {'tokens', 'transcript', 'words'} & set(raw), f'{item.entry.id}: profile must not contain text'
