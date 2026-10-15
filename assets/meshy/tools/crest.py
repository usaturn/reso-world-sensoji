"""#94: the masks of a crest picture (the Kawato crest, opaque on transparency) for the black car's badge.

R is the crest (its opacity) and G the disc it fills: the inside of its outline, where the badge turns to black
lacquer behind the crest. Opaque specks outside the outline (left by cutting the picture out) belong to neither. The
image is cut square round the disc (a pixel to spare) and scaled to ``size``, so its width is the disc's diameter:
``crest_bake.py`` projects it onto the car's own texture, ``badge.py`` draws the badge part's textures from it.

Run (project directory): uv run python assets/meshy/tools/crest.py <crest.png> <masks.png> [--size 1024]
"""
from __future__ import annotations

import argparse

import numpy as np
from PIL import Image, ImageDraw


def _reached(solid: np.ndarray, seed: tuple[int, int]) -> np.ndarray:
    """Pixels of ``solid``'s value at ``seed`` that a flood fill from ``seed`` reaches (4-connected)."""
    # copy(): an image made by fromarray shares the array's memory, and the fill silently leaves it unchanged
    im = Image.fromarray(np.where(solid, 255, 0).astype(np.uint8)).copy()
    ImageDraw.floodfill(im, seed, 128, thresh=0)
    return np.asarray(im) == 128


def crest_masks(image: Image.Image, size: int = 1024) -> Image.Image:
    alpha = np.asarray(image.convert("RGBA"))[..., 3].astype(np.float32) / 255
    crest = alpha > 0.5
    padded = np.pad(crest, 1)
    disc = ~_reached(padded, (0, 0))[1:-1, 1:-1]          # not reached from outside: the outline and all it holds
    rows, cols = np.nonzero(disc)
    if not len(rows):
        raise SystemExit("the picture has no opaque crest")
    centre = (int((cols.min() + cols.max()) // 2), int((rows.min() + rows.max()) // 2))
    if not disc[centre[1], centre[0]]:
        raise SystemExit("the middle of the crest is outside its outline")
    disc = _reached(disc, centre)                           # only the piece round the middle: specks drop out
    rows, cols = np.nonzero(disc)
    cy, cx = (rows.min() + rows.max()) / 2, (cols.min() + cols.max()) / 2
    half = max(rows.max() - rows.min(), cols.max() - cols.min()) / 2 + 1
    box = tuple(int(round(v)) for v in (cx - half, cy - half, cx + half + 1, cy + half + 1))
    out = np.zeros(alpha.shape + (3,), np.uint8)
    out[..., 0] = np.round(alpha * disc * 255)
    out[..., 1] = disc * 255
    return Image.fromarray(out).crop(box).resize((size, size), Image.LANCZOS)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("crest")
    p.add_argument("masks")
    p.add_argument("--size", type=int, default=1024)
    a = p.parse_args()
    masks = crest_masks(Image.open(a.crest), a.size)
    masks.save(a.masks)
    m = np.asarray(masks)
    print(f"masks {a.masks}: {a.size} px, disc {float((m[..., 1] > 127).mean()):.3f}, "
          f"crest {float((m[..., 0] > 127).mean()):.3f} of the square")


if __name__ == "__main__":
    main()
