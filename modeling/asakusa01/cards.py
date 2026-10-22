"""Image cards (r13 決めたこと 11, Task 10): a catalogue of pictures cut out on transparent, each fitted into one slot of a
4096 x 4096 atlas (or a smaller one, ATLAS_SIZES), and the quads that stand them in the world. No Pillow: the layout and the sector modules read it
(``cards_bake`` bakes the atlases for the signs bake).

The forest keeps its own catalogue and atlases (``mayoiga``); every later set of cards (the park's trees, the slum, the
river's vistas) is listed here. A set lives in ``assets/<folder>/``: ``source/`` holds the originals, ``cards/`` and
``cards.json`` what ``uv run python assets/cards/tools/prepare.py --src assets/<folder>/source --out assets/<folder>``
made of them (committed output): each card exactly one slot of its shape, the picture standing on the slot's bottom
edge, centred, inside a 16 px transparent margin; ``content`` is its box.

Slots come in two shapes (``SHAPES``): portrait, 1024 x 1536, and wide, 1536 x 1024. An atlas lists its cards in order;
each takes the first free place on a GRID px grid, row by row from the top left (``pack``), so seven portraits and a
wide strip, or seven wide strips and a portrait, share one atlas. The material of atlas ``park-a`` is ``park_a``
(``material``; the sign bake writes ``artifacts/asakusa01/signs/park-a.png``), but where MATERIAL_NAMES names another.

Placing a card: ``size`` is its picture's (content box's) height or width in metres, as the catalogue's ``size`` says;
``bottom`` the picture's foot; (x, z) the picture's horizontal middle; ``yaw`` the bearing its front faces (degrees,
0 = +Z, 90 = +X). ``card`` builds one upright quad, ``crossed`` two at right angles through the same axis, the second
mirrored (a tree seen from the air or from the side does not read flat). ``ends`` gives a quad's ends in plan.
"""
from __future__ import annotations

import json
import math
from functools import lru_cache
from typing import Any, Literal, NamedTuple

from modeling.asakusa01 import PROJECT_ROOT
from modeling.asakusa01 import geometry as g

ASSETS = PROJECT_ROOT / "assets"
ATLAS_SIZE = 4096                  # an atlas's width and height, but where ATLAS_SIZES gives its own (width, height)
GRID = 512
SHAPES: dict[str, tuple[int, int]] = {"portrait": (1024, 1536), "wide": (1536, 1024)}


class Card(NamedTuple):
    folder: str                                          # assets/<folder>/: source/, cards/, cards.json
    shape: Literal["portrait", "wide"]
    size: tuple[Literal["height", "width"], float, float]    # the picture's height (or width): least and most, metres


CARDS: dict[str, Card] = {
    # r13 決めたこと 12: Shinjuku Imperial Park's trees, the user's images of 2026-10-22 (docs_draft/park/). Willows stand
    # by the pond only; the treeline is a wide strip of mixed trees for the park's south and north edges. Oka Dojo's
    # garden takes the sakura and the black pine smaller (``layout.DOJO_TREES``).
    "zelkova": Card("park", "portrait", ("height", 20.0, 30.0)),          # ケヤキ
    "ginkgo": Card("park", "portrait", ("height", 20.0, 30.0)),           # イチョウ
    "camphor": Card("park", "portrait", ("height", 20.0, 28.0)),          # クスノキ
    "black-pine": Card("park", "portrait", ("height", 10.0, 16.0)),       # クロマツ
    "sakura": Card("park", "portrait", ("height", 10.0, 15.0)),           # 桜
    "momiji": Card("park", "portrait", ("height", 8.0, 12.0)),            # モミジ
    "willow": Card("park", "portrait", ("height", 10.0, 15.0)),           # ヤナギ
    "park-treeline": Card("park", "wide", ("height", 20.0, 30.0)),        # 木立の帯
    # r13 決めたこと 13: the slum across the river, the user's images of 2026-10-22 (docs_draft/slum/): seven low
    # buildings, ruins and shacks in wide strips and the shack tower upright (``layout._slum``, sector ``southbank``).
    "low-apartment": Card("slum", "wide", ("height", 14.0, 18.0)),        # 低いアパート
    "low-shops": Card("slum", "wide", ("height", 9.0, 12.0)),             # 低い商店
    "ruin-frame": Card("slum", "wide", ("height", 16.0, 20.0)),           # 骨組みの廃墟
    "ruin-collapsed": Card("slum", "wide", ("height", 12.0, 16.0)),       # 崩れかけの廃墟
    "shacks": Card("slum", "wide", ("height", 6.0, 9.0)),                 # 小屋の集まり
    "barracks": Card("slum", "wide", ("height", 6.0, 8.0)),               # バラック
    "container-homes": Card("slum", "wide", ("height", 8.0, 11.0)),       # コンテナの住まい
    "shack-tower": Card("slum", "portrait", ("height", 25.0, 35.0)),      # 小屋の塔
    # r13 決めたこと 14: the river running on into haze between its banks, the user's images of 2026-10-22
    # (docs_draft/river/), their wide near water cropped off (``assets/river/crop.json``). One stands across each end of
    # the river (``layout._river_vistas``, sector ``riverside``); its width is fitted to the river's banks there, the
    # range only bounds it.
    "river-east": Card("river", "wide", ("width", 135.0, 300.0)),          # 東の川の先
    "river-west": Card("river", "wide", ("width", 135.0, 300.0)),          # 西の川の先
    # r13 決めたこと 15: Hanayashiki's decorations, the user's images of 2026-10-22 (docs_draft/hanayashiki/): the haunted
    # house's storefront (``hanayashiki._deco_parts``: on the haunted house's west wall) and the neon panda (square,
    # so it takes a portrait slot and stands in it with transparent margins), on the deck's west edge and over its
    # entrance (``layout._hana_deco``).
    "haunted-house": Card("hanayashiki", "wide", ("width", 11.0, 13.0)),   # お化け屋敷の店構え
    "panda-neon": Card("hanayashiki", "portrait", ("height", 3.0, 9.0)),   # パンダのネオン
    # r13 決めたこと 16: the corporate arcologies of the central district, the user's images of 2026-10-22
    # (docs_draft/arcology/): far to the north-west behind Tokyo Tower (``layout._arcologies``, ``ARCOLOGIES``), each
    # one fixed height. Ruling 21 (r13a, live captures): at the decision's 400-600 m they stood no taller than the
    # ~200 m ring towers in front of them, so they are 1.8 times that (1-1.5 km arcologies 3-4 km away) and rise over
    # the city as megastructures.
    "iwayato": Card("arcology", "portrait", ("height", 1080.0, 1080.0)),              # イワヤトビル
    "shin-tokyo-denryoku": Card("arcology", "portrait", ("height", 810.0, 810.0)),  # 新東京電力
    "heiron": Card("arcology", "portrait", ("height", 900.0, 900.0)),               # ヘイロン
    "terraware": Card("arcology", "portrait", ("height", 900.0, 900.0)),            # テラウェア
    "iwasaki": Card("arcology", "portrait", ("height", 990.0, 990.0)),              # イワサキ
    "chihaya": Card("arcology", "portrait", ("height", 810.0, 810.0)),              # 千早
    "cfc": Card("arcology", "portrait", ("height", 720.0, 720.0)),                  # CFC
}

ATLASES: dict[str, tuple[str, ...]] = {          # each atlas's cards in packing order
    "park-a": ("zelkova", "ginkgo", "camphor", "black-pine", "sakura", "momiji", "willow", "park-treeline"),
    "slum-a": ("low-apartment", "low-shops", "ruin-frame", "ruin-collapsed", "shacks", "barracks", "container-homes",
               "shack-tower"),
    "river-a": ("river-east", "river-west"),
    "hanayashiki-deco": ("haunted-house", "panda-neon"),
    "arcology-a": ("iwayato", "shin-tokyo-denryoku", "heiron", "terraware", "iwasaki", "chihaya", "cfc"),
}
# 決めたこと 14 and 15 name these atlases' materials
MATERIAL_NAMES = {"river-a": "river_vista", "hanayashiki-deco": "hana_deco"}
# r13a final review M-10: atlases of two or three slots in a 4096 x 4096 image left four fifths of it empty: the river's
# two wide strips stack in 2048 x 2048, the storefront and the panda stand side by side in 4096 x 2048.
ATLAS_SIZES: dict[str, tuple[int, int]] = {"river-a": (2048, 2048), "hanayashiki-deco": (4096, 2048)}


def atlas_size(atlas: str) -> tuple[int, int]:
    """The atlas's (width, height) in pixels."""
    return ATLAS_SIZES.get(atlas, (ATLAS_SIZE, ATLAS_SIZE))


def pack(shapes: list[str], size: tuple[int, int] = (ATLAS_SIZE, ATLAS_SIZE)) -> list[tuple[int, int, int, int]]:
    """Places for slots of ``shapes`` in one atlas of ``size`` (width, height), in order: each at the first free place
    on the GRID, scanning rows from the top and each row from the left. Boxes are (left, top, right, bottom) in pixels,
    rows from the top."""
    cols, rows = size[0] // GRID, size[1] // GRID
    used = [[False] * cols for _ in range(rows)]
    out = []
    for shape in shapes:
        w, h = SHAPES[shape][0] // GRID, SHAPES[shape][1] // GRID
        spot = next(((cx, cy) for cy in range(rows - h + 1) for cx in range(cols - w + 1)
                     if not any(used[cy + j][cx + i] for j in range(h) for i in range(w))), None)
        if spot is None:
            raise ValueError(f"no room for a {shape} slot after {len(out)} slots")
        cx, cy = spot
        for j in range(h):
            for i in range(w):
                used[cy + j][cx + i] = True
        out.append((cx * GRID, cy * GRID, (cx + w) * GRID, (cy + h) * GRID))
    return out


def atlas_of(name: str) -> str:
    for atlas, names in ATLASES.items():
        if name in names:
            return atlas
    raise KeyError(name)


def material(atlas: str) -> str:
    """The material that draws ``atlas`` (``materials.MATERIALS``)."""
    return MATERIAL_NAMES.get(atlas, atlas.replace("-", "_"))


@lru_cache(maxsize=None)
def _places(atlas: str) -> dict[str, tuple[int, int, int, int]]:
    names = ATLASES[atlas]
    return dict(zip(names, pack([CARDS[n].shape for n in names], atlas_size(atlas))))


def slot_px(name: str) -> tuple[int, int, int, int]:
    """The card's slot (left, top, right, bottom) in pixels of its atlas, rows from the top."""
    return _places(atlas_of(name))[name]


def uv_rect(name: str) -> tuple[float, float, float, float]:
    """The slot as (u0, v0, u1, v1) with V up from the image's bottom, like ``mayoiga.uv_rect``."""
    left, top, right, bottom = slot_px(name)
    w, h = atlas_size(atlas_of(name))
    return (left / w, 1.0 - bottom / h, right / w, 1.0 - top / h)


@lru_cache(maxsize=None)
def table(folder: str) -> dict[str, dict[str, list[int]]]:
    """``assets/<folder>/cards.json``, as the prepare tool wrote it."""
    return json.loads((ASSETS / folder / "cards.json").read_text(encoding="utf-8"))


def content(name: str) -> tuple[float, float, float, float]:
    """The picture's box inside its slot as fractions (x0, y0, x1, y1): x from the slot's left edge, y from its BOTTOM
    edge (V up, like ``uv_rect``)."""
    entry = table(CARDS[name].folder)[name]
    w, h = entry["slot"]
    x0, y0, x1, y1 = entry["content"]                # pixels, origin at the slot's top left
    return (x0 / w, 1.0 - y1 / h, x1 / w, 1.0 - y0 / h)


def quad_size(name: str, size: float) -> tuple[float, float]:
    """The whole slot's width and height in metres when the picture's height (or width, as the catalogue says) is
    ``size``."""
    x0, y0, x1, y1 = content(name)
    w_px, h_px = SHAPES[CARDS[name].shape]
    if CARDS[name].size[0] == "height":
        h = size / (y1 - y0)
        return h * w_px / h_px, h
    w = size / (x1 - x0)
    return w, w * h_px / w_px


def extent(name: str, size: float) -> tuple[float, float]:
    """The picture's own width and height in metres at ``size``."""
    w, h = quad_size(name, size)
    x0, y0, x1, y1 = content(name)
    return (x1 - x0) * w, (y1 - y0) * h


def ends(name: str, x: float, z: float, size: float, yaw: float,
         mirror: bool = False) -> tuple[tuple[float, float], tuple[float, float]]:
    """The quad's left and right ends in plan, as a viewer facing its front sees them."""
    w, _ = quad_size(name, size)
    x0, _, x1, _ = content(name)
    mid = 1.0 - (x0 + x1) / 2 if mirror else (x0 + x1) / 2      # the picture's middle, from the quad's left end
    a = math.radians(yaw)
    rx, rz = -math.cos(a), math.sin(a)                          # to the viewer's right
    return ((x - rx * mid * w, z - rz * mid * w), (x + rx * (1.0 - mid) * w, z + rz * (1.0 - mid) * w))


def _quad(name: str, x: float, z: float, bottom: float, size: float, yaw: float,
          mirror: bool) -> tuple[list[g.Vec3], list[tuple[float, float]]]:
    """One card's corners (left bottom, right bottom, right top, left top, seen from the front), wound to face ``yaw``,
    and their UVs."""
    u0, v0, u1, v1 = uv_rect(name)
    _, h = quad_size(name, size)
    y0 = bottom - content(name)[1] * h
    (lx, lz), (rx, rz) = ends(name, x, z, size, yaw, mirror)
    left_u, right_u = (u1, u0) if mirror else (u0, u1)
    verts = [(lx, y0, lz), (rx, y0, rz), (rx, y0 + h, rz), (lx, y0 + h, lz)]
    uv = [(left_u, v0), (right_u, v0), (right_u, v1), (left_u, v1)]
    n = g.face_normal(verts)
    a = math.radians(yaw)
    if n[0] * math.sin(a) + n[2] * math.cos(a) < 0.0:
        verts, uv = verts[::-1], uv[::-1]
    return verts, uv


def card(part: str, name: str, x: float, z: float, bottom: float, size: float, yaw: float,
         mirror: bool = False) -> g.MeshData:
    """One upright card as a single quad with explicit UVs (see the module doc), in its atlas's material."""
    verts, uv = _quad(name, x, z, bottom, size, yaw, mirror)
    return g.MeshData(part, tuple(verts), ((0, 1, 2, 3),), material(atlas_of(name)), tuple(uv))


def crossed(part: str, name: str, x: float, z: float, bottom: float, size: float, yaw: float,
            mirror: bool = False) -> g.MeshData:
    """Two cards crossed at right angles through the picture's middle: one facing ``yaw``, the other ``yaw`` + 90 and
    mirrored the other way, so the two sides of the cross do not repeat each other. One mesh of two quads."""
    a, ua = _quad(name, x, z, bottom, size, yaw, mirror)
    b, ub = _quad(name, x, z, bottom, size, yaw + 90.0, not mirror)
    return g.MeshData(part, tuple(a + b), ((0, 1, 2, 3), (4, 5, 6, 7)), material(atlas_of(name)), tuple(ua + ub))


def placed(c: dict[str, Any], cross: bool = True) -> g.MeshData:
    """A card the layout placed (``id``, ``kind``, ``x``, ``z``, ``bottom``, ``size``, ``yaw``, ``mirror``)."""
    build = crossed if cross else card
    return build(c["id"], c["kind"], c["x"], c["z"], c["bottom"], c["size"], c["yaw"], c["mirror"])
