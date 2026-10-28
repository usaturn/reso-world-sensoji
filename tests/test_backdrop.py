import json
import math
import re
import subprocess
import sys

import numpy as np
import pytest

from modeling.asakusa01 import PROJECT_ROOT, cards
from modeling.asakusa01 import geometry as g
from modeling.asakusa01.ar_atlas import CELL_SIZE
from modeling.asakusa01.ar_screens import normal
from modeling.asakusa01.backdrop import (FACES, RIVERFRONT_FINE_X, ROKKU_EDGE_SHARE, ROKKU_LIFT, ROOF_HEADROOM, SKY_ADS,
                                         SKY_CLEAR, SKYTREE_ASSET, facing)
from modeling.asakusa01.layout import (AVENUE_ACROSS, AVENUE_HALF, AVENUE_SLOPE, AVENUE_Z0, CORRIDOR_CLEAR_DEG,
                                       CORRIDOR_HALF_DEG, EYE, PARK_LINE_TURN, PROMENADE_TOP, SITE_CENTRE, SKYTREE,
                                       SKYTREE_BASE, TOWER_VIEW, bearing_from, build_layout, line_face,
                                       promenade_viewpoints)
from modeling.asakusa01.props import MESHY_DIR
from modeling.asakusa01.sectors import SECTORS, resource_report, sector_assemblies
from tests import ar_faces

PARK_CARDS = ("backdrop-park-trees", "backdrop-park-treeline")     # Ruling 15: their own budget line
PART = re.compile(r"^(.+?)-(body|base|cap|plant|mast|beacon|cooling|tank|neon|frame|post-\d|stub-\d)(-top|-bottom|-side-\d)?$")


def _rising_into(eye, centre, half_deg, floor_deg, reach, parts):
    """Parts nearer than ``reach`` whose bounding box overlaps the wedge of ``half_deg`` either side of
    ``centre`` (seen from ``eye``) and rises above ``floor_deg`` of elevation there. Exact for thin masts, which
    sampled rays can slip past; conservative (the box's top over its nearest point)."""
    out = []
    ux, uz = math.sin(math.radians(centre)), math.cos(math.radians(centre))
    for p in parts:
        lo, hi = g.bounds([p])
        corners = [(x, z) for x in (lo[0], hi[0]) for z in (lo[2], hi[2])]
        if max((x - eye[0]) * ux + (z - eye[2]) * uz for x, z in corners) <= 0:
            continue                                  # behind the eye
        offs = [(bearing_from((eye[0], eye[2]), x, z) - centre + 180.0) % 360.0 - 180.0 for x, z in corners]
        if max(offs) < -half_deg or min(offs) > half_deg:
            continue
        near = math.hypot(min(max(eye[0], lo[0]), hi[0]) - eye[0], min(max(eye[2], lo[2]), hi[2]) - eye[2])
        if near < reach and math.degrees(math.atan2(hi[1] - eye[1], max(near, 1e-6))) > floor_deg:
            out.append(p.name)
    return out


def test_far_fittings_stay_on_their_own_roof():
    # Stage 6: plant rooms, masts, tanks and broken crowns keep inside their box's footprint (so they never cut
    # into a neighbour that the layout cut flush against it) and below its headroom (the view wedges). Neon signs
    # stand 5 cm proud of the north face. #288: the Rokku blocks' rooftop advert frames and posts stay on their roofs.
    data = build_layout()
    boxes = {b["id"]: b for item in data["backdrop"] for b in item.get("boxes", [])}
    groups = {f"backdrop-{item['id']}" for item in data["backdrop"] if item["kind"] == "boxes"}
    seen = set()
    for a in sector_assemblies(data, "backdrop"):
        for p in a.parts:
            m = PART.match(p.name)
            if a.name in groups:                  # a part of a box group outside the pattern would go unchecked
                assert m and m.group(1) in boxes, p.name
            if not (m and m.group(1) in boxes):
                continue
            b, kind = boxes[m.group(1)], m.group(2)
            seen.add(b["id"])
            lo, hi = g.bounds([p])
            pad = {"neon": 0.05}.get(kind, 0.0) + 1e-6
            assert b["min"][0] - pad <= lo[0] and hi[0] <= b["max"][0] + pad, p.name
            assert b["min"][2] - pad <= lo[2] and hi[2] <= b["max"][2] + pad, p.name
            assert lo[1] >= b["min"][1] - 1e-6, p.name
            assert hi[1] <= b["max"][1] + b.get("headroom", ROOF_HEADROOM) + 1e-6, p.name
    assert seen == set(boxes)                     # every far box is built, under its own name


def _offset(eye, centre, x, z):
    return (bearing_from((eye[0], eye[2]), x, z) - centre + 180.0) % 360.0 - 180.0


def _elevation(eye, p):
    return math.degrees(math.atan2(p[1] - eye[1], math.hypot(p[0] - eye[0], p[2] - eye[2])))


def _edges(assemblies, keep):
    """Each edge of the kept parts once, in world space."""
    for a in assemblies:
        for p in a.parts:
            if not keep(a, p):
                continue
            pts = [tuple(v[i] + a.origin[i] for i in range(3)) for v in p.vertices]
            seen = set()
            for f in p.faces:
                for i, j in zip(f, f[1:] + f[:1]):
                    if (j, i) not in seen:
                        seen.add((i, j))
                        yield p.name, pts[i], pts[j]


def _outline(eye, centre, edges, lo, hi, step, seg, reach=math.inf):
    """Highest elevation (degrees) seen from ``eye`` in each bearing bin ``step`` wide, keyed by the bin's index
    off ``centre`` (offsets ``lo``..``hi`` only), with the part that reaches it. A face's highest point at a
    bearing lies on its edges, so the edges are sampled no coarser than ``seg`` metres or a quarter bin. Points
    ``reach`` or further away don't count."""
    out = {}
    for name, a, b in edges:
        oa, ob = _offset(eye, centre, a[0], a[2]), _offset(eye, centre, b[0], b[2])
        if min(abs(oa), abs(ob)) > 90.0 or max(oa, ob) < lo or min(oa, ob) > hi:
            continue                                  # behind the eye, or off to one side
        n = max(1, math.ceil(math.dist(a, b) / seg), math.ceil(abs(oa - ob) / (step / 4)))
        for t in range(n + 1):
            p = tuple(a[i] + (b[i] - a[i]) * t / n for i in range(3))
            off = _offset(eye, centre, p[0], p[2])
            if lo <= off <= hi and math.hypot(p[0] - eye[0], p[2] - eye[2]) < reach:
                k, el = round(off / step), _elevation(eye, p)
                if el > out.get(k, (-90.0, ""))[0]:
                    out[k] = (el, name)
    return out


def _span_at(eye, centre, edges, el):
    """Bearing offsets (min, max) where the edges cross elevation ``el``: for the convex trunk, its outline there."""
    offs = []
    for _, a, b in edges:
        ea, eb = _elevation(eye, a), _elevation(eye, b)
        if (ea - el) * (eb - el) > 0 or ea == eb:
            continue
        s0, s1 = 0.0, 1.0
        for _ in range(30):
            s = (s0 + s1) / 2
            if (_elevation(eye, tuple(a[i] + (b[i] - a[i]) * s for i in range(3))) - el) * (ea - el) > 0:
                s0 = s
            else:
                s1 = s
        offs.append(_offset(eye, centre, a[0] + (b[0] - a[0]) * s0, a[2] + (b[2] - a[2]) * s0))
    return (min(offs), max(offs)) if offs else None


def test_far_scenery_leaves_the_skytree_over_the_hozomon_in_view():
    # V2 (Spec 8.2): from just inside the Kaminarimon the Sky Tree's trunk stands over the Hozomon. Wherever the
    # trunk shows above the Hozomon's real roof (the ridge, its end ornaments, the hips that drop to the east),
    # no far building or roof fitting nearer than the trunk may rise above that roof at that bearing.
    data = build_layout()
    eye = data["cameras"]["v2"]["position"]
    sky = next(item for item in data["backdrop"] if item["id"] == "skytree")
    centre = bearing_from((eye[0], eye[2]), sky["position"][0], sky["position"][2])
    reach = math.hypot(sky["position"][0] - eye[0], sky["position"][2] - eye[2])    # nearer: in front of the trunk
    backdrop = sector_assemblies(data, "backdrop")
    trunk = list(_edges(backdrop, lambda a, p: a.name == "backdrop-skytree" and p.name.startswith("skytree-trunk")))
    step = 0.1
    foot = min(_elevation(eye, q) for _, a, b in trunk for q in (a, b))
    base = _span_at(eye, centre, trunk, foot + 0.01)  # the trunk is widest at its foot
    lo, hi = base[0] - step, base[1] + step
    roof = _outline(eye, centre, _edges(sector_assemblies(data, "hozomon"), lambda a, p: True), lo, hi, step, 0.1)
    sky_ads = g.Assembly("sky", "sky-ads", "backdrop", (0.0, 0.0, 0.0), [ar_faces.sweep(s) for s in ar_faces.of("sky")])
    far = _outline(eye, centre, _edges(backdrop + [sky_ads], lambda a, p: a.name != "backdrop-skytree"), lo, hi, step,
                   1.0, reach)                        # #288: and the discs the sky adverts sweep turning
    shown, hiding = [], []
    for k in sorted(roof):
        line = min(roof[j][0] for j in (k - 1, k, k + 1) if j in roof)     # the roof's lowest, bin and neighbours
        span = _span_at(eye, centre, trunk, line)
        if span is None or not span[0] - step / 2 <= k * step <= span[1] + step / 2:
            continue                                  # no trunk above the roof at this bearing
        shown.append(k)
        if far.get(k, (-90.0, ""))[0] >= line:
            hiding.append((round(k * step, 1), far[k][1], round(far[k][0], 2), round(line, 2)))
    assert len(shown) * step > 2.0                    # the trunk does show above the roof, over 2 degrees wide
    assert not hiding, hiding                         # (bearing off the trunk, part, its top, the roof)


def test_far_scenery_keeps_the_tokyo_tower_corridor_open():
    # V7 (Spec 4.2): the layout keeps the corridor's buildings low; their roof fittings must not rise into it, nor the
    # discs the sky adverts sweep turning over their towers (#288).
    data = build_layout()
    eye = (TOWER_VIEW[0], PROMENADE_TOP + EYE, TOWER_VIEW[1])
    tower = next(item for item in data["backdrop"] if item["id"] == "tokyo-tower")
    tx, _, tz = tower["position"]
    reach = math.hypot(tx - eye[0], tz - eye[2]) - 40.0
    centre = bearing_from(TOWER_VIEW, tx, tz)
    parts = [p for a in sector_assemblies(data, "backdrop") if a.name != "backdrop-tokyo-tower" for p in a.parts]
    parts += [ar_faces.sweep(s) for s in ar_faces.of("sky")]
    assert _rising_into(eye, centre, 1.0, CORRIDOR_CLEAR_DEG + 0.5, reach, parts) == []


def _boxes(data):
    return {b["id"]: b for item in data["backdrop"] for b in item.get("boxes", [])}


def _own(data, bid):
    """A far box's own parts: its walls, cap and roof fittings, and a Rokku block's rooftop advert frame and posts."""
    return [p for a in sector_assemblies(data, "backdrop") for p in a.parts
            if (m := PART.match(p.name)) and m.group(1) == bid]


def test_sky_adverts_float_over_their_towers_facing_the_site():
    # #288 (Spec 4.5): the wave-2 adverts left their towers' walls for the sky over them. Each turns about the vertical
    # through its tower's middle, its lower edge SKY_CLEAR over the tower's highest point (its roof fittings), at the
    # creative frame's aspect (else the art stretches), with a face each way, the front first towards the site. One
    # left inside its tower or its fittings, stretched, or with a single face would show wrong with no error.
    data = build_layout()
    boxes = _boxes(data)
    sky = ar_faces.of("sky")
    assert [s.key for s in sky] == [f"sky-{bid}" for bid in SKY_ADS]
    for s in sky:
        b = boxes[s.key.removeprefix("sky-")]
        assert s.spin > 0 and s.parent == "Asakusa01_Backdrop", s.key
        assert s.origin[0] == pytest.approx((b["min"][0] + b["max"][0]) / 2), s.key
        assert s.origin[2] == pytest.approx((b["min"][2] + b["max"][2]) / 2), s.key
        assert math.isclose(s.width / s.height, CELL_SIZE[0] / CELL_SIZE[1], rel_tol=1e-9), s.key
        bottom = min(c[1] for q in ar_faces.world_faces(s) for c in q)
        assert bottom == pytest.approx(g.bounds(_own(data, b["id"]))[1][1] + SKY_CLEAR), s.key
        front, back = s.faces
        assert (back.yaw - front.yaw) % 360.0 == pytest.approx(180.0), s.key
        assert front.yaw == FACES[facing(b)][1], s.key


def test_rokku_adverts_stand_on_their_roofs_facing_the_site():
    # #288 (Spec 4.5): each Rokku block (layout ``led``, the side towards the site) shows its advert on its roof instead
    # of its wall: one face at the creative frame's aspect looking out of the roof's edge on that side, over the roof
    # and inside it, on a frame (``signage.billboard``'s shape) whose front it stands in front of and whose outline
    # holds it, at most ROKKU_EDGE_SHARE of that edge wide, its lower edge at least ROKKU_LIFT over the roof; the frame
    # and its posts cut into no roof fitting (rokku-4's plant room runs along its west edge: the screen rises over it).
    data = build_layout()
    boxes = _boxes(data)
    rokku = ar_faces.of("rokku")
    assert sorted(s.key for s in rokku) == sorted(bid for bid, b in boxes.items() if b.get("led"))
    for s in rokku:
        b = boxes[s.key]
        side = facing(b)
        assert b["led"] == side and s.parent == "Asakusa01_Backdrop", s.key
        (f,) = s.faces
        n = normal(f.yaw)
        assert f.yaw == FACES[side][1], s.key
        assert math.isclose(s.width / s.height, CELL_SIZE[0] / CELL_SIZE[1], rel_tol=1e-9), s.key
        along = 2 if side in "ew" else 0
        assert s.width <= ROKKU_EDGE_SHARE * (b["max"][along] - b["min"][along]) + 1e-9, s.key
        (lo, hi) = g.bounds(ar_faces.quads([s]))
        assert all(b["min"][k] <= lo[k] and hi[k] <= b["max"][k] for k in (0, 2)), s.key
        assert lo[1] >= b["max"][1] + ROKKU_LIFT - 1e-9, s.key
        own = _own(data, b["id"])
        flo, fhi = g.bounds([p for p in own if p.name.startswith(f"{b['id']}-frame-")])
        centre = [(flo[k] + fhi[k]) / 2 for k in range(3)]
        assert g.dot(g.sub(lo, centre), n) > abs(g.dot(g.sub(fhi, centre), n)), s.key      # in front of the frame
        assert flo[along] <= lo[along] and hi[along] <= fhi[along] and flo[1] <= lo[1] and hi[1] <= fhi[1], s.key
        fittings = [g.bounds([p]) for p in own if PART.match(p.name).group(2) in ("plant", "mast", "beacon",
                                                                                   "cooling", "tank")]
        for p in own:
            if PART.match(p.name).group(2) in ("frame", "post-0", "post-1"):
                plo, phi = g.bounds([p])
                for qlo, qhi in fittings:
                    assert not all(plo[k] < qhi[k] and qlo[k] < phi[k] for k in range(3)), p.name


def _world_boxes(data):
    """Names and world-space bounding boxes (lo, hi arrays) of every part of every sector but the traffic."""
    names, los, his = [], [], []
    for sector in SECTORS:
        if sector == "traffic":                       # moving objects: nobody is hidden behind them for good
            continue
        for a in sector_assemblies(data, sector):
            for p in a.parts:
                lo, hi = g.bounds([p])
                names.append(p.name)
                los.append([lo[i] + a.origin[i] for i in range(3)])
                his.append([hi[i] + a.origin[i] for i in range(3)])
    return np.array(names), np.array(los), np.array(his)


def test_every_giant_advert_is_seen_from_the_walkable_area():
    # The adverts are there to be seen from the site (the levee, the plaza, down Nakamise): from at least one of the
    # layout's viewpoints in front of each screen, the rays to its centre and its corners pass every part of the world
    # but its own tower. None stands in a view wedge (a box with headroom: V2's Sky Tree, V7's Tokyo Tower).
    # The rays are cast against the parts' bounding boxes, which over-approximate the buildings, so an unblocked ray
    # is really unblocked. The layout's occluders would not do: they under-approximate on purpose (they serve the
    # "every sightline is closed" test; the Hondo's core stops at 10.6 m of 30.1 m, the gates, pagoda and stalls are
    # none), which is how ring-a-078, hidden behind the Hondo's roof, slipped through. r13 決めたこと 3: the promenade is
    # walkable out to the lookouts, so its points count as well (決めたこと 13 re-hangs the adverts on towers north of
    # the river that they see). #288: the adverts are AR devices, the towers' floating over them (their front as it
    # first faces the site) and the Rokku blocks' on their roofs; the rays pass all but the box's own parts (its frame).
    data = build_layout()
    boxes = _boxes(data)
    names, los, his = _world_boxes(data)
    walkable = data["viewpoints"] + promenade_viewpoints()

    def seen(eye, t, keep):
        e = np.array(eye, dtype=float)
        d = np.array(t, dtype=float) - e
        dist = float(np.linalg.norm(d))
        d /= dist
        with np.errstate(divide="ignore", invalid="ignore"):
            inv = 1.0 / d
            a, b = (los[keep] - e) * inv, (his[keep] - e) * inv
        tmin = np.nanmax(np.minimum(a, b), axis=1)             # nan: the ray runs parallel to that slab (skipped)
        tmax = np.nanmin(np.maximum(a, b), axis=1)
        return not ((tmax >= np.maximum(tmin, 0.0)) & (tmin < dist - 0.5)).any()

    ads = ar_faces.of("rokku", "sky")
    assert len(ads) == len(SKY_ADS) + sum(1 for b in boxes.values() if b.get("led"))
    for s in ads:
        b = boxes[s.key.removeprefix("sky-")]
        assert "headroom" not in b, s.key
        nx, _, nz = normal(s.faces[0].yaw)
        corners = ar_faces.world_faces(s)[0]
        c = [sum(q[i] for q in corners) / 4 for i in range(3)]
        targets = [c] + [[c[i] + (q[i] - c[i]) * 0.8 for i in range(3)] for q in corners]
        targets = [[t[0] + nx * 0.1, t[1], t[2] + nz * 0.1] for t in targets]
        keep = ~np.char.startswith(names, f"{b['id']}-")
        fronts = [v for v in walkable if (v[0] - c[0]) * nx + (v[2] - c[2]) * nz > 0]
        assert any(all(seen(v, t, keep) for t in targets) for v in fronts), s.key


def test_the_sectors_build_without_pillow():
    # Blender's own Python has no Pillow. The first wave-2 build stopped every sector there: the backdrop imported
    # the advert drawing (sector_assemblies imports every sector module). Only the bakes may draw with Pillow.
    code = ("import sys; sys.modules['PIL'] = None\n"
            "from modeling.asakusa01.layout import build_layout\n"
            "from modeling.asakusa01.sectors import SECTORS, sector_assemblies\n"
            "assert any('-frame-' in p.name for a in sector_assemblies(build_layout(), 'backdrop') for p in a.parts)\n")
    subprocess.run([sys.executable, "-c", code], check=True, cwd=PROJECT_ROOT)


def _skytree():
    data = build_layout()
    sky = next(item for item in data["backdrop"] if item["id"] == "skytree")
    tree = next(a for a in sector_assemblies(data, "backdrop") if a.name == "backdrop-skytree")
    meta = json.loads((MESHY_DIR / SKYTREE_ASSET / "meta.json").read_text(encoding="utf-8"))
    return data, sky, tree, meta


def _footprint(tree, meta):
    """The model's bounds in plan, turned to its facing and moved to its spot: four (x, z) corners in the world."""
    spec = tree.meta["meshy"]
    (x0, y0, _), (x1, y1, _) = meta["bounds_m"]["min"], meta["bounds_m"]["max"]
    turn = math.radians(spec["facing"]) + math.pi
    out = []
    for bx, by in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        x, _, z = g.rotate_y((bx * spec["scale"], 0.0, by * spec["scale"]), turn)
        out.append((spec["position"][0] + x, spec["position"][2] + z))
    return out


def _overlap(a, b):
    """Separating axes: do two convex polygons in plan overlap (touching is not overlapping)?"""
    for poly in (a, b):
        for (x0, z0), (x1, z1) in zip(poly, poly[1:] + poly[:1]):
            n = (z1 - z0, x0 - x1)
            pa, pb = [n[0] * x + n[1] * z for x, z in a], [n[0] * x + n[1] * z for x, z in b]
            if max(pa) <= min(pb) or max(pb) <= min(pa):
                return False
    return True


def test_the_skytree_is_the_meshy_model_on_its_spot_facing_the_site():
    # #93: the Meshy model stands with its spire's axis on the layout's position (finish.py --pivot top put the origin
    # under it) and its front, the LED screens, turned to the site: the bearing from the tree to the origin.
    _, sky, tree, meta = _skytree()
    spec = tree.meta["meshy"]
    assert spec["asset"] == SKYTREE_ASSET and spec["position"] == [round(v, 4) for v in sky["position"]]
    x0, x1, y0, y1 = meta["outline"]["xy_m"][-1]
    assert abs(x0 + x1) / 2 < 1.0 and abs(y0 + y1) / 2 < 1.0
    back = bearing_from((sky["position"][0], sky["position"][2]), 0.0, 0.0)
    assert abs((spec["facing"] - back + 180.0) % 360.0 - 180.0) < 0.5


def test_the_skytree_base_is_as_wide_as_the_v2_wedge_assumes():
    # layout.skytree_limit keeps far buildings out of a wedge as wide as SKYTREE_BASE at the tree. The Meshy model is
    # squeezed across (finish.py --plan-scale) so its foot is that wide; finished evenly it would be 181 m.
    _, sky, tree, meta = _skytree()
    x0, x1, y0, y1 = meta["outline"]["xy_m"][0]
    foot = ((x1 - x0) + (y1 - y0)) / 2 * tree.meta["meshy"]["scale"]
    want = SKYTREE_BASE * sky["height"] / SKYTREE["height"]
    assert abs(foot - want) <= 0.05 * want, foot


def test_far_boxes_keep_clear_of_the_skytree():
    # The layout keeps far boxes 160 m off the tree's axis; the model's bounds, turned to its facing, must fit, or a far
    # building would cut into its decks or drone pads.
    data, _, tree, meta = _skytree()
    foot = _footprint(tree, meta)
    hits = [b["id"] for item in data["backdrop"] for b in item.get("boxes", [])
            if _overlap(foot, [(b["min"][0], b["min"][2]), (b["max"][0], b["min"][2]),
                               (b["max"][0], b["max"][2]), (b["min"][0], b["max"][2])])]
    assert not hits, hits


def test_riverfront_blocks_near_the_promenade_have_windows_and_a_roof():
    # r13a (決めたこと 3): riverfront blocks within X +-500 are mid-rises with a window facade and a roof slab, not a
    # single plain slab; farther ones stay slabs. Every block keeps its position.
    data = build_layout()
    assemblies = {a.name: a for a in sector_assemblies(data, "backdrop")}
    near = far = 0
    for gid in ("riverfront-w", "riverfront-e"):
        item = next(i for i in data["backdrop"] if i["id"] == gid)
        names = {p.name for p in assemblies[f"backdrop-{gid}"].parts}
        for b in item["boxes"]:
            has_cap = f"{b['id']}-cap" in names
            if abs((b["min"][0] + b["max"][0]) / 2) < RIVERFRONT_FINE_X:
                near += has_cap
                assert has_cap, b["id"]
            else:
                far += has_cap
    assert near >= 1 and far == 0


def test_far_building_tops_are_roofs_and_their_walls_keep_the_facade():
    # r13a (決めたこと 4): seen from the sky the facade's windows must not show on a rooftop. Every up-facing face of
    # a far building's box (a part named ...-body/-base/-stub-N and its -top) is far_roof; the walls stay as they were.
    data = build_layout()
    boxes = tops = 0
    for a in sector_assemblies(data, "backdrop"):
        for p in a.parts:
            if not re.search(r"-(body|base|stub-\d)$", p.name):
                continue
            boxes += 1
            if p.material == "far_roof":
                continue
            assert all(
                not all(abs(p.vertices[i][1] - p.vertices[f[0]][1]) < 1e-9 for i in f)
                or p.vertices[f[0]][1] == min(v[1] for v in p.vertices) for f in p.faces), p.name
            top = next(q for q in a.parts if q.name == f"{p.name}-top")
            tops += 1
            assert top.material == "far_roof" and len(top.faces) == 1
            assert {v[1] for v in top.vertices} == {max(v[1] for v in p.vertices)}
    assert boxes >= 100 and tops >= 100


# --------------------------------------------------------------------------- r13a (Spec 13.3 新宿インペリアルパーク; 決めたこと 6)


def _park_parts(data):
    """The park's ground, pond and tree assemblies by name, and its layout item."""
    item = next(i for i in data["backdrop"] if i["id"] == "park")
    return item, {a.name: a for a in sector_assemblies(data, "backdrop") if a.name.startswith("backdrop-park")}


def _faces_in_plan(m):
    """Each face of ``m`` as its polygon in plan (x, z) with its plan bounds."""
    out = []
    for f in m.faces:
        poly = [(m.vertices[i][0], m.vertices[i][2]) for i in f]
        xs, zs = [x for x, _ in poly], [z for _, z in poly]
        out.append((poly, (min(xs), max(xs), min(zs), max(zs))))
    return out


def _hits(poly, box, faces):
    """Does the convex polygon ``poly`` (plan bounds ``box``) overlap any of ``faces`` (from _faces_in_plan)?"""
    return any(box[0] < b[1] and b[0] < box[1] and box[2] < b[3] and b[2] < box[3] and _overlap(poly, f)
               for f, b in faces)


def _surface_y(faces3d, x, z):
    """Height at (x, z) of the up-facing sheet given as (3D polygon, plan bounds) pairs, or None off it."""
    for pts, (x0, x1, z0, z1) in faces3d:
        if not (x0 - 1e-9 <= x <= x1 + 1e-9 and z0 - 1e-9 <= z <= z1 + 1e-9):
            continue
        a = pts[0]
        for b, c in zip(pts[1:], pts[2:]):        # the fan the exporter triangulates the polygon into
            det = (b[2] - c[2]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[2] - c[2])
            if abs(det) < 1e-12:
                continue
            l1 = ((b[2] - c[2]) * (x - c[0]) + (c[0] - b[0]) * (z - c[2])) / det
            l2 = ((c[2] - a[2]) * (x - c[0]) + (a[0] - c[0]) * (z - c[2])) / det
            if min(l1, l2, 1 - l1 - l2) >= -1e-9:
                return l1 * a[1] + l2 * b[1] + (1 - l1 - l2) * c[1]
    return None


def test_the_pond_fits_its_range_under_the_lawn_and_over_the_ground():
    # The pond (its water, stone bank and stones) stays inside POND_X x POND_Z; its water is one level, POND_DROP under
    # the lawn at the shore, which meets the water's edge all round, and over the ground ring everywhere (no hole in
    # the ring).
    data = build_layout()
    _, parts = _park_parts(data)
    from modeling.asakusa01.layout import POND_DROP, POND_X, POND_Z, ring_height
    pond = {p.name: p for p in parts["backdrop-park-pond"].parts}
    for p in pond.values():
        for x, _, z in p.vertices:
            assert POND_X[0] <= x <= POND_X[1] and POND_Z[0] <= z <= POND_Z[1], (p.name, x, z)
    water = pond["pond-water"]
    (level,) = {y for _, y, _ in water.vertices}
    assert all(level >= ring_height(math.hypot(x, z)) + 0.05 for x, _, z in water.vertices)
    lawn = {(round(x, 6), round(z, 6)): y for x, y, z in next(p for p in parts["backdrop-park-ground"].parts
                                                              if p.material == "lawn").vertices}
    shore = [(round(x, 6), round(z, 6)) for x, _, z in water.vertices[1:]]       # the fan's rim, round its centre
    assert len(shore) > 40
    assert all(abs(lawn[s] - level - POND_DROP) < 1e-9 for s in shore)


def test_park_sheets_face_up_over_the_ground_ring():
    # The lawn, the paths, the water and the bank are single-sided sheets: every face looks up, and the lawn and paths
    # stand at least PARK_LAWN_LIFT over the ground ring (its undulation never dips into the ring).
    data = build_layout()
    _, parts = _park_parts(data)
    from modeling.asakusa01.layout import PARK_LAWN_LIFT, ring_height
    sheets = [(a, p) for a in parts.values() for p in a.parts if p.name in a.meta.get("sheets", ())
              and a.name in ("backdrop-park-ground", "backdrop-park-pond")]           # the trees are cards (below)
    assert {p.material for _, p in sheets} == {"lawn", "gravel", "pond", "kerb"}
    for a, p in sheets:
        assert all(g.face_normal([p.vertices[i] for i in f])[1] > 0.2 for f in p.faces), p.name
        if p.material in ("lawn", "gravel"):
            assert all(y >= ring_height(math.hypot(x, z)) + PARK_LAWN_LIFT - 1e-9 for x, y, z in p.vertices), p.name


def _quads(m):
    """Each face of a card mesh as (its plan segment's two ends, its bottom, its top)."""
    out = []
    for f in m.faces:
        pts = [(m.vertices[i][0], m.vertices[i][2]) for i in f]
        a, b = max(((p, q) for p in pts for q in pts), key=lambda pq: math.dist(*pq))
        ys = [m.vertices[i][1] for i in f]
        out.append((a, b, min(ys), max(ys)))
    return out


def _trunk(m, kind):
    """A crossed card's trunk: where its two quads cross in plan, and its picture's foot height."""
    (p0, p1, y0, y1), (q0, q1, _, _) = _quads(m)
    rx, rz, sx, sz = p1[0] - p0[0], p1[1] - p0[1], q1[0] - q0[0], q1[1] - q0[1]
    t = ((q0[0] - p0[0]) * sz - (q0[1] - p0[1]) * sx) / (rx * sz - rz * sx)
    return (p0[0] + t * rx, p0[1] + t * rz), y0 + cards.content(kind)[1] * (y1 - y0)


def _in_park(item, x, z, margin=0.0):
    park = [tuple(p) for p in item["polygon"]]
    return all(((x1 - x0) * (z - z0) - (z1 - z0) * (x - x0)) / math.dist((x0, z0), (x1, z1)) >= margin
               for (x0, z0), (x1, z1) in zip(park, park[1:] + park[:1]))


def _ring_inside(ring, p):
    inside = False
    for (ax, az), (bx, bz) in zip(ring, ring[1:] + ring[:1]):
        if (az > p[1]) != (bz > p[1]) and p[0] < ax + (bx - ax) * (p[1] - az) / (bz - az):
            inside = not inside
    return inside


def test_park_trees_stand_on_the_lawn_clear_of_the_pond_and_the_paths():
    # 決めたこと 12: every tree is two upright quads crossed at right angles through its trunk; its trunk stands off the
    # water, the shore's stones and the gravel (paths and the loop round the pond), a willow on the lawn between the
    # shore and the loop path and every other tree beyond the loop; its quads end inside the park; its foot is sunk a
    # little into the ground under it (never floating over it).
    data = build_layout()
    item, parts = _park_parts(data)
    kinds = {t["id"]: t["kind"] for t in item["trees"]}
    pond = {p.name: p for p in parts["backdrop-park-pond"].parts}
    water = _faces_in_plan(pond["pond-water"])
    stones = [([(lo[0], lo[2]), (hi[0], lo[2]), (hi[0], hi[2]), (lo[0], hi[2])], (lo[0], hi[0], lo[2], hi[2]))
              for lo, hi in (g.bounds([p]) for name, p in pond.items() if name.startswith("pond-stone"))]
    assert stones
    ground = {p.material: p for p in parts["backdrop-park-ground"].parts}
    gravel = _faces_in_plan(ground["gravel"])
    for poly, box in gravel:
        assert not _hits(poly, box, water), poly
    sheet = [([p.vertices[i] for i in f], b) for p in ground.values() for f, (_, b) in zip(p.faces, _faces_in_plan(p))]
    shore, (inner, outer) = item["pond"]["shore"], item["pond"]["loop"]
    trees = parts["backdrop-park-trees"].parts
    assert len(trees) == len(item["trees"]) >= 250
    for t in trees:
        n = [g.face_normal([t.vertices[i] for i in f]) for f in t.faces]
        assert len(n) == 2 and all(abs(v[1]) < 1e-9 for v in n) and abs(g.dot(*n)) < 1e-9, t.name
        (x, z), foot = _trunk(t, kinds[t.name])
        trunk = [(x - 1.0, z - 1.0), (x + 1.0, z - 1.0), (x + 1.0, z + 1.0), (x - 1.0, z + 1.0)]
        box = (x - 1.0, x + 1.0, z - 1.0, z + 1.0)
        assert not _hits(trunk, box, water) and not _hits(trunk, box, stones) and not _hits(trunk, box, gravel), t.name
        if kinds[t.name] == "willow":
            assert _ring_inside(inner, (x, z)) and not _ring_inside(shore, (x, z)), t.name
        else:
            assert not _ring_inside(outer, (x, z)), t.name
        for a, b, _, _ in _quads(t):
            assert _in_park(item, *a) and _in_park(item, *b), t.name
        y = _surface_y(sheet, x, z)
        assert y is not None and y - 1.0 <= foot < y, (t.name, x, z, foot, y)


def test_park_trees_have_their_catalogue_sizes_in_woods_and_on_open_lawn():
    # 決めたこと 12, Ruling 15 (a lush park): about 1,200 trees of the seven kinds at the catalogue's sizes (the picture's
    # height). Willows stand by the pond (30 or more, and nothing else inside the loop path). The trees stand in clumps
    # whose crowns overlap (most have a neighbour nearer than their two half widths, and three within 20 m); about 60%
    # of the lawn is wooded (a trunk within 20 m) and the rest open; round the pond the lawn is partly open.
    data = build_layout()
    item, parts = _park_parts(data)
    kinds = {t["id"]: t["kind"] for t in item["trees"]}
    trees = parts["backdrop-park-trees"].parts
    assert 1150 <= len(trees) <= 1250
    assert set(kinds.values()) == {"zelkova", "ginkgo", "camphor", "black-pine", "sakura", "momiji", "willow"}
    trunks, halves = [], []
    for t in trees:
        kind = kinds[t.name]
        (cx0, cy0, cx1, cy1) = cards.content(kind)
        _, lo, hi = cards.CARDS[kind].size
        for a, b, y0, y1 in _quads(t):
            assert lo - 1e-6 <= (cy1 - cy0) * (y1 - y0) <= hi + 1e-6, (t.name, kind)
        trunks.append(_trunk(t, kind)[0])
        halves.append((cx1 - cx0) * math.dist(a, b) / 2)
    outer = item["pond"]["loop"][1]
    near = [k for k, t in zip(kinds.values(), trunks) if _ring_inside(outer, t)]
    assert len(near) >= 30 and set(near) == {"willow"}
    xz, half = np.array(trunks), np.array(halves)
    gaps = np.hypot(xz[:, None, 0] - xz[None, :, 0], xz[:, None, 1] - xz[None, :, 1])
    np.fill_diagonal(gaps, np.inf)
    overlap = (gaps < half[:, None] + half[None, :]).any(axis=1).mean()
    grouped = ((gaps < 20.0).sum(axis=1) >= 3).mean()
    assert overlap >= 0.7 and grouped >= 0.65, (overlap, grouped)
    x0, x1 = item["polygon"][0][0], item["polygon"][1][0]
    points = np.array([(x, z) for x in np.arange(x0, x1, 20.0) for z in np.arange(80.0, 1250.0, 20.0)
                       if _in_park(item, x, z, 20.0) and not _ring_inside(outer, (x, z))])
    nearest = np.hypot(points[:, None, 0] - xz[None, :, 0], points[:, None, 1] - xz[None, :, 1]).min(axis=1)
    wooded = (nearest <= 20.0).mean()
    assert 0.5 <= wooded <= 0.7, wooded
    by_pond = np.array([min(math.dist(p, q) for q in outer) < 50.0 for p in points])
    assert 0.25 <= (nearest[by_pond] > 20.0).mean() <= 0.85
    print(f"park woods: {wooded:.2f} of the lawn has a trunk within 20 m; crowns overlap for {overlap:.2f}")


def test_park_cards_budget():
    # Ruling 15: the park's trees and treeline have their own budget line (outside the old backdrop's 50k).
    data = build_layout()
    report = resource_report([a for a in sector_assemblies(data, "backdrop") if a.name in PARK_CARDS], "backdrop")
    print("park cards triangles", report["triangles"], report["triangles_per_object"])
    assert report["triangles"] <= 6_000


def _from_site(p):
    """Angle (degrees) of a point in plan seen from SITE_CENTRE, from due north, positive to the east."""
    return math.degrees(math.atan2(p[0] - SITE_CENTRE[0], p[1] - SITE_CENTRE[1]))


def test_park_treeline_lines_the_south_and_north_edges_facing_the_site():
    # 決めたこと 12: single upright cards of the treeline, 20-30 m (the picture), facing the site's centre but turned at
    # most PARK_LINE_TURN off square to their edge (Ruling 15), both ends inside the park. Seen from the site's centre,
    # the strips along the avenue's walk and along the north edge run from the park's west corner to its east corner
    # (but for its last metres) without a gap, but where a path leaves the park through it or where V7's corridor to
    # Tokyo Tower passes (a strip there may be left out).
    data = build_layout()
    item, parts = _park_parts(data)
    tower = next(i for i in data["backdrop"] if i["id"] == "tokyo-tower")["position"]
    corridor = bearing_from(TOWER_VIEW, tower[0], tower[2])
    strips = parts["backdrop-park-treeline"].parts
    assert strips and len(strips) == len(item["treeline"])
    _, lo, hi = cards.CARDS["park-treeline"].size
    (_, cy0, _, cy1) = cards.content("park-treeline")
    edges = {"south": [], "north": []}
    for m in strips:
        (a, b, y0, y1), = _quads(m)
        assert lo - 1e-6 <= (cy1 - cy0) * (y1 - y0) <= hi + 1e-6, m.name
        assert _in_park(item, *a, 1.0) and _in_park(item, *b, 1.0), m.name
        n = g.face_normal([m.vertices[i] for i in m.faces[0]])
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        assert abs(n[1]) < 1e-9
        facing = math.degrees(math.atan2(n[0], n[2]))
        south = mid[1] - (AVENUE_Z0 + AVENUE_SLOPE * mid[0] + AVENUE_HALF * AVENUE_ACROSS) < 60.0
        assert south or 1250.0 - mid[1] < 30.0, m.name
        face = line_face("south" if south else "north")              # square to the edge, towards the site
        to_site = (bearing_from(mid, *SITE_CENTRE) - face + 180.0) % 360.0 - 180.0
        turn = (facing - face + 180.0) % 360.0 - 180.0
        assert abs(turn - max(-PARK_LINE_TURN, min(PARK_LINE_TURN, to_site))) < 0.5, (m.name, turn, to_site)
        edges["south" if south else "north"].append(sorted((a, b), key=_from_site))
    (sw, se, ne, nw) = [tuple(p) for p in item["polygon"]]
    for edge, (west, east) in (("south", (sw, se)), ("north", (nw, ne))):
        spans = sorted(edges[edge], key=lambda ab: _from_site(ab[0]))
        assert len(spans) >= 15
        reach, gaps = (west, west), []
        for a, b in spans:
            if _from_site(a) > _from_site(reach[1]):
                gaps.append((reach[1], a))
            if _from_site(b) > _from_site(reach[1]):
                reach = (a, b)
        if _from_site(east) > _from_site(reach[1]):
            gaps.append((reach[1], east))
        for a, b in gaps:
            m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            path = min(min(math.dist(m, q) for q in path) for path in item["paths"])
            off = [(bearing_from(TOWER_VIEW, *e) - corridor + 180.0) % 360.0 - 180.0 for e in (a, b)]
            view = 0.0 if min(off) <= 0.0 <= max(off) else min(map(abs, off))       # the gap's nearest bearing
            corner = (a in (west, east) or b in (west, east)) and math.dist(a, b) < 25.0   # short of the corner
            assert corner or path < 40.0 or view < CORRIDOR_HALF_DEG + 1.0, (edge, a, b, path, view)


def test_park_rim_towers_are_high_rises():
    # 決めたこと 6: the rim's towers are built like the other high-rises (window bands, a roof cap, roof fittings), not
    # as one plain slab each.
    data = build_layout()
    names = {p.name for a in sector_assemblies(data, "backdrop") if a.name == "backdrop-park-rim" for p in a.parts}
    rim = next(i for i in data["backdrop"] if i["id"] == "park-rim")["boxes"]
    assert rim and all(f"{b['id']}-cap" in names for b in rim)


def test_arcologies_stand_behind_tokyo_tower_facing_the_site():
    # 決めたこと 16 (Ruling 21 widened the bearings to 285-330 for the taller cards): seven cards in one mesh far to the
    # north-west at 2,250-2,450 m, none within 2 degrees
    # of Tokyo Tower's bearing (the tower stays readable in front), Iwayato in the middle, each as high as its
    # catalogue says with its foot 5 m under the ground ring and its front turned to the site's centre; the old
    # central skyline is gone.
    from modeling.asakusa01 import layout
    data = build_layout()
    assert not any(i["kind"] == "central" for i in data["backdrop"])
    tower = next(i for i in data["backdrop"] if i["id"] == "tokyo-tower")
    tower_bearing = bearing_from((0.0, 0.0), tower["position"][0], tower["position"][2])
    asm, = [a for a in sector_assemblies(data, "backdrop") if a.name == "backdrop-arcology"]
    assert [p.material for p in asm.parts] == ["arcology_a"] * 7
    bearings = {}
    for p in asm.parts:
        (a, b, y0, y1), = _quads(p)
        name = p.name.removeprefix("arcology-")
        c = next(c for i in data["backdrop"] if i["kind"] == "arcology" for c in i["cards"]
                             if c["id"] == p.name)
        bearings[name] = bearing_from((0.0, 0.0), c["x"], c["z"])
        d = math.hypot(c["x"], c["z"])
        assert 285.0 <= bearings[name] <= 330.0 and 2250.0 <= d <= 2450.0, name
        assert abs(bearings[name] - tower_bearing) >= 2.0, name
        cy0, cy1 = cards.content(name)[1::2]
        foot, top = y0 + cy0 * (y1 - y0), y0 + cy1 * (y1 - y0)
        assert top - foot == pytest.approx(cards.CARDS[name].size[1], abs=0.01), name
        assert foot == pytest.approx(layout.ring_height(d) - 5.0, abs=0.01), name
        n = g.face_normal([p.vertices[i] for i in p.faces[0]])
        assert math.degrees(math.atan2(n[0], n[2])) % 360.0 == pytest.approx(
            bearing_from((c["x"], c["z"]), *SITE_CENTRE), abs=0.01), name
    assert set(bearings) == set(cards.ATLASES["arcology-a"])
    assert abs(bearings["iwayato"] - 310.0) <= 2.0
    assert max(cards.CARDS[n].size[1] for n in bearings) == cards.CARDS["iwayato"].size[1]


def test_no_arcology_reaches_within_a_degree_of_tokyo_tower_from_the_walkable_site():
    # Task 14 review (final fix): the tower stays readable in front of the arcologies: no arcology's picture reaches
    # within 1 degree of the tower's bearing, seen from any viewpoint of the site or the promenade (Heiron's edge did).
    data = build_layout()
    tower = next(i for i in data["backdrop"] if i["id"] == "tokyo-tower")
    arcs = next(i for i in data["backdrop"] if i["kind"] == "arcology")["cards"]
    for v in data["viewpoints"] + promenade_viewpoints():
        eye = (v[0], v[2])
        towards = bearing_from(eye, tower["position"][0], tower["position"][2])
        for c in arcs:
            w = cards.extent(c["kind"], c["size"])[0]
            a = math.radians(c["yaw"])
            ends = [bearing_from(eye, c["x"] - s * math.cos(a) * w / 2, c["z"] + s * math.sin(a) * w / 2) for s in (-1, 1)]
            off = [(b - towards + 180.0) % 360.0 - 180.0 for b in ends]
            assert min(off) >= 1.0 or max(off) <= -1.0, (c["id"], v, off)


def test_the_ground_west_of_the_north_road_and_the_park_is_built_up():
    # Ruling 20 (final fix): once the old park went, the ground between the north road and the park's west edge and
    # the rings west of them (``layout.WEST_INFILL``) read as bare from the air. Low blocks on a stream of their own
    # (``west-infill``) cover it: every 40 x 40 m cell of it off the north road and its verge (paved, not bare) meets a
    # far box in plan, and the new blocks are at least 15 m high (the Tokyo Tower corridor's limit allows that where it
    # crosses them).
    from modeling.asakusa01 import layout
    data = build_layout()
    (x0, x1), (z0, z1) = layout.WEST_INFILL
    road = data["roadway"]["north_road"]
    road_x0, road_z1 = road["x"][0] - layout.ROAD_VERGE, road["z"][1] + layout.ROAD_VERGE
    boxes = [b for item in data["backdrop"] for b in item.get("boxes", [])]
    bare = []
    for i in range(math.ceil((x1 - x0) / 40.0)):
        for j in range(math.ceil((z1 - z0) / 40.0)):
            cx0, cz0 = x0 + 40.0 * i, z0 + 40.0 * j
            cx1, cz1 = min(cx0 + 40.0, x1), min(cz0 + 40.0, z1)
            if cz1 <= road_z1:
                cx1 = min(cx1, road_x0)                            # the cell's part west of the road
            if cx1 > cx0 and not any(b["min"][0] < cx1 and cx0 < b["max"][0] and b["min"][2] < cz1 and cz0 < b["max"][2]
                                     for b in boxes):
                bare.append((cx0, cz0))
    assert not bare, bare
    infill = next(item for item in data["backdrop"] if item["id"] == "west-infill")["boxes"]
    assert infill and all(b["max"][1] - b["min"][1] >= 15.0 for b in infill)
