"""Bake the atlases of ``cards.ATLASES`` from ``assets/<folder>/cards/*.png`` (r13 決めたこと 11; the signs bake)."""
from __future__ import annotations

from PIL import Image

from modeling.asakusa01 import cards

# r13 決めたこと 16: an atlas whose cards stand kilometres away is baked toward the sky's blue-grey, so it reads as distant.
# {atlas: (colour, share of the way to it)}; the alpha is kept.
HAZED: dict[str, tuple[tuple[int, int, int], float]] = {"arcology-a": ((165, 182, 204), 0.35)}


def haze(card: Image.Image, colour: tuple[int, int, int], share: float) -> Image.Image:
    """``card`` with its colours moved ``share`` of the way to ``colour`` (alpha untouched)."""
    r, g, b, a = card.split()
    mixed = [c.point(lambda v, t=t: round(v + (t - v) * share)) for c, t in zip((r, g, b), colour)]
    return Image.merge("RGBA", (*mixed, a))


def atlases() -> dict[str, Image.Image]:
    """``{"park-a": image, ...}``, 4096 x 4096 RGBA, transparent but for each card in its ``cards.slot_px``."""
    out: dict[str, Image.Image] = {}
    for atlas, names in cards.ATLASES.items():
        img = Image.new("RGBA", (cards.ATLAS_SIZE, cards.ATLAS_SIZE), (0, 0, 0, 0))
        for name in names:
            left, top, right, bottom = cards.slot_px(name)
            card = Image.open(cards.ASSETS / cards.CARDS[name].folder / "cards" / f"{name}.png").convert("RGBA")
            if card.size != (right - left, bottom - top):
                raise ValueError(f"{name}.png is {card.size}, its slot is {right - left} x {bottom - top}")
            if atlas in HAZED:
                card = haze(card, *HAZED[atlas])
            img.paste(card, (left, top))
        out[atlas] = img
    return out
