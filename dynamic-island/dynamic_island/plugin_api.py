# Copyright (C) 2026 Kushagra Bhushan (github.com/Kushagratriest). Licensed under GPL-3.0-or-later; see LICENSE.
"""Optional local plugin API so other apps can push a timer or a notice to the island.

Security model:
- binds to 127.0.0.1 only (never 0.0.0.0), on a random free port by default;
- every request needs `Authorization: Bearer <token>`; the token is random per run and written,
  with the port, to plugin.json in the data folder (readable only by the current user);
- requests carrying an Origin header (i.e. from a web page) are refused, and the Host header must
  be a loopback name, so websites cannot reach the API through the browser (CSRF / DNS rebinding);
- bodies are capped at 8 KB and every field is length-limited by core.py.
"""
import hmac
import json
import os
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST = "127.0.0.1"
MAX_BODY = 8192
_LOOPBACK = {"127.0.0.1", "localhost"}


def _handler(island, token):
    class Handler(BaseHTTPRequestHandler):
        server_version = "DynamicIsland"
        sys_version = ""

        def log_message(self, *args):  # keep the console quiet
            pass

        def _send(self, code, payload):
            body = json.dumps(payload).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _allowed(self):
            host = (self.headers.get("Host") or "").rsplit(":", 1)[0].strip("[]")
            if host not in _LOOPBACK or self.headers.get("Origin"):
                self._send(403, {"error": "forbidden"})
                return False
            auth = self.headers.get("Authorization") or ""
            given = auth[7:] if auth.startswith("Bearer ") else ""
            if not hmac.compare_digest(given.encode(), token.encode()):
                self._send(401, {"error": "bad or missing token"})
                return False
            return True

        def _json(self):
            n = int(self.headers.get("Content-Length") or 0)
            if n > MAX_BODY:
                raise ValueError("body too large")
            data = json.loads(self.rfile.read(n) or b"{}")
            if not isinstance(data, dict):
                raise ValueError("body must be a JSON object")
            return data

        def do_GET(self):
            if not self._allowed():
                return
            if self.path == "/v1/state":
                return self._send(200, island.state())
            if self.path.startswith("/v1/notice/"):
                answered, action = island.notices.answer_for(self.path.rsplit("/", 1)[-1])
                return self._send(200, {"answered": answered, "action": action})
            self._send(404, {"error": "not found"})

        def do_POST(self):
            if not self._allowed():
                return
            try:
                data = self._json()
                source = str(data.get("source") or "plugin")[:40]
                if self.path == "/v1/timer":
                    with island.lock:
                        island.timer.push(data.get("seconds", 0), data.get("title") or "Focus", source)
                    return self._send(200, {"ok": True})
                if self.path == "/v1/timer/stop":
                    with island.lock:
                        island.timer.finish()
                    return self._send(200, {"ok": True})
                if self.path == "/v1/notice":
                    nid = island.notices.push(data.get("title"), data.get("body"), data.get("icon"),
                                              data.get("actions"), source)
                    return self._send(200, {"id": nid})
                self._send(404, {"error": "not found"})
            except (ValueError, TypeError) as e:
                self._send(400, {"error": str(e)})

    return Handler


class PluginServer:
    def __init__(self, island, port=0, token=None):
        self.token = token or secrets.token_urlsafe(32)
        self.httpd = ThreadingHTTPServer((HOST, port), _handler(island, self.token))
        self.port = self.httpd.server_address[1]
        self.info_path = island.home / "plugin.json"

    def start(self):
        self.info_path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(self.info_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            json.dump({"port": self.port, "token": self.token}, f)
        threading.Thread(target=self.httpd.serve_forever, daemon=True, name="island-plugins").start()
        return self

    def stop(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        try:
            self.info_path.unlink()
        except OSError:
            pass
