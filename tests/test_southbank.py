"""Sector ``southbank`` (r13 決めたこと 8): the bar Yarol stands in its lot on the ground, faces north and clears the forest."""
import math
from functools import cache

from modeling.asakusa01 import geometry as g
from modeling.asakusa01 import layout
from modeling.asakusa01.sectors import resource_report, sector_assemblies


@cache
def _data():
    data = layout.build_layout()
    return data, sector_assemblies(data, "southbank")


def _parts():
    return {p.name: p for p in _data()[1][0].parts}


def test_one_assembly_one_mesh():
    assert [a.name for a in _data()[1]] == ["southbank-yarol"]


def test_building_in_its_lot_on_the_ground():
    y = _data()[0]["yarol"]
    (lx0, lx1), (lz0, lz1) = y["lot"]["x"], y["lot"]["z"]
    ground = layout.ring_height(math.hypot(-420.0, -179.0)) + layout.FOREST_GROUND_LIFT
    assert abs(y["ground"] - ground) < 1e-3
    body = _parts()["yarol-body"]
    lo, hi = g.bounds([body])
    assert lx0 <= lo[0] and hi[0] <= lx1 and lz0 <= lo[2] and hi[2] <= lz1
    assert abs(lo[1] - y["ground"]) < 1e-6 and abs(hi[1] - lo[1] - 10.0) < 1e-6
    for p in _data()[1][0].parts:                       # the whole bar, cards and pipes included
        for x, vy, z in p.vertices:
            assert lx0 <= x <= lx1 and lz0 <= z <= lz1 and vy >= y["ground"] - 1e-6, p.name


def test_cards_face_north_and_read_from_the_site():
    y = _data()[0]["yarol"]
    cx, cz = layout.SITE_CENTRE
    for name in ("yarol-storefront", "yarol-neon"):
        m = _parts()[name]
        n = g.face_normal([m.vertices[i] for i in m.faces[0]])
        assert n[2] > 0.99, name
        mx = sum(v[0] for v in m.vertices) / 4
        mz = sum(v[2] for v in m.vertices) / 4
        to_site = math.atan2(cx - mx, cz - mz)                          # bearing from the card to the site centre
        # the site lies 68 degrees off north from here, so a north-facing card is seen at that angle (inside the front
        # half-plane, with 20 degrees to spare), not within 30 degrees of the line to the site
        assert abs(math.degrees(math.atan2(n[0], n[2]) - to_site)) < 70.0, name
        assert abs(math.degrees(math.atan2(n[0], n[2]))) < 30.0, name
    f = _parts()["yarol-storefront"]
    lo, hi = g.bounds([f])
    assert abs((hi[0] - lo[0]) - 16.0) < 1e-6
    assert abs((hi[1] - lo[1]) / (hi[0] - lo[0]) - 1086 / 1448) < 1e-3
    assert abs(lo[1] - y["ground"] - 0.2) < 1e-6


def test_uvs_upright_and_not_mirrored():
    # seen from the north the image's left edge (U 0) is the east end; V grows upward
    for name in ("yarol-storefront", "yarol-neon"):
        m = _parts()[name]
        pts = {uv: v for uv, v in zip(m.uv, m.vertices)}
        assert pts[(0.0, 0.0)][0] > pts[(1.0, 0.0)][0] and pts[(0.0, 1.0)][0] > pts[(1.0, 1.0)][0], name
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
    report = resource_report(_data()[1], "southbank")
    assert report["triangles"] <= 2000
    print("southbank triangles", report["triangles"])
