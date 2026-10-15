import math
from collections import deque

import pytest

from modeling.asakusa01 import geometry as g
from modeling.asakusa01.layout import build_layout
from modeling.asakusa01.sectors import sector_assemblies

MAIN = ("gate", "hozomon", "hondo", "precinct")
WALKABLE = ("col-site-ground", "col-promenade", "col-levee-step-", "col-hondo-step-", "col-hondo-porch")
HEAD = 2.0          # a part lower than this is something a visitor could walk into


@pytest.fixture(scope="module")
def data():
    return build_layout()


@pytest.fixture(scope="module")
def stalls(data):
    masses = {m["id"]: m for m in data["masses"]}
    return [(a, masses[a.meta["masses"][0]]) for a in sector_assemblies(data, "fair")]


def test_stalls_keep_clear_of_the_main_buildings_and_each_other(data, stalls):
    # Like the main buildings among themselves: 1 m in plan from every part of the gates, the Hondo and the
    # pagoda (the rows start past the Hozomon's eaves), and no part of a stall inside another sector's mass.
    main = [g.bounds([p]) for s in MAIN for a in sector_assemblies(data, s) for p in a.parts]
    others = [m for m in data["masses"] if m["sector"] != "fair"]
    boxes = {a.name: [g.bounds([p]) for p in a.parts] for a, _ in stalls}
    for name, parts in boxes.items():
        for lo, hi in parts:
            for lo2, hi2 in main:
                assert not (lo[0] < hi2[0] + 1.0 and lo2[0] < hi[0] + 1.0 and
                            lo[2] < hi2[2] + 1.0 and lo2[2] < hi[2] + 1.0), name
            for m in others:
                assert not all(lo[k] < m["max"][k] - 0.02 and m["min"][k] < hi[k] - 0.02 for k in range(3)), \
                    (name, m["id"])
            for other, parts2 in boxes.items():
                if other != name:
                    assert all(lo[0] > hi2[0] + 0.2 or lo2[0] > hi[0] + 0.2 or lo[2] > hi2[2] + 0.2
                               or lo2[2] > hi[2] + 0.2 for lo2, hi2 in parts2), (name, other)


def test_what_a_visitor_could_walk_into_stays_inside_the_collider(data, stalls):
    # The mass is the stall's collider: everything below head height stands inside it; only the awning,
    # its valance, LED line and lanterns overhang the front above head height. Nothing rises past the mass.
    cols = {c["id"]: c for c in data["colliders"]}
    for a, m in stalls:
        c = cols[f"col-{m['id']}"]
        lo_c = [c["center"][k] - c["size"][k] / 2 for k in range(3)]
        hi_c = [c["center"][k] + c["size"][k] / 2 for k in range(3)]
        for p in a.parts:
            lo, hi = g.bounds([p])
            assert hi[1] <= m["max"][1] + 1e-6, (a.name, p.name)
            if lo[1] < m["min"][1] + HEAD:
                assert all(lo_c[k] - 1e-6 <= lo[k] and hi[k] <= hi_c[k] + 1e-6 for k in (0, 2)), (a.name, p.name)


def test_the_approach_and_the_prop_spots_stay_open(data, stalls):
    # The walk from the Hozomon to the Hondo steps and the places of the incense burner and the fortune
    # machine (Meshy props) hold no part of a stall at any height.
    ap = data["precinct"]["approach"]
    spots = data["precinct"]["spots"]
    assert {s["id"] for s in spots} == {"incense-burner", "fortune-machine"}
    for a, _ in stalls:
        for p in a.parts:
            lo, hi = g.bounds([p])
            assert hi[0] <= ap["min"][0] or lo[0] >= ap["max"][0] or hi[2] <= ap["min"][2] or lo[2] >= ap["max"][2], \
                (a.name, p.name)
            for s in spots:
                x, _, z = s["center"]
                dx, dz = max(lo[0] - x, 0.0, x - hi[0]), max(lo[2] - z, 0.0, z - hi[2])
                assert math.hypot(dx, dz) > s["radius"], (a.name, p.name, s["id"])


def _walk(data, cell=0.25, radius=0.25, bounds=(-30.0, 30.0, -20.0, 135.0)):
    """Flood fill from the spawn over the collider footprints, with the prop spots blocked as well (their props
    will stand there); returns a function telling whether a point was reached."""
    x0, x1, z0, z1 = bounds
    nx, nz = int((x1 - x0) / cell), int((z1 - z0) / cell)
    blocked = bytearray(nx * nz)

    def block(lo_x, hi_x, lo_z, hi_z, inside=lambda x, z: True):
        for i in range(max(0, int((lo_x - radius - x0) / cell)), min(nx - 1, int((hi_x + radius - x0) / cell)) + 1):
            for j in range(max(0, int((lo_z - radius - z0) / cell)), min(nz - 1, int((hi_z + radius - z0) / cell)) + 1):
                if inside(x0 + (i + 0.5) * cell, z0 + (j + 0.5) * cell):
                    blocked[i * nz + j] = 1

    for c in data["colliders"]:
        if not c["id"].startswith(WALKABLE):
            (cx, _, cz), (sx, _, sz) = c["center"], c["size"]
            block(cx - sx / 2, cx + sx / 2, cz - sz / 2, cz + sz / 2)
    for s in data["precinct"]["spots"]:
        (sx, _, sz), r = s["center"], s["radius"]
        block(sx - r, sx + r, sz - r, sz + r, lambda x, z: math.hypot(x - sx, z - sz) <= r + radius)
    seen = bytearray(nx * nz)
    start = (int(-x0 / cell), int(-z0 / cell))
    seen[start[0] * nz + start[1]] = 1
    queue = deque([start])
    while queue:
        i, j = queue.popleft()
        for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if 0 <= a < nx and 0 <= b < nz and not seen[a * nz + b] and not blocked[a * nz + b]:
                seen[a * nz + b] = 1
                queue.append((a, b))
    return lambda x, z: bool(seen[int((x - x0) / cell) * nz + int((z - z0) / cell)])


def test_visitors_reach_the_hondo_the_pagoda_and_every_stall(data, stalls):
    reached = _walk(data)
    assert reached(0.0, 125.2)                                  # the foot of the Hondo steps
    for x, z in ((-17.5, 108.0), (-10.25, 115.0), (-17.5, 122.0), (-24.25, 115.0)):
        assert reached(x, z), (x, z)                            # all four sides of the pagoda's platform
    for a, m in stalls:
        b = math.radians(m["facing"])
        x = (m["max"][0] if math.sin(b) > 0 else m["min"][0]) + 0.8 * math.sin(b)
        assert reached(x, (m["min"][2] + m["max"][2]) / 2), a.name   # a customer in front of the stall


def _face_boxes(parts):
    for p in parts:
        for f in p.faces:
            pts = [p.vertices[i] for i in f]
            yield p.name, [min(v[k] for v in pts) for k in range(3)], [max(v[k] for v in pts) for k in range(3)]


def _rests_on_a_face(parts, axis, level, sign, spans):
    # Every sample point of the mount's plane lies on a face at `level` along `axis` whose normal points `sign`.
    faces = []
    for p in parts:
        for f in p.faces:
            pts = [p.vertices[i] for i in f]
            lo, hi = [min(v[k] for v in pts) for k in range(3)], [max(v[k] for v in pts) for k in range(3)]
            if g.face_normal(pts)[axis] * sign > 0.99 and abs(lo[axis] - level) < 1e-6 and abs(hi[axis] - level) < 1e-6:
                faces.append((lo, hi))
    ka, kb = [k for k in range(3) if k != axis]
    return all(any(lo[ka] - 1e-6 <= a <= hi[ka] + 1e-6 and lo[kb] - 1e-6 <= b <= hi[kb] + 1e-6 for lo, hi in faces)
               for a in spans[0] for b in spans[1])


def _samples(c, size):
    return [c + size * (i / 4 - 0.5) for i in range(5)]


def test_every_mount_lies_in_its_stall_with_room_above(stalls):
    # B4 sets the Meshy props on these mounts: each lies inside the stall's footprint, rests on a face that
    # covers it (a top mount on an upward face at its height, a wall mount on a face looking to the front),
    # and no face of the stall reaches into the 0.5 m above a top mount or in front of a wall mount.
    for a, m in stalls:
        assert a.meta["mounts"] and a.meta["sign"]["size"][0] > 1.0, a.name
        for mt in a.meta["mounts"]:
            assert mt["facing"] in (90.0, 270.0)                # rows run along Z: "along" is Z, "across" is X
            (x, y, z), (along, across) = mt["center"], mt["size"]
            if mt["surface"] == "top":
                # a prop on the bare site ground has no face of the stall under it; anything else rests on an upward face
                assert abs(y - m["min"][1]) < 1e-6 or \
                    _rests_on_a_face(a.parts, 1, y, 1, (_samples(x, across), _samples(z, along))), (a.name, mt["id"])
                lo, hi = [x - across / 2, y + 0.005, z - along / 2], [x + across / 2, y + 0.5, z + along / 2]
            else:
                out = math.sin(math.radians(mt["facing"]))      # the wall's face looks to the front
                assert _rests_on_a_face(a.parts, 0, x, out, (_samples(y, across), _samples(z, along))), \
                    (a.name, mt["id"])
                lo = [min(x, x + 0.3 * out), y - across / 2, z - along / 2]
                hi = [max(x, x + 0.3 * out), y + across / 2, z + along / 2]
                lo[0], hi[0] = lo[0] + 0.005, hi[0] - 0.005
            assert all(m["min"][k] - 1e-6 <= lo[k] and hi[k] <= m["max"][k] + 1e-6 for k in (0, 2)), (a.name, mt["id"])
            for name, flo, fhi in _face_boxes(a.parts):
                assert not all(flo[k] < hi[k] - 1e-6 and lo[k] < fhi[k] - 1e-6 for k in range(3)), \
                    (a.name, mt["id"], name)
