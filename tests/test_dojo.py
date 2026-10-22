"""Sector ``dojo`` (r13 決めたこと 9, Task 7): Oka Dojo stands in its lot on the ground, its wall closed but for the gate in
the middle of the south wall, the gate and its plaque facing the street to the south, its garden pieces apart, clear of
the mosque and the precinct's outer buildings, and within its triangle budget."""
import math
from functools import cache

from modeling.asakusa01 import geometry as g
from modeling.asakusa01 import cards, layout
from modeling.asakusa01.dojo import WALL_THICK
from modeling.asakusa01.sectors import resource_report, sector_assemblies
from tests.test_wa import _paired_edges

CARD_MATERIALS = ("dojo_plaque", "dojo_banner")


@cache
def _data():
    data = layout.build_layout()
    return data, sector_assemblies(data, "dojo")


def _dojo():
    return _data()[0]["dojo"]


def _parts(*assemblies):
    return [p for a in _data()[1] if not assemblies or a.name in assemblies for p in a.parts]


def _part(name):
    return next(p for p in _parts() if p.name == name)


def _bounds(*assemblies):
    return g.bounds(_parts(*assemblies))


def _inside(pt, poly):
    x, z = pt
    hit = False
    for (x0, z0), (x1, z1) in zip(poly, poly[1:] + poly[:1]):
        if (z0 > z) != (z1 > z) and x < x0 + (z - z0) * (x1 - x0) / (z1 - z0):
            hit = not hit
    return hit


def _distance(pt, poly):
    """Distance in plan from a point to a polygon's outline (0 inside it)."""
    if _inside(pt, poly):
        return 0.0
    best = math.inf
    for (x0, z0), (x1, z1) in zip(poly, poly[1:] + poly[:1]):
        dx, dz = x1 - x0, z1 - z0
        t = max(0.0, min(1.0, ((pt[0] - x0) * dx + (pt[1] - z0) * dz) / (dx * dx + dz * dz)))
        best = min(best, math.hypot(pt[0] - x0 - t * dx, pt[1] - z0 - t * dz))
    return best


def _rect_distance(pt, lo, hi):
    return math.hypot(max(lo[0] - pt[0], 0.0, pt[0] - hi[0]), max(lo[2] - pt[1], 0.0, pt[1] - hi[2]))


def _plan_apart(a, b, margin=0.0):
    (alo, ahi), (blo, bhi) = a, b
    return any(ahi[k] + margin <= blo[k] or bhi[k] + margin <= alo[k] for k in (0, 2))


def _ray_hits(origin, target, parts):
    """Does the segment from ``origin`` to ``target`` cross a triangle of ``parts`` (Moller-Trumbore)?"""
    d = g.sub(target, origin)
    for p in parts:
        for f in p.faces:
            a = p.vertices[f[0]]
            for k in range(1, len(f) - 1):
                b, c = p.vertices[f[k]], p.vertices[f[k + 1]]
                e1, e2 = g.sub(b, a), g.sub(c, a)
                h = g.cross(d, e2)
                det = g.dot(e1, h)
                if abs(det) < 1e-12:
                    continue
                s = g.sub(origin, a)
                u = g.dot(s, h) / det
                q = g.cross(s, e1)
                v = g.dot(d, q) / det
                t = g.dot(e2, q) / det
                if u >= 0.0 and v >= 0.0 and u + v <= 1.0 and 1e-6 < t < 1.0 - 1e-6:
                    return True
    return False


def test_compound_stands_in_its_lot_on_the_ground():
    d = _dojo()
    (x0, x1), (z0, z1) = d["lot"]["x"], d["lot"]["z"]
    lowest = layout.ring_height(math.hypot(x1, z0))          # the lot's corner nearest the origin: the ring rises outwards
    highest = layout.ring_height(math.hypot(x0, z1))
    for a in _data()[1]:
        lo, hi = g.bounds(a.parts)
        assert x0 <= lo[0] and hi[0] <= x1 and z0 <= lo[2] and hi[2] <= z1, a.name
        assert lowest - 0.5 <= lo[1] <= d["court_y"] + 1e-6, a.name      # stands on the ground, nothing sunk deep
    court = _part("court")
    lo, hi = g.bounds([court])
    assert lo[1] < lowest and hi[1] >= highest + 0.05               # no ground pokes through the gravel
    for p in _parts("dojo-walls"):
        if p.name.startswith("footing"):
            lo, hi = g.bounds([p])
            nearest = math.hypot(max(lo[0], min(0.0, hi[0])), max(lo[2], min(0.0, hi[2])))
            assert lo[1] < layout.ring_height(nearest) - 0.05, p.name     # no gap under the wall


def test_wall_closes_the_lot_but_for_the_gate_in_the_middle_of_the_south_wall():
    d = _dojo()
    (xw, xe), (zs, zn) = d["wall"]["x"], d["wall"]["z"]
    boxes = [g.bounds([p]) for p in _parts("dojo-walls", "dojo-gate")]
    y = d["court_y"] + 1.6

    def solid(x, z):
        return any(lo[0] <= x <= hi[0] and lo[1] <= y <= hi[1] and lo[2] <= z <= hi[2] for lo, hi in boxes)

    step = 0.25
    xs = [xw + step * k for k in range(round((xe - xw) / step) + 1)]
    zs_ = [zs + step * k for k in range(round((zn - zs) / step) + 1)]
    ring = [(x, zs) for x in xs] + [(x, zn) for x in xs] + [(xw, z) for z in zs_] + [(xe, z) for z in zs_]
    gaps = sorted(p for p in ring if not solid(*p))
    assert gaps and all(abs(z - zs) < 1e-9 for _, z in gaps)                       # only in the south wall
    opening = [x for x, _ in gaps]
    assert all(abs(b - a - step) < 1e-6 for a, b in zip(opening, opening[1:]))      # one opening
    assert opening[0] < d["gate"]["x"] < opening[-1] and 3.0 <= opening[-1] - opening[0] <= 6.0
    assert abs(d["gate"]["z"] - zs) < 1e-9
    for x in (d["gate"]["x"] + dx for dx in (-1.8, -0.9, 0.0, 0.9, 1.8)):           # the passage is clear to walk through
        for z in (zs - 1.5 + 0.5 * k for k in range(9)):
            for h in (0.3, 1.0, 2.0, 3.2):
                assert not any(lo[0] <= x <= hi[0] and lo[1] <= d["court_y"] + h <= hi[1] and lo[2] <= z <= hi[2]
                               for lo, hi in (g.bounds([p]) for p in _parts())), (x, z, h)


def _card_axes(m):
    """The card's normal and the UV gradients in the world: where U and V grow."""
    n = g.face_normal([m.vertices[i] for i in m.faces[0]])
    pts = dict(zip(m.uv, m.vertices))
    (u0, v0), (u1, v1) = min(m.uv), max(m.uv)
    du = g.sub(pts[(u1, v0)], pts[(u0, v0)])
    dv = g.sub(pts[(u0, v1)], pts[(u0, v0)])
    return n, du, dv


def test_gate_and_its_plaque_face_the_street_and_read_from_it():
    d = _dojo()
    plaque = _part("gate-plaque")
    n, du, dv = _card_axes(plaque)
    assert n[2] < -0.99                                              # faces south (+Z is north)
    assert du[0] > 1.0 and dv[1] > 0.3                               # left to right for a viewer facing north, upright
    lo, hi = g.bounds([plaque])
    centre = tuple((lo[k] + hi[k]) / 2 for k in range(3))
    assert abs(centre[0] - d["gate"]["x"]) < 0.05 and centre[2] < d["gate"]["z"]
    others = [p for p in _parts() if not p.name.startswith("gate-plaque")]
    for back in (5.0, 12.0):                                         # from the street in front of the gate
        eye = (d["gate"]["x"], d["court_y"] + layout.EYE, d["lot"]["z"][0] - back)
        for dx in (-1.4, 0.0, 1.4):
            for dy in (-0.3, 0.0, 0.3):
                assert not _ray_hits(eye, (centre[0] + dx, centre[1] + dy, centre[2] - 0.01), others), (back, dx, dy)


def test_every_crest_card_reads_upright_and_unmirrored_from_its_front():
    cards = [p for p in _parts() if p.material in CARD_MATERIALS]
    assert len(cards) >= 1 + 2 * 4 + 2 * 3                           # plaque, both faces of the banners and the noren
    for m in cards:
        n, du, dv = _card_axes(m)
        right = (-n[2], 0.0, n[0])                                   # a viewer facing the card has its right here
        assert abs(n[1]) < 1e-6, m.name
        assert g.dot(du, right) > 0.0 and abs(g.dot(du, (0.0, 1.0, 0.0))) < 1e-6, m.name
        assert dv[1] > 0.0 and abs(g.dot(dv, right)) < 1e-6, m.name


def test_compound_keeps_clear_of_the_mosque_and_the_precinct():
    data, _ = _data()
    mosque = next(a for a in sector_assemblies(data, "backdrop") if a.name == "backdrop-mosque")
    mosque_boxes = [g.bounds([p]) for p in mosque.parts]
    keep = [m for m in data["masses"] if m["id"] in ("outer-w09", "outer-w10", "wall-w")]
    assert len(keep) == 3
    for p in _parts():
        for x, _, z in p.vertices:
            assert all(_rect_distance((x, z), lo, hi) >= 12.0 for lo, hi in mosque_boxes), p.name   # Spec 13.3: 12 m
            assert all(_rect_distance((x, z), m["min"], m["max"]) >= 1.0 for m in keep), p.name


def test_no_far_box_stands_in_the_lot():
    d = _dojo()
    (x0, x1), (z0, z1) = d["lot"]["x"], d["lot"]["z"]
    boxes = [b for item in _data()[0]["backdrop"] for b in item.get("boxes", [])]
    assert [b["id"] for b in boxes
            if b["min"][0] < x1 and x0 < b["max"][0] and b["min"][2] < z1 and z0 < b["max"][2]] == []


def test_far_boxes_reaching_into_the_lot_are_cut_back_to_its_edge(monkeypatch):
    # Ruling 8: like the park's edges (Ruling 3), a far box across the lot's edge is cut back to the edge on its centre's
    # side (inside its old footprint) or left out; a box off the lot is the box generated without the clearing.
    data = _data()[0]
    monkeypatch.setattr(layout, "_clear_dojo_lot", lambda boxes: boxes)
    raw = layout.build_layout()
    (x0, x1), (z0, z1) = layout.DOJO_LOT
    kept = {b["id"]: b for item in data["backdrop"] for b in item.get("boxes", [])}
    trimmed = 0
    for b in (b for item in raw["backdrop"] for b in item.get("boxes", [])):
        if not (b["min"][0] < x1 and x0 < b["max"][0] and b["min"][2] < z1 and z0 < b["max"][2]):
            assert kept.get(b["id"]) == b, b["id"]
        elif b["id"] in kept:
            k = kept[b["id"]]
            assert all(b["min"][i] <= k["min"][i] and k["max"][i] <= b["max"][i] for i in (0, 2)), b["id"]
            assert any(abs(v - edge) < 1e-9 for v, edge in ((k["max"][0], x0), (k["min"][0], x1), (k["max"][2], z0),
                                                            (k["min"][2], z1))), b["id"]
            trimmed += 1
    assert trimmed >= 1


def test_dojo_occluders_stand_inside_the_wall_and_the_hall():
    # Ruling 8: the wall's and the hall's occluders are backed by those objects and under-approximate them: the ground
    # at their foot, the coping or the roof over every corner of their top.
    data, assemblies = _data()
    occluders = {o["id"]: o for o in data["dojo"]["occluders"]}
    assert {o["id"] for o in data["occluders"]} >= set(occluders)
    owners = {oid: a for a in assemblies for oid in a.meta.get("occludes", ())}
    assert set(owners) == set(occluders)
    for oid, o in occluders.items():
        (lx, ly, lz), (hx, hy, hz) = o["min"], o["max"]
        assert ly < layout.ring_height(math.hypot(min(abs(lx), abs(hx)), min(abs(lz), abs(hz)))), oid
        for x in (lx + 0.05, (lx + hx) / 2, hx - 0.05):
            for z in (lz + 0.05, (lz + hz) / 2, hz - 0.05):
                assert _ray_hits((x, hy + 30.0, z), (x, hy, z), owners[oid].parts), (oid, x, z)


def test_garden_keeps_its_pieces_apart():
    d = _dojo()
    rim = [tuple(p) for p in d["pond"]["rim"]]
    hall, annex = _bounds("dojo-hall"), _bounds("dojo-annex")
    gate = _bounds("dojo-gate")
    pond = g.bounds([_part("pond-rim")])
    assert all(_plan_apart(pond, b, 1.0) for b in (hall, annex, gate))
    path = g.bounds([p for p in _parts("dojo-garden") if p.name.startswith("path-")])
    assert all(_distance(((path[0][0]), z), rim) >= 2.0 for z in (path[0][2] + k for k in range(int(path[1][2] - path[0][2]))))
    for t in d["trees"]:
        canopy = g.bounds([_part(t["id"])])
        assert all(_plan_apart(canopy, b, 0.3) for b in (hall, annex, gate, path)), t["id"]
        assert _distance((t["x"], t["z"]), rim) >= cards.extent(t["kind"], t["size"])[0] / 2, t["id"]
    for i, (x, z) in enumerate(d["lanterns"]):
        lo, hi = _bounds_named(f"lantern-{i}-")
        assert _distance((x, z), rim) >= (hi[0] - lo[0]) / 2 + 0.3, i
        assert all(_plan_apart((lo, hi), b) for b in (hall, annex, gate, path)), i
    bx, (bz0, bz1) = d["bridge"]["x"], d["bridge"]["z"]
    assert not _inside((bx, bz0), rim) and not _inside((bx, bz1), rim)          # it lands beyond the rim on both sides
    assert _inside((bx, (bz0 + bz1) / 2), [tuple(p) for p in d["pond"]["shore"]])   # and crosses the water
    deck = g.bounds([_part("bridge-deck")])
    assert deck[1][1] >= d["court_y"] + 1.0                           # an arched (taiko) bridge


def _bounds_named(prefix):
    return g.bounds([p for p in _parts() if p.name.startswith(prefix)])


def test_solid_parts_are_closed_and_outward():
    for a in _data()[1]:
        sheets = set(a.meta.get("sheets", ()))
        for p in a.parts:
            if p.name in sheets:
                continue
            assert g.signed_volume(p) > 0, p.name
            assert _paired_edges(p), p.name


def test_sheets_are_the_water_and_the_cards():
    for a in _data()[1]:
        for name in a.meta.get("sheets", ()):
            p = next(q for q in a.parts if q.name == name)
            assert p.material in (*CARD_MATERIALS, "pond", "park_a"), name


def test_trees_are_crossed_cherry_and_pine_cards_inside_the_wall():
    # 決めたこと 12, Ruling 15: about 14 garden trees, crossed image cards (two upright quads at right angles) of cherries
    # 8-11 m and black pines 7-10 m (the picture's height), standing on the courtyard (their foot a little under its
    # top), every quad inside the wall's inner face, every trunk off the garden's pieces (path, pond rim, bridge,
    # stepping stones, lanterns, rocks).
    d = _dojo()
    (xw, xe), (zs, zn) = d["wall"]["x"], d["wall"]["z"]
    inner = max(WALL_THICK) / 2 + 0.3
    ranges = {"sakura": layout.DOJO_SAKURA_H, "black-pine": layout.DOJO_PINE_H}
    trees = _parts("dojo-trees")
    assert len(trees) == len(d["trees"]) and 12 <= len(trees) <= 16 and {t["kind"] for t in d["trees"]} == set(ranges)
    pieces = [g.bounds([p]) for p in _parts("dojo-garden") if p.name != "court"]
    for t in d["trees"]:
        trunk = ((t["x"] - 0.5, 0.0, t["z"] - 0.5), (t["x"] + 0.5, 0.0, t["z"] + 0.5))
        assert all(_plan_apart(trunk, b) for b in pieces), t["id"]
    for t in d["trees"]:
        m = _part(t["id"])
        normals = [g.face_normal([m.vertices[i] for i in f]) for f in m.faces]
        assert len(normals) == 2 and all(abs(n[1]) < 1e-9 for n in normals) and abs(g.dot(*normals)) < 1e-9
        _, cy0, _, cy1 = cards.content(t["kind"])
        lo, hi = ranges[t["kind"]]
        for f in m.faces:
            ys = [m.vertices[i][1] for i in f]
            y0, y1 = min(ys), max(ys)
            assert lo - 1e-6 <= (cy1 - cy0) * (y1 - y0) <= hi + 1e-6, t["id"]
            assert d["court_y"] - 0.5 <= y0 + cy0 * (y1 - y0) < d["court_y"], t["id"]       # the picture's foot
            for i in f:
                x, _, z = m.vertices[i]
                assert xw + inner <= x <= xe - inner and zs + inner <= z <= zn - inner, (t["id"], x, z)


def test_triangles_stay_in_the_budget():
    report = resource_report(_data()[1], "dojo")
    print("dojo triangles", report["triangles"], report["triangles_per_object"])
    assert report["triangles"] <= 15_000
