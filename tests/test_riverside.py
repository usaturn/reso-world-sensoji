"""River adverts (stage 6, Spec 5.2): an advert ship and advert buoys afloat south of the parapet, their LED screens
showing whole sprite frames towards the levee, and the slum across the river still in view from V6."""
import math

import numpy as np

from modeling.asakusa01 import geometry as g
from modeling.asakusa01 import riverside, signs
from modeling.asakusa01.layout import RIVER_Z, build_layout
from modeling.asakusa01.materials import MATERIALS
from tests.test_wa import _paired_edges

V6_HIDDEN_MAX = 0.10       # share of the V6 rays reaching the slum that the river adverts may stop (a tenth)


def _adverts():
    return riverside.river_adverts(build_layout())


def _screens():
    return [a for a in _adverts() if a.meta.get("parent")]


def test_adverts_float_on_the_river_clear_of_the_parapet():
    # Hulls and floats cross the water surface; nothing comes within RIVER_CLEAR of the parapet's river face (the
    # rail and the steps stay free) or leaves the river.
    data = build_layout()
    parapet = data["levee"]["parapet"]["min"][2]
    for a in _adverts():
        lo, hi = g.bounds(a.parts)
        assert hi[2] <= parapet - riverside.RIVER_CLEAR and lo[2] >= RIVER_Z[0] + 10.0, a.name
        if not a.meta.get("parent"):
            centre = ((lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2)
            assert lo[1] < riverside.water_level(*centre) < hi[1], a.name


def _front(part):
    """A screen board's front face as {uv: corner} and its outward normal: of the two faces carrying all four UV
    corners, the one where U runs to the right and V up for a viewer facing it (the back reads mirrored)."""
    for f in part.faces:
        face = {part.uv[i]: part.vertices[i] for i in f}
        if len(face) != 4:
            continue
        p00, p10, p01 = face[(0.0, 0.0)], face[(1.0, 0.0)], face[(0.0, 1.0)]
        normal = g.face_normal([part.vertices[i] for i in f])
        if g.dot(g.cross(g.sub(p01, p00), g.sub(p10, p00)), normal) > 0:
            return face, normal
    raise AssertionError(f"{part.name}: no face reads left to right")


def test_screens_show_whole_frames_undistorted():
    # A sprite material steps whole frames over faces mapping the full 0..1 UV range; the face's width over height
    # matches one frame of the sheet, so the advert is neither cut nor stretched.
    for a in _screens():
        for p in a.parts:
            spec = MATERIALS[p.material]
            assert spec.sprite and spec.image in signs.RIVER_ADS, p.name
            assert {uv for uv in p.uv} == {(0.0, 0.0), (1.0, 0.0), (0.0, 1.0), (1.0, 1.0)}, p.name
            face, _ = _front(p)
            width = math.dist(face[(0.0, 0.0)], face[(1.0, 0.0)])
            height = math.dist(face[(0.0, 0.0)], face[(0.0, 1.0)])
            cols, rows = spec.sprite[:2]
            frame = (signs.RIVER_SPRITE[0] / cols) / (signs.RIVER_SPRITE[1] / rows)
            assert math.isclose(width / height, frame, rel_tol=1e-6), p.name


def test_every_screen_has_a_face_towards_the_levee():
    # The promenade is north of the river: each screen shows a face whose front looks north, reading left to right.
    for a in _screens():
        normals = [_front(p)[1] for p in a.parts]
        assert any(n[2] > 0.99 for n in normals), a.name


def test_adverts_are_closed_outward_shells():
    for a in _adverts():
        for p in a.parts:
            assert g.signed_volume(p) > 0 and _paired_edges(p), (a.name, p.name)


def _hits(origin, dirs, lo, hi):
    """Distance along each ray to each box (inf where it misses): rays (N, 3), boxes (M, 3) -> (N, M)."""
    with np.errstate(divide="ignore", invalid="ignore"):
        t1 = (lo[None, :, :] - origin) / dirs[:, None, :]
        t2 = (hi[None, :, :] - origin) / dirs[:, None, :]
    near = np.nanmax(np.minimum(t1, t2), axis=2)
    far = np.nanmin(np.maximum(t1, t2), axis=2)
    return np.where((near <= far) & (far > 0), np.maximum(near, 0.0), np.inf)


def test_the_slum_across_the_river_stays_in_view_from_v6():
    # V6 looks south from the levee over the river at the slum (Spec 8.2). Rays through the V6 frame (vertical field
    # of view, 1280 x 720) that reach a slum box above the water: the river adverts stop at most V6_HIDDEN_MAX of them.
    data = build_layout()
    cam = data["cameras"]["v6"]
    origin = np.array(cam["position"], dtype=float)
    forward = g.norm(g.sub(cam["target"], cam["position"]))
    right = g.norm(g.cross((0.0, 1.0, 0.0), forward))
    up = g.cross(forward, right)
    f = cam["height"] / 2 / math.tan(math.radians(cam["fieldOfView"] / 2))
    dirs = np.array([[forward[i] + right[i] * (x - cam["width"] / 2) / f + up[i] * (cam["height"] / 2 - y) / f
                      for i in range(3)] for y in range(4, cam["height"], 8) for x in range(4, cam["width"], 8)])
    slum = next(b for b in data["backdrop"] if b["id"] == "slum")["boxes"]
    t_slum = _hits(origin, dirs, np.array([b["min"] for b in slum]), np.array([b["max"] for b in slum])).min(axis=1)
    water = riverside.water_level(0.0, -60.0)
    with np.errstate(divide="ignore"):
        t_water = np.where(dirs[:, 1] < 0, (water - origin[1]) / dirs[:, 1], np.inf)
    seen = np.isfinite(t_slum) & (t_slum < t_water)
    boxes = [g.bounds([p]) for a in _adverts() for p in a.parts]
    t_ads = _hits(origin, dirs, np.array([lo for lo, _ in boxes]), np.array([hi for _, hi in boxes])).min(axis=1)
    hidden = seen & (t_ads < t_slum)
    assert seen.sum() > 1000
    assert hidden.sum() / seen.sum() <= V6_HIDDEN_MAX


def test_river_adverts_triangle_budget():
    # Spec 6.7: 600-800k triangles in all; the river adverts take at most 4,000 of them.
    assert sum(g.triangle_count(p) for a in _adverts() for p in a.parts) <= 4_000
