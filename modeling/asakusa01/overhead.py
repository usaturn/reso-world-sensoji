"""Sector ``overhead``: lantern rows over Nakamise and the cables strung across the streets (Spec 5.2; stage 4a).

* ``lanterns-NN``: a wire across the street between the shop rows' eave beams with five small paper lanterns
  (red and white in turn) hanging from it, three rows over each shop row (12 in all).
* ``cables-street-NN``: bundles of three sagging cables from the buildings behind one back alley to the
  buildings behind the other, high over the shop roofs.
* ``cables-alley-NN``: short bundles across the back alleys, from the back walls of the shops (below their
  roofs' eaves) to the buildings behind them, where the alleys get the tangle of the slum (Spec 5.1).
* ``holo-garland-NN`` (stage 4b, A4): a wire across the street halfway between two lantern rows, hung with three
  holo streamers (吹き流し) under small projectors: a glowing ball and a skirt of ribbons whose pattern drifts down
  (``holo_garland``: UnlitMaterial, Additive, scrolled by a Panner2D), two over each shop row (8 in all).

Wires end on bare stretches of wall (between windows, slabs and fittings); nothing hangs lower than
``CLEARANCE`` above the ground and no wire or lantern passes through a building's parts (tests).
"""
from __future__ import annotations

import math
import random
from typing import Any

from modeling.asakusa01 import SEED, STOREY
from modeling.asakusa01 import geometry as g
from modeling.asakusa01 import wa
from modeling.asakusa01.layout import ROW_SPANS, STREET_HALF
from modeling.asakusa01.nakamise import window_columns
from modeling.asakusa01.sectors import register
from modeling.asakusa01.signage import GARLAND

CLEARANCE = 2.6          # lowest point of anything over a walkable street
STREET_SLANT = 6.0       # a street bundle's far end aims up to this far along the street from its near end
WIRE_Y = 5.25            # lantern wire above the shop floor: the middle of the eave beams (5.1-5.4)
LANTERN_XS = (-2.0, -1.0, 0.0, 1.0, 2.0)
LANTERN_H, LANTERN_R = 0.55, 0.2
# Holo garlands (A4): along each shop row, halfway between its lantern rows (at 0.17, 0.5 and 0.83 of the row).
GARLAND_TS = (0.335, 0.665)
GARLAND_SAG = 0.25
# (x, ball radius, streamers, hem above the ground): a big one over the middle of the street, a smaller one each side
FUKINAGASHI = ((0.0, 0.3, 12, 2.8), (-1.7, 0.24, 10, 2.95), (1.7, 0.24, 10, 2.95))
STREAMER_W = 0.12        # a streamer shows the width of one ``GARLAND`` column
HANGER, POD_H, LENS_H, PROJECTED = 0.18, 0.12, 0.02, 0.06   # wire to projector, its body, lens, gap to the hologram
# Stage 7 (D): from V2 the Sky Tree's trunk rises over the Hozomon at a bearing of 8 degrees, so the line of sight
# crosses the street at x = 0.14 * (z - 15.5). These rows move what hangs from their wire across the street (metres
# east) so that nothing but the thin wires stands in front of the trunk (test_garlands).
ROW_SHIFT = {"lanterns-02": -0.5, "holo-garland-02": 0.5}


def _rng(name: str) -> random.Random:
    return random.Random(f"{SEED}:overhead:{name}")


def lantern_row(name: str, z: float, ground: float) -> list[g.MeshData]:
    y = ground + WIRE_Y
    shift = ROW_SHIFT.get(name, 0.0)
    sag = 0.3
    end = STREET_HALF - 0.05                        # 5 cm into the eave beams on either side
    wire = g.catenary((-end, y, z), (end, y, z), sag, 16)
    parts = [g.outward(g.tube("wire", wire, 0.012, 6, "cable"))]
    for k, x in enumerate(x + shift for x in LANTERN_XS):
        t = (x + end) / (2 * end)
        hang = y - sag * 4 * t * (1 - t)
        top = hang - 0.3                                # the lantern's hanger reaches up to the wire
        body = "wa_lantern" if k % 2 == 0 else "wa_paper"
        parts += wa.lantern(f"lantern-{k}", x, top, z, LANTERN_H, LANTERN_R, body, "wa_black", "wa_black", segments=10)
    return parts


def _column_aspect() -> float:
    """Height over width of one ``GARLAND`` column: a face showing the column's width over W metres repeats the
    pattern every ``aspect * W`` metres down."""
    left, top, right, bottom = GARLAND.cell_px(0)
    return (bottom - top) / (right - left)


def streamer(name: str, cx: float, cz: float, top: float, length: float, angle: float, r_top: float,
             r_bottom: float, column: int, v0: float) -> g.MeshData:
    """A thin ribbon hanging ``length`` from ``top`` at ``angle`` (radians from north towards east) round the axis
    through (cx, cz), flaring from ``r_top`` to ``r_bottom``. Its outer face shows ``column`` of ``GARLAND`` across
    its width (left to right seen from outside) and the pattern in its own proportions down its length, starting
    at ``v0``; the inner face shows the same mirrored."""
    n = (math.sin(angle), 0.0, math.cos(angle))
    t = (math.cos(angle), 0.0, -math.sin(angle))         # seen from outside, +t is on the viewer's left
    half = STREAMER_W / 2

    def at(r: float, y: float, side: float) -> g.Vec3:
        return (cx + n[0] * r + t[0] * half * side, y, cz + n[2] * r + t[2] * half * side)

    u0, _, u1, _ = GARLAND.cell_uv(column, 0.02)
    v1 = v0 + length / (_column_aspect() * STREAMER_W)
    grid = [[at(r_bottom, top - length, 1.0), at(r_bottom, top - length, -1.0)],
            [at(r_top, top, 1.0), at(r_top, top, -1.0)]]
    return g.thick_sheet(name, grid, (-n[0] * 0.004, 0.0, -n[2] * 0.004), "holo_garland",
                         [[(u0, v0), (u1, v0)], [(u0, v1), (u1, v1)]])


def holo_ball(name: str, centre: g.Vec3, radius: float, column: int, v0: float) -> g.MeshData:
    """A closed holo sphere with ``column`` projected on it from the south (U across the ball's width, V up in the
    pattern's proportions from ``v0`` at the bottom), so no UV seam breaks the shell; the north shows it mirrored."""
    cx, cy, cz = centre
    prof = [(0.0, 0.0)] + [(radius * math.sin(math.pi * i / 8), radius * (1 - math.cos(math.pi * i / 8)))
                           for i in range(1, 8)] + [(0.0, 2 * radius)]
    m = wa.lathe(name, (cx, cy - radius, cz), prof, 12, "holo_garland")
    u0, _, u1, _ = GARLAND.cell_uv(column, 0.02)
    per_v = 1.0 / (_column_aspect() * 2 * radius)
    uv = tuple((u0 + (u1 - u0) * ((v[0] - cx) / (2 * radius) + 0.5), v0 + (v[1] - cy + radius) * per_v)
               for v in m.vertices)
    return g.MeshData(m.name, m.vertices, m.faces, m.material, uv)


def fukinagashi(k: int, x: float, hang: float, z: float, radius: float, count: int, hem: float, column: int,
                rng: random.Random) -> list[g.MeshData]:
    """A holo streamer (吹き流し) hanging from the wire at (x, hang, z): a hanger and a small projector, and under
    it the hologram, a ball and a skirt of ``count`` ribbons reaching down to about ``hem``."""
    pod = hang - HANGER - POD_H / 2
    parts = [g.outward(g.tube(f"hanger-{k}", [(x, hang, z), (x, pod, z)], 0.008, 6, "cable")),
             g.cylinder(f"pod-{k}", (x, pod, z), 0.07, POD_H, 12, "cam_body"),
             g.cylinder(f"lens-{k}", (x, pod - (POD_H + LENS_H) / 2, z), 0.045, LENS_H, 12, "led")]
    centre = pod - POD_H / 2 - LENS_H - PROJECTED - radius
    parts.append(holo_ball(f"ball-{k}", (x, centre, z), radius, column, rng.random()))
    top = centre - 0.5 * radius                          # the ribbons start inside the ball
    for j in range(count):
        length = (top - hem) * rng.uniform(0.85, 1.0)   # a ragged hem, never below ``hem``
        parts.append(streamer(f"streamer-{k}-{j:02d}", x, z, top, length, math.tau * (j + 0.5) / count,
                              0.75 * radius, 1.15 * radius, column, rng.random()))
    return parts


def holo_garland(name: str, z: float, ground: float, first: int) -> list[g.MeshData]:
    """A wire between the eave beams (like a lantern row's) with ``FUKINAGASHI`` under it: the middle one shows
    column ``first`` of ``GARLAND``, the two beside it the column two further on."""
    rng = _rng(name)
    y = ground + WIRE_Y
    end = STREET_HALF - 0.05                        # 5 cm into the eave beams on either side
    parts = [g.outward(g.tube("wire", g.catenary((-end, y, z), (end, y, z), GARLAND_SAG, 16), 0.012, 6, "cable"))]
    shift = ROW_SHIFT.get(name, 0.0)
    for k, (x, radius, count, hem) in enumerate(FUKINAGASHI):
        x += shift
        t = (x + end) / (2 * end)
        column = (first + (0 if k == 0 else 2)) % GARLAND.cells
        parts += fukinagashi(k, x, y - GARLAND_SAG * 4 * t * (1 - t), z, radius, count, ground + hem, column, rng)
    return parts


def holo_garlands(ground: float) -> list[g.Assembly]:
    out = []
    for z0, z1 in ROW_SPANS:
        for t in GARLAND_TS:
            name = f"holo-garland-{len(out) + 1:02d}"
            out.append(g.Assembly("garland", name, "overhead", (0.0, 0.0, 0.0),
                                  holo_garland(name, z0 + (z1 - z0) * t, ground, len(out)), {"masses": []}))
    return out


def bundle(a: g.Vec3, b: g.Vec3, na: g.Vec3, nb: g.Vec3, sag: float, rng: random.Random, count: int = 3,
           spacing: float = 0.08) -> list[g.MeshData]:
    """``count`` cables between two wall points with outward wall normals ``na`` and ``nb``, stacked
    ``spacing`` apart vertically (so each end stays on its wall face) and sagging by different amounts. Each
    wire stops 3 cm off its wall, inside a bracket that stands on the wall along the normal."""
    parts = []
    for k in range(count):
        off = (k - (count - 1) / 2) * spacing
        pa = (a[0] + na[0] * 0.03, a[1] + off, a[2] + na[2] * 0.03)
        pb = (b[0] + nb[0] * 0.03, b[1] + off, b[2] + nb[2] * 0.03)
        line = g.catenary(pa, pb, sag * rng.uniform(0.8, 1.25), 16)
        parts.append(g.outward(g.tube(f"cable-{k}", line, rng.uniform(0.012, 0.025), 6, "cable")))
    for end, p, n in (("a", a, na), ("b", b, nb)):
        parts.append(g.box(f"bracket-{end}", tuple(p[i] + n[i] * 0.06 for i in range(3)),
                           (0.12, 0.08 + spacing * (count - 1), 0.12), "bldg_metal"))
    return parts


def _buildings(data: dict[str, Any], side: str) -> list[dict[str, Any]]:
    return sorted((m for m in data["masses"] if m["id"].startswith(f"back-{side}")), key=lambda m: m["min"][2])


def _centres(m: dict[str, Any], lo: float, hi: float) -> list[float]:
    """Window-column centres of a building's street face within ``lo``..``hi`` (clear of the seams, where the
    downspouts and blade signs stand)."""
    return [c for c in window_columns(m["min"][2], m["max"][2])[1] if lo <= c <= hi]


def _bands(m: dict[str, Any]) -> list[float]:
    """Heights on a building's street face where a bundle can end: between a window's top and the next slab's lip,
    above the shop roofs (ridges at 7.3 m: the second storey's band, 9.2 m, is the lowest that clears them even
    where the bundle sags most) and under the roof slab, clear of the parapet."""
    y0, top = m["min"][1], m["max"][1] - 0.8
    return [y0 + f * STOREY + 2.7 for f in range(1, 12) if 9.0 <= y0 + f * STOREY + 2.7 <= top]


def street_cables(data: dict[str, Any]) -> list[g.Assembly]:
    """Bundles from the buildings behind one back alley to those behind the other, over the shop roofs. Each
    end sits on a window column's centre between a window's top and the next slab's lip, where the face is bare."""
    out = []
    west, east = _buildings(data, "w"), _buildings(data, "e")
    k = 0
    for w, e in zip(west, east):
        lo = max(w["min"][2], e["min"][2], ROW_SPANS[0][0]) + 1.0     # over the shops, not the gates
        hi = min(w["max"][2], e["max"][2], ROW_SPANS[-1][1]) - 1.0
        cw, ce = _centres(w, lo, hi), _centres(e, lo, hi)
        bw, be = _bands(w), _bands(e)
        rng = _rng(f"street-{w['id']}")
        if not (cw and ce and bw and be):
            continue
        used: list[float] = []
        for za in rng.sample(cw, min(2, len(cw), len(ce))):    # the two bundles take different columns at both ends
            k += 1
            # Stage 7 (stage 4a M-7): a bundle runs aslant to a column up to STREET_SLANT along the street, and its
            # ends may sit a storey apart where both buildings are tall enough, so they do not all hang level and square.
            target = za + rng.uniform(-STREET_SLANT, STREET_SLANT)
            zb = min((c for c in ce if c not in used), key=lambda c: abs(c - target))
            used.append(zb)
            ya = rng.choice(bw)
            yb = rng.choice([y for y in be if abs(y - ya) <= STOREY + 0.01] or be)
            out.append(g.Assembly("cables", f"cables-street-{k:02d}", "overhead", (0.0, 0.0, 0.0),
                                  bundle((w["max"][0], ya, za), (e["min"][0], yb, zb), (1.0, 0.0, 0.0),
                                         (-1.0, 0.0, 0.0), rng.uniform(0.8, 1.4), rng), {"masses": []}))
    return out


def alley_cables(data: dict[str, Any]) -> list[g.Assembly]:
    """Short bundles across the back alleys: from a shop's back wall below its roof's eaves to the building
    behind, below that building's first slab (over its doors, under its first windows' air-conditioners)."""
    out = []
    rows = {s: sorted((m for m in data["masses"] if m["id"].startswith(f"shops-{s}")), key=lambda m: m["min"][2])
            for s in "we"}
    k = 0
    for side, sign in (("w", -1.0), ("e", 1.0)):
        for row in rows[side]:
            rng = _rng(f"alley-{row['id']}")
            backs = [b for b in _buildings(data, side) if b["min"][2] < row["max"][2] and row["min"][2] < b["max"][2]]
            if not backs:
                continue
            back = backs[0]
            x_row = row["max"][0] if sign > 0 else row["min"][0]
            x_back = back["min"][0] if sign > 0 else back["max"][0]
            ground = row["min"][1]
            centres = _centres(back, row["min"][2] + 1.0, row["max"][2] - 1.0)
            for zb in rng.sample(centres, min(2, len(centres))):     # the two bundles take different columns
                k += 1
                za = min(max(zb + rng.uniform(-1.0, 1.0), row["min"][2] + 0.6), row["max"][2] - 0.6)
                a = (x_row, ground + rng.uniform(3.5, 4.0), za)
                b = (x_back, ground + rng.uniform(2.9, 2.96), zb)
                out.append(g.Assembly("cables", f"cables-alley-{k:02d}", "overhead", (0.0, 0.0, 0.0),
                                      bundle(a, b, (sign, 0.0, 0.0), (-sign, 0.0, 0.0), rng.uniform(0.08, 0.16), rng,
                                             count=rng.choice((2, 3)), spacing=0.05), {"masses": []}))
    return out


@register("overhead")
def overhead_assemblies(data: dict[str, Any]) -> list[g.Assembly]:
    ground = data["site_ground"]["max"][1]
    out = []
    k = 0
    for z0, z1 in ROW_SPANS:
        for t in (0.17, 0.5, 0.83):
            k += 1
            out.append(g.Assembly("lanterns", f"lanterns-{k:02d}", "overhead", (0.0, 0.0, 0.0),
                                  lantern_row(f"lanterns-{k:02d}", z0 + (z1 - z0) * t, ground), {"masses": []}))
    return out + street_cables(data) + alley_cables(data) + holo_garlands(ground)
