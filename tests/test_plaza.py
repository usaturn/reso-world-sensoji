"""Kawato Rengo's post on the Kaminarimon plaza (sector ``plaza``; stage 5, sub-issue B2)."""
import math

from modeling.asakusa01 import geometry as g
from modeling.asakusa01 import plaza
from modeling.asakusa01.layout import KERB_CAR, PROMENADE_Z, STEPS_X, STREET_EDGE_Z, build_layout
from modeling.asakusa01.sectors import sector_assemblies
from tests.test_sectors import _area
from tests.test_wa import _paired_edges

HEADROOM = 1.9      # above the ground: a visitor walks under anything this high
REACH = 0.07        # boards, posts and frames stand a few centimetres proud of the collider's walls


def _post(data):
    return next(m for m in data["masses"] if m["id"] == plaza.POST_ID)


def _overlap(lo, hi, lo2, hi2, axes=(0, 2), tol=0.0):
    return all(lo[k] < hi2[k] - tol and lo2[k] < hi[k] - tol for k in axes)


def _parts(data):
    return [(a, p) for a in sector_assemblies(data, "plaza") for p in a.parts]


def test_plaza_shapes_are_closed_and_outward():
    for a, p in _parts(build_layout()):
        assert g.signed_volume(p) > 0, (a.name, p.name)
        assert _paired_edges(p), (a.name, p.name)
        assert min(_area(p, f) for f in p.faces) > 1e-9, (a.name, p.name)


def test_the_way_from_the_levee_steps_to_the_gate_stays_open():
    # Issue B2: the levee steps (as wide as STEPS_X), the way up to the Kaminarimon and the spawn (origin, 4 m,
    # inside that strip) are never blocked by the post, its eaves or its fittings.
    data = build_layout()
    gate = next(m for m in data["masses"] if m["id"] == "gate-kaminarimon")
    way = ((STEPS_X[0], 0.0, PROMENADE_Z[1]), (STEPS_X[1], 0.0, gate["min"][2]))
    for a, p in _parts(data):
        assert not _overlap(*g.bounds([p]), *way), (a.name, p.name)


def test_the_post_keeps_clear_of_the_buildings_around_it_and_under_its_height():
    data = build_layout()
    post = _post(data)
    others = [m for m in data["masses"] if m["id"] != plaza.POST_ID]
    for a, p in _parts(data):
        lo, hi = g.bounds([p])
        assert hi[1] <= post["max"][1] + 0.05, (a.name, p.name)
        for m in others:
            assert not _overlap(lo, hi, m["min"], m["max"], (0, 1, 2), 0.02), (a.name, p.name, m["id"])
    # The neighbours carry fittings (air-conditioners, signs) proud of their mass boxes, so compare with their
    # built parts too. riverside (the plinth sits in the ground slab by design) and backdrop (far parts with
    # huge bounds) are left out.
    neighbours = [(a, q) for s in ("nakamise", "gate") for a in sector_assemblies(data, s) for q in a.parts]
    assert neighbours
    for a, p in _parts(data):
        lo, hi = g.bounds([p])
        for b, q in neighbours:
            assert not _overlap(lo, hi, *g.bounds([q]), (0, 1, 2), 0.02), (a.name, p.name, b.name, q.name)


def test_nothing_juts_out_of_the_collider_below_head_height():
    # The collider is the post's footprint; whatever stands further out (pent roof, lanterns, camera, eaves,
    # the air-conditioner) hangs above head height, so nobody walks into a part they could not touch.
    data = build_layout()
    col = next(c for c in data["colliders"] if c["id"] == f"col-{plaza.POST_ID}")
    lo_c = [col["center"][k] - col["size"][k] / 2 for k in range(3)]
    hi_c = [col["center"][k] + col["size"][k] / 2 for k in range(3)]
    ground = _post(data)["min"][1]
    for a, p in _parts(data):
        lo, hi = g.bounds([p])
        out = any(lo[k] < lo_c[k] - REACH or hi[k] > hi_c[k] + REACH for k in (0, 2))
        assert not out or lo[1] >= ground + HEADROOM, (a.name, p.name)


def test_the_kerb_in_front_of_the_post_stays_free_for_the_car():
    # Stage 5 (B4): the black car itself has a collider, which stands inside the kerb; nothing else may.
    data = build_layout()
    post = _post(data)
    car = next(c for c in data["colliders"] if c["id"] == f"col-{KERB_CAR}")
    walkable = {"col-site-ground", "col-promenade", car["id"]}
    assert data["parking"]
    for spot in data["parking"]:
        lo, hi = spot["min"], spot["max"]
        assert all(lo[k] - 1e-6 <= car["center"][k] - car["size"][k] / 2 and
                   car["center"][k] + car["size"][k] / 2 <= hi[k] + 1e-6 for k in (0, 2))
        # On the street in front of the post: off the levee steps, with room to walk between car and post.
        assert lo[2] >= STREET_EDGE_Z and hi[2] <= post["min"][2] - 2.0
        assert post["min"][0] <= lo[0] and hi[0] <= post["max"][0]
        for c in data["colliders"]:
            if c["id"] not in walkable:
                clo = [c["center"][k] - c["size"][k] / 2 for k in range(3)]
                chi = [c["center"][k] + c["size"][k] / 2 for k in range(3)]
                assert not _overlap(clo, chi, lo, hi, (0, 1, 2)), c["id"]
        for a, p in _parts(data):
            assert not _overlap(*g.bounds([p]), lo, hi, (0, 1, 2)), (a.name, p.name)


def test_lantern_crests_lie_on_the_paper_facing_the_street_and_the_plaza():
    data = build_layout()
    lanterns = [a for a in sector_assemblies(data, "plaza") if a.kind == "lantern"]
    assert len(lanterns) == 2
    for a in lanterns:
        parts = {p.name: p for p in a.parts}
        paper, mark = parts["lantern-paper"], parts["crest"]
        lo, hi = g.bounds([paper])
        x, z = (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2
        rings = sorted({round(v[1], 6): math.hypot(v[0] - x, v[2] - z) for v in paper.vertices}.items())

        def paper_radius(y):
            # The barrel's widest point at height y: between two rings its sides run straight.
            for (y0, r0), (y1, r1) in zip(rings, rings[1:]):
                if y0 <= y <= y1:
                    return r0 + (r1 - r0) * (y - y0) / (y1 - y0)
            raise AssertionError(f"{a.name}: crest point at y {y} is off the paper")

        for v in mark.vertices:
            d, r = math.hypot(v[0] - x, v[2] - z), paper_radius(v[1])
            assert r <= d <= r + 0.015, (a.name, v)                 # outside the paper, never floating off it
        mx = sum(v[0] for v in mark.vertices) / len(mark.vertices)
        mz = sum(v[2] for v in mark.vertices) / len(mark.vertices)
        facing = math.degrees(math.atan2(mx - x, mz - z)) % 360.0
        assert abs(facing - plaza.LANTERN_FACING) < 2.0, (a.name, facing)
        assert 90.0 < facing < 180.0, (a.name, facing)              # between the plaza (east) and the street


def test_flat_crests_sit_on_their_boards():
    data = build_layout()
    assemblies = {a.name: {p.name: p for p in a.parts} for a in sector_assemblies(data, "plaza")}
    crests, house = assemblies[f"{plaza.OWNER}-crest"], assemblies[plaza.OWNER]
    lo, hi = g.bounds([crests["gable-disc"]])                       # the disc faces east, its axis along X
    yc, zc, radius = (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2, (hi[1] - lo[1]) / 2
    for v in crests["gable-crest"].vertices:
        assert hi[0] <= v[0] <= hi[0] + 0.01 and math.hypot(v[1] - yc, v[2] - zc) <= radius, v
    lo, hi = g.bounds([house["board"]])                             # the board faces south (-Z)
    for v in crests["board-crest"].vertices:
        assert lo[2] - 0.01 <= v[2] <= lo[2] and lo[0] <= v[0] <= hi[0] and lo[1] <= v[1] <= hi[1], v


def _dist_to_box(p, lo, hi):
    return math.dist(p, [min(max(p[k], lo[k]), hi[k]) for k in range(3)])


def _depth_in_box(p, lo, hi):
    """How far inside the box the point is (0 when it is outside)."""
    return max(0.0, min(min(p[k] - lo[k], hi[k] - p[k]) for k in range(3)))


def _slanted_box(vertices):
    """The corner and the (unit axis, length) pairs of a box whose vertices are ordered as ``g.box`` makes them
    (0-1 along one edge, 0-3 along the next, 0-4 through the thickness)."""
    o = vertices[0]
    axes = []
    for k in (1, 3, 4):
        d = [vertices[k][i] - o[i] for i in range(3)]
        n = math.sqrt(sum(c * c for c in d))
        axes.append(([c / n for c in d], n))
    return o, axes


def _local(p, box):
    o, axes = box
    return [sum((p[i] - o[i]) * e[i] for i in range(3)) for e, _ in axes]


def test_the_camera_plate_touches_the_corner_post_and_the_pent_struts_meet_the_soffit():
    data = build_layout()
    assemblies = {a.name: {p.name: p for p in a.parts} for a in sector_assemblies(data, "plaza")}
    house, plate = assemblies[plaza.OWNER], assemblies[f"{plaza.OWNER}-camera"]["plate"]
    lo, hi = g.bounds([house["post1"]])
    box = _slanted_box(plate.vertices)
    # Plate corners against the post, and the post's four vertical edges against the (tilted) plate.
    edges = [(x, lo[1] + (hi[1] - lo[1]) * k / 400, z) for x in (lo[0], hi[0]) for z in (lo[2], hi[2])
             for k in range(401)]
    gap = min(_dist_to_box(v, lo, hi) for v in plate.vertices)
    for q in edges:
        t = _local(q, box)
        near = [box[0][i] + sum(min(max(t[k], 0.0), box[1][k][1]) * box[1][k][0][i] for k in range(3))
                for i in range(3)]
        gap = min(gap, math.dist(q, near))
    sunk = max([_depth_in_box(v, lo, hi) for v in plate.vertices]
               + [min(min(t, n - t) for t, (_, n) in zip(_local(q, box), box[1]))
                  for q in edges if all(0.0 <= t <= n for t, (_, n) in zip(_local(q, box), box[1]))] + [0.0])
    assert gap <= 0.005, gap                                    # the plate's back reaches the post
    assert sunk <= 0.03, sunk                                   # without sinking into it

    soffit = house["pent-soffit"]
    zs = sorted({round(v[2], 6) for v in soffit.vertices})
    under = {z: min(v[1] for v in soffit.vertices if round(v[2], 6) == z) for z in zs}

    def underside(z):
        return under[zs[0]] + (under[zs[-1]] - under[zs[0]]) * (z - zs[0]) / (zs[-1] - zs[0])

    sx = [v[0] for v in soffit.vertices]
    struts = [p for p in house.values() if p.name.startswith("pent-strut")]
    assert len(struts) == 2
    for s in struts:
        free = [v for v in s.vertices if v[2] < zs[-1] - 0.3]         # the end away from the wall
        assert min(sx) <= free[0][0] <= max(sx), s.name
        top = max(free, key=lambda v: v[1] - underside(v[2]))
        rise = top[1] - underside(top[2])                           # above the underside, negative when short of it
        assert -0.01 <= rise <= 0.03, (s.name, rise)
