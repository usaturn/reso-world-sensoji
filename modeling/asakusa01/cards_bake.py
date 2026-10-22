"""Bake the atlases of ``cards.ATLASES`` from ``assets/<folder>/cards/*.png`` (r13 決めたこと 11; the signs bake)."""
from __future__ import annotations

from PIL import Image

from modeling.asakusa01 import cards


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
            img.paste(card, (left, top))
        out[atlas] = img
    return out
