"""Sector ``dojo`` (r13 決めたこと 9, Task 7): Oka Dojo (桜花道場), a walled martial-arts compound north-west of the temple.

Backdrop, not walkable: it is seen over its walls from the precinct and from the air, so its roofs and gate are built
like the temple's with ``wa``'s roofs, pillars and bracket sets, in the temple's materials (tiles, wood, plaster, stone).
The plan comes from ``layout._dojo`` (``data["dojo"]``); the gate faces south (+Z is north). Seven objects, one mesh
each, every part in world coordinates:

- ``dojo-walls``: the wall round the lot, 3.5 m: a stone footing 0.8 m high, white plaster between timber posts, a
  timber beam and a tiled coping; open only for the gate in the middle of the south wall
- ``dojo-gate``: the south gate, a 薬医門 8 m wide: main pillars on the wall line and control pillars behind them under
  a gabled roof whose ridge stands nearer the front, the ridge tiles at 7 m. Its doors stand open inwards, the plaque
  「桜花道場」 hangs on the head beam facing the street, two lamps hang on the main pillars
- ``dojo-hall``: the main hall (間口 30 m, 奥行き 18 m) on a raised floor with a veranda and stone steps, lattice doors
  between its front pillars, bracket sets on them and a hip-and-gable roof whose ridge tiles top out at 14 m; the noren
  with the cherry-blossom crest hangs over the middle door
- ``dojo-annex``: the annex (10 x 8 m) under a gabled roof, its shoji front and veranda facing north over the pond
- ``dojo-garden``: the gravel courtyard, the stone path from the street through the gate to the hall's steps, the pond
  (``pond``) in a stone rim with stones on its shore, the vermilion arched bridge over it, stepping stones from the
  bridge to the path and the annex, four stone lanterns and three garden rocks
- ``dojo-trees``: phase A's interim trees, pale-pink cherries and dark-green tiered pines (decision 12 swaps them for
  cross cards)
- ``dojo-banners``: four banners (幟) with the crest in front of the south wall, facing the street

The crest images are cards (one quad per face, two faces back to back where both sides are seen) listed in each
object's ``sheets`` with the pond's water; every other part is a closed, outward solid. Ruling 8: the walls and the hall
back the layout's dojo occluders (``occludes``), which stand with the far scenery.
"""
from __future__ import annotations

import math
from typing import Any

from modeling.asakusa01 import geometry as g
from modeling.asakusa01 import shapes, wa
from modeling.asakusa01.sectors import register

WOOD, DARK, TILE, PLASTER, STONE = "wa_wood", "wa_dark", "wa_tile", "wa_plaster", "wa_stone"
VERMILION = "wa_vermilion"
REFINE = 3.0            # the build's vertex-colour grid on these objects: they are seen from 30 m and more

# Wall (heights over the ground).
WALL_FOOT, WALL_BODY, WALL_BEAM, WALL_TOP = 0.8, 2.85, 3.0, 3.5
WALL_THICK = (0.7, 0.5, 0.6, 1.2)          # footing, plaster, beam, coping (bottom width)
WALL_POST = 4.2                            # timber posts along the wall about this far apart

# Gate (薬医門): main pillars on the wall line, control pillars GATE_BACK behind them; the roof's ridge GATE_RIDGE north
# of the main pillars; its eave GATE_EAVE (half sizes) over the ground at GATE_EAVE_Y, its top at GATE_TOP, so the
# ridge tiles (GATE_RIDGE_TILE high) top out at 7 m.
GATE_POST, GATE_R, GATE_BACK_R = 2.75, 0.3, 0.22
GATE_BACK, GATE_RIDGE = 2.4, 0.9
GATE_EAVE, GATE_EAVE_Y, GATE_TOP, GATE_RIDGE_TILE = (4.0, 3.4), 4.75, 6.45, 0.7
GATE_HEAD = 4.6                            # top of the head beam (冠木); the plaque hangs on its front, below it
PLAQUE = (3.2, 0.8)                        # the plaque card (the image is 4:1); its board is 0.2 m larger all round
DOOR = (2.3, 3.6, 0.12)                    # each leaf: width, height, thickness

# Main hall: floor, head beams and roof over the ground; HALL_TOP puts the ridge tiles' top at 14 m.
HALL_FLOOR, HALL_HEAD, HALL_TOP, HALL_RIDGE_TILE = 0.9, 5.4, 13.05, 1.1
HALL_R, HALL_BRACKET, HALL_OVERHANG, HALL_CAMBER = 0.3, 0.6, 2.8, 0.42
HALL_BAYS, HALL_SIDE_BAYS = 7, 4
VERANDA = 1.8
DOOR_HEAD = 2.9                            # over the floor: the doors' head and the noren's rod
NOREN = (1.13, 1.5, 0.04)                  # panel width, height, gap between the three panels
STEPS = (5.0, 0.55, 3)                     # width, run per tread, treads

# Annex: floor, head and roof over the ground.
ANNEX_FLOOR, ANNEX_HEAD, ANNEX_EAVE_Y, ANNEX_TOP = 0.55, 3.1, 3.3, 5.6
ANNEX_R, ANNEX_OVERHANG, ANNEX_VERANDA = 0.18, (0.9, 1.0), 0.8

# Garden.
PATH_HALF, PAVER = 1.4, (1.8, 0.1)         # the stone path's half width, paver length (about) and the gap between pavers
RIM_LOW, RIM_TOP, WATER = -0.02, 0.22, 0.14   # pond rim bottom and top, water level, over the courtyard's top
BRIDGE_HALF, BRIDGE_RISE, BRIDGE_ROWS, RAIL = 1.0, 1.3, 8, 0.9

# Banners (幟): the pole's height, the flag (the image's left half is 1:3) and its top under the crossbar.
BANNER_POLE, BANNER_FLAG, BANNER_TOP = 6.0, (1.2, 3.6), 5.55

# The crest image ``dojo-banner`` (``signs.dojo_banner``): the banner's cloth on its left half, the noren's on its right
# with the crest centred NOREN_CREST_V up from the bottom.
BANNER_IMAGE = (1024, 1536)
NOREN_CREST_V = 0.7


# --------------------------------------------------------------------------- cards


def card(name: str, centre: tuple[float, float, float], size: tuple[float, float], normal: tuple[float, float],
         material: str, uv: tuple[float, float, float, float] = (0.0, 0.0, 1.0, 1.0)) -> g.MeshData:
    """An upright quad facing ``normal`` (a unit (x, z)) with the UV rectangle ``uv`` (u0, v0, u1, v1) on it, read
    from the front: U grows to the right of a viewer facing the card, V upwards."""
    nx, nz = normal
    rx, rz = -nz, nx                                  # a viewer facing the card has its right here
    (cx, cy, cz), (w, h) = centre, size
    u0, v0, u1, v1 = uv
    corners = [(-1, -1, u0, v0), (1, -1, u1, v0), (1, 1, u1, v1), (-1, 1, u0, v1)]
    verts = tuple((cx + a * rx * w / 2, cy + b * h / 2, cz + a * rz * w / 2) for a, b, _, _ in corners)
    uvs = tuple((u, v) for _, _, u, v in corners)
    face = (0, 1, 2, 3)
    n = g.face_normal(list(verts))
    if n[0] * nx + n[2] * nz < 0.0:
        face = (3, 2, 1, 0)
    return g.MeshData(name, verts, (face,), material, uvs)


def two_sided(name: str, centre: tuple[float, float, float], size: tuple[float, float], normal: tuple[float, float],
              material: str, uv: tuple[float, float, float, float] = (0.0, 0.0, 1.0, 1.0),
              gap: float = 0.01) -> list[g.MeshData]:
    """A cloth seen from both sides: two cards back to back ``gap`` apart, each reading unmirrored from its side."""
    nx, nz = normal
    x, y, z = centre
    return [card(f"{name}-front", (x + nx * gap / 2, y, z + nz * gap / 2), size, normal, material, uv),
            card(f"{name}-back", (x - nx * gap / 2, y, z - nz * gap / 2), size, (-nx, -nz), material, uv)]


# --------------------------------------------------------------------------- small pieces


def _box(name: str, lo: tuple[float, float, float], hi: tuple[float, float, float], material: str) -> g.MeshData:
    return g.box(name, [(lo[k] + hi[k]) / 2 for k in range(3)], [hi[k] - lo[k] for k in range(3)], material)


def _lamp(name: str, x: float, y: float, z: float) -> list[g.MeshData]:
    """A small paper lamp under a black cap (the lamps on the gate's pillars and under the hall's eave)."""
    return [g.box(f"{name}-paper", (x, y, z), (0.32, 0.46, 0.32), "wa_paper"),
            g.box(f"{name}-cap", (x, y + 0.27, z), (0.42, 0.08, 0.42), "wa_black")]


def stone(name: str, centre: tuple[float, float, float], radius: float, half: float) -> g.MeshData:
    """A squashed stone: a six-sided sphere with two rings at +-30 degrees (like the park's shore stones)."""
    cx, cy, cz = centre
    verts = [(cx, cy - half, cz)]
    for lat in (-30.0, 30.0):
        r, y = radius * math.cos(math.radians(lat)), cy + half * math.sin(math.radians(lat))
        verts += [(cx + r * math.sin(k * math.tau / 6), y, cz + r * math.cos(k * math.tau / 6)) for k in range(6)]
    verts.append((cx, cy + half, cz))
    faces = [(0, 1 + (k + 1) % 6, 1 + k) for k in range(6)]
    faces += [(1 + k, 1 + (k + 1) % 6, 7 + (k + 1) % 6, 7 + k) for k in range(6)]
    faces += [(13, 7 + k, 7 + (k + 1) % 6) for k in range(6)]
    return g.outward(g.mesh(name, verts, faces, STONE))


def stone_lantern(name: str, x: float, y0: float, z: float) -> list[g.MeshData]:
    """A stone lantern (石灯籠) 2.3 m high: base, post and platform, a fire box with paper windows on its four sides,
    a wide hexagonal cap and a jewel on top."""
    post = [(0.42, 0.0), (0.42, 0.18), (0.24, 0.26), (0.13, 0.3), (0.13, 1.0), (0.3, 1.08), (0.3, 1.18)]
    cap = [(0.2, 0.0), (0.58, 0.06), (0.52, 0.14), (0.12, 0.34), (0.0, 0.38)]
    jewel = [(0.0, 0.0), (0.1, 0.06), (0.12, 0.14), (0.0, 0.3)]
    return [wa.lathe(f"{name}-post", (x, y0, z), post, 6, STONE),
            g.box(f"{name}-firebox", (x, y0 + 1.42, z), (0.4, 0.48, 0.4), STONE),
            g.box(f"{name}-light-x", (x, y0 + 1.42, z), (0.44, 0.28, 0.26), "wa_paper"),
            g.box(f"{name}-light-z", (x, y0 + 1.42, z), (0.26, 0.28, 0.44), "wa_paper"),
            wa.lathe(f"{name}-cap", (x, y0 + 1.66, z), cap, 6, STONE),
            wa.lathe(f"{name}-jewel", (x, y0 + 2.0, z), jewel, 6, STONE)]


# --------------------------------------------------------------------------- the wall


def _wall_run(name: str, axis: int, a: float, b: float, at: float, y0: float) -> list[g.MeshData]:
    """One straight run of the wall along X (``axis`` 0) or Z (2) from ``a`` to ``b``, its centre line at ``at``."""
    foot, body, beam, coping = WALL_THICK

    def box(part: str, lo_y: float, hi_y: float, thick: float, material: str, s0: float = a, s1: float = b) -> g.MeshData:
        lo = (s0, lo_y, at - thick / 2) if axis == 0 else (at - thick / 2, lo_y, s0)
        hi = (s1, hi_y, at + thick / 2) if axis == 0 else (at + thick / 2, hi_y, s1)
        return _box(f"{part}-{name}", lo, hi, material)

    parts = [box("footing", y0 - 0.3, y0 + WALL_FOOT, foot, STONE),
             box("plaster", y0 + WALL_FOOT, y0 + WALL_BODY, body, PLASTER),
             box("beam", y0 + WALL_BODY, y0 + WALL_BEAM, beam, WOOD)]
    n = max(1, round((b - a) / WALL_POST))
    for k in range(n + 1):
        s = a + (b - a) * k / n
        s = min(max(s, a + 0.11), b - 0.11)
        parts.append(box(f"post{k}", y0 + WALL_FOOT, y0 + WALL_BODY, body + 0.12, WOOD, s - 0.11, s + 0.11))
    length = b - a + 0.3
    base, top = ((length, coping), (length, 0.3)) if axis == 0 else ((coping, length), (0.3, length))
    centre = ((a + b) / 2, y0 + WALL_BEAM, at) if axis == 0 else (at, y0 + WALL_BEAM, (a + b) / 2)
    parts.append(shapes.frustum(f"coping-{name}", centre, base, top, WALL_TOP - WALL_BEAM - 0.1, TILE))
    ridge = (length, 0.12, 0.36) if axis == 0 else (0.36, 0.12, length)
    parts.append(g.box(f"coping-ridge-{name}", (centre[0], y0 + WALL_TOP - 0.06, centre[2]), ridge, TILE))
    return parts


def wall_parts(d: dict[str, Any]) -> list[g.MeshData]:
    """The wall round the lot: runs along the north and south walls the full width (the south one in two, either side
    of the gate's main pillars), and the west and east walls between them."""
    (xw, xe), (zs, zn) = d["wall"]["x"], d["wall"]["z"]
    y0, gx, gap = d["ground"], d["gate"]["x"], d["gate"]["half"]     # the runs end in the gate's main pillars
    half = WALL_THICK[0] / 2
    return (_wall_run("s-w", 0, xw - half, gx - gap, zs, y0) + _wall_run("s-e", 0, gx + gap, xe + half, zs, y0)
            + _wall_run("n", 0, xw - half, xe + half, zn, y0)
            + _wall_run("w", 2, zs + half, zn - half, xw, y0) + _wall_run("e", 2, zs + half, zn - half, xe, y0))


# --------------------------------------------------------------------------- the gate


def gate_roof(d: dict[str, Any]) -> wa.Roof:
    gx, gz, y0 = d["gate"]["x"], d["gate"]["z"], d["ground"]
    return wa.Roof("kirizuma", (gx, gz + GATE_RIDGE), GATE_EAVE, y0 + GATE_EAVE_Y, y0 + GATE_TOP, rise=0.25,
                   rise_len=2.5, camber=0.35, verge=GATE_EAVE[0] - GATE_POST, thickness=0.35, rows=4, cell=1.2)


def gate_parts(d: dict[str, Any]) -> list[g.MeshData]:
    gx, gz, y0 = d["gate"]["x"], d["gate"]["z"], d["ground"]
    roof = gate_roof(d)
    ex, ez = roof.eave
    cz = roof.centre[1]
    south = cz - ez                                    # the front eave line

    def under(z: float, x: float) -> float:
        """Underside of the roof over (x, z)."""
        return roof.underside(ez - abs(z - cz), x)

    head = y0 + GATE_HEAD
    zb = gz + GATE_BACK
    front = gz - 1.3                                   # the front purlin (出桁), on the tie beams' front ends
    parts = [_box("gate-threshold", (gx - GATE_POST + GATE_R, y0 - 0.1, gz - 0.3),
                  (gx + GATE_POST - GATE_R, y0 + 0.14, gz + 0.3), STONE)]
    for sx in (-1, 1):
        x = gx + sx * GATE_POST
        parts += wa.pillar(f"gate-pillar{sx:+d}", x, gz, y0, under(gz, x) - 0.05, GATE_R, WOOD, STONE)
        back_top = under(zb, x) - 0.32
        parts += wa.pillar(f"gate-back{sx:+d}", x, zb, y0, back_top, GATE_BACK_R, WOOD, STONE)
        parts.append(_box(f"gate-arm{sx:+d}", (x - 0.14, head, front - 0.15), (x + 0.14, head + 0.25, zb + 0.15), WOOD))
        parts.append(_box(f"gate-tie{sx:+d}", (x - 0.12, y0 + 1.4, gz), (x + 0.12, y0 + 1.65, zb), WOOD))
        parts += _lamp(f"gate-lamp{sx:+d}", x, y0 + 2.6, gz - GATE_R - 0.2)
        parts.append(_box(f"gate-lamp-arm{sx:+d}", (x - 0.03, y0 + 2.9, gz - GATE_R - 0.25), (x + 0.03, y0 + 2.96, gz),
                          "wa_black"))
        # the open leaves stand along the passage's sides, inside the gate; two iron bands across each
        lx = gx + sx * (GATE_POST - GATE_R - 0.08)
        w, h, t = DOOR
        parts.append(_box(f"gate-door{sx:+d}", (lx - t / 2, y0 + 0.05, gz + 0.1), (lx + t / 2, y0 + h, gz + 0.1 + w), WOOD))
        for k, yb in enumerate((0.8, h - 0.8)):
            parts.append(_box(f"gate-door-band{sx:+d}{k}", (lx - t / 2 - 0.02, y0 + yb - 0.06, gz + 0.12),
                              (lx + t / 2 + 0.02, y0 + yb + 0.06, gz + 0.08 + w), "wa_black"))
    span = GATE_POST + 0.7
    parts.append(_box("gate-head", (gx - span, head - 0.4, gz - 0.2), (gx + span, head, gz + 0.2), WOOD))
    for sx in (-1, 1):                                 # gilt end caps on the head beam
        x = gx + sx * span
        parts.append(_box(f"gate-head-cap{sx:+d}", (x - 0.12 if sx > 0 else x - 0.02, head - 0.42, gz - 0.22),
                          (x + 0.02 if sx > 0 else x + 0.12, head + 0.02, gz + 0.22), "wa_gold"))
    for name, z in (("front", front), ("back", zb)):
        top = min(under(z, gx - ex + 0.2), under(z, gx)) - 0.02
        parts.append(_box(f"gate-purlin-{name}", (gx - ex + 0.2, top - 0.3, z - 0.15), (gx + ex - 0.2, top, z + 0.15),
                          WOOD))
    ridge_low = under(cz, gx) - 0.02
    parts.append(_box("gate-ridge-beam", (gx - ex + 0.4, ridge_low - 0.3, cz - 0.15), (gx + ex - 0.4, ridge_low, cz + 0.15),
                      WOOD))
    for sx in (-1, 1):                                 # struts from the head beam up to the ridge beam
        x = gx + sx * (GATE_POST - 0.6)
        parts.append(_box(f"gate-strut{sx:+d}", (x - 0.1, head, cz - 0.1), (x + 0.1, ridge_low - 0.3, cz + 0.1), WOOD))
    # the plaque: a dark board on the head beam's front, a gilt frame and the image card, below the head beam's top
    bw, bh = PLAQUE[0] + 0.2, PLAQUE[1] + 0.2
    bz = gz - 0.2 - 0.06
    by = head - bh / 2
    parts.append(_box("gate-plaque-board", (gx - bw / 2, by - bh / 2, bz - 0.06), (gx + bw / 2, by + bh / 2, bz + 0.06),
                      DARK))
    for k, (dx, dy, sw, sh) in enumerate(((0.0, bh / 2, bw + 0.08, 0.06), (0.0, -bh / 2, bw + 0.08, 0.06),
                                          (bw / 2, 0.0, 0.06, bh), (-bw / 2, 0.0, 0.06, bh))):
        parts.append(g.box(f"gate-plaque-frame{k}", (gx + dx, by + dy, bz - 0.06), (sw, sh, 0.06), "wa_gold"))
    parts.append(card("gate-plaque", (gx, by, bz - 0.065), PLAQUE, (0.0, -1.0), "dojo_plaque"))
    parts += roof.panels(TILE) + roof.soffits(WOOD) + roof.ridges(TILE, height=GATE_RIDGE_TILE, width=0.5, segments=3)
    parts += roof.gables(WOOD, WOOD, head + 0.25, GATE_BACK / 2, samples=4)    # the gable walls stand on the arms
    parts += roof.rafters((ex - 0.3, ez - (gz - south) + 0.6), WOOD, spacing=0.9)
    return parts


# --------------------------------------------------------------------------- the main hall


def hall_roof(d: dict[str, Any]) -> tuple[wa.Roof, float, float]:
    """The hall's roof, the top of its purlins and the bracket sets' reach."""
    (x0, x1), (z0, z1), y0 = d["hall"]["x"], d["hall"]["z"], d["ground"]
    half, depth = (x1 - x0) / 2, (z1 - z0) / 2
    top, reach = y0 + HALL_HEAD + 1.2 * HALL_BRACKET, 1.3 * HALL_BRACKET
    ex, ez = half + HALL_OVERHANG, depth + HALL_OVERHANG
    eave = wa.eave_height(y0 + HALL_TOP, ez, HALL_CAMBER, ez - depth - reach, top + 0.17 + 0.5)
    roof = wa.Roof("irimoya", ((x0 + x1) / 2, (z0 + z1) / 2), (ex, ez), eave, y0 + HALL_TOP, rise=0.7, rise_len=6.0,
                   camber=HALL_CAMBER, gable=ex - 0.5 * ez - 0.75, verge=0.75, thickness=0.5, rows=8, cell=2.2)
    return roof, top, reach


def hall_parts(d: dict[str, Any]) -> list[g.MeshData]:
    (x0, x1), (z0, z1), y0 = d["hall"]["x"], d["hall"]["z"], d["ground"]
    cx, half, depth = (x0 + x1) / 2, (x1 - x0) / 2, (z1 - z0) / 2
    floor, head = y0 + HALL_FLOOR, y0 + HALL_HEAD
    roof, top, reach = hall_roof(d)
    deck = ((x0 - VERANDA, z0 - VERANDA), (x1 + VERANDA, z1))
    parts = [_box("hall-plinth", (deck[0][0], y0 - 0.2, deck[0][1]), (deck[1][0], y0 + HALL_FLOOR - 0.4, deck[1][1]), STONE),
             _box("hall-floor", (deck[0][0], y0 + HALL_FLOOR - 0.4, deck[0][1]), (deck[1][0], floor, deck[1][1]), WOOD)]
    width, run, n = STEPS
    for i in range(n):                                 # stone steps up to the veranda, in front of the middle bay
        rise = HALL_FLOOR * (i + 1) / (n + 1)
        parts.append(_box(f"hall-step{i}", (cx - width / 2, y0 - 0.1, deck[0][1] - run * (n - i)),
                          (cx + width / 2, y0 + rise, deck[0][1]), STONE))
    post = half - HALL_R
    front = [cx - post + 2 * post * k / HALL_BAYS for k in range(HALL_BAYS + 1)]
    side = [z0 + (2 * depth - HALL_R) * k / HALL_SIDE_BAYS for k in range(1, HALL_SIDE_BAYS + 1)]
    for x in front:
        parts += wa.pillar(f"hall-pillar-s{x:+.1f}", x, z0, floor, head, HALL_R, WOOD)
    for sx in (-1, 1):
        for z in side:
            parts += wa.pillar(f"hall-pillar{sx:+d}-{z:.1f}", cx + sx * post, z, floor, head, HALL_R, WOOD)
    parts.append(_box("hall-walls", (x0 + 0.15, floor, z0 + 0.15), (x1 - 0.15, head - 0.5, z1 - 0.15), PLASTER))
    for k, (lo, hi) in enumerate(((0.0, 0.18), (DOOR_HEAD, DOOR_HEAD + 0.22))):     # rails (長押) round the walls
        parts.append(_box(f"hall-rail{k}", (x0 + 0.1, floor + lo, z0 + 0.1), (x1 - 0.1, floor + hi, z1 - 0.1), WOOD))
    parts.append(_box("hall-head", (x0 - 0.05, head - 0.5, z0 - 0.2), (x1 + 0.05, head, z1 + 0.05), WOOD))
    for k in range(HALL_BAYS):                         # lattice doors under wooden transoms across the front
        a, b = front[k] + HALL_R + 0.08, front[k + 1] - HALL_R - 0.08
        parts.append(wa.panel(f"hall-door{k}", (a, z0 - 0.04), (b, z0 - 0.04), floor + 0.18, floor + DOOR_HEAD, 0.12, DARK))
        parts.append(wa.panel(f"hall-transom{k}", (a, z0 - 0.02), (b, z0 - 0.02), floor + DOOR_HEAD + 0.22, head - 0.5,
                              0.1, WOOD))
    for x in front:
        dirs = [(0.0, -1.0)] + ([(1.0 if x > cx else -1.0, 0.0)] if x in (front[0], front[-1]) else [])
        parts += wa.bracket(f"hall-bracket{x:+.1f}", x, head, z0, dirs, HALL_BRACKET, WOOD)
    for name, lo, hi in (("s", (cx - half - reach - 0.2, z0 - reach - 0.2), (cx + half + reach + 0.2, z0 - reach + 0.2)),
                         ("n", (cx - half - reach - 0.2, z1 + reach - 0.2), (cx + half + reach + 0.2, z1 + reach + 0.2)),
                         ("w", (cx - half - reach - 0.2, z0 - reach + 0.2), (cx - half - reach + 0.2, z1 + reach - 0.2)),
                         ("e", (cx + half + reach - 0.2, z0 - reach + 0.2), (cx + half + reach + 0.2, z1 + reach - 0.2))):
        parts.append(_box(f"hall-purlin-{name}", (lo[0], top - 0.4, lo[1]), (hi[0], top, hi[1]), WOOD))
    for sx in (-1, 1):                                 # beams from the side walls out to the side purlins
        for z in side[:-1]:
            parts.append(_box(f"hall-beam{sx:+d}-{z:.1f}", (min(cx + sx * half, cx + sx * (half + reach)), top - 0.65, z - 0.15),
                              (max(cx + sx * half, cx + sx * (half + reach)), top - 0.4, z + 0.15), WOOD))
    parts += roof.panels(TILE) + roof.soffits(WOOD) + roof.ridges(TILE, height=HALL_RIDGE_TILE, width=0.8, segments=4)
    parts += roof.gables(WOOD, WOOD, samples=6)
    parts += roof.rafters((half + reach, depth + reach), WOOD, spacing=1.8)
    parts += noren_parts(cx, z0 - 0.3, floor + DOOR_HEAD)
    for sx in (-1, 1):                                 # lamps under the eave either side of the middle door
        x = cx + sx * (front[4] - front[3]) / 2
        parts += _lamp(f"hall-lamp{sx:+d}", x, floor + DOOR_HEAD + 0.6, z0 - 0.75)
        parts.append(_box(f"hall-lamp-hanger{sx:+d}", (x - 0.03, floor + DOOR_HEAD + 0.9, z0 - 0.78),
                          (x + 0.03, head + 0.3, z0 - 0.72), "wa_black"))         # up to the bracket's arm
    return parts


def noren_parts(cx: float, z: float, top: float) -> list[g.MeshData]:
    """The noren over the middle door: three panels on a rod, the crest on the middle one (the image's right half),
    plain cloth on the outer two; seen from the front and from inside."""
    w, h, gap = NOREN
    iw, ih = BANNER_IMAGE
    span = (iw / 2) / ih * h / w                       # the V span of a crop as wide as the right half, at the panel's aspect
    crest = (0.5, NOREN_CREST_V - span / 2, 1.0, NOREN_CREST_V + span / 2)
    plain = (0.5, 0.0, 1.0, span)
    parts = [_box("noren-rod", (cx - 1.5 * w - gap - 0.15, top - 0.05, z - 0.04), (cx + 1.5 * w + gap + 0.15, top + 0.05,
                                                                                    z + 0.04), WOOD)]
    for k in (-1, 0, 1):
        parts += two_sided(f"noren{k:+d}", (cx + k * (w + gap), top - 0.06 - h / 2, z), (w, h), (0.0, -1.0),
                           "dojo_banner", crest if k == 0 else plain)
    return parts


# --------------------------------------------------------------------------- the annex


def annex_parts(d: dict[str, Any]) -> list[g.MeshData]:
    (x0, x1), (z0, z1), y0 = d["annex"]["x"], d["annex"]["z"], d["ground"]
    cx, zc = (x0 + x1) / 2, (z0 + z1) / 2
    floor, head = y0 + ANNEX_FLOOR, y0 + ANNEX_HEAD
    ox, oz = ANNEX_OVERHANG
    parts = [_box("annex-plinth", (x0 - 0.3, y0 - 0.2, z0 - 0.3), (x1 + 0.3, floor - 0.2, z1 + ANNEX_VERANDA), STONE),
             _box("annex-floor", (x0 - 0.3, floor - 0.2, z0 - 0.3), (x1 + 0.3, floor, z1 + ANNEX_VERANDA), WOOD)]
    xs = [x0 + ANNEX_R + (x1 - x0 - 2 * ANNEX_R) * k / 3 for k in range(4)]
    for z, side in ((z0 + ANNEX_R, "s"), (z1 - ANNEX_R, "n")):
        for x in xs:
            parts += wa.pillar(f"annex-pillar-{side}{x:+.1f}", x, z, floor, head, ANNEX_R, WOOD, segments=8)
    parts.append(_box("annex-walls", (x0 + 0.1, floor, z0 + 0.1), (x1 - 0.1, head - 0.35, z1 - 0.1), PLASTER))
    parts.append(_box("annex-head", (x0 - 0.05, head - 0.35, z0 - 0.05), (x1 + 0.05, head + 0.2, z1 + 0.05), WOOD))
    for k in range(3):                                 # shoji between the front pillars, under a wooden transom
        a, b = xs[k] + ANNEX_R + 0.06, xs[k + 1] - ANNEX_R - 0.06
        parts.append(wa.panel(f"annex-shoji{k}", (a, z1 + 0.02), (b, z1 + 0.02), floor + 0.1, floor + 1.95, 0.08, "wa_paper"))
        parts.append(wa.panel(f"annex-transom{k}", (a, z1 + 0.02), (b, z1 + 0.02), floor + 1.95, head - 0.35, 0.1, WOOD))
    roof = wa.Roof("kirizuma", (cx, zc), ((x1 - x0) / 2 + ox, (z1 - z0) / 2 + oz), y0 + ANNEX_EAVE_Y, y0 + ANNEX_TOP,
                   rise=0.25, rise_len=2.5, camber=0.3, verge=ox, thickness=0.3, rows=4, cell=1.6)
    parts += roof.panels(TILE) + roof.soffits(WOOD) + roof.ridges(TILE, height=0.5, width=0.4, segments=3)
    parts += roof.gables(PLASTER, WOOD, head + 0.2, (z1 - z0) / 2, samples=4)
    parts += roof.rafters(((x1 - x0) / 2, (z1 - z0) / 2), WOOD, spacing=1.0)
    return parts


# --------------------------------------------------------------------------- the garden


def pond_parts(d: dict[str, Any]) -> list[g.MeshData]:
    """The water (a fan over the shore, single-sided, facing up), the stone rim swept round it, and stones on the rim."""
    court = d["court_y"]
    (cx, cz), shore, rim = d["pond"]["centre"], d["pond"]["shore"], d["pond"]["rim"]
    n = len(shore)
    level = court + WATER
    verts = [(cx, level, cz)] + [(x, level, z) for x, z in shore]
    faces = [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)]
    if g.face_normal([verts[i] for i in faces[0]])[1] < 0:
        faces = [f[::-1] for f in faces]
    parts = [g.mesh("pond-water", verts, faces, "pond")]
    lo, hi = court + RIM_LOW, court + RIM_TOP
    sections = [[(s[0], lo, s[1]), (s[0], hi, s[1]), (r[0], hi, r[1]), (r[0], lo, r[1])] for s, r in zip(shore, rim)]
    b = g.GridBuilder()
    for k in range(n):
        p, q = sections[k], sections[(k + 1) % n]
        for j in range(4):
            j1 = (j + 1) % 4
            b.quad(p[j], p[j1], q[j1], q[j])
    parts.append(g.outward(b.build("pond-rim", STONE)))
    for i, k in enumerate(range(1, n, 3)):             # stones along the rim
        (sx, sz), (rx, rz) = shore[k], rim[k]
        parts.append(stone(f"pond-stone{i}", ((sx + rx) / 2, hi + 0.05, (sz + rz) / 2), 0.38 + 0.08 * (i % 3), 0.28))
    return parts


def bridge_parts(d: dict[str, Any]) -> list[g.MeshData]:
    """The vermilion arched bridge (太鼓橋) along Z over the pond: a deck on a sine arch with boards on top, posts and
    a handrail either side, gilt caps on the end posts, and two pairs of piers down to the water."""
    court = d["court_y"]
    x, (z0, z1) = d["bridge"]["x"], d["bridge"]["z"]

    def at(t: float) -> tuple[float, float]:
        return z0 + (z1 - z0) * t, court + 0.05 + BRIDGE_RISE * math.sin(math.pi * t)

    rows = [at(i / BRIDGE_ROWS) for i in range(BRIDGE_ROWS + 1)]
    deck = [[(x + sx * BRIDGE_HALF, y, z) for sx in (-1, 1)] for z, y in rows]
    boards = [[(x + sx * (BRIDGE_HALF - 0.1), y + 0.05, z) for sx in (-1, 1)] for z, y in rows]
    parts = [g.thick_sheet("bridge-deck", deck, (0.0, -0.3, 0.0), VERMILION),
             g.thick_sheet("bridge-boards", boards, (0.0, -0.05, 0.0), WOOD)]
    for sx in (-1, 1):
        px = x + sx * (BRIDGE_HALF - 0.08)
        for k in range(5):
            z, y = at(k / 4)
            parts.append(g.box(f"bridge-post{sx:+d}{k}", (px, y + RAIL / 2, z), (0.12, RAIL, 0.12), VERMILION))
            if k in (0, 4):
                parts.append(g.box(f"bridge-cap{sx:+d}{k}", (px, y + RAIL + 0.06, z), (0.18, 0.12, 0.18), "wa_gold"))
        parts.append(g.tube(f"bridge-rail{sx:+d}", [(px, y + RAIL - 0.04, z) for z, y in rows], 0.05, 6, VERMILION))
        for t in (0.3, 0.7):
            z, y = at(t)
            low = court + WATER - 0.1
            parts.append(g.cylinder(f"bridge-pier{sx:+d}{t:.1f}", (x + sx * (BRIDGE_HALF - 0.25), (low + y - 0.3) / 2, z),
                                    0.12, y - 0.3 - low, 6, VERMILION))
    return parts


def garden_parts(d: dict[str, Any]) -> list[g.MeshData]:
    (xw, xe), (zs, zn) = d["wall"]["x"], d["wall"]["z"]
    y0, court, gx = d["ground"], d["court_y"], d["gate"]["x"]
    inner = WALL_THICK[1] / 2
    parts = [_box("court", (xw + inner, y0 - 0.25, zs + inner), (xe - inner, court, zn - inner), "gravel")]
    # the stone path: pavers on the street in front of the gate, then from the threshold to the hall's steps
    z_steps = d["hall"]["z"][0] - VERANDA - STEPS[1] * STEPS[2]
    runs = ((d["lot"]["z"][0] + 0.3, zs - 0.3, y0), (zs + 0.3 + PAVER[1], z_steps, court))
    k = 0
    for a, b, top in runs:
        n = max(1, round((b - a + PAVER[1]) / sum(PAVER)))
        length = (b - a - (n - 1) * PAVER[1]) / n
        for j in range(n):
            z = a + j * (length + PAVER[1])
            parts.append(_box(f"path-{k}", (gx - PATH_HALF, top - 0.09, z), (gx + PATH_HALF, top + 0.05, z + length), STONE))
            k += 1
    parts += pond_parts(d) + bridge_parts(d)
    bx, (bz0, bz1) = d["bridge"]["x"], d["bridge"]["z"]
    hops = [(bx, bz0 - 0.9), (bx, (bz0 - 0.9 + d["annex"]["z"][1] + ANNEX_VERANDA) / 2)]     # to the annex's veranda
    xs = [bx + 1.4 + (gx - PATH_HALF - 0.9 - bx - 1.4) * k / 6 for k in range(7)]           # to the path, by the hall
    hops += [(x, bz1 + 0.9) for x in xs]
    for i, (x, z) in enumerate(hops):
        parts.append(g.cylinder(f"step-stone{i}", (x, court + 0.03, z), 0.42, 0.14, 6, STONE))
    for i, (x, z) in enumerate(d["lanterns"]):
        parts += stone_lantern(f"lantern-{i}", x, court - 0.05, z)
    for i, (x, z, r) in enumerate(d["rocks"]):         # upright garden rocks east of the path
        parts.append(stone(f"rock-{i}", (x, court + 0.45 * r, z), r, 0.75 * r))
    return parts


# --------------------------------------------------------------------------- trees and banners


def tree_parts(i: int, t: dict[str, Any], base: float) -> list[g.MeshData]:
    """Phase A's interim tree ``i``: a cherry is a trunk under a wide pale-pink crown; a pine a trunk with three flat
    dark-green tiers, each a little off the trunk."""
    x, z, h, r = t["x"], t["z"], t["height"], t["radius"]
    if t["kind"] == "sakura":
        crown = 0.65 * h
        prof = [(0.5 * r, 0.0), (r, 0.3 * crown), (0.95 * r, 0.6 * crown), (0.55 * r, 0.88 * crown), (0.0, crown)]
        return [g.cylinder(f"tree-{i}-trunk", (x, base + 0.25 * h, z), 0.26, 0.5 * h + 0.3, 8, WOOD),
                wa.lathe(f"tree-{i}-crown", (x, base + h - crown, z), prof, 8, "dojo_sakura")]
    parts = [g.cylinder(f"tree-{i}-trunk", (x, base + 0.42 * h, z), 0.22, 0.84 * h + 0.3, 8, WOOD)]
    for k, (y, rr) in enumerate(((0.42, 1.0), (0.64, 0.78), (0.84, 0.5))):
        off = 0.6 * r * (1 - rr) * (1 if k % 2 else -1)
        tier = 0.2 * h
        prof = [(0.35 * rr * r, 0.0), (rr * r, 0.3 * tier), (0.75 * rr * r, 0.65 * tier), (0.0, tier)]
        parts.append(wa.lathe(f"tree-{i}-tier{k}", (x + off, base + y * h, z - off), prof, 8, "dojo_pine"))
    return parts


def banner_parts(i: int, x: float, z: float, y0: float) -> list[g.MeshData]:
    """A banner (幟) on a pole set in a stone, its crossbar holding the flag (the image's left half) east of the
    pole, facing the street (south) and read from inside too."""
    fw, fh = BANNER_FLAG
    top = y0 + BANNER_TOP
    return [g.box(f"banner-{i}-stone", (x, y0 + 0.05, z), (0.45, 0.35, 0.45), STONE),
            g.cylinder(f"banner-{i}-pole", (x, y0 + (BANNER_POLE - 0.2) / 2, z), 0.06, BANNER_POLE + 0.2, 8, "wa_black"),
            g.box(f"banner-{i}-finial", (x, y0 + BANNER_POLE + 0.08, z), (0.12, 0.16, 0.12), "wa_gold"),
            _box(f"banner-{i}-bar", (x, top + 0.02, z - 0.03), (x + fw + 0.12, top + 0.08, z + 0.03), "wa_black"),
            *two_sided(f"banner-{i}-flag", (x + 0.08 + fw / 2, top - fh / 2, z), (fw, fh), (0.0, -1.0), "dojo_banner",
                       (0.0, 0.0, 0.5, 1.0))]


@register("dojo")
def dojo_assemblies(data: dict[str, Any]) -> list[g.Assembly]:
    d = data["dojo"]
    origin = (0.0, 0.0, 0.0)

    def assembly(name: str, parts: list[g.MeshData], occludes: str | None = None) -> g.Assembly:
        sheets = [p.name for p in parts if p.material in ("dojo_plaque", "dojo_banner", "pond")]
        meta: dict[str, Any] = {"refine": REFINE}
        if sheets:
            meta["sheets"] = sheets
        if occludes:                                   # Ruling 8: the layout's occluders this object backs
            meta["occludes"] = [o["id"] for o in d["occluders"] if o["id"].startswith(f"dojo-{occludes}-")]
        return g.Assembly(name, f"dojo-{name}", "dojo", origin, parts, meta)

    base = d["court_y"] - 0.1
    trees = [p for i, t in enumerate(d["trees"]) for p in tree_parts(i, t, base)]
    banners = [p for i, (x, z) in enumerate(d["banners"]) for p in banner_parts(i, x, z, d["ground"])]
    return [assembly("walls", wall_parts(d), "wall"), assembly("gate", gate_parts(d)), assembly("hall", hall_parts(d), "hall"),
            assembly("annex", annex_parts(d)), assembly("garden", garden_parts(d)), assembly("trees", trees),
            assembly("banners", banners)]
