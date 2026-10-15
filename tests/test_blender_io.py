"""UV orientation of the Blender meshes (``blender_io.face_uvs`` runs without bpy)."""
from modeling.asakusa01 import geometry as g
from modeling.asakusa01 import signage, wa
from modeling.asakusa01.blender_io import face_uvs, resonite_to_blender, uv_area
from modeling.asakusa01.materials import MATERIALS


def _newell(pts):
    n = [0.0, 0.0, 0.0]
    for a, b in zip(pts, [*pts[1:], pts[0]]):
        n[0] += (a[1] - b[1]) * (a[2] + b[2])
        n[1] += (a[2] - b[2]) * (a[0] + b[0])
        n[2] += (a[0] - b[0]) * (a[1] + b[1])
    length = sum(c * c for c in n) ** 0.5
    return tuple(c / length for c in n)


def _blender_faces(part):
    """The faces of a part as ``create_object`` builds them: Blender points, reversed winding, outward normal."""
    verts = [resonite_to_blender(v) for v in part.vertices]
    for face in part.faces:
        idx = list(reversed(face))
        pts = [verts[i] for i in idx]
        yield idx, pts, _newell(pts)


def test_a_south_wall_reads_left_to_right():
    # Looking north at a south wall, east (+X) is on the right in Resonite (left-handed) and up is up.
    pts = [(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (1.0, 0.0, 1.0), (0.0, 0.0, 1.0)]     # Blender XYZ, normal -Y
    uv = face_uvs(pts, (0.0, -1.0, 0.0), MATERIALS["wa_plaster"], None)
    assert uv[1][0] > uv[0][0] and uv[3][1] > uv[0][1]


def test_projected_textures_are_not_mirrored_on_any_side():
    for name in ("wa_plaster", "wa_paving"):
        part = g.box("b", (3.0, 1.0, -2.0), (2.0, 2.0, 2.0), name)
        for _, pts, n in _blender_faces(part):
            assert uv_area(face_uvs(pts, n, MATERIALS[name], None)) > 0, (name, n)


def test_roof_slopes_read_the_same_way_round_as_the_walls():
    # The tiles on every slope take the projection's orientation; a sheet's rim (no UV area of its own) is
    # projected instead of stretching one row of the texture.
    roof = wa.Roof("irimoya", (0.0, 0.0), (8.0, 5.0), 6.0, 10.0, gable=3.0, verge=0.6)
    for part in roof.panels("wa_tile") + roof.soffits("wa_wood"):
        spec = MATERIALS[part.material]
        for idx, pts, n in _blender_faces(part):
            uv = face_uvs(pts, n, spec, [part.uv[i] for i in idx])
            assert abs(uv_area(uv)) > 1e-9, part.name
            if n[2] > 0.3:
                assert uv_area(uv) > 0, part.name


def test_sign_faces_keep_their_atlas_cell():
    # A sign material maps its atlas cell with the board's explicit UVs, unscaled: the front reads left to right
    # from outside and shows exactly the cell (not the metric islands of the flat materials).
    cell = (0.25, 0.5, 0.5, 0.5625)
    part = signage.board("b", (1.0, 3.0, 2.0), 2.0, 0.5, 90.0, cell, "sign_board")      # facing east (+X)
    fronts = [(idx, pts) for idx, pts, n in _blender_faces(part) if n[0] > 0.99]
    assert len(fronts) == 1
    idx, pts = fronts[0]
    uv = face_uvs(pts, (1.0, 0.0, 0.0), MATERIALS["sign_board"], [part.uv[i] for i in idx])
    assert uv_area(uv) > 0
    assert {u for u, _ in uv} == {0.25, 0.5} and {v for _, v in uv} == {0.5, 0.5625}
