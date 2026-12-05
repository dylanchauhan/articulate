from pipeline.config import SETTINGS
from pipeline.progress import CATEGORIES, comparable_takes, focus_next, trends
from tests.test_library import clip


def _take(rid, pace, fillers, pitch):
    c = clip(60, int(pace), fillers, 6, 0.7, pitch, 9.0)
    c.recording_id = rid
    return c


def test_comparable_takes_use_latest_reference_and_version():
    a, b, c = _take('a', 180, 6, 4.0), _take('b', 160, 3, 6.0), _take('c', 150, 1, 7.0)
    ids = {'a': 'r1', 'b': 'r2', 'c': 'r1'}
    assert [n for n, _ in comparable_takes([a, b, c], ids)] == [1, 3]
    a.analysis_version = 'old'
    assert [n for n, _ in comparable_takes([a, b, c], ids)] == [3]
    assert SETTINGS.analysis_version == c.analysis_version


def test_trends_show_improvement_and_focus():
    ref = _take('ref', 145, 0, 7.5)
    takes = [(1, _take('a', 200, 6, 3.5)), (2, _take('b', 150, 1, 4.0))]
    ts = {t.key: t for t in trends(takes, ref)}
    assert set(ts) == {k for k, *_ in CATEGORIES}
    assert ts['cadence'].change > 0            # pace moved toward the reference
    assert ts['clarity'].change > 0            # fewer fillers
    assert ts['clarity'].points[0].raw > ts['clarity'].points[1].raw
    assert 'tone' not in ts                     # vocal variety is no longer tracked
    assert focus_next(list(ts.values())) is not None


def test_single_take_has_no_change():
    ref = _take('ref', 145, 0, 7.5)
    ts = trends([(1, _take('a', 150, 1, 7.0))], ref)
    assert all(t.change is None for t in ts)
