from pathlib import Path
from streamlit.testing.v1 import AppTest


def test_all_primary_views_render_without_data():
    app=AppTest.from_file(Path(__file__).parents[1] / 'app.py',default_timeout=30).run()
    assert not app.exception
    for view in ['Analysis','Timeline','Progress']:
        app.radio[0].set_value(view).run()
        assert not app.exception
