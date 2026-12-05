#!/usr/bin/env python3
"""Build a speaker-library profile from one long, authorised recording.

    python scripts/build_profile.py "path/to/speech.mp3" --id obama_2004_dnc

The recording is split at quiet moments into clips no longer than the app's duration
limit, each clip runs through the normal pipeline (Scribe + acoustics + metrics), and the
results are aggregated into profiles/<id>.json. Only metrics and a downsampled contour
are written. Per-clip results are cached under .cache/profiles so a rerun makes no
duplicate API calls. The ID must already be listed in profiles/library.json.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import librosa  # noqa: E402
import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
from dotenv import load_dotenv  # noqa: E402

from pipeline.config import SETTINGS  # noqa: E402
from pipeline.library import build_profile, load_library, save_built  # noqa: E402
from pipeline.metrics import calculate_metrics  # noqa: E402
from pipeline.runner import analyze  # noqa: E402
from pipeline.schemas import SpeechProfile  # noqa: E402

CACHE = ROOT / '.cache' / 'profiles'


def split_points(pcm: np.ndarray, sr: int, max_s: float, search_s: float = 20.0, win_s: float = 0.4) -> list[int]:
    """Sample indices where clips end: the quietest window in the last `search_s` before each limit."""
    ends, start, n = [], 0, len(pcm)
    win = int(win_s * sr)
    while n - start > max_s * sr:
        hi = start + int(max_s * sr)
        lo = max(start + int((max_s - search_s) * sr), start + win)
        energy = [float(np.sqrt(np.mean(pcm[i:i + win] ** 2))) for i in range(lo, hi - win, win // 2)]
        cut = lo + int(np.argmin(energy)) * (win // 2) + win // 2
        ends.append(cut)
        start = cut
    ends.append(n)
    return ends


def _cache_path(data: bytes, version: str) -> Path:
    return CACHE / f'{hashlib.sha256(data + version.encode() + SETTINGS.model_id.encode()).hexdigest()[:24]}.json'


def analyse_clip(chunk: np.ndarray, sr: int, name: str, from_version: str | None = None) -> SpeechProfile:
    buf = io.BytesIO()
    sf.write(buf, chunk, sr, format='WAV', subtype='PCM_16')
    data = buf.getvalue()
    cached = _cache_path(data, SETTINGS.analysis_version)
    if cached.exists():
        print(f'  {name}: cached')
        return SpeechProfile.model_validate_json(cached.read_text())
    old = _cache_path(data, from_version) if from_version else None
    if old is not None and old.exists():
        # Only valid when the version change touched metrics, not transcription or acoustics.
        print(f'  {name}: recomputing metrics from cached {from_version} tokens (no API call)')
        prior = SpeechProfile.model_validate_json(old.read_text())
        metrics, findings = calculate_metrics(prior.tokens, prior.duration_s)
        profile = prior.model_copy(update={'metrics': metrics, 'findings': findings,
                                           'analysis_version': SETTINGS.analysis_version})
        cached.write_text(profile.model_dump_json())
        return profile
    print(f'  {name}: analysing ({len(chunk) / sr:.0f}s)…')
    profile = analyze(data, name, 'audio/wav')
    CACHE.mkdir(parents=True, exist_ok=True)
    cached.write_text(profile.model_dump_json())  # local, git-ignored; contains the transcript
    return profile


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('audio', type=Path)
    ap.add_argument('--id', required=True, help='profile id listed in profiles/library.json')
    ap.add_argument('--from-version', help='reuse cached tokens from this analysis version and recompute '
                    'metrics only (use when only metrics changed)')
    ap.add_argument('--max-clip-s', type=float, default=min(170.0, SETTINGS.max_duration_s - 5))
    args = ap.parse_args()
    load_dotenv(ROOT / '.env')

    if args.id not in {i.entry.id for i in load_library()}:
        print(f'Add "{args.id}" to profiles/library.json first.', file=sys.stderr)
        return 2
    sr = SETTINGS.sample_rate
    pcm, _ = librosa.load(args.audio, sr=sr, mono=True)
    ends = split_points(pcm, sr, args.max_clip_s)
    starts = [0] + ends[:-1]
    print(f'{args.audio.name}: {len(pcm) / sr:.0f}s → {len(ends)} clip(s)')
    clips, offsets = [], []
    for i, (a, b) in enumerate(zip(starts, ends), 1):
        clips.append(analyse_clip(pcm[a:b], sr, f'{args.id}-part{i}.wav', args.from_version))
        offsets.append(a / sr)
    profile = build_profile(args.id, clips, offsets)
    path = save_built(profile)
    m = profile.metrics
    print(f'wrote {path.relative_to(ROOT)}: pace {m.pace_wpm:.0f} WPM, pauses {m.pauses_per_min:.1f}/min, '
          f'fillers {m.fillers_per_min:.1f}/min, misspoken {m.misspoken_per_min:.1f}/min, loudness range {m.loudness_range_db}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
