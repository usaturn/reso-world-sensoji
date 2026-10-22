"""Sector ``southbank`` (r13 決めたこと 8): the bar Yarol stands in its lot on the ground, turned to yaw 35 (Ruling 7),
south of the bank's mud and clear of the forest.
決めたこと 13 (Task 11): the low slum across the river, image cards in three districts, and no tower there any more."""
import math
from functools import cache

from modeling.asakusa01 import cards, forest, layout
from modeling.asakusa01 import geometry as g
from modeling.asakusa01.sectors import resource_report, sector_assemblies


@cache
def _data():
    data = layout.build_layout()
    return data, sector_assemblies(data, "southbank")


def _parts():
    return {p.name: p for p in _data()[1][0].parts}


def test_one_assembly_one_mesh():
    # Yarol, then one object (one mesh) per slum district (決めたこと 13).
    assert [a.name for a in _data()[1]] == ["southbank-yarol", *(f"southbank-slum-{d}" for d in layout.SLUM_DISTRICTS)]


def test_building_in_its_lot_on_the_ground():
    y = _data()[0]["yarol"]
    (lx0, lx1), (lz0, lz1) = y["lot"]["x"], y["lot"]["z"]
    (fx0, fx1), (fz0, fz1) = layout.YAROL_LOT
    assert fx0 <= lx0 and lx1 <= fx1 and fz0 <= lz0 and lz1 <= fz1          # the lot stays in the forest-free zone
    (bx0, bx1), (bz0, bz1), height = layout.YAROL_BUILDING
    ground = layout.ring_height(math.hypot((bx0 + bx1) / 2, (bz0 + bz1) / 2)) + layout.FOREST_GROUND_LIFT
    assert abs(y["ground"] - ground) < 1e-3
    lo, hi = g.bounds([_parts()["yarol-body"]])
    assert abs(lo[1] - y["ground"]) < 1e-6 and abs(hi[1] - lo[1] - height) < 1e-6
    for p in _data()[1][0].parts:                       # the whole bar, cards and pipes included
        for x, vy, z in p.vertices:
            assert lx0 <= x <= lx1 and lz0 <= z <= lz1 and vy >= y["ground"] - 1e-6, p.name


def test_nothing_of_the_bar_sinks_into_the_bank_mud():
    # Final review M-11: turned to yaw 35, the bar's north-west corner and the storefront's west end once reached 0.3-0.4 m
    # into the mud band (``forest.Bank``, Z -170..-150) that rises over the forest floor; no vertex is under the mud now.
    bank = forest.Bank(layout.stream("forest-bank"))           # the forest sector's own draws: the same surface
    (mx0, mx1), (mz0, mz1) = layout.FOREST_X, layout.FOREST_BANK_Z
    for p in _data()[1][0].parts:
        for x, vy, z in p.vertices:
            if mx0 <= x <= mx1 and mz0 <= z <= mz1:
                assert vy >= bank.top(x, z), p.name


def test_the_roof_neon_stands_clear_over_the_roof_edge():
    # Final review M-12: the neon's lower edge is at least 0.5 m over the roof edge's top, so the two never read as one.
    parts = _parts()
    edge = max(g.bounds([parts[f"yarol-edge-{k}"]])[1][1] for k in "nswe")
    assert g.bounds([parts["yarol-neon"]])[0][1] >= edge + 0.5 - 1e-6


def _normal(m):
    return g.face_normal([m.vertices[i] for i in m.faces[0]])


def test_cards_face_yaw_35_and_show_their_front_to_the_viewers():
    data = _data()[0]
    y = data["yarol"]
    west = data["cameras"]["lookout-w"]["position"]
    for name in ("yarol-storefront", "yarol-neon"):
        m = _parts()[name]
        n = _normal(m)
        assert abs(math.degrees(math.atan2(n[0], n[2])) - layout.YAROL_YAW) < 5.0 and abs(n[1]) < 1e-6, name
        mid = [sum(v[i] for v in m.vertices) / 4 for i in range(3)]
        for eye in ((layout.SITE_CENTRE[0], mid[1], layout.SITE_CENTRE[1]), (west[0], mid[1], west[2])):
            assert n[0] * (eye[0] - mid[0]) + n[2] * (eye[2] - mid[2]) > 0.0, (name, eye)
    f = _parts()["yarol-storefront"]
    lo, hi = g.bounds([f])
    _, tall, bottom, _ = layout.YAROL_FACADE
    assert abs((hi[1] - lo[1]) - tall) < 1e-3
    assert abs(lo[1] - y["ground"] - bottom) < 1e-6
    wall = _parts()["yarol-body"]
    assert hi[1] <= g.bounds([wall])[1][1]                                    # the card sits on the wall
    assert g.bounds([_parts()["yarol-neon"]])[0][1] >= g.bounds([wall])[1][1]  # the neon is over the roof, off the card


def test_uvs_upright_and_not_mirrored():
    # seen from the front the image's left edge (U 0) is on the viewer's left: along (cos yaw, -sin yaw) = viewer's right is -that
    right = (-math.cos(math.radians(layout.YAROL_YAW)), math.sin(math.radians(layout.YAROL_YAW)))
    for name in ("yarol-storefront", "yarol-neon"):
        m = _parts()[name]
        pts = {uv: v for uv, v in zip(m.uv, m.vertices)}
        for v in (0.0, 1.0):
            du = (pts[(1.0, v)][0] - pts[(0.0, v)][0]) * right[0] + (pts[(1.0, v)][2] - pts[(0.0, v)][2]) * right[1]
            assert du > 1.0, name
        assert pts[(0.0, 1.0)][1] > pts[(0.0, 0.0)][1], name


def test_no_forest_card_crosses_the_building():
    data, _ = _data()
    (x0, x1), (z0, z1) = data["yarol"]["lot"]["x"], data["yarol"]["lot"]["z"]
    for c in data["forest"]["cards"]:
        half = c["width"] / 2
        ax, az = c["x"] - half * math.cos(math.radians(c["yaw"])), c["z"] + half * math.sin(math.radians(c["yaw"]))
        bx, bz = c["x"] + half * math.cos(math.radians(c["yaw"])), c["z"] - half * math.sin(math.radians(c["yaw"]))
        for t in (i / 100 for i in range(101)):
            x, z = ax + t * (bx - ax), az + t * (bz - az)
            assert not (x0 <= x <= x1 and z0 <= z <= z1), c["id"]


def test_triangles_stay_small():
    report = resource_report(_data()[1][:1], "southbank")
    assert report["triangles"] <= 2000
    print("southbank triangles", report["triangles"])


# --------------------------------------------------------------------------- 決めたこと 13: the slum across the river


def _slum_cards():
    return _data()[0]["slum"]["cards"]


def _in(rect, x, z, pad=0.0):
    (x0, x1), (z0, z1) = rect
    return x0 - pad <= x <= x1 + pad and z0 - pad <= z <= z1 + pad


def _along(c, steps=40):
    """Points along a card's quad in plan, end to end (``cards.ends``)."""
    (ax, az), (bx, bz) = cards.ends(c["kind"], c["x"], c["z"], c["size"], c["yaw"], c["mirror"])
    return [(ax + (bx - ax) * k / steps, az + (bz - az) * k / steps) for k in range(steps + 1)]


def test_no_tower_stands_across_the_river():
    # 決めたこと 13, 14: south of the river only the low slum; the river's ends are image cards (sector ``riverside``).
    for item in _data()[0]["backdrop"]:
        for b in item.get("boxes", []):
            assert b["max"][2] >= layout.RIVER_Z[0], b["id"]


def test_slum_cards_stand_in_their_districts_clear_of_the_forest_yarol_and_the_road():
    # A card's centre stands in its district (the behind district's also in the strip), its whole quad in that district
    # or (Ruling 16) in the strip between Hiruko and the behind district south of the south road's end; never on the
    # forest, Yarol's lot or the south road.
    data = _data()[0]
    forest = (data["forest"]["footprint"]["x"], data["forest"]["footprint"]["z"])
    road = (data["roadway"]["south_road"]["x"], data["roadway"]["south_road"]["z"])
    for c in _slum_cards():
        own = layout.SLUM_DISTRICTS[c["district"]]
        assert _in(layout.SLUM_ROWS[c["district"]], c["x"], c["z"]), c["id"]     # behind: its rows run on over the strip
        for x, z in _along(c):
            assert _in(own, x, z) or (c["district"] in ("hiruko", "behind") and _in(layout.SLUM_STRIP, x, z)), c["id"]
            assert not _in(forest, x, z) and not _in(layout.YAROL_LOT, x, z), c["id"]
            assert not _in(road, x, z, layout.ROAD_VERGE), c["id"]


def test_slum_cards_have_their_catalogue_heights_face_the_site_and_stand_in_the_ground():
    # Every kind of the user's eight pictures, at its catalogue height, facing SITE_CENTRE, its picture's foot sunk a
    # little into the ground ring along the whole card.
    sx, sz = layout.SITE_CENTRE
    kinds = set()
    for c in _slum_cards():
        kinds.add(c["kind"])
        _, lo, hi = cards.CARDS[c["kind"]].size
        assert lo <= c["size"] <= hi, c["id"]
        m = cards.placed(c, cross=False)
        n = g.face_normal([m.vertices[i] for i in m.faces[0]])
        to = (sx - c["x"], sz - c["z"])
        assert (n[0] * to[0] + n[2] * to[1]) / math.hypot(*to) > math.cos(math.radians(0.5)), c["id"]
        ground = min(layout.ring_height(math.hypot(x, z)) for x, z in _along(c, 4))
        assert ground - 1.0 <= c["bottom"] <= ground - 0.1, c["id"]
        assert min(v[1] for v in m.vertices) < ground, c["id"]
    assert kinds == set(cards.ATLASES["slum-a"])


def test_slum_rows_cross_their_neighbours_and_close_up_with_distance():
    # Neighbours along a row (a stretch of its arc inside the district) cross in plan inside both pictures (no slit
    # between them from anywhere), and the rows close up with distance: the far half of a district has narrower gaps
    # between rows and more overlap between neighbours.
    rows = {}
    for c in _slum_cards():
        rows.setdefault((c["district"], c["row"], c["stretch"]), []).append(c)
    sx, sz = layout.SITE_CENTRE
    for district in layout.SLUM_DISTRICTS:
        radii, reach = [], []
        for (d, _, k), row in sorted(rows.items()):
            if d != district:
                continue
            row.sort(key=lambda c: c["bearing"])
            radius = math.hypot(row[0]["x"] - sx, row[0]["z"] - sz)
            if not radii or radius > radii[-1] + 1e-3:          # a row's later stretches stand on the same arc
                radii.append(radius)
            for a, b in zip(row, row[1:]):
                (pa, qa), (pb, qb) = cards.ends(a["kind"], a["x"], a["z"], a["size"], a["yaw"], a["mirror"]), \
                    cards.ends(b["kind"], b["x"], b["z"], b["size"], b["yaw"], b["mirror"])
                ha, hb = cards.extent(a["kind"], a["size"])[0] / 2, cards.extent(b["kind"], b["size"])[0] / 2
                ua = ((qa[0] - pa[0]) / math.dist(pa, qa), (qa[1] - pa[1]) / math.dist(pa, qa))
                ub = ((qb[0] - pb[0]) / math.dist(pb, qb), (qb[1] - pb[1]) / math.dist(pb, qb))
                den = ua[0] * ub[1] - ua[1] * ub[0]
                assert abs(den) > 1e-9, (a["id"], b["id"])
                dx, dz = b["x"] - a["x"], b["z"] - a["z"]
                ta, tb = (dx * ub[1] - dz * ub[0]) / den, (dx * ua[1] - dz * ua[0]) / den   # the crossing from each centre
                assert abs(ta) < ha and abs(tb) < hb, (a["id"], b["id"])
                reach.append((radius, max(abs(ta) / ha, abs(tb) / hb)))
        assert radii == sorted(radii) and len(radii) > 10, district
        mid = (radii[0] + radii[-1]) / 2
        gaps = [(r0, r1 - r0) for r0, r1 in zip(radii, radii[1:])]
        near = [d for r, d in gaps if r < mid]
        far = [d for r, d in gaps if r >= mid]
        assert sum(far) / len(far) < sum(near) / len(near), district
        assert (sum(s for r, s in reach if r >= mid) / sum(r >= mid for r, _ in reach)
                < sum(s for r, s in reach if r < mid) / sum(r < mid for r, _ in reach)), district


def test_slum_triangle_budget():
    report = resource_report(_data()[1][1:], "southbank")
    print("slum cards", len(_slum_cards()), "triangles", report["triangles"], report["triangles_per_object"])
    assert report["triangles"] <= 20_000
