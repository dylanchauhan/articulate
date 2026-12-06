from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest
from streamlit.util import calc_hash

APP = Path(__file__).parents[1] / 'app.py'
VIEWS = ['Home', 'Practice', 'Analysis', 'Timeline', 'Progress']


def _app(view: str | None = None):
    app = AppTest.from_file(APP, default_timeout=30).run()
    if view:
        # AppTest.switch_page only accepts file pages; st.Page(callable) is addressed by the hash of its url_path.
        app._page_hash = calc_hash(view.lower())
        app.run()
    return app


def test_home_is_default_and_renders():
    app = _app()
    assert not app.exception
    assert app.session_state.view == 'Home'
    assert any(b.key == 'home_start' for b in app.button)


def test_home_cta_goes_to_practice():
    app = _app()
    app.button(key='home_start').click().run()
    assert not app.exception
    assert app.session_state.view == 'Practice'


@pytest.mark.parametrize('view', VIEWS)
def test_each_view_renders_without_data(view):
    app = _app(view)
    assert not app.exception
    assert app.session_state.view == view


def test_empty_states_link_back_to_practice():
    app = _app('Analysis')
    app.button(key='empty_analysis').click().run()
    assert not app.exception
    assert app.session_state.view == 'Practice'


def test_library_profile_can_be_selected_and_compared(tmp_path, monkeypatch):
    import json
    from pipeline.library import build_profile, save_built
    from tests.test_library import clip
    (tmp_path / 'library.json').write_text(json.dumps({'profiles': [
        {'id': 'demo', 'display_name': 'Demo Speaker', 'context': 'synthetic', 'source': 'test', 'initials': 'DS'}]}))
    save_built(build_profile('demo', [clip(60, 150, 1, 8, 0.7, 7.5, 9.0)], [0.0]), tmp_path)
    monkeypatch.setenv('ARTICULATE_LIBRARY_DIR', str(tmp_path))
    app = _app('Practice')
    app.button(key='use_demo').click().run()
    assert not app.exception
    assert app.session_state.reference.recording_id == 'library:demo'
    assert app.session_state.reference_name == 'Demo Speaker'


def test_practice_random_question_button():
    from streamlit.testing.v1 import AppTest
    from streamlit.util import calc_hash
    app = AppTest.from_file(APP, default_timeout=30)
    app._page_hash = calc_hash('practice')
    app.run()
    app.button(key='new_question').click().run()
    assert not app.exception
    assert app.session_state.practice_question.text in app.session_state.practice_question.category.questions


def test_jensen_profile_is_available_from_practice(monkeypatch):
    from pipeline import runner

    def unexpected_analysis(*args, **kwargs):
        pytest.fail('Selecting a built-in reference should use bundled measurements.')

    monkeypatch.delenv('ARTICULATE_LIBRARY_DIR', raising=False)
    monkeypatch.setattr(runner, 'analyze', unexpected_analysis)
    app = _app('Practice')
    app.button(key='use_jensen_huang_senate').click().run()
    assert not app.exception
    assert app.session_state.reference_name == 'Jensen Huang'
    assert app.session_state.reference.recording_id == 'library:jensen_huang_senate'
    assert app.session_state.reference.metrics.word_count > 0
    assert app.session_state.reference_audio is None
