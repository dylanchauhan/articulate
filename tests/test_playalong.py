from pipeline.cues import annotate
from ui import playalong, transcript
from tests.test_cues import prof


def test_reader_words_carry_timings_for_play_along():
    p = prof([('Hello', 0.0, 0.4, 150, 0), ('there.', 0.5, 0.9, 140, 0)])
    html = transcript.reader_html(p, annotate(p))
    assert 'data-s="0.00" data-e="0.40"' in html and 'data-s="0.50"' in html


def test_play_along_skips_missing_or_oversized_media():
    p = prof([('Hello.', 0.0, 0.4, 150, 0)])
    ann = annotate(p)
    assert playalong.render(p, ann, None) is False
    assert playalong.render(p, ann, b'x' * (playalong.MAX_BYTES + 1)) is False
