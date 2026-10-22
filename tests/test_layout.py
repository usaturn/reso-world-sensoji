import copy
import json
import math
from collections import deque

import pytest

from modeling.asakusa01 import layout
from modeling.asakusa01.layout import (FAR_FRACTION, GROUND_TOP, PROMENADE_END_X, PROMENADE_TOP, SITE_Z0, SITE_Z1,
                                       STEP_RISE, build_layout, place_far, ring_height, sightline_failures,
                                       validate_layout)


def test_layout_is_deterministic_and_valid():
    a, b = build_layout(), build_layout()
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
    assert validate_layout(a) == []


def test_validate_catches_overlap_narrow_street_and_backdrop_in_river():
    data = build_layout()
    broken = copy.deepcopy(data)
    row = next(m for m in broken["masses"] if m["id"] == "shops-e1")
    row["min"][0] = 2.0                                   # street 5.5 m wide
    northbank = next(item for item in broken["backdrop"] if item["id"] == "northbank")
    river_box = northbank["boxes"][0]                      # a north-bank block moved into the river
    river_box["min"][2], river_box["max"][2] = -100.0, -80.0
    broken["masses"].append(dict(next(m for m in broken["masses"] if m["id"] == "pagoda"), id="pagoda-copy"))
    issues = validate_layout(broken)
    assert any("street narrower" in i for i in issues)
    assert any("stands in the river" in i for i in issues)
    assert any("pagoda-copy overlaps pagoda" in i or "pagoda overlaps pagoda-copy" in i for i in issues)


def test_place_far_keeps_bearing_and_angular_size_when_view_distance_is_short():
    full = place_far(22.0, 1400.0, 1268.0, None)
    assert full["distance"] == 1400.0 and full["height"] == 1268.0
    near = place_far(22.0, 1400.0, 1268.0, 1000.0)
    assert near["distance"] == FAR_FRACTION * 1000.0
    assert abs(near["height"] / near["distance"] - 1268.0 / 1400.0) < 1e-3
    assert abs(near["position"][0] / near["position"][2] - full["position"][0] / full["position"][2]) < 1e-3


def test_ground_ring_rises_far_out():
    assert ring_height(100.0) == ring_height(0.0)
    assert ring_height(2500.0) > ring_height(1000.0) > ring_height(200.0)


def test_every_sightline_is_closed():
    # Spec 8.1: every ray at the horizon and 3 degrees over it meets an occluder inside the ground ring, so the ground
    # disc's edge never shows. r13 Ruling 16: across the river the user asked for a low slum under open sky; there a
    # ray 3 degrees up may see sky, but only where the horizon ray first meets the slum or the forest (``open_sky``,
    # test_a_raised_ray_may_see_sky_only_over_an_open_sky_horizon).
    assert sightline_failures(build_layout()) == []


def test_sightline_check_detects_an_open_side():
    data = build_layout()
    data["occluders"] = [o for o in data["occluders"] if not o["id"].startswith(("river-vista-", "outer-e"))]
    assert sightline_failures(data)


def test_a_raised_ray_may_see_sky_only_over_an_open_sky_horizon():
    # r13 Ruling 16. Four 5 m walls 100 m round an eye 2 m up: every ray 3 degrees up passes over them (7.2 m there).
    # Only the south wall is marked open_sky (a low skyline meant to stand under open sky), so only its raised ray may
    # stay open; the horizon rays must still be closed everywhere.
    def wall(wid, x0, x1, z0, z1, top=5.0, **extra):
        return {"id": wid, "min": [x0, 0.0, z0], "max": [x1, top, z1], **extra}

    def failed(occluders):
        data = {"viewpoints": [[0.0, 2.0, 0.0]], "ground_radius": 2500.0, "occluders": occluders}
        return {(f["az"], f["el"]) for f in sightline_failures(data, step_deg=90)}

    north, east, west = wall("n", -200, 200, 100, 110), wall("e", 100, 110, -200, 200), wall("w", -110, -100, -200, 200)
    south = wall("s", -200, 200, -110, -100, open_sky=True)
    assert failed([north, east, west, south]) == {(0, 3.0), (90, 3.0), (270, 3.0)}
    # A plain low wall in front of the open-sky one is what the horizon ray meets first: the raised ray must be closed.
    assert failed([north, east, west, south, wall("s-front", -200, 200, -95, -90)]) == {(0, 3.0), (90, 3.0), (180, 3.0),
                                                                                        (270, 3.0)}
    # No horizon south: nothing excuses the raised ray either.
    assert failed([north, east, west]) == {(0, 3.0), (90, 3.0), (180, 0.0), (180, 3.0), (270, 3.0)}
    # An open-sky wall beyond the ground ring does not close the horizon.
    assert (180, 3.0) in failed([north, east, west, wall("s-far", -9000, 9000, -2700, -2690, open_sky=True)])


def test_the_horizon_across_the_river_has_no_gap():
    # r13 決めたこと 13: south of the river the slum and the forest close the horizon from the walkable site and the
    # promenade at every degree, not only at the full check's 5-degree steps (a row of cards must not leave a slit).
    data = build_layout()
    data["viewpoints"] = data["viewpoints"] + layout.promenade_viewpoints()
    failures = [(f["view"], f["az"]) for f in sightline_failures(data, step_deg=1, elevations=(0.0,))
                if 95 <= f["az"] <= 265]
    assert failures == []


def test_levee_steps_rise_one_step_at_a_time_from_the_street():
    data = build_layout()
    treads = sorted(data["levee"]["treads"], key=lambda t: t["max"][1])
    fronts = [t["max"][2] for t in treads]          # street side of each tread (north = +Z)
    assert fronts == sorted(fronts, reverse=True) and len(set(fronts)) == len(fronts)
    tops = [GROUND_TOP] + [t["max"][1] for t in treads] + [PROMENADE_TOP]
    assert all(abs((b - a) - STEP_RISE) < 1e-9 for a, b in zip(tops, tops[1:]))
    ground = next(c for c in data["colliders"] if c["id"] == "col-site-ground")
    assert abs(ground["center"][1] + ground["size"][1] / 2 - GROUND_TOP) < 1e-9


WALKABLE = ("col-site-ground", "col-promenade", "col-levee-step-", "col-hondo-step-", "col-hondo-porch")


def _reachable_outside(data, cell=0.25, radius=0.25, bounds=(-60.0, 60.0, -20.0, 160.0)):
    """Flood fill from the spawn over collider footprints; return the reached cells outside the site."""
    x0, x1, z0, z1 = bounds
    nx, nz = int((x1 - x0) / cell), int((z1 - z0) / cell)
    blocked = bytearray(nx * nz)
    for c in data["colliders"]:
        if c["id"].startswith(WALKABLE):
            continue
        (cx, _, cz), (sx, _, sz) = c["center"], c["size"]
        i0, i1 = max(0, int((cx - sx / 2 - radius - x0) / cell)), min(nx - 1, int((cx + sx / 2 + radius - x0) / cell))
        j0, j1 = max(0, int((cz - sz / 2 - radius - z0) / cell)), min(nz - 1, int((cz + sz / 2 + radius - z0) / cell))
        for i in range(i0, i1 + 1):
            for j in range(j0, j1 + 1):
                blocked[i * nz + j] = 1
    start = (int(-x0 / cell), int(-z0 / cell))
    seen = bytearray(nx * nz)
    seen[start[0] * nz + start[1]] = 1
    queue, outside = deque([start]), []
    while queue:
        i, j = queue.popleft()
        x, z = x0 + (i + 0.5) * cell, z0 + (j + 0.5) * cell
        if abs(x) > PROMENADE_END_X + 1.0 or z < SITE_Z0 or z > SITE_Z1:
            outside.append((x, z))
            continue
        for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if 0 <= a < nx and 0 <= b < nz and not seen[a * nz + b] and not blocked[a * nz + b]:
                seen[a * nz + b] = 1
                queue.append((a, b))
    return outside


def test_visitors_cannot_walk_out_of_the_site():
    # r13a: the promenade is walkable from the west bridge's end to the same distance east (X +-438), so the fill covers it;
    # the lookout rails at both ends and the fence along its north edge must keep everyone on it.
    assert _reachable_outside(build_layout(), bounds=(-460.0, 460.0, -20.0, 160.0)) == []


def test_promenade_is_clear_to_walk_from_end_to_end():
    # A 2 m lane down the middle of the promenade meets no blocking collider between the two lookouts, and the walkable
    # collider and the parapet reach both lookouts.
    data = build_layout()
    end = PROMENADE_END_X
    lane = (-end + 1.0, end - 1.0, -13.0, -11.0)
    for c in data["colliders"]:
        (cx, _, cz), (sx, _, sz) = c["center"], c["size"]
        if c["id"].startswith(WALKABLE) or c["id"] == "col-parapet":
            continue
        assert not (cx - sx / 2 < lane[1] and cx + sx / 2 > lane[0] and cz - sz / 2 < lane[3] and cz + sz / 2 > lane[2]), c["id"]
    for cid in ("col-promenade", "col-parapet"):
        c = next(c for c in data["colliders"] if c["id"] == cid)
        assert c["center"][0] - c["size"][0] / 2 == pytest.approx(-end)
        assert c["center"][0] + c["size"][0] / 2 == pytest.approx(end)


def test_every_sightline_is_closed_from_along_the_promenade():
    # r13a: from the promenade out to both lookouts (kept out of ``viewpoints`` so the forest's face-on test ignores them).
    data = build_layout()
    data["viewpoints"] = layout.promenade_viewpoints()
    assert {round(abs(v[0])) for v in data["viewpoints"]} == {100, 250, 436}
    assert sightline_failures(data) == []


def test_each_placement_group_draws_from_its_own_stream(monkeypatch):
    # Stage-1 review I-3: one shared stream meant that touching the site re-rolled the whole backdrop.
    from modeling.asakusa01 import layout
    base = build_layout()
    real = layout.stream

    def greedy(name):
        rng = real(name)
        if name == "back-w":
            rng.random()                       # the west back buildings now draw one extra number
        return rng

    monkeypatch.setattr(layout, "stream", greedy)
    moved = build_layout()
    assert moved["backdrop"] == base["backdrop"]
    assert [m for m in moved["masses"] if not m["id"].startswith("back-w")] == \
        [m for m in base["masses"] if not m["id"].startswith("back-w")]
    assert [m for m in moved["masses"] if m["id"].startswith("back-w")] != \
        [m for m in base["masses"] if m["id"].startswith("back-w")]


def test_tokyo_tower_shows_through_the_corridor():
    # V7 (Spec 4.2): above the low buildings of the corridor, nothing stands between the west end of
    # the promenade and the tower.
    import math
    from modeling.asakusa01.layout import CORRIDOR_CLEAR_DEG, EYE, TOWER_VIEW, bearing_from, ray_hit_distance
    data = build_layout()
    tower = next(item for item in data["backdrop"] if item["id"] == "tokyo-tower")
    eye = (TOWER_VIEW[0], PROMENADE_TOP + EYE, TOWER_VIEW[1])
    tx, _, tz = tower["position"]
    reach = math.hypot(tx - eye[0], tz - eye[2]) - 40.0
    centre = bearing_from(TOWER_VIEW, tx, tz)
    others = [o for o in data["occluders"] if o["id"] != "tokyo-tower-legs"]
    for off in (-1.0, 0.0, 1.0):
        for el in (CORRIDOR_CLEAR_DEG + 0.5, 6.0, 8.0):
            a, e = math.radians(centre + off), math.radians(el)
            d = (math.cos(e) * math.sin(a), math.sin(e), math.cos(e) * math.cos(a))
            hits = [t for o in others if (t := ray_hit_distance(eye, d, o["min"], o["max"])) is not None]
            assert not hits or min(hits) > reach, (off, el, min(hits))


def test_gate_opening_follows_the_gate_centre():
    # The passage is measured from the gate's own centre, not from x = 0 (stage-1 hand-over).
    import pytest
    from modeling.asakusa01 import layout
    data = build_layout()
    gate = next(m for m in data["masses"] if m["id"] == "gate-hozomon")
    gate["min"][0] += 3.0
    gate["max"][0] += 3.0
    hw = gate["opening"]["half_width"]
    cols = {c["id"]: c for c in layout._colliders(data["masses"], data["levee"])}
    west, east = cols["col-gate-hozomon-w"], cols["col-gate-hozomon-e"]
    assert west["center"][0] + west["size"][0] / 2 == pytest.approx(3.0 - hw)
    assert east["center"][0] - east["size"][0] / 2 == pytest.approx(3.0 + hw)
    data["viewpoints"].append([3.0 + hw - 0.5, GROUND_TOP + 1.6, 99.0])     # inside the moved passage
    data["viewpoints"].append([3.0 - hw - 0.5, GROUND_TOP + 1.6, 99.0])     # inside the west pier
    issues = validate_layout(data)
    assert not any(f"[{3.0 + hw - 0.5}," in i for i in issues)
    assert any(f"[{3.0 - hw - 0.5}," in i and "gate-hozomon" in i for i in issues)


def test_validate_catches_overlapping_far_boxes_and_boxes_on_the_park():
    data = build_layout()
    ring = next(item for item in data["backdrop"] if item["id"] == "ring-a")["boxes"]
    ring[1]["min"], ring[1]["max"] = list(ring[0]["min"]), list(ring[0]["max"])    # stacked on its neighbour
    lost, road = next(item for item in data["backdrop"] if item["id"] == "northbank")["boxes"][:2]
    lost["min"][0], lost["max"][0], lost["min"][2], lost["max"][2] = -5.0, 5.0, 895.0, 905.0     # r13a: in the park
    road["min"][0], road["max"][0], road["min"][2], road["max"][2] = 495.0, 505.0, 495.0, 505.0  # on the avenue
    issues = validate_layout(data)
    assert any("overlaps" in i and ring[0]["id"] in i and ring[1]["id"] in i for i in issues)
    assert f"{lost['id']} stands on the park" in issues
    assert f"{road['id']} stands on the avenue" in issues


def test_settle_cuts_a_later_far_box_back_or_leaves_it_out():
    # Stage 6: a later box is cut back to the face of an earlier one along the smaller overlap; one that would
    # keep less than half of itself, or stands on the park, is left out. Earlier groups are never touched.
    from modeling.asakusa01.layout import FAR_PRIORITY, _box, _settle
    groups = {name: [] for name in FAR_PRIORITY}
    first = _box("first", "building", 0.0, 40.0, 0.0, 40.0, 0.0, 100.0)
    groups["ring-a"] = [first]
    groups["ring-b"] = [_box("cut", "building", 30.0, 70.0, 5.0, 35.0, 0.0, 50.0),
                        _box("inside", "building", 5.0, 35.0, 5.0, 35.0, 0.0, 50.0)]
    groups["slum"] = [_box("park", "building", 500.0, 520.0, 500.0, 520.0, 0.0, 20.0)]
    _settle(groups, (510.0, 510.0, 20.0))
    assert groups["ring-a"] == [_box("first", "building", 0.0, 40.0, 0.0, 40.0, 0.0, 100.0)]
    assert groups["ring-b"] == [_box("cut", "building", 40.0, 70.0, 5.0, 35.0, 0.0, 50.0)]
    assert groups["slum"] == []


# --------------------------------------------------------------------------- r11 (Spec 12.3, 12.7)


def test_kaminarimon_dori_is_a_two_lane_road_with_a_crosswalk_at_the_gate():
    data = layout.build_layout()
    road = data["roadway"]
    assert road["street"]["z"] == [-8.0, -2.0]
    gate = next(m for m in data["masses"] if m["id"] == "gate-kaminarimon")
    half = gate["opening"]["half_width"]
    assert road["crosswalk"]["x"][0] <= -half and half <= road["crosswalk"]["x"][1]
    assert all(abs(x) >= road["crosswalk"]["x"][1] + 0.5 for x, _ in road["bollards"])
    room = next(m for m in data["masses"] if m["id"] == layout.KERB_CAR)
    assert -8.0 < room["min"][2] and room["max"][2] <= -2.0 and -2.0 - room["max"][2] < 0.3


def test_forest_clears_the_slum_and_ring_from_its_footprint():
    data = layout.build_layout()
    fx, fz = data["forest"]["footprint"]["x"], data["forest"]["footprint"]["z"]
    south_x = data["roadway"]["south_road"]["x"][0]
    for group in data["backdrop"]:
        for b in group.get("boxes", []):
            assert b["max"][0] <= fx[0] or b["min"][0] >= fx[1] or b["max"][2] <= fz[0] or b["min"][2] >= fz[1], b["id"]
            if group["id"] == "slum":     # Mayoigamori (the forest) is east of the south road, the town west of it
                assert (b["min"][0] + b["max"][0]) / 2 <= south_x, b["id"]


def test_roads_through_the_backdrop_are_clear_of_far_boxes():
    data = layout.build_layout()
    far = data["roadway"]["far"]
    strips = [(data["roadway"]["south_road"]["x"], data["roadway"]["south_road"]["z"]),
              (data["roadway"]["north_road"]["x"], data["roadway"]["north_road"]["z"]),
              *((xs, [far["south_walk"][0], far["north_walk"][1]]) for xs in far["x"])]
    for g in data["backdrop"]:
        for b in g.get("boxes", []):
            for (x0, x1), (z0, z1) in strips:
                assert b["max"][0] <= x0 - 1.9 or b["min"][0] >= x1 + 1.9 or b["max"][2] <= z0 or b["min"][2] >= z1, b["id"]


def test_every_forest_card_faces_the_site():
    data = layout.build_layout()
    cx, cz = data["forest"]["centre"]
    for c in data["forest"]["cards"]:
        nx, nz = math.sin(math.radians(c["yaw"])), math.cos(math.radians(c["yaw"]))
        d = math.hypot(cx - c["x"], cz - c["z"])
        assert (nx * (cx - c["x"]) + nz * (cz - c["z"])) / d > math.cos(math.radians(1)), c["id"]


def test_forest_cards_are_seen_nearly_face_on_from_the_walkable_site():
    data = layout.build_layout()
    for c in data["forest"]["cards"]:
        for vx, _, vz in data["viewpoints"]:
            nx, nz = math.sin(math.radians(c["yaw"])), math.cos(math.radians(c["yaw"]))
            d = math.hypot(vx - c["x"], vz - c["z"])
            assert (nx * (vx - c["x"]) + nz * (vz - c["z"])) / d > math.cos(math.radians(20)), (c["id"], vx, vz)


def test_neighbouring_forest_cards_differ():
    # Each row on its own (Task 3 review #3: the bank's ground flowers once ran four stapelia in a row). r12 Ruling 1:
    # the rows overlap and are drawn one after another, so r11's extra rule over a layer's X order is gone.
    cards = layout.build_layout()["forest"]["cards"]
    for name in sorted({c["row"] for c in cards}):
        row = sorted((c for c in cards if c["row"] == name), key=lambda c: c["x"])
        assert len(row) > 1 and all(a["kind"] != b["kind"] for a, b in zip(row, row[1:])), name


R11_CARDS = 157                    # the r11 forest's card count; r12 makes it denser


def _plan_ends(c):
    """A card's west and east ends in plan (it stands across its yaw)."""
    ux, uz = math.cos(math.radians(c["yaw"])), -math.sin(math.radians(c["yaw"]))
    return [(c["x"] + s * c["width"] * ux, c["z"] + s * c["width"] * uz) for s in (-0.5, 0.5)]


def test_forest_rows_overlap_from_west_to_east():
    # r12 決めたこと 5: every row runs from the footprint's west edge to its east edge (its first and last card end
    # within one card's width of them), placed west to east, each card over the one before it (their centres closer in
    # plan than half their two widths). A row leaves a gap only where none of its cards could be seen face on from the
    # site even at the back of its band (Spec 12.7); the layer's other rows close it (the next test). Layer 4 overlaps
    # by its angle from the site instead (test_layer_four_closes_the_forest_from_every_viewpoint).
    data = layout.build_layout()
    cards, views = data["forest"]["cards"], data["viewpoints"]
    fx0, fx1 = data["forest"]["footprint"]["x"]
    assert len(cards) > R11_CARDS
    assert {c["row"] for c in cards} == set(layout.FOREST_ROWS) | {"l4"}
    for name in layout.FOREST_ROWS:
        row = [c for c in cards if c["row"] == name]
        assert [c["x"] for c in row] == sorted(c["x"] for c in row), name
        # r13: the cards that would reach into Yarol's lot at the west end are dropped, so the row starts one card's
        # width from the lot's east edge at the latest
        assert _plan_ends(row[0])[0][0] - max(fx0, layout.YAROL_LOT[0][1]) <= row[0]["width"], name
        assert fx1 - _plan_ends(row[-1])[1][0] <= row[-1]["width"], name
        for a, b in zip(row, row[1:]):
            if math.dist((a["x"], a["z"]), (b["x"], b["z"])) < (a["width"] + b["width"]) / 2:
                continue
            back = layout.FOREST_ROWS[name][1][0]            # the band's south edge
            xs = [a["x"] + (b["x"] - a["x"]) * k / 40 for k in range(41)]
            assert any(layout._turn(x, back, views) > layout.CARD_FACE_ON_DEG for x in xs), (name, a["id"], b["id"])


def test_each_forest_layer_leaves_no_gap_seen_from_the_site():
    # r12: seen from SITE_CENTRE, the cards of each layer together cover the forest from their west end to their east
    # end without a gap (a row may skip a slot, above; another row of the layer stands in front of or behind it).
    data = layout.build_layout()
    cx, cz = data["forest"]["centre"]
    for layer in (1, 2, 3):
        spans = sorted(sorted(math.atan2(x - cx, cz - z) for x, z in _plan_ends(c))
                       for c in data["forest"]["cards"] if c["layer"] == layer)
        reach = spans[0][1]
        for lo, hi in spans[1:]:
            assert lo < reach, (layer, round(math.degrees(reach), 3), round(math.degrees(lo), 3))
            reach = max(reach, hi)


def test_treeline_strips_keep_their_bands():
    # r12 Ruling 4: a treeline strip keeps its depth in its row's band (it shrinks to fit the footprint rather than
    # move north), so every layer-4 strip stands south of every layer-3 band.
    cards = layout.build_layout()["forest"]["cards"]
    bands = {name: band for name, (layer, band, _) in layout.FOREST_ROWS.items() if layer == 3}
    bands["l4"] = layout.FOREST_L4_Z
    strips = [c for c in cards if c["layer"] >= 3]
    assert {c["row"] for c in strips} == set(bands)
    for c in strips:
        assert bands[c["row"]][0] <= c["z"] <= bands[c["row"]][1], (c["id"], c["z"])
    assert max(c["z"] for c in strips if c["layer"] == 4) < min(lo for name, (lo, _) in bands.items() if name != "l4")


def test_forest_cards_stand_inside_the_footprint():
    # Spec 12.7: every card, both ends of it in plan (turned to its yaw), stays inside the forest's footprint.
    data = layout.build_layout()
    (fx0, fx1), (fz0, fz1) = data["forest"]["footprint"]["x"], data["forest"]["footprint"]["z"]
    assert data["forest"]["cards"]
    for c in data["forest"]["cards"]:
        ux, uz = math.cos(math.radians(c["yaw"])), -math.sin(math.radians(c["yaw"]))     # along the card
        for s in (-0.5, 0.5):
            x, z = c["x"] + s * c["width"] * ux, c["z"] + s * c["width"] * uz
            assert fx0 - 1e-6 <= x <= fx1 + 1e-6 and fz0 - 1e-6 <= z <= fz1 + 1e-6, (c["id"], round(x, 2), round(z, 2))


def test_far_boxes_on_a_strip_are_cut_to_its_near_side_or_left_out():
    # r11 (決めたこと 6, 8): the south road and the riverside road clear the far boxes on them the way _settle does: a
    # box is cut back to the strip's side nearer its centre, or left out when less than half of it or 8 m would remain.
    from modeling.asakusa01.layout import _box, _clear_x_strip, _cut_front

    def box(bid, x0, x1, z0, z1):
        return _box(bid, "building", x0, x1, z0, z1, 0.0, 30.0)

    kept = _clear_x_strip([box("west", -500.0, -455.0, -300.0, -260.0),      # 38 of 45 m stay west of the strip
                           box("east", -445.0, -420.0, -300.0, -260.0),      # 18 of 25 m stay east of it
                           box("half", -480.0, -455.0, -300.0, -260.0),      # 18 of 25 m stay, 8 m or more ...
                           box("thin", -466.0, -452.0, -300.0, -260.0),      # ... but only 4 of 14 m here
                           box("short", -470.0, -456.0, -300.0, -260.0),     # 8 of 14 m: over half, not under 8 m
                           box("small", -469.0, -456.0, -300.0, -260.0),     # 7 of 13 m: over half, under 8 m
                           box("north", -470.0, -430.0, -140.0, -100.0),     # off the strip along Z
                           box("beside", -480.0, -462.0, -300.0, -260.0)],   # touching the strip is clear of it
                          -462.0, -438.0, -760.0, -150.0)
    got = {b["id"]: (b["min"][0], b["max"][0]) for b in kept}
    assert got == {"west": (-500.0, -462.0), "east": (-438.0, -420.0), "half": (-480.0, -462.0),
                   "short": (-470.0, -462.0), "north": (-470.0, -430.0), "beside": (-480.0, -462.0)}
    kept = _cut_front([box("deep", 0.0, 20.0, -5.0, 20.0), box("shallow", 0.0, 20.0, -5.0, 8.0),
                       box("back", 0.0, 20.0, 3.0, 20.0)], 1.0)
    assert {b["id"]: (b["min"][2], b["max"][2]) for b in kept} == {"deep": (1.0, 20.0), "back": (3.0, 20.0)}


def test_layer_four_closes_the_forest_from_every_viewpoint():
    # 決めたこと 10 (層 4 は隙間なく): from each viewpoint, every layer-4 card overlaps the next one in azimuth, and they
    # span the footprint from its west edge to its east edge.
    data = layout.build_layout()
    cards = [c for c in data["forest"]["cards"] if c["layer"] == 4]
    (fx0, fx1) = data["forest"]["footprint"]["x"]
    ends = []
    for c in cards:
        ux, uz = math.cos(math.radians(c["yaw"])), -math.sin(math.radians(c["yaw"]))
        ends.append([(c["x"] + s * c["width"] * ux, c["z"] + s * c["width"] * uz) for s in (-0.5, 0.5)])
    assert min(x for e in ends for x, _ in e) < fx0 + 1.0 and max(x for e in ends for x, _ in e) > fx1 - 1.0
    for vx, _, vz in data["viewpoints"]:
        spans = sorted(sorted(math.degrees(math.atan2(x - vx, vz - z)) for x, z in e) for e in ends)
        gaps = [round(b[0] - a[1], 3) for a, b in zip(spans, spans[1:])]
        assert all(g < 0.0 for g in gaps), ((vx, vz), gaps)


# --------------------------------------------------------------------------- r13a (Spec 13.3 北の道路・新宿インペリアルパーク)


def _item(data, iid):
    return next(item for item in data["backdrop"] if item["id"] == iid)


def _convex_overlap(a, b):
    """Separating axes: do two convex polygons in plan overlap (touching, within 1 um, is not overlapping)?"""
    for poly in (a, b):
        for (x0, z0), (x1, z1) in zip(poly, poly[1:] + poly[:1]):
            n = (z1 - z0, x0 - x1)
            pa, pb = [n[0] * x + n[1] * z for x, z in a], [n[0] * x + n[1] * z for x, z in b]
            if max(pa) <= min(pb) + 1e-6 or max(pb) <= min(pa) + 1e-6:
                return False
    return True


def _plan(b):
    (x0, _, z0), (x1, _, z1) = b["min"], b["max"]
    return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]


def _avenue_band(avenue, half):
    """The avenue's band ``half`` metres either side of its centre line, its ends square to X."""
    (x0, x1), k = avenue["x"], math.hypot(1.0, avenue["slope"])

    def z(x, off):
        return avenue["z0"] + avenue["slope"] * x + off * k
    return [(x0, z(x0, -half)), (x1, z(x1, -half)), (x1, z(x1, half)), (x0, z(x0, half))]


def test_far_boxes_keep_off_the_avenue_and_the_park():
    # r13a (決めたこと 5, 6): no far box of any group stands on the avenue's band (AVENUE_CLEAR either side of its centre
    # line) or in the park, which reaches from the avenue's north walk to its north edge.
    data = build_layout()
    band = _avenue_band(data["roadway"]["avenue"], layout.AVENUE_CLEAR)
    park = [tuple(p) for p in _item(data, "park")["polygon"]]
    boxes = [b for item in data["backdrop"] for b in item.get("boxes", [])]
    assert boxes
    assert [b["id"] for b in boxes if _convex_overlap(band, _plan(b)) or _convex_overlap(park, _plan(b))] == []


def test_clearing_the_avenue_and_the_park_leaves_every_other_far_box_as_it_was(monkeypatch):
    # 決めたこと 9 (Spec 13.2): the boxes are cleared after they are generated and settled, so every box off the band and
    # the park is the box generated without the clearing. Ruling 3: a box across the park's edge is cut back to the edge
    # (inside its old footprint) or left out; a box on the band is left out.
    data = build_layout()
    monkeypatch.setattr(layout, "_clear_avenue_and_park", lambda boxes: boxes)
    raw = build_layout()
    band = _avenue_band(data["roadway"]["avenue"], layout.AVENUE_CLEAR)
    park = [tuple(p) for p in _item(data, "park")["polygon"]]
    kept = {b["id"]: b for item in data["backdrop"] for b in item.get("boxes", [])}
    raw_boxes = [b for item in raw["backdrop"] for b in item.get("boxes", [])]
    assert set(kept) < {b["id"] for b in raw_boxes}
    trimmed = 0
    for b in raw_boxes:
        on_band, on_park = _convex_overlap(band, _plan(b)), _convex_overlap(park, _plan(b))
        if not (on_band or on_park):
            assert kept.get(b["id"]) == b, b["id"]
        elif b["id"] in kept:
            k = kept[b["id"]]
            assert not on_band, b["id"]
            assert all(b["min"][i] <= k["min"][i] and k["max"][i] <= b["max"][i] for i in (0, 2)), b["id"]
            assert _plan(k) != _plan(b), b["id"]
            trimmed += 1
    assert trimmed >= 1


def test_far_boxes_close_the_north_over_the_park():
    # Ruling 4: with the park cleared, the north is closed by the park's rim (and by the high-rises beyond the park's
    # corners). At eye height the site's own buildings close the north whatever stands beyond the park, so this casts
    # the sightline rays from every viewpoint and the promenade's against the far boxes alone. Ruling 8: Oka Dojo's wall
    # and main hall stand with them; Ruling 9: the rim's column west of the park closes the park's north-west corner.
    data = build_layout()
    far = {b["id"] for item in data["backdrop"] for b in item.get("boxes", [])}
    far |= {o["id"] for o in data["dojo"]["occluders"]}
    data["occluders"] = [o for o in data["occluders"] if o["id"] in far]
    data["viewpoints"] = data["viewpoints"] + layout.promenade_viewpoints()
    assert [f for f in sightline_failures(data) if f["az"] >= 300 or f["az"] <= 60] == []


def test_park_rim_keeps_off_the_skytree_and_under_the_view_limits():
    # 決めたこと 6, Ruling 2: the rim's towers (those behind the Sky Tree too) keep SKYTREE_KEEP off its axis, like every
    # far box, and stay under the V2 (Sky Tree over the Hozomon) and V7 (Tokyo Tower corridor) height limits.
    data = build_layout()
    rim = _item(data, "park-rim")["boxes"]
    sky, tower = _item(data, "skytree"), _item(data, "tokyo-tower")
    sx, sz = sky["position"][0], sky["position"][2]
    limits = (layout.corridor_limit(layout.bearing_from(layout.TOWER_VIEW, tower["position"][0], tower["position"][2])),
              layout.skytree_limit(sky, data["masses"]))
    assert rim
    for b in rim:
        nx, nz = min(max(sx, b["min"][0]), b["max"][0]), min(max(sz, b["min"][2]), b["max"][2])
        assert math.hypot(nx - sx, nz - sz) > layout.SKYTREE_KEEP, b["id"]
        x, z = (b["min"][0] + b["max"][0]) / 2, (b["min"][2] + b["max"][2]) / 2
        half = max(b["max"][0] - b["min"][0], b["max"][2] - b["min"][2]) / 2
        for f in limits:
            cap = f(x, z, half)
            assert cap is None or b["max"][1] <= cap + 1e-6, b["id"]
