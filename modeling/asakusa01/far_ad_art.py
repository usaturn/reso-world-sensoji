"""Draw the giant advert sheets of ``far_ads.CAMPAIGNS`` with Pillow (stage 6 wave 2; the signs bake).

Seen from 500 m and more, the art is flat colour, a bold logo and a few huge characters; every other frame swaps
ground and ink, so the step reads from far away. Kept apart from ``far_ads`` because Blender's Python has no Pillow.
"""
from __future__ import annotations

import math

from PIL import Image, ImageDraw

from modeling.asakusa01 import signs
from modeling.asakusa01.far_ads import CAMPAIGNS, FRAMES, RGB, SHEET, Campaign


def _palette(c: Campaign, k: int) -> tuple[RGB, RGB]:
    """Ground and ink of frame ``k``: odd frames invert to the brand colour, so the step reads from afar."""
    return (c.fg, c.bg) if k % 2 else (c.bg, c.fg)


def _logo(d: ImageDraw.ImageDraw, kind: str, cx: float, cy: float, r: float, ink: RGB) -> None:
    w = max(4, int(r * 0.18))
    if kind == "circle":
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=ink)
    elif kind == "ring":
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=ink, width=w)
    elif kind == "diamond":
        d.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], fill=ink)
    elif kind == "triangle":
        d.polygon([(cx, cy - r), (cx + r * 0.87, cy + r * 0.5), (cx - r * 0.87, cy + r * 0.5)], fill=ink)
    elif kind == "hexagon":
        d.polygon([(cx + r * math.cos(math.pi / 3 * i), cy + r * math.sin(math.pi / 3 * i)) for i in range(6)],
                  outline=ink, width=w)
    else:                                                   # bars: three stacked bars (a badge)
        for i in range(3):
            y = cy - r + i * r * 0.75
            d.rectangle((cx - r, y, cx + r, y + r * 0.45), fill=ink)


def _wide(c: Campaign, frame: Image.Image, k: int) -> None:
    w, h = frame.size
    ground, ink = _palette(c, k)
    frame.paste(ground, (0, 0, w, h))
    d = ImageDraw.Draw(frame)
    d.rectangle((10, 10, w - 11, h - 11), outline=ink, width=12)            # the screen's bright rim
    big, small = c.texts[k]
    r = h * 0.28
    _logo(d, c.logo, h * 0.36, h * 0.42, r, ink)
    left = int(h * 0.72)
    signs.centred(d, (left, 20, w - 30, int(h * 0.72)), big,
                  signs.fit(big, signs.script(big, c.font), (w - left - 60, int(h * 0.56)), 360), ink)
    signs.centred(d, (left, int(h * 0.7), w - 30, h - 30), small,
                  signs.fit(small, signs.script(small, c.font), (w - left - 80, int(h * 0.17)), 120), ink)


def _tall(c: Campaign, frame: Image.Image, k: int) -> None:
    w, h = frame.size
    ground, ink = _palette(c, k)
    frame.paste(ground, (0, 0, w, h))
    d = ImageDraw.Draw(frame)
    d.rectangle((10, 10, w - 11, h - 11), outline=ink, width=12)
    big, small = c.texts[k]
    _logo(d, c.logo, w / 2, w * 0.3, w * 0.2, ink)
    top, bottom = int(w * 0.58), int(h * 0.87)
    chars = list(big)
    step = min((bottom - top) / len(chars), w * 0.78)
    f = signs.font(signs.script(big, c.font), int(step * 0.88))
    y0 = top + ((bottom - top) - step * len(chars)) / 2
    for i, ch in enumerate(chars):                      # one character per line, top to bottom (縦書き)
        signs.centred(d, (0, int(y0 + i * step), w, int(y0 + (i + 1) * step)), ch, f, ink)
    signs.centred(d, (20, bottom, w - 20, h - 24), small,
                  signs.fit(small, signs.script(small, c.font), (w - 70, int(h * 0.09)), 96), ink)


def sheet(name: str) -> Image.Image:
    c = CAMPAIGNS[name]
    if len(c.texts) != FRAMES:
        raise ValueError(f"{name}: {len(c.texts)} texts for {FRAMES} frames")
    draw = _wide if c.shape == "wide" else _tall
    return signs._frames(SHEET, signs.sprite_grid(name), lambda frame, k: draw(c, frame, k))
