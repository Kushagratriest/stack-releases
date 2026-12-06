# Copyright (C) 2026 Kushagra Bhushan (github.com/Kushagratriest). Licensed under GPL-3.0-or-later; see LICENSE.
import http.client
import json
import os
import sys

import pytest

from dynamic_island.core import Island
from dynamic_island.plugin_api import HOST, PluginServer


@pytest.fixture
def server(tmp_path):
    s = PluginServer(Island(home=tmp_path)).start()
    yield s
    s.stop()


def call(server, method, path, body=None, token=None, headers=None):
    conn = http.client.HTTPConnection(HOST, server.port, timeout=5)
    h = {"Authorization": f"Bearer {server.token if token is None else token}"}
    h.update(headers or {})
    conn.request(method, path, json.dumps(body) if body is not None else None, h)
    r = conn.getresponse()
    return r.status, json.loads(r.read() or b"{}")


def test_binds_loopback_only(server):
    assert server.httpd.server_address[0] == "127.0.0.1"


def test_writes_private_info_file(server):
    info = json.loads(server.info_path.read_text())
    assert info == {"port": server.port, "token": server.token} and len(server.token) >= 32
    if sys.platform != "win32":
        assert oct(os.stat(server.info_path).st_mode & 0o777) == "0o600"


def test_rejects_missing_or_wrong_token(server):
    assert call(server, "GET", "/v1/state", token="")[0] == 401
    assert call(server, "GET", "/v1/state", token="nope")[0] == 401


def test_rejects_browser_origin_and_foreign_host(server):
    assert call(server, "GET", "/v1/state", headers={"Origin": "null"})[0] == 403
    assert call(server, "GET", "/v1/state", headers={"Host": "evil.example"})[0] == 403


def test_push_timer_and_stop(server):
    assert call(server, "POST", "/v1/timer", {"seconds": 120, "title": "Build", "source": "ci"})[0] == 200
    code, state = call(server, "GET", "/v1/state")
    assert state["timer"]["title"] == "Build" and state["timer"]["source"] == "ci"
    call(server, "POST", "/v1/timer/stop", {})
    assert call(server, "GET", "/v1/state")[1]["timer"] is None


def test_notice_roundtrip(server):
    code, body = call(server, "POST", "/v1/notice", {"title": "Hi", "actions": ["OK"]})
    assert code == 200
    assert call(server, "GET", f"/v1/notice/{body['id']}")[1] == {"answered": False, "action": None}


def test_bad_input_is_400(server):
    assert call(server, "POST", "/v1/timer", {"seconds": -1})[0] == 400
    assert call(server, "POST", "/v1/notice", {"title": ""})[0] == 400
    assert call(server, "POST", "/v1/notice", [1, 2])[0] == 400
    assert call(server, "POST", "/v1/nope", {})[0] == 404


def test_stop_removes_info_file(tmp_path):
    s = PluginServer(Island(home=tmp_path)).start()
    s.stop()
    assert not s.info_path.exists()
