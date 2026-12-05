import random

from pipeline.questions import BY_NAME, CATEGORIES, pick


def test_pick_respects_category_and_avoids_immediate_repeat():
    rng = random.Random(1)
    q = pick('Interview', rng=rng)
    assert q.category.framework == 'STAR' and q.text in BY_NAME['Interview'].questions
    for _ in range(50):
        nxt = pick('Interview', exclude=q.text, rng=rng)
        assert nxt.text != q.text
        q = nxt


def test_bank_is_well_formed():
    assert len({q for c in CATEGORIES for q in c.questions}) == sum(len(c.questions) for c in CATEGORIES)
    assert all(c.steps and len(c.questions) >= 5 for c in CATEGORIES)
