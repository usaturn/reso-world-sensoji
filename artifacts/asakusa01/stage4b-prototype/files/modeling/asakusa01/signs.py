"""Render the sign textures with Pillow (Spec 6.4; stage 4b): ``uv run python -m modeling.asakusa01.signs``.

Text is drawn with the OFL fonts in ``assets/fonts`` (Dela Gothic One for bold signs, Yuji Syuku for brushed
shop names, Noto Sans SC / KR for Chinese and Korean runs). Each texture is drawn deterministically from
``signage``'s catalogue, so the same build always writes the same pixels. Adverts are drawn from text and
shapes only (no outside images).
"""
from __future__ import annotations

import math
from collections.abc import Callable
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from modeling.asakusa01 import PROJECT_ROOT
from modeling.asakusa01.materials import SIGN_DIR
from modeling.asakusa01.signage import (ATLASES, BAND_TEXTS, BLADE_TEXTS, HOLO_TEXTS, SHOP_NAMES, SPRITES, STRIPS,
                                        TICKER_TEXT)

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
    draw.text((x, y), text, font=f, fill=fill)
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
        x = 0
        widths = []
        for part in parts:
            f = fit(part, script(part, "dela"), (int(w * 0.9 / len(parts)), f_h), f_h)
            widths.append((part, f, f.getbbox(part)))
        total = sum(b[2] - b[0] for _, _, b in widths) + 30 * (len(parts) - 1)
        x = (w - total) / 2
        for part, f, b in widths:
            d.text((x - b[0], y), part, font=f, fill=(170, 245, 255))
            x += b[2] - b[0] + 30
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


def strip(size: tuple[int, int], text: str, bg: RGB, fg: RGB, kind: str, dots: bool) -> Image.Image:
    """One line of ``text`` repeated along the strip; LED dot matrix when ``dots``. The strip tiles in U."""
    w, h = size
    img = Image.new("RGB", size, bg)
    d = ImageDraw.Draw(img)
    runs = [r for r in text.replace("★", "★|").replace("◆", "◆|").split("|") if r]
    x = 0.0
    while x < w:
        for run in runs:
            f = font(script(run, kind), int(h * 0.66))
            left, top, right, bottom = f.getbbox(run)
            d.text((x - left, (h - (top + bottom)) / 2), run, font=f, fill=fg)
            x += right - left + h * 0.3
            if x >= w:
                break
    if dots:                                           # LED pixels: darken the gaps between the dots
        mask = Image.new("L", size, 0)
        md = ImageDraw.Draw(mask)
        pitch = max(4, h // 24)
        for yy in range(0, h, pitch):
            for xx in range(0, w, pitch):
                md.rectangle((xx, yy, xx + pitch - 2, yy + pitch - 2), fill=255)
        img = Image.composite(img, Image.new("RGB", size, bg), mask)
    return img


def textures() -> dict[str, Image.Image]:
    out = {"sign-boards": sign_boards(), "sign-blades": sign_blades(), "holo": holo()}
    for name, (bg, fg, texts) in SQUARE_ADS.items():
        out[name] = _frames(SPRITES[name], (4, 2), _ad_frame(bg, fg, texts))
    for name, (bg, fg, texts) in WIDE_ADS.items():
        out[name] = _frames(SPRITES[name], (2, 4), _ad_frame(bg, fg, texts))
    out["ticker"] = strip(STRIPS["ticker"], TICKER_TEXT, (6, 4, 0), (255, 170, 30), "dela", dots=True)
    for name, text in BAND_TEXTS.items():
        out[name] = strip(STRIPS[name], text, (214, 210, 200), (30, 28, 26), "dela", dots=False)
    return out


def write_signs(out_dir: Path = SIGN_DIR) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, img in textures().items():
        path = out_dir / f"{name}.png"
        img.save(path, optimize=False)
        paths.append(path)
    return paths


if __name__ == "__main__":
    for p in write_signs():
        print(p)
