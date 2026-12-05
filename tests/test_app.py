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
