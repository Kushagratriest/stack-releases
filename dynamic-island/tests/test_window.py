# Copyright (C) 2026 Kushagra Bhushan (github.com/Kushagratriest). Licensed under GPL-3.0-or-later; see LICENSE.
import pytest

from dynamic_island import window
from dynamic_island.app import page_path, parse_args
from dynamic_island.core import Island
from dynamic_island.window import IslandApi, _app_name, island_frame


def test_media_is_empty_off_windows(tmp_path, monkeypatch):
    monkeypatch.setattr(window.sys, "platform", "darwin")
    api = IslandApi(Island(home=tmp_path))
    assert api.media() == {}
    assert api.media_control("next") is False
    api.resize(400, 200)  # no window, not Windows: a no-op, not an error


def test_frame_centres_at_top_of_work_area():
    assert island_frame((0, 0, 1920, 1032), 260, 56) == (830, 0, 260, 56)


def test_frame_respects_offset_work_area():
    assert island_frame((100, 48, 1380, 800), 464, 177) == (508, 48, 464, 177)


def test_frame_clamps_to_work_area():
    assert island_frame((0, 0, 300, 100), 500, 400) == (0, 0, 300, 100)


def test_app_name():
    assert _app_name("Spotify.exe") == "Spotify"
    assert _app_name("SpotifyAB.SpotifyMusic_zpdnekdrzrea0!Spotify") == "Spotify"
    assert _app_name("MSEdge") == "Edge"


def test_api_timer_and_notes(tmp_path):
    api = IslandApi(Island(home=tmp_path))
    assert api.timer("length", 30)["length_min"] == 30
    assert api.timer("start")["timer"]["running"] is True
    assert api.timer("pause")["timer"]["running"] is False
    assert api.timer("finish")["timer"] is None
    with pytest.raises(ValueError):
        api.timer("explode")
    api.add_note("buy milk")
    assert api.state()["notes"] == 1


def test_api_answers_notice(tmp_path):
    island = Island(home=tmp_path)
    nid = island.notices.push("Hi", actions=["OK"])
    IslandApi(island).answer_notice(nid, "OK")
    assert island.notices.answer_for(nid) == (True, "OK") and island.state()["notice"] is None


def test_create_window_options(tmp_path, monkeypatch):
    monkeypatch.setattr(window.sys, "platform", "darwin")
    calls = {}

    class FakeWebview:
        def create_window(self, title, url, **kw):
            calls.update(kw, url=url, title=title)
            return object()

    window.create_island_window(FakeWebview(), "file:///island.html", Island(home=tmp_path))
    assert calls["frameless"] and calls["on_top"] and calls["transparent"]
    assert calls["easy_drag"] is False and calls["title"] == "Dynamic Island"
    assert (calls["width"], calls["height"]) == (260, 56)
    assert isinstance(calls["js_api"], IslandApi)


def test_page_ships_with_package():
    html = page_path().read_text(encoding="utf-8")
    assert "pywebview" in html and "/api/" not in html


def test_args():
    a = parse_args(["--minutes", "50", "--no-plugins"])
    assert a.minutes == 50 and a.no_plugins


def test_region_rects_scale_and_clamp():
    from dynamic_island.window import region_rects
    assert region_rects([[32, 12, 196, 37, 999]], 1.5) == [(48, 18, 343, 75, 56)]
    assert region_rects([[0, 0, 0, 10, 2], ["x"], None, [1, 2, 3]], 1) == []


def test_page_html_injects_query():
    from dynamic_island.app import page_html
    html = page_html("app=1")
    assert "window.ISLAND_QUERY = 'app=1';" in html and html.index("ISLAND_QUERY") < html.index("<style>")
