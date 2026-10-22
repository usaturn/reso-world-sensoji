"""Sector ``roadway``: Kaminarimon-dori in front of the gate, the two tunnel mouths through the outer buildings, the
far riverside road, the north and south roads by the bridge, camera poles (Spec 12.2, r11; r12 dropped the far cars
and the tunnel barriers) and r13a's diagonal avenue north of the temple (Spec 13.3 北の道路).

Every name below is one object (one assembly, one mesh); rotations are baked into the vertices. Sheets (carriageways,
walks, paint) are single-sided and face up, like the ground ring; paint stands 5 mm above its carriageway. The far road
is cut every <= 25 m and every point stands at the ground ring's height plus a lift (Decision 4): the lift is the street's
0.11 m from r = 150 m outwards (where the ring starts to rise), and ramps down to 0.06 m at the site edge so the far road
meets the street's Y 0.11 without a step (the ring is 0.05 there).
"""
from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any

from modeling.asakusa01 import fittings, plaza, signage
from modeling.asakusa01 import geometry as g
from modeling.asakusa01.layout import ROAD_VERGE, ring_height, road_top
from modeling.asakusa01.sectors import register

PAINT = 0.005                    # paint stands this far above its carriageway
SEG = 25.0                       # longest piece of a far road
LINE_W = 0.15                    # width of lane lines
STOP_W = 0.30                    # width of stop lines
DASH_STREET = 3.0                # centre line of Kaminarimon-dori: 3 m paint, 3 m gap
DASH_FAR = 5.0                   # centre line of the far roads: 5 m paint, 5 m gap
BOLLARD_H, BOLLARD_R, RING_DROP, RING_R, RING_H = 0.8, 0.04, 0.15, 0.05, 0.03
STUD_R, STUD_H = 0.06, 0.03
FOOT = 0.10                      # top of site-ground, the foot of bollards and kerbs
TUNNEL_SIGN = (2.2, 0.55)        # road sign over a mouth: width, height
CREST_R = 0.21                   # crest of 0.42 m across
BEAM = (4.6, 5.1)                # lintel over a mouth, above the void's top (ground 0.1 + 4.5)
FRAME_OUT, FRAME_W = 0.2, 0.4    # the frame stands this far off the wall; posts are this wide
POLE_H, POLE_EVERY = 3.6, 120.0
CAR = (4.4, 1.7, 1.45)           # length, width, height of a car (the bridge traffic sizes its cars from it)


def lift(r: float) -> float:
    """Height of a far carriageway above the ground ring at distance ``r`` from the origin."""
    return 0.06 + 0.05 * min(1.0, max(0.0, (r - 40.0) / 110.0))


def road_y(x: float, z: float) -> float:
    r = math.hypot(x, z)
    return ring_height(r) + lift(r)


def walk_y(x: float, z: float) -> float:
    return road_y(x, z) + 0.04


class _Sheets:
    """Single-sided polygons gathered per material; each ``mesh`` call makes one part."""

    def __init__(self) -> None:
        self.verts: dict[str, list[g.Vec3]] = {}
        self.faces: dict[str, list[tuple[int, ...]]] = {}

    def add(self, material: str, pts: Sequence[g.Vec3], toward: g.Vec3 = (0.0, 1.0, 0.0)) -> None:
        pts = list(pts)
        if g.dot(g.face_normal(pts), toward) < 0:
            pts.reverse()
        vs = self.verts.setdefault(material, [])
        self.faces.setdefault(material, []).append(tuple(range(len(vs), len(vs) + len(pts))))
        vs.extend(pts)

    def parts(self, prefix: str) -> list[g.MeshData]:
        return [g.mesh(f"{prefix}-{m}", self.verts[m], self.faces[m], m) for m in self.verts]


def _box(name: str, lo: Sequence[float], hi: Sequence[float], material: str) -> g.MeshData:
    """A box from its corners, taking the corner values as given (no centre arithmetic)."""
    x0, y0, z0 = lo
    x1, y1, z1 = hi
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    return g.mesh(name, v, ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)), material)


def _assembly(name: str, kind: str, parts: list[g.MeshData]) -> g.Assembly:
    return g.Assembly(kind, name, "roadway", (0.0, 0.0, 0.0), parts, {})


def _cuts(lo: float, hi: float, extra: Sequence[float] = ()) -> list[float]:
    n = math.ceil((hi - lo) / SEG)
    return sorted({lo + (hi - lo) * k / n for k in range(n + 1)} | {e for e in extra if lo < e < hi})


def _dashes(lo: float, hi: float, length: float, skip: Sequence[tuple[float, float]] = ()) -> list[tuple[float, float]]:
    out = []
    s = lo
    while s + length <= hi + 1e-9:
        if not any(s < b and s + length > a for a, b in skip):
            out.append((s, s + length))
        s += 2 * length
    return out


# --------------------------------------------------------------------------- Kaminarimon-dori


def street_parts(data: dict[str, Any]) -> list[g.MeshData]:
    r = data["roadway"]
    (z0, z1), (x0, x1), top, kerb_top = r["street"]["z"], r["street"]["x"], r["street"]["top"], r["street"]["kerb_top"]
    parts = [g.mesh("asphalt", [(x0, top, z0), (x1, top, z0), (x1, top, z1), (x0, top, z1)], [(0, 3, 2, 1)], "asphalt")]
    parts.append(_box("kerb-n", (-25.0, FOOT, z1), (25.0, kerb_top, z1 + 0.2), "kerb"))   # unbroken before the gate
    for side, (kx0, kx1) in (("w", (-25.0, -12.0)), ("e", (12.0, 25.0))):               # the levee steps interrupt it
        parts.append(_box(f"kerb-s-{side}", (kx0, FOOT, z0 - 0.2), (kx1, kerb_top, z0), "kerb"))
    zc, y = (z0 + z1) / 2, top + PAINT
    paint = _Sheets()

    def strip(xa: float, xb: float, za: float, zb: float) -> None:
        paint.add("road_mark", [(xa, y, za), (xb, y, za), (xb, y, zb), (xa, y, zb)])

    bars = r["crosswalk"]["bars"]
    keep = [(r["crosswalk"]["x"][0] - 0.5, r["crosswalk"]["x"][1] + 0.5)]
    for a, b in _dashes(x0, x1, DASH_STREET, keep):
        strip(a, b, zc - LINE_W / 2, zc + LINE_W / 2)
    for ez in r["edge_lines_z"]:
        strip(x0, x1, ez - LINE_W / 2, ez + LINE_W / 2)
    for s in r["stop_lines"]:
        strip(s["x"] - STOP_W / 2, s["x"] + STOP_W / 2, *s["z"])
    for za, zb in bars:                   # r12: stripes run along X, the traffic's direction
        strip(*r["crosswalk"]["x"], za, zb)
    parts += paint.parts("mark")
    for k, (x, z) in enumerate(r["studs"]):
        parts.append(g.cylinder(f"stud-{k}", (x, top + STUD_H / 2, z), STUD_R, STUD_H, 8, "led"))
    return parts


def bollard_parts(data: dict[str, Any]) -> list[g.MeshData]:
    parts = []
    for k, (x, z) in enumerate(data["roadway"]["bollards"]):
        parts.append(g.cylinder(f"post-{k}", (x, FOOT + BOLLARD_H / 2, z), BOLLARD_R, BOLLARD_H, 8, "bollard"))
        parts.append(g.cylinder(f"ring-{k}", (x, FOOT + BOLLARD_H - RING_DROP, z), RING_R, RING_H, 8, "led"))
    return parts


# --------------------------------------------------------------------------- tunnel mouths


def tunnel_parts(data: dict[str, Any], tunnel: dict[str, Any]) -> list[g.MeshData]:
    z0, z1 = data["roadway"]["street"]["z"]
    mouth = tunnel["mouth"]
    inward = 1.0 if mouth < 0 else -1.0            # from the wall towards the plaza
    xs = sorted(tunnel["x"])
    parts = []
    for k, zc in enumerate((z0 + 2.0, z1 - 2.0)):  # two light bands in the void's ceiling (the void's top is Y 4.6)
        parts.append(_box(f"ceiling-light-{k}", (xs[0] + 0.05, BEAM[0] - 0.06, zc - 0.15),
                          (xs[1] - 0.05, BEAM[0] + 0.02, zc + 0.15), "glow_white"))

    def frame(name: str, lo: Sequence[float], hi: Sequence[float]) -> g.MeshData:
        a, b = sorted((mouth, mouth + inward * FRAME_OUT))
        return _box(name, (a, lo[0], lo[1]), (b, hi[0], hi[1]), "kerb")

    parts += [frame("frame-s", (FOOT, z0 - FRAME_W), (BEAM[1], z0)),
              frame("frame-n", (FOOT, z1), (BEAM[1], z1 + FRAME_W)),
              frame("frame-top", (BEAM[0], z0 - FRAME_W), (BEAM[1], z1 + FRAME_W))]
    zc = (z0 + z1) / 2
    wall = mouth + inward * FRAME_OUT
    yaw = 90.0 if inward > 0 else 270.0
    sw, sh = TUNNEL_SIGN
    parts.append(signage.board("sign", (mouth + inward * 0.13, BEAM[1] + 0.05 + sh / 2, zc), sw, sh, yaw,
                               (0.0, 0.0, 1.0, 1.0), "road_sign"))
    normal = (inward, 0.0, 0.0)
    right = (0.0, 0.0, 1.0 if inward > 0 else -1.0)
    parts.append(plaza.crest("crest", plaza.flat((wall, (BEAM[0] + BEAM[1]) / 2, zc), right, normal), CREST_R, normal,
                             "wa_gold"))
    return parts


# --------------------------------------------------------------------------- far roads


def far_parts(data: dict[str, Any], span: Sequence[float]) -> list[g.MeshData]:
    far = data["roadway"]["far"]
    z0, z1 = far["z"]
    n0, n1 = far["north_walk"]
    s0, s1 = far["south_walk"]
    bx0, bx1 = data["bridge"]["x"]
    xs = _cuts(span[0], span[1], (bx0, bx1))
    skip = (bx0 - 1e-6, bx1 + 1e-6)           # the bridge starts at Z -8 here: no south walk over it
    zc = (z0 + z1) / 2
    sh = _Sheets()
    for xa, xb in zip(xs, xs[1:]):
        for material, za, zb, f in (("asphalt", z0, z1, road_y), ("kerb", n0, n1, walk_y), ("kerb", s0, s1, walk_y)):
            if za == s0 and skip[0] <= xa and xb <= skip[1]:
                continue
            sh.add(material, [(xa, f(xa, za), za), (xb, f(xb, za), za), (xb, f(xb, zb), zb), (xa, f(xa, zb), zb)])
        sh.add("kerb", [(xa, road_y(xa, z1), z1), (xb, road_y(xb, z1), z1), (xb, walk_y(xb, z1), z1),
                        (xa, walk_y(xa, z1), z1)], (0.0, 0.0, -1.0))
        if not (skip[0] <= xa and xb <= skip[1]):
            sh.add("kerb", [(xa, road_y(xa, z0), z0), (xb, road_y(xb, z0), z0), (xb, walk_y(xb, z0), z0),
                            (xa, walk_y(xa, z0), z0)], (0.0, 0.0, 1.0))
    for a, b in _dashes(span[0], span[1], DASH_FAR, [(bx0 - ROAD_VERGE, bx1 + ROAD_VERGE)]):
        sh.add("road_mark", [(a, road_y(a, zc - LINE_W / 2) + PAINT, zc - LINE_W / 2),
                             (b, road_y(b, zc - LINE_W / 2) + PAINT, zc - LINE_W / 2),
                             (b, road_y(b, zc + LINE_W / 2) + PAINT, zc + LINE_W / 2),
                             (a, road_y(a, zc + LINE_W / 2) + PAINT, zc + LINE_W / 2)])
    return sh.parts("part")


def bridge_road_parts(road: dict[str, Any]) -> list[g.MeshData]:
    """A north-south road by the bridge: its surface cut every <= 25 m and a dashed centre line."""
    (x0, x1), (z0, z1) = road["x"], road["z"]
    xc = (x0 + x1) / 2
    zs = _cuts(z0, z1)
    sh = _Sheets()
    for za, zb in zip(zs, zs[1:]):
        sh.add("asphalt", [(x0, road_y(x0, za), za), (x1, road_y(x1, za), za), (x1, road_y(x1, zb), zb),
                           (x0, road_y(x0, zb), zb)])
    for a, b in _dashes(z0, z1, DASH_FAR):
        pts = [(xc - LINE_W / 2, a), (xc + LINE_W / 2, a), (xc + LINE_W / 2, b), (xc - LINE_W / 2, b)]
        sh.add("road_mark", [(x, road_y(x, z) + PAINT, z) for x, z in pts])
    return sh.parts("part")


def avenue_parts(avenue: dict[str, Any]) -> list[g.MeshData]:
    """r13a (Spec 13.3 北の道路; 決めたこと 5): the diagonal avenue north of the temple. Cross-sections stand square to X
    (the west end meets the north road's east edge) every <= SEG metres along it; every point of the carriageway is at
    ``road_top``, the walks ``kerb`` higher with a kerb face towards the carriageway and an outer face down to the
    ground ring; a dashed centre line (5 m paint, 5 m gap) like the far roads'."""
    (x0, x1), m, kerb = avenue["x"], avenue["slope"], avenue["kerb"]
    across = math.hypot(1.0, m)
    half, lane = avenue["half"], avenue["half"] - avenue["walk"]

    def at(x: float, off: float) -> tuple[float, float]:
        return x, avenue["z0"] + m * x + off * across

    def up(x: float, z: float, lift: float) -> g.Vec3:
        return x, road_top(x, z) + lift, z

    def ground(x: float, z: float) -> g.Vec3:
        return x, ring_height(math.hypot(x, z)), z

    north = (-m / across, 0.0, 1.0 / across)                  # across the avenue, to its north-west side
    n = math.ceil((x1 - x0) * across / SEG)
    xs = [x0 + (x1 - x0) * k / n for k in range(n + 1)]
    sh = _Sheets()
    for xa, xb in zip(xs, xs[1:]):
        for material, o0, o1, lift in (("asphalt", -lane, lane, 0.0), ("kerb", lane, half, kerb),
                                       ("kerb", -half, -lane, kerb)):
            sh.add(material, [up(*at(xa, o0), lift), up(*at(xb, o0), lift), up(*at(xb, o1), lift),
                              up(*at(xa, o1), lift)])
        for off, toward in ((lane, -1.0), (-lane, 1.0)):     # kerb faces, towards the carriageway
            a, b = at(xa, off), at(xb, off)
            sh.add("kerb", [up(*a, 0.0), up(*b, 0.0), up(*b, kerb), up(*a, kerb)], g.mul(north, toward))
        for off, toward in ((half, 1.0), (-half, -1.0)):     # the walks' outer faces, down to the ground ring
            a, b = at(xa, off), at(xb, off)
            sh.add("kerb", [ground(*a), ground(*b), up(*b, kerb), up(*a, kerb)], g.mul(north, toward))
    for off0, off1 in ((lane, half), (-half, -lane)):          # the walks' ends: at the north road and at the far end
        a, b = at(x0, off0), at(x0, off1)
        sh.add("kerb", [up(*a, 0.0), up(*b, 0.0), up(*b, kerb), up(*a, kerb)], (-1.0, 0.0, 0.0))
        a, b = at(x1, off0), at(x1, off1)
        sh.add("kerb", [ground(*a), ground(*b), up(*b, kerb), up(*a, kerb)], (1.0, 0.0, 0.0))
    a, b = at(x1, -lane), at(x1, lane)                            # the carriageway's far end
    sh.add("kerb", [ground(*a), ground(*b), up(*b, 0.0), up(*a, 0.0)], (1.0, 0.0, 0.0))
    w = LINE_W / 2
    for s0, s1 in _dashes(0.0, (x1 - x0) * across, DASH_FAR):
        xa, xb = x0 + s0 / across, x0 + s1 / across
        sh.add("road_mark", [up(*at(xa, -w), PAINT), up(*at(xb, -w), PAINT), up(*at(xb, w), PAINT),
                             up(*at(xa, w), PAINT)])
    return sh.parts("part")


# --------------------------------------------------------------------------- camera poles


def pole_parts(data: dict[str, Any]) -> list[g.MeshData]:
    n0, n1 = data["roadway"]["far"]["north_walk"]
    z = (n0 + n1) / 2
    xmax = data["roadway"]["far"]["x"][1][1]
    parts = []
    for side, sx in (("w", -1.0), ("e", 1.0)):
        for k in range(1, int(xmax // POLE_EVERY) + 1):
            x = sx * k * POLE_EVERY
            y = walk_y(x, z)
            parts.append(g.cylinder(f"pole-{side}{k}", (x, y + POLE_H / 2, z), 0.08, POLE_H, 6, "bollard"))
            parts += fittings.placed(fittings.camera(180.0, 20.0, arm=0.25), (x, y + POLE_H - 0.2, z - 0.08))
    return parts


@register("roadway")
def roadway_assemblies(data: dict[str, Any]) -> list[g.Assembly]:
    r = data["roadway"]
    west, east = r["far"]["x"]
    out = [_assembly("roadway-street", "street", street_parts(data)),
           _assembly("roadway-bollards", "bollards", bollard_parts(data))]
    for t in r["tunnels"]:
        out.append(_assembly(f"roadway-tunnel-{'w' if t['mouth'] < 0 else 'e'}", "tunnel", tunnel_parts(data, t)))
    out += [_assembly("roadway-far-w", "road", far_parts(data, west)),
            _assembly("roadway-far-e", "road", far_parts(data, east)),
            _assembly("roadway-north", "road", bridge_road_parts(r["north_road"])),
            _assembly("roadway-south", "road", bridge_road_parts(r["south_road"])),
            _assembly("roadway-avenue", "road", avenue_parts(r["avenue"])),
            _assembly("roadway-poles", "poles", pole_parts(data))]
    return out
