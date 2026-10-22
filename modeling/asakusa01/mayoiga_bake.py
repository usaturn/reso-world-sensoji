"""Bake the Mayoigamori atlases ``forest-a``, ``forest-b`` and ``forest-c`` from ``assets/mayoiga/cards/*.png`` (Spec 12.4; r11)."""
from __future__ import annotations

from PIL import Image

from modeling.asakusa01 import PROJECT_ROOT, mayoiga

CARD_DIR = PROJECT_ROOT / "assets" / "mayoiga" / "cards"


def atlases() -> dict[str, Image.Image]:
    """``{"forest-a": image, ...}`` (one per ``mayoiga.ATLASES``), 4096 x 4096 RGBA; each card sits in its ``mayoiga.slot_px``."""
    out: dict[str, Image.Image] = {}
    for atlas, names in mayoiga.ATLASES.items():
        img = Image.new("RGBA", (mayoiga.ATLAS_SIZE, mayoiga.ATLAS_SIZE), (0, 0, 0, 0))
        for name in names:
            left, top, right, bottom = mayoiga.slot_px(name)
            card = Image.open(CARD_DIR / f"{name}.png").convert("RGBA")
            if card.size != (right - left, bottom - top):
                raise ValueError(f"{name}.png is {card.size}, its slot is {right - left} x {bottom - top}")
            img.paste(card, (left, top))
        out[atlas] = img
    return out
