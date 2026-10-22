"""Fit the Mayoigamori source images into atlas slots: ``uv run python assets/mayoiga/tools/prepare.py``.

Reads ``assets/mayoiga/source/*.png`` and writes ``cards/<name>.png`` (each exactly one slot: 1024 x 1536 for a
hero plant, 4096 x 1024 for a treeline strip) and ``cards.json`` (``{name: {"slot": [w, h], "content": [x0, y0,
x1, y1]}}``, the content box in slot pixels with the origin at the top left). Spec 12.4: outlines are bled outwards so
no black or white fringe shows from afar.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
HERO_SLOT = (1024, 1536)
STRIP_SLOT = (4096, 1024)
MARGIN = 16                      # transparent pixels kept on every side inside a slot, so sampling never reaches a neighbour
CLEAR_RIGHT = {"treeline-b": 3515}   # source x from which alpha is cleared: floating leaf masses beyond the last trunk's crown
SOLID = 16                       # alpha above this counts as part of the plant (ignores faint render noise)


def slot_of(name: str) -> tuple[int, int]:
    return STRIP_SLOT if name.startswith("treeline") else HERO_SLOT


def fit_into_slot(img: Image.Image, slot: tuple[int, int]) -> tuple[Image.Image, tuple[int, int, int, int]]:
    """Crop to the box of the non-transparent pixels, scale it to fit ``slot`` keeping the aspect, and stand it
    on the bottom edge, centred left to right, inside a ``MARGIN`` of transparent pixels on all four sides.
    Returns the slot-sized image and the content box in it."""
    img = img.convert("RGBA")
    box = img.getchannel("A").point(lambda a: 255 if a > SOLID else 0).getbbox()
    if box is None:
        raise ValueError("the image has no opaque pixel")
    crop = img.crop(box)
    inner = (slot[0] - 2 * MARGIN, slot[1] - 2 * MARGIN)
    k = min(inner[0] / crop.width, inner[1] / crop.height)
    w, h = max(1, round(crop.width * k)), max(1, round(crop.height * k))
    w, h = min(w, inner[0]), min(h, inner[1])
    crop = crop.resize((w, h), Image.LANCZOS)
    x0, y0 = (slot[0] - w) // 2, slot[1] - MARGIN - h
    out = Image.new("RGBA", slot, (0, 0, 0, 0))
    out.paste(crop, (x0, y0))
    return out, (x0, y0, x0 + w, y0 + h)


def bleed(img: Image.Image, steps: int = 8) -> Image.Image:
    """Spread the colour of the pixels that have any alpha into the transparent ones around them, ``steps``
    pixels outwards (alpha is untouched)."""
    a = np.asarray(img.convert("RGBA")).copy()
    rgb = a[..., :3].astype(np.float32)
    known = a[..., 3] > 0
    for _ in range(steps):
        pad_rgb = np.pad(rgb * known[..., None], ((1, 1), (1, 1), (0, 0)))
        pad_known = np.pad(known.astype(np.float32), 1)
        total = np.zeros_like(rgb)
        count = np.zeros(known.shape, np.float32)
        h, w = known.shape
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dy or dx:
                    total += pad_rgb[1 + dy:1 + dy + h, 1 + dx:1 + dx + w]
                    count += pad_known[1 + dy:1 + dy + h, 1 + dx:1 + dx + w]
        fill = ~known & (count > 0)
        rgb[fill] = total[fill] / count[fill][:, None]
        known = known | fill
    a[..., :3] = np.rint(rgb).astype(np.uint8)
    return Image.fromarray(a, "RGBA")


def main() -> None:
    cards = ROOT / "cards"
    cards.mkdir(exist_ok=True)
    table: dict[str, dict[str, list[int]]] = {}
    for path in sorted((ROOT / "source").glob("*.png")):
        name = path.stem
        slot = slot_of(name)
        img = Image.open(path).convert("RGBA")
        if name in CLEAR_RIGHT:
            img.paste((0, 0, 0, 0), (CLEAR_RIGHT[name], 0, img.width, img.height))
        fitted, box = fit_into_slot(img, slot)
        bleed(fitted).save(cards / f"{name}.png", optimize=True)
        table[name] = {"slot": list(slot), "content": list(box)}
        print(name, slot, box)
    (ROOT / "cards.json").write_text(json.dumps(table, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
