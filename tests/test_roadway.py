"""Sector ``roadway`` (r11): paint on the carriageway, far roads on the ground ring, tunnel fittings out of the void."""
import math

from modeling.asakusa01 import geometry as g
from modeling.asakusa01 import layout, roadway


def test_markings_lie_on_the_carriageway():
    data = layout.build_layout()
    street = next(a for a in roadway.roadway_assemblies(data) if a.name == "roadway-street")
    marks = [p for p in street.parts if p.material == "road_mark"]
    assert marks
    for p in marks:
        lo, hi = g.bounds([p])
        assert -8.0 <= lo[2] and hi[2] <= -2.0 and 0.11 < lo[1] < 0.13, p.name


def test_far_roads_stand_on_the_ground_ring():
    data = layout.build_layout()
    names = ("roadway-far", "roadway-north", "roadway-south")
    seen = 0
    for a in roadway.roadway_assemblies(data):
        if a.name.startswith(names):
            seen += 1
            for p in a.parts:
                for x, y, z in p.vertices:
                    assert y >= layout.ring_height(math.hypot(x, z)) + 0.05, (a.name, p.name)
    assert seen == 4


def test_tunnel_fittings_keep_out_of_the_carriageway_clearance():
    data = layout.build_layout()
    tunnels = [a for a in roadway.roadway_assemblies(data) if a.name.startswith("roadway-tunnel")]
    assert len(tunnels) == 2
    for a in tunnels:
        for p in a.parts:
            lo, hi = g.bounds([p])
            in_road = lo[2] < -2.0 and hi[2] > -8.0 and lo[1] < 4.2
            assert not in_road, (a.name, p.name)


def test_no_carriageway_over_the_bridge_deck():
    # The deck at X -460..-440, Z -8..-170 is the bridge's (Task 7); the south walk and the south road stop short of it.
    data = layout.build_layout()
    for a in roadway.roadway_assemblies(data):
        if a.name.startswith("roadway-far-w"):
            for p in a.parts:
                for x, y, z in p.vertices:
                    assert not (-460.0 < x < -440.0 and z < -8.0), (p.name, x, z)


def test_the_far_road_has_no_parked_cars():
    data = layout.build_layout()
    assert not any(a.name == "roadway-cars" for a in roadway.roadway_assemblies(data))


def test_crosswalk_stripes_run_along_the_road_on_the_carriageway():
    # Zebra stripes are parallel to the traffic (X): long along X, narrow along Z, spread over the crossing's Z range.
    data = layout.build_layout()
    street = next(a for a in roadway.roadway_assemblies(data) if a.name == "roadway-street")
    cw = data["roadway"]["crosswalk"]
    top = data["roadway"]["street"]["top"]
    stripes = []                     # the paint is one mesh: take its faces one by one
    for p in street.parts:
        if p.material != "road_mark":
            continue
        for f in p.faces:
            xs, ys, zs = zip(*(p.vertices[i] for i in f))
            if cw["z"][0] - 1e-6 <= min(zs) and max(zs) <= cw["z"][1] + 1e-6 and cw["x"][0] - 1e-6 <= min(xs) \
                    and max(xs) <= cw["x"][1] + 1e-6:
                stripes.append(((min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))))
    assert len(stripes) >= 2
    for lo, hi in stripes:
        assert hi[0] - lo[0] > hi[2] - lo[2]
        assert abs(lo[1] - (top + roadway.PAINT)) < 1e-6
    zs = sorted((lo[2], hi[2]) for lo, hi in stripes)
    assert zs[0][0] == cw["z"][0] and abs(zs[-1][1] - cw["z"][1]) < 1e-6
    assert all(b0 >= a1 for (_, a1), (b0, _) in zip(zs, zs[1:]))


def test_plaza_kerb_runs_unbroken_in_front_of_the_gate():
    data = layout.build_layout()
    street = next(a for a in roadway.roadway_assemblies(data) if a.name == "roadway-street")
    z1 = data["roadway"]["street"]["z"][1]
    spans = sorted((lo[0], hi[0]) for lo, hi in (g.bounds([p]) for p in street.parts if p.material == "kerb")
                   if abs(lo[2] - z1) < 1e-6)
    assert spans and spans[0][0] <= -25.0 + 1e-6
    reach = spans[0][1]
    for a, b in spans[1:]:
        assert a <= reach + 1e-6
        reach = max(reach, b)
    assert reach >= 25.0 - 1e-6
