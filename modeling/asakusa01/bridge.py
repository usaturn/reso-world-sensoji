"""Sector ``bridge``: the west bridge over the black river and the N◎VA army checkpoint in its middle (Spec 12.3
西の橋と検問所, r11; 決めたこと 9, 15, 16).

Four objects, one assembly (one mesh) each; every part is in world coordinates with its rotation baked in:

* ``bridge-deck``: the reinforced-concrete girder bridge. Its slab is BRIDGE_DECK_DEPTH deep under the deck top's
  polyline (``data["bridge"]["deck"]``), so it rests on the three river piers, which layout stops that far under the
  top. The top is three flush sheets (two walks and the painted carriageway) that meet the riverside road at Z -8 and
  the south road at Z -170; on the south bank the ramp is a solid fill into the ground (its river face is the
  abutment). Concrete parapets with a metal handrail run along both edges, stopping at the tower and the corridor.
* ``bridge-checkpoint``: the armoured gate tower on the checkpoint pier. Two legs (down to the pier where they stand
  outside the deck) and the lintel carry a head that overhangs them on every side; the gate's walls and ceiling glow
  white (決めたこと 16: no Light); a dark visor and a red line run round the head; the roof carries a parapet, four
  corner pylons with red beacons, two gun mounts, searchlights aimed at the site, a radar and two masts. Armoured
  portals frame the gate, red lines run up the legs' cut edges, lit windows and ribs mark their outer faces, the army
  emblem (決めたこと 15) faces the site on the east and the north face, stay cables fan from the tower to the deck's
  edges, and the glass inspection corridor runs north along the east walk.
* ``bridge-traffic``: the queue waiting south of the gate (left-hand traffic: north-bound in the west lane), the
  armoured cars, the striped barriers and the boom closing the gate's south mouth.
* ``bridge-cameras``: camera poles on the checkpoint pier near the tower's corners.

It is a view from the levee about 450 m east (R-2: no way there): the parts go where the silhouette and the lights
show from there. The checkpoint, the traffic and the cameras carry family materials (vertex colours), so their
``refine`` is raised (FAR_REFINE): a 1.5 m grid on a far tower would multiply its triangles for dirt no one sees.
"""
from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any

from modeling.asakusa01 import fittings, layout, roadway, signage
from modeling.asakusa01 import geometry as g
from modeling.asakusa01.layout import BRIDGE_DECK_DEPTH, RIVER_Z, deck_top, ring_height
from modeling.asakusa01.sectors import register

Pt = tuple[float, float]

FAR_REFINE = 50.0                  # longest quad edge before vertex colours (build.REFINE is 1.5 for near objects)
SINK = 0.5                         # solid parts on land reach this far into the ground

# Deck (Spec 12.3: about 20 m outside the parapets, walks along both edges).
WALK = 2.5                         # the glass corridor fills the east walk north of the tower
PARAPET_T, PARAPET_H = 0.3, 0.7    # concrete parapet: thickness, height over the deck top
RAIL_T, RAIL_Y = 0.08, (1.05, 1.15)  # metal handrail on posts over the parapet: section, bottom and top over the deck
POST_EVERY = 5.0
LAMP_EVERY, LAMP = 8.0, (0.25, 0.15)   # red lamps on the parapets over the flat span (spacing; side, height)
PIER_INSET, PIER_CAP = 0.4, 0.8    # a river pier's body stands inside its cap; its cutwaters point along the river
CP_INSET, CP_CAP, CP_CHAMFER = 0.5, 1.0, 2.5   # the checkpoint pier: body inside its cap band, corners cut
PILASTERS = 3                      # ribs on each long face of the checkpoint pier (2 on the short faces)

# Gate tower: heights are over the deck top at the tower (``tower["min"][1]``).
INSET = 2.0                        # legs and lintel stand this far inside the tower's box; the head overhangs them
LEG_CHAMFER = 1.0                  # the tower's vertical outer edges are cut (armour facets)
RECESS = 0.1                       # the glowing gate walls and ceiling are let this deep into the legs and the lintel
SKIRT = (20.0, 22.0)               # the head flares out to the tower's box between these heights
VISOR = (24.2, 25.8)               # dark window band round the head
RED_BAND = (28.7, 29.0)            # red light line round the head under the roof
PROUD = 0.06                       # the bands stand this far off the head
ROOF_PARAPET = (0.4, 1.0)          # thickness, height
PYLON = (1.2, 2.4, 1.0)            # corner pylon: side, height, set in from the corner's cut
BEACON = (0.35, 0.5)               # red warning light on each pylon: radius, height
SEARCHLIGHT = (0.6, 1.2, 1.6, 4.5)   # roof searchlights aimed east at the site: radius, length, height, z off centre
RADAR = (3.0, 1.2, 2.5, 7.0)       # radar panel on a short mast: width, height, mast, in from the west side
RIB = (0.7, 0.35, 4.2, 3.2)        # ribs on the legs' outer faces: width, depth, z off centre, foot over the deck
WINDOW = (0.8, 2.6, 4.5)           # lit inspection windows on the legs' outer faces: bottom, top, half length
JAMB, PORTAL_TOP = 1.5, 9.8        # gate portal: jamb width, top
JAMB_D, HOOD_D = 0.6, 1.0          # the jambs and the hood stand this far off the face
EMBLEM, EMBLEM_Y, PLATE = 5.0, 14.0, (6.0, 0.15)   # board side, centre height; backing plate side and depth
STAY_OUT = 0.5                     # the cable planes run this far outside the deck's edges
STAY_TOP = (19.2, 17.7, 16.2, 14.7)   # anchor heights on the tower, paired with ...
STAY_REACH = (34.0, 26.0, 18.0, 10.0)  # ... the distance of the deck anchor from the tower's face (a fan)
STAY_R = 0.15
GUNS = (("gun-n", 5.0, 3.5, 0.0), ("gun-s", -5.0, -3.5, 180.0))   # x off the centre line, z off the centre, heading
BARREL, BARREL_DIP = 6.0, 4.0      # length, depression (degrees): the barrels reach out over the approaches
MASTS = ((9.0, 5.5), (-9.0, -5.5))
MAST_H = 9.0
POLE_H = 7.0                       # camera poles stand on the checkpoint pier, 1 m off the tower's box

# Traffic.
VAN_SHARE = 0.3
ARMOUR_LEN = 7.0                   # the armoured car's hull runs from -3.5 to +3.5 along its heading
ARMOUR_WHEELS_Z = (-2.4, -1.0, 2.2)
CLOSED_GAP = 5.5                   # the row closing the south-bound lane stands this far north of the armour
BLOCK = (2.0, 0.6, 0.8, 0.25)      # barrier block: length, foot width, height, top width
BLOCK_STEP, MEDIAN_BLOCKS = 2.5, 14   # the medians north and south of the gate


# --------------------------------------------------------------------------- shapes


def _box(name: str, lo: Sequence[float], hi: Sequence[float], material: str) -> g.MeshData:
    return g.box(name, [(lo[i] + hi[i]) / 2 for i in range(3)], [hi[i] - lo[i] for i in range(3)], material)


def _span(name: str, a: float, b: float, lo: Sequence[float], hi: Sequence[float], axis: int,
          material: str) -> g.MeshData:
    """A box with ``lo``/``hi`` corners, its ``axis`` extent taken between ``a`` and ``b`` in either order."""
    lo, hi = list(lo), list(hi)
    lo[axis], hi[axis] = min(a, b), max(a, b)
    return _box(name, lo, hi, material)


def _loft(name: str, rings: Sequence[tuple[Sequence[Pt], float]], material: str) -> g.MeshData:
    """A closed solid through convex (x, z) outlines at rising heights, all with the same corners in the same turn."""
    n = len(rings[0][0])
    verts = [(x, y, z) for ring, y in rings for x, z in ring]
    faces = [tuple(reversed(range(n))), tuple(range((len(rings) - 1) * n, len(rings) * n))]
    for k in range(len(rings) - 1):
        faces += [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for i in range(n)]
    return g.outward(g.mesh(name, verts, faces, material))


def _rect(x0: float, x1: float, z0: float, z1: float) -> list[Pt]:
    return _chamfered(x0, x1, z0, z1, (0.0,) * 4)


def _chamfered(x0: float, x1: float, z0: float, z1: float, cuts: Sequence[float]) -> list[Pt]:
    """A rectangle's outline from its south-west corner east along the south side, each corner (SW, SE, NE, NW) cut
    by ``cuts`` (0: square)."""
    sw, se, ne, nw = cuts
    pts = [(x0, z0 + sw), (x0 + sw, z0), (x1 - se, z0), (x1, z0 + se), (x1, z1 - ne), (x1 - ne, z1), (x0 + nw, z1),
           (x0, z1 - nw)]
    return [p for i, p in enumerate(pts) if p != pts[i - 1]]


def _grown(x0: float, x1: float, z0: float, z1: float, cuts: Sequence[float], d: float) -> list[Pt]:
    """``_chamfered`` moved ``d`` outwards on every side (a 45-degree cut moves too, so its faces stay parallel)."""
    return _chamfered(x0 - d, x1 + d, z0 - d, z1 + d, [c + d * (2.0 - math.sqrt(2.0)) if c else 0.0 for c in cuts])


def _panel(name: str, a: Pt, b: Pt, y0: float, y1: float, out0: float, out1: float, material: str) -> g.MeshData:
    """A slab on the side a -> b of an outline in ``_chamfered``'s turn, from ``out0`` to ``out1`` outside it."""
    length = math.dist(a, b)
    nx, nz = (b[1] - a[1]) / length, (a[0] - b[0]) / length
    quad = [(p[0] + nx * o, p[1] + nz * o) for o, p in ((out0, a), (out0, b), (out1, b), (out1, a))]
    return _loft(name, [(quad, y0), (quad, y1)], material)


def _along(name: str, x0: float, x1: float, stations: Sequence[tuple[float, float, float]], material: str,
           open_top: bool = False) -> g.MeshData:
    """A solid from X ``x0`` to ``x1`` through (z, bottom, top) cross-sections along the bridge; ``open_top`` leaves
    out its top, where the deck's sheets lie."""
    verts = [p for z, y0, y1 in stations for p in ((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))]
    last = len(verts) - 4
    faces = [(3, 2, 1, 0), (last, last + 1, last + 2, last + 3)]
    tops = []
    for k in range(len(stations) - 1):
        a, b = 4 * k, 4 * (k + 1)
        for i in range(4):
            j = (i + 1) % 4
            (tops if i == 2 else faces).append((a + i, a + j, b + j, b + i))
    m = g.outward(g.mesh(name, verts, faces + tops, material))
    return g.MeshData(name, m.vertices, m.faces[:len(faces)], material) if open_top else m


class _Sheet:
    """Up-facing single-sided quads gathered into one part."""

    def __init__(self) -> None:
        self.verts: list[g.Vec3] = []
        self.faces: list[tuple[int, ...]] = []

    def add(self, pts: Sequence[g.Vec3]) -> None:
        pts = list(pts)
        if g.face_normal(pts)[1] < 0:
            pts.reverse()
        self.faces.append(tuple(range(len(self.verts), len(self.verts) + len(pts))))
        self.verts.extend(pts)

    def strip(self, x0: float, x1: float, stations: Sequence[tuple[float, float]], lift: float = 0.0) -> None:
        for (za, ya), (zb, yb) in zip(stations, stations[1:]):
            self.add([(x0, ya + lift, za), (x1, ya + lift, za), (x1, yb + lift, zb), (x0, yb + lift, zb)])

    def part(self, name: str, material: str) -> g.MeshData:
        return g.mesh(name, self.verts, self.faces, material)


def _proud(name: str, face: float, out: float, at: float, depth: float, x: Sequence[float], y: Sequence[float],
           material: str = "armour") -> g.MeshData:
    """A box standing ``at`` to ``at + depth`` off the tower face Z ``face`` (``out``: +1 north, -1 south)."""
    return _span(name, face + out * at, face + out * (at + depth), (x[0], y[0], 0.0), (x[1], y[1], 0.0), 2, material)


def _assembly(name: str, kind: str, parts: list[g.MeshData], **meta: Any) -> g.Assembly:
    return g.Assembly(kind, name, "bridge", (0.0, 0.0, 0.0), parts, meta)


# --------------------------------------------------------------------------- deck


def _tops(deck: list[list[float]], z0: float, z1: float, cuts: Sequence[float] = ()) -> list[tuple[float, float]]:
    """(z, deck top) from ``z0`` south to ``z1`` at the polyline's knees and ``cuts`` between them."""
    zs = {z0, z1} | {z for z, _ in deck if z1 < z < z0} | {z for z in cuts if z1 < z < z0}
    return [(z, deck_top(deck, z)) for z in sorted(zs, reverse=True)]


def _steps(za: float, zb: float, step: float) -> list[float]:
    """Points every ``step`` from ``za`` south towards ``zb``, starting half a step in."""
    n = int((za - zb) // step)
    return [za - step * (i + 0.5) for i in range(n)]


def _ground(x: float, z: float) -> float:
    return ring_height(math.hypot(x, z))


def _checkpoint_pier(b: dict[str, Any]) -> dict[str, Any]:
    zc = (b["tower"]["min"][2] + b["tower"]["max"][2]) / 2
    return next(p for p in b["piers"] if p["min"][2] <= zc <= p["max"][2])


def river_pier(k: int, p: dict[str, Any]) -> list[g.MeshData]:
    """A river pier: a cap under the deck on a body whose cutwaters point up and down the river (along X)."""
    (x0, foot, z0), (x1, top, z1) = p["min"], p["max"]
    bx0, bx1, bz0, bz1 = x0 + PIER_INSET, x1 - PIER_INSET, z0 + PIER_INSET, z1 - PIER_INSET
    nose, zc = (bz1 - bz0) / 2, (bz0 + bz1) / 2
    ring = [(bx0, zc), (bx0 + nose, bz0), (bx1 - nose, bz0), (bx1, zc), (bx1 - nose, bz1), (bx0 + nose, bz1)]
    return [_loft(f"pier-{k}-body", [(ring, foot), (ring, top - PIER_CAP)], "levee"),
            _box(f"pier-{k}-cap", (x0, top - PIER_CAP, z0), (x1, top, z1), "levee")]


def checkpoint_pier(k: int, p: dict[str, Any]) -> list[g.MeshData]:
    """The checkpoint's pier: a cut-cornered block with ribs on its faces under a cap band (kenmon.png)."""
    (x0, foot, z0), (x1, top, z1) = p["min"], p["max"]
    body = (x0 + CP_INSET, x1 - CP_INSET, z0 + CP_INSET, z1 - CP_INSET, (CP_CHAMFER,) * 4)
    ring = _chamfered(*body)
    cap = _grown(*body, CP_INSET)
    parts = [_loft(f"pier-{k}-body", [(ring, foot), (ring, top - CP_CAP)], "levee"),
             _loft(f"pier-{k}-cap", [(cap, top - CP_CAP), (cap, top)], "levee")]
    sides = [(ring[i], ring[(i + 1) % len(ring)]) for i in range(1, len(ring), 2)]   # S, E, N, W (between the cuts)
    for s, (a, b) in enumerate(sides):
        count = PILASTERS if s % 2 == 0 else PILASTERS - 1
        for i in range(count):
            t = (i + 1) / (count + 1)
            m = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            u = ((b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b))
            parts.append(_panel(f"pier-{k}-rib-{s}{i}", (m[0] - u[0] * 0.6, m[1] - u[1] * 0.6),
                                (m[0] + u[0] * 0.6, m[1] + u[1] * 0.6), foot, top - CP_CAP, 0.0, 0.4, "levee"))
    return parts


def deck_parts(data: dict[str, Any]) -> list[g.MeshData]:
    b = data["bridge"]
    deck, (x0, x1), (zn, zs) = b["deck"], b["x"], b["z"]
    xc = (x0 + x1) / 2
    river_s = RIVER_Z[0]
    tower = b["tower"]
    bz0, bz1 = tower["min"][2] + INSET, tower["max"][2] - INSET
    corridor_n = b["corridor"]["max"][2]

    def slab(name: str, za: float, zb: float, bottom) -> g.MeshData:
        return _along(name, x0, x1, [(z, bottom(z, y), y) for z, y in _tops(deck, za, zb)], "levee", open_top=True)

    knees = [z for z, _ in deck[1:-1]]
    parts = [slab("deck-ramp-n", zn, knees[0], lambda z, y: y - BRIDGE_DECK_DEPTH),
             slab("deck-span", knees[0], knees[1], lambda z, y: y - BRIDGE_DECK_DEPTH),
             slab("deck-ramp-s", knees[1], river_s, lambda z, y: y - BRIDGE_DECK_DEPTH),
             slab("deck-bank-s", river_s, zs, lambda z, y: _ground(xc, z) - SINK)]
    stations = _tops(deck, zn, zs, (river_s,))
    for name, (sa, sb), material in (("top-walk-w", (x0, x0 + WALK), "levee"),
                                     ("top-road", (x0 + WALK, x1 - WALK), "asphalt"),
                                     ("top-walk-e", (x1 - WALK, x1), "levee")):
        sheet = _Sheet()
        sheet.strip(sa, sb, stations)
        parts.append(sheet.part(name, material))
    marks = _Sheet()
    w = roadway.LINE_W
    for ex in (x0 + WALK, x1 - WALK - w):                         # edge lines along the walks
        marks.strip(ex, ex + w, stations, roadway.PAINT)
    z = zn
    while z - roadway.DASH_FAR >= zs:                             # dashed centre line, cut at the knees
        marks.strip(xc - w / 2, xc + w / 2, _tops(deck, z, z - roadway.DASH_FAR), roadway.PAINT)
        z -= 2 * roadway.DASH_FAR
    parts.append(marks.part("marks", "road_mark"))
    runs = {"w": (x0, x0 + PARAPET_T, [(zn, bz1), (bz0, zs)]),
            "e": (x1 - PARAPET_T, x1, [(zn, corridor_n), (bz0, zs)])}
    for side, (pa, pb, spans) in runs.items():
        rc = (pa + pb) / 2
        for k, (za, zb) in enumerate(spans):
            tops = _tops(deck, za, zb)
            parts.append(_along(f"parapet-{side}{k}", pa, pb, [(z, y, y + PARAPET_H) for z, y in tops], "levee"))
            parts.append(_along(f"handrail-{side}{k}", rc - RAIL_T / 2, rc + RAIL_T / 2,
                                [(z, y + RAIL_Y[0], y + RAIL_Y[1]) for z, y in tops], "rail"))
            n = max(1, round((za - zb) / POST_EVERY))
            for i in range(n + 1):
                pz = za - 0.1 - (za - zb - 0.2) * i / n
                y = deck_top(deck, pz)
                parts.append(_box(f"post-{side}{k}-{i}", (rc - RAIL_T / 2, y + PARAPET_H - 0.02, pz - RAIL_T / 2),
                                  (rc + RAIL_T / 2, y + RAIL_Y[0] + 0.01, pz + RAIL_T / 2), "rail"))
            lamps = [z for z in _steps(za, zb, LAMP_EVERY) if knees[1] <= z <= knees[0]]
            for i, lz in enumerate(lamps):                        # the checkpoint's red lamps along the flat span
                y = deck_top(deck, lz) + PARAPET_H
                parts.append(_box(f"lamp-{side}{k}-{i}", (rc - LAMP[0] / 2, y, lz - LAMP[0] / 2),
                                  (rc + LAMP[0] / 2, y + LAMP[1], lz + LAMP[0] / 2), "neon_red"))
    cp = _checkpoint_pier(b)
    for k, p in enumerate(b["piers"]):
        parts += checkpoint_pier(k, p) if p is cp else river_pier(k, p)
    return parts


# --------------------------------------------------------------------------- checkpoint


def gun_parts(name: str, x: float, y: float, z: float, heading: float) -> list[g.MeshData]:
    """A remote gun mount on the roof at (x, y, z): base ring, sloped turret, twin barrels dipped towards the
    approach, a sensor pod with a red eye; its front faces ``heading`` (degrees clockwise from north)."""
    rect = _rect
    local = [g.cylinder("base", (0.0, 0.3, 0.0), 1.4, 0.6, 12, "armour"),
             g.cylinder("ring", (0.0, 0.8, 0.0), 0.9, 0.4, 12, "armour"),
             _loft("turret", [(rect(-1.2, 1.2, -1.5, 1.5), 1.0), (rect(-1.2, 1.2, -1.5, 1.5), 1.6),
                              (rect(-1.0, 1.0, -1.3, 0.9), 2.4)], "armour"),
             _box("mantlet", (-0.7, 1.35, 1.3), (0.7, 2.05, 1.8), "armour"),
             _box("sensor", (-1.05, 2.4, -0.2), (-0.35, 3.0, 0.8), "armour"),
             _box("eye", (-0.85, 2.55, 0.8), (-0.55, 2.75, 0.85), "neon_red"),
             _box("ammo", (1.2, 1.15, -0.9), (1.6, 1.9, 0.5), "armour")]
    dip = math.radians(BARREL_DIP)
    for k, bx in enumerate((-0.35, 0.35)):
        start = (bx, 1.7, 1.7)
        tip = (bx, 1.7 - BARREL * math.sin(dip), 1.7 + BARREL * math.cos(dip))
        brake = (bx, tip[1] + 0.5 * math.sin(dip), tip[2] - 0.5 * math.cos(dip))
        local += [g.outward(g.pipe(f"barrel-{k}", start, tip, 0.13, "armour", 6)),
                  g.outward(g.pipe(f"brake-{k}", brake, tip, 0.2, "armour", 6))]
    return [g.transformed(p, math.radians(heading), (x, y, z), name=f"{name}-{p.name}") for p in local]


def checkpoint_parts(data: dict[str, Any]) -> list[g.MeshData]:
    b = data["bridge"]
    t = b["tower"]
    (tx0, t0, tz0), (tx1, top, tz1) = t["min"], t["max"]
    (gx0, gx1), gh = t["gate"]["x"], t["gate"]["height"]
    yp = _checkpoint_pier(b)["max"][1]
    bx0, bx1, bz0, bz1 = tx0 + INSET, tx1 - INSET, tz0 + INSET, tz1 - INSET
    xc, zc = (gx0 + gx1) / 2, (tz0 + tz1) / 2
    c = LEG_CHAMFER
    body = (bx0, bx1, bz0, bz1, (c,) * 4)
    leg_w = _chamfered(bx0, gx0 - RECESS, bz0, bz1, (c, 0.0, 0.0, c))
    leg_e = _chamfered(gx1 + RECESS, bx1, bz0, bz1, (0.0, c, c, 0.0))
    parts = [_loft("leg-w", [(leg_w, yp), (leg_w, t0 + SKIRT[0])], "armour"),
             _loft("leg-e", [(leg_e, yp), (leg_e, t0 + SKIRT[0])], "armour"),
             _box("lintel", (gx0 - RECESS, t0 + gh + RECESS, bz0), (gx1 + RECESS, t0 + SKIRT[0], bz1), "armour"),
             _box("gate-wall-w", (gx0 - RECESS, t0 - 0.02, bz0), (gx0, t0 + gh, bz1), "glow_white"),
             _box("gate-wall-e", (gx1, t0 - 0.02, bz0), (gx1 + RECESS, t0 + gh, bz1), "glow_white"),
             _box("gate-ceiling", (gx0 - RECESS, t0 + gh, bz0), (gx1 + RECESS, t0 + gh + RECESS, bz1), "glow_white")]
    head = _grown(*body, INSET)
    parts += [_loft("head", [(_chamfered(*body), t0 + SKIRT[0]), (head, t0 + SKIRT[1]), (head, top)], "armour"),
              _loft("visor", [(_grown(*body, INSET + PROUD), t0 + y) for y in VISOR], "bldg_glass"),
              _loft("red-band", [(_grown(*body, INSET + PROUD), t0 + y) for y in RED_BAND], "neon_red")]
    for i, a in enumerate(head):                                    # roof parapet along the head's outline
        parts.append(_panel(f"roof-parapet-{i}", a, head[(i + 1) % len(head)], top, top + ROOF_PARAPET[1],
                            -ROOF_PARAPET[0], 0.0, "armour"))
    side, height, setin = PYLON
    for k in range(0, len(head), 2):                                # the cut corners: pylons with red beacons
        (ax, az), (bx, bz) = head[k], head[k + 1]
        mx, mz = (ax + bx) / 2, (az + bz) / 2
        d = math.hypot(xc - mx, zc - mz)
        px, pz = mx + (xc - mx) / d * setin, mz + (zc - mz) / d * setin
        parts += [_box(f"pylon-{k // 2}", (px - side / 2, top, pz - side / 2),
                       (px + side / 2, top + height, pz + side / 2), "armour"),
                  g.cylinder(f"beacon-{k // 2}", (px, top + height + BEACON[1] / 2, pz), BEACON[0], BEACON[1], 8,
                             "neon_red")]
    for name, dx, dz, heading in GUNS:
        parts += gun_parts(name, xc + dx, top, zc + dz, heading)
    for k, (dx, dz) in enumerate(MASTS):
        mx, mz = xc + dx, zc + dz
        bar = top + MAST_H - 2.5
        parts += [g.outward(g.pipe(f"mast-{k}", (mx, top, mz), (mx, top + MAST_H, mz), 0.12, "armour", 6)),
                  g.outward(g.pipe(f"mast-{k}-bar", (mx - 0.9, bar, mz), (mx + 0.9, bar, mz), 0.06, "armour", 6)),
                  _box(f"mast-{k}-light", (mx - 0.15, top + MAST_H, mz - 0.15),
                       (mx + 0.15, top + MAST_H + 0.3, mz + 0.15), "neon_red")]
    for k, (a, bb) in enumerate((((bx0, bz0 + c), (bx0 + c, bz0)), ((bx1 - c, bz0), (bx1, bz0 + c)),
                                 ((bx1, bz1 - c), (bx1 - c, bz1)), ((bx0 + c, bz1), (bx0, bz1 - c)))):
        mid = ((a[0] + bb[0]) / 2, (a[1] + bb[1]) / 2)
        u = ((bb[0] - a[0]) / (c * math.sqrt(2)), (bb[1] - a[1]) / (c * math.sqrt(2)))     # along the cut
        parts.append(_panel(f"red-line-{k}", (mid[0] - u[0] * 0.2, mid[1] - u[1] * 0.2),
                            (mid[0] + u[0] * 0.2, mid[1] + u[1] * 0.2), yp + 0.3, t0 + SKIRT[0] - 0.5, 0.0, 0.05,
                            "neon_red"))
    for name, x, out in (("e", bx1, 1.0), ("w", bx0, -1.0)):       # lit windows and ribs on the legs' outer faces
        parts.append(_span(f"window-{name}", x, x + out * 0.05, (0.0, t0 + WINDOW[0], zc - WINDOW[2]),
                           (0.0, t0 + WINDOW[1], zc + WINDOW[2]), 0, "glow_white"))
        width, depth, dz, foot = RIB
        for k, sz in enumerate((-1.0, 1.0)):
            z = zc + sz * dz
            parts.append(_span(f"rib-{name}{k}", x, x + out * depth, (0.0, t0 + foot, z - width / 2),
                               (0.0, t0 + SKIRT[0], z + width / 2), 0, "armour"))
    radius, length, lift, dz = SEARCHLIGHT
    for k, sz in enumerate((-1.0, 1.0)):                            # searchlights on the east edge of the roof
        x, y, z = tx1 - ROOF_PARAPET[0] - length / 2 - 0.3, top + lift, zc + sz * dz
        parts += [_box(f"searchlight-{k}-stand", (x - 0.3, top, z - 0.3), (x + 0.3, y - radius, z + 0.3), "armour"),
                  g.cylinder(f"searchlight-{k}", (x, y, z), radius, length, 12, "armour", axis="X"),
                  g.cylinder(f"searchlight-{k}-lens", (x + length / 2 + 0.03, y, z), radius * 0.85, 0.06, 12,
                             "glow_white", axis="X")]
    width, height, mast, inset = RADAR                              # a radar panel over the west half of the roof
    rx, rz = tx0 + inset, zc
    parts += [g.outward(g.pipe("radar-mast", (rx, top, rz), (rx, top + mast, rz), 0.15, "armour", 6)),
              _box("radar", (rx - 0.15, top + mast, rz - width / 2), (rx + 0.15, top + mast + height, rz + width / 2),
                   "armour")]
    corridor_top = b["corridor"]["max"][1]
    for name, face, out in (("n", bz1, 1.0), ("s", bz0, -1.0)):     # armoured portals round the gate's mouths
        east_foot = corridor_top + 0.3 if name == "n" else t0 - 0.02   # the corridor runs under the north-east jamb
        jamb_top, hood = t0 + PORTAL_TOP, t0 + gh
        parts += [_proud(f"jamb-{name}w", face, out, 0.0, JAMB_D, (gx0 - JAMB, gx0), (t0 - 0.02, jamb_top)),
                  _proud(f"jamb-{name}e", face, out, 0.0, JAMB_D, (gx1, gx1 + JAMB), (east_foot, jamb_top)),
                  _proud(f"hood-{name}", face, out, 0.0, HOOD_D, (gx0 - JAMB, gx1 + JAMB), (hood + 0.05, jamb_top)),
                  _proud(f"hood-light-{name}", face, out, 0.0, HOOD_D, (gx0, gx1), (hood, hood + 0.05), "glow_white"),
                  _proud(f"hood-red-{name}", face, out, HOOD_D, 0.04, (gx0 + 1.0, gx1 - 1.0), (hood + 0.6, hood + 1.0),
                         "neon_red")]
    # The emblem on the east and the north face, on armour plates (決めたこと 15; the board maps the whole image).
    ey, half = t0 + EMBLEM_Y, PLATE[0] / 2
    parts += [_box("emblem-plate-e", (bx1, ey - half, zc - half), (bx1 + PLATE[1], ey + half, zc + half), "armour"),
              signage.board("emblem-e", (bx1 + PLATE[1] + 0.04, ey, zc), EMBLEM, EMBLEM, 90.0, (0.0, 0.0, 1.0, 1.0),
                            "army_emblem"),
              _box("emblem-plate-n", (xc - half, ey - half, bz1), (xc + half, ey + half, bz1 + PLATE[1]), "armour"),
              signage.board("emblem-n", (xc, ey, bz1 + PLATE[1] + 0.04), EMBLEM, EMBLEM, 0.0, (0.0, 0.0, 1.0, 1.0),
                            "army_emblem")]
    parts += stay_parts(data, bz0, bz1)
    parts += corridor_parts(data, bz1)
    return parts


def stay_parts(data: dict[str, Any], bz0: float, bz1: float) -> list[g.MeshData]:
    """Stay cables fanning from both faces of the tower to brackets on the deck's edges, four on each side of the
    tower in each of the two planes just outside the deck (clear of the parapets and of the glass corridor)."""
    b = data["bridge"]
    deck, (x0, x1), t0 = b["deck"], b["x"], b["tower"]["min"][1]
    parts = []
    for side, face, out in (("n", bz1, 1.0), ("s", bz0, -1.0)):
        for plane, x, edge in (("w", x0 - STAY_OUT, x0), ("e", x1 + STAY_OUT, x1)):
            parts.append(_proud(f"stay-anchor-{side}{plane}", face, out, 0.0, 0.4, (x - 0.4, x + 0.4),
                                (t0 + STAY_TOP[-1] - 1.2, t0 + STAY_TOP[0] + 0.6)))
            for k, (h, reach) in enumerate(zip(STAY_TOP, STAY_REACH)):
                z = face + out * reach
                y = deck_top(deck, z)
                parts += [g.outward(g.pipe(f"stay-{side}{plane}{k}", (x, t0 + h, face + out * 0.4), (x, y - 0.5, z),
                                           STAY_R, "cable", 6)),
                          _span(f"stay-shoe-{side}{plane}{k}", edge, x + (x - edge) * 0.8, (0.0, y - 1.1, z - 0.35),
                                (0.0, y - 0.1, z + 0.35), 0, "armour")]
    return parts


def corridor_parts(data: dict[str, Any], face: float) -> list[g.MeshData]:
    """The glass inspection corridor on the east walk, from the tower's north face (``face``) to its north end:
    dark glass in a metal frame (posts, sills, roof) with a lit line under the roof on its east side."""
    (x0, y0, _), (x1, y1, z1) = data["bridge"]["corridor"]["min"], data["bridge"]["corridor"]["max"]
    z0, foot, roof = face - 0.05, y0 - 0.05, y1 - 0.15
    parts = [_box("corridor-glass", (x0, foot, z0), (x1, roof, z1), "bldg_glass"),
             _box("corridor-roof", (x0 - 0.15, roof, z0), (x1 + 0.15, y1, z1 + 0.15), "bldg_metal"),
             _box("corridor-light", (x1, y1 - 0.55, z0 + 0.3), (x1 + 0.04, y1 - 0.35, z1 - 0.3), "glow_white")]
    n = round((z1 - face) / 4.0)
    for side, x in (("w", x0), ("e", x1)):
        parts.append(_box(f"corridor-sill-{side}", (x - 0.06, foot, z0), (x + 0.06, foot + 0.45, z1), "bldg_metal"))
        for i in range(n + 1):
            z = z1 - (z1 - face) * i / n
            parts.append(_box(f"corridor-post-{side}{i}", (x - 0.08, foot, z - 0.08), (x + 0.08, roof, z + 0.08),
                              "bldg_metal"))
    return parts


# --------------------------------------------------------------------------- traffic and cameras


def car_parts(name: str, x: float, y: float, z: float, heading: float, van: bool) -> list[g.MeshData]:
    """A waiting car (roadway's size) or a box van; its front faces ``heading``, the cabin behind the middle."""
    length, width, height = roadway.CAR
    cabin, cabin_z = length * 0.5, -0.2
    if van:
        length, height, cabin, cabin_z = 5.0, 2.1, 3.6, -0.6
    local = [g.box("under", (0.0, 0.2, 0.0), (width - 0.3, 0.3, length - 0.5), "rail"),
             g.box("body", (0.0, 0.5, 0.0), (width, 0.55, length), "car_white"),
             g.box("cabin", (0.0, 0.775 + (height - 0.8) / 2, cabin_z), (width - 0.2, height - 0.8, cabin),
                   "wa_black")]
    return [g.transformed(p, math.radians(heading), (x, y, z), name=f"{name}-{p.name}") for p in local]


def armour_parts(name: str, x: float, y: float, z: float, heading: float) -> list[g.MeshData]:
    """A six-wheeled armoured car: flared hull with a long sloped glacis, small turret and gun, red light bar."""
    rect = _rect
    local = [_loft("hull", [(rect(-1.25, 1.25, -3.4, 3.1), 0.55), (rect(-1.3, 1.3, -3.5, 3.5), 1.5),
                            (rect(-1.1, 1.1, -3.3, 1.9), 2.3)], "armour"),
             _box("turret", (-0.55, 2.3, -0.8), (0.55, 2.75, 0.4), "armour"),
             g.outward(g.pipe("gun", (0.0, 2.55, 0.4), (0.0, 2.55, 2.4), 0.07, "armour", 6)),
             _box("lightbar", (-0.6, 2.3, -2.9), (0.6, 2.42, -2.7), "neon_red")]
    for i, wz in enumerate(ARMOUR_WHEELS_Z):
        for s, sx in (("l", -1.1), ("r", 1.1)):
            local.append(g.cylinder(f"wheel-{s}{i}", (sx, 0.55, wz), 0.55, 0.4, 10, "rail", axis="X"))
    return [g.transformed(p, math.radians(heading), (x, y, z), name=f"{name}-{p.name}") for p in local]


def block(name: str, x: float, y: float, z: float, along_z: bool, material: str) -> g.MeshData:
    """A barrier block (sloped sides, flat ends) standing on ``y``, sunk 2 cm."""
    length, foot, height, crest = BLOCK
    lx, lz = (foot / 2, length / 2) if along_z else (length / 2, foot / 2)
    tx, tz = (crest / 2, length / 2) if along_z else (length / 2, crest / 2)
    foot_ring, top_ring = _rect(x - lx, x + lx, z - lz, z + lz), _rect(x - tx, x + tx, z - tz, z + tz)
    return _loft(name, [(foot_ring, y - 0.02), (foot_ring, y + 0.25), (top_ring, y + height)], material)


def traffic_parts(data: dict[str, Any]) -> list[g.MeshData]:
    b = data["bridge"]
    deck, (tz0, tz1), (gx0, gx1) = b["deck"], (b["tower"]["min"][2], b["tower"]["max"][2]), b["tower"]["gate"]["x"]
    xc = (gx0 + gx1) / 2
    rng = layout.stream("bridge")
    parts = []
    for k, (x, z, heading) in enumerate(b["cars"]):
        van = rng.random() < VAN_SHARE
        parts += car_parts(f"car-{k}", x + rng.uniform(-0.3, 0.3), deck_top(deck, z), z, heading, van)
    for k, (x, z, heading) in enumerate(b["armour"]):
        parts += armour_parts(f"armour-{k}", x, deck_top(deck, z), z, heading)
    stripe = ("hazard_yellow", "wa_black")
    # The median south of the gate (between the queue and the south-bound lane) and north of it.
    for side, start, step in (("s", tz0 - 3.0, -BLOCK_STEP), ("n", tz1 + 0.5 + BLOCK[0] / 2, BLOCK_STEP)):
        for i in range(MEDIAN_BLOCKS):
            z = start + step * i
            parts.append(block(f"median-{side}{i}", xc, deck_top(deck, z), z, True, stripe[i % 2]))
    # The south-bound lane is closed a few metres north of the armour parked in it.
    zc = max([z for _, z, _ in b["armour"] if z > tz1], default=tz1) + ARMOUR_LEN / 2 + CLOSED_GAP
    for i in range(3):
        x = xc + 1.6 + (BLOCK[0] + 0.2) * i
        parts.append(block(f"closed-{i}", x, deck_top(deck, zc), zc, False, stripe[i % 2]))
    # A boom closes the gate's south mouth in front of the queue (the post stands on the west walk).
    zb = tz0 - 1.2
    yb = deck_top(deck, zb)
    parts.append(_box("boom-post", (gx0 - 1.4, yb, zb - 0.2), (gx0 - 1.0, yb + 1.25, zb + 0.2), "wa_black"))
    xa, n = gx0 - 1.0, 15
    for i in range(n):
        parts.append(_box(f"boom-{i}", (xa + 0.5 * i, yb + 1.0, zb - 0.05), (xa + 0.5 * (i + 1), yb + 1.1, zb + 0.05),
                          stripe[i % 2]))
    return parts


def camera_parts(data: dict[str, Any]) -> list[g.MeshData]:
    """Camera poles on the checkpoint pier 1 m off the tower's corners, one camera along the bridge and one out over
    the river on each."""
    b = data["bridge"]
    (tx0, _, tz0), (tx1, _, tz1) = b["tower"]["min"], b["tower"]["max"]
    yp = _checkpoint_pier(b)["max"][1]
    parts = []
    for k, (x, z, along, out) in enumerate(((tx0 + 1.0, tz1 + 1.0, 0.0, 270.0), (tx1 - 1.0, tz1 + 1.0, 0.0, 90.0),
                                            (tx0 + 1.0, tz0 - 1.0, 180.0, 270.0), (tx1 - 1.0, tz0 - 1.0, 180.0, 90.0))):
        parts += [g.cylinder(f"pole-{k}", (x, yp + POLE_H / 2, z), 0.1, POLE_H, 10, "bldg_metal"),
                  g.box(f"pole-{k}-cap", (x, yp + POLE_H + 0.03, z), (0.24, 0.06, 0.24), "bldg_metal")]
        for yaw, drop in ((along, 0.25), (out, 0.65)):
            a = math.radians(yaw)
            at = (x + 0.1 * math.sin(a), yp + POLE_H - drop, z + 0.1 * math.cos(a))
            parts += [g.MeshData(f"pole-{k}-{int(yaw)}-{p.name}", p.vertices, p.faces, p.material, p.uv)
                      for p in fittings.placed(fittings.camera(yaw, 20.0, arm=0.3), at)]
    return parts


@register("bridge")
def bridge_assemblies(data: dict[str, Any]) -> list[g.Assembly]:
    return [_assembly("bridge-deck", "bridge", deck_parts(data)),
            _assembly("bridge-checkpoint", "checkpoint", checkpoint_parts(data), refine=FAR_REFINE),
            _assembly("bridge-traffic", "cars", traffic_parts(data), refine=FAR_REFINE),
            _assembly("bridge-cameras", "poles", camera_parts(data), refine=FAR_REFINE)]
