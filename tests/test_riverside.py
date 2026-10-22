"""River adverts (stage 6, Spec 5.2): an advert ship and advert buoys afloat south of the parapet, their LED screens
showing whole sprite frames towards the levee, and the forest across the river (r11) still in view from V6."""
import math

import numpy as np
import pytest

from modeling.asakusa01 import geometry as g
from modeling.asakusa01 import riverside, signs
from modeling.asakusa01 import layout
from modeling.asakusa01.layout import PROMENADE_TOP, RIVER_Z, build_layout
from modeling.asakusa01.materials import MATERIALS
from tests.test_wa import _paired_edges

# Share of the V6 rays reaching the forest that the river adverts may stop. r11: the ship hides the same area as before,
# but the forest reaches only about 10 degrees up from V6 (the slum about 20), so the share rises; even a continuous
# 45-60 m wall in its place measures 8.7-10.1 % (the slum's limit was a tenth).
V6_HIDDEN_MAX = 0.15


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


def _card_hits(origin, dirs, cards, thick=0.1):
    """Distance along each ray to each forest card, a box ``thick`` deep turned to the card's yaw (inf where it
    misses): rays (N, 3), cards (M) -> (N, M). The ray is taken into each card's frame (across, up, out)."""
    yaw = np.radians([c["yaw"] for c in cards])
    across = np.stack([np.cos(yaw), np.zeros_like(yaw), -np.sin(yaw)], axis=1)
    out = np.stack([np.sin(yaw), np.zeros_like(yaw), np.cos(yaw)], axis=1)
    centre = np.array([[c["x"], c["bottom"] + c["height"] / 2, c["z"]] for c in cards])
    half = np.array([[c["width"] / 2, c["height"] / 2, thick / 2] for c in cards])
    rel = origin[None, :] - centre                                                       # (M, 3)
    o = np.stack([(rel * across).sum(1), rel[:, 1], (rel * out).sum(1)], axis=1)        # (M, 3)
    d = np.stack([dirs @ across.T, np.broadcast_to(dirs[:, 1:2], (len(dirs), len(cards))), dirs @ out.T], axis=2)
    with np.errstate(divide="ignore", invalid="ignore"):
        t1 = (-half[None] - o[None]) / d
        t2 = (half[None] - o[None]) / d
    near = np.nanmax(np.minimum(t1, t2), axis=2)
    far = np.nanmin(np.maximum(t1, t2), axis=2)
    return np.where((near <= far) & (far > 0), np.maximum(near, 0.0), np.inf)


def test_the_forest_across_the_river_stays_in_view_from_v6():
    # V6 looks south from the levee over the river at Mayoigamori (Spec 8.2, 12.7; r11 put the forest where the slum
    # stood). Rays through the V6 frame (vertical field of view, 1280 x 720) that reach a forest card (a box 0.1 m deep
    # turned to the card) above the water: the river adverts stop at most V6_HIDDEN_MAX of them.
    data = build_layout()
    cam = data["cameras"]["v6"]
    origin = np.array(cam["position"], dtype=float)
    forward = g.norm(g.sub(cam["target"], cam["position"]))
    right = g.norm(g.cross((0.0, 1.0, 0.0), forward))
    up = g.cross(forward, right)
    f = cam["height"] / 2 / math.tan(math.radians(cam["fieldOfView"] / 2))
    dirs = np.array([[forward[i] + right[i] * (x - cam["width"] / 2) / f + up[i] * (cam["height"] / 2 - y) / f
                      for i in range(3)] for y in range(4, cam["height"], 8) for x in range(4, cam["width"], 8)])
    t_forest = _card_hits(origin, dirs, data["forest"]["cards"]).min(axis=1)
    water = riverside.water_level(0.0, -60.0)
    with np.errstate(divide="ignore"):
        t_water = np.where(dirs[:, 1] < 0, (water - origin[1]) / dirs[:, 1], np.inf)
    seen = np.isfinite(t_forest) & (t_forest < t_water)
    boxes = [g.bounds([p]) for a in _adverts() for p in a.parts]
    t_ads = _hits(origin, dirs, np.array([lo for lo, _ in boxes]), np.array([hi for _, hi in boxes])).min(axis=1)
    hidden = seen & (t_ads < t_forest)
    assert seen.sum() > 1000
    assert hidden.sum() / seen.sum() <= V6_HIDDEN_MAX


def test_river_adverts_triangle_budget():
    # Spec 6.7: 600-800k triangles in all; the river adverts take at most 4,000 of them.
    assert sum(g.triangle_count(p) for a in _adverts() for p in a.parts) <= 4_000


def _gap(a_lo, a_hi, b_lo, b_hi):
    """Plan-view distance between two boxes (0 when they overlap)."""
    dx = max(a_lo[0] - b_hi[0], b_lo[0] - a_hi[0], 0.0)
    dz = max(a_lo[2] - b_hi[2], b_lo[2] - a_hi[2], 0.0)
    return math.hypot(dx, dz)


def test_flotsam_floats_in_the_river_clear_of_the_adverts():
    data = build_layout()
    (flot,) = [a for a in riverside.river_flotsam(data) if a.name == "river-flotsam"]
    boxes = [g.bounds([a_p]) for a in riverside.river_adverts(data) for a_p in a.parts]
    assert flot.parts
    for p in flot.parts:
        lo, hi = g.bounds([p])
        assert lo[2] >= RIVER_Z[0] and hi[2] <= RIVER_Z[1], p.name
        w = riverside.water_level((lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2)
        assert lo[1] >= w - 0.3 and hi[1] <= w + 1.0, p.name
        for blo, bhi in boxes:
            assert _gap(lo, hi, blo, bhi) >= riverside.RIVER_CLEAR, p.name


def test_levee_is_cut_where_the_bridge_crosses_it():
    data = build_layout()
    x0, x1 = data["bridge"]["x"]
    parts = riverside.levee_parts(data)
    for p in parts:
        if p.name.startswith(("levee-body", "levee-parapet")):
            lo, hi = g.bounds([p])
            assert hi[0] <= x0 or lo[0] >= x1, p.name
    # the two halves still reach both ends of the levee
    ends = [g.bounds([p]) for p in parts if p.name.startswith("levee-body")]
    assert min(lo[0] for lo, _ in ends) == data["levee"]["body"]["min"][0]
    assert max(hi[0] for _, hi in ends) == data["levee"]["body"]["max"][0]


def test_levee_top_is_paved_and_covers_the_promenade_surface():
    # r13a: the top face is its own part in the baked ``promenade`` material, flush with the walking surface, over the
    # body's whole length except the bridge cut.
    data = build_layout()
    x0, x1 = data["bridge"]["x"]
    tops = [p for p in riverside.levee_parts(data) if p.name.startswith("levee-top")]
    assert tops and {p.material for p in tops} == {"promenade"}
    bounds = [g.bounds([p]) for p in tops]
    assert all(abs(hi[1] - PROMENADE_TOP) < 1e-9 for _, hi in bounds)
    assert all(hi[0] <= x0 or lo[0] >= x1 for lo, hi in bounds)
    body = data["levee"]["body"]
    assert min(lo[0] for lo, _ in bounds) == body["min"][0] and max(hi[0] for _, hi in bounds) == body["max"][0]
    assert all(lo[2] == body["min"][2] and hi[2] == body["max"][2] for lo, hi in bounds)
    assert not any(p.material == "promenade" for p in riverside.levee_parts(data) if not p.name.startswith("levee-top"))


def _promenade_assemblies(data):
    return {a.name: a for a in riverside.promenade_assemblies(data)}


def test_promenade_fittings_stand_on_the_promenade_and_match_their_colliders():
    # r13a (決めたこと 3): the lookout rails, benches and lamps at both ends and the fence along the north edge sit on the
    # promenade north of the parapet (final review M-2: no face of theirs lies in the parapet's planes), every lookout
    # collider (2.5 m high, so nobody climbs it) covers exactly the footprint of its visible rail, and a fence's collider
    # runs from the fence's south face FENCE_COLLIDER_THICK northwards, away from the promenade (M-4).
    data = build_layout()
    cols = {c["id"]: c for c in data["colliders"]}
    end, z1 = layout.PROMENADE_END_X, layout.PROMENADE_Z[1]
    inner = data["levee"]["parapet"]["max"][2]                  # the parapet's inner (north) face
    asm = _promenade_assemblies(data)
    assert set(asm) == {"promenade-lookout-w", "promenade-lookout-e", "promenade-fence-w", "promenade-fence-e"}
    for name, a in asm.items():
        lo, hi = g.bounds(a.parts)
        assert lo[1] >= PROMENADE_TOP - 1e-6 and lo[2] >= inner - 1e-6 and hi[2] <= z1 + 1e-6, name
    for side, sign in (("w", -1), ("e", 1)):
        lookout = asm[f"promenade-lookout-{side}"]
        rail = next(p for p in lookout.parts if p.name == "rail")
        assert {p.name.split("-")[0] for p in lookout.parts} >= {"rail", "bench", "lamp"}
        assert sum(p.name.startswith("bench-seat") for p in lookout.parts) == 2
        lo, hi = g.bounds([rail])
        assert hi[1] - PROMENADE_TOP == pytest.approx(layout.FENCE_HEIGHT)
        assert (lo[2], hi[2]) == pytest.approx((inner, z1))
        assert sign * (lo[0] if sign > 0 else hi[0]) == pytest.approx(end)          # the rail stands just outside the walk
        _match(cols[f"col-lookout-{side}"], lo, hi)
        fence = next(p for p in asm[f"promenade-fence-{side}"].parts if p.name == "fence-rail")
        flo, fhi = g.bounds([fence])
        assert sorted(abs(v) for v in (flo[0], fhi[0])) == pytest.approx([layout.FENCE_START_X, end])
        assert fhi[2] == pytest.approx(z1) and fhi[1] - PROMENADE_TOP == pytest.approx(layout.FENCE_HEIGHT)
        _match(cols[f"col-fence-n-{side}"], flo, (fhi[0], fhi[1], flo[2] + layout.FENCE_COLLIDER_THICK))


def _match(col, lo, hi):
    size = [col["size"][i] for i in range(3)]
    low = [col["center"][i] - size[i] / 2 for i in range(3)]
    assert [low[0], low[2]] == pytest.approx([lo[0], lo[2]], abs=2e-3)
    assert [low[0] + size[0], low[2] + size[2]] == pytest.approx([hi[0], hi[2]], abs=2e-3)
    assert low[1] == pytest.approx(PROMENADE_TOP) and size[1] == pytest.approx(layout.BARRIER_COLLIDER_HEIGHT)


def test_the_parapet_collider_is_as_high_as_the_rails():
    # Final review M-3: the parapet is seen 1.1 m high, but its collider rises BARRIER_COLLIDER_HEIGHT over the promenade
    # like the lookout rails and the fence, so nobody climbs over it into the river along the 876 m promenade.
    data = build_layout()
    col = next(c for c in data["colliders"] if c["id"] == "col-parapet")
    p = data["levee"]["parapet"]
    low = [col["center"][i] - col["size"][i] / 2 for i in range(3)]
    assert (low[2], low[2] + col["size"][2]) == pytest.approx((p["min"][2], p["max"][2]), abs=2e-3)
    assert low[1] == pytest.approx(PROMENADE_TOP) and col["size"][1] == pytest.approx(layout.BARRIER_COLLIDER_HEIGHT)
    assert p["max"][1] - p["min"][1] < col["size"][1]


# --------------------------------------------------------------------------- r13 決めたこと 14: the river's far ends


def _vistas():
    data = build_layout()
    return data, {a.name: a for a in riverside.vista_assemblies(data)}


def _part(assembly, name):
    return next(p for p in assembly.parts if p.name == name)


def _foot(v, card):
    """The picture's foot in the world: its height and a function from a share of the picture's width (from its left
    end as seen from the front) to the point (x, z) there; ``test_cards._content_of`` reads the quad."""
    from tests.test_cards import _content_of
    foot, top, left, right = _content_of(card.vertices, card.uv, v["kind"])
    return foot, top, lambda f: (left[0] + (right[0] - left[0]) * f, left[1] + (right[1] - left[1]) * f)


def test_river_vistas_stand_across_each_end_of_the_river_facing_the_site():
    # One card at each end of the river, its picture's middle on X +-RIVER_VISTA_X, upright and facing SITE_CENTRE. It
    # spans the river and reaches on north over the levee and the riverside road past its north pavement (where the
    # riverfront blocks start), and south past the south bank, so the river, the promenade and the road end on it.
    data, objs = _vistas()
    assert set(objs) == {"river-vista-e", "river-vista-w"}
    for v in data["river_vistas"]:
        a = objs[v["id"]]
        card = _part(a, "vista")
        assert card.material == "river_vista" and len(card.faces) == 1
        foot, top, at = _foot(v, card)
        mx, mz = at(0.5)
        assert abs(mx) == pytest.approx(layout.RIVER_VISTA_X, abs=1e-6) and (mx > 0) == (v["id"] == "river-vista-e")
        n = g.face_normal([card.vertices[i] for i in card.faces[0]])
        assert abs(n[1]) < 1e-9
        facing = math.degrees(math.atan2(n[0], n[2])) % 360.0
        site = layout.bearing_from((mx, mz), *layout.SITE_CENTRE)
        assert abs((facing - site + 180.0) % 360.0 - 180.0) < 0.5, v["id"]
        ends = sorted((at(0.0), at(1.0)), key=lambda p: p[1])
        assert ends[1][1] >= layout.NORTH_WALK[1] + 2.0 and ends[0][1] <= RIVER_Z[0] - 10.0, v["id"]
        assert all(abs(abs(x) - layout.RIVER_VISTA_X) < 8.0 for x, _ in ends), v["id"]     # it stands across the river


def test_the_pictures_banks_meet_the_rivers_banks_with_its_foot_in_the_water():
    # The picture's bank lines (where its water meets its banks on its foot row, RIVER_VISTA_BANKS) stand where the
    # world's banks meet the card: the levee's river face (RIVER_Z[1]) and the south bank (RIVER_Z[0]). The foot is
    # RIVER_VISTA_SINK under the water there, and under the ground ring at the picture's two ends.
    data, objs = _vistas()
    for v in data["river_vistas"]:
        foot, top, at = _foot(v, _part(objs[v["id"]], "vista"))
        banks = sorted((at(f) for f in layout.RIVER_VISTA_BANKS[v["kind"]]), key=lambda p: p[1])
        assert [z for _, z in banks] == pytest.approx(list(RIVER_Z), abs=0.25), v["id"]
        for x, z in banks:
            assert foot == pytest.approx(riverside.water_level(x, z) - layout.RIVER_VISTA_SINK, abs=0.05), v["id"]
        for x, z in (at(0.0), at(1.0)):
            assert foot < layout.ring_height(math.hypot(x, z)) - 0.2, v["id"]


def _haze_alpha():
    img = signs.river_haze()
    a = np.asarray(img.getchannel("A"), dtype=float) / 255.0
    return lambda u, v: a[min(int((1.0 - v) * a.shape[0]), a.shape[0] - 1), min(int(u * a.shape[1]), a.shape[1] - 1)]


def _surface(x, z):
    """What meets the card's foot at (x, z): the water between the banks, the promenade on the levee, else the ground."""
    if RIVER_Z[0] < z < RIVER_Z[1]:
        return riverside.water_level(x, z)
    if layout.PROMENADE_Z[0] <= z <= layout.PROMENADE_Z[1]:
        return PROMENADE_TOP
    return layout.ring_height(math.hypot(x, z)) + 0.15


def test_the_haze_hides_where_the_water_and_the_banks_meet_each_vista():
    # The haze (unlit Alpha, ``signs.river_haze``: dense at its foot, clear by its top) stands upright a little in front
    # of the card, parallel to it. From every eye on the walkable site and the promenade, the line of sight to the
    # card's foot where the water, the levee or the ground meets it, from one end of the picture to the other, passes
    # through the haze where it is at least HAZE_SEAM dense.
    HAZE_SEAM = 0.75
    data, objs = _vistas()
    alpha = _haze_alpha()
    eyes = data["viewpoints"] + layout.promenade_viewpoints()
    for v in data["river_vistas"]:
        a = objs[v["id"]]
        card, haze = _part(a, "vista"), _part(a, "haze")
        assert haze.material == "river_haze" and len(haze.faces) == 1
        n_card = g.face_normal([card.vertices[i] for i in card.faces[0]])
        n_haze = g.face_normal([haze.vertices[i] for i in haze.faces[0]])
        assert g.dot(n_card, n_haze) > 0.9999
        gap = g.dot(g.sub(card.vertices[0], haze.vertices[0]), n_haze)
        assert -6.0 < gap < -1.0, v["id"]                               # in front of the card (on its facing side)
        by_uv = {uv: haze.vertices[i] for i, uv in zip(haze.faces[0], [haze.uv[i] for i in haze.faces[0]])}
        o = min(by_uv.items(), key=lambda kv: (kv[0][1], kv[0][0]))       # the haze's bottom left (least V, then U)
        (u0, v0), p0 = o
        p_u = next(p for uv, p in by_uv.items() if uv[1] == v0 and uv != (u0, v0))
        p_v = next(p for uv, p in by_uv.items() if uv[0] == u0 and uv != (u0, v0))
        u1, v1 = next(uv for uv in by_uv if uv[1] != v0 and uv[0] != u0)
        eu, ev = g.sub(p_u, p0), g.sub(p_v, p0)
        foot, _, at = _foot(v, card)
        for k in range(41):
            x, z = at(k / 40)
            seam = (x, _surface(x, z), z)
            assert seam[1] > foot, (v["id"], k)
            for eye in eyes:
                d = g.sub(seam, eye)
                t = g.dot(g.sub(p0, eye), n_haze) / g.dot(d, n_haze)
                hit = g.sub(tuple(eye[i] + d[i] * t for i in range(3)), p0)
                su, sv = g.dot(hit, eu) / g.dot(eu, eu), g.dot(hit, ev) / g.dot(ev, ev)
                assert 0.0 < su < 1.0 and 0.0 < sv < 1.0, (v["id"], k, eye)
                assert alpha(u0 + su * (u1 - u0), v0 + sv * (v1 - v0)) >= HAZE_SEAM, (v["id"], k, eye, sv)


def test_each_vista_occludes_only_its_opaque_band():
    # Each card backs its occluder (``open_sky``: the sky shows over the picture, Ruling 16): the box round the
    # picture's foot from end to end in plan, RIVER_VISTA_SOLID of its height high. That band of the prepared picture
    # is opaque in every column, so the occluder never claims a ray the picture lets through.
    from PIL import Image
    from modeling.asakusa01 import cards
    data, objs = _vistas()
    occluders = {o["id"]: o for o in data["occluders"]}
    for v in data["river_vistas"]:
        a = objs[v["id"]]
        assert a.meta["occludes"] == [v["id"]]
        o = occluders[v["id"]]
        assert o.get("open_sky")
        foot, top, at = _foot(v, _part(a, "vista"))
        (x0, z0), (x1, z1) = at(0.0), at(1.0)
        assert o["min"] == pytest.approx([min(x0, x1), foot, min(z0, z1)], abs=1e-3)
        assert o["max"] == pytest.approx([max(x0, x1), foot + layout.RIVER_VISTA_SOLID * (top - foot), max(z0, z1)],
                                         abs=1e-3)
        img = Image.open(cards.ASSETS / "river" / "cards" / f"{v['kind']}.png").getchannel("A")
        cx0, cy0, cx1, cy1 = cards.table("river")[v["kind"]]["content"]
        band = img.crop((cx0, cy1 - math.ceil(layout.RIVER_VISTA_SOLID * (cy1 - cy0)), cx1, cy1))
        assert band.getextrema()[0] >= 128, v["id"]


def test_the_river_vistas_close_the_far_ends_of_the_river():
    # With the towers at the river's ends gone, the horizon along the river is closed at every fifth of a degree from
    # the walkable site and the promenade: by the vista cards (the river, the levee and the road's end), by the
    # riverfront blocks north of them and the slum south of them. Straight along the promenade it is the vista.
    data = build_layout()
    bearings = [b / 5 for b in range(84 * 5, 100 * 5 + 1)] + [b / 5 for b in range(260 * 5, 276 * 5 + 1)]
    occluders, promenade = data["occluders"], layout.promenade_viewpoints()
    for eye in data["viewpoints"] + promenade:
        # (``_by_bearing`` only narrows the occluders a ray is tested against; layout has no public form of it)
        for b, near in zip(bearings, layout._by_bearing(eye, occluders, bearings)):
            d = (math.sin(math.radians(b)), 0.0, math.cos(math.radians(b)))
            hits = [(t, o["id"]) for o in near if (t := layout.ray_hit_distance(eye, d, o["min"], o["max"])) is not None]
            first = min(hits, default=(math.inf, None))
            assert first[0] <= data["ground_radius"], (eye, b)
            if eye in promenade and b in (90.0, 270.0):
                assert first[1] == ("river-vista-e" if b == 90.0 else "river-vista-w"), (eye, b, first)
