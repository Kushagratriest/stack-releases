# Copyright (C) 2026 Kushagra Bhushan (github.com/Kushagratriest). Licensed under GPL-3.0-or-later; see LICENSE.
"""Push a timer and a notice to a running Dynamic Island from any Python script (stdlib only)."""
import http.client
import json
import os
import sys
from pathlib import Path

home = Path(os.environ.get("APPDATA", Path.home() / ".config")) / ("DynamicIsland" if sys.platform == "win32" else "dynamic-island")
info = json.loads((home / "plugin.json").read_text())


def call(method, path, body=None):
    conn = http.client.HTTPConnection("127.0.0.1", info["port"], timeout=5)
    conn.request(method, path, json.dumps(body) if body is not None else None,
                 {"Authorization": f"Bearer {info['token']}", "Content-Type": "application/json"})
    return json.loads(conn.getresponse().read())


call("POST", "/v1/timer", {"seconds": 300, "title": "Tea is brewing", "source": "kettle"})
print(call("POST", "/v1/notice", {"title": "Hello from a plugin", "body": "Timer started for 5 minutes",
                                  "icon": "🍵", "actions": ["OK"]}))
