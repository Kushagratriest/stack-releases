# Copyright (C) 2026 Kushagra Bhushan (github.com/Kushagratriest). Licensed under GPL-3.0-or-later; see LICENSE.
"""Launcher: `python -m dynamic_island [--no-plugins] [--minutes N]`."""
import argparse
import sys
from pathlib import Path

from dynamic_island import __version__
from dynamic_island.core import Island

WEB = Path(__file__).parent / "web"   # also right inside a PyInstaller bundle


def page_path():
    return WEB / "island.html"


def page_html(query=""):
    """The island page with its query injected. Loaded as HTML, not a file:// URL: pywebview
    mishandles file URLs with a query string on Windows (the window shows "file not found")."""
    html = page_path().read_text(encoding="utf-8")
    return html.replace("<head>", f"<head><script>window.ISLAND_QUERY = {query!r};</script>", 1)


def parse_args(argv=None):
    p = argparse.ArgumentParser(prog="dynamic-island", description="A Dynamic Island for Windows 11.")
    p.add_argument("--minutes", type=float, default=25, help="focus timer length (default 25)")
    p.add_argument("--no-plugins", action="store_true", help="do not start the local plugin API")
    p.add_argument("--plugin-port", type=int, default=0, help="plugin API port (default: random)")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    import webview  # imported late so --help works without pywebview installed
    from dynamic_island.window import create_island_window

    island = Island()
    island.timer.set_length(args.minutes)
    server = None
    if not args.no_plugins:
        from dynamic_island.plugin_api import PluginServer
        server = PluginServer(island, port=args.plugin_port).start()
    create_island_window(webview, None, island, html=page_html("app=1"))
    try:
        webview.start()
    finally:
        if server:
            server.stop()


if __name__ == "__main__":
    main()
