"""Render the sign textures with Pillow (Spec 6.4; stage 4b): ``uv run python -m modeling.asakusa01.signs``.

Text is drawn with the OFL fonts in ``assets/fonts`` (Dela Gothic One for bold signs, Yuji Syuku for brushed
shop names, Noto Sans SC / KR for Chinese and Korean runs). Each texture is drawn deterministically from
``signage``'s catalogue, so the same build always writes the same pixels. Adverts are drawn from text and
shapes only (no outside images).
"""
from __future__ import annotations

import math
import random
from collections.abc import Callable
from pathlib import Path
from typing import NamedTuple

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from modeling.asakusa01 import PROJECT_ROOT, cards_bake, mayoiga_bake
from modeling.asakusa01.materials import MATERIALS, SIGN_DIR
from modeling.asakusa01.signage import (ATLASES, BAND_TEXTS, BLADE_TEXTS, CYBER_LANTERNS, GARLAND, HOLO_TEXTS,
                                        SHOP_NAMES, SPONSORS, SPRITES, STRIPS, TICKER_TEXT)
from modeling.asakusa01.signage import PRICE_NOTE, PRICE_TAGS

FONT_DIR = PROJECT_ROOT / "assets" / "fonts"
FONTS = {"dela": "DelaGothicOne-Regular.ttf", "yuji": "YujiSyuku-Regular.ttf", "sc": "NotoSansSC-Variable.ttf",
         "kr": "NotoSansKR-Variable.ttf"}
SIMPLIFIED = set("欢迎临门见华这们")           # characters that mark a Chinese run (drawn with Noto Sans SC)
RGB = tuple[int, int, int]

BOARD_STYLES: dict[str, tuple[RGB, RGB, str]] = {    # background, text, font
    "kawara": ((48, 30, 18), (236, 206, 140), "yuji"),
    "red": ((168, 28, 18), (252, 246, 232), "dela"),
    "indigo": ((22, 34, 72), (240, 240, 236), "yuji"),
    "neon": ((8, 8, 14), (60, 240, 255), "dela"),
}
GLOW: dict[str, RGB] = {"cyan": (60, 236, 255), "red": (255, 60, 50), "amber": (255, 176, 40),
                        "magenta": (255, 60, 200)}


def font(kind: str, size: int) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(FONT_DIR / FONTS[kind]), size)
    if kind in ("sc", "kr"):
        f.set_variation_by_axes([700])                 # bold weight of the variable fonts
    return f


def script(text: str, base: str) -> str:
    if any("가" <= ch <= "힯" for ch in text):
        return "kr"
    if any(ch in SIMPLIFIED for ch in text):
        return "sc"
    return base


def check_glyphs(text: str, f: ImageFont.FreeTypeFont) -> None:
    """Refuse a character the font has no glyph for: Pillow would draw its empty box (tofu) without a word."""
    tofu = f.getmask(chr(0x10FFFD))                  # a private-use code point: no font draws it
    for ch in set(text):
        mask = f.getmask(ch)
        if not ch.isspace() and mask.size == tofu.size and bytes(mask) == bytes(tofu):
            raise ValueError(f"{f.getname()[0]} has no glyph for {ch!r} in {text!r}")


def text_at(draw: ImageDraw.ImageDraw, xy: tuple[float, float], text: str, f: ImageFont.FreeTypeFont,
            fill: RGB) -> None:
    check_glyphs(text, f)
    draw.text(xy, text, font=f, fill=fill)


def fit(text: str, kind: str, box: tuple[int, int], start: int) -> ImageFont.FreeTypeFont:
    """The largest font (from ``start`` down) whose rendering of ``text`` fits ``box`` (width, height)."""
    size = start
    while size > 8:
        f = font(kind, size)
        left, top, right, bottom = f.getbbox(text)
        if right - left <= box[0] and bottom - top <= box[1]:
            return f
        size = int(size * 0.92)
    return font(kind, 8)


def centred(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], text: str, f: ImageFont.FreeTypeFont,
            fill: RGB) -> tuple[int, int, int, int]:
    """Draw ``text`` centred in ``box``; returns the drawn bounding box."""
    left, top, right, bottom = f.getbbox(text)
    x = (box[0] + box[2]) / 2 - (left + right) / 2
    y = (box[1] + box[3]) / 2 - (top + bottom) / 2
    text_at(draw, (x, y), text, f, fill)
    return (int(x + left), int(y + top), int(x + right), int(y + bottom))


def glow(img: Image.Image, layer: Image.Image, radius: int = 6) -> Image.Image:
    """Neon: the text layer blurred under itself (added light on a dark sign)."""
    halo = layer.filter(ImageFilter.GaussianBlur(radius))
    out = Image.composite(halo, img, halo.convert("L"))
    return Image.composite(layer, out, layer.convert("L"))


# --------------------------------------------------------------------------- atlases


def sign_boards() -> Image.Image:
    atlas = ATLASES["sign-boards"]
    img = Image.new("RGB", atlas.size, (0, 0, 0))
    for k, (name, style) in enumerate(SHOP_NAMES):
        left, top, right, bottom = atlas.cell_px(k)
        bg, fg, kind = BOARD_STYLES[style]
        cell = Image.new("RGB", (right - left, bottom - top), bg)
        d = ImageDraw.Draw(cell)
        w, h = cell.size
        d.rectangle((4, 4, w - 5, h - 5), outline=tuple(min(255, c + 50) for c in bg), width=4)
        kind = script(name, kind)
        f = fit(name, kind, (int(w * 0.86), int(h * 0.62)), 96)
        if style == "neon":
            layer = Image.new("RGB", cell.size, (0, 0, 0))
            centred(ImageDraw.Draw(layer), (0, 0, w, h), name, f, fg)
            cell = glow(cell, layer)
        else:
            centred(d, (0, 0, w, h), name, f, fg)
        img.paste(cell, (left, top))
    return img


def sign_blades() -> Image.Image:
    atlas = ATLASES["sign-blades"]
    img = Image.new("RGB", atlas.size, (0, 0, 0))
    for k, (text, colour) in enumerate(BLADE_TEXTS):
        left, top, right, bottom = atlas.cell_px(k)
        w, h = right - left, bottom - top
        cell = Image.new("RGB", (w, h), (10, 10, 16))
        ImageDraw.Draw(cell).rectangle((6, 6, w - 7, h - 7), outline=GLOW[colour], width=6)
        layer = Image.new("RGB", (w, h), (0, 0, 0))
        d = ImageDraw.Draw(layer)
        chars = list(text)
        step = min(int((h - 60) / len(chars)), int(w * 0.8))
        kind = script(text, "dela")
        f = font(kind, int(step * 0.86))
        y0 = (h - step * len(chars)) / 2
        for i, ch in enumerate(chars):                 # one character per line, top to bottom (縦書き)
            centred(d, (0, int(y0 + i * step), w, int(y0 + (i + 1) * step)), ch, f, GLOW[colour])
        img.paste(glow(cell, layer, 8), (left, top))
    return img


def holo() -> Image.Image:
    """Holograms on black: the UnlitMaterial adds them (Additive), so black is clear."""
    atlas = ATLASES["holo"]
    img = Image.new("RGB", atlas.size, (0, 0, 0))
    cyan = (90, 230, 255)
    for k, (big, small) in enumerate(HOLO_TEXTS):
        left, top, right, bottom = atlas.cell_px(k)
        w, h = right - left, bottom - top
        layer = Image.new("RGB", (w, h), (0, 0, 0))
        d = ImageDraw.Draw(layer)
        d.rectangle((8, 8, w - 9, h - 9), outline=(40, 120, 150), width=3)
        for y in range(16, h - 16, 6):                 # scan lines
            d.line((12, y, w - 12, y), fill=(10, 34, 44))
        centred(d, (0, 10, w, int(h * 0.62)), big, fit(big, script(big, "dela"), (int(w * 0.9), int(h * 0.42)), 120),
                cyan)
        y = int(h * 0.62)
        parts = small.split(" / ")
        f_h = int(h * 0.2)
        widths = []
        for part in parts:
            f = fit(part, script(part, "dela"), (int(w * 0.9 / len(parts)), f_h), f_h)
            widths.append((part, f, f.getbbox(part)))
        total = sum(b[2] - b[0] for _, _, b in widths) + 30 * (len(parts) - 1)
        x = (w - total) / 2
        for part, f, b in widths:
            text_at(d, (x - b[0], y), part, f, (170, 245, 255))
            x += b[2] - b[0] + 30
        img.paste(glow(Image.new("RGB", (w, h), (0, 0, 0)), layer, 5), (left, top))
    return img


def price_tags() -> Image.Image:
    """The holo price tags over the Nakamise goods (B4) on black (Additive, like ``holo``): the price large in amber,
    the duty-free line under it in its scripts."""
    atlas = ATLASES["holo-prices"]
    img = Image.new("RGB", atlas.size, (0, 0, 0))
    amber, pale = (255, 190, 60), (255, 236, 190)
    notes = PRICE_NOTE.split(" / ")
    for k, (_, price) in enumerate(PRICE_TAGS):
        left, top, right, bottom = atlas.cell_px(k)
        w, h = right - left, bottom - top
        layer = Image.new("RGB", (w, h), (0, 0, 0))
        d = ImageDraw.Draw(layer)
        d.rectangle((6, 6, w - 7, h - 7), outline=(130, 90, 20), width=3)
        centred(d, (0, 8, w, int(h * 0.66)), price, fit(price, "dela", (int(w * 0.86), int(h * 0.5)), 90), amber)
        f_h = int(h * 0.2)
        fonts = [fit(n, script(n, "dela"), (int(w * 0.84 / len(notes)), f_h), f_h) for n in notes]
        boxes = [f.getbbox(n) for n, f in zip(notes, fonts)]
        x = (w - sum(b[2] - b[0] for b in boxes) - 24 * (len(notes) - 1)) / 2
        for n, f, b in zip(notes, fonts, boxes):
            text_at(d, (x - b[0], int(h * 0.68)), n, f, pale)
            x += b[2] - b[0] + 24
        img.paste(glow(Image.new("RGB", (w, h), (0, 0, 0)), layer, 4), (left, top))
    return img


# --------------------------------------------------------------------------- the Hozomon's sponsors (stage 4b, A3)

Box = tuple[float, float, float, float]


def _square(box: Box) -> tuple[float, float, float]:
    x0, y0, x1, y1 = box
    return (x0 + x1) / 2, (y0 + y1) / 2, min(x1 - x0, y1 - y0) / 2


def _orbit(d: ImageDraw.ImageDraw, box: Box, colour: RGB) -> None:
    """Chihaya (its orbital faction): a planet in a tilted ring, a satellite on the ring."""
    cx, cy, r = _square(box)
    d.ellipse((cx - 0.42 * r, cy - 0.42 * r, cx + 0.42 * r, cy + 0.42 * r), fill=colour)
    tilt = math.radians(-20.0)
    ring = [(cx + 0.95 * r * math.cos(t) * math.cos(tilt) - 0.32 * r * math.sin(t) * math.sin(tilt),
             cy + 0.95 * r * math.cos(t) * math.sin(tilt) + 0.32 * r * math.sin(t) * math.cos(tilt))
            for t in (math.tau * k / 96 for k in range(97))]
    d.line(ring, fill=colour, width=max(2, int(r * 0.07)))
    sx, sy = ring[20]
    d.ellipse((sx - 0.1 * r, sy - 0.1 * r, sx + 0.1 * r, sy + 0.1 * r), fill=colour)


def _rock(d: ImageDraw.ImageDraw, box: Box, colour: RGB) -> None:
    """Iwasaki (岩, a rock; the arms maker): two peaks of rock in a hexagon."""
    cx, cy, r = _square(box)
    hexagon = [(cx + 0.95 * r * math.cos(math.radians(90 + 60 * k)), cy - 0.95 * r * math.sin(math.radians(90 + 60 * k)))
               for k in range(7)]
    d.line(hexagon, fill=colour, width=max(2, int(r * 0.08)), joint="curve")
    base = cy + 0.45 * r
    d.polygon([(cx - 0.62 * r, base), (cx - 0.12 * r, cy - 0.55 * r), (cx + 0.16 * r, cy - 0.08 * r),
               (cx + 0.32 * r, cy - 0.3 * r), (cx + 0.62 * r, base)], fill=colour)


def _globe(d: ImageDraw.ImageDraw, box: Box, colour: RGB) -> None:
    """Terraware (terra; the Tron maker): a wire globe."""
    cx, cy, r = _square(box)
    w, rr = max(2, int(r * 0.06)), 0.9 * r
    d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=colour, width=w)
    for f in (0.35, 0.7):                              # meridians
        d.ellipse((cx - rr * f, cy - rr, cx + rr * f, cy + rr), outline=colour, width=w)
    for y in (-0.5, 0.0, 0.5):                         # parallels
        half = rr * math.sqrt(1.0 - y * y)
        d.line((cx - half, cy + y * rr, cx + half, cy + y * rr), fill=colour, width=w)


EMBLEMS: dict[str, Callable[[ImageDraw.ImageDraw, Box, RGB], None]] = {"orbit": _orbit, "rock": _rock,
                                                                      "globe": _globe}


def sponsor_holos() -> Image.Image:
    """The Hozomon's sponsors on black (Additive, like ``holo``): the emblem on the left, the name to its right."""
    atlas = ATLASES["holo-sponsors"]
    img = Image.new("RGB", atlas.size, (0, 0, 0))
    for k, (name, kana, emblem, colour) in enumerate(SPONSORS):
        left, top, right, bottom = atlas.cell_px(k)
        w, h = right - left, bottom - top
        layer = Image.new("RGB", (w, h), (0, 0, 0))
        d = ImageDraw.Draw(layer)
        d.rectangle((8, 8, w - 9, h - 9), outline=tuple(c // 2 for c in colour), width=3)
        for y in range(16, h - 16, 6):                 # scan lines
            d.line((12, y, w - 12, y), fill=tuple(c // 7 for c in colour))
        pad = 28
        EMBLEMS[emblem](d, (pad, pad, h - pad, h - pad), colour)
        text = (h, w - pad)                            # the text runs from the emblem's square to the frame
        big = fit(name, "dela", (text[1] - text[0], int(h * 0.42)), 140)
        centred(d, (text[0], 14, text[1], int(h * 0.64)), name, big, colour)
        small = fit(kana, "dela", (text[1] - text[0], int(h * 0.2)), int(h * 0.2))
        centred(d, (text[0], int(h * 0.64), text[1], h - 18), kana, small, tuple((c + 510) // 3 for c in colour))
        img.paste(glow(Image.new("RGB", (w, h), (0, 0, 0)), layer, 5), (left, top))
    return img


def _frames(size: tuple[int, int], grid: tuple[int, int], draw_frame: Callable[[Image.Image, int], None]) -> Image.Image:
    cols, rows = grid
    img = Image.new("RGB", size, (0, 0, 0))
    w, h = size[0] // cols, size[1] // rows
    for k in range(cols * rows):
        frame = Image.new("RGB", (w, h), (0, 0, 0))
        draw_frame(frame, k)
        img.paste(frame, ((k % cols) * w, (k // cols) * h))
    return img


SQUARE_ADS: dict[str, tuple[RGB, RGB, list[tuple[str, str]]]] = {
    "ad-square-1": ((20, 0, 40), (255, 60, 200), [("電脳木刀", "CYBER KATANA"), ("刀身が光る", "LIGHT BLADE"),
                                                   ("限定入荷", "LIMITED"), ("¥9,800", "TAX FREE"),
                                                   ("仲見世", "NAKAMISE"), ("NEW", "新型"), ("体験", "TRY IT"),
                                                   ("雷", "KAMINARI")]),
    "ad-square-2": ((40, 8, 0), (255, 170, 40), [("人形焼", "NINGYO-YAKI"), ("焼きたて", "FRESH"),
                                                 ("8個入", "8 PCS"), ("¥500", "ONLY"), ("雷おこし", "OKOSHI"),
                                                 ("老舗", "SINCE 1890"), ("ホロ包装", "HOLO WRAP"), ("浅草", "ASAKUSA")]),
    "ad-square-3": ((0, 24, 40), (60, 236, 255), [("人力車", "RICKSHAW"), ("ドロイド", "DROID"),
                                                  ("1区間", "1 RIDE"), ("¥2,000", "PER RIDE"), ("予約", "BOOK NOW"),
                                                  ("欢迎", "WELCOME"), ("환영", "WELCOME"), ("N◎VA", "TOKYO")]),
    "ad-square-4": ((20, 0, 40), (255, 60, 200), [("電脳木刀", "CYBER KATANA")]),
    "ad-square-5": ((40, 8, 0), (255, 170, 40), [("人形焼", "NINGYO-YAKI")]),
    "ad-square-6": ((0, 24, 40), (60, 236, 255), [("人力車", "RICKSHAW")]),
    "ad-square-7": ((20, 0, 40), (255, 60, 200), [("雷おこし", "OKOSHI")]),
    "ad-square-8": ((40, 8, 0), (255, 170, 40), [("浅草", "ASAKUSA")]),
}
WIDE_ADS: dict[str, tuple[RGB, RGB, list[tuple[str, str]]]] = {
    "ad-wide-1": ((0, 10, 30), (90, 200, 255), [("イワサキ・グループ", "IWASAKI GROUP"), ("未来を、あなたの手に", "YOUR FUTURE"),
                                                 ("N◎VA を支える", "SINCE 2XXX"), ("IWASAKI", "イワサキ"),
                                                 ("義体・電脳・金融", "CYBER / FINANCE"), ("信頼の重工", "HEAVY INDUSTRY"),
                                                 ("イワサキ", "IWASAKI"), ("ASAKUSA", "浅草")]),
    "ad-wide-2": ((30, 0, 10), (255, 80, 120), [("テラウェア", "TERRAWARE"), ("義体のことなら", "CYBERWARE"),
                                                ("新型義手", "NEW ARM"), ("TERRAWARE", "テラウェア"),
                                                ("ヤオヨロズ", "YAOYOROZU"), ("八百万の神に", "ALL GODS"),
                                                ("電脳参拝", "E-PRAYER"), ("浅草寺 協賛", "SPONSOR")]),
    "ad-wide-3": ((10, 0, 30), (255, 180, 80), [("千早グループ", "CHIHAYA GROUP")]),
}

# The river adverts (stage 6): their own catalogue, so a choice made over ``SQUARE_ADS`` / ``WIDE_ADS`` (the shop
# screens) never shifts when they are added. "ad-river-wide" is the advert ship's screen, "ad-river-square" and
# "ad-river-sq-2" the buoys'.
RIVER_ADS: dict[str, tuple[RGB, RGB, list[tuple[str, str]]]] = {
    "ad-river-wide": ((0, 22, 20), (40, 255, 190), [("隅田川リバークルーズ", "SUMIDA RIVER CRUISE"),
                                                    ("屋形船で電脳宴会", "YAKATABUNE VR PARTY"),
                                                    ("水上タクシー 24時間", "WATER TAXI 24H"),
                                                    ("イワサキ海運", "IWASAKI MARINE"),
                                                    ("義体の防水加工", "WATERPROOF CYBERWARE"),
                                                    ("浄水カートリッジ", "CLEAN WATER"),
                                                    ("N◎VA SKYTREE", "展望台 営業中"), ("欢迎", "WELCOME")]),
    "ad-river-square": ((16, 0, 30), (170, 120, 255), [("屋形船", "YAKATABUNE"), ("乗船受付", "BOARDING"),
                                                      ("水上バス", "WATER BUS"), ("¥1,200", "ONE WAY"),
                                                      ("遊泳禁止", "NO SWIMMING"), ("ドローン便", "DRONE DELIVERY"),
                                                      ("浅草", "ASAKUSA"), ("환영", "WELCOME")]),
    "ad-river-sq-2": ((0, 16, 30), (120, 220, 255), [("水上バス", "WATER BUS")]),
}
RIVER_SPRITE = (1024, 1280)                         # the size of each river sprite sheet (2 x 5 frames of 512 x 256)
NOVA_DIR = PROJECT_ROOT / "assets" / "nova_creative"
NOVA_SHEETS: dict[str, str] = {
    "holo-sponsors": "nova_sprite_08.png",
    "holo-sponsor-2": "nova_sprite_09.png",
    "holo-sponsor-3": "nova_sprite_10.png",
    "ad-wide-1": "nova_sprite_11.png",
    "ad-wide-2": "nova_sprite_12.png",
    "ad-wide-3": "nova_sprite_13.png",
    "ad-square-1": "nova_sprite_14.png",
    "ad-square-2": "nova_sprite_15.png",
    "ad-square-3": "nova_sprite_16.png",
    "ad-square-4": "nova_sprite_17.png",
    "ad-square-5": "nova_sprite_18.png",
    "ad-square-6": "nova_sprite_19.png",
    "ad-square-7": "nova_sprite_20.png",
    "ad-square-8": "nova_sprite_21.png",
    "ad-river-wide": "nova_sprite_22.png",
    "ad-river-square": "nova_sprite_23.png",
    "ad-river-sq-2": "nova_sprite_24.png",
}


def _ad_frame(bg: RGB, fg: RGB, texts: list[tuple[str, str]]) -> Callable[[Image.Image, int], None]:
    def draw_frame(frame: Image.Image, k: int) -> None:
        w, h = frame.size
        d = ImageDraw.Draw(frame)
        for y in range(h):                             # a soft vertical wave that moves on each frame
            t = y / h
            light = 0.55 + 0.45 * math.sin(math.tau * (t + k / 8))
            d.line((0, y, w, y), fill=tuple(int(c * light) for c in bg))
        r = min(w, h)
        cx, cy = (k % 4 + 0.5) * w / 4, h * (0.3 + 0.1 * (k % 3))
        d.ellipse((cx - r * 0.18, cy - r * 0.18, cx + r * 0.18, cy + r * 0.18), outline=fg, width=max(2, r // 60))
        big, small = texts[k % len(texts)]
        layer = Image.new("RGB", (w, h), (0, 0, 0))
        ld = ImageDraw.Draw(layer)
        centred(ld, (0, 0, w, int(h * 0.7)), big, fit(big, script(big, "dela"), (int(w * 0.88), int(h * 0.42)), 200), fg)
        centred(ld, (0, int(h * 0.68), w, h), small, fit(small, script(small, "dela"), (int(w * 0.8), int(h * 0.18)), 90),
                (240, 240, 240))
        frame.paste(glow(frame, layer, 4))
    return draw_frame


class Placed(NamedTuple):
    run: str
    x: float                                           # left edge of the run's ink
    width: float
    origin: float                                      # where to draw so the ink starts at ``x``


def strip_layout(size: tuple[int, int], text: str, kind: str) -> list[Placed]:
    """Whole cycles of ``text``'s runs with an even gap, the last half gap wrapping onto the first."""
    w, h = size
    runs = [r.strip() for r in text.replace("★", "★|").replace("◆", "◆|").split("|")]
    runs = [r for r in runs if r]
    boxes = []
    for run in runs:
        left, _top, right, _bottom = font(script(run, kind), int(h * 0.66)).getbbox(run)
        boxes.append((right - left, left))
    ink = sum(width for width, _ in boxes)
    cycles = max(1, round(w / (ink + len(runs) * h * 0.3)))
    gap = (w - cycles * ink) / (cycles * len(runs))
    if gap < 0.15 * h:
        raise ValueError(f"{text!r} does not fit a {w} px strip: the gap would be {gap:.1f} px")
    placed, x = [], gap / 2
    for _ in range(cycles):
        for run, (width, left) in zip(runs, boxes):
            placed.append(Placed(run, x, width, x - left))
            x += width + gap
    return placed


def strip(size: tuple[int, int], text: str, bg: RGB, fg: RGB, kind: str, dots: bool) -> Image.Image:
    """``text`` repeated along the strip in whole cycles, so it tiles in U: no run crosses the texture edge, and
    the wrap shows the same gap as between runs. LED dot matrix when ``dots``."""
    w, h = size
    img = Image.new("RGB", size, bg)
    d = ImageDraw.Draw(img)
    for run, _x, _width, origin in strip_layout(size, text, kind):
        f = font(script(run, kind), int(h * 0.66))
        top, bottom = f.getbbox(run)[1::2]
        text_at(d, (origin, (h - (top + bottom)) / 2), run, f, fg)
    if dots:                                           # LED pixels: darken the gaps between the dots
        mask = Image.new("L", size, 0)
        md = ImageDraw.Draw(mask)
        pitch = max(p for p in range(1, max(4, h // 24) + 1) if w % p == 0 and h % p == 0)   # whole dots at the wrap
        for yy in range(0, h, pitch):
            for xx in range(0, w, pitch):
                md.rectangle((xx, yy, xx + pitch - 2, yy + pitch - 2), fill=255)
        img = Image.composite(img, Image.new("RGB", size, bg), mask)
    return img


def sprite_grid(image: str) -> tuple[int, int]:
    """Columns and rows of a sprite sheet, as its material's ``sprite`` steps it (one definition for both)."""
    grids = {spec.sprite[:2] for spec in MATERIALS.values() if spec.image == image and spec.sprite}
    if len(grids) != 1:
        raise ValueError(f"{image}: expected one sprite grid among its materials, found {sorted(grids)}")
    return grids.pop()


BAND_STYLES: dict[str, tuple[RGB, RGB]] = {
    "band-kaminarimon": ((6, 8, 22), (50, 245, 255)),
    "band-hozomon": ((18, 4, 24), (255, 75, 225)),
    "band-hondo": ((18, 8, 2), (255, 195, 40)),
}


def scrolling_strips() -> dict[str, tuple]:
    """The arguments of ``strip`` for each scrolling texture (the ticker and the cyberpunk LED lantern bands)."""
    out = {"ticker": (STRIPS["ticker"], TICKER_TEXT, (6, 4, 0), (255, 170, 30), "dela", True)}
    for name, text in BAND_TEXTS.items():
        bg, fg = BAND_STYLES.get(name, ((8, 8, 18), (60, 240, 255)))
        out[name] = (STRIPS[name], text, bg, fg, "dela", True)
    return out


def textures() -> dict[str, Image.Image]:
    out = {"sign-boards": sign_boards(), "sign-blades": sign_blades(), "holo": holo()}
    for name in ("holo-sponsors", "holo-sponsor-2", "holo-sponsor-3"):
        out[name] = Image.open(NOVA_DIR / NOVA_SHEETS[name]).convert("RGB")
    out["holo-prices"] = price_tags()
    for name in SQUARE_ADS:
        out[name] = Image.open(NOVA_DIR / NOVA_SHEETS[name]).convert("RGB")
    out[GARLAND.name] = holo_garland()
    for name in WIDE_ADS:
        out[name] = Image.open(NOVA_DIR / NOVA_SHEETS[name]).convert("RGB")
    for name in RIVER_ADS:
        out[name] = Image.open(NOVA_DIR / NOVA_SHEETS[name]).convert("RGB")
    for name, args in scrolling_strips().items():
        out[name] = strip(*args)
    from modeling.asakusa01 import far_ads             # stage 6: the far adverts draw with this module's helpers
    out |= far_ads.textures()
    out["incense-smoke"] = incense_smoke()             # stage 7 (D)
    out["holo-goldfish"] = holo_goldfish()
    out["offering-plaque"] = offering_plaque()          # #87
    out["offering-screen"] = offering_screen()
    out["army-emblem"] = army_emblem()                  # r11: the Kawato army's emblem and the road sign
    out["kaminarimon-dori"] = road_sign()
    out |= mayoiga_bake.atlases()                        # r11: the forest cards (forest-a, -b, -c)
    out["yarol"] = Image.open(PROJECT_ROOT / "assets" / "landmarks" / "yarol.png").convert("RGBA")   # r13 決めたこと 8
    out["yarol-neon"] = yarol_neon()
    out["dojo-plaque"] = dojo_plaque()                  # r13 決めたこと 9: Oka Dojo's plaque and its crest cloth
    out["dojo-banner"] = dojo_banner()
    out["hanayashiki-signs"] = hanayashiki_signs()      # r13 決めたこと 10: Hanayashiki's neon signs
    out |= cards_bake.atlases()                          # r13 決めたこと 11, 12: the image cards (park-a)
    out["haze"] = river_haze()                           # r13 決めたこと 14: the mist over the river vistas' feet
    out["cyber-lanterns"] = cyber_lanterns()             # cyberpunk giant lantern emblems (Kaminarimon, Hozomon, Hondo)
    out["cyber-lantern-holo"] = cyber_lantern_holo()     # additive floating holographic halo rings on the giant lanterns
    from modeling.asakusa01 import drone_ads
    out |= drone_ads.textures()
    return out


# --------------------------------------------------------------------------- r13: Oka Dojo

DOJO_WOOD: RGB = (46, 26, 16)
DOJO_CLOTH: RGB = (238, 234, 222)
DOJO_INK: RGB = (18, 16, 16)


def dojo_plaque() -> Image.Image:
    """1024 x 256 (the 3.2 x 0.8 m card on the gate): 「桜花道場」 in gold brush letters on dark wood with a little
    grain, in a gold double frame, read left to right."""
    w, h = 1024, 256
    img = Image.new("RGB", (w, h), DOJO_WOOD)
    d = ImageDraw.Draw(img)
    rng = random.Random("asakusa01:dojo-plaque")
    for _ in range(70):                                 # grain: thin darker and lighter streaks along the board
        y = rng.uniform(0, h)
        tone = rng.choice((-10, -6, 6, 9))
        d.line([(0, y), (w, y + rng.uniform(-6, 6))], fill=tuple(max(0, c + tone) for c in DOJO_WOOD), width=rng.choice((1, 2)))
    d.rectangle((8, 8, w - 9, h - 9), outline=GOLD, width=7)
    d.rectangle((24, 24, w - 25, h - 25), outline=GOLD, width=2)
    text = "桜花道場"
    f = fit(text, "yuji", (int(w * 0.82), int(h * 0.68)), 220)
    shadow = Image.new("RGB", (w, h), (0, 0, 0))
    centred(ImageDraw.Draw(shadow), (6, 6, w + 6, h + 6), text, f, (255, 255, 255))
    img = Image.composite(Image.new("RGB", (w, h), (20, 10, 6)), img, shadow.convert("L").point(lambda v: v * 3 // 5))
    centred(ImageDraw.Draw(img), (0, 0, w, h), text, f, GOLD)
    return img


def _sakura_crest(size: int) -> Image.Image:
    """The crest, ``size`` px square on transparent: a black disc with a white five-petal cherry blossom in it (one
    petal up, each petal notched at its tip), a black heart and five stamens. Drawn four times larger, then reduced."""
    s = size * 4
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c, r = s / 2, s / 2 - 2
    d.ellipse((c - r, c - r, c + r, c + r), fill=DOJO_INK + (255,))
    inner, outer, width = 0.1 * r, 0.84 * r, 0.33 * r
    for k in range(5):
        a = math.radians(-90 + 72 * k)
        ax, ay, px, py = math.cos(a), math.sin(a), -math.sin(a), math.cos(a)

        def at(along: float, across: float) -> tuple[float, float]:
            return c + ax * along + px * across, c + ay * along + py * across

        steps = [i / 16 for i in range(17)]
        left = [at(inner + (outer - inner) * t, -width * math.sin(math.pi * (0.12 + 0.76 * t))) for t in steps]
        right = [at(inner + (outer - inner) * t, width * math.sin(math.pi * (0.12 + 0.76 * t))) for t in reversed(steps)]
        notch = at(outer - 0.13 * r, 0.0)
        d.polygon(left + [notch] + right, fill=DOJO_CLOTH + (255,))
    d.ellipse((c - 0.13 * r, c - 0.13 * r, c + 0.13 * r, c + 0.13 * r), fill=DOJO_INK + (255,))
    for k in range(5):                                  # stamens between the petals
        a = math.radians(-54 + 72 * k)
        x1, y1 = c + math.cos(a) * 0.32 * r, c + math.sin(a) * 0.32 * r
        d.line([(c, c), (x1, y1)], fill=DOJO_INK + (255,), width=max(2, int(0.035 * r)))
        d.ellipse((x1 - 0.045 * r, y1 - 0.045 * r, x1 + 0.045 * r, y1 + 0.045 * r), fill=DOJO_INK + (255,))
    return img.resize((size, size), Image.Resampling.LANCZOS)


def dojo_banner() -> Image.Image:
    """``dojo.BANNER_IMAGE`` (1024 x 1536) of off-white cloth: on the left half the banner (幟, 1:3), the crest at its
    top over 「桜花道場」 written downwards, a black band at its head; on the right half the noren's cloth, the crest
    centred ``dojo.NOREN_CREST_V`` up from the bottom and plain cloth below it (the outer panels)."""
    from modeling.asakusa01.dojo import BANNER_IMAGE, NOREN_CREST_V
    w, h = BANNER_IMAGE
    half = w // 2
    img = Image.new("RGB", (w, h), DOJO_CLOTH)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, half - 1, 70), fill=DOJO_INK)                       # the banner's head band
    d.rectangle((half - 14, 0, half - 1, h), fill=(214, 208, 194))         # the hem on the pole's far side
    crest = _sakura_crest(380)
    img.paste(crest, ((half - 380) // 2, 120), crest)
    text = "桜花道場"
    f = font("yuji", 210)
    for i, ch in enumerate(text):                       # one character per line, top to bottom (縦書き)
        centred(d, (0, 540 + i * 235, half, 540 + (i + 1) * 235), ch, f, DOJO_INK)
    noren = _sakura_crest(340)
    img.paste(noren, (half + (half - 340) // 2, round(h * (1 - NOREN_CREST_V)) - 170), noren)
    return img


# --------------------------------------------------------------------------- r13: Hanayashiki

NEON_PINK: RGB = (255, 70, 190)
NEON_CYAN: RGB = (60, 230, 255)
NEON_PURPLE: RGB = (176, 84, 255)
NEON_YELLOW: RGB = (255, 222, 60)
# r13 決めたこと 10: the cells of ``hanayashiki-signs`` (``hanayashiki.SIGN_CELLS``): text, letters' colour, frame's colour.
HANAYASHIKI_SIGNS: dict[str, tuple[str, RGB, RGB]] = {
    "hana": ("花やしき", NEON_PINK, NEON_CYAN), "hana-v": ("花やしき", NEON_PINK, NEON_PURPLE),
    "panda": ("パンダカー", NEON_CYAN, NEON_PINK), "obake": ("お化け屋敷", NEON_PURPLE, NEON_PINK),
    "disko": ("DISKO", NEON_YELLOW, NEON_PURPLE),
}


def _neon_text(d: ImageDraw.ImageDraw, box: tuple[int, int, int, int], text: str, f: ImageFont.FreeTypeFont,
               colour: RGB) -> None:
    """``text`` centred in ``box`` as neon tubes: the letters in a pale core of ``colour`` inside a stroke of it."""
    check_glyphs(text, f)
    stroke = max(3, f.size // 18)
    left, top, right, bottom = f.getbbox(text, stroke_width=stroke)
    x = (box[0] + box[2]) / 2 - (left + right) / 2
    y = (box[1] + box[3]) / 2 - (top + bottom) / 2
    core = tuple(min(255, c + (255 - c) * 3 // 5) for c in colour)
    d.text((x, y), text, font=f, fill=core, stroke_width=stroke, stroke_fill=colour)


def hanayashiki_signs() -> Image.Image:
    """r13 決めたこと 10: Hanayashiki's neon signs on transparent (``hanayashiki.SIGN_IMAGE``, cells
    ``hanayashiki.SIGN_CELLS``): 「花やしき」 across and down in pink, 「パンダカー」 in cyan, 「お化け屋敷」 in purple and
    「DISKO」 in yellow, each inside a rounded neon frame of another colour; ``glow``'s halo, alpha from its brightness
    (Cutout, like ``yarol_neon``)."""
    from modeling.asakusa01.hanayashiki import SIGN_CELLS, SIGN_IMAGE
    w, h = SIGN_IMAGE
    layer = Image.new("RGB", (w, h), (0, 0, 0))
    d = ImageDraw.Draw(layer)
    for cell, (text, colour, frame) in HANAYASHIKI_SIGNS.items():
        left, top, right, bottom = SIGN_CELLS[cell]
        cw, ch = right - left, bottom - top
        pad, line = max(14, min(cw, ch) // 16), max(8, min(cw, ch) // 40)
        d.rounded_rectangle((left + pad, top + pad, right - pad, bottom - pad), radius=min(cw, ch) // 6,
                            outline=frame, width=line)
        inner = (left + 3 * pad, top + 3 * pad, right - 3 * pad, bottom - 3 * pad)
        if cw >= ch:
            f = fit(text, "dela", (int((inner[2] - inner[0]) * 0.94), int((inner[3] - inner[1]) * 0.86)), 400)
            _neon_text(d, inner, text, f, colour)
        else:                                           # one character per line, top to bottom (縦書き)
            step = (inner[3] - inner[1]) / len(text)
            f = font("dela", int(min(inner[2] - inner[0], step) * 0.8))
            for i, char in enumerate(text):
                _neon_text(d, (inner[0], round(inner[1] + i * step), inner[2], round(inner[1] + (i + 1) * step)), char,
                           f, colour)
    lit = glow(Image.new("RGB", (w, h), (0, 0, 0)), layer, 10)
    alpha = lit.convert("L").point(lambda v: min(255, v * 3))
    out = lit.convert("RGBA")
    out.putalpha(alpha)
    return out


# --------------------------------------------------------------------------- r13: the river's far ends

HAZE_SIZE = (256, 256)
HAZE_RGB: RGB = (192, 195, 200)    # a pale mist, a little brighter than the pictures' own haze over the water (~160)
HAZE_PEAK = 0.95                   # alpha over the lowest HAZE_DENSE of the height
HAZE_DENSE = 0.25
HAZE_ENDS = 0.05                   # each end's share of the width over which the mist fades out sideways


def _smoothstep(e0: float, e1: float, x: float) -> float:
    t = min(max((x - e0) / (e1 - e0), 0.0), 1.0)
    return t * t * (3.0 - 2.0 * t)


def river_haze() -> Image.Image:
    """r13 決めたこと 14: the mist over the foot of each river vista (``river_haze``, unlit Alpha), hiding where the
    water and the banks meet the picture. HAZE_PEAK dense over its lowest HAZE_DENSE, clearing smoothly to nothing at
    its top, and fading out over HAZE_ENDS of its width at each end (``layout.HAZE_REACH`` keeps those ends beyond the
    picture). Rows run from the top, as in every image."""
    w, h = HAZE_SIZE
    rows = [HAZE_PEAK * (1.0 - _smoothstep(HAZE_DENSE, 1.0, (h - 1 - y + 0.5) / h)) for y in range(h)]
    cols = [_smoothstep(0.0, HAZE_ENDS, (x + 0.5) / w) * _smoothstep(0.0, HAZE_ENDS, 1.0 - (x + 0.5) / w)
            for x in range(w)]
    alpha = bytes(round(255 * r * c) for r in rows for c in cols)
    out = Image.new("RGBA", (w, h), (*HAZE_RGB, 0))
    out.putalpha(Image.frombytes("L", (w, h), alpha))
    return out


# --------------------------------------------------------------------------- r11: emblem and road sign


YAROL_NEON_SIZE = (2048, 512)                          # 14 m x 3.5 m of the roof sign


def yarol_neon() -> Image.Image:
    """r13 決めたこと 8: a blue neon "YAROL" on a transparent background (``glow``'s halo, alpha from its brightness)."""
    w, h = YAROL_NEON_SIZE
    layer = Image.new("RGB", (w, h), (0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle((14, 14, w - 15, h - 15), radius=56, outline=(50, 130, 255), width=12)
    f = fit("YAROL", "dela", (int(w * 0.84), int(h * 0.62)), 400)
    centred(d, (0, 0, w, h), "YAROL", f, (70, 150, 255))
    lit = glow(Image.new("RGB", (w, h), (0, 0, 0)), layer, 14)
    alpha = lit.convert("L").point(lambda v: min(255, v * 3))
    out = lit.convert("RGBA")
    out.putalpha(alpha)
    return out


def army_emblem() -> Image.Image:
    """512 x 512: an original emblem, a gunmetal hexagon with an amber chevron over "N◎VA ARMY"."""
    s = 512
    img = Image.new("RGB", (s, s), (22, 24, 28))
    d = ImageDraw.Draw(img)
    amber, gun = (255, 176, 40), (52, 58, 66)
    hexagon = [(s / 2 + 236 * math.cos(math.radians(60 * k - 90)), s / 2 + 236 * math.sin(math.radians(60 * k - 90)))
               for k in range(6)]
    d.polygon(hexagon, fill=gun, outline=amber, width=10)
    inner = [(s / 2 + 204 * math.cos(math.radians(60 * k - 90)), s / 2 + 204 * math.sin(math.radians(60 * k - 90)))
             for k in range(6)]
    d.polygon(inner, outline=(30, 34, 40), width=4)
    for dy, w in ((0, 34), (62, 34)):                      # two stacked chevrons pointing up
        d.polygon([(256, 96 + dy), (392, 220 + dy), (392, 220 + dy + w), (256, 96 + dy + w), (120, 220 + dy + w),
                   (120, 220 + dy)], fill=amber)
    f = fit("N◎VA ARMY", "dela", (250, 50), 50)
    centred(d, (86, 340, 426, 410), "N◎VA ARMY", f, amber)
    d.rectangle((170, 420, 342, 425), fill=amber)
    return img


def road_sign() -> Image.Image:
    """1024 x 256: a blue-green road sign, white "雷門通り" over "KAMINARIMON-DORI"."""
    w, h = 1024, 256
    img = Image.new("RGB", (w, h), (10, 74, 66))
    d = ImageDraw.Draw(img)
    d.rectangle((8, 8, w - 9, h - 9), outline=(240, 244, 240), width=6)
    f = fit("雷門通り", "yuji", (w - 120, 130), 130)
    centred(d, (0, 14, w, 168), "雷門通り", f, (250, 250, 246))
    f = fit("KAMINARIMON-DORI", "dela", (w - 160, 56), 56)
    centred(d, (0, 176, w, 240), "KAMINARIMON-DORI", f, (250, 250, 246))
    return img


# --------------------------------------------------------------------------- holo garlands (A4)

# One streamer pattern per column of ``GARLAND`` (a motif and its colour): sakura, N◎VA rings, diamonds (菱) and
# wave scales (青海波). Symmetric motifs only, no text: the far side of a streamer shows its pattern mirrored.
GARLAND_STYLES: tuple[tuple[str, RGB], ...] = (("sakura", (255, 120, 210)), ("rings", (70, 230, 255)),
                                               ("hishi", (255, 186, 60)), ("seigaiha", (190, 140, 255)))
GARLAND_MOTIFS = 10                                     # motifs down one period of a column


def _garland_motif(d: ImageDraw.ImageDraw, kind: str, cx: float, cy: float, s: float, colour: RGB) -> None:
    """One motif of size ``s`` (pixels across) centred on (cx, cy)."""
    if kind == "sakura":                               # five round petals and a pale heart
        for k in range(5):
            a = math.radians(-90 + 72 * k)
            px, py = cx + 0.27 * s * math.cos(a), cy + 0.27 * s * math.sin(a)
            d.ellipse((px - 0.22 * s, py - 0.22 * s, px + 0.22 * s, py + 0.22 * s), fill=colour)
        d.ellipse((cx - 0.09 * s, cy - 0.09 * s, cx + 0.09 * s, cy + 0.09 * s), fill=(255, 240, 250))
    elif kind == "rings":                              # ◎: a ring round a dot
        d.ellipse((cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2), outline=colour, width=max(3, int(s / 10)))
        d.ellipse((cx - 0.18 * s, cy - 0.18 * s, cx + 0.18 * s, cy + 0.18 * s), fill=colour)
    elif kind == "hishi":                              # a diamond outline round a solid one
        d.polygon((cx, cy - s / 2, cx + 0.32 * s, cy, cx, cy + s / 2, cx - 0.32 * s, cy), outline=colour,
                  width=max(3, int(s / 12)))
        d.polygon((cx, cy - 0.22 * s, cx + 0.14 * s, cy, cx, cy + 0.22 * s, cx - 0.14 * s, cy), fill=colour)
    elif kind == "seigaiha":                           # three nested half rings of a wave scale
        for f in (1.0, 0.68, 0.36):
            r = s / 2 * f
            d.arc((cx - r, cy - r, cx + r, cy + r), 180, 360, fill=colour, width=max(3, int(s / 10)))
    else:
        raise ValueError(f"unknown garland motif {kind!r}")


def garland_column(kind: str, colour: RGB, size: tuple[int, int], repeats: int = 1) -> Image.Image:
    """A glowing ribbon ``size`` (w, h) whose pattern repeats every ``h`` pixels, drawn ``repeats`` periods tall.

    The motifs are drawn once per period (and over the ends, so those crossing an end come back at the other) on
    a canvas with a margin above and below, the glow is blurred, then the margin is cut off: the column tiles in
    V without a seam, glow included."""
    w, h = size
    margin = 64
    canvas = (w, h * repeats + 2 * margin)
    layer = Image.new("RGB", canvas, (0, 0, 0))
    d = ImageDraw.Draw(layer)
    edge = 8
    d.rectangle((edge, 0, w - 1 - edge, canvas[1]), fill=tuple(int(c * 0.2) for c in colour))    # the ribbon's tint
    for y in range(margin % 8, canvas[1], 8):          # scan lines, every 8 px from the period's start
        d.line((edge, y, w - 1 - edge, y), fill=tuple(int(c * 0.3) for c in colour))
    for x in (edge, w - 1 - edge):                     # bright hems along both edges
        d.line((x, 0, x, canvas[1]), fill=colour, width=3)
    step = h / GARLAND_MOTIFS
    for period in range(-1, repeats + 1):
        for k in range(GARLAND_MOTIFS):
            cy = margin + period * h + (k + 0.5) * step
            cx = w / 2 + (w * 0.1 if k % 2 else -w * 0.1)
            _garland_motif(d, kind, cx, cy, w * (0.58 if k % 2 else 0.46), colour)
            _garland_motif(d, kind, w / 2 - (cx - w / 2), cy + step / 2, w * 0.18, colour)   # a small one between
    img = glow(Image.new("RGB", canvas, (0, 0, 0)), layer, 4)
    return img.crop((0, margin, w, margin + h * repeats))


def holo_garland() -> Image.Image:
    """The streamer texture of the holo garlands: ``GARLAND_STYLES`` in the columns of ``GARLAND`` on black (the
    UnlitMaterial adds them, so black is clear)."""
    img = Image.new("RGB", GARLAND.size, (0, 0, 0))
    for k, (kind, colour) in enumerate(GARLAND_STYLES):
        left, top, right, bottom = GARLAND.cell_px(k)
        img.paste(garland_column(kind, colour, (right - left, bottom - top)), (left, top))
    return img


# --------------------------------------------------------------------------- stage 7 (D): incense smoke, holo goldfish

SMOKE = (256, 1024)            # one period of the smoke texture (``props.SMOKE_TILE`` metres across and up)


def incense_smoke() -> Image.Image:
    """Wisps of incense smoke on black (the UnlitMaterial adds them; a Panner2D drifts them up the burner's smoke):
    pale strands wandering across the column, faint towards its sides. Each strand makes whole waves down the
    picture and is drawn over a margin above and below before the blur, so the picture repeats in V seamlessly."""
    w, h = SMOKE
    margin = 64
    rng = random.Random("asakusa01:incense-smoke")
    layer = Image.new("RGB", (w, h + 2 * margin), (0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(7):
        x0, amp = rng.uniform(0.25, 0.75) * w, rng.uniform(0.08, 0.22) * w
        waves, phase = rng.choice((1, 2, 3)), rng.uniform(0.0, math.tau)
        shade = rng.randint(80, 150)
        pts = [(x0 + amp * math.sin(math.tau * waves * y / h + phase), y + margin) for y in range(-margin, h + margin + 1, 8)]
        d.line(pts, fill=(shade, shade, int(shade * 1.08)), width=rng.randint(8, 20))
    smoke = layer.filter(ImageFilter.GaussianBlur(12)).crop((0, margin, w, margin + h))
    fade = Image.new("L", (w, h))
    fade.putdata([int(255 * math.sin(math.pi * (x + 0.5) / w) ** 1.5) for _ in range(h) for x in range(w)])
    return Image.composite(smoke, Image.new("RGB", (w, h), (0, 0, 0)), fade)


GOLDFISH = ((255, 120, 40), (255, 84, 30), (255, 176, 60), (255, 120, 40), (255, 84, 30), (255, 176, 60),
            (240, 240, 255))   # the holo goldfish circling over the goldfish tub: six goldfish and a white one


def holo_goldfish() -> Image.Image:
    """Holo goldfish (Spec 5.2 電脳金魚すくい) on black, a sprite sheet the UnlitMaterial steps through: in frame k each
    fish is 1/frames of the way further round its own loop, nose first, so they circle over the tub."""
    cols, rows = sprite_grid("holo-goldfish")
    frames = cols * rows
    rng = random.Random("asakusa01:holo-goldfish")
    fish = [(rng.uniform(0.12, 0.36), rng.uniform(0.0, math.tau), rng.choice((1, -1)), rng.uniform(0.8, 1.1), colour)
            for colour in GOLDFISH]

    def draw(frame: Image.Image, k: int) -> None:
        w, h = frame.size
        layer = Image.new("RGB", (w, h), (0, 0, 0))
        d = ImageDraw.Draw(layer)
        for r, a0, turn, size, colour in fish:
            a = a0 + turn * math.tau * k / frames
            cx, cy = w / 2 + r * w * math.cos(a), h / 2 + r * h * math.sin(a)
            hx, hy = -turn * math.sin(a), turn * math.cos(a)            # heading: along the loop
            s = 0.07 * w * size

            def at(along: float, across: float) -> tuple[float, float]:
                return cx + hx * along - hy * across, cy + hy * along + hx * across

            body = [at(s * math.cos(t), 0.42 * s * math.sin(t)) for t in (math.tau * i / 16 for i in range(16))]
            d.polygon(body, fill=colour)
            d.polygon([at(-0.8 * s, 0.0), at(-1.7 * s, 0.6 * s), at(-1.5 * s, 0.0), at(-1.7 * s, -0.6 * s)], fill=colour)
        frame.paste(glow(Image.new("RGB", (w, h), (0, 0, 0)), layer, 5))

    return _frames((1024, 1024), (cols, rows), draw)


# --------------------------------------------------------------------------- #87: the hondo's offering box

GOLD: RGB = (232, 186, 82)
LACQUER: RGB = (16, 10, 8)
OFFERING_SCREEN_TEXTS = (("かざして", "お賽銭"), ("TAP TO", "OFFER"))   # one frame each: over and under the hand


def offering_plaque() -> Image.Image:
    """The 賽銭 plaque on the box's front: gold brush letters in a gold double frame on black lacquer."""
    img = Image.new("RGB", (1024, 320), LACQUER)
    d = ImageDraw.Draw(img)
    w, h = img.size
    d.rectangle((10, 10, w - 11, h - 11), outline=GOLD, width=8)
    d.rectangle((30, 30, w - 31, h - 31), outline=GOLD, width=3)
    centred(d, (0, 0, w, h), "賽 銭", fit("賽 銭", "yuji", (int(w * 0.7), int(h * 0.72)), 260), GOLD)
    return img


def _hand(d: ImageDraw.ImageDraw, cx: float, cy: float, s: float, colour: RGB) -> None:
    """An open hand (palm and five fingers) of height about ``2 s``, centred on (cx, cy), with signal arcs over it."""
    d.rounded_rectangle((cx - 0.55 * s, cy - 0.15 * s, cx + 0.55 * s, cy + 0.85 * s), radius=0.3 * s, fill=colour)
    for k, (dx, length) in enumerate(((-0.42, 0.75), (-0.15, 0.95), (0.13, 0.9), (0.4, 0.7))):
        d.rounded_rectangle((cx + (dx - 0.11) * s, cy - (0.1 + length) * s, cx + (dx + 0.11) * s, cy + 0.1 * s),
                            radius=0.11 * s, fill=colour)
    d.polygon([(cx - 0.5 * s, cy + 0.35 * s), (cx - 0.95 * s, cy - 0.1 * s), (cx - 0.8 * s, cy - 0.25 * s),
               (cx - 0.45 * s, cy + 0.05 * s)], fill=colour)                                     # the thumb
    for r in (1.25, 1.55):
        d.arc((cx - r * s, cy - (r + 0.35) * s, cx + r * s, cy + (r - 0.35) * s), 230, 310, fill=colour,
              width=max(2, int(0.08 * s)))


def offering_screen() -> Image.Image:
    """The payment screen's sprite sheet (``offering_screen`` steps it): a glowing hand between two lines of text on
    a dark panel, the Japanese frame then the English one."""
    cols, rows = sprite_grid("offering-screen")

    def draw(frame: Image.Image, k: int) -> None:
        w, h = frame.size
        frame.paste((4, 14, 24), (0, 0, w, h))
        layer = Image.new("RGB", (w, h), (0, 0, 0))
        d = ImageDraw.Draw(layer)
        d.rounded_rectangle((8, 8, w - 9, h - 9), radius=18, outline=GLOW["cyan"], width=4)
        over, under = OFFERING_SCREEN_TEXTS[k]
        kind = "dela"
        centred(d, (0, 14, w, int(h * 0.26)), over, fit(over, kind, (int(w * 0.8), int(h * 0.18)), 80), GLOW["cyan"])
        _hand(d, w / 2, h * 0.53, h * 0.16, GLOW["cyan"])
        centred(d, (0, int(h * 0.74), w, h - 14), under, fit(under, kind, (int(w * 0.8), int(h * 0.18)), 80),
                GLOW["amber"])
        frame.paste(glow(frame.copy(), layer, 5))

    return _frames((512 * cols, 384 * rows), (cols, rows), draw)


def write_signs(out_dir: Path = SIGN_DIR) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, img in textures().items():
        path = out_dir / f"{name}.png"
        img.save(path, optimize=False)
        paths.append(path)
    return paths


# --------------------------------------------------------------------------- cyberpunk giant lanterns

CYBER_LANTERN_CELLS: tuple[tuple[str, str, RGB, RGB], ...] = (
    ("雷門", "KAMINARIMON // N◎VA-01", (50, 245, 255), (255, 195, 45)),
    ("小舟町", "KOBUNECHO // N◎VA-02", (255, 75, 225), (60, 240, 255)),
    ("志ん橋", "SHINBASHI // N◎VA-03", (255, 205, 55), (60, 240, 255)),
    ("風雷神門", "FURAIJINMON // GATE-01", (255, 75, 220), (255, 195, 45)),
    ("宝蔵門", "HOZOMON // GATE-02", (60, 245, 255), (195, 95, 255)),
    ("浅草寺", "SENSO-JI // HONDO-03", (255, 205, 55), (255, 75, 220)),
)


def cyber_lanterns() -> Image.Image:
    """1536 x 1024 (3 x 2 cells of 512 x 512): high-contrast glowing cyberpunk kanji cartouches for the three giant
    lanterns (Kaminarimon, Hozomon, Hondo), front (row 0) and back (row 1)."""
    atlas = CYBER_LANTERNS
    img = Image.new("RGB", atlas.size, (10, 4, 8))
    for k, (kanji, sub, primary, accent) in enumerate(CYBER_LANTERN_CELLS):
        left, top, right, bottom = atlas.cell_px(k)
        w, h = right - left, bottom - top
        cell = Image.new("RGB", (w, h), (24, 6, 12))
        cd = ImageDraw.Draw(cell)
        for y in range(0, h, 8):
            cd.line((0, y, w, y), fill=(38, 8, 16), width=2)
        layer = Image.new("RGB", (w, h), (0, 0, 0))
        d = ImageDraw.Draw(layer)
        # Outer cyber-octagon frame and corner brackets
        pad, cut = 18, 44
        oct_pts = [(pad + cut, pad), (w - pad - cut, pad), (w - pad, pad + cut), (w - pad, h - pad - cut),
                   (w - pad - cut, h - pad), (pad + cut, h - pad), (pad, h - pad - cut), (pad, pad + cut)]
        d.polygon(oct_pts, outline=primary, width=6)
        in_pad, in_cut = 32, 36
        in_pts = [(in_pad + in_cut, in_pad), (w - in_pad - in_cut, in_pad), (w - in_pad, in_pad + in_cut),
                  (w - in_pad, h - in_pad - in_cut), (w - in_pad - in_cut, h - in_pad),
                  (in_pad + in_cut, h - in_pad), (in_pad, h - in_pad - in_cut), (in_pad, in_pad + in_cut)]
        d.polygon(in_pts, outline=accent, width=3)
        # Circuit traces on left and right margins
        for sx in (54, w - 54):
            d.line([(sx, 96), (sx, h - 120)], fill=accent, width=3)
            for cy in (130, h // 2, h - 150):
                d.ellipse((sx - 7, cy - 7, sx + 7, cy + 7), fill=primary)
        # Top telemetry header
        f_top = fit("◆ TOKYO N◎VA // ASAKUSA ◆", "dela", (w - 160, 28), 26)
        centred(d, (0, 42, w, 78), "◆ TOKYO N◎VA // ASAKUSA ◆", f_top, accent)
        # Main bold Kanji in brush/gothic with bright neon core
        f_main = fit(kanji, "yuji", (w - 140, int(h * 0.50)), 240)
        _neon_text(d, (60, 86, w - 60, int(h * 0.74)), kanji, f_main, primary)
        # Bottom HUD bar and English/cyber subtitle
        d.rectangle((72, int(h * 0.77), w - 72, int(h * 0.77) + 4), fill=accent)
        f_sub = fit(sub, "dela", (w - 150, 42), 36)
        centred(d, (60, int(h * 0.80), w - 60, h - 42), sub, f_sub, primary)
        img.paste(glow(cell, layer, 8), (left, top))
    return img


def cyber_lantern_holo() -> Image.Image:
    """1024 x 256 on black (Additive): floating holographic data ring texture with glowing cyan, magenta and gold
    HUD bars, circuit waveforms and N◎VA shrine telemetry."""
    w, h = 1024, 256
    layer = Image.new("RGB", (w, h), (0, 0, 0))
    d = ImageDraw.Draw(layer)
    cyan, magenta, gold = (60, 245, 255), (255, 75, 225), (255, 200, 50)
    d.line((0, 18, w, 18), fill=cyan, width=4)
    d.line((0, h - 19, w, h - 19), fill=magenta, width=4)
    for x in range(0, w, 64):
        d.line((x, 18, x + 28, 18), fill=gold, width=7)
        d.line((x, h - 19, x + 28, h - 19), fill=gold, width=7)
        d.line((x + 32, 34, x + 32, h - 34), fill=(20, 75, 95), width=1)
    pts = [(x, int(h * 0.28 + 14 * math.sin(math.tau * 4 * x / w))) for x in range(0, w + 1, 8)]
    d.line(pts, fill=magenta, width=3)
    pts2 = [(x, int(h * 0.72 + 14 * math.cos(math.tau * 3 * x / w))) for x in range(0, w + 1, 8)]
    d.line(pts2, fill=cyan, width=3)
    labels = (("N◎VA // 雷門", cyan), ("CYBER SHRINE", gold), ("浅草寺 // 霊的防衛網", magenta), ("ASAKUSA NET", cyan))
    seg = w // len(labels)
    for k, (txt, col) in enumerate(labels):
        f = fit(txt, "dela", (seg - 36, 68), 52)
        centred(d, (k * seg + 18, int(h * 0.30), (k + 1) * seg - 18, int(h * 0.70)), txt, f, col)
    return glow(Image.new("RGB", (w, h), (0, 0, 0)), layer, 6)


if __name__ == "__main__":
    for p in write_signs():
        print(p)
