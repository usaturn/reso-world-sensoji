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
    (fx0, fx1), (fz0, fz1) = layout.YAROL_LOT
    assert fx0 <= lx0 and lx1 <= fx1 and fz0 <= lz0 and lz1 <= fz1          # the lot stays in the forest-free zone
    ground = layout.ring_height(math.hypot(-420.0, -179.0)) + layout.FOREST_GROUND_LIFT
    assert abs(y["ground"] - ground) < 1e-3
    lo, hi = g.bounds([_parts()["yarol-body"]])
    assert abs(lo[1] - y["ground"]) < 1e-6 and abs(hi[1] - lo[1] - 14.0) < 1e-6
    for p in _data()[1][0].parts:                       # the whole bar, cards and pipes included
        for x, vy, z in p.vertices:
            assert lx0 <= x <= lx1 and lz0 <= z <= lz1 and vy >= y["ground"] - 1e-6, p.name


def _normal(m):
    return g.face_normal([m.vertices[i] for i in m.faces[0]])


def test_cards_face_yaw_35_and_show_their_front_to_the_viewers():
    data = _data()[0]
    y = data["yarol"]
    west = data["cameras"]["lookout-w"]["position"]
    for name in ("yarol-storefront", "yarol-neon"):
        m = _parts()[name]
        n = _normal(m)
        assert abs(math.degrees(math.atan2(n[0], n[2])) - 35.0) < 5.0 and abs(n[1]) < 1e-6, name
        mid = [sum(v[i] for v in m.vertices) / 4 for i in range(3)]
        for eye in ((layout.SITE_CENTRE[0], mid[1], layout.SITE_CENTRE[1]), (west[0], mid[1], west[2])):
            assert n[0] * (eye[0] - mid[0]) + n[2] * (eye[2] - mid[2]) > 0.0, (name, eye)
    f = _parts()["yarol-storefront"]
    lo, hi = g.bounds([f])
    assert abs((hi[1] - lo[1]) - 16.0 * 1086 / 1448) < 1e-3
    assert abs(lo[1] - y["ground"] - 0.2) < 1e-6
    wall = _parts()["yarol-body"]
    assert hi[1] <= g.bounds([wall])[1][1]                                    # the card sits on the wall
    assert g.bounds([_parts()["yarol-neon"]])[0][1] >= g.bounds([wall])[1][1]  # the neon is over the roof, off the card


def test_uvs_upright_and_not_mirrored():
    # seen from the front the image's left edge (U 0) is on the viewer's left: along (cos 35, -sin 35) = viewer's right is -that
    right = (-math.cos(math.radians(35.0)), math.sin(math.radians(35.0)))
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
    report = resource_report(_data()[1], "southbank")
    assert report["triangles"] <= 2000
    print("southbank triangles", report["triangles"])
