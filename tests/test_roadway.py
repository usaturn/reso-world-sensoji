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


# --------------------------------------------------------------------------- r13a (Spec 13.3 北の道路; 決めたこと 5)


def _avenue(data):
    return next(a for a in roadway.roadway_assemblies(data) if a.name == "roadway-avenue")


def _across(av, x, z):
    """Offset of (x, z) from the avenue's centre line, across it (+ to the north-west side)."""
    return (z - av["z0"] - av["slope"] * x) / math.hypot(1.0, av["slope"])


def test_the_avenue_runs_on_its_centre_line_at_the_far_roads_height():
    # The carriageway (18 m) runs from the north road's east edge to its far end at road_top over the ground ring, its
    # walks AVENUE_KERB higher out to 12 m either side, the dashed centre line painted on the carriageway.
    data = layout.build_layout()
    av = data["roadway"]["avenue"]
    lane = av["half"] - av["walk"]
    parts = {p.material: p for p in _avenue(data).parts}
    xs = set()
    for x, y, z in parts["asphalt"].vertices:
        assert av["x"][0] - 1e-6 <= x <= av["x"][1] + 1e-6 and abs(_across(av, x, z)) <= lane + 1e-6, (x, z)
        assert abs(y - layout.road_top(x, z)) < 1e-9, (x, z)
        xs.add(round(x, 6))
    assert min(xs) == av["x"][0] and max(xs) == av["x"][1]
    assert max(b - a for a, b in zip(sorted(xs), sorted(xs)[1:])) * math.hypot(1.0, av["slope"]) <= roadway.SEG + 1e-6
    walks = 0
    for f in parts["kerb"].faces:
        pts = [parts["kerb"].vertices[i] for i in f]
        if g.face_normal(pts)[1] > 0.99:                # the walks' tops
            walks += 1
            for x, y, z in pts:
                assert lane - 1e-6 <= abs(_across(av, x, z)) <= av["half"] + 1e-6, (x, z)
                assert abs(y - layout.road_top(x, z) - av["kerb"]) < 1e-9, (x, z)
    assert walks
    for x, y, z in parts["road_mark"].vertices:
        assert abs(_across(av, x, z)) < 0.1 and abs(y - layout.road_top(x, z) - roadway.PAINT) < 1e-9
    for p in parts.values():
        for x, y, z in p.vertices:
            assert y >= layout.ring_height(math.hypot(x, z)) - 1e-9, (p.name, x, z)


def test_the_avenue_passes_north_of_the_church_and_the_mosque():
    # Spec 13.3: both landmarks stay south of the avenue. Each of their parts is convex, so with every vertex south of
    # the south walk's edge the whole part is.
    from modeling.asakusa01.sectors import sector_assemblies
    data = layout.build_layout()
    av = data["roadway"]["avenue"]
    landmarks = [a for a in sector_assemblies(data, "backdrop") if a.name in ("backdrop-church", "backdrop-mosque")]
    assert len(landmarks) == 2
    for a in landmarks:
        for p in a.parts:
            assert max(_across(av, x, z) for x, _, z in p.vertices) < -av["half"], (a.name, p.name)
