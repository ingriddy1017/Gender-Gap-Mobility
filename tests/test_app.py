"""Every dashboard renders, under several outcome and race settings, without an exception."""
import pytest

st_testing = pytest.importorskip("streamlit.testing.v1")
APP = "../app/streamlit_app.py"
PAGES = ["overview", "gap", "precision", "shock", "visibility", "regression", "explorer", "memo"]
SETTINGS = [("kfr", "pooled"), ("kfr", "black"), ("kir", "pooled"), ("working", "black"), ("married", "white"),
            ("jail", "hisp")]


def open_page(monkeypatch, page: str, outcome: str = "kfr", race: str = "pooled"):
    monkeypatch.setenv("MOBILITYGAP_START_PAGE", page)
    at = st_testing.AppTest.from_file(APP, default_timeout=300)
    at.query_params.update({"outcome": outcome, "race": race})
    return at.run()


@pytest.mark.parametrize("page", PAGES)
def test_every_page_renders(monkeypatch, page):
    at = open_page(monkeypatch, page)
    assert not at.exception, at.exception
    assert at.markdown, "page drew nothing"


@pytest.mark.parametrize("page", PAGES)
@pytest.mark.parametrize("outcome,race", SETTINGS[1:])
def test_pages_under_other_settings(monkeypatch, page, outcome, race):
    at = open_page(monkeypatch, page, outcome, race)
    assert not at.exception, at.exception
    assert at.radio("outcome").value == outcome and at.selectbox("race").value == race


def test_default_headline_numbers(monkeypatch):
    at = open_page(monkeypatch, "overview")
    m = {x.label: x.value for x in at.metric}
    assert m["Counties compared"] == "3,120"
    assert m["Counties where girls do better"] == "81%"
    assert m["Average gap, per county"] == "-1.8 pts"
    assert m["Average gap, per child"] == "-2.9 pts"


def test_settings_reach_the_url(monkeypatch):
    at = open_page(monkeypatch, "overview")
    at.radio("outcome").set_value("jail").run()
    v = at.query_params.get("outcome")
    assert (v[0] if isinstance(v, list) else v) == "jail"


def test_explorer_rank_reads_the_right_way(monkeypatch):
    # Prince George's has one of the largest girls-ahead gaps, so it must rank near the top, not the bottom.
    at = open_page(monkeypatch, "explorer")
    text = " ".join(m.value for m in at.markdown)
    assert "**3 of 3,120**" in text and "more in girls' favour than **99.9%**" in text


def test_app_recovers_from_a_stale_module(monkeypatch):
    # Streamlit Cloud keeps modules in memory across a redeploy. A stale `ui` without the new helpers must be reloaded.
    import sys
    import types
    import ui as real_ui
    stale = types.ModuleType("ui")
    stale.__file__ = real_ui.__file__
    monkeypatch.setitem(sys.modules, "ui", stale)
    at = open_page(monkeypatch, "overview")
    assert not at.exception, at.exception
    assert hasattr(sys.modules["ui"], "favour_words")
