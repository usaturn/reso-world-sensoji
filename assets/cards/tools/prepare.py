"""Fit a set of card images into atlas slots (r13 決めたこと 11): ``uv run python assets/cards/tools/prepare.py --src
assets/park/source --out assets/park`` (r13 決めたこと 14: add ``--crop assets/river/crop.json`` for the river vistas).

The generic form of ``assets/mayoiga/tools/prepare.py`` (which keeps the forest's own slots). Reads ``<src>/*.png``
(pictures cut out on transparent) and writes ``<out>/cards/<name>.png``, each exactly one slot of
``modeling.asakusa01.cards`` (a source taller than wide gets a portrait slot, 1024 x 1536; one wider than tall a wide
slot, 1536 x 1024), and ``<out>/cards.json`` (``{name: {"slot": [w, h], "content": [x0, y0, x1, y1]}}``, the picture's
box in slot pixels with the origin at the top left). The picture is cropped to its opaque pixels, scaled to fit inside
a MARGIN of transparent pixels keeping its aspect, stood on the slot's bottom edge and centred left to right; its
outline is bled outwards so no dark fringe shows from afar (Spec 12.4). The sources are left as they are.

``--crop`` names a JSON file ``{name: [left, top, right, bottom]}``: the box of that source (pixels, origin at the top
left) kept before the picture is cut to its opaque pixels, so a part of an opaque picture can be left out (the river
vistas drop their wide near water). Sources it does not name are fitted whole.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

SHAPES = {"portrait": (1024, 1536), "wide": (1536, 1024)}     # modeling.asakusa01.cards.SHAPES
MARGIN = 16                      # transparent pixels on every side inside a slot: sampling never reaches a neighbour
SOLID = 16                       # alpha above this counts as part of the picture (ignores faint render noise)


def shape_of(img: Image.Image) -> str:
    return "wide" if img.width > img.height else "portrait"


def fit_into_slot(img: Image.Image, slot: tuple[int, int]) -> tuple[Image.Image, tuple[int, int, int, int]]:
    """Crop to the box of the opaque pixels, scale it to fit ``slot`` inside ``MARGIN`` keeping the aspect, and stand
    it on the bottom edge, centred left to right. Returns the slot-sized image and the content box in it."""
    img = img.convert("RGBA")
    box = img.getchannel("A").point(lambda a: 255 if a > SOLID else 0).getbbox()
    if box is None:
        raise ValueError("the image has no opaque pixel")
    crop = img.crop(box)
    inner = (slot[0] - 2 * MARGIN, slot[1] - 2 * MARGIN)
    k = min(inner[0] / crop.width, inner[1] / crop.height)
    w, h = min(max(1, round(crop.width * k)), inner[0]), min(max(1, round(crop.height * k)), inner[1])
    crop = crop.resize((w, h), Image.LANCZOS)
    x0, y0 = (slot[0] - w) // 2, slot[1] - MARGIN - h
    out = Image.new("RGBA", slot, (0, 0, 0, 0))
    out.paste(crop, (x0, y0))
    return out, (x0, y0, x0 + w, y0 + h)


def bleed(img: Image.Image, steps: int = 8) -> Image.Image:
    """Spread the colour of the pixels that have any alpha into the transparent ones around them, ``steps`` pixels
    outwards (alpha is untouched)."""
    a = np.asarray(img.convert("RGBA")).copy()
    rgb = a[..., :3].astype(np.float32)
    known = a[..., 3] > 0
    h, w = known.shape
    for _ in range(steps):
        pad_rgb = np.pad(rgb * known[..., None], ((1, 1), (1, 1), (0, 0)))
        pad_known = np.pad(known.astype(np.float32), 1)
        total = np.zeros_like(rgb)
        count = np.zeros(known.shape, np.float32)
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


def prepare(src: Path, out: Path, crop: Path | None = None) -> dict[str, dict[str, list[int]]]:
    """Fit every ``src/*.png`` (each cut to its ``crop`` box first, if the file names it) into its slot under
    ``out/cards/`` and write ``out/cards.json``; returns the table."""
    (out / "cards").mkdir(parents=True, exist_ok=True)
    boxes = json.loads(Path(crop).read_text(encoding="utf-8")) if crop else {}
    table: dict[str, dict[str, list[int]]] = {}
    for path in sorted(Path(src).glob("*.png")):
        img = Image.open(path).convert("RGBA")
        if path.stem in boxes:
            img = img.crop(tuple(boxes[path.stem]))
        slot = SHAPES[shape_of(img)]
        fitted, box = fit_into_slot(img, slot)
        bleed(fitted).save(out / "cards" / f"{path.stem}.png", optimize=True)
        table[path.stem] = {"slot": list(slot), "content": list(box)}
        print(path.stem, slot, box)
    (out / "cards.json").write_text(json.dumps(table, indent=1) + "\n", encoding="utf-8")
    return table


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--src", type=Path, required=True, help="folder of the source PNGs")
    parser.add_argument("--out", type=Path, required=True, help="folder for cards/ and cards.json")
    parser.add_argument("--crop", type=Path, help="JSON {name: [left, top, right, bottom]}: the box of a source to keep")
    args = parser.parse_args()
    prepare(args.src, args.out, args.crop)


if __name__ == "__main__":
    main()
