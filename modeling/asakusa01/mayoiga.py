"""Catalogue of the Mayoigamori image cards (Spec 12.3, 12.4, 12.6; r11). No Pillow: layout and the forest sector read it.

Every card is one slot of a 4096 x 4096 atlas (``forest-a``, ``forest-b``, ``forest-c``; baked by ``mayoiga_bake``). A hero plant
takes a 1024 x 1536 slot, filled left to right from the top left, four to a row; a treeline strip takes the bottom
1024 rows (a full-width 4096 x 1024 slot). The plant is fitted into its slot, standing on the slot's bottom edge
(``assets/mayoiga/tools/prepare.py`` writes ``assets/mayoiga/cards.json``).
"""
from __future__ import annotations

import json
import math
from collections.abc import Mapping
from functools import lru_cache
from typing import Any, Literal, NamedTuple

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


# r12 決めたこと 4: the plants stand as tall as the city's towers (the front plants 50-90 m, the big trees 120-180 m, the
# treeline strips 150-220 m). r12 Ruling 7: layer 2 holds the trees only (tree, banyan, titan-arum). r12 Ruling 8: the
# ground flowers (rafflesia, hydnora, stapelia) stay 15-30 m, a low fringe on the bank in front of the plants.
KINDS: dict[str, Kind] = {
    "tree": Kind("blender", "hero", (2,), ("height", 130.0, 180.0)),
    "pitcher": Kind("blender", "hero", (1,), ("height", 60.0, 90.0)),
    "flytrap": Kind("blender", "hero", (1,), ("height", 60.0, 90.0)),
    "banyan": Kind("user", "hero", (2,), ("height", 120.0, 170.0)),
    "titan-arum": Kind("user", "hero", (2,), ("height", 100.0, 140.0)),
    "cobra-lily": Kind("user", "hero", (1,), ("height", 55.0, 85.0)),
    "dolls-eyes": Kind("user", "hero", (1,), ("height", 50.0, 80.0)),
    "cape-sundew": Kind("user", "hero", (1,), ("height", 50.0, 75.0)),
    "bat-flower": Kind("user", "hero", (1,), ("height", 50.0, 80.0)),
    "pelican-flower": Kind("user", "hero", (1,), ("height", 60.0, 90.0)),    # the whole hanging vine
    "rafflesia": Kind("user", "hero", (1,), ("width", 18.0, 28.0)),
    "hydnora": Kind("user", "hero", (1,), ("height", 15.0, 25.0)),
    "stapelia": Kind("user", "hero", (1,), ("height", 15.0, 25.0)),
    # r13 決めたこと 7: five more plants for the bank row only (layout.BANK_PLANTS); the parachute plant hangs.
    "dragon-arum": Kind("user", "hero", (1,), ("height", 20.0, 30.0)),
    "dead-horse-arum": Kind("user", "hero", (1,), ("height", 15.0, 25.0)),
    "fanged-pitcher-plant": Kind("user", "hero", (1,), ("height", 18.0, 28.0)),
    "medusas-head": Kind("user", "hero", (1,), ("height", 12.0, 20.0)),
    "parachute-plant": Kind("user", "hero", (1,), ("height", 15.0, 25.0)),    # the whole hanging vine
    "treeline-a": Kind("blender", "strip", (3, 4), ("height", 150.0, 220.0)),
    "treeline-b": Kind("blender", "strip", (3, 4), ("height", 150.0, 220.0)),
}

ATLASES: dict[str, tuple[str, ...]] = {          # slot order inside each atlas (heroes first, the strip last)
    "forest-a": ("tree", "pitcher", "flytrap", "banyan", "titan-arum", "cobra-lily", "dolls-eyes", "cape-sundew",
                 "treeline-a"),
    "forest-b": ("bat-flower", "pelican-flower", "rafflesia", "hydnora", "stapelia", "treeline-b"),
    "forest-c": ("dragon-arum", "dead-horse-arum", "fanged-pitcher-plant", "medusas-head", "parachute-plant"),    # r13
}
HANGING = ("pelican-flower", "parachute-plant")      # vines that hang: their ``bottom`` is above the floor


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


def quad(card: Mapping[str, Any], bottom: float) -> tuple[tuple[float, float], tuple[float, float], float, float]:
    """A card's quad: its whole slot, scaled evenly so the plant's content box (``content``) gets the card's width and
    height, the content's foot at ``bottom`` and its horizontal middle at the card's (x, z), standing across ``yaw``
    (``mirror`` swaps it left to right). Returns the quad's left and right ends in plan (x, z), as seen from its front,
    and its bottom and top heights (``forest.card_quad`` builds the mesh; layout keeps it clear of the air lanes)."""
    kind = card["kind"]
    cx0, cy0, cx1, cy1 = content(kind)
    left, top, right, bottom_px = slot_px(kind)
    slot_w, slot_h = right - left, bottom_px - top
    per_px = (card["height"] / ((cy1 - cy0) * slot_h) if KINDS[kind].size[0] == "height"
              else card["width"] / ((cx1 - cx0) * slot_w))
    w, h = slot_w * per_px, slot_h * per_px
    mid = (1.0 - (cx0 + cx1) / 2) if card["mirror"] else (cx0 + cx1) / 2      # the content's middle, from the left
    yaw = math.radians(card["yaw"])
    rx, rz = -math.cos(yaw), math.sin(yaw)                                     # to the viewer's right, from the front
    y0 = bottom - cy0 * h
    (lx, lz), (qx, qz) = [(card["x"] + rx * (s - mid * w), card["z"] + rz * (s - mid * w)) for s in (0.0, w)]
    return (lx, lz), (qx, qz), y0, y0 + h
