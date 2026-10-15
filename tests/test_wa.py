import math
from collections import Counter

import pytest

from modeling.asakusa01 import geometry as g
from modeling.asakusa01 import wa


def _keys(m):
    return {tuple(round(c, 6) for c in v) for v in m.vertices}


def _paired_edges(m):
    """A closed, consistently wound shell: every directed edge appears once and so does its reverse."""
    edges = Counter((f[i], f[(i + 1) % len(f)]) for f in m.faces for i in range(len(f)))
    return all(n == 1 and edges[(b, a)] == 1 for (a, b), n in edges.items())


def test_lathe_is_a_closed_outward_solid_following_its_profile():
    m = wa.lathe("l", (1.0, 2.0, 3.0), [(0.0, 0.0), (1.0, 0.5), (0.5, 2.0)], 12, "wa_bronze")
    assert g.signed_volume(m) > 0
    lo, hi = g.bounds([m])
    assert lo[1] == pytest.approx(2.0) and hi[1] == pytest.approx(4.0)
    assert hi[0] == pytest.approx(2.0)                 # widest ring has radius 1 about x = 1
    assert _paired_edges(m)
    capped = wa.lathe("c", (0.0, 0.0, 0.0), [(1.0, 0.0), (1.2, 1.0), (0.8, 2.0)], 8, "wa_bronze")
    assert g.signed_volume(capped) > 0 and _paired_edges(capped)
    with pytest.raises(ValueError):
        wa.lathe("bad", (0, 0, 0), [(1.0, 0.0), (0.0, 1.0), (1.0, 2.0)], 12, "wa_bronze")


IRIMOYA = wa.Roof("irimoya", (0.0, 100.0), (14.0, 6.0), 20.0, 26.0, gable=10.0, verge=0.8)


@pytest.mark.parametrize("roof", [
    IRIMOYA,
    wa.Roof("hogyo", (5.0, 5.0), (7.0, 7.0), 8.0, 12.0, rise=0.8),
    wa.Roof("skirt", (0.0, 0.0), (8.0, 5.0), 10.0, 11.5, stop=2.5),
])
def test_hip_panels_meet_on_the_hips(roof):
    panels = {p.name: p for p in roof.panels("wa_tile")}
    cx, cz = roof.centre
    ex, ez = roof.eave
    hip = [roof.long_point(d, cx - (ex - d), False) for d in roof.hip_rows()]
    shared = _keys(panels["roof-s"]) & _keys(panels["roof-w"])
    assert {tuple(round(c, 6) for c in p) for p in hip} <= shared


def test_eaves_lift_towards_the_corners_and_the_slope_is_concave():
    r = IRIMOYA
    assert r.height(0.0, 0.0) - r.height(0.0, 100.0) == pytest.approx(r.rise)
    assert r.height(r.span / 2, 100.0) < (r.eave_y + r.top_y) / 2


def test_roof_parts_are_closed_and_outward():
    kiri = wa.Roof("kirizuma", (0.0, 10.5), (9.3, 5.1), 10.0, 14.0, verge=1.8)
    parts = kiri.panels("wa_tile") + kiri.ridges("wa_tile") + kiri.gables("wa_plaster", "wa_wood", 8.4, 2.5)
    parts += kiri.rafters((7.5, 2.5), "wa_wood")
    parts += IRIMOYA.panels("wa_tile") + IRIMOYA.ridges("wa_tile") + IRIMOYA.gables("wa_plaster", "wa_wood")
    parts += IRIMOYA.rafters((11.0, 3.0), "wa_wood")
    parts += wa.lantern("lantern", 0.0, 8.0, 0.0, 5.0, 2.0, "wa_lantern", "wa_black", "wa_bronze")
    assert all(g.signed_volume(p) > 0 for p in parts), [p.name for p in parts if g.signed_volume(p) <= 0]
    assert all(_paired_edges(p) for p in parts), [p.name for p in parts if not _paired_edges(p)]


def test_irimoya_gable_stands_under_the_roof_at_the_gable_line():
    walls = [p for p in IRIMOYA.gables("wa_plaster", "wa_wood") if p.name.startswith("gable-") and "sill" not in p.name]
    for w in walls:
        lo, hi = g.bounds([w])
        assert abs(abs((lo[0] + hi[0]) / 2) - IRIMOYA.gable) < 1e-6
        assert hi[1] < IRIMOYA.top_y - IRIMOYA.thickness + 1e-6
        assert lo[1] == pytest.approx(IRIMOYA.height(IRIMOYA.break_d, IRIMOYA.break_d) - IRIMOYA.thickness)


def test_skirt_stops_where_the_upper_body_begins():
    r = wa.Roof("skirt", (0.0, 0.0), (8.0, 5.0), 10.0, 11.5, stop=2.5)
    south = next(p for p in r.panels("wa_tile") if p.name == "roof-s")
    lo, hi = g.bounds([south])
    assert hi[2] == pytest.approx(-5.0 + 2.5)
    assert hi[1] == pytest.approx(11.5 + r.rise * 0, abs=0.6)


def test_roof_rejects_a_gable_that_leaves_no_hip():
    with pytest.raises(ValueError):
        wa.Roof("irimoya", (0.0, 0.0), (10.0, 5.0), 10.0, 14.0, gable=9.5, verge=0.8)


@pytest.mark.parametrize("kind, extra", [("kirizuma", {"verge": 1.8}), ("irimoya", {"gable": 10.0, "verge": 0.8})])
def test_a_roof_keeps_its_shape_wherever_it_stands(kind, extra):
    # Final review I-1: the gables once assumed the roof centre at x = 0, so a moved roof grew walls through it.
    def parts(cx, cz):
        r = wa.Roof(kind, (cx, cz), (14.0, 6.0), 20.0, 26.0, **extra)
        ps = r.panels("wa_tile") + r.ridges("wa_tile") + r.rafters((11.0, 3.0), "wa_wood")
        return ps + (r.gables("wa_plaster", "wa_wood", 18.0, 3.0) if kind == "kirizuma" else
                     r.gables("wa_plaster", "wa_wood"))
    for a, b in zip(parts(0.0, 0.0), parts(30.0, 40.0), strict=True):
        assert a.name == b.name
        for p, q in zip(a.vertices, b.vertices, strict=True):
            assert q == pytest.approx((p[0] + 30.0, p[1], p[2] + 40.0), abs=1e-9), a.name


def test_roof_slopes_carry_uvs_up_the_slope():
    # Stage 2b: the tile rows of the kawara texture must run down the slope, so V is the path length from
    # the eave and U runs along the eave (to the right of a viewer facing the slope).
    roof = IRIMOYA
    for part in roof.panels("wa_tile"):
        assert part.uv is not None
    side, grid, axis, sign = roof.slopes()[0]
    uv = roof.slope_uv(grid, axis, sign)
    assert side == "s" and all(v == 0.0 for _, v in uv[0])
    for j in range(len(grid[0])):
        assert all(uv[i + 1][j][1] > uv[i][j][1] for i in range(len(grid) - 1))
        assert uv[-1][j][1] == pytest.approx(sum(math.dist(grid[i + 1][j], grid[i][j]) for i in range(len(grid) - 1)))
    assert [u for u, _ in uv[0]] == sorted(u for u, _ in uv[0])             # south slope: U grows to the east
    _, grid_n, axis_n, sign_n = next(s for s in roof.slopes() if s[0] == "n")
    eave_n = [u for u, _ in roof.slope_uv(grid_n, axis_n, sign_n)[0]]       # columns run east, U grows west
    assert eave_n == sorted(eave_n, reverse=True)
