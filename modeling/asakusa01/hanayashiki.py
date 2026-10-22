"""Sector ``hanayashiki`` (r13 決めたこと 10, Task 8): Hanayashiki (花やしき), Asakusa's old amusement park east of the
temple, rebuilt as a neon amusement deck on a concrete podium in place of stage 1's wheel and coaster.

Backdrop, not walkable: it is seen from the air and from above the precinct's east buildings (camera ``east``), so its
parts are large and bright rather than fine. The plan comes from ``layout._hanayashiki`` (``data["hanayashiki"]``); +X
is east, +Z north, and the site lies to the west. Ten objects, one mesh each, every part in world coordinates:

- ``hanayashiki-podium``: three concrete storeys up to the deck (14 m), each set back on the west and the south so the
  storey below makes a terrace with a parapet; shopfronts (windows, a lit strip, a name board from ``sign-boards``)
  round the first storey, window bands on the upper two, a neon band under every storey's top, blade signs
  (``sign-blades``) on the south faces, the deck's paving and railing, the external stairs up the west side and pipes
  on the east and north faces
- ``hanayashiki-tower``: the neon tower 「花やしき」 on the deck's south-west: a plinth, a dark column 78 m over the
  deck wound with two neon helices, a funnel up to the drum (12 m across, 6 m high, its top 98 m over the ground: Ruling
  12/14) with violet neon rims, 「花やしき」 round the drum twice (the first facing the site's middle, ``tower.faces``),
  a dome, an antenna and a red beacon
- ``hanayashiki-coaster``: the roller coaster's closed loop (``coaster.path``) round the rides: two rails, a pink neon
  spine under them, ties, steel supports from the deck (an A-frame where the track runs high) and a train of four cars
- ``hanayashiki-carousel``: the carousel: base, turning floor, centre column, posts, a red and white striped roof with
  a lit valance and a finial, twelve horses on poles
- ``hanayashiki-cups``: the teacups: base, turntable with a neon rim, a teapot in the middle and six cups on saucers
- ``hanayashiki-disko``: the DISKO: base, hub, a tilted disc with a neon rim and seats round it
- ``hanayashiki-haunted``: the haunted house: a dark block under a gabled roof, a red-lit door and cyan windows facing
  west
- ``hanayashiki-pandas``: the panda cars' track (a floor and a low fence) with four panda cars
- ``hanayashiki-deco``: the user's two pictures (r13 決めたこと 15, ``cards``, atlas ``hanayashiki-deco``): the haunted
  house's storefront on its west wall, a neon panda 8 m tall on the deck's west edge (braced by two posts behind it,
  a dark quad on its back facing away from the site: final review M-7) and a small one on a gate over the deck's
  entrance, all facing the site
- ``hanayashiki-signs``: the neon signs (``hana_signs``: the atlas ``hanayashiki-signs`` drawn by ``signs.py``) on dark
  boards, all facing west towards the site: 「花やしき」 across the second storey's west wall and down a pylon at the
  podium's south-west corner, 「DISKO」 behind the DISKO, 「お化け屋敷」 over the haunted house's door and
  「パンダカー」 over the panda track's west end

Every part is a closed, outward solid (the signs are thin boards), but the pictures and the panda's back (single
quads) and the podium's parts that stand on the part under them or reach under the ground: the storeys, the deck's
paving, the terraces' parapets and the stairs' treads and landings leave out their downward faces, which nobody sees
(``meta["open_below"]``; r13a Ruling 19, final review M-1). The podium alone carries a wear family (its concrete):
``meta["refine"]`` keeps the build's subdivision coarse and ``meta["tint"]`` darkens the concrete.
"""
from __future__ import annotations

import math
import re
from typing import Any

from modeling.asakusa01 import cards
from modeling.asakusa01 import geometry as g
from modeling.asakusa01 import signage, wa
from modeling.asakusa01.sectors import register

CONCRETE, PAVING, GLASS = "bldg_concrete", "promenade", "bldg_glass"
STEEL, DARK, PLATE = "rail", "bollard", "armour"
RED, WHITE, YELLOW = "hana_red", "car_white", "crane"
SIGN = "hana_signs"
BANDS = ("led_magenta", "led", "neon_violet")   # the neon band under the first, second and third storey's top
REFINE = 10.0                                   # the build's vertex-colour grid on the podium: seen from 100 m and more
                                                # (Ruling 19: 4.0 grew the podium five-fold in the build)
TINT = {CONCRETE: (0.6, 0.6, 0.64)}             # the podium's concrete darker than the Nakamise buildings'

# The sign atlas ``hanayashiki-signs`` (``signs.hanayashiki_signs`` draws it): pixel boxes (left, top, right, bottom).
SIGN_IMAGE = (2048, 2048)
SIGN_CELLS = {"hana": (0, 0, 2048, 512),          # 「花やしき」 across, 4:1
              "hana-v": (1664, 512, 2048, 2048),  # 「花やしき」 down, 1:4
              "panda": (0, 512, 1664, 928),       # 「パンダカー」, 4:1
              "obake": (0, 928, 1664, 1344),      # 「お化け屋敷」, 4:1
              "disko": (0, 1344, 1248, 1760)}     # 「DISKO」, 3:1

# Podium (heights over the storey's top or bottom, metres).
DECK_SLAB = 0.2                     # the deck's paving on the third storey
BAND = (0.45, 0.2, 0.1)             # neon band: its top under the storey's top, height, proud of the wall
PARAPET = (1.0, 0.25)               # the terraces' parapet: height, thickness
RAIL = (1.1, 4.5, 0.1)              # the deck's railing: height, posts about this far apart, in from the edge
SHOP_BAY = 9.0                      # shopfronts round the first storey about this wide
SHOP_GLASS = (6.6, 0.4, 3.4)        # window width, sill and head over the ground
SHOP_STRIP = (3.55, 3.8)            # the lit strip over the window
SHOP_BOARD = (2.6, 0.65, 4.25)      # name board: width, height, centre over the ground
SHOP_FIRST = 11                     # the first shopfront's cell of ``sign-boards`` (the others follow in turn)
BLADE = (1.1, 4.4, 0.3)             # blade signs on the south faces: width, height, gap from the wall
BLADE_FIRST = 3
PIPE_R = 0.22

# Tower.
PLINTH = (4.0, 3.0)                 # radius, height
FUNNEL = 2.5                        # the funnel under the drum, from the column's radius out to the drum's
HELIX = (5, 12, 0.25, 0.14)         # turns, points per turn, off the column's surface, tube radius
SIGN_BAND = (1.0, 0.12)             # 「花やしき」 round the drum: in from its top and bottom, off its surface

# Coaster.
GAUGE, RAIL_R = 1.1, 0.09
SPINE = (0.55, 0.28)                # the spine's drop under the rails and its radius
SUPPORT_EVERY = 4                   # a support under about every fourth point of the path
SUPPORT_CLEAR = 1.2                 # a support's feet keep this far off the rides, the tower's plinth, the deck's edge
A_FRAME = 11.0                      # over this rise a support is an A-frame
CARS = 4

# Rides.
ROOF = (5.2, 8.0, 0.7)              # carousel: eave and ridge over the deck, the roof's reach past the base
HORSES = (12, 4.6)
CUPS = (6, 4.4)
DISKO_TILT = math.radians(12.0)
SEATS = 10


def _box(name: str, lo: tuple[float, float, float], hi: tuple[float, float, float], material: str) -> g.MeshData:
    return g.box(name, [(lo[k] + hi[k]) / 2 for k in range(3)], [hi[k] - lo[k] for k in range(3)], material)


def _open_below(m: g.MeshData) -> g.MeshData:
    """``m`` without its downward faces (Ruling 19): for a part whose underside lies on the top of the part under it
    or under the ground, so the build does not subdivide and colour faces nobody sees."""
    faces = tuple(f for f in m.faces if g.face_normal([m.vertices[i] for i in f])[1] > -0.5)
    return g.MeshData(m.name, m.vertices, faces, m.material, m.uv)


def sign_uv(cell: str, inset: float = 2.0) -> signage.UV:
    """UV rectangle of a cell of ``hanayashiki-signs`` (V up), ``inset`` pixels in from its edges."""
    left, top, right, bottom = SIGN_CELLS[cell]
    w, h = SIGN_IMAGE
    return ((left + inset) / w, 1.0 - (bottom - inset) / h, (right - inset) / w, 1.0 - (top + inset) / h)


def sign_aspect(cell: str) -> float:
    left, top, right, bottom = SIGN_CELLS[cell]
    return (right - left) / (bottom - top)


# --------------------------------------------------------------------------- podium

FACING = {"w": 270.0, "e": 90.0, "s": 180.0, "n": 0.0}


Rect = tuple[float, float, float, float]          # a plan rectangle (x0, x1, z0, z1)


def _on_wall(name: str, rect: Rect, side: str, s0: float, s1: float, y0: float, y1: float, out0: float, out1: float,
             material: str) -> g.MeshData:
    """A box on the ``side`` wall of the plan ``rect`` (x0, x1, z0, z1): along the wall from ``s0`` to ``s1``, from
    ``out0`` to ``out1`` out from it."""
    x0, x1, z0, z1 = rect
    if side == "w":
        return _box(name, (x0 - out1, y0, s0), (x0 - out0, y1, s1), material)
    if side == "e":
        return _box(name, (x1 + out0, y0, s0), (x1 + out1, y1, s1), material)
    if side == "s":
        return _box(name, (s0, y0, z0 - out1), (s1, y1, z0 - out0), material)
    return _box(name, (s0, y0, z1 + out0), (s1, y1, z1 + out1), material)


def _wall_point(rect: Rect, side: str, s: float, out: float) -> tuple[float, float]:
    x0, x1, z0, z1 = rect
    return {"w": (x0 - out, s), "e": (x1 + out, s), "s": (s, z0 - out), "n": (s, z1 + out)}[side]


def _along(rect: Rect, side: str) -> tuple[float, float]:
    return (rect[2], rect[3]) if side in "we" else (rect[0], rect[1])


def _landing(d: dict[str, Any], k: int) -> tuple[float, float]:
    """The Z span of flight ``k``'s landing (past its last tread)."""
    f = d["flights"][k]
    top = f["foot"] + f["dir"] * f["run"] * f["treads"]
    return min(top, top + f["dir"] * f["landing"]), max(top, top + f["dir"] * f["landing"])


def _flight_span(d: dict[str, Any], k: int) -> tuple[float, float]:
    """The Z span of flight ``k`` with its landing."""
    a, b = _landing(d, k)
    return min(a, d["flights"][k]["foot"]), max(b, d["flights"][k]["foot"])


def storey_parts(d: dict[str, Any]) -> list[g.MeshData]:
    """The storeys, the neon bands under their tops, the deck's paving and the terraces' parapets."""
    st, parts = d["storeys"], []
    drop, height, proud = BAND
    for k, s in enumerate(st):
        x0, x1, z0, z1 = rect = (*s["x"], *s["z"])
        bottom = d["footing"] if k == 0 else st[k - 1]["top"]
        top = s["top"] - (DECK_SLAB if k == len(st) - 1 else 0.0)
        parts.append(_box(f"storey{k + 1}", (x0, bottom, z0), (x1, top, z1), CONCRETE))
        y1 = s["top"] - drop
        y0 = y1 - height
        parts += [_box(f"band{k + 1}-s", (x0 - proud, y0, z0 - proud), (x1 + proud, y1, z0), BANDS[k]),
                  _box(f"band{k + 1}-n", (x0 - proud, y0, z1), (x1 + proud, y1, z1 + proud), BANDS[k]),
                  _on_wall(f"band{k + 1}-w", rect, "w", z0, z1, y0, y1, 0.0, proud, BANDS[k]),
                  _on_wall(f"band{k + 1}-e", rect, "e", z0, z1, y0, y1, 0.0, proud, BANDS[k])]
        if k == len(st) - 1:
            parts.append(_box("deck", (x0, top, z0), (x1, s["top"], z1), PAVING))
        else:                              # the terrace's parapet along its west and south edges, open at the landing
            h, t = PARAPET
            ya, yb = s["top"], s["top"] + h
            la, lb = _landing(d, k)
            for i, (a, b) in enumerate(((z0, la), (lb, z1))):
                parts.append(_box(f"parapet{k + 1}-w{i}", (x0, ya, a), (x0 + t, yb, b), CONCRETE))
            parts.append(_box(f"parapet{k + 1}-s", (x0 + t, ya, z0), (x1, yb, z0 + t), CONCRETE))
    return parts


def shopfront_parts(d: dict[str, Any]) -> list[g.MeshData]:
    """Round the first storey: bays SHOP_BAY wide, each a window, a lit strip over it and a name board (a cell of
    ``sign-boards`` in turn); none where the stair or the pylon stands before the west wall. Window bands on the upper
    storeys' four walls."""
    s = d["storeys"][0]
    rect = (*s["x"], *s["z"])
    y = d["ground"]
    a, b = _flight_span(d, 0)
    keep = [(a - 1.0, b + 1.0), (rect[2], rect[2] + 5.0)]      # the first flight and the pylon, before the west wall
    atlas, names = signage.ATLASES["sign-boards"], len(signage.SHOP_NAMES)
    parts, k = [], 0
    for side in "wsen":
        a, b = _along(rect, side)
        n = max(1, round((b - a) / SHOP_BAY))
        for i in range(n):
            c0, c1 = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
            if side == "w" and any(c0 < hi and lo < c1 for lo, hi in keep):
                continue
            mid, w = (c0 + c1) / 2, min(SHOP_GLASS[0], c1 - c0 - 1.0)
            name = f"shop-{side}{i}"
            parts.append(_on_wall(f"{name}-glass", rect, side, mid - w / 2, mid + w / 2, y + SHOP_GLASS[1],
                                  y + SHOP_GLASS[2], -0.05, 0.08, GLASS))
            parts.append(_on_wall(f"{name}-strip", rect, side, mid - w / 2, mid + w / 2, y + SHOP_STRIP[0],
                                  y + SHOP_STRIP[1], -0.05, 0.1, "led_amber"))
            bw, bh, by = SHOP_BOARD
            x, z = _wall_point(rect, side, mid, 0.1)
            cell = (SHOP_FIRST + k) % names
            parts.append(signage.board(f"{name}-board", (x, y + by, z), bw, bh, FACING[side],
                                       atlas.cell_uv(cell, 0.01), "sign_board_neon", depth=0.05))
            k += 1
    for j, s in enumerate(d["storeys"][1:], start=1):
        rect = (*s["x"], *s["z"])
        lo, hi = d["storeys"][j - 1]["top"] + 0.9, s["top"] - 1.2
        for side in "wsen":
            a, b = _along(rect, side)
            parts.append(_on_wall(f"windows{j + 1}-{side}", rect, side, a + 1.0, b - 1.0, lo, hi, -0.05, 0.06, GLASS))
    return parts


def blade_parts(d: dict[str, Any]) -> list[g.MeshData]:
    """Blade signs standing out of the second and third storeys' south walls, facing west (cells of ``sign-blades`` in
    turn), each on two arms back to the wall."""
    atlas, count = signage.ATLASES["sign-blades"], len(signage.BLADE_TEXTS)
    w, h, out = BLADE
    parts, k = [], 0
    for j, s in enumerate(d["storeys"][1:], start=1):
        (x0, x1), z0 = s["x"], s["z"][0]
        ymid = (d["storeys"][j - 1]["top"] + s["top"]) / 2
        for i, t in enumerate((0.3, 0.55, 0.8)):
            x = x0 + (x1 - x0) * t + 4.0 * j
            cell = atlas.cell_uv((BLADE_FIRST + k) % count, 0.01)
            parts.append(signage.board(f"blade{j + 1}-{i}", (x, ymid, z0 - out - w / 2), w, h, 270.0, cell,
                                       "sign_blade", depth=0.08))
            for e, yy in enumerate((ymid + h / 2 - 0.25, ymid - h / 2 + 0.15)):
                parts.append(_box(f"blade{j + 1}-{i}-arm{e}", (x + 0.01, yy, z0 - out - 0.1),
                                  (x + 0.07, yy + 0.1, z0), STEEL))
            k += 1
    return parts


def railing_parts(d: dict[str, Any]) -> list[g.MeshData]:
    """The deck's railing along its four edges RAIL[2] in: posts about RAIL[1] apart, a top and a middle rail; open on
    the west where the last flight's landing meets the deck."""
    s = d["storeys"][-1]
    height, spacing, inset = RAIL
    x0, x1, z0, z1 = s["x"][0] + inset, s["x"][1] - inset, s["z"][0] + inset, s["z"][1] - inset
    y = s["top"]
    la, lb = _landing(d, len(d["flights"]) - 1)
    # (name, start, end, which of its end posts it leaves to the run before or after it at a corner)
    runs = [("s", (x0, z0), (x1, z0), ()), ("n", (x0, z1), (x1, z1), ()), ("e", (x1, z0), (x1, z1), ("start", "end")),
            ("w0", (x0, z0), (x0, la), ("start",)), ("w1", (x0, lb), (x0, z1), ("end",))]
    parts = []
    for name, (ax, az), (bx, bz), shared in runs:
        length = math.hypot(bx - ax, bz - az)
        n = max(1, round(length / spacing))
        for i in range(n + 1):
            if (i == 0 and "start" in shared) or (i == n and "end" in shared):
                continue                                   # the corner's post belongs to the south or north run
            px, pz = ax + (bx - ax) * i / n, az + (bz - az) * i / n
            parts.append(g.box(f"rail-{name}-post{i}", (px, y + height / 2, pz), (0.1, height, 0.1), STEEL))
        for j, (hy, sec) in enumerate(((height, 0.08), (height * 0.5, 0.05))):
            parts.append(g.box(f"rail-{name}-bar{j}", ((ax + bx) / 2, y + hy - sec / 2, (az + bz) / 2),
                               (abs(bx - ax) + sec, sec, abs(bz - az) + sec), STEEL))
    return parts


def stair_parts(d: dict[str, Any]) -> list[g.MeshData]:
    """The external stairs on the west: flight k solid from the ground (k = 0) or its terrace, its treads rising to a
    landing at the next level that meets that level's wall line; a handrail along its outer side."""
    levels = [d["ground"]] + [s["top"] for s in d["storeys"]]
    parts = []
    for k, f in enumerate(d["flights"]):
        (xa, xb), zf, step, n, run = f["x"], f["foot"], f["dir"], f["treads"], f["run"]
        wall = d["storeys"][k]["x"][0]                  # the landing meets the next level at this storey's west wall
        base = d["footing"] if k == 0 else levels[k]
        lo, hi = levels[k], levels[k + 1]
        for i in range(n):
            za, zb = sorted((zf + step * run * i, zf + step * run * (i + 1)))
            top = lo + (hi - lo) * (i + 1) / (n + 1)
            parts.append(_box(f"flight{k}-tread{i}", (xa, base, za), (xb, top, zb), CONCRETE))
        la, lb = _landing(d, k)
        parts.append(_box(f"flight{k}-landing", (xa, base, la), (wall, hi, lb), CONCRETE))
        # the handrail runs 0.9 m over the first and the last tread's middle, on a post at each end
        ends = [(zf + step * run * (i + 0.5), lo + (hi - lo) * (i + 1) / (n + 1)) for i in (0, n - 1)]
        (za, ya), (zb, yb) = ends
        parts.append(g.beam(f"flight{k}-handrail", (xa + 0.05, ya + 0.9, za), (xa + 0.05, yb + 0.9, zb), 0.07, 0.07,
                            STEEL, hint=(1.0, 0.0, 0.0)))
        for i, (z, yy) in enumerate(ends):
            parts.append(g.box(f"flight{k}-handrail-post{i}", (xa + 0.05, yy + 0.45, z), (0.07, 0.95, 0.07), STEEL))
    return parts


def pipe_parts(d: dict[str, Any]) -> list[g.MeshData]:
    """Pipes on the podium's east and north walls (where its storeys stand flush): risers from the footing past the
    deck's edge and two runs along each wall under the first and the second storey's band."""
    s = d["storeys"][-1]
    x1, z1 = s["x"][1], s["z"][1]
    x0, z0 = d["storeys"][0]["x"][0], d["storeys"][0]["z"][0]
    lo, hi = d["footing"], s["top"] + 0.4
    off = PIPE_R + 0.12
    parts = []
    for i, z in enumerate((z0 + 9.0, z0 + 25.0, z0 + 41.0, z0 + 57.0, z1 - 4.0)):
        parts.append(g.pipe(f"pipe-e{i}", (x1 + off, lo, z), (x1 + off, hi, z), PIPE_R, STEEL))
    for i, x in enumerate((x0 + 14.0, x0 + 38.0, x0 + 64.0, x1 - 6.0)):
        parts.append(g.pipe(f"pipe-n{i}", (x, lo, z1 + off), (x, hi, z1 + off), PIPE_R, STEEL))
    for j, st in enumerate(d["storeys"][:2]):
        y = st["top"] - BAND[0] - BAND[1] - 0.5
        e, n = x1 + off + 0.1, z1 + off + 0.1
        parts.append(g.pipe(f"pipe-e-run{j}", (e, y, z0 + 2.0), (e, y, z1 - 1.0), 0.16, PLATE))
        parts.append(g.pipe(f"pipe-n-run{j}", (x0 + 2.0, y, n), (x1 - 1.0, y, n), 0.16, PLATE))
    return parts


def _underside_hidden(name: str) -> bool:
    """The podium's parts whose underside lies on the top of the part under them or under the ground (Ruling 19): the
    storeys, the deck's paving, the terraces' parapets and the stairs' treads and landings."""
    return (name.startswith(("storey", "parapet")) or name == "deck"
            or re.fullmatch(r"flight\d+-(tread\d+|landing)", name) is not None)


def podium_parts(d: dict[str, Any]) -> list[g.MeshData]:
    parts = storey_parts(d) + shopfront_parts(d) + blade_parts(d) + railing_parts(d) + stair_parts(d) + pipe_parts(d)
    return [_open_below(p) if _underside_hidden(p.name) else p for p in parts]


# --------------------------------------------------------------------------- tower


def _helix(name: str, x: float, z: float, radius: float, y0: float, y1: float, phase: float,
           material: str) -> g.MeshData:
    turns, per_turn, _, tube = HELIX
    n = turns * per_turn
    pts = [(x + radius * math.sin(phase + math.tau * turns * i / n), y0 + (y1 - y0) * i / n,
            z + radius * math.cos(phase + math.tau * turns * i / n)) for i in range(n + 1)]
    return g.outward(g.tube(name, pts, tube, 4, material))


def drum_signs(d: dict[str, Any]) -> list[g.MeshData]:
    """「花やしき」 twice round the drum, the first centred on the direction to ``tower.faces`` (the site's middle), the
    second opposite: closed curved bands (``signage.arc_band``) whose outer face carries the ``hana`` cell, as long as
    the cell's aspect makes them."""
    t = d["tower"]
    top = d["deck"] + t["column"]
    radius = t["drum"]["radius"] + SIGN_BAND[1]
    y0, y1 = top + SIGN_BAND[0], top + t["drum"]["height"] - SIGN_BAND[0]
    span = (y1 - y0) * sign_aspect("hana") / radius
    u0, v0, u1, v1 = sign_uv("hana")
    parts = []
    fx, fz = t["faces"][0] - t["x"], t["faces"][1] - t["z"]
    towards = math.atan2(fx, -fz)                       # arc angles run from south towards east
    for k, centre in enumerate((towards, towards + math.pi)):
        band = signage.arc_band(f"tower-sign{k}", t["x"], t["z"], radius, y0, y1, centre - span / 2,
                                centre + span / 2, u0, u1, SIGN, depth=0.04, segments=20)
        uv = tuple((u, v0 + v * (v1 - v0)) for u, v in band.uv)
        parts.append(g.MeshData(band.name, band.vertices, band.faces, band.material, uv))
    return parts


def tower_parts(d: dict[str, Any]) -> list[g.MeshData]:
    t = d["tower"]
    x, z, r = t["x"], t["z"], t["radius"]
    deck, top = d["deck"], d["deck"] + t["column"]
    dr, dh = t["drum"]["radius"], t["drum"]["height"]
    pr, ph = PLINTH
    off = HELIX[2]
    parts = [g.cylinder("tower-plinth", (x, deck + ph / 2 - 0.025, z), pr, ph + 0.05, 8, PLATE),
             g.cylinder("tower-plinth-neon", (x, deck + ph - 0.45, z), pr + 0.06, 0.3, 8, "led"),
             g.cylinder("tower-column", (x, deck + t["column"] / 2 - 0.05, z), r, t["column"] + 0.1, 16, DARK),
             _helix("tower-helix-cyan", x, z, r + off, deck + ph + 0.2, top - FUNNEL - 0.3, 0.0, "led"),
             _helix("tower-helix-pink", x, z, r + off, deck + ph + 0.2, top - FUNNEL - 0.3, math.pi, "led_magenta"),
             wa.lathe("tower-funnel", (x, top - FUNNEL, z), [(r, 0.0), (dr, FUNNEL)], 24, DARK),
             g.cylinder("tower-drum", (x, top + dh / 2, z), dr, dh, 24, DARK)]
    for k, y in enumerate((top + 0.2, top + dh - 0.2)):
        parts.append(g.cylinder(f"tower-rim{k}", (x, y, z), dr + 0.18, 0.4, 24, "neon_violet"))
    parts += drum_signs(d)
    parts.append(wa.lathe("tower-dome", (x, top + dh, z), [(dr, 0.0), (0.7 * dr, 0.8), (0.0, 1.3)], 24, DARK))
    parts.append(g.cylinder("tower-antenna", (x, top + dh + 1.1 + 3.0, z), 0.15, 6.0, 8, STEEL))
    parts.append(g.box("tower-beacon", (x, top + dh + 7.4, z), (0.6, 0.6, 0.6), "neon_red"))
    return parts


# --------------------------------------------------------------------------- coaster


def keepouts(d: dict[str, Any]) -> list[tuple[str, tuple[float, float, float, float]]]:
    """Plan boxes (x0, x1, z0, z1) of what stands on the deck: the tower's plinth, the rides and the sign stands
    behind them (the coaster's supports keep SUPPORT_CLEAR off them)."""
    t = d["tower"]
    out = [("tower", (t["x"] - PLINTH[0], t["x"] + PLINTH[0], t["z"] - PLINTH[0], t["z"] + PLINTH[0]))]
    for name, r in d["rides"].items():
        reach = r["radius"] + (ROOF[2] if name == "carousel" else 0.0)
        out.append((name, (r["x"] - reach, r["x"] + reach, r["z"] - reach, r["z"] + reach)))
    out.append(("haunted", (*d["haunted"]["x"], *d["haunted"]["z"])))
    out.append(("pandas", (*d["pandas"]["x"], *d["pandas"]["z"])))
    for name, (lo, hi) in sign_stands(d).items():
        out.append((name, (lo[0], hi[0], lo[2], hi[2])))
    return out


def _plan_gap(x: float, z: float, box: tuple[float, float, float, float]) -> float:
    x0, x1, z0, z1 = box
    return math.hypot(max(x0 - x, 0.0, x - x1), max(z0 - z, 0.0, z - z1))


def support_points(d: dict[str, Any]) -> list[int]:
    """Indices of the path points under which a support stands: about every SUPPORT_EVERY-th point, moved to a
    neighbour (or left out) where its foot would come within SUPPORT_CLEAR of something on the deck or of its edge."""
    path = d["coaster"]["path"]
    s = d["storeys"][-1]
    boxes = [b for _, b in keepouts(d)]
    reach = SUPPORT_CLEAR + 2.4                      # an A-frame's feet stand 2.2 m to either side

    def free(i: int) -> bool:
        x, _, z = path[i % len(path)]
        inside = s["x"][0] + reach <= x <= s["x"][1] - reach and s["z"][0] + reach <= z <= s["z"][1] - reach
        return inside and all(_plan_gap(x, z, b) >= reach for b in boxes)

    out = []
    for i in range(0, len(path), SUPPORT_EVERY):
        j = next((j for j in (i, i + 1, i - 1) if free(j)), None)
        if j is not None:
            out.append(j % len(path))
    return out


def _sides(path: list[list[float]]) -> list[tuple[float, float]]:
    """Unit vectors in plan square to the path at each point (to its right)."""
    n, out = len(path), []
    for i in range(n):
        a, b = path[i - 1], path[(i + 1) % n]
        tx, tz = b[0] - a[0], b[2] - a[2]
        length = math.hypot(tx, tz)
        out.append((tz / length, -tx / length))
    return out


def coaster_parts(d: dict[str, Any]) -> list[g.MeshData]:
    path, deck = d["coaster"]["path"], d["deck"]
    sides = _sides(path)
    rails = [[(p[0] + k * s[0] * GAUGE / 2, p[1], p[2] + k * s[1] * GAUGE / 2) for p, s in zip(path, sides)]
             for k in (-1, 1)]
    spine = [(p[0], p[1] - SPINE[0], p[2]) for p in path]
    parts = [g.outward(g.tube("coaster-rail-l", rails[0] + rails[0][:1], RAIL_R, 4, STEEL)),
             g.outward(g.tube("coaster-rail-r", rails[1] + rails[1][:1], RAIL_R, 4, STEEL)),
             g.outward(g.tube("coaster-spine", spine + spine[:1], SPINE[1], 6, "led_magenta"))]
    for i in range(0, len(path), 2):
        a, b = rails[0][i], rails[1][i]
        parts.append(g.beam(f"coaster-tie{i}", (a[0], a[1] - 0.12, a[2]), (b[0], b[1] - 0.12, b[2]), 0.12, 0.25,
                            STEEL))
        parts.append(g.box(f"coaster-web{i}", (path[i][0], path[i][1] - SPINE[0] / 2 - 0.1, path[i][2]),
                           (0.12, SPINE[0], 0.12), STEEL))
    for i in support_points(d):
        x, y, z = path[i]
        top = y - SPINE[0]
        if y - deck > A_FRAME:
            sx, sz = sides[i]
            feet = [(x + k * 2.2 * sx, z + k * 2.2 * sz) for k in (-1, 1)]
            parts.append(g.box(f"coaster-cross{i}", (x, deck + (top - deck) * 0.45, z), (0.3, 0.3, 0.3), STEEL))
        else:
            feet = [(x, z)]
        for k, (fx, fz) in enumerate(feet):
            parts.append(g.pipe(f"coaster-leg{i}-{k}", (fx, deck - 0.05, fz), (x, top, z), 0.25, STEEL, 6))
            parts.append(g.box(f"coaster-foot{i}-{k}", (fx, deck + 0.1, fz), (1.0, 0.3, 1.0), PLATE))
    first = max(range(len(path)), key=lambda i: path[i][1])        # the train waits at the top of the lift
    for c in range(CARS):
        a, b = path[(first + c) % len(path)], path[(first + c + 1) % len(path)]
        p0, p1 = (a[0], a[1] + 0.62, a[2]), (b[0], b[1] + 0.62, b[2])
        gap = g.mul(g.sub(p1, p0), 0.08)                             # a little space between the cars
        parts.append(g.beam(f"coaster-car{c}", g.sub(p0, g.mul(gap, -1.0)), g.sub(p1, gap), 0.9, 1.3, RED))
    return parts


# --------------------------------------------------------------------------- rides


def _wedge(name: str, cx: float, cz: float, rim: tuple[float, float], inner: tuple[float, float], a0: float, a1: float,
           material: str) -> g.MeshData:
    """One panel of a conical roof between bearings ``a0`` and ``a1`` (radians), from the rim (radius, y) up to the
    inner edge, 0.15 m thick."""
    def at(r: float, y: float, a: float) -> g.Vec3:
        return (cx + r * math.sin(a), y, cz + r * math.cos(a))

    grid = [[at(*rim, a0), at(*rim, a1)], [at(*inner, a0), at(*inner, a1)]]
    return g.thick_sheet(name, grid, (0.0, -0.15, 0.0), material)


def _horse(name: str, x: float, y: float, z: float, yaw: float, material: str) -> list[g.MeshData]:
    """A carousel horse facing ``yaw`` (radians, clockwise from north): body, neck and head, front and back legs."""
    local = [g.box(f"{name}-body", (0.0, 0.0, 0.0), (0.42, 0.55, 1.5), material),
             g.box(f"{name}-head", (0.0, 0.5, 0.72), (0.32, 0.75, 0.42), material),
             g.box(f"{name}-legs-f", (0.0, -0.55, 0.5), (0.36, 0.6, 0.16), material),
             g.box(f"{name}-legs-b", (0.0, -0.55, -0.5), (0.36, 0.6, 0.16), material)]
    return [g.transformed(m, yaw, (x, y, z)) for m in local]


def carousel_parts(d: dict[str, Any]) -> list[g.MeshData]:
    r = d["rides"]["carousel"]
    cx, cz, radius, y = r["x"], r["z"], r["radius"], d["deck"]
    eave, ridge, reach = y + ROOF[0], y + ROOF[1], radius + ROOF[2]
    parts = [g.cylinder("carousel-base", (cx, y + 0.25, cz), radius, 0.6, 24, PLATE),
             g.cylinder("carousel-floor", (cx, y + 0.64, cz), radius - 0.6, 0.2, 24, WHITE),
             g.cylinder("carousel-core", (cx, y + 3.6, cz), 1.3, 6.4, 12, YELLOW),
             g.cylinder("carousel-valance", (cx, eave - 0.3, cz), reach, 0.6, 24, "led_amber"),
             wa.lathe("carousel-finial", (cx, ridge - 0.25, cz), [(1.0, 0.0), (0.6, 0.5), (0.2, 1.5), (0.0, 2.0)],
                      8, YELLOW)]
    low, high = y + 0.74, eave - 0.6                   # the posts and poles from the turning floor to the valance
    for k in range(12):
        a = math.tau * k / 12
        x, z = cx + (radius - 0.8) * math.sin(a), cz + (radius - 0.8) * math.cos(a)
        parts.append(g.cylinder(f"carousel-post{k}", (x, (low + high) / 2, z), 0.12, high - low, 6, YELLOW))
    for k in range(16):
        a0, a1 = math.tau * k / 16, math.tau * (k + 1) / 16
        parts.append(_wedge(f"carousel-roof{k}", cx, cz, (reach, eave), (0.9, ridge), a0, a1, RED if k % 2 else WHITE))
    count, ring = HORSES
    for k in range(count):
        a = math.tau * (k + 0.5) / count
        hx, hz = cx + ring * math.sin(a), cz + ring * math.cos(a)
        parts.append(g.cylinder(f"carousel-pole{k}", (hx, (low + high) / 2, hz), 0.05, high - low, 6, YELLOW))
        parts += _horse(f"carousel-horse{k}", hx, y + 1.75 + (0.25 if k % 2 else -0.15), hz, a + math.pi / 2,
                        WHITE if k % 3 else RED)
    return parts


def cups_parts(d: dict[str, Any]) -> list[g.MeshData]:
    r = d["rides"]["cups"]
    cx, cz, radius, y = r["x"], r["z"], r["radius"], d["deck"]
    parts = [g.cylinder("cups-base", (cx, y + 0.2, cz), radius, 0.5, 24, PLATE),
             g.cylinder("cups-turntable", (cx, y + 0.52, cz), radius - 0.4, 0.15, 24, WHITE),
             g.cylinder("cups-rim", (cx, y + 0.25, cz), radius + 0.06, 0.2, 24, "led_magenta"),
             wa.lathe("cups-teapot", (cx, y + 0.59, cz), [(1.3, 0.0), (1.8, 0.8), (1.6, 1.8), (0.9, 2.4), (0.0, 2.6)],
                      12, WHITE),
             wa.lathe("cups-teapot-knob", (cx, y + 3.15, cz), [(0.3, 0.0), (0.0, 0.4)], 8, RED),
             g.beam("cups-teapot-spout", (cx + 1.5, y + 1.6, cz), (cx + 2.7, y + 2.6, cz), 0.35, 0.35, WHITE),
             g.box("cups-teapot-handle", (cx - 1.95, y + 1.9, cz), (0.45, 1.1, 0.25), WHITE)]
    count, ring = CUPS
    colours = (RED, "led", YELLOW, "led_magenta", WHITE, "neon_violet")
    for k in range(count):
        a = math.tau * k / count
        x, z = cx + ring * math.sin(a), cz + ring * math.cos(a)
        parts += [g.cylinder(f"cup{k}-saucer", (x, y + 0.67, z), 1.35, 0.15, 12, PLATE),
                  wa.lathe(f"cup{k}", (x, y + 0.74, z), [(0.75, 0.0), (1.05, 0.3), (1.2, 0.85), (1.15, 1.15)], 12,
                           colours[k % len(colours)]),
                  g.cylinder(f"cup{k}-inside", (x, y + 0.74 + 0.985, z), 1.0, 0.37, 12, DARK),   # 2 cm over the rim
                  g.box(f"cup{k}-handle", (x + 1.25 * math.sin(a), y + 1.4, z + 1.25 * math.cos(a)), (0.3, 0.5, 0.3),
                        colours[k % len(colours)])]
    return parts


def disko_parts(d: dict[str, Any]) -> list[g.MeshData]:
    r = d["rides"]["disko"]
    cx, cz, radius, y = r["x"], r["z"], r["radius"], d["deck"]
    hub = y + 2.6
    parts = [g.cylinder("disko-base", (cx, y + 0.35, cz), radius, 0.8, 20, PLATE),
             g.cylinder("disko-hub", (cx, y + 1.8, cz), 0.8, 2.2, 10, YELLOW)]

    def tilted(m: g.MeshData) -> g.MeshData:
        return g.outward(g.transformed_xyz(m, DISKO_TILT, 0.0, 0.0, (cx, hub, cz)))

    parts.append(tilted(g.cylinder("disko-disc", (0.0, 0.0, 0.0), radius - 0.9, 0.35, 20, RED)))
    parts.append(tilted(g.cylinder("disko-rim", (0.0, 0.0, 0.0), radius - 0.8, 0.18, 20, "led_magenta")))
    for k in range(SEATS):
        a = math.tau * (k + 0.5) / SEATS
        seat = g.transformed(g.box(f"disko-seat{k}", (0.0, 0.5, radius - 1.6), (0.9, 0.6, 0.7), YELLOW), a, (0, 0, 0))
        back = g.transformed(g.box(f"disko-back{k}", (0.0, 0.9, radius - 1.25), (0.9, 1.0, 0.18),
                                   "neon_violet" if k % 2 else YELLOW), a, (0, 0, 0))
        parts += [tilted(seat), tilted(back)]
    return parts


def haunted_parts(d: dict[str, Any]) -> list[g.MeshData]:
    """The block and its roof; its west face is hidden behind the storefront card (``deco_parts``)."""
    (x0, x1), (z0, z1), h = d["haunted"]["x"], d["haunted"]["z"], d["haunted"]["height"]
    y, zc = d["deck"], (d["haunted"]["z"][0] + d["haunted"]["z"][1]) / 2
    roof = g.prism("haunted-roof", (0.0, 0.0, 0.0), (z1 - z0 + 1.0, 3.2, x1 - x0 + 1.0), DARK)
    return [_box("haunted-walls", (x0, y - 0.05, z0), (x1, y + h, z1), "far_slum"),
            g.outward(g.transformed(roof, math.pi / 2, ((x0 + x1) / 2, y + h + 1.6, zc)))]


def _panda(name: str, x: float, y: float, z: float, yaw: float) -> list[g.MeshData]:
    local = [g.box(f"{name}-base", (0.0, 0.2, 0.0), (1.0, 0.3, 1.5), DARK),
             g.box(f"{name}-body", (0.0, 0.7, -0.1), (0.9, 0.75, 1.2), WHITE),
             g.box(f"{name}-head", (0.0, 1.25, 0.45), (0.8, 0.65, 0.65), WHITE),
             g.box(f"{name}-ear-l", (-0.3, 1.65, 0.45), (0.2, 0.2, 0.12), DARK),
             g.box(f"{name}-ear-r", (0.3, 1.65, 0.45), (0.2, 0.2, 0.12), DARK)]
    return [g.transformed(m, yaw, (x, y, z)) for m in local]


def panda_parts(d: dict[str, Any]) -> list[g.MeshData]:
    (x0, x1), (z0, z1), y = d["pandas"]["x"], d["pandas"]["z"], d["deck"]
    zc = (z0 + z1) / 2
    parts = [_box("pandas-floor", (x0, y - 0.05, z0), (x1, y + 0.12, z1), "asphalt"),
             _box("pandas-fence-s", (x0, y, z0), (x1, y + 0.9, z0 + 0.15), WHITE),
             _box("pandas-fence-n", (x0, y, z1 - 0.15), (x1, y + 0.9, z1), WHITE),
             _box("pandas-fence-e", (x1 - 0.15, y, z0 + 0.15), (x1, y + 0.9, z1 - 0.15), WHITE),
             _box("pandas-fence-w0", (x0, y, z0 + 0.15), (x0 + 0.15, y + 0.9, zc - 1.5), WHITE),
             _box("pandas-fence-w1", (x0, y, zc + 1.5), (x0 + 0.15, y + 0.9, z1 - 0.15), WHITE)]
    spots = ((x0 + 5.0, zc - 2.2, 0.5 * math.pi), (x0 + 11.0, zc + 2.4, 1.5 * math.pi), (x1 - 4.5, zc - 1.0, 0.1),
             (x0 + 15.0, zc - 2.0, 2.3))
    for k, (x, z, yaw) in enumerate(spots):
        parts += _panda(f"panda{k}", x, y + 0.12, z, yaw)
    return parts


# --------------------------------------------------------------------------- the user's pictures

BRACE = (0.25, 0.35, 0.22)           # a panda brace's section, gap behind the card, and stand-in from each end (share of width)
GATE = (0.3, 0.25, 0.7)              # gate post section, crossbar height, posts' reach past the landing


def _behind(c: dict[str, Any], f: float, gap: float) -> tuple[float, float]:
    """The plan point ``gap`` behind card ``c`` at fraction ``f`` of the way from its left end to its right."""
    (lx, lz), (rx, rz) = cards.ends(c["kind"], c["x"], c["z"], c["size"], c["yaw"], c["mirror"])
    a = math.radians(c["yaw"])
    return lx + (rx - lx) * f - math.sin(a) * gap, lz + (rz - lz) * f - math.cos(a) * gap


def deco_posts(d: dict[str, Any]) -> list[g.MeshData]:
    """What carries the pandas: two posts behind the big one from the deck up to 55 % of its height, and the small
    one's gate (two posts at the landing's ends under a crossbar its feet stand on)."""
    y, parts = d["deck"], []
    section = BRACE[0]
    for c in d["deco"]:
        if c["id"] == "deco-panda-big":
            top = y + 0.55 * cards.extent(c["kind"], c["size"])[1]
            for k, f in enumerate((BRACE[2], 1.0 - BRACE[2])):
                bx, bz = _behind(c, f, BRACE[1])
                parts.append(_box(f"brace{k}", (bx - section / 2, y, bz - section / 2),
                                  (bx + section / 2, top, bz + section / 2), STEEL))
        elif c["id"] == "deco-panda-gate":
            f = d["flights"][-1]
            la, lb = _landing(d, len(d["flights"]) - 1)
            x = c["x"] - 0.1
            for k, z in enumerate((la - GATE[2] / 2 - 0.1, lb + GATE[2] / 2 + 0.1)):
                parts.append(_box(f"gate-post{k}", (x - GATE[0] / 2, y, z - GATE[0] / 2),
                                  (x + GATE[0] / 2, c["bottom"] - GATE[1], z + GATE[0] / 2), STEEL))
            parts.append(_box("gate-bar", (x - 0.4, c["bottom"] - GATE[1], la - GATE[2] / 2 - 0.1 - GATE[0] / 2),
                              (x + 0.4, c["bottom"], lb + GATE[2] / 2 + 0.1 + GATE[0] / 2), DARK))
    return parts


def panda_back(c: dict[str, Any], gap: float = 0.02) -> g.MeshData:
    """Final review M-7: a dark quad ``gap`` behind the big panda, as large as its picture, facing away from the site.
    The picture is single-sided, so from behind or above the panda reads as a sign's back on its posts instead of
    vanishing; from the front the quad is culled and the picture shows as before."""
    w, h = cards.extent(c["kind"], c["size"])
    a = math.radians(c["yaw"])
    fx, fz, rx, rz = math.sin(a), math.cos(a), -math.cos(a), math.sin(a)      # its front, the front viewer's right
    x, z, y0, y1 = c["x"] - fx * gap, c["z"] - fz * gap, c["bottom"], c["bottom"] + h
    verts = ((x - rx * w / 2, y0, z - rz * w / 2), (x + rx * w / 2, y0, z + rz * w / 2),
             (x + rx * w / 2, y1, z + rz * w / 2), (x - rx * w / 2, y1, z - rz * w / 2))
    face = (0, 1, 2, 3)
    n = g.face_normal([verts[i] for i in face])
    if n[0] * fx + n[2] * fz > 0.0:
        face = face[::-1]
    return g.MeshData("panda-back", verts, (face,), DARK)


def deco_parts(d: dict[str, Any]) -> list[g.MeshData]:
    big = [panda_back(c) for c in d["deco"] if c["id"] == "deco-panda-big"]
    return [cards.placed(c, cross=False) for c in d["deco"]] + big + deco_posts(d)


# --------------------------------------------------------------------------- signs


def sign_stands(d: dict[str, Any]) -> dict[str, tuple[g.Vec3, g.Vec3]]:
    """Plan and height of the free-standing sign frames on the deck (bounds): behind the DISKO and over the panda
    track's entrance."""
    r, y = d["rides"]["disko"], d["deck"]
    x = r["x"] + r["radius"] + 0.8
    (px0, _), (pz0, pz1) = d["pandas"]["x"], d["pandas"]["z"]
    zc = (pz0 + pz1) / 2
    return {"disko-stand": ((x - 0.2, y, r["z"] - 3.8), (x + 0.4, y + 7.8, r["z"] + 3.8)),
            "pandas-stand": ((px0 - 1.0, y, zc - 3.6), (px0 - 0.4, y + 4.7, zc + 3.6))}


def _signboard(name: str, cell: str, centre: g.Vec3, height: float, backing: float = 0.25) -> list[g.MeshData]:
    """A neon sign facing west: the cell's card ``height`` tall at its aspect, its front at ``centre``, and a dark
    board ``backing`` larger all round 0.05 m behind it."""
    x, y, z = centre
    w = height * sign_aspect(cell)
    card = signage.board(name, centre, w, height, 270.0, sign_uv(cell), SIGN, depth=0.03)
    board = _box(f"{name}-board", (x + 0.08, y - height / 2 - backing, z - w / 2 - backing),
                 (x + 0.2, y + height / 2 + backing, z + w / 2 + backing), DARK)
    return [card, board]


def sign_parts(d: dict[str, Any]) -> list[g.MeshData]:
    st, y = d["storeys"], d["deck"]
    parts = []
    # 「花やしき」 across the second storey's west wall, between its window band's ends and the stair
    x_w, lo, hi = st[1]["x"][0], st[0]["top"], st[1]["top"]
    parts += _signboard("sign-hana", "hana", (x_w - 0.33, (lo + hi) / 2 + 0.3, 118.0), 3.2)
    # 「花やしき」 down a pylon on the ground at the podium's south-west corner, in front of the first storey
    x0, z0 = st[0]["x"][0], st[0]["z"][0]
    px, pz, ph = x0 - 1.3, z0 + 2.6, 13.2
    parts += _signboard("sign-hana-v", "hana-v", (px, d["ground"] + 1.6 + ph / 2, pz), ph)
    for k, dz in enumerate((-1.4, 1.4)):
        parts.append(_box(f"sign-hana-v-post{k}", (px + 0.2, d["footing"], pz + dz - 0.15),
                          (px + 0.5, d["ground"] + 1.6 + ph + 0.5, pz + dz + 0.15), STEEL))
    # 「DISKO」 on a frame behind the DISKO, 「パンダカー」 over the panda track's entrance
    stands = sign_stands(d)
    (sx0, _, sz0), (sx1, sy1, sz1) = stands["disko-stand"]
    parts += _signboard("sign-disko", "disko", (sx0, sy1 - 1.6, (sz0 + sz1) / 2), 2.2)
    (px0, _, pz0), (px1, py1, pz1) = stands["pandas-stand"]
    parts += _signboard("sign-pandas", "panda", (px0, py1 - 1.0, (pz0 + pz1) / 2), 1.5)
    for name, (lo3, hi3) in stands.items():
        for k, z in enumerate((lo3[2] + 0.3, hi3[2] - 0.3)):
            parts.append(_box(f"{name}-post{k}", (lo3[0] + 0.32, y - 0.05, z - 0.12), (hi3[0], hi3[1] - 0.3, z + 0.12),
                              STEEL))
    # 「お化け屋敷」 on the haunted house's west wall over its door
    (hx0, _), (hz0, hz1) = d["haunted"]["x"], d["haunted"]["z"]
    # (over the storefront card's blank plaque, in front of the card)
    parts += _signboard("sign-obake", "obake", (hx0 - 0.95, y + 5.4, (hz0 + hz1) / 2), 1.3, backing=0.1)
    return parts


@register("hanayashiki")
def hanayashiki_assemblies(data: dict[str, Any]) -> list[g.Assembly]:
    d = data["hanayashiki"]
    origin = (0.0, 0.0, 0.0)

    def assembly(name: str, parts: list[g.MeshData], meta: dict[str, Any] | None = None) -> g.Assembly:
        return g.Assembly(name, f"hanayashiki-{name}", "hanayashiki", origin, parts, meta or {})

    podium = podium_parts(d)
    open_below = [p.name for p in podium if _underside_hidden(p.name)]
    return [assembly("podium", podium, {"refine": REFINE, "tint": TINT, "open_below": open_below}),
            assembly("tower", tower_parts(d)), assembly("coaster", coaster_parts(d)),
            assembly("carousel", carousel_parts(d)), assembly("cups", cups_parts(d)), assembly("disko", disko_parts(d)),
            assembly("haunted", haunted_parts(d)), assembly("pandas", panda_parts(d)), assembly("signs", sign_parts(d)),
            assembly("deco", deco_parts(d))]
