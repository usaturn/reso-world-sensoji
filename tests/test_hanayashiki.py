"""Sector ``hanayashiki`` (r13 決めたこと 10, Task 8): Hanayashiki stands in its lot on the ground, its tower and coaster
rise as the layout plans them over the deck, its signs face the site, the drum's sign shows over the precinct's east
buildings from the site's viewpoints (Ruling 12/14), it keeps clear of the precinct's outer buildings, the Rokku blocks
and the air lanes, camera ``east`` sees its tower and coaster, and it stays in its budget."""
import math
from collections import Counter
from functools import cache

import numpy as np
import pytest

from modeling.asakusa01 import cards
from modeling.asakusa01 import geometry as g
from modeling.asakusa01 import hanayashiki as hana
from modeling.asakusa01 import layout
from modeling.asakusa01.materials import MATERIALS
from modeling.asakusa01.sectors import SECTORS, resource_report, sector_assemblies
from tests.air_lanes import MARGIN, lane_hits, sweep, traffic
from tests.test_wa import _paired_edges


@cache
def _data():
    data = layout.build_layout()
    return data, sector_assemblies(data, "hanayashiki")


def _d():
    return _data()[0]["hanayashiki"]


def _parts(*assemblies):
    return [p for a in _data()[1] if not assemblies or a.name in assemblies for p in a.parts]


def _part(name):
    return next(p for p in _parts() if p.name == name)


def _plan_overlap(lo, hi, lo2, hi2, margin=0.0):
    return all(lo[k] < hi2[k] + margin and lo2[k] < hi[k] + margin for k in (0, 2))


def test_it_stands_in_its_lot_on_the_ground():
    d = _d()
    (x0, x1), (z0, z1) = d["lot"]["x"], d["lot"]["z"]
    for a in _data()[1]:
        lo, hi = g.bounds(a.parts)
        assert x0 <= lo[0] and hi[0] <= x1 and z0 <= lo[2] and hi[2] <= z1, a.name
        assert lo[1] >= d["footing"] - 1e-6, a.name                       # nothing sunk deeper than the footing
        if a.name not in ("hanayashiki-podium", "hanayashiki-signs"):     # the tower, coaster and rides: on the deck
            assert d["deck"] - 0.15 <= lo[1] <= d["deck"] + 0.15, a.name
    lowest = min(layout.ring_height(math.hypot(x, z)) for x in (x0, x1) for z in (z0, z1))
    for p in _parts("hanayashiki-podium"):
        if p.name == "storey1" or p.name.startswith("flight0-") and not p.name.startswith("flight0-handrail"):
            assert g.bounds([p])[0][1] < lowest - 0.05, p.name             # no gap under the podium or its stair
    deck = g.bounds([_part("deck")])
    assert abs(deck[1][1] - d["deck"]) < 1e-6                           # the paving is the deck's top
    for k, s in enumerate(d["storeys"]):                                 # each storey steps back on the west and south
        lo, hi = g.bounds([_part(f"storey{k + 1}")])
        assert (lo[0], lo[2], hi[0], hi[2]) == (s["x"][0], s["z"][0], s["x"][1], s["z"][1])
        if k:
            prev = d["storeys"][k - 1]
            assert s["x"][0] > prev["x"][0] and s["z"][0] > prev["z"][0] and s["top"] > prev["top"]


def test_tower_rises_its_column_and_carries_the_drum():
    d = _d()
    t, deck = d["tower"], d["deck"]
    lo, hi = g.bounds([_part("tower-column")])
    assert abs(hi[1] - (deck + t["column"])) < 0.06 and lo[1] <= deck
    assert abs((hi[0] - lo[0]) / 2 - t["radius"]) < 0.01
    lo, hi = g.bounds([_part("tower-drum")])
    assert abs(lo[1] - (deck + t["column"])) < 1e-6 and abs(hi[1] - lo[1] - t["drum"]["height"]) < 1e-6
    assert abs((hi[0] - lo[0]) / 2 - t["drum"]["radius"]) < 0.01 and abs((lo[0] + hi[0]) / 2 - t["x"]) < 1e-6
    funnel = g.bounds([_part("tower-funnel")])
    assert funnel[1][1] <= lo[1] + 1e-6 and funnel[0][1] < lo[1] - 1.0        # the funnel carries the drum's underside


def _turn_radius(a, b, c):
    """Radius of the circle through three points in plan (infinite on a straight)."""
    a, b, c = (a[0], a[2]), (b[0], b[2]), (c[0], c[2])
    area = abs((b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])) / 2
    return math.dist(a, b) * math.dist(b, c) * math.dist(a, c) / (4 * area) if area > 1e-9 else math.inf


def test_coaster_is_a_smooth_loop_over_the_deck_between_its_rises_clear_of_the_tower():
    # Ruling 14: one closed loop turning on radii of 8 m and more, 6-18 m over the deck, clear of the tower.
    d = _d()
    path, deck, (low, high) = d["coaster"]["path"], d["deck"], d["coaster"]["rise"]
    steps = [math.dist(a, b) for a, b in zip(path, path[1:] + path[:1])]
    assert max(steps) < 3.0                                              # one closed loop, no jumps
    n = len(path)
    assert min(_turn_radius(path[i - 1], path[i], path[(i + 1) % n]) for i in range(n)) >= 8.0
    t = d["tower"]
    reach = max(math.hypot(v[0] - t["x"], v[2] - t["z"]) for p in _parts("hanayashiki-tower")
                if p.name.startswith(("tower-column", "tower-helix")) for v in p.vertices)
    assert min(math.hypot(p[0] - t["x"], p[2] - t["z"]) for p in path) > reach + hana.GAUGE / 2 + 3.0
    rises = [p[1] - deck for p in path]
    assert low - 1e-6 <= min(rises) and max(rises) <= high + 1e-6
    assert max(rises) - min(rises) > (high - low) / 2                    # it climbs and drops
    s = d["storeys"][-1]
    assert all(s["x"][0] < p[0] < s["x"][1] and s["z"][0] < p[2] < s["z"][1] for p in path)
    for name in ("coaster-rail-l", "coaster-rail-r"):                    # the rails follow the path's heights
        lo, hi = g.bounds([_part(name)])
        assert lo[1] >= deck + low - hana.RAIL_R - 1e-6 and hi[1] <= deck + high + hana.RAIL_R + 1e-6


def test_coaster_supports_stand_on_the_deck_clear_of_the_rides():
    d = _d()
    s, deck = d["storeys"][-1], d["deck"]
    feet = [g.bounds([p]) for p in _parts("hanayashiki-coaster") if p.name.startswith("coaster-foot")]
    legs = [g.bounds([p]) for p in _parts("hanayashiki-coaster") if p.name.startswith("coaster-leg")]
    assert len(feet) == len(legs) >= len(d["coaster"]["path"]) // hana.SUPPORT_EVERY // 2
    for lo, hi in feet:
        assert s["x"][0] <= lo[0] and hi[0] <= s["x"][1] and s["z"][0] <= lo[2] and hi[2] <= s["z"][1]
        assert lo[1] <= deck + 1e-6
    others = [g.bounds([p]) for p in _parts() if not p.name.startswith(("coaster-", "deck", "rail-", "storey"))
              and g.bounds([p])[1][1] > deck + 0.2]
    for lo, hi in feet + legs:
        assert not any(_plan_overlap(lo, hi, lo2, hi2, 0.5) for lo2, hi2 in others)
    under = hana.SPINE[0] + hana.SPINE[1] + 0.5                          # the spine's underside, and a little room
    for p in _parts():                                                   # nothing on the deck reaches into the track
        if p.name.startswith(("coaster-", "deck", "storey", "rail-")):
            continue
        lo, hi = g.bounds([p])
        near = [q for q in d["coaster"]["path"]
                if lo[0] - 1.5 <= q[0] <= hi[0] + 1.5 and lo[2] - 1.5 <= q[2] <= hi[2] + 1.5]
        assert all(hi[1] < q[1] - under or lo[1] > q[1] + 2.0 for q in near), p.name


def _card_axes(m):
    """The card's normal and the UV gradients in the world: where U and V grow on its front face."""
    front = max(m.faces, key=lambda f: g.dot(g.face_normal([m.vertices[i] for i in f]), (-1.0, 0.0, 0.0)))
    n = g.face_normal([m.vertices[i] for i in front])
    pts = {m.uv[i]: m.vertices[i] for i in front}
    (u0, v0), (u1, v1) = min(pts), max(pts)
    return n, g.sub(pts[(u1, v0)], pts[(u0, v0)]), g.sub(pts[(u0, v1)], pts[(u0, v0)])


def test_signs_face_the_site_and_read_from_it():
    site = (0.0, (layout.SITE_Z0 + layout.SITE_Z1) / 2)
    cards = [p for p in _parts("hanayashiki-signs") if p.material == hana.SIGN]
    assert len(cards) == len(hana.SIGN_CELLS)
    for m in cards:
        n, du, dv = _card_axes(m)
        lo, hi = g.bounds([m])
        to_site = g.norm((site[0] - (lo[0] + hi[0]) / 2, 0.0, site[1] - (lo[2] + hi[2]) / 2))
        assert n[0] < -0.99 and g.dot(n, to_site) > math.cos(math.radians(30.0)), m.name
        assert du[2] < -0.5 and abs(du[1]) < 1e-6 and dv[1] > 0.5, m.name   # left to right (north to south), upright
    t = _d()["tower"]
    band = _part("tower-sign0")                                          # the drum's first 「花やしき」, towards the site
    outer = [(v, uv) for v, uv in zip(band.vertices, band.uv) if math.hypot(v[0] - t["x"], v[2] - t["z"]) >
             t["drum"]["radius"] + hana.SIGN_BAND[1] - 1e-6]
    middle = sorted(outer, key=lambda e: abs(e[1][0] - sum(uv[0] for _, uv in outer) / len(outer)))[0][0]
    out = g.norm((middle[0] - t["x"], 0.0, middle[2] - t["z"]))
    to_site = g.norm((site[0] - t["x"], 0.0, site[1] - t["z"]))
    assert g.dot(out, to_site) > math.cos(math.radians(3.0))           # its middle faces the site's middle
    bottom = min(w[1] for w, _ in outer)
    facing = math.atan2(to_site[0], -to_site[2])                         # arc angles run from south towards east
    ring = sorted((uv[0], (math.atan2(v[0] - t["x"], -(v[2] - t["z"])) - facing + math.pi) % math.tau - math.pi)
                  for v, uv in outer if v[1] == bottom)
    assert ring[0][1] < ring[-1][1]           # U grows with the angle from south towards east: left to right outside


def test_the_pictures_stand_in_the_lot_facing_the_site_upright_and_clear_of_the_rides():
    # r13 決めたこと 15: the storefront on the haunted house's west wall, the neon pandas on the deck's west edge and over
    # its entrance: inside the lot, turned towards the site, read from the site unmirrored, clear of the coaster's
    # track, the tower and the rides (and the panda over the entrance does not block the stair's landing).
    d = _d()
    site = layout.HANA_FACES
    quads = {p.name: p for p in _parts("hanayashiki-deco") if p.material == "hana_deco"}
    assert set(quads) == {"deco-haunted", "deco-panda-big", "deco-panda-gate"}
    (lx0, lx1), (lz0, lz1) = d["lot"]["x"], d["lot"]["z"]
    for name, m in quads.items():
        n, du, dv = _card_axes(m)
        lo, hi = g.bounds([m])
        assert lx0 <= lo[0] and hi[0] <= lx1 and lz0 <= lo[2] and hi[2] <= lz1, name
        to_site = g.norm((site[0] - (lo[0] + hi[0]) / 2, 0.0, site[1] - (lo[2] + hi[2]) / 2))
        assert n[0] < -0.5 and g.dot(n, to_site) > math.cos(math.radians(30.0)), name       # west, towards the site
        assert du[2] < -0.5 and abs(du[1]) < 1e-6 and dv[1] > 0.5, name                     # north to south, upright
        assert lo[1] >= d["deck"] - 0.3, name                                   # (a slot margin under the foot)
    lo, hi = g.bounds([quads["deco-haunted"]])
    assert hi[2] - lo[2] == pytest.approx(12.0, abs=0.6)
    (hx0, _), (hz0, hz1) = d["haunted"]["x"], d["haunted"]["z"]
    assert lo[0] < hx0 and lo[2] >= hz0 - 0.5 and hi[2] <= hz1 + 0.5                        # in front of its west wall
    lo, hi = g.bounds([quads["deco-panda-big"]])
    assert hi[1] - lo[1] == pytest.approx(cards.quad_size("panda-neon", 8.0)[1])
    path = [(q[0], q[2]) for q in d["coaster"]["path"]]
    t = d["tower"]
    boxes = [("tower", (t["x"] - hana.PLINTH[0], t["x"] + hana.PLINTH[0], t["z"] - hana.PLINTH[0],
                        t["z"] + hana.PLINTH[0]))] + [b for b in hana.keepouts(d) if b[0] != "haunted"]
    for name, m in quads.items():
        lo, hi = g.bounds([m])
        assert min(math.dist(((lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2), q) for q in path) > 6.0, name
        if name != "deco-haunted":
            for what, box in boxes:
                assert hana._plan_gap((lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2, box) > 4.0, (name, what)
    la, lb = hana._landing(d, len(d["flights"]) - 1)
    lo, hi = g.bounds([quads["deco-panda-gate"]])
    assert la < (lo[2] + hi[2]) / 2 < lb and lo[1] >= d["deck"] + 2.4          # over the landing, above head height


def test_the_big_panda_shows_a_dark_back_from_behind():
    # Final review M-7: the picture is single-sided (``hana_deco``), so from behind or above it vanished and left two
    # bare posts. A dark quad just behind it, as large as the picture, faces away from the site: seen from behind, the
    # panda is a sign's back on its posts; from the front it is culled and the picture reads as before.
    c = next(c for c in _d()["deco"] if c["id"] == "deco-panda-big")
    back = _part("panda-back")
    a = math.radians(c["yaw"])
    front, right = (math.sin(a), 0.0, math.cos(a)), (-math.cos(a), 0.0, math.sin(a))     # as ``cards.ends`` turns them
    n = g.face_normal([back.vertices[i] for i in back.faces[0]])
    assert len(back.faces) == 1 and g.dot(n, front) < -0.99
    spec = MATERIALS[back.material]
    assert max(spec.base_color) < 0.1 and not spec.emission and not spec.image                 # dark, unlit by itself
    w, h = cards.extent(c["kind"], c["size"])
    rel = [(v[0] - c["x"], v[1], v[2] - c["z"]) for v in back.vertices]
    assert all(-0.1 < g.dot(r, front) < 0.0 for r in rel)                      # just behind the picture's plane
    across = [g.dot(r, right) for r in rel]
    assert min(across) <= -w / 2 + 1e-6 and max(across) >= w / 2 - 1e-6            # as wide as the picture
    assert min(v[1] for v in rel) <= c["bottom"] + 1e-6 and max(v[1] for v in rel) >= c["bottom"] + h - 1e-6


def test_keeps_clear_of_the_outer_buildings_the_rokku_blocks_and_the_far_boxes():
    data = _data()[0]
    keep = [m for m in data["masses"] if m["id"].startswith("outer-")]
    keep += [b for item in data["backdrop"] for b in item.get("boxes", [])]
    assert any(b["id"].startswith("rokku-") for b in keep)
    for p in _parts():
        lo, hi = g.bounds([p])
        assert not [b["id"] for b in keep if _plan_overlap(lo, hi, b["min"], b["max"], 1.0)], p.name


def test_air_lanes_keep_clear_of_it():
    parts = [(p.name, p, *g.bounds([p])) for p in _parts()]
    for hub in traffic("airlane"):
        r1, r2, y1, y2 = sweep(hub)
        axis = (hub.origin[0], hub.origin[2])
        assert lane_hits(axis, r1 - MARGIN, r2 + MARGIN, y1 - MARGIN, y2 + MARGIN, parts) == [], hub.name


def test_the_drums_sign_shows_over_the_east_buildings_from_the_site():
    # Ruling 12/14: from at least five of the site's viewpoints a ray reaches the drum's upper half on the side facing
    # the viewpoint, inside the first sign's arc, past every other sector's triangles.
    d = _d()
    t = d["tower"]
    top, radius = d["deck"] + t["column"] + t["drum"]["height"], t["drum"]["radius"] + hana.SIGN_BAND[1]
    band = _part("tower-sign0")
    angles = [math.atan2(v[0] - t["x"], -(v[2] - t["z"])) for v in band.vertices]
    centre = math.atan2(t["faces"][0] - t["x"], -(t["faces"][1] - t["z"]))
    half = max(abs((a - centre + math.pi) % math.tau - math.pi) for a in angles)
    seen = []
    for v in _data()[0]["viewpoints"]:
        a = math.atan2(v[0] - t["x"], -(v[2] - t["z"]))
        if abs((a - centre + math.pi) % math.tau - math.pi) > half:
            continue                                                     # it sees the drum, not the sign's face
        face = (t["x"] + (radius + 0.05) * math.sin(a), t["z"] - (radius + 0.05) * math.cos(a))
        if any(not _blocked(v, (face[0], top - dy, face[1])) for dy in (1.0, 2.0, 3.0)):
            seen.append(v)
    print("drum sign seen from", len(seen), seen)
    assert len(seen) >= 5


@cache
def _world():
    """Every other sector's triangles (world space) with each part's bounds, for the camera's rays."""
    data = _data()[0]
    out = []
    for s in SECTORS:
        if s in ("traffic", "hanayashiki"):
            continue
        for a in sector_assemblies(data, s):
            for p in a.parts:
                v = np.array(p.vertices) + np.array(a.origin)
                tris = np.array([[v[f[0]], v[f[k]], v[f[k + 1]]] for f in p.faces for k in range(1, len(f) - 1)])
                out.append((v.min(axis=0), v.max(axis=0), tris))
    return np.array([lo for lo, _, _ in out]), np.array([hi for _, hi, _ in out]), [t for _, _, t in out]


def _blocked(eye, target):
    """Does the segment from ``eye`` to ``target`` cross a triangle of another sector (Moller-Trumbore on the parts
    whose bounds it crosses)?"""
    los, his, tris = _world()
    e, d = np.array(eye, float), np.array(target, float) - np.array(eye, float)
    with np.errstate(divide="ignore", invalid="ignore"):
        a, b = (los - e) / d, (his - e) / d
    tmin, tmax = np.nanmax(np.minimum(a, b), axis=1), np.nanmin(np.maximum(a, b), axis=1)
    for i in np.nonzero((tmax >= np.maximum(tmin, 0.0)) & (tmin < 1.0))[0]:
        v0, v1, v2 = tris[i][:, 0], tris[i][:, 1], tris[i][:, 2]
        e1, e2 = v1 - v0, v2 - v0
        h = np.cross(d, e2)
        det = (e1 * h).sum(axis=1)
        ok = np.abs(det) > 1e-12
        f = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
        s = e - v0
        u = f * (s * h).sum(axis=1)
        q = np.cross(s, e1)
        w = f * (q * d).sum(axis=1)
        t = f * (e2 * q).sum(axis=1)
        if (ok & (u >= 0) & (w >= 0) & (u + w <= 1) & (t > 1e-6) & (t < 1.0 - 1e-6)).any():
            return True
    return False


def test_camera_east_sees_the_tower_and_the_coaster_over_the_outer_buildings():
    data = _data()[0]
    cam, d = data["cameras"]["east"], _d()
    eye = cam["position"]
    forward = g.norm(g.sub(cam["target"], eye))
    right = g.norm(g.cross((0.0, 1.0, 0.0), forward))
    up = g.cross(forward, right)
    f = cam["height"] / 2 / math.tan(math.radians(cam["fieldOfView"] / 2))      # vertical field of view
    t = d["tower"]
    top = d["deck"] + t["column"]
    drum = [(t["x"] - t["drum"]["radius"] - 0.2, top + dy, t["z"] + dz)            # the west face of the drum's sign
            for dy in (1.5, 3.0, 4.5) for dz in (-2.0, 0.0, 2.0)]
    track = d["coaster"]["path"][::6]
    for p in drum + track:
        v = g.sub(p, eye)
        depth = g.dot(v, forward)
        x, y = g.dot(v, right) / depth * f, g.dot(v, up) / depth * f
        assert depth > 0 and abs(x) < cam["width"] / 2 and abs(y) < cam["height"] / 2, p     # in the frame
    assert not any(_blocked(eye, p) for p in drum)                       # the drum's sign over the outer buildings
    assert sum(not _blocked(eye, p) for p in track) >= 0.9 * len(track)  # and most of the coaster


def _open_below():
    return set(next(a for a in _data()[1] if a.name == "hanayashiki-podium").meta["open_below"])


def test_solid_parts_are_closed_and_outward():
    skip = _open_below() | {"panda-back"}                 # checked below and with the deco
    for p in _parts():
        if p.material == "hana_deco" or p.name in skip:
            continue                                  # the pictures are single quads (checked with the deco below)
        assert g.signed_volume(p) > 0, p.name
        assert _paired_edges(p), p.name


def test_podium_parts_leave_out_only_undersides_nobody_sees():
    # Ruling 19 (final review M-1): the storeys, the deck's paving, the parapets and the stairs' treads and landings have
    # no downward face. Each is a box open only at its bottom, and that bottom lies under the ground or on the top of
    # another podium part whose plan covers it.
    d = _d()
    (x0, x1), (z0, z1) = d["lot"]["x"], d["lot"]["z"]
    lowest = min(layout.ring_height(math.hypot(x, z)) for x in (x0, x1) for z in (z0, z1))
    podium = {p.name: p for p in _parts("hanayashiki-podium")}
    opened = _open_below()
    assert {"storey1", "storey2", "storey3", "deck", "flight0-landing"} <= opened
    for name in opened:
        p = podium[name]
        lo, hi = g.bounds([p])
        assert all(g.face_normal([p.vertices[i] for i in f])[1] > -0.5 for f in p.faces), name
        edges = Counter((f[i], f[(i + 1) % len(f)]) for f in p.faces for i in range(len(f)))
        rim = [(a, b) for (a, b), n in edges.items() if n != 1 or edges[(b, a)] != 1]
        assert rim and all(abs(p.vertices[v][1] - lo[1]) < 1e-9 for e in rim for v in e), name     # open at its foot only
        on = [q for q in podium.values() if q is not p and abs(g.bounds([q])[1][1] - lo[1]) < 1e-6
              and all(g.bounds([q])[0][k] <= lo[k] + 1e-6 and hi[k] <= g.bounds([q])[1][k] + 1e-6 for k in (0, 2))]
        assert lo[1] < lowest - 0.05 or on, name


def test_triangles_stay_in_the_budget():
    report = resource_report(_data()[1], "hanayashiki")
    print("hanayashiki triangles", report["triangles"], report["triangles_per_object"])
    assert report["triangles"] <= 25_000
