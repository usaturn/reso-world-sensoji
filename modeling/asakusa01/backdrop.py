"""Sector ``backdrop``: far scenery without colliders (Spec 4.2).

Box groups (rings, north bank, Rokku; r11 the river ends and the riverside blocks; r13a the park's rim) become one
mesh per group (r13 決めたこと 13: none stands across the river any more, so the ``slum`` group is empty and left out;
the slum is image cards in the sector ``southbank``); the landmarks (Tokyo Tower, the arcologies of the central district, church, mosque) are one mesh each (r13a:
Hanayashiki left for its own sector ``hanayashiki``). r13a's Shinjuku Imperial Park is four: its ground, its pond, its
trees and its treeline (image cards). The Sky Tree is a Meshy model (#93,
``skytree``) in place of stage 1's procedural trunk and decks.

Stage 6 dresses the boxes (Spec 4.2, 5.1-1) while keeping their layout footprints: baked window bands
(``far_*`` materials), a roof cap, plant rooms, masts with an aviation light and setbacks on the high-rises and
water tanks on the mid-rise. Every fitting stays on its own box's roof, below the box's ``headroom`` (the layout keeps
the Tokyo Tower corridor and the Sky Tree over the Hozomon clear), and draws from a string seed of its box.

Wave 2 hung the giant LED adverts (Spec 4.2 全周, 5.1-1) on the wall of each tower in ``SKY_ADS`` that looks towards the
site, and stage 7 the Rokku blocks' big screens. #288 makes them AR advert devices (``ar_screens``) and moves them: the
towers' adverts float over their roofs, turning (``sky_screen``), and the Rokku blocks' stand on their roofs on a frame
like ``signage.billboard``'s (``rokku_screen``, ``rokku_frame``).
"""
from __future__ import annotations

import json
import math
import random
from typing import Any

from modeling.asakusa01 import SEED
from modeling.asakusa01 import cards
from modeling.asakusa01 import geometry as g
from modeling.asakusa01 import shapes
from modeling.asakusa01.ar_screens import SKY_SPIN, Screen, device, single, two_sided
from modeling.asakusa01.layout import (AVENUE_ACROSS, AVENUE_HALF, AVENUE_SLOPE, AVENUE_Z0, PARK_PATH_LIFT,
                                      SKYTREE, lawn_y, park_edge_z)
from modeling.asakusa01.props import MESHY_DIR, PROXY
from modeling.asakusa01.sectors import register
from modeling.asakusa01.signage import BILLBOARD

ROOF_HEADROOM = 40.0           # roof fittings rise at most this far above a box outside the view wedges
CAP = 1.2                      # roof slab (parapet) on top of a high-rise
SETBACK_MIN_H = 140.0          # only towers taller than this may step back
TOWER_FACADES = (("far_glass", 0.45), ("far_ribbon", 0.35), ("far_grid", 0.2))
TANK_SHARE = 0.4               # mid-rise blocks with a water tank on the roof

# Wave 2: the towers that carry a giant advert. They hung only where the whole screen is seen from the
# walkable area against the real buildings (part bounding boxes; test_backdrop casts the rays). No tower north, east or
# west of the site qualifies (its own buildings and the north-bank mid-rise hide them), so all of them face the site
# from across the river. r11 (R-12): the seven on the ring-a towers inside Mayoigamori's footprint went with their
# towers (not moved); ring-a-054, cut back to the west of the south road, keeps its advert. r12 (決めたこと 6): the
# forest, now as tall as the towers, hides ring-b-029 (east of it) and ring-a-054 (west of it) from every viewpoint;
# their adverts went (the user accepted fewer adverts). r13 決めたこと 13: no tower stands across the river any more, so
# ring-b-072's advert went with it; three hang on high-rises north of the river instead, east and west of the site,
# which the promenade sees (its points out to the lookouts count as walkable since 決めたこと 3): ring-a-019 from X 100,
# ring-a-063 from the west lookout, ring-b-078 from X -100. #288 (Spec 4.5): the adverts float over the towers instead,
# in this (DisplayID) order, SKY_SCALE times their wall size, their lower edge SKY_CLEAR over the tower's highest roof
# fitting, turning SKY_SPIN degrees a second about the vertical through the tower's middle. Spec 4.5 moves one sideways
# if its turning disc reaches into a view wedge (V2's Sky Tree, V7's Tokyo Tower corridor): none does (offset 0 m for
# all three; test_backdrop's V2 and V7 checks see the discs).
SKY_ADS = ("ring-a-019", "ring-a-063", "ring-b-078")
SKY_SCALE = 1.5
SKY_CLEAR = 10.0
# Stage 7 (D): the Rokku blocks (layout ``led``) showed a big LED screen on the face towards the site (Spec 4.2 東の
# 大型 LED 画面). #288 (Spec 4.5): it stands on the roof instead, a little in from the roof's edge on that side, on a
# frame and two posts shaped like ``signage.billboard``'s (scaled to the screen): 2:1, as wide as the wall screen was or
# ROKKU_EDGE_SHARE of the edge, whichever is less, its lower edge ROKKU_LIFT over the roof, clear of the roof fittings.
ROKKU_EDGE_SHARE = 0.8
ROKKU_LIFT = 2.0
FITTING_CLEAR = 0.5            # the rooftop advert's frame and posts keep this far off the roof fittings in plan
# Where a roof fitting stands under the advert, its lower edge clears the fitting by this much instead. Only rokku-4's
# plant room (along its whole west edge, 6.5 m tall) does: at ROKKU_LIFT over it, the advert's lower 1.5 m hid behind
# rokku-2's rooftop advert from every walkable viewpoint (test_backdrop's view rays); at 4 m it shows whole from the
# promenade (X -250). Its lower edge is 10.5 m over its roof, not Spec 4.5's 2 m (recorded in #288's Task 3 report).
ROKKU_LIFT_OVER_FITTINGS = 4.0
AD_ASPECT = 2.0                # every creative frame is 2:1 (512 x 256 px)
AD_DEPTH = 0.03                # a sky advert's front and back faces stand this far apart
AD_WIDE_SHARE = 0.85           # the wall screens spanned this share of their wall; at most half the wall's height
BACKDROP_SLOT = "Asakusa01_Backdrop"    # the sector's Slot (``pipeline``): the parent of the far adverts' devices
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


RIVERFRONT_FINE_X = 500.0          # riverfront blocks with their centre inside |X| < this get the windowed mid-rise build


def _far_parts(group: str, b: dict[str, Any]) -> list[g.MeshData]:
    if group in ("ring-a", "ring-b"):                   # r13 決めたこと 13: none across the river any more
        return tower_parts(b)
    if group == "named":                                # r13a: Oka Dojo left the group for its own sector
        return midrise_parts(b, cap=True)
    if group in ("northbank", "corridor-far", "west-infill"):          # r13a Ruling 20: the blocks west of the park
        return midrise_parts(b)
    if group == "park-rim":                             # r13a: the park's rim (r13 決めたこと 14: the river ends left)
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


def wall_advert(b: dict[str, Any], parts: list[g.MeshData]) -> tuple[float, float]:
    """The size (width, height) of the 2:1 advert that hung on the taller wall (the base or the body) of a tower or a
    Rokku block, on its face towards the site (wave 2, stage 7): what #288's sky and rooftop adverts are sized by."""
    walls = [g.bounds([p]) for p in parts if p.name in (f"{b['id']}-body", f"{b['id']}-base")]
    lo, hi = max(walls, key=lambda w: w[1][1] - w[0][1])
    span = hi[0] - lo[0] if facing(b) in "ns" else hi[2] - lo[2]
    w = min(AD_WIDE_SHARE * span, 0.5 * (hi[1] - lo[1]) * AD_ASPECT)
    return w, w / AD_ASPECT


FITTINGS = ("plant", "mast", "beacon", "cooling", "tank")      # a far box's roof fittings (``_roof``, ``midrise_parts``)


def _rokku_at(b: dict[str, Any], parts: list[g.MeshData]) -> dict[str, Any]:
    """Where a Rokku block's rooftop advert stands: ``signage.billboard``'s shape scaled to the screen (``scale``),
    centred on the roof's edge towards the site and ``0.7 * scale`` in from it. Where a roof fitting comes within
    FITTING_CLEAR of the frame or the posts in plan (rokku-4's plant room runs along its whole west edge), the screen
    rises until its lower edge is ROKKU_LIFT_OVER_FITTINGS over the highest such fitting, and a post over a fitting
    stands on it."""
    side = facing(b)
    (nx, nz), yaw = FACES[side]
    across, along = (2, 0) if side in "ns" else (0, 2)          # the axes of the edge's normal and of the edge
    out = nz if side in "ns" else nx                            # +1: the edge is the box's high side on ``across``
    lo, hi = b["min"], b["max"]
    w = min(wall_advert(b, parts)[0], ROKKU_EDGE_SHARE * (hi[along] - lo[along]))
    h, scale = w / AD_ASPECT, w / BILLBOARD[0]
    mid = (hi[across] if out > 0 else lo[across]) - out * 0.7 * scale
    centre = (lo[along] + hi[along]) / 2
    frame = (0.08 * scale, w + 0.2 * scale)                     # depth, length along the edge
    post = 0.2 * scale
    rim = 0.1 * scale                                           # the border's width: how far the old box stuck out
    posts = (centre - w / 2 + 0.4 * scale, centre + w / 2 - 0.4 * scale)

    def plan(a: float, half_across: float, half_along: float) -> tuple[float, float, float, float]:
        return (mid - half_across, mid + half_across, a - half_along, a + half_along)

    fittings = [g.bounds([p]) for p in parts if p.name.rsplit("-", 1)[-1] in FITTINGS]

    def under(box: tuple[float, float, float, float]) -> list[float]:
        a0, a1, b0, b1 = box
        return [fhi[1] for flo, fhi in fittings
                if flo[across] < a1 + FITTING_CLEAR and a0 - FITTING_CLEAR < fhi[across]
                and flo[along] < b1 + FITTING_CLEAR and b0 - FITTING_CLEAR < fhi[along]]

    roof = hi[1]
    bottom = max([roof + ROKKU_LIFT, *(top + ROKKU_LIFT_OVER_FITTINGS
                                       for top in under(plan(centre, max(frame[0], post) / 2, frame[1] / 2)))])
    bases = [max([roof, *under(plan(a, post / 2, post / 2))]) for a in posts]

    def at(a_across: float, y: float, a_along: float) -> g.Vec3:
        p = [0.0, y, 0.0]
        p[across], p[along] = a_across, a_along
        return tuple(p)  # type: ignore[return-value]

    return {"w": w, "h": h, "yaw": yaw, "frame_at": at(mid, bottom + h / 2, centre),
            "face_at": at(mid + out * 0.06 * scale, bottom + h / 2, centre),
            "bars": [(name, at(mid, y, a), at(frame[0], bh, bl)) for name, y, a, bh, bl in (
                ("top", bottom + h + rim / 2, centre, rim, frame[1]),
                ("bottom", bottom - rim / 2, centre, rim, frame[1]),
                ("side-0", bottom + h / 2, centre - (w + rim) / 2, h, rim),
                ("side-1", bottom + h / 2, centre + (w + rim) / 2, h, rim))],
            "posts": [(at(mid, (base + bottom) / 2, a), at(post, bottom - base, post)) for a, base in zip(posts, bases)]}


def rokku_frame(b: dict[str, Any], parts: list[g.MeshData]) -> list[g.MeshData]:
    """A Rokku block's rooftop advert frame and its two posts (#288), named for the block (``<id>-frame-<bar>``,
    ``<id>-post-<k>``) so the far fittings' checks hold them to its roof. The frame is a border of four bars round
    the screen's rectangle, nothing behind it, so the translucent advert shows the sky through (Spec revision 1)."""
    at = _rokku_at(b, parts)
    return [*(g.box(f"{b['id']}-frame-{n}", c, sz, "bldg_metal") for n, c, sz in at["bars"]),
            *(g.box(f"{b['id']}-post-{k}", c, s, "bldg_metal") for k, (c, s) in enumerate(at["posts"]))]


def rokku_screen(b: dict[str, Any], parts: list[g.MeshData]) -> Screen:
    """A Rokku block's rooftop AR advert device (#288): one face in front of its frame, facing the site."""
    at = _rokku_at(b, parts)
    return device(b["id"], "rokku", BACKDROP_SLOT, single(at["face_at"], at["yaw"]), at["w"], at["h"])


def sky_screen(b: dict[str, Any], parts: list[g.MeshData]) -> Screen:
    """A tower's sky AR advert device (#288): SKY_SCALE times its wall advert, its lower edge SKY_CLEAR over the
    tower's highest point (its roof fittings'), a face each way about the vertical through the tower's middle (the
    spin axis), the front first turned to the site."""
    w, h = (SKY_SCALE * v for v in wall_advert(b, parts))
    bottom = g.bounds(parts)[1][1] + SKY_CLEAR
    (nx, nz), yaw = FACES[facing(b)]
    axis = ((b["min"][0] + b["max"][0]) / 2, bottom + h / 2, (b["min"][2] + b["max"][2]) / 2)
    front = (axis[0] + nx * AD_DEPTH / 2, axis[1], axis[2] + nz * AD_DEPTH / 2)
    return device(f"sky-{b['id']}", "sky", BACKDROP_SLOT, two_sided(front, yaw, AD_DEPTH), w, h, SKY_SPIN)


def _far_boxes(data: dict[str, Any]) -> list[tuple[dict[str, Any], list[g.MeshData]]]:
    """Every far box with its own parts (``_far_parts``)."""
    return [(b, _far_parts(item["id"], b)) for item in data["backdrop"] if item["kind"] == "boxes"
            for b in item["boxes"]]


def rokku_screens(data: dict[str, Any]) -> list[Screen]:
    """The Rokku blocks' rooftop advert devices, in layout order (rokku-1..4)."""
    return [rokku_screen(b, own) for b, own in _far_boxes(data) if b.get("led")]


def sky_screens(data: dict[str, Any]) -> list[Screen]:
    """The sky advert devices, in ``SKY_ADS`` order."""
    boxes = {b["id"]: (b, own) for b, own in _far_boxes(data) if b["id"] in SKY_ADS}
    return [sky_screen(*boxes[bid]) for bid in SKY_ADS]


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


def arcology_parts(item: dict[str, Any]) -> list[g.MeshData]:
    """r13 決めたこと 16 (Task 14): the corporate arcologies, one card each (``cards.placed``) in one mesh."""
    return [cards.placed(c, cross=False) for c in item["cards"]]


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
    return parts + [shapes.stone(f"pond-stone-{i:02d}", (x, y, z), r, h, "kerb")
                    for i, (x, y, z, r, h) in enumerate(park["stones"])]


def park_assemblies(item: dict[str, Any]) -> list[g.Assembly]:
    """Shinjuku Imperial Park as four objects: its ground (lawn and paths), its pond, its trees (決めたこと 12: crossed
    image cards, ``cards.crossed``) and its treeline (single cards along the south and north edges, facing the site)."""
    ground, pond = park_ground_parts(item), park_pond_parts(item)
    trees = [cards.placed(t) for t in item["trees"]]
    line = [cards.placed(s, cross=False) for s in item["treeline"]]
    return [g.Assembly("park", "backdrop-park-ground", "backdrop", (0.0, 0.0, 0.0), ground,
                       {"sheets": [p.name for p in ground]}),
            g.Assembly("park", "backdrop-park-pond", "backdrop", (0.0, 0.0, 0.0), pond,
                       {"sheets": ["pond-water", "pond-bank"]}),
            g.Assembly("park", "backdrop-park-trees", "backdrop", (0.0, 0.0, 0.0), trees,
                       {"sheets": [p.name for p in trees]}),
            g.Assembly("park", "backdrop-park-treeline", "backdrop", (0.0, 0.0, 0.0), line,
                       {"sheets": [p.name for p in line]})]


SPECIAL = {"tokyo-tower": tokyo_tower_parts, "arcology": arcology_parts, "church": church_parts, "mosque": mosque_parts}


@register("backdrop")
def backdrop_assemblies(data: dict[str, Any]) -> list[g.Assembly]:
    out = []
    for item in data["backdrop"]:
        if item["kind"] == "skytree":
            out.append(skytree(item))
            continue
        if item["kind"] == "park":
            out.extend(park_assemblies(item))
            continue
        if item["kind"] == "boxes":
            if not item["boxes"]:                       # r13 決めたこと 13: the slum's boxes, all across the river
                continue
            parts = []
            for b in item["boxes"]:
                own = _far_parts(item["id"], b)
                parts += own + (rokku_frame(b, own) if b.get("led") else [])
            meta = {"occludes": [b["id"] for b in item["boxes"] if b.get("occluder")]}
        else:
            parts = SPECIAL[item["kind"]](item)
            meta = {"occludes": [item["occluder_box"]["id"]]} if "occluder_box" in item else {}
            if item["kind"] == "arcology":              # flat cards, not closed shapes
                meta["sheets"] = [p.name for p in parts]
        out.append(g.Assembly(item["kind"], f"backdrop-{item['id']}", "backdrop", (0.0, 0.0, 0.0), parts, meta))
    return out
