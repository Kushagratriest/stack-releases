# Copyright (C) 2026 Kushagra Bhushan (github.com/Kushagratriest). Licensed under GPL-3.0-or-later; see LICENSE.
"""Windows-only smoke test: open the real island window (demo mode) over a bright magenta window and
screenshot the screen. Fails if anything around the pill is not see-through (the "grey box" bug) or
if the pill itself is not drawn. Run on a Windows desktop or the windows-latest CI runner:

    python -m scripts.island_smoke out_dir
"""
import ctypes
import json
import sys
import time
from ctypes import wintypes
from pathlib import Path

import webview
from PIL import ImageGrab

from dynamic_island import window as island
from dynamic_island.core import Island

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "smoke")
OUT.mkdir(parents=True, exist_ok=True)
PAGE = (Path(island.__file__).parent / "web" / "island.html").as_uri() + "?demo=both"
MAGENTA = "#ff00ff"


def rect(window):
    r = wintypes.RECT()
    u = ctypes.WinDLL("user32")
    u.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    u.GetWindowRect(island._hwnd(window), ctypes.byref(r))
    return r.left, r.top, r.right, r.bottom


def is_magenta(px):
    r, g, b = px[:3]
    return r > 200 and g < 80 and b > 200


def run(bg, win):
    results, ok = [], True
    for name, wait in (("compact", 6), ("card", 7)):
        time.sleep(wait)  # the demo shows timer + music first, then a notification card
        img = ImageGrab.grab(all_screens=True)
        img.save(OUT / f"{name}.png")
        left, top, right, bottom = rect(win)
        cx = (left + right) // 2
        corners = [(left + 2, top + 2), (right - 3, top + 2), (left + 2, bottom - 3), (right - 3, bottom - 3)]
        corner_px = [img.getpixel(p) for p in corners]
        pill_px = img.getpixel((cx, top + 30))
        see_through = all(is_magenta(p) for p in corner_px)
        pill_drawn = max(pill_px[:3]) < 60
        results.append({"state": name, "window": [left, top, right, bottom], "corners": corner_px,
                        "pill_centre": pill_px, "see_through": see_through, "pill_drawn": pill_drawn})
        ok = ok and see_through and pill_drawn
    (OUT / "result.json").write_text(json.dumps(results, indent=1))
    print(json.dumps(results, indent=1))
    (OUT / ("PASS" if ok else "FAIL")).write_text("")
    win.destroy()
    bg.destroy()


if __name__ == "__main__":
    screen = webview.screens[0]
    bg = webview.create_window("smoke-bg", html=f"<body style='margin:0;background:{MAGENTA}'></body>",
                               width=screen.width, height=420, x=0, y=0, frameless=True)
    win = island.create_island_window(webview, PAGE, Island(home=OUT / "home"))
    webview.start(run, (bg, win))
    sys.exit(0 if (OUT / "PASS").exists() else 1)
