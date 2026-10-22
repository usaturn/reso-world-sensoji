"""Catalogue of the Mayoigamori image cards (Spec 12.3, 12.4, 12.6; r11). No Pillow: layout and the forest sector read it.

Every card is one slot of a 4096 x 4096 atlas (``forest-a``, ``forest-b``; baked by ``mayoiga_bake``). A hero plant
takes a 1024 x 1536 slot, filled left to right from the top left, four to a row; a treeline strip takes the bottom
1024 rows (a full-width 4096 x 1024 slot). The plant is fitted into its slot, standing on the slot's bottom edge
(``assets/mayoiga/tools/prepare.py`` writes ``assets/mayoiga/cards.json``).
"""
from __future__ import annotations

import json
from functools import lru_cache
from typing import Literal, NamedTuple

from modeling.asakusa01 import PROJECT_ROOT

CARDS_JSON = PROJECT_ROOT / "assets" / "mayoiga" / "cards.json"
ATLAS_SIZE = 4096
HERO_SLOT = (1024, 1536)
STRIP_HEIGHT = 1024
COLUMNS = ATLAS_SIZE // HERO_SLOT[0]


class Kind(NamedTuple):
    source: Literal["user", "blender"]
    slot: Literal["hero", "strip"]
    layers: tuple[int, ...]                 # forest layers the card may stand in (Spec 12.3: 1 front, 2 big trees, 3, 4 bands)
    size: tuple[str, float, float]          # ("height" | "width", min m, max m) of the plant's content box (Spec 12.6)


KINDS: dict[str, Kind] = {
    "tree": Kind("blender", "hero", (2,), ("height", 34.0, 42.0)),
    "pitcher": Kind("blender", "hero", (1,), ("height", 12.0, 16.0)),
    "flytrap": Kind("blender", "hero", (1,), ("height", 12.0, 17.0)),
    "banyan": Kind("user", "hero", (2,), ("height", 35.0, 45.0)),
    "titan-arum": Kind("user", "hero", (2,), ("height", 15.0, 20.0)),
    "cobra-lily": Kind("user", "hero", (1,), ("height", 8.0, 12.0)),
    "dolls-eyes": Kind("user", "hero", (1, 2), ("height", 6.0, 10.0)),
    "cape-sundew": Kind("user", "hero", (1,), ("height", 6.0, 8.0)),
    "bat-flower": Kind("user", "hero", (1, 2), ("height", 5.0, 8.0)),
    "pelican-flower": Kind("user", "hero", (1, 2), ("height", 10.0, 14.0)),    # the whole hanging vine, flowers 3-5 m
    "rafflesia": Kind("user", "hero", (1,), ("width", 6.0, 8.0)),
    "hydnora": Kind("user", "hero", (1,), ("height", 3.0, 5.0)),
    "stapelia": Kind("user", "hero", (1,), ("height", 3.0, 5.0)),
    "treeline-a": Kind("blender", "strip", (3, 4), ("height", 38.0, 60.0)),
    "treeline-b": Kind("blender", "strip", (3, 4), ("height", 38.0, 60.0)),
}

ATLASES: dict[str, tuple[str, ...]] = {          # slot order inside each atlas (heroes first, the strip last)
    "forest-a": ("tree", "pitcher", "flytrap", "banyan", "titan-arum", "cobra-lily", "dolls-eyes", "cape-sundew",
                 "treeline-a"),
    "forest-b": ("bat-flower", "pelican-flower", "rafflesia", "hydnora", "stapelia", "treeline-b"),
}


def atlas_of(name: str) -> str:
    for atlas, names in ATLASES.items():
        if name in names:
            return atlas
    raise KeyError(name)


def slot_px(name: str) -> tuple[int, int, int, int]:
    """The slot's pixels (left, top, right, bottom) in its atlas, rows counted from the top."""
    if KINDS[name].slot == "strip":
        return (0, ATLAS_SIZE - STRIP_HEIGHT, ATLAS_SIZE, ATLAS_SIZE)
    i = ATLASES[atlas_of(name)].index(name)
    left, top = HERO_SLOT[0] * (i % COLUMNS), HERO_SLOT[1] * (i // COLUMNS)
    return (left, top, left + HERO_SLOT[0], top + HERO_SLOT[1])


def uv_rect(name: str) -> tuple[float, float, float, float]:
    """The slot as (u0, v0, u1, v1) with V up from the image bottom, like ``signage.Atlas.cell_uv``."""
    left, top, right, bottom = slot_px(name)
    return (left / ATLAS_SIZE, 1.0 - bottom / ATLAS_SIZE, right / ATLAS_SIZE, 1.0 - top / ATLAS_SIZE)


@lru_cache(maxsize=1)
def _cards() -> dict[str, dict[str, list[int]]]:
    return json.loads(CARDS_JSON.read_text(encoding="utf-8"))


def content(name: str) -> tuple[float, float, float, float]:
    """The plant's box inside its slot as fractions (x0, y0, x1, y1): x from the slot's left edge, y from the
    slot's BOTTOM edge (V up, like ``uv_rect``), so a card of the plant's own size uses the box directly."""
    card = _cards()[name]
    w, h = card["slot"]
    x0, y0, x1, y1 = card["content"]                # pixels, origin at the slot's top left
    return (x0 / w, 1.0 - y1 / h, x1 / w, 1.0 - y0 / h)
