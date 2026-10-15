import pytest

from modeling.asakusa01 import geometry as g
from modeling.asakusa01 import shapes


def test_frustum_is_a_closed_outward_tapered_box():
    m = shapes.frustum("f", (1.0, 2.0, 3.0), (4.0, 6.0), (2.0, 1.0), 5.0, "blockout")
    assert g.signed_volume(m) > 0
    lo, hi = g.bounds([m])
    assert lo == pytest.approx((-1.0, 2.0, 0.0)) and hi == pytest.approx((3.0, 7.0, 6.0))
    top = [v for v in m.vertices if v[1] == pytest.approx(7.0)]
    assert {round(v[0], 6) for v in top} == {0.0, 2.0} and {round(v[2], 6) for v in top} == {2.5, 3.5}


def test_frustum_rejects_degenerate_sizes():
    with pytest.raises(ValueError):
        shapes.frustum("f", (0, 0, 0), (1.0, 1.0), (0.0, 1.0), 1.0, "blockout")


def test_dome_and_flight_follow_their_inputs():
    rings = shapes.dome("d", (0.0, 10.0, 0.0), 5.0, 4.0, 4, 12, "blockout")
    assert len(rings) == 4 and all(g.signed_volume(r) > 0 for r in rings)
    radii = [max(v[0] for v in r.vertices) for r in rings]
    assert radii == sorted(radii, reverse=True)
    treads = [{"min": [0.0, 0.0, 0.0], "max": [2.0, 0.2 * (i + 1), 1.0 - 0.3 * i]} for i in range(3)]
    steps = shapes.flight("s", treads, "blockout")
    assert [g.bounds([s])[1][1] for s in steps] == pytest.approx([0.2, 0.4, 0.6])


def test_refine_splits_long_quads_and_keeps_the_shell_welded():
    from collections import Counter
    part = g.box("b", (0.0, 0.0, 0.0), (4.0, 1.0, 2.5), "wa_stone")
    merged = g.merge_assembly(g.Assembly("x", "x", "x", (0.0, 0.0, 0.0), [part]))
    fine = g.refine(merged, 1.0)
    assert len(fine.faces) == 12 + 12 + 4 + 4 + 3 + 3
    edges = Counter((f[i], f[(i + 1) % len(f)]) for f in fine.faces for i in range(len(f)))
    assert all(n == 1 and edges[(b, a)] == 1 for (a, b), n in edges.items())
    for f in fine.faces:
        for i in range(4):
            a, b = fine.vertices[f[i]], fine.vertices[f[(i + 1) % 4]]
            assert sum((a[k] - b[k]) ** 2 for k in range(3)) ** 0.5 <= 1.0 + 1e-9


def test_refine_carries_explicit_uvs():
    sheet = g.thick_sheet("s", [[(0.0, 0.0, 0.0), (3.0, 0.0, 0.0)], [(0.0, 0.0, 2.0), (3.0, 0.0, 2.0)]],
                          (0.0, -0.2, 0.0), "wa_tile", [[(0.0, 0.0), (3.0, 0.0)], [(0.0, 2.0), (3.0, 2.0)]])
    fine = g.refine(g.merge_assembly(g.Assembly("x", "x", "x", (0.0, 0.0, 0.0), [sheet])), 1.0)
    for v, uv in zip(fine.vertices, fine.uvs):
        assert uv == pytest.approx((v[0], v[2]))
