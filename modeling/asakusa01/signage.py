"""Signs, screens and holograms (Spec 5.1-4, 5.2, 6.4, 6.5; stage 4b) — the pure-Python half.

The sign textures are atlases of fixed cells (``ATLASES``); ``signs.py`` renders the text into them with
Pillow, and the geometry here maps each sign's front face onto its cell with explicit UVs (U to the viewer's
right, V up). Every sign is a child of the object it hangs on (Spec 6.2), built in that object's sector:

* ``<row>-signs``: a shop-name board on the outer edge of each shop's pent roof (lit, like painted wood);
* an AR advert device over each closed shutter (``shutter_screens``; #288: its faces are built in Resonite, not here);
* ``<row>-ticker``: a scrolling LED strip under the eave beam;
* ``bldg-back-*-blades``: vertical blade signs between the window columns of the buildings behind the shops;
* ``bldg-back-*-billboard``: the frame of a rooftop advert, its AR device on the frame (``billboard_screen``);
* ``kaminarimon-lantern-band`` / ``hondo-lantern-band``: an e-paper band scrolling round the great lanterns;
* the sponsors' AR holograms in front of the Hozomon (``hozomon.sponsor_screens``); ``plaza-guide``: a guide.

Sign choices use their own random streams (``{SEED}:signs:{owner}``), so the buildings keep theirs.
"""
from __future__ import annotations

import math
import random
from collections.abc import Sequence
from dataclasses import dataclass

from modeling.asakusa01 import SEED
from modeling.asakusa01 import geometry as g
from modeling.asakusa01.ar_screens import Screen, device, single
from modeling.asakusa01.blade_runtime import SIZE as BLADE
from modeling.asakusa01.materials import MATERIALS

UV = tuple[float, float, float, float]          # u0, v0, u1, v1


@dataclass(frozen=True)
class Atlas:
    """A sign texture of ``size`` pixels split into a ``grid`` of equal cells (row 0 at the top of the image)."""
    name: str
    size: tuple[int, int]
    grid: tuple[int, int]

    @property
    def cells(self) -> int:
        return self.grid[0] * self.grid[1]

    def cell_px(self, index: int) -> tuple[int, int, int, int]:
        """Pixel box (left, top, right, bottom) of a cell."""
        cols, rows = self.grid
        if not 0 <= index < self.cells:
            raise IndexError(f"{self.name} has no cell {index}")
        w, h = self.size[0] // cols, self.size[1] // rows
        c, r = index % cols, index // cols
        return (c * w, r * h, (c + 1) * w, (r + 1) * h)

    def cell_uv(self, index: int, inset: float = 0.0) -> UV:
        """UV rectangle of a cell (V up, so image row 0 is at the top), shrunk by ``inset`` of a cell."""
        cols, rows = self.grid
        left, top, right, bottom = self.cell_px(index)
        u0, u1 = left / self.size[0], right / self.size[0]
        v0, v1 = 1.0 - bottom / self.size[1], 1.0 - top / self.size[1]
        du, dv = (u1 - u0) * inset, (v1 - v0) * inset
        return (u0 + du, v0 + dv, u1 - du, v1 - dv)


ATLASES: dict[str, Atlas] = {
    "sign-boards": Atlas("sign-boards", (2048, 2048), (4, 16)),      # 512 x 128 cells, 4:1 boards
    "sign-blades": Atlas("sign-blades", (2048, 2048), (8, 2)),       # 256 x 1024 cells, 1:4 blades
    "holo": Atlas("holo", (2048, 1024), (2, 4)),                     # 1024 x 256 cells, 4:1 panels
    "holo-sponsors": Atlas("holo-sponsors", (1024, 1024), (1, 4)),   # 1024 x 256 cells, 4:1; the last is spare
    "holo-prices": Atlas("holo-prices", (1024, 512), (2, 4)),        # 512 x 128 cells, 4:1 price tags (B4)
}
STRIPS = {
    "ticker": (8192, 128),
    "band-kaminarimon": (2048, 128),
    "band-hozomon": (2048, 128),
    "band-hondo": (2048, 128),
}
CYBER_LANTERNS = Atlas("cyber-lanterns", (1536, 1024), (3, 2))   # 512 x 512 cells: (kaminarimon, hozomon, hondo) x (front, back)
# The closed shutters (row, bay) that carry an AR advert device, in DisplayID order (#288, Spec 5): every closed one.
SHUTTER_ADS: tuple[tuple[str, int], ...] = (
    ("nakamise-w3", 0), ("nakamise-w4", 0), ("nakamise-w4", 1), ("nakamise-e1", 4), ("nakamise-e2", 1),
    ("nakamise-e3", 2), ("nakamise-e4", 1), ("nakamise-e4", 2),
)

# Shop names on the pent-roof boards (cell k of ``sign-boards``): souvenirs and N◎VA's cyber goods (Spec F-6, 5.2).
SHOP_NAMES: tuple[tuple[str, str], ...] = (
    ("雷おこし", "kawara"), ("人形焼", "red"), ("電脳木刀", "neon"), ("扇子・和傘", "kawara"), ("手拭い", "indigo"),
    ("義体面", "neon"), ("招き猫", "red"), ("せんべい", "kawara"), ("甘酒・団子", "indigo"), ("門松", "kawara"),
    ("SOUVENIR", "neon"), ("揚げまんじゅう", "red"), ("簪・櫛", "indigo"), ("電脳おみくじ", "neon"),
    ("きびだんご", "kawara"), ("木刀", "red"), ("ネオ人形焼", "neon"), ("和紙", "indigo"), ("CYBER KATANA", "neon"),
    ("江戸切子", "kawara"), ("欢迎光临", "red"), ("기념품", "indigo"), ("提灯", "red"), ("お面", "kawara"),
    ("光る招き猫", "neon"), ("佃煮", "indigo"), ("草履", "kawara"), ("義眼レンズ", "neon"), ("雷おこし本舗", "red"),
    ("あんみつ", "indigo"), ("PACHI-SOUVENIR", "neon"), ("刃物", "kawara"), ("浮世絵", "indigo"),
    ("人形焼本舗", "red"), ("電脳根付", "neon"), ("七味", "kawara"), ("두부과자", "indigo"), ("扇子", "red"),
    ("ホロ写真", "neon"), ("こけし", "kawara"),
)
# Vertical blade signs (cell k of ``sign-blades``): the mixed-use buildings' tenants, in four scripts.
BLADE_TEXTS: tuple[tuple[str, str], ...] = (
    ("義体クリニック", "cyan"), ("雀荘", "red"), ("居酒屋", "amber"), ("按摩", "magenta"), ("質屋", "amber"),
    ("ネットカフェ", "cyan"), ("中華料理", "red"), ("한식당", "magenta"), ("カラオケ", "magenta"),
    ("ホテル", "cyan"), ("両替", "amber"), ("占い", "magenta"), ("BAR", "red"), ("電脳診療所", "cyan"),
    ("麻雀", "amber"), ("拉面", "red"),
)
# Holo panels (cell k of ``holo``): sponsors from TNX (Spec 5.2: a cultural asset as a corporate billboard).
HOLO_TEXTS: tuple[tuple[str, str], ...] = (
    ("IWASAKI GROUP", "イワサキ・グループ"), ("YAOYOROZU", "ヤオヨロズ・グループ"),
    ("TERRAWARE", "テラウェア・コーポレーション"), ("SENSO-JI ↑", "浅草寺 / 浅草寺 / 센소지"),
    ("KAMINARIMON", "雷門 / 雷门 / 가미나리몬"), ("NAKAMISE", "仲見世 / 仲见世 / 나카미세"),
)
# Holo price tags over the goods on the Nakamise counters (cell k of ``holo-prices``; B4, Spec 5.2 ホロの値札): the
# Meshy goods they price and the price; every tag also carries ``PRICE_NOTE``. Cells 6 and 7 are spare.
PRICE_TAGS: tuple[tuple[str, str], ...] = (
    ("okoshi-display", "¥500"), ("ningyoyaki-display", "¥800"), ("bokken-stand", "¥9,800"),
    ("mask-rack", "¥4,800"), ("maneki-neko", "¥1,980"), ("kadomatsu", "¥12,000"),
)
PRICE_NOTE = "TAX FREE / 免税 / 면세"
TICKER_TEXT = ("★ ようこそ浅草へ ★ WELCOME TO ASAKUSA ★ 欢迎来到浅草 ★ 아사쿠사에 오신 것을 환영합니다 ★ "
               "本日の降水確率 12% ★ N◎VA SKYTREE 展望台 営業中 ★ ")
BAND_TEXTS = {
    "band-kaminarimon": "雷門 ◆ KAMINARIMON ◆ 欢迎 ◆ 환영 ◆ ",
    "band-hozomon": "宝蔵門 ◆ HOZOMON ◆ N◎VA ◆ ",
    "band-hondo": "浅草寺 ◆ SENSO-JI ◆ 南無観世音菩薩 ◆ ",
}
TICKER_ASPECT = STRIPS["ticker"][0] / STRIPS["ticker"][1]
# The Hozomon's sponsors (cell k of ``holo-sponsors``, Spec 5.2): corporations named in TNX, each with an emblem
# drawn here (``signs.EMBLEMS``) and its own colour — name, name in katakana, emblem, colour.
SPONSORS: tuple[tuple[str, str, str, tuple[int, int, int]], ...] = (
    ("CHIHAYA", "千早グループ", "orbit", (255, 120, 220)),
    ("IWASAKI", "イワサキ", "rock", (255, 120, 70)),
    ("TERRAWARE", "テラウェア・コーポレーション", "globe", (90, 255, 170)),
)


def rng(owner: str) -> random.Random:
    return random.Random(f"{SEED}:signs:{owner}")


def board(name: str, centre: Sequence[float], width: float, height: float, yaw_deg: float, uv: UV, material: str,
          depth: float = 0.03) -> g.MeshData:
    """A thin board whose front faces ``yaw_deg`` (clockwise from north), its UVs on the front reading left to
    right as seen from the front. The back carries the same UVs (mirrored, seen only from behind)."""
    u0, v0, u1, v1 = uv
    # Local frame: the front faces +Z, so a viewer looks along -Z and has -X on the right.
    grid = [[(width / 2, -height / 2, 0.0), (-width / 2, -height / 2, 0.0)],
            [(width / 2, height / 2, 0.0), (-width / 2, height / 2, 0.0)]]
    uvs = [[(u0, v0), (u1, v0)], [(u0, v1), (u1, v1)]]
    local = g.thick_sheet(name, grid, (0.0, 0.0, -depth), material, uvs)
    placed = g.transformed_xyz(local, 0.0, math.radians(yaw_deg), 0.0, centre)
    return g.MeshData(placed.name, placed.vertices, placed.faces, placed.material, local.uv)


def arc_band(name: str, cx: float, cz: float, radius: float, y0: float, y1: float, a0: float, a1: float,
             u0: float, u1: float, material: str, depth: float = 0.03, segments: int = 24) -> g.MeshData:
    """A closed curved band (an arc of a ring between angles ``a0``..``a1``, radians from south towards east),
    its outer face mapped U ``u0``..``u1`` around the arc (to the right as seen from outside) and V 0..1 up."""
    outer: list[g.Vec3] = []
    inner: list[g.Vec3] = []
    uv: list[tuple[float, float]] = []
    for k in range(segments + 1):
        t = k / segments
        a = a0 + (a1 - a0) * t
        sx, sz = math.sin(a), -math.cos(a)
        for y, v in ((y0, 0.0), (y1, 1.0)):
            outer.append((cx + radius * sx, y, cz + radius * sz))
            inner.append((cx + (radius - depth) * sx, y, cz + (radius - depth) * sz))
            uv.append((u0 + (u1 - u0) * t, v))
    n = len(outer)
    verts = outer + inner
    faces: list[tuple[int, ...]] = []
    for k in range(segments):
        a, b = 2 * k, 2 * (k + 1)                      # bottom vertices of this column and the next
        faces.append((a, b, b + 1, a + 1))              # outer
        faces.append((n + a, n + a + 1, n + b + 1, n + b))     # inner
        faces.append((a, n + a, n + b, b))              # bottom
        faces.append((a + 1, b + 1, n + b + 1, n + a + 1))     # top
    last = 2 * segments
    faces.append((0, 1, n + 1, n))                      # end caps
    faces.append((last, n + last, n + last + 1, last + 1))
    m = g.mesh(name, verts, faces, material)
    return g.outward(g.MeshData(m.name, m.vertices, m.faces, m.material, tuple(uv + uv)))


def strip_uv(length: float, height: float, aspect: float) -> tuple[float, float]:
    """U range of a scrolling strip: the texture keeps its aspect, so one repeat covers ``height * aspect``."""
    return (0.0, length / (height * aspect))


# --------------------------------------------------------------------------- Nakamise shop rows (A2)

BOARD_H = 0.45            # shop-name boards: 4:1 like their cells (1.8 m wide), low enough to show the ticker above
TICKER_H = 0.24


def shop_cell(first: int, k: int) -> int:
    """The ``SHOP_NAMES`` cell of the ``k``-th shop of a row whose first shop is the ``first``-th along Nakamise (the
    rows in layout order). ``props.shops`` names the shops by it too, so goods follow their boards."""
    return (first + k) % len(SHOP_NAMES)


def _street(m: dict) -> tuple[float, float, float]:
    """A shop row's side (+1: the east row, its street on its low-x face), its street face's x and the yaw that
    faces the street's centre line."""
    s = 1.0 if m["min"][0] > 0 else -1.0
    return s, (m["min"][0] if s > 0 else m["max"][0]), (270.0 if s > 0 else 90.0)


def shop_signs(name: str, m: dict, bays: Sequence[tuple[float, float, bool]], first: int) -> list[g.Assembly]:
    """A shop row's name boards (one per shop, cells ``first``.. of ``sign-boards``, standing on the pent roof's
    street edge) and a ticker under its eave beam. ``bays`` are the shops' (z from, z to, closed) along the row, as
    ``nakamise.shop_row`` collects them. The closed shops' advert screens are AR devices (``shutter_screens``)."""
    from modeling.asakusa01.nakamise import GROUND, PENT, UPPER    # the row's storeys (nakamise imports this module)

    (_, y0, z0), (_, _, z1) = m["min"], m["max"]
    s, street, facing = _street(m)
    pent_lo = y0 + GROUND + 0.4                     # the pent roof's street edge (nakamise.pent_roof)
    meta = {"masses": [], "parent": name}
    boards = []
    atlas = ATLASES["sign-boards"]
    for k, (za, zb, _) in enumerate(bays):
        cell = shop_cell(first, k)
        material = "sign_board_neon" if SHOP_NAMES[cell][1] == "neon" else "sign_board"
        width = min(4 * BOARD_H, (zb - za) - 0.3)
        boards.append(board(f"board-{k}", (street - s * (PENT - 0.06), pent_lo + 0.03 + BOARD_H / 2, (za + zb) / 2),
                            width, BOARD_H, facing, atlas.cell_uv(cell, 0.01), material))
    out = [g.Assembly("signs", f"{name}-signs", "nakamise", (0.0, 0.0, 0.0), boards, dict(meta))]
    length = (z1 - z0) - 0.6
    u0, u1 = strip_uv(length, TICKER_H, TICKER_ASPECT)
    ticker = board("ticker", (street - s * 0.03, y0 + UPPER - 0.34 - TICKER_H / 2, (z0 + z1) / 2), length, TICKER_H,
                   facing, (u0, 0.0, u1, 1.0), "ticker", depth=0.02)
    out.append(g.Assembly("ticker", f"{name}-ticker", "nakamise", (0.0, 0.0, 0.0), [ticker], dict(meta)))
    return out


def shutter_key(row: str, bay: int) -> str:
    return f"shutter-{row}-{bay}"


def shutter_screens(name: str, m: dict, bays: Sequence[tuple[float, float, bool]]) -> list[Screen]:
    """The AR advert devices in front of a shop row's closed shutters (#288; children of the row ``name``): a 2:1
    face on the row's street face across each shutter, over the shop floor and under the shutter box (the shutter
    stands 3 cm behind it)."""
    from modeling.asakusa01.nakamise import GROUND  # nakamise imports this module

    y0 = m["min"][1]
    _, street, facing = _street(m)
    bottom, top = y0 + 0.13, y0 + GROUND - 0.47     # over the shop floor (12 cm), under the shutter box
    side = top - bottom                             # 2:1 creative frame across the shutter
    return [device(shutter_key(name, k), "shutter", name, single((street, (bottom + top) / 2, (za + zb) / 2), facing),
                   side, side / 2)
            for k, (za, zb, closed) in enumerate(bays) if closed]


# --------------------------------------------------------------------------- mixed-use buildings (A2)

# BLADE preserves the aspect ratio of one half of the supplied two-column shop sheets.
BLADE_GAP = 0.15          # clear of the slab lips (0.12 deep)
BILLBOARD = (6.0, 3.0)    # rooftop advert screens (2:1 like the creative frames)
BILLBOARDS = ("back-w2", "back-w3", "back-e3")      # the buildings with one, in DisplayID order (#288, Spec 5)


def blade_signs(name: str, m: dict, parts: Sequence[g.MeshData]) -> list[g.Assembly]:
    """Open rims and brackets for one or two blade signs on the street face of a building behind the
    shops, above the shop roofs, each on a seam between window columns (``nakamise.window_columns``: nothing else
    is fitted there) away from the downspout; both faces carry the text, read along the street."""
    from modeling.asakusa01 import STOREY
    from modeling.asakusa01.nakamise import window_columns

    (x0, y0, z0), (x1, y1, z1) = m["min"], m["max"]
    inward = 1.0 if x0 < 0 else -1.0                # towards the street
    face = x1 if inward > 0 else x0
    n, _ = window_columns(z0, z1)
    pipes = [g.bounds([p]) for p in parts if p.name == "downspout"]
    seams = [z for z in (z0 + (z1 - z0) * k / n for k in range(1, n))
             if all(not (lo[2] - 0.6 < z < hi[2] + 0.6) for lo, hi in pipes)]
    floor = math.ceil((7.0 - y0 - 0.6) / STOREY)    # the first storey whose brackets clear the shop roofs
    yb = y0 + floor * STOREY + 0.6                  # brackets between the slab lips
    if not seams or yb + BLADE[1] > y1 - 0.5:
        return []
    pick = rng(name)
    chosen = sorted(pick.sample(seams, min(len(seams), pick.choice((1, 2)))))
    out: list[g.MeshData] = []
    centres = []
    for j, z in enumerate(chosen):
        xc, yc = face + inward * (BLADE_GAP + BLADE[0] / 2), yb + BLADE[1] / 2
        centres.append((xc, yc, z))
        # The full old backing box blocked transparency. Only 3 cm perimeter rails remain;
        # native runtime quads fill the aperture, with no baked opaque text faces.
        for side in (-1, 1):
            out.append(g.box(f"blade-{j}-frame-x{side}", (xc + side * (BLADE[0] / 2 + .015), yc, z),
                             (.03, BLADE[1] + .06, .06), "bldg_metal"))
            out.append(g.box(f"blade-{j}-frame-y{side}", (xc, yc + side * (BLADE[1] / 2 + .015), z),
                             (BLADE[0], .03, .06), "bldg_metal"))
        for k, y in enumerate((yb + 0.4, yb + BLADE[1] - 0.4)):
            out.append(g.box(f"blade-{j}-arm{k}", (face + inward * BLADE_GAP / 2, y, z), (BLADE_GAP, 0.08, 0.08),
                             "bldg_metal"))
    return [g.Assembly("blades", f"{name}-blades", "nakamise", (0.0, 0.0, 0.0), out,
                       {"masses": [], "parent": name, "blade_centres": centres})]


def _billboard_at(m: dict) -> tuple[float, float, float, float, float]:
    """A rooftop advert's frame: its centre x, which way the street lies (+1: +X), its centre z, its centre height
    and its lower edge."""
    (x0, _, z0), (x1, y1, z1) = m["min"], m["max"]
    inward = 1.0 if x0 < 0 else -1.0                # towards the street
    face = x1 if inward > 0 else x0
    bottom = y1 + 1.8                               # the lower edge shows over the parapet from across the street
    return face - inward * 0.7, inward, (z0 + z1) / 2, bottom + BILLBOARD[1] / 2, bottom   # 0.5 m behind the parapet


def billboard(name: str, m: dict) -> g.Assembly:
    """A rooftop advert's frame on two posts behind the parapet on the roof's street edge, facing the street over
    the shop roofs (a screen facing down the street would hide behind the next building); its screen is an AR
    device (``billboard_screen``)."""
    y1 = m["max"][1]
    w, h = BILLBOARD
    x, _, zc, yc, bottom = _billboard_at(m)
    # A border of four bars round the screen's rectangle, nothing behind it: the translucent advert shows the sky
    # through (Spec revision 1). The bars are 0.1 m wide, as far as the old box stuck out, and 0.08 m deep.
    parts = [g.box("frame-top", (x, bottom + h + 0.05, zc), (0.08, 0.1, w + 0.2), "bldg_metal"),
             g.box("frame-bottom", (x, bottom - 0.05, zc), (0.08, 0.1, w + 0.2), "bldg_metal"),
             *(g.box(f"frame-side-{k}", (x, yc, zc + d * (w + 0.1) / 2), (0.08, h, 0.1), "bldg_metal")
               for k, d in enumerate((-1, 1)))]
    for k, z in enumerate((zc - w / 2 + 0.4, zc + w / 2 - 0.4)):
        parts.append(g.box(f"post-{k}", (x, (y1 + bottom) / 2, z), (0.2, bottom - y1, 0.2), "bldg_metal"))
    return g.Assembly("billboard", f"{name}-billboard", "nakamise", (0.0, 0.0, 0.0), parts,
                      {"masses": [], "parent": name})


def billboard_screen(name: str, m: dict) -> Screen:
    """The AR advert device on a rooftop advert's frame (#288; a child of ``<name>-billboard``): one face 6 cm in
    front of the frame's middle, facing the street."""
    x, inward, zc, yc, _ = _billboard_at(m)
    return device(f"billboard-{name.removeprefix('bldg-')}", "billboard", f"{name}-billboard",
                  single((x + inward * 0.06, yc, zc), 90.0 if inward > 0 else 270.0), *BILLBOARD)


# --------------------------------------------------------------------------- lanterns and holograms


def lantern_band(name: str, owner: str, sector: str, x: float, y_mid: float, z: float, radius: float,
                 material: str, height: float = 0.8) -> g.Assembly:
    """An e-paper band round a great lantern's waist, its text scrolling (two closed half rings)."""
    strip_w, strip_h = STRIPS[MATERIALS[material].image]           # the band texture the material shows
    aspect = strip_w / strip_h
    r = radius + 0.03
    repeats = max(1, round(math.tau * r / (height * aspect)))
    halves = [arc_band(f"band-{k}", x, z, r, y_mid - height / 2, y_mid + height / 2, math.pi * k, math.pi * (k + 1),
                       repeats * k / 2, repeats * (k + 1) / 2, material) for k in (0, 1)]
    return g.Assembly("band", name, sector, (0.0, 0.0, 0.0), halves, {"masses": [], "parent": owner})


def holo_panel(name: str, centre: Sequence[float], width: float, cell: int, yaw: float) -> g.MeshData:
    return board(name, centre, width, width / 4, yaw, ATLASES["holo"].cell_uv(cell, 0.005), "holo_text", depth=0.02)


# --------------------------------------------------------------------------- holo garlands (A4)

# The streamers of the holo garlands over Nakamise (``overhead.holo_garlands``): four ribbon patterns side by side,
# one per column, each repeating down the texture's height (drawn by ``signs.holo_garland``).
GARLAND = Atlas("holo-garland", (512, 2048), (4, 1))
