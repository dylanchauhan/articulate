"""Per-category progress across takes (pure). Categories map comparison dimensions and cue kinds."""
from __future__ import annotations

from dataclasses import dataclass

from pipeline.compare import clarity_rate, compare
from pipeline.cues import annotate
from pipeline.schemas import SpeechProfile

# key, display name, comparison dimension, cue kind, metric attribute, unit
CATEGORIES = [
    ('cadence', 'Cadence', 'Speaking pace', 'slow', 'pace_wpm', 'WPM'),
    ('pauses', 'Pauses', 'Pause pattern', 'add_pause', 'pauses_per_min', '/min'),
    ('volume', 'Volume', 'Loudness dynamics', 'louder', 'loudness_range_db', 'dB'),
    ('clarity', 'Clarity', 'Clarity', ('filler', 'misspoke'), clarity_rate, '/min'),
]


@dataclass(frozen=True)
class CategoryPoint:
    take: int
    similarity: float | None   # similarity to the reference for this dimension (0–100), None if unmeasured
    raw: float | None          # the user's own measurement
    cues: int                  # how many cues of this kind were flagged in the take
    cues_per_min: float        # the same, per minute of speech, so takes of different length compare fairly


@dataclass(frozen=True)
class CategoryTrend:
    key: str
    name: str
    cue_kind: str
    unit: str
    points: list[CategoryPoint]
    cue_kinds: tuple[str, ...] = ()

    @property
    def latest(self) -> CategoryPoint | None:
        return self.points[-1] if self.points else None

    @property
    def change(self) -> float | None:
        """Similarity change from the first to the latest measured take."""
        vals = [p.similarity for p in self.points if p.similarity is not None]
        return vals[-1] - vals[0] if len(vals) >= 2 else None


def comparable_takes(attempts: list[SpeechProfile], ref_ids: dict[str, str]) -> list[tuple[int, SpeechProfile]]:
    """Takes paired with the same reference and analysis version as the latest take (1-based take numbers)."""
    if not attempts:
        return []
    last = attempts[-1]
    ref = ref_ids.get(last.recording_id)
    return [(i, a) for i, a in enumerate(attempts, 1)
            if ref_ids.get(a.recording_id) == ref and a.analysis_version == last.analysis_version]


def _count(kinds: list[str], cue: str | tuple[str, ...]) -> int:
    wanted = cue if isinstance(cue, tuple) else (cue,)
    return sum(k in wanted for k in kinds)


def trends(takes: list[tuple[int, SpeechProfile]], reference: SpeechProfile) -> list[CategoryTrend]:
    results = []
    per_take = []
    for n, a in takes:
        dims = {d.name: d for d in compare(reference, a).dimensions}
        kinds = [s.kind for s in annotate(a, reference.metrics.pace_wpm).steps]
        per_take.append((n, a, dims, kinds))
    for key, name, dim, cue, attr, unit in CATEGORIES:
        points = [CategoryPoint(take=n, similarity=dims[dim].similarity if dim in dims else None,
                                raw=attr(a.metrics) if callable(attr) else getattr(a.metrics, attr), cues=_count(kinds, cue),
                                cues_per_min=_count(kinds, cue) / a.duration_s * 60 if a.duration_s else 0.0)
                  for n, a, dims, kinds in per_take]
        results.append(CategoryTrend(key, name, cue if isinstance(cue, str) else cue[0], unit, points,
                                     cue if isinstance(cue, tuple) else (cue,)))
    return results


def focus_next(ts: list[CategoryTrend]) -> CategoryTrend | None:
    """The category with the lowest latest similarity (ties broken by most cues)."""
    measured = [t for t in ts if t.latest and t.latest.similarity is not None]
    return min(measured, key=lambda t: (t.latest.similarity, -t.latest.cues)) if measured else None
