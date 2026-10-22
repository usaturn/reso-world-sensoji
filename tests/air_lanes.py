"""Air-lane helpers shared by the traffic and forest tests: the lanes' cars as built, the ring each lane sweeps, and
which parts of the world reach into it."""
import math

from modeling.asakusa01 import geometry as g
from modeling.asakusa01.layout import build_layout
from modeling.asakusa01.sectors import sector_assemblies

MARGIN = 3.0          # clearance round the ring a lane's vehicles sweep (m)


def traffic(kind=None):
    """The traffic sector's assemblies (of one ``kind``) as built from the layout."""
    return [a for a in sector_assemblies(build_layout(), "traffic") if kind is None or a.kind == kind]


def hung(hub):
    """Everything hanging on ``hub``, as outlines about the hub's origin."""
    return [g.transformed(p, 0.0, g.sub(a.origin, hub.origin))
            for a in traffic() if a.meta.get("parent") == hub.name for p in a.parts]


def sweep(hub):
    """The ring a lane's cars sweep round its axis: the radii and world heights of all their outlines' corners."""
    parts = hung(hub)
    rs = [math.hypot(v[0], v[2]) for p in parts for v in p.vertices]
    ys = [v[1] + hub.origin[1] for p in parts for v in p.vertices]
    return min(rs), max(rs), min(ys), max(ys)


def plan_segment(m):
    """r12 Ruling 5: the footprint in plan of a flat upright quad (4 vertices over one line: a forest card) as its two
    ends, or None for any other part."""
    if len(m.vertices) != 4:
        return None
    pts = [(v[0], v[2]) for v in m.vertices]
    a, b = max(((p, q) for p in pts for q in pts), key=lambda pq: math.dist(*pq))
    span = math.dist(a, b)
    if span < 1e-9 or any(abs((p[0] - a[0]) * (b[1] - a[1]) - (p[1] - a[1]) * (b[0] - a[0])) > 1e-6 * span
                          for p in pts):
        return None
    return a, b


def segment_distance(p, a, b):
    """Distance in plan from the point ``p`` to the segment ``a``-``b``."""
    dx, dz = b[0] - a[0], b[1] - a[1]
    t = min(max(((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / (dx * dx + dz * dz), 0.0), 1.0)
    return math.dist(p, (a[0] + t * dx, a[1] + t * dz))


def lane_hits(axis, r1, r2, y1, y2, parts):
    """Parts that reach into the ring ``r1``..``r2`` round the vertical axis through ``axis`` (x, z), between the
    heights ``y1``..``y2``. A flat upright quad is judged by its own segment in plan (r12 Ruling 5: its distances from
    the axis run from the segment's nearest point to its farther end); every other part by its bounds."""
    hits = []
    for name, m, lo, hi in parts:
        if hi[1] < y1 or lo[1] > y2:
            continue
        seg = plan_segment(m)
        if seg:
            near = segment_distance(axis, *seg)
            far = max(math.dist(axis, e) for e in seg)
        else:
            nx, nz = min(max(axis[0], lo[0]), hi[0]), min(max(axis[1], lo[2]), hi[2])
            near = math.hypot(nx - axis[0], nz - axis[1])
            far = max(math.hypot(x - axis[0], z - axis[1]) for x in (lo[0], hi[0]) for z in (lo[2], hi[2]))
        if near <= r2 and far >= r1:
            hits.append(name)
    return hits
