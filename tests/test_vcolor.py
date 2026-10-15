from modeling.asakusa01 import geometry as g
from modeling.asakusa01.layout import build_layout
from modeling.asakusa01.sectors import SECTORS, sector_assemblies
from modeling.asakusa01.vcolor import vertex_colors, wear_seed


def _wall(material):
    part = g.box("wall", (0.0, 3.1, 0.0), (6.0, 6.0, 0.4), material)
    return g.refine(g.merge_assembly(g.Assembly("x", "x", "x", (0.0, 0.0, 0.0), [part])), 1.0)


def test_dirt_gathers_near_the_ground():
    merged = _wall("wa_plaster")
    cols = vertex_colors(merged, (0.0, 0.0, 0.0), 1)
    low = [c[0] for v, c in zip(merged.vertices, cols) if v[1] < 0.2]
    high = [c[0] for v, c in zip(merged.vertices, cols) if v[1] > 3.0]
    assert sum(low) / len(low) < sum(high) / len(high)


def test_materials_without_wear_stay_white():
    merged = _wall("blockout")
    assert {c for c in vertex_colors(merged, (0.0, 0.0, 0.0), 1)} == {(1.0, 1.0, 1.0, 1.0)}


def test_a_tint_colours_only_its_material():
    part = g.box("wall", (0.0, 3.1, 0.0), (6.0, 6.0, 0.4), "bldg_paint")
    trim = g.box("trim", (0.0, 6.2, 0.0), (6.0, 0.2, 0.6), "bldg_metal")
    merged = g.refine(g.merge_assembly(g.Assembly("x", "x", "x", (0.0, 0.0, 0.0), [part, trim])), 1.0)
    plain = vertex_colors(merged, (0.0, 0.0, 0.0), 1)
    tinted = vertex_colors(merged, (0.0, 0.0, 0.0), 1, {"bldg_paint": (1.2, 1.0, 0.8)})
    for v, a, b, mat in zip(merged.vertices, plain, tinted, _materials(merged)):
        if mat == "bldg_paint":
            assert b[0] > a[0] and b[2] < a[2]
        else:
            assert a == b


def _materials(merged):
    """The material of each vertex (its first face's)."""
    out = [None] * len(merged.vertices)
    for f, m in zip(merged.faces, merged.face_materials):
        for i in f:
            out[i] = out[i] or merged.materials[m]
    return out


def test_wear_seeds_follow_the_names_not_the_order():
    # The build seeds each object's wear from its name, not its place in the sector: a fitting put after its owner
    # or a sign added in stage 4b leaves the other objects' dirt as it was. No two objects share a seed.
    data = build_layout()
    names = [a.name for s in SECTORS for a in sector_assemblies(data, s)]
    seeds = {n: wear_seed(n) for n in names}
    assert {n: wear_seed(n) for n in reversed(names)} == seeds
    assert len(set(seeds.values())) == len(names)
    wall = _wall("wa_plaster")
    assert vertex_colors(wall, (0.0, 0.0, 0.0), seeds["kaminarimon"]) != \
        vertex_colors(wall, (0.0, 0.0, 0.0), seeds["hozomon"])
