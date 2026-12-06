# Copyright (C) 2026 Kushagra Bhushan (github.com/Kushagratriest). Licensed under GPL-3.0-or-later; see LICENSE.
"""Platform-independent state: the focus timer, notices pushed by plugins, and quick notes.

Nothing here touches Windows or the network, so it is fully tested on any OS.
"""
import json
import os
import sys
import threading
import time
import uuid
from pathlib import Path

DEFAULT_MINUTES = 25


def data_dir():
    """Where notes and settings live: %APPDATA%\\DynamicIsland on Windows, ~/.config/dynamic-island
    elsewhere. Override with DYNAMIC_ISLAND_HOME."""
    if os.environ.get("DYNAMIC_ISLAND_HOME"):
        return Path(os.environ["DYNAMIC_ISLAND_HOME"])
    if sys.platform == "win32" and os.environ.get("APPDATA"):
        return Path(os.environ["APPDATA"]) / "DynamicIsland"
    return Path.home() / ".config" / "dynamic-island"


class FocusTimer:
    """A countdown that can be started, paused and finished. `clock` is injectable for tests."""

    def __init__(self, minutes=DEFAULT_MINUTES, clock=time.monotonic):
        self._clock = clock
        self.length = int(minutes * 60)
        self.title = "Focus"
        self.source = None          # None = built-in, else the plugin that set it
        self._left = self.length
        self._since = None          # clock() when last started, None while paused
        self._started = False       # started and not finished (a paused timer still shows)

    @property
    def running(self):
        return self._since is not None

    @property
    def remaining(self):
        left = self._left - (self._clock() - self._since if self.running else 0)
        if left <= 0 and self.running:
            self._left, self._since = 0, None
        return max(0, round(left))

    @property
    def active(self):
        return self._started

    def start(self):
        if not self.running:
            if self.remaining == 0:
                self._left = self.length
            self._since = self._clock()
            self._started = True

    def pause(self):
        if self.running:
            self._left = self.remaining
            self._since = None

    def finish(self):
        self._left, self._since, self._started = self.length, None, False
        self.title, self.source = "Focus", None

    def set_length(self, minutes):
        minutes = float(minutes)
        if not 1 <= minutes <= 600:
            raise ValueError("length must be between 1 and 600 minutes")
        self.length = int(minutes * 60)
        if not self.running:
            self._left = self.length

    def push(self, seconds, title="Focus", source=None):
        """Start a timer of `seconds` on behalf of a plugin."""
        seconds = int(seconds)
        if not 1 <= seconds <= 36000:
            raise ValueError("seconds must be between 1 and 36000")
        self.length = self._left = seconds
        self.title, self.source = str(title)[:80] or "Focus", source
        self._since = self._clock()
        self._started = True

    def state(self):
        if not self.active:
            return None
        return {"remaining": self.remaining, "length": self.length, "running": self.running,
                "title": self.title, "source": self.source}


class Notices:
    """A small queue of notices (title, body, icon, up to 2 actions); the island shows the oldest."""

    MAX = 20

    def __init__(self):
        self._items = []
        self._answers = {}
        self._lock = threading.Lock()

    def push(self, title, body="", icon="🔔", actions=(), source=None):
        title = str(title or "").strip()[:80]
        if not title:
            raise ValueError("title is required")
        actions = [str(a)[:20] for a in list(actions or [])[:2]]
        item = {"id": uuid.uuid4().hex[:12], "title": title, "body": str(body or "")[:200],
                "icon": str(icon or "🔔")[:4], "actions": actions, "source": source}
        with self._lock:
            self._items = (self._items + [item])[-self.MAX:]
        return item["id"]

    def current(self):
        with self._lock:
            return dict(self._items[0]) if self._items else None

    def answer(self, notice_id, action=None):
        with self._lock:
            self._items = [n for n in self._items if n["id"] != notice_id]
            self._answers[notice_id] = action
            if len(self._answers) > 100:
                self._answers.pop(next(iter(self._answers)))

    def answer_for(self, notice_id):
        """(answered, action) for a notice a plugin pushed."""
        with self._lock:
            if notice_id in self._answers:
                return True, self._answers[notice_id]
            return False, None


class Notes:
    """Quick notes captured with Ctrl+Space, kept in a local JSON file."""

    def __init__(self, path):
        self.path = Path(path)
        self._lock = threading.Lock()
        self.count = len(self.all())

    def all(self):
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []
        return data if isinstance(data, list) else []

    def add(self, text):
        text = str(text or "").strip()
        if not text:
            raise ValueError("empty note")
        note = {"text": text[:1000], "created": time.strftime("%Y-%m-%dT%H:%M:%S")}
        with self._lock:
            notes = self.all() + [note]
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(notes, ensure_ascii=False, indent=1), encoding="utf-8")
            os.replace(tmp, self.path)
            self.count = len(notes)
        return note


class Island:
    """Everything the island shows, shared by the window and the plugin API."""

    def __init__(self, home=None, clock=time.monotonic):
        self.home = Path(home) if home else data_dir()
        self.timer = FocusTimer(clock=clock)
        self.notices = Notices()
        self.notes = Notes(self.home / "notes.json")
        self.lock = threading.Lock()

    def state(self):
        with self.lock:
            return {"timer": self.timer.state(), "notice": self.notices.current(),
                    "length_min": self.timer.length // 60, "notes": self.notes.count}
