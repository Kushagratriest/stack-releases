# Copyright (C) 2026 Kushagra Bhushan (github.com/Kushagratriest). Licensed under GPL-3.0-or-later; see LICENSE.
import json

import pytest

from dynamic_island.core import FocusTimer, Island, Notes, Notices


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


def test_timer_idle_has_no_state():
    assert FocusTimer().state() is None


def test_timer_counts_down_pauses_and_resumes():
    c = Clock()
    t = FocusTimer(minutes=1, clock=c)
    t.start()
    c.t += 20
    assert t.state()["remaining"] == 40 and t.running
    t.pause()
    c.t += 100
    assert t.remaining == 40 and not t.running and t.active
    t.start()
    c.t += 10
    assert t.remaining == 30


def test_timer_stops_at_zero_and_restarts_full():
    c = Clock()
    t = FocusTimer(minutes=1, clock=c)
    t.start()
    c.t += 999
    assert t.remaining == 0 and not t.running
    t.start()
    assert t.remaining == 60


def test_finish_resets():
    c = Clock()
    t = FocusTimer(minutes=1, clock=c)
    t.push(30, "Build", "ci")
    t.finish()
    assert t.state() is None and t.title == "Focus" and t.source is None


def test_set_length_validates():
    t = FocusTimer()
    t.set_length(50)
    assert t.remaining == 3000
    with pytest.raises(ValueError):
        t.set_length(0)


def test_push_timer_from_plugin():
    c = Clock()
    t = FocusTimer(clock=c)
    t.push(90, "Deploy", "ci")
    assert t.state() == {"remaining": 90, "length": 90, "running": True, "title": "Deploy", "source": "ci"}
    with pytest.raises(ValueError):
        t.push(0)


def test_notices_queue_and_answers():
    n = Notices()
    with pytest.raises(ValueError):
        n.push("")
    a = n.push("One", actions=["No", "Yes", "Extra"])
    n.push("Two")
    assert n.current()["title"] == "One" and n.current()["actions"] == ["No", "Yes"]
    assert n.answer_for(a) == (False, None)
    n.answer(a, "Yes")
    assert n.answer_for(a) == (True, "Yes") and n.current()["title"] == "Two"


def test_notes_roundtrip(tmp_path):
    notes = Notes(tmp_path / "sub" / "notes.json")
    assert notes.all() == [] and notes.count == 0
    notes.add("  hello  ")
    assert notes.all()[0]["text"] == "hello" and notes.count == 1
    assert json.loads((tmp_path / "sub" / "notes.json").read_text())[0]["text"] == "hello"
    with pytest.raises(ValueError):
        notes.add("   ")


def test_notes_ignores_corrupt_file(tmp_path):
    (tmp_path / "notes.json").write_text("{not json")
    assert Notes(tmp_path / "notes.json").all() == []


def test_island_state(tmp_path):
    s = Island(home=tmp_path).state()
    assert s == {"timer": None, "notice": None, "length_min": 25, "notes": 0}
