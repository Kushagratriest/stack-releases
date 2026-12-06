<div align="center">

# Dynamic Island for Windows

**An iPhone-style Dynamic Island that lives at the top of your Windows 11 screen.**
Focus timer · now playing with cover art · Ctrl+Space quick notes · a tiny plugin API.

<img src="docs/demo.gif" alt="The island: compact timer, timer card, music bubble, music card with cover art, quick note and a notification" width="560">

[![island tests](https://github.com/Kushagratriest/stack-releases/actions/workflows/island-tests.yml/badge.svg)](https://github.com/Kushagratriest/stack-releases/actions/workflows/island-tests.yml)
![license](https://img.shields.io/badge/license-GPL--3.0-blue)

**Part of [Stack](https://github.com/Kushagratriest/stack-releases) — the full version is wired into your study plan and your AI agents.**

</div>

## What it is

A small, frameless, always-on-top black pill centred at the top of your primary monitor. It stays
out of the way until something is happening, then springs open:

| State | What you see |
| --- | --- |
| **Idle** | "Ready to focus" and your timer length. Click to open the timer. |
| **Timer** | A progress ring and the time left. Hover for a card with pause / resume / finish. |
| **Music** | Cover art and a live waveform for whatever is playing — Spotify, YouTube in Edge or Chrome, Apple Music, VLC… Hover for title, artist, a scrubber and ⏮ ⏯ ⏭. |
| **Timer + music** | The timer pill plus a round album-cover bubble beside it. |
| **Quick note** | Press **Ctrl+Space** anywhere, type, hit Enter. Saved to a local JSON file. |
| **Notification** | Any app can push a notice with up to two buttons through the plugin API. |

The window only ever takes up the space the island needs (it grows before an animation and shrinks
after), so it never blocks clicks to the apps beneath it.

## Install

**Portable exe** — grab `DynamicIsland.exe` from the
[island releases](https://github.com/Kushagratriest/stack-releases/releases?q=island&expanded=true) and run it.
No installer, nothing written outside `%APPDATA%\DynamicIsland`. (It's unsigned, so SmartScreen may
ask you to confirm once; `SHA256SUMS.txt` sits next to it.)

**From source** (Python 3.10+, Windows 10/11 with the WebView2 runtime, which Windows 11 ships with):

```bash
git clone https://github.com/Kushagratriest/stack-releases.git
```

```bash
cd stack-releases/dynamic-island && pip install -e .
```

```bash
python -m dynamic_island
```

Options: `--minutes 50` (timer length), `--no-plugins` (don't start the plugin API),
`--plugin-port 4777` (fixed instead of random port).

**Just want to look?** Open `dynamic_island/web/island.html` in any browser — without the Python side
it runs a self-contained demo. Add `?demo=music` (or `compact`, `timer`, `both`, `cap`, `note`) to
freeze a single state.

## How it works

```
dynamic_island/
  app.py         launcher: parses args, starts the plugin API, opens the window
  window.py      pywebview window + js_api: media session, native resize, global Ctrl+Space
  core.py        focus timer, notice queue, notes store (pure Python, no Windows imports)
  plugin_api.py  optional localhost HTTP API
  web/island.html  the whole UI: one HTML file, no build step, no framework
```

- **Window.** [pywebview](https://pywebview.flowrl.com/) opens a frameless, transparent, always-on-top
  WebView2 window. The page tells Python how big the island currently is; Python centres the window
  on the monitor's *work area* (so a top taskbar is respected) and resizes it.
- **Media session.** Windows exposes the currently playing media of every app through
  `GlobalSystemMediaTransportControlsSessionManager` — the same API behind the volume flyout. The
  island reads it via [`winsdk`](https://pypi.org/project/winsdk/) on a private asyncio thread:
  title, artist, playback status, timeline and the thumbnail stream (sent to the page as a `data:`
  URI, only re-read when the track changes). Players report their position only when it changes, so
  the island extrapolates from the last report while playing. ⏮ ⏯ ⏭ call the session's
  `try_skip_previous_async` / `try_toggle_play_pause_async` / `try_skip_next_async`. No player
  plugins, no Spotify login, no network.
- **Ctrl+Space.** `RegisterHotKey` on a dedicated thread; on `WM_HOTKEY` the island takes focus and
  opens the note field. If another app already owns Ctrl+Space the island just skips it.
- **Notes** are appended to `%APPDATA%\DynamicIsland\notes.json` (written atomically).

Everything Windows-only is imported inside functions, so the package imports and the test-suite runs
on macOS and Linux too.

## Plugin API

Other programs can drive the island over a tiny HTTP API. It is **local-only by design**:

- listens on `127.0.0.1` only, on a random port by default;
- every request needs `Authorization: Bearer <token>` — a fresh random token each run;
- the port and token are written to `%APPDATA%\DynamicIsland\plugin.json`, so only programs running
  as you can read them; the file is removed on exit;
- requests with an `Origin` header (web pages) or a non-loopback `Host` are refused, so websites
  can't reach it through your browser; bodies are capped at 8 KB.

| Method | Path | Body | Result |
| --- | --- | --- | --- |
| `GET` | `/v1/state` | — | `{timer, notice, length_min, notes}` |
| `POST` | `/v1/timer` | `{"seconds": 300, "title": "Tea", "source": "kettle"}` | starts a timer |
| `POST` | `/v1/timer/stop` | `{}` | clears it |
| `POST` | `/v1/notice` | `{"title": "Build done", "body": "…", "icon": "📦", "actions": ["Later", "Open"]}` | `{"id": "…"}` |
| `GET` | `/v1/notice/<id>` | — | `{"answered": true, "action": "Open"}` |

PowerShell:

```powershell
$i = Get-Content "$env:APPDATA\DynamicIsland\plugin.json" | ConvertFrom-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:$($i.port)/v1/notice" `
  -Headers @{ Authorization = "Bearer $($i.token)" } -ContentType 'application/json' `
  -Body '{"title":"Hello","body":"from PowerShell","actions":["OK"]}'
```

Python: see [`examples/push_timer.py`](examples/push_timer.py) (standard library only).

## Development

```bash
pip install -e ".[dev]" && python -m pytest -q
```

CI runs the tests on `windows-latest` (plus macOS). Pushing an `island-v*` tag builds a one-file
`DynamicIsland.exe` with PyInstaller and attaches it to a GitHub release.
The README GIF is rebuilt with [`scripts/make_demo_gif.py`](scripts/make_demo_gif.py).

## Roadmap

- [ ] Settings card (accent colour, position, hotkey)
- [ ] Multi-monitor: follow the active monitor
- [ ] Hide automatically over full-screen apps and games
- [ ] Battery, volume and Do Not Disturb activities
- [ ] Seek by dragging the music scrubber
- [ ] Signed exe and a winget package
- [ ] Plugin examples: GitHub Actions, Pomodoro breaks, calendar reminders

Improvements are very welcome — fork, change, open a PR. Open an issue first for anything big.

## Part of Stack

This island comes from **[Stack](https://github.com/Kushagratriest/stack-releases)**, my desktop command centre for tasks, AI agents and teams. Inside Stack the
island shows your current study block and exam countdown, asks before sorting your downloads, and
delivers tasks from your team and your AI agents (Claude, Claude Code, Antigravity, Cursor) — all
connected through Stack. This folder is the open-source core; [get Stack](https://github.com/Kushagratriest/stack-releases/releases/latest) for
the whole thing.

## License and credit

Dynamic Island for Windows © 2026 **Kushagra Bhushan** ([@Kushagratriest](https://github.com/Kushagratriest)),
licensed under the [GNU GPL v3](LICENSE) (or later).

You're free to use, study, change and share it. If you ship it or a modified version, keep the
copyright notice and credit, and release your changes under the GPL too. Not affiliated with Apple;
"Dynamic Island" is used descriptively.
