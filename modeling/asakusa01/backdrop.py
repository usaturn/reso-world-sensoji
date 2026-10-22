"""Sector ``backdrop``: far scenery without colliders (Spec 4.2).

Box groups (rings, slum, north bank, Rokku; r11 the river ends and the riverside blocks; r13a the park's rim)
become one mesh per group; the landmarks (Tokyo Tower, central district, Hanayashiki, church, mosque) are one mesh each.
r13a's Shinjuku Imperial Park is three: its ground, its pond and its trees. The Sky Tree is a Meshy model (#93,
``skytree``) in place of stage 1's procedural trunk and decks.

Stage 6 dresses the boxes (Spec 4.2, 5.1-1) while keeping their layout footprints: baked window bands
(``far_*`` materials), a roof cap, plant rooms, masts with an aviation light and setbacks on the high-rises,
broken crowns on the high-rises across the river, neon on the slum blocks that face the river and water tanks
on the mid-rise. Every fitting stays on its own box's roof, below the box's ``headroom`` (the layout keeps
the Tokyo Tower corridor and the Sky Tree over the Hozomon clear), and draws from a string seed of its box.

Wave 2 hangs the giant LED adverts (Spec 4.2 全周, 5.1-1): one sprite-sheet screen (``far_ads.py``) on the wall
of each tower in ``ADS``, on the face that looks towards the site, standing ``AD_PROUD`` off it.
"""
from __future__ import annotations

import json
import math
import random
from typing import Any

from modeling.asakusa01 import SEED
from modeling.asakusa01 import far_ads
from modeling.asakusa01 import geometry as g
from modeling.asakusa01 import shapes
from modeling.asakusa01.layout import (AVENUE_ACROSS, AVENUE_HALF, AVENUE_SLOPE, AVENUE_Z0, PARK_PATH_LIFT,
                                      PARK_TREE_HALF, RIVER_Z, SKYTREE, lawn_y, park_edge_z)
from modeling.asakusa01.materials import MATERIALS
from modeling.asakusa01.props import MESHY_DIR, PROXY
from modeling.asakusa01.sectors import register
from modeling.asakusa01.signage import board

ROOF_HEADROOM = 40.0           # roof fittings rise at most this far above a box outside the view wedges
CAP = 1.2                      # roof slab (parapet) on top of a high-rise
SETBACK_MIN_H = 140.0          # only towers taller than this may step back
TOWER_FACADES = (("far_glass", 0.45), ("far_ribbon", 0.35), ("far_grid", 0.2))
BROKEN_SHARE = 0.6             # high-rises across the river with a broken crown
NEON_SHARE = 0.35              # slum blocks with a neon sign on the face towards the river
NEON_ROWS_Z = -260.0           # ... among those whose north face is no farther south than this
TANK_SHARE = 0.4               # mid-rise blocks with a water tank on the roof

# Wave 2: the towers that carry a giant advert, and its sheet. They hang only where the whole screen is seen from the
# walkable area against the real buildings (part bounding boxes; test_backdrop casts the rays). No tower north, east or
# west of the site qualifies (its own buildings and the north-bank mid-rise hide them), so all of them face the site
# from across the river. r11 (R-12): the seven on the ring-a towers inside Mayoigamori's footprint went with their
# towers (not moved); ring-a-054, cut back to the west of the south road, keeps its advert. r12 (決めたこと 6): the
# forest, now as tall as the towers, hides ring-b-029 (east of it) and ring-a-054 (west of it) from every viewpoint;
# their adverts went (the user accepted fewer adverts).
ADS: tuple[tuple[str, str], ...] = (
    ("ring-b-072", "far_ad_tall_2"),
)
# Stage 7 (D): the Rokku blocks (layout ``led``) show a big LED screen on the face towards the site (Spec 4.2 東の
# 大型 LED 画面). Stage 1 left a bare ``led`` panel there, a blank white plane from the levee; the screens hang like
# the giant adverts (two Rokku campaigns of ``far_ads``, the casino and Terraware ones besides).
ROKKU_SCREENS = {"rokku-1": "far_ad_rokku_wide", "rokku-2": "far_ad_rokku_tall", "rokku-3": "far_ad_wide_3",
                 "rokku-4": "far_ad_tall_2"}
AD_PROUD = 0.05                # the screen's face stands this far off its wall
AD_DEPTH = 0.03                # thickness of the screen (its back stays off the wall)
AD_WIDE_SHARE = 0.85           # a wide screen spans this share of its wall; at most half the wall's height
AD_TALL_SHARE = 0.55           # a tall screen is this share of its wall wide; at most 0.6 of the wall's height
SKYTREE_ASSET = "skytree"      # #93: assets/meshy/skytree, the Meshy web app's N◎VA Sky Tree
SKYTREE_PLAN = 0.716           # finish.py --plan-scale: its 181.5 m base squeezed to the procedural trunk's 130 m
# Heights (m, on the finished model) of its two decks. The V2 checks guard the trunk, not the decks (stage 1's decks
# were never guarded either). In V2 the second row's lanterns hang in front of the big deck's sides (#93, accepted).
SKYTREE_DECKS = ((505.0, 712.0), (936.0, 1041.0))
FACES = {"n": ((0.0, 1.0), 0.0), "e": ((1.0, 0.0), 90.0), "s": ((0.0, -1.0), 180.0), "w": ((-1.0, 0.0), 270.0)}


def _box(b: dict[str, Any], material: str) -> g.MeshData:
    return g.box(b["id"], [(b["min"][i] + b["max"][i]) / 2 for i in range(3)],
                 [b["max"][i] - b["min"][i] for i in range(3)], material)


def _slab(name: str, x0: float, x1: float, z0: float, z1: float, y0: float, y1: float,
          material: str) -> list[g.MeshData]:
    """A box whose five side/bottom faces keep ``material`` and whose top face is its own ``far_roof`` quad (r13a: seen
    from the sky the facade's windows no longer show on the roof). The wall part keeps the box's eight vertices, so its
    bounds and the walls' UVs are those of the plain box; the triangle count is the same."""
    box = g.box(name, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), material)
    if material == "far_roof":
        return [box]
    walls = g.mesh(name, box.vertices, [f for k, f in enumerate(box.faces) if k != 4], material)
    top = g.mesh(f"{name}-top", [box.vertices[i] for i in box.faces[4]], [(0, 1, 2, 3)], "far_roof")
    return [walls, top]


def _rng(kind: str, b: dict[str, Any]) -> random.Random:
    return random.Random(f"{SEED}:{kind}:{b['id']}")


def _pick(rng: random.Random, weighted: tuple[tuple[str, float], ...]) -> str:
    return rng.choices([k for k, _ in weighted], [w for _, w in weighted])[0]


def _roof(bid: str, rng: random.Random, x0: float, x1: float, z0: float, z1: float, y: float,
          headroom: float) -> list[g.MeshData]:
    """Plant room on one half of the roof (along its longer side); a mast with an aviation light or a cooling
    block on the other half. Everything stays inside the roof and below ``y + headroom``."""
    if headroom < 2.0:
        return []
    along_x = x1 - x0 >= z1 - z0
    mid = (x0 + x1) / 2 if along_x else (z0 + z1) / 2
    halves = ([(x0, mid, z0, z1), (mid, x1, z0, z1)] if along_x else [(x0, x1, z0, mid), (x0, x1, mid, z1)])
    if rng.random() < 0.5:
        halves.reverse()
    parts = []
    (a0, a1, b0, b1), (c0, c1, d0, d1) = halves
    pw, pd = (a1 - a0) * rng.uniform(0.45, 0.8), (b1 - b0) * rng.uniform(0.35, 0.7)
    ph = min(rng.uniform(4.0, 9.0), headroom)
    px, pz = rng.uniform(a0 + pw / 2, a1 - pw / 2), rng.uniform(b0 + pd / 2, b1 - pd / 2)
    parts.append(g.box(f"{bid}-plant", (px, y + ph / 2, pz), (pw, ph, pd), "far_plant"))
    mx, mz = (c0 + c1) / 2, (d0 + d1) / 2
    if headroom >= 15.0 and rng.random() < 0.55:
        mh = min(rng.uniform(14.0, 36.0), headroom - 1.3)
        parts.append(g.box(f"{bid}-mast", (mx, y + mh / 2, mz), (0.9, mh, 0.9), "far_plant"))
        parts.append(g.box(f"{bid}-beacon", (mx, y + mh + 0.6, mz), (1.4, 1.2, 1.4), "neon_red"))
    elif rng.random() < 0.6:
        cw, cd = (c1 - c0) * rng.uniform(0.3, 0.6), (d1 - d0) * rng.uniform(0.3, 0.6)
        ch = min(rng.uniform(2.5, 4.5), headroom)
        parts.append(g.box(f"{bid}-cooling", (mx, y + ch / 2, mz), (cw, ch, cd), "far_plant"))
    return parts


def tower_parts(b: dict[str, Any], material: str | None = None) -> list[g.MeshData]:
    """A high-rise: window bands, an optional setback, the roof cap and the roof fittings."""
    rng = _rng("tower", b)
    (x0, y0, z0), (x1, y1, z1) = b["min"], b["max"]
    facade = material or _pick(rng, TOWER_FACADES)
    top = y1 - CAP
    parts = []
    if y1 - y0 > SETBACK_MIN_H and rng.random() < 0.45:
        split = y0 + (y1 - y0) * rng.uniform(0.6, 0.78)
        ix, iz = (x1 - x0) * rng.uniform(0.1, 0.2), (z1 - z0) * rng.uniform(0.1, 0.2)
        parts.extend(_slab(f"{b['id']}-base", x0, x1, z0, z1, y0, split, facade))
        x0, x1, z0, z1 = x0 + ix, x1 - ix, z0 + iz, z1 - iz
        parts.extend(_slab(f"{b['id']}-body", x0, x1, z0, z1, split, top, facade))
    else:
        parts.extend(_slab(f"{b['id']}-body", x0, x1, z0, z1, y0, top, facade))
    parts.extend(_slab(f"{b['id']}-cap", x0, x1, z0, z1, top, y1, "far_roof"))
    return parts + _roof(b["id"], rng, x0, x1, z0, z1, y1, b.get("headroom", ROOF_HEADROOM))


def broken_parts(b: dict[str, Any]) -> list[g.MeshData]:
    """A high-rise across the river with its top floors gone: the shell stops short and two or three of its
    four quarters still stand to a ragged height."""
    rng = _rng("broken", b)
    (x0, y0, z0), (x1, y1, z1) = b["min"], b["max"]
    cut = y1 - rng.uniform(12.0, 24.0)
    parts = _slab(f"{b['id']}-body", x0, x1, z0, z1, y0, cut, "far_slum")
    xm, zm = x0 + (x1 - x0) * rng.uniform(0.35, 0.65), z0 + (z1 - z0) * rng.uniform(0.35, 0.65)
    quarters = ((x0, xm, z0, zm), (xm, x1, z0, zm), (x0, xm, zm, z1), (xm, x1, zm, z1))
    for k in sorted(rng.sample(range(4), rng.choice((2, 3)))):
        qx0, qx1, qz0, qz1 = quarters[k]
        parts.extend(_slab(f"{b['id']}-stub-{k}", qx0, qx1, qz0, qz1, cut, rng.uniform(cut + 3.0, y1),
                           "far_slum"))
    return parts


def midrise_parts(b: dict[str, Any], cap: bool = False) -> list[g.MeshData]:
    """A mid-rise block with window bands; with ``cap`` a roof slab and the high-rise roof fittings, else a water
    tank on some roofs."""
    rng = _rng("midrise", b)
    (x0, y0, z0), (x1, y1, z1) = b["min"], b["max"]
    headroom = b.get("headroom", ROOF_HEADROOM)
    if cap:
        return [*_slab(f"{b['id']}-body", x0, x1, z0, z1, y0, y1 - CAP, "far_midrise"),
                *_slab(f"{b['id']}-cap", x0, x1, z0, z1, y1 - CAP, y1, "far_roof"),
                *_roof(b["id"], rng, x0, x1, z0, z1, y1, headroom)]
    parts = _slab(f"{b['id']}-body", x0, x1, z0, z1, y0, y1, "far_midrise")
    if rng.random() < TANK_SHARE and headroom >= 1.5:
        s, h = rng.uniform(2.5, 4.0), min(rng.uniform(2.0, 3.5), headroom)
        tx, tz = rng.uniform(x0 + s / 2 + 0.5, x1 - s / 2 - 0.5), rng.uniform(z0 + s / 2 + 0.5, z1 - s / 2 - 0.5)
        parts.append(g.box(f"{b['id']}-tank", (tx, y1 + h / 2, tz), (s, h, s), "far_plant"))
    return parts


def slum_parts(b: dict[str, Any]) -> list[g.MeshData]:
    """A slum block; some of those near the river carry a red or cyan neon sign on their north face (it stands
    5 cm proud of the wall, so a neighbour flush against that face hides it instead of being cut by it)."""
    rng = _rng("slum", b)
    (x0, y0, z0), (x1, y1, z1) = b["min"], b["max"]
    parts = _slab(f"{b['id']}-body", x0, x1, z0, z1, y0, y1, "far_slum")
    if z1 > NEON_ROWS_Z and rng.random() < NEON_SHARE:
        upright = rng.random() < 0.5
        if upright:
            sw, sh = rng.uniform(1.2, 2.0), rng.uniform(5.0, 10.0)
        else:
            sw, sh = rng.uniform(3.0, 8.0), rng.uniform(1.2, 2.8)
        sw, sh = min(sw, x1 - x0 - 1.0), min(sh, y1 - y0 - 6.0)
        sx = rng.uniform(x0 + sw / 2 + 0.5, x1 - sw / 2 - 0.5)
        sy = rng.uniform(y0 + 4.0 + sh / 2, y1 - 1.0 - sh / 2)
        material = "neon_red" if rng.random() < 0.7 else "led"
        parts.append(g.box(f"{b['id']}-neon", (sx, sy, z1 - 0.1), (sw, sh, 0.3), material))
    return parts


RIVERFRONT_FINE_X = 500.0          # riverfront blocks with their centre inside |X| < this get the windowed mid-rise build


def _far_parts(group: str, b: dict[str, Any]) -> list[g.MeshData]:
    if group in ("ring-a", "ring-b"):
        if b["max"][2] < RIVER_Z[0]:                        # across the river: the slum's own high-rises
            return broken_parts(b) if _rng("south", b).random() < BROKEN_SHARE else tower_parts(b, "far_slum")
        return tower_parts(b)
    if group == "named":                                # r13a: Oka Dojo left the group for its own sector
        return midrise_parts(b, cap=True)
    if group in ("northbank", "corridor-far"):
        return midrise_parts(b)
    if group == "slum":
        return slum_parts(b)
    if group in ("river-ends", "park-rim"):             # r11: the rows closing the river's ends; r13a: the park's rim
        return tower_parts(b)
    (x0, y0, z0), (x1, y1, z1) = b["min"], b["max"]
    if group in ("riverfront-w", "riverfront-e") and abs(x0 + x1) < 2 * RIVERFRONT_FINE_X:
        return midrise_parts(b, cap=True)               # r13a (決めたこと 3): finer blocks (windows, roof) near the promenade
    if group in ("riverfront-w", "riverfront-e", "north-road"):     # r11: one mid-rise slab each (12 triangles)
        return _slab(f"{b['id']}-body", x0, x1, z0, z1, y0, y1, "far_midrise")
    return _slab(f"{b['id']}-body", x0, x1, z0, z1, y0, y1, "city" if group == "named" else "rail")


def facing(b: dict[str, Any]) -> str:
    """The side (``FACES`` key) of a box that looks most directly towards the site (the origin)."""
    cx, cz = (b["min"][0] + b["max"][0]) / 2, (b["min"][2] + b["max"][2]) / 2
    return max(FACES, key=lambda k: -(FACES[k][0][0] * cx + FACES[k][0][1] * cz))


def ad_screen(b: dict[str, Any], parts: list[g.MeshData], material: str, suffix: str = "ad") -> g.MeshData:
    """A giant advert on the taller wall (the base or the body) of a tower: centred on the face towards the site,
    its top a little below the wall's top, the frame's aspect (2:1 wide, 1:2 tall), front ``AD_PROUD`` off the wall
    and its U running to the right as seen from outside."""
    walls = [g.bounds([p]) for p in parts if p.name in (f"{b['id']}-body", f"{b['id']}-base")]
    lo, hi = max(walls, key=lambda w: w[1][1] - w[0][1])
    side = facing(b)
    (nx, nz), yaw = FACES[side]
    span = hi[0] - lo[0] if side in "ns" else hi[2] - lo[2]
    height = hi[1] - lo[1]
    fw, fh = far_ads.frame_size(MATERIALS[material].image)
    if fw >= fh:
        w = AD_WIDE_SHARE * span
        w = min(w, 0.5 * height * fw / fh)
    else:
        w = AD_TALL_SHARE * span
        w = min(w, 0.6 * height * fw / fh)
    h = w * fh / fw
    top = hi[1] - max(3.0, 0.04 * height)
    x = (lo[0] + hi[0]) / 2 if side in "ns" else (hi[0] if side == "e" else lo[0]) + AD_PROUD * nx
    z = (lo[2] + hi[2]) / 2 if side in "ew" else (hi[2] if side == "n" else lo[2]) + AD_PROUD * nz
    return board(f"{b['id']}-{suffix}", (x, top - h / 2, z), w, h, yaw, (0.0, 0.0, 1.0, 1.0), material,
                 depth=AD_DEPTH)


def skytree(item: dict[str, Any]) -> g.Assembly:
    """#93: the Meshy web app's N◎VA Sky Tree (``assets/meshy/skytree``, finished ``SKYTREE_PLAN`` across so its base
    is 130 m like stage 1's procedural trunk), the axis of its spire on the layout's position and its front (the LED
    screens and drone pads) turned to the site. ``build.place_meshy`` puts the model in.

    The parts are never built: they stand in for the trunk in the V2 checks (test_backdrop, test_garlands). For each
    slice of the model's height (``meta.json`` "outline"), the largest square about the axis inside the model's extent
    there, so no stand-in claims sky the model leaves open; through the decks (``SKYTREE_DECKS``) the trunk's width just
    below or above them, whichever is narrower. Slices whose extent misses the axis (the spire's tip) have none. Like
    every far part they are in world space (the assembly's origin is the world's)."""
    meta = json.loads((MESHY_DIR / SKYTREE_ASSET / "meta.json").read_text(encoding="utf-8"))
    s = item["height"] / meta["height_m"]
    facing = (SKYTREE["bearing"] + 180.0) % 360.0
    turn = math.radians(facing) + math.pi              # the model's front (local -Z) onto the bearing
    at = tuple(round(v, 4) for v in item["position"])
    z0, z1 = meta["bounds_m"]["min"][2], meta["bounds_m"]["max"][2]
    bands = meta["outline"]["xy_m"]
    step = (z1 - z0) / len(bands)
    halves = [min(-e[0], e[1], -e[2], e[3]) if e else 0.0 for e in bands]
    for lo, hi in SKYTREE_DECKS:
        inside = [k for k in range(len(bands)) if lo <= z0 + (k + 0.5) * step <= hi]
        through = min(halves[inside[0] - 1], halves[inside[-1] + 1])
        for k in inside:
            halves[k] = through
    parts = []
    for k, half in enumerate(halves):
        if half <= 0.0:
            continue
        box = g.box(f"skytree-trunk-{k:02d}", (0.0, (z0 + (k + 0.5) * step) * s, 0.0),
                    (2 * half * s, step * s, 2 * half * s), PROXY)
        parts.append(g.transformed(box, turn, at))
    return g.Assembly("skytree", "backdrop-skytree", "backdrop", (0.0, 0.0, 0.0), parts,
                      {"meshy": {"asset": SKYTREE_ASSET, "position": list(at), "facing": round(facing, 4),
                                 "scale": round(s, 6), "triangles": meta["triangles"]}})


def tokyo_tower_parts(item: dict[str, Any]) -> list[g.MeshData]:
    x, y, z = item["position"]
    s = item["height"] / 333.0
    parts = [
        shapes.frustum("tower-legs", (x, y, z), (80.0 * s, 80.0 * s), (28.0 * s, 28.0 * s), 120.0 * s, "tokyo_tower"),
        shapes.frustum("tower-mid", (x, y + 120.0 * s, z), (28.0 * s, 28.0 * s), (12.0 * s, 12.0 * s), 130.0 * s,
                       "tokyo_tower"),
        g.box("tower-deck", (x, y + 150.0 * s, z), (34.0 * s, 8.0 * s, 34.0 * s), "tokyo_tower"),
        g.cylinder("tower-antenna", (x, y + 250.0 * s + 41.5 * s, z), 1.5 * s, 83.0 * s, 8, "tokyo_tower"),
        g.box("tower-scaffold", (x, y + 205.0 * s, z), (16.0 * s, 40.0 * s, 16.0 * s), "crane"),
        g.box("tower-crane-mast", (x + 30.0 * s, y + 140.0 * s, z), (4.0 * s, 280.0 * s, 4.0 * s), "crane"),
        g.box("tower-crane-jib", (x + 5.0 * s, y + 282.0 * s, z), (70.0 * s, 3.0 * s, 3.0 * s), "crane"),
    ]
    return parts


def central_parts(item: dict[str, Any]) -> list[g.MeshData]:
    parts = []
    for t in item["towers"]:
        x, y, z = t["position"]
        w, h = t["width"], t["height"]
        parts.append(shapes.frustum(t["id"], (x, y, z), (w, w), (w * 0.45, w * 0.45), h, "far_arcology"))
        parts.append(g.box(f"{t['id']}-crown", (x, y + h + 4.0, z), (w * 0.3, 8.0, w * 0.3), "led"))
        parts.append(g.box(f"{t['id']}-spire", (x, y + h + 8.0 + h * 0.06, z), (w * 0.04, h * 0.12, w * 0.04),
                           "far_plant"))
    return parts


def hanayashiki_parts(item: dict[str, Any]) -> list[g.MeshData]:
    cx, cy, cz = item["center"]
    r = item["wheel_radius"]
    wheel = g.torus("hana-wheel", (0.0, 0.0, 0.0), r, 0.8, 32, 6, "crane")
    wheel = g.transformed_xyz(wheel, math.pi / 2, 0.0, 0.0, (cx, cy + r + 4.0, cz))
    parts = [wheel, g.box("hana-wheel-legs", (cx, cy + (r + 4.0) / 2, cz), (2.0, r + 4.0, 6.0), "rail")]
    (x0, z0), (x1, z1) = item["coaster"]
    rng = random.Random(SEED + 9)
    for i in range(10):                         # coaster supports with a rail beam on top
        t = i / 9
        x, z = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
        h = 8.0 + 10.0 * math.sin(math.pi * t) + rng.uniform(-2.0, 2.0)
        parts.append(g.box(f"hana-post-{i}", (x, cy + h / 2, z), (0.8, h, 0.8), "rail"))
        parts.append(g.box(f"hana-rail-{i}", (x, cy + h + 0.4, z), (6.0, 0.8, 6.0), "neon_red"))
    return parts


def church_parts(item: dict[str, Any]) -> list[g.MeshData]:
    x, y, z = item["base"]
    w, d = item["size"]
    return [g.box("church-nave", (x, y + 8.0, z), (w, 16.0, d), "city"),
            shapes.frustum("church-spire", (x, y + 16.0, z - d / 2 + 4.0), (6.0, 6.0), (0.3, 0.3),
                           item["spire"] - 16.0, "city")]


def mosque_parts(item: dict[str, Any]) -> list[g.MeshData]:
    x, y, z = item["base"]
    r = item["radius"]
    parts = [g.cylinder("mosque-drum", (x, y + item["drum"] / 2, z), r, item["drum"], 16, "city")]
    parts += shapes.dome("mosque-dome", (x, y + item["drum"], z), r, item["dome"], 4, 16, "skytree")
    parts.append(g.cylinder("mosque-minaret", (x + r + 6.0, y + item["minaret"] / 2, z), 1.6, item["minaret"], 8, "city"))
    return parts


# --------------------------------------------------------------------------- r13a: Shinjuku Imperial Park


def _up(pts: list[g.Vec3]) -> list[g.Vec3]:
    """``pts`` wound so the face looks up (+Y)."""
    return pts if g.face_normal(pts)[1] >= 0 else pts[::-1]


def _south_cut(cell: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """The grid cell ``cell`` (x, z corners round it) cut to the park's side of its south edge (Sutherland-Hodgman). A
    cell's sides run along X or Z, so the crossing comes from the edge's own formula and neighbours share it exactly."""
    def inside(p: tuple[float, float]) -> bool:
        return p[1] >= park_edge_z(p[0]) - 1e-9

    out = []
    for p, q in zip(cell, cell[1:] + cell[:1]):
        if inside(p):
            out.append(p)
        if inside(p) != inside(q):
            if p[0] == q[0]:
                out.append((p[0], park_edge_z(p[0])))
            else:
                out.append(((p[1] - AVENUE_Z0 - AVENUE_HALF * AVENUE_ACROSS) / AVENUE_SLOPE, p[1]))
    return out


def _plan_area(poly: list[tuple[float, float]]) -> float:
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1]))) / 2


def park_ground_parts(park: dict[str, Any]) -> list[g.MeshData]:
    """The park's lawn and gravel paths (決めたこと 6), two single-sided sheets facing up. The lawn covers the park's grid
    cells (those across the avenue's walk cut to it) at ``lawn_y``, but for the pond's apron: there, along each spoke
    from the pond's middle, the terrace (lawn from the shore, the loop path) at the pond's terrace height, then lawn
    ramping to the apron's edge, whose vertices are the grid's own. The two paths north lie PARK_PATH_LIFT over the
    lawn, their ends along the avenue's walk and the park's north edge."""
    xs, zs = park["grid"]
    (ax0, ax1), (az0, az1) = park["apron"]
    lawn, gravel = g.GridBuilder(), g.GridBuilder()

    def face(builder: g.GridBuilder, pts: list[g.Vec3]) -> None:
        builder.faces.append(tuple(builder.v(p) for p in _up(pts)))

    def on_lawn(x: float, z: float, lift: float = 0.0) -> g.Vec3:
        return x, lawn_y(park, x, z) + lift, z

    for x0, x1 in zip(xs, xs[1:]):
        for z0, z1 in zip(zs, zs[1:]):
            if ax0 <= x0 and x1 <= ax1 and az0 <= z0 and z1 <= az1:
                continue                                # the pond's apron
            poly = _south_cut([(x0, z0), (x1, z0), (x1, z1), (x0, z1)])
            if len(poly) >= 3 and _plan_area(poly) > 0.05:
                face(lawn, [on_lawn(x, z) for x, z in poly])
    pond = park["pond"]
    top, edge, shore, (inner, outer) = pond["terrace"], pond["edge"], pond["shore"], pond["loop"]
    for k in range(len(edge)):
        k1 = (k + 1) % len(edge)
        face(lawn, [(shore[k][0], top, shore[k][1]), (inner[k][0], top, inner[k][1]),
                    (inner[k1][0], top, inner[k1][1]), (shore[k1][0], top, shore[k1][1])])
        face(gravel, [(inner[k][0], top, inner[k][1]), (outer[k][0], top, outer[k][1]),
                      (outer[k1][0], top, outer[k1][1]), (inner[k1][0], top, inner[k1][1])])
        face(lawn, [(outer[k][0], top, outer[k][1]), on_lawn(*edge[k]), on_lawn(*edge[k1]),
                    (outer[k1][0], top, outer[k1][1])])
    w = park["path_width"] / 2
    along = (1.0 / AVENUE_ACROSS, AVENUE_SLOPE / AVENUE_ACROSS)    # along the avenue's walk
    for path in park["paths"]:
        sides = []
        for i, (x, z) in enumerate(path):
            if i == 0:
                du = along
            elif i == len(path) - 1:
                du = (1.0, 0.0)
            else:
                dx, dz = path[i + 1][0] - path[i - 1][0], path[i + 1][1] - path[i - 1][1]
                d = math.hypot(dx, dz)
                du = (dz / d, -dx / d)                    # square to the path, to its east side
            sides.append([on_lawn(x - w * du[0], z - w * du[1], PARK_PATH_LIFT),
                          on_lawn(x + w * du[0], z + w * du[1], PARK_PATH_LIFT)])
        for (a, b), (c, d) in zip(sides, sides[1:]):
            face(gravel, [a, b, d, c])
    return [lawn.build("park-lawn", "lawn"), gravel.build("park-gravel", "gravel")]


def _stone(name: str, centre: g.Vec3, radius: float, half: float) -> g.MeshData:
    """A squashed sphere (six sides, two rings at +-30 degrees): a stone on the pond's shore."""
    cx, cy, cz = centre
    verts = [(cx, cy - half, cz)]
    for lat in (-30.0, 30.0):
        r, y = radius * math.cos(math.radians(lat)), cy + half * math.sin(math.radians(lat))
        verts += [(cx + r * math.sin(k * math.tau / 6), y, cz + r * math.cos(k * math.tau / 6)) for k in range(6)]
    verts.append((cx, cy + half, cz))
    faces = [(0, 1 + (k + 1) % 6, 1 + k) for k in range(6)]
    faces += [(1 + k, 1 + (k + 1) % 6, 7 + (k + 1) % 6, 7 + k) for k in range(6)]
    faces += [(13, 7 + k, 7 + (k + 1) % 6) for k in range(6)]
    return g.outward(g.mesh(name, verts, faces, "kerb"))


def park_pond_parts(park: dict[str, Any]) -> list[g.MeshData]:
    """The pond (決めたこと 6): its water a flat fan round the pond's middle out to the shore (``pond``, which drifts),
    a stone bank sloping from the terrace at the shore to under the water, and the stones along the shore."""
    pond = park["pond"]
    (cx, cz), level, top, shore, bank = pond["centre"], pond["water"], pond["terrace"], pond["shore"], pond["bank"]
    n = len(shore)
    verts = [(cx, level, cz)] + [(x, level, z) for x, z in shore]
    faces = [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)]
    if g.face_normal([verts[i] for i in faces[0]])[1] < 0:
        faces = [f[::-1] for f in faces]
    foot = level - 0.08
    sheet = g.GridBuilder()
    for k in range(n):
        k1 = (k + 1) % n
        pts = [(shore[k][0], top, shore[k][1]), (shore[k1][0], top, shore[k1][1]), (bank[k1][0], foot, bank[k1][1]),
               (bank[k][0], foot, bank[k][1])]
        sheet.faces.append(tuple(sheet.v(p) for p in _up(pts)))
    parts = [g.mesh("pond-water", verts, faces, "pond"), sheet.build("pond-bank", "kerb")]
    return parts + [_stone(f"pond-stone-{i:02d}", (x, y, z), r, h) for i, (x, y, z, r, h) in enumerate(park["stones"])]


def park_tree_parts(park: dict[str, Any]) -> list[g.MeshData]:
    """Phase A's interim trees (決めたこと 6): the r12 park's tapered boxes, sunk a little into the ground."""
    foot = 2 * PARK_TREE_HALF
    return [shapes.frustum(f"park-tree-{i:03d}", (x, y, z), (foot, foot), (0.5, 0.5), h, "tree")
            for i, (x, y, z, h) in enumerate(park["trees"])]


def park_assemblies(item: dict[str, Any]) -> list[g.Assembly]:
    """Shinjuku Imperial Park as three objects: its ground (lawn and paths), its pond and its trees."""
    ground, pond = park_ground_parts(item), park_pond_parts(item)
    return [g.Assembly("park", "backdrop-park-ground", "backdrop", (0.0, 0.0, 0.0), ground,
                       {"sheets": [p.name for p in ground]}),
            g.Assembly("park", "backdrop-park-pond", "backdrop", (0.0, 0.0, 0.0), pond,
                       {"sheets": ["pond-water", "pond-bank"]}),
            g.Assembly("park", "backdrop-park-trees", "backdrop", (0.0, 0.0, 0.0), park_tree_parts(item), {})]


SPECIAL = {"tokyo-tower": tokyo_tower_parts, "central": central_parts,
           "hanayashiki": hanayashiki_parts, "church": church_parts, "mosque": mosque_parts}


@register("backdrop")
def backdrop_assemblies(data: dict[str, Any]) -> list[g.Assembly]:
    out, ads = [], dict(ADS)
    for item in data["backdrop"]:
        if item["kind"] == "skytree":
            out.append(skytree(item))
            continue
        if item["kind"] == "park":
            out.extend(park_assemblies(item))
            continue
        if item["kind"] == "boxes":
            parts = []
            for b in item["boxes"]:
                own = _far_parts(item["id"], b)
                parts += own + ([ad_screen(b, own, ads[b["id"]])] if b["id"] in ads else [])
                if b.get("led"):
                    parts.append(ad_screen(b, own, ROKKU_SCREENS[b["id"]], "led"))
            meta = {"occludes": [b["id"] for b in item["boxes"] if b.get("occluder")]}
        else:
            parts = SPECIAL[item["kind"]](item)
            meta = {"occludes": [item["occluder_box"]["id"]]} if "occluder_box" in item else {}
        out.append(g.Assembly(item["kind"], f"backdrop-{item['id']}", "backdrop", (0.0, 0.0, 0.0), parts, meta))
    return out
