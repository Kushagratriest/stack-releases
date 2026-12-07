# Copyright (C) 2026 Kushagra Bhushan (github.com/Kushagratriest). Licensed under GPL-3.0-or-later; see LICENSE.
"""The island window: a frameless, transparent, always-on-top pywebview window at the top centre
of the primary monitor, plus the js_api it needs for what a page can't do (media session, native
window size, global Ctrl+Space).

Everything Windows-specific is imported inside functions so this module imports on macOS.
"""
import asyncio
import base64
import sys
import threading
from datetime import datetime, timezone

INITIAL_SIZE = (260, 56)
HOTKEY_ID = 0x4449      # "DI"


def island_frame(work_area, width, height):
    """(x, y, w, h) of a window `width` x `height`, centred horizontally at the top of `work_area`
    = (left, top, right, bottom). The size is clamped to the work area."""
    left, top, right, bottom = work_area
    w = max(1, min(int(width), right - left))
    h = max(1, min(int(height), bottom - top))
    x = left + (right - left - w) // 2
    return x, top, w, h


def _work_area():
    """Primary monitor work area (excludes the taskbar) in logical pixels, as pywebview expects."""
    import ctypes
    from ctypes import wintypes
    rect = wintypes.RECT()
    ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rect), 0)  # SPI_GETWORKAREA
    scale = ctypes.windll.user32.GetDpiForSystem() / 96 or 1
    return tuple(round(v / scale) for v in (rect.left, rect.top, rect.right, rect.bottom))


# Colour the island window is keyed out with (see _make_see_through). Near-black, so the pill's
# anti-aliased black edges blend into it without a visible fringe.
KEY_RGB = (1, 2, 3)


def region_rects(shapes, scale):
    """CSS-pixel shapes [x, y, w, h, radius] -> physical (x1, y1, x2, y2, ellipse) for
    CreateRoundRectRgn. Bad entries are skipped."""
    out = []
    for shape in shapes or []:
        try:
            x, y, w, h, r = (float(v) for v in shape)
        except (TypeError, ValueError):
            continue
        if w <= 0 or h <= 0:
            continue
        r = max(0.0, min(r, w / 2, h / 2))
        out.append((round(x * scale), round(y * scale), round((x + w) * scale) + 1,
                    round((y + h) * scale) + 1, round(2 * r * scale)))
    return out


def _hwnd(window):
    try:
        return window.native.Handle.ToInt64()  # pywebview's WinForms Form
    except AttributeError:
        return None


def _win32():
    """Private user32/gdi32 handles with argtypes set, so 64-bit handles are not truncated. Private
    so the prototypes don't leak into pywebview, which calls the shared windll functions."""
    import ctypes
    from ctypes import wintypes
    u, g = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
    u.GetDpiForWindow.argtypes, u.GetDpiForWindow.restype = [wintypes.HWND], wintypes.UINT
    u.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND] + [ctypes.c_int] * 4 + [wintypes.UINT]
    u.SetWindowPos.restype = wintypes.BOOL
    u.SetWindowRgn.argtypes, u.SetWindowRgn.restype = [wintypes.HWND, wintypes.HRGN, wintypes.BOOL], ctypes.c_int
    g.CreateRoundRectRgn.argtypes = [ctypes.c_int] * 6
    g.CreateRoundRectRgn.restype = wintypes.HRGN
    g.CombineRgn.argtypes = [wintypes.HRGN] * 3 + [ctypes.c_int]
    g.DeleteObject.argtypes = [wintypes.HGDIOBJ]
    return u, g


def _place(window, x, y, w, h, shapes):
    """Move/size the window (logical px) and clip it to the island's shapes, so nothing outside the
    pill is drawn or catches clicks — even where WebView2 transparency does not reach."""
    hwnd = _hwnd(window)
    if not hwnd:
        return
    u, g = _win32()
    scale = (u.GetDpiForWindow(hwnd) or 96) / 96
    SWP_NOZORDER, SWP_NOACTIVATE = 0x0004, 0x0010
    u.SetWindowPos(hwnd, None, round(x * scale), round(y * scale), round(w * scale), round(h * scale),
                   SWP_NOZORDER | SWP_NOACTIVATE)
    rects = region_rects(shapes, scale)
    if not rects:
        return
    rgn = g.CreateRoundRectRgn(*rects[0], rects[0][4])
    for r in rects[1:]:
        part = g.CreateRoundRectRgn(*r, r[4])
        g.CombineRgn(rgn, rgn, part, 2)  # RGN_OR
        g.DeleteObject(part)
    if not u.SetWindowRgn(hwnd, rgn, True):  # on success the system owns rgn
        g.DeleteObject(rgn)


def _make_see_through(window):
    """pywebview makes the page transparent but leaves the WinForms Form painting its default grey
    background. Paint the form a key colour and tell Windows to drop that colour: everything around
    the pill becomes invisible and click-through."""
    form = getattr(window, "native", None)
    if form is None:
        return
    try:
        from System import Action
        from System.Drawing import Color

        def apply():
            key = Color.FromArgb(*KEY_RGB)
            form.BackColor = key
            form.TransparencyKey = key
        if form.InvokeRequired:
            form.Invoke(Action(apply))
        else:
            apply()
    except Exception:  # never take the island down over cosmetics; the region still clips it
        pass


class _Media:
    """GlobalSystemMediaTransportControls (any player) on a private asyncio loop thread."""

    def __init__(self):
        self._loop = asyncio.new_event_loop()
        threading.Thread(target=self._loop.run_forever, daemon=True, name="island-media").start()
        self._manager = None
        self._thumb_key = None
        self._thumb = ""

    def run(self, coro, timeout=3):
        return asyncio.run_coroutine_threadsafe(coro, self._loop).result(timeout)

    async def _session(self):
        from winsdk.windows.media.control import (
            GlobalSystemMediaTransportControlsSessionManager as Manager)
        if self._manager is None:
            self._manager = await Manager.request_async()
        return self._manager.get_current_session()

    async def info(self):
        from winsdk.windows.media.control import (
            GlobalSystemMediaTransportControlsSessionPlaybackStatus as Status)
        session = await self._session()
        if session is None:
            return {}
        props = await session.try_get_media_properties_async()
        playing = session.get_playback_info().playback_status == Status.PLAYING
        timeline = session.get_timeline_properties()
        position = timeline.position.total_seconds()
        duration = (timeline.end_time - timeline.start_time).total_seconds()
        if playing and timeline.last_updated_time.year > 1601:
            # Players report position only on change; extrapolate from the last report.
            position += (datetime.now(timezone.utc) - timeline.last_updated_time).total_seconds()
        if duration > 0:
            position = min(max(position, 0.0), duration)
        key = (props.title, props.artist, props.album_title)
        if key != self._thumb_key:
            self._thumb_key = key
            self._thumb = await self._thumbnail(props.thumbnail)
        return {"title": props.title or "", "artist": props.artist or "",
                "app": _app_name(session.source_app_user_model_id or ""),
                "playing": playing, "position": round(position, 1),
                "duration": round(max(duration, 0.0), 1), "thumbnail": self._thumb}

    @staticmethod
    async def _thumbnail(ref):
        if ref is None:
            return ""
        from winsdk.windows.storage.streams import DataReader
        stream = await ref.open_read_async()
        size = stream.size
        if not size:
            return ""
        reader = DataReader(stream.get_input_stream_at(0))
        await reader.load_async(size)
        data = bytearray(size)
        reader.read_bytes(data)
        mime = stream.content_type or "image/png"
        return f"data:{mime};base64,{base64.b64encode(bytes(data)).decode()}"

    async def control(self, action):
        session = await self._session()
        if session is None:
            return False
        call = {"play_pause": session.try_toggle_play_pause_async,
                "next": session.try_skip_next_async,
                "previous": session.try_skip_previous_async}[action]
        return bool(await call())


def _app_name(aumid):
    """'Spotify.exe' / 'SpotifyAB.SpotifyMusic_zpdnekdrzrea0!Spotify' → 'Spotify'."""
    name = aumid.split("!")[-1].rsplit("\\", 1)[-1]
    if name.lower().endswith(".exe"):
        name = name[:-4]
    name = name.split("_")[0].split(".")[-1]
    return {"msedge": "Edge", "chrome": "Chrome", "firefox": "Firefox"}.get(name.lower(), name)


class IslandApi:
    """pywebview js_api for island.html. Private attributes are not exposed to JS."""

    def __init__(self, island):
        self._window = None
        self._island = island
        self._media = _Media() if sys.platform == "win32" else None

    def state(self):
        return self._island.state()

    def timer(self, op, minutes=None):
        """op: start | pause | finish | length (with `minutes`)."""
        t = self._island.timer
        with self._island.lock:
            if op == "start":
                t.start()
            elif op == "pause":
                t.pause()
            elif op == "finish":
                t.finish()
            elif op == "length":
                t.set_length(minutes)
            else:
                raise ValueError(f"unknown timer op {op!r}")
        return self._island.state()

    def add_note(self, text):
        return self._island.notes.add(text)

    def answer_notice(self, notice_id, action=None):
        self._island.notices.answer(notice_id, action)

    def bind(self, window):
        self._window = window

    def media(self):
        if self._media is None:
            return {}
        try:
            return self._media.run(self._media.info())
        except Exception:  # no session / player went away mid-call: show nothing this tick
            return {}

    def media_control(self, action):
        if self._media is None or action not in ("play_pause", "next", "previous"):
            return False
        try:
            return self._media.run(self._media.control(action))
        except Exception:
            return False

    def resize(self, width, height, shapes=None):
        """Native window = (width, height) at the top centre; `shapes` = the visible island parts as
        [x, y, w, h, radius] in page pixels, used to clip the window."""
        if self._window is None or sys.platform != "win32":
            return
        x, y, w, h = island_frame(_work_area(), width, height)
        try:
            _place(self._window, x, y, w, h, shapes)
        except Exception:
            self._window.resize(w, h)
            self._window.move(x, y)


def _bring_to_front(window):
    """Give the island keyboard focus so the capture field can be typed into. Windows lets the
    process that received a hotkey take the foreground."""
    import ctypes
    from ctypes import wintypes
    hwnd = _hwnd(window)
    if not hwnd:
        return
    u = ctypes.WinDLL("user32")
    u.SetForegroundWindow.argtypes = [wintypes.HWND]
    u.SetForegroundWindow(hwnd)


def _hotkey_loop(window):
    """Ctrl+Space anywhere → open the capture field. Needs its own thread: RegisterHotKey posts
    WM_HOTKEY to the registering thread's message queue."""
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    MOD_CONTROL, MOD_NOREPEAT, VK_SPACE, WM_HOTKEY = 0x0002, 0x4000, 0x20, 0x0312
    if not user32.RegisterHotKey(None, HOTKEY_ID, MOD_CONTROL | MOD_NOREPEAT, VK_SPACE):
        return  # another app owns Ctrl+Space; the page's own keydown handler still works
    msg = wintypes.MSG()
    while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        if msg.message == WM_HOTKEY and msg.wParam == HOTKEY_ID:
            try:
                _bring_to_front(window)
                window.evaluate_js("window.openCapture && window.openCapture()")
            except Exception:  # page reloading: keep the hotkey thread alive
                pass


def create_island_window(webview, url, island, html=None):
    """Create (not start) the island window for `island` (a core.Island)."""
    api = IslandApi(island)
    w, h = INITIAL_SIZE
    kwargs = {}
    if sys.platform == "win32":
        x, y, w, h = island_frame(_work_area(), w, h)
        kwargs = {"x": x, "y": y}
    window = webview.create_window(
        "Dynamic Island", url, html=html, js_api=api, width=w, height=h, frameless=True, on_top=True,
        transparent=True, easy_drag=False, resizable=False, focus=True, **kwargs)
    api.bind(window)
    if sys.platform == "win32":
        events = getattr(window, "events", None)
        if events is not None:
            events.shown += lambda *a: _make_see_through(window)
            events.loaded += lambda *a: _make_see_through(window)
        threading.Thread(target=_hotkey_loop, args=(window,), daemon=True,
                         name="island-hotkey").start()
    return window
