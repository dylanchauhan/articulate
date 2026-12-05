from pathlib import Path
from streamlit.testing.v1 import AppTest

APP = Path(__file__).parents[1] / 'app.py'


def _app():
    return AppTest.from_file(APP, default_timeout=30).run()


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


def test_all_primary_views_render_without_data():
    app = _app()
    for view in ['Practice', 'Analysis', 'Timeline', 'Progress', 'Home']:
        app.button(key=f'nav_{view}').click().run()
        assert not app.exception
        assert app.session_state.view == view


def test_empty_states_link_back_to_practice():
    app = _app()
    app.button(key='nav_Analysis').click().run()
    app.button(key='empty_analysis').click().run()
    assert app.session_state.view == 'Practice'
