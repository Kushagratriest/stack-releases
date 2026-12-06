# Copyright (C) 2026 Kushagra Bhushan (github.com/Kushagratriest). Licensed under GPL-3.0-or-later; see LICENSE.
"""Assemble docs/demo.gif from PNG frames of the island.

Render one frame per state by opening dynamic_island/web/island.html?demo=<state> in any browser
(compact, timer, both, music, cap, note) at 560x240 CSS px and saving a screenshot to
docs/frames/<state>.png, then run:  python scripts/make_demo_gif.py   (needs Pillow)
"""
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ORDER = [("compact", 1600), ("timer", 2200), ("both", 1600), ("music", 2400), ("cap", 2200), ("note", 2200)]


def main():
    frames, durations, prev = [], [], None
    for name, ms in ORDER:
        im = Image.open(ROOT / "docs" / "frames" / f"{name}.png").convert("RGB").resize((560, 240), Image.LANCZOS)
        if prev is not None:
            for a in (0.33, 0.66):  # short cross-fade
                frames.append(Image.blend(prev, im, a))
                durations.append(70)
        frames.append(im)
        durations.append(ms)
        prev = im
    pal = [f.quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in frames]
    pal[0].save(ROOT / "docs" / "demo.gif", save_all=True, append_images=pal[1:], duration=durations,
                loop=0, optimize=True)


if __name__ == "__main__":
    main()
