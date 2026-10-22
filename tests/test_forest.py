"""Sector ``forest`` (r11, Spec 12.3 マヨイガモリ): image cards that face the site, and the muddy bank at the water."""
import math
from functools import cache

from modeling.asakusa01 import layout, mayoiga, riverside
from modeling.asakusa01 import geometry as g
from modeling.asakusa01.sectors import resource_report, sector_assemblies
from tests.air_lanes import MARGIN, sweep, traffic

BANK_MAX_TRIANGLES = 6000


@cache
def _data():
    data = layout.build_layout()
    return data, {a.name: a for a in sector_assemblies(data, "forest")}


def _card_parts():
    """(card, its quad) for every card; the quad's name starts with the card's id."""
    data, assemblies = _data()
    quads = {p.name: p for a in assemblies.values() for p in a.parts if p.name.startswith("forest-l")}
    return [(c, quads[c["id"]]) for c in data["forest"]["cards"]]


def test_every_card_has_a_quad():
    data, assemblies = _data()
    assert len(_card_parts()) == len(data["forest"]["cards"])
    assert all(len(p.vertices) == 4 and len(p.faces) == 1 for _, p in _card_parts())
    assert set(assemblies) <= {"forest-bank", "forest-l3", "forest-l4",
                               *(f"forest-l{n}-{s}" for n in (1, 2) for s in "abc")}


def test_card_uvs_stay_inside_their_atlas_slot():
    for c, quad in _card_parts():
        u0, v0, u1, v1 = mayoiga.uv_rect(c["kind"])
        assert quad.material == "forest_" + mayoiga.atlas_of(c["kind"])[-1]
        for u, v in quad.uv:
            assert u0 - 1e-9 <= u <= u1 + 1e-9 and v0 - 1e-9 <= v <= v1 + 1e-9, c["id"]
        assert {round(u, 9) for u, _ in quad.uv} == {round(u0, 9), round(u1, 9)}
        assert {round(v, 9) for _, v in quad.uv} == {round(v0, 9), round(v1, 9)}


def _content_box(c, quad):
    """The quad's bottom-left, bottom-right and top-left corners by their UVs, the slot and the content fractions."""
    u0, v0, u1, v1 = mayoiga.uv_rect(c["kind"])
    cx0, cy0, cx1, cy1 = mayoiga.content(c["kind"])
    pts = {(round(uv[0], 9), round(uv[1], 9)): p for p, uv in zip(quad.vertices, quad.uv)}
    bl, br = pts[(round(u0, 9), round(v0, 9))], pts[(round(u1, 9), round(v0, 9))]
    tl = pts[(round(u0, 9), round(v1, 9))]
    return bl, br, tl, (u0, v0, u1, v1), (cx0, cy0, cx1, cy1)


def test_cards_have_their_catalogue_size():
    for c, quad in _card_parts():
        bl, br, tl, _, (cx0, cy0, cx1, cy1) = _content_box(c, quad)
        slot_w = math.dist((bl[0], bl[2]), (br[0], br[2]))
        slot_h = tl[1] - bl[1]
        assert abs((cx1 - cx0) * slot_w / c["width"] - 1) < 0.01, c["id"]
        assert abs((cy1 - cy0) * slot_h / c["height"] - 1) < 0.01, c["id"]
        # the plant's foot is at the card's bottom (Ruling 11) and its middle stands at (x, z)
        assert bl[1] + cy0 * slot_h >= c["bottom"] - 1e-3, c["id"]
        flipped = c["mirror"]
        mid = (cx0 + cx1) / 2
        t = (1.0 - mid) if flipped else mid
        # fraction t along the slot, counted from the quad's left (low U for an unmirrored card)
        left, right = (br, bl) if flipped else (bl, br)
        px, pz = left[0] + t * (right[0] - left[0]), left[2] + t * (right[2] - left[2])
        assert math.hypot(px - c["x"], pz - c["z"]) < 1e-3, c["id"]


def _lane_floors():
    """The bottom of every air lane's clearance: the ring its cars sweep, MARGIN wider (as test_traffic checks it)."""
    return [sweep(hub)[2] - MARGIN for hub in traffic("airlane")]


def _ends(c):
    """A card's content ends in plan (it stands across its yaw)."""
    ux, uz = math.cos(math.radians(c["yaw"])), -math.sin(math.radians(c["yaw"]))
    return [(c["x"] + s * c["width"] * ux, c["z"] + s * c["width"] * uz) for s in (-0.5, 0.5)]


def _floor(c):
    """The forest floor under a card."""
    return layout.ring_height(math.hypot(c["x"], c["z"])) + layout.FOREST_GROUND_LIFT


def test_cards_stay_in_the_catalogue_unless_shortened():
    # Spec 12.6 (r12 決めたこと 4): the side the catalogue sizes (the height, the rafflesia's width) is at most its
    # maximum. A card is under the minimum only when it was shortened: a treeline strip fitted into the footprint at
    # its depth (r12 Ruling 4: an end on the footprint's edge), a hanging pelican-flower under the trees once lowered
    # as far as it may go (Ruling 6, the next test), or a card that would have reached into an air lane (Rulings 3
    # and 5: its quad's top just under the lane's clearance, its foot on the bank's mud at most ~1.2 m lower than the
    # highest the layout allows for).
    data, _ = _data()
    (fx0, fx1), (fz0, fz1) = data["forest"]["footprint"]["x"], data["forest"]["footprint"]["z"]
    floors = _lane_floors()
    for c, quad in _card_parts():
        side, lo, hi = mayoiga.KINDS[c["kind"]].size
        assert c[side] <= hi + 1e-3, c["id"]
        if c[side] >= lo - 1e-3:
            continue
        top = max(v[1] for v in quad.vertices)
        on_edge = c["layer"] >= 3 and any(min(abs(x - fx0), abs(x - fx1), abs(z - fz0), abs(z - fz1)) < 0.05
                                          for x, z in _ends(c))
        lowered = c["kind"] == "pelican-flower" and c["bottom"] - _floor(c) < layout.PELICAN_MIN_HANG + 0.01
        lane = any(f - 2.0 < top < f for f in floors)
        assert on_edge or lowered or lane, (c["id"], c[side], round(top, 2))


def test_hanging_pelican_flowers_stay_under_the_trees():
    # r12 Ruling 6 (final review #1): seen from SITE_CENTRE's eye, every hanging pelican-flower's quad tops out under
    # the layer-2 trees that cover it, PELICAN_UNDER (at the vine's distance) under the lowest of their content top
    # edges (each taken at its tree's farther end), so its vine hangs from the canopy behind it and no cut top shows
    # against the sky. Its foot stays PELICAN_MIN_HANG or more over the floor, and it is shrunk only once lowered that
    # far (or under an air lane, Rulings 3 and 5).
    data, _ = _data()
    cx, cz = data["forest"]["centre"]
    eye = layout.GROUND_TOP + layout.EYE

    def span(c):
        return sorted(math.atan2(x - cx, cz - z) for x, z in _ends(c))

    trees = [(span(c), c["bottom"] + c["height"], max(math.hypot(x - cx, z - cz) for x, z in _ends(c)))
             for c in data["forest"]["cards"] if c["layer"] == 2]
    pelicans, floors = [(c, quad) for c, quad in _card_parts() if c["kind"] == "pelican-flower"], _lane_floors()
    assert pelicans
    for c, quad in pelicans:
        west, east = span(c)
        d = math.hypot(c["x"] - cx, c["z"] - cz)
        caps = [eye + (t - eye) * d / far for (a, b), t, far in trees if a < east and b > west]
        top = max(v[1] for v in quad.vertices)
        assert caps, c["id"]
        assert top <= min(caps) - layout.PELICAN_UNDER + 1e-3, c["id"]
        assert c["bottom"] - _floor(c) >= layout.PELICAN_MIN_HANG - 1e-3, c["id"]
        if c["height"] < mayoiga.KINDS[c["kind"]].size[1] - 1e-3 and not any(f - 2.0 < top < f for f in floors):
            assert c["bottom"] - _floor(c) < layout.PELICAN_MIN_HANG + 0.01, c["id"]


def test_mirrored_cards_swap_u():
    # Looking at the front, the quad's left vertex (index 0) carries the slot's low U, or its high U if mirrored.
    for c, quad in _card_parts():
        u0, _, u1, _ = mayoiga.uv_rect(c["kind"])
        left, right = quad.vertices[0], quad.vertices[1]
        yaw = math.radians(c["yaw"])
        assert (right[0] - left[0]) * -math.cos(yaw) + (right[2] - left[2]) * math.sin(yaw) > 0, c["id"]
        assert quad.uv[0][0] == (u1 if c["mirror"] else u0), c["id"]


def test_card_quads_face_the_site():
    for c, quad in _card_parts():
        nx, ny, nz = g.face_normal([quad.vertices[i] for i in quad.faces[0]])
        yaw = math.radians(c["yaw"])
        assert nx * math.sin(yaw) + nz * math.cos(yaw) > math.cos(math.radians(1)), c["id"]
        assert abs(ny) < 0.02, c["id"]
        cx, cz = _data()[0]["forest"]["centre"]
        d = math.hypot(cx - c["x"], cz - c["z"])
        assert (nx * (cx - c["x"]) + nz * (cz - c["z"])) / d > math.cos(math.radians(1)), c["id"]


def test_bank_starts_at_the_water():
    # The mud band's north edge (Z -150) is the river's edge: its vertices sit between the water level and 0.2 m over it,
    # and the band rises from there, not above 1.2 m over the water.
    bank = _data()[1]["forest-bank"]
    mud = next(p for p in bank.parts if p.name == "bank-mud")
    z_north = max(v[2] for v in mud.vertices)
    assert abs(z_north - layout.RIVER_Z[0]) < 1e-6
    for x, y, z in mud.vertices:
        water = riverside.water_level(x, z_north)
        if z == z_north:
            assert water - 1e-6 <= y <= water + 0.2 + 1e-6
        assert y <= riverside.water_level(x, z) + 1.2 + 1e-6
    assert max(y - riverside.water_level(x, z) for x, y, z in mud.vertices) > 0.8
    assert min(v[2] for v in mud.vertices) < layout.FOREST_BANK_Z[0] + 1e-6


def test_bank_faces_up_and_roots_reach_the_water():
    bank = _data()[1]["forest-bank"]
    mud = next(p for p in bank.parts if p.name == "bank-mud")
    assert all(g.face_normal([mud.vertices[i] for i in f])[1] > 0 for f in mud.faces)
    roots = [p for p in bank.parts if p.material == "root"]
    assert roots
    assert [p for p in bank.parts if p.name.startswith("rock-")]
    for r in roots:
        zs = [v[2] for v in r.vertices]
        assert max(zs) > layout.RIVER_Z[0] and min(zs) < layout.RIVER_Z[0]      # it reaches out over the water


def test_layer_four_occluders_are_backed_by_the_assembly():
    data, assemblies = _data()
    l4 = {o["id"] for o in data["occluders"] if o["id"].startswith("forest-l4-")}
    assert l4 and l4 == set(assemblies["forest-l4"].meta["occludes"])


def test_bank_stays_within_its_triangle_budget():
    data, assemblies = _data()
    report = resource_report(list(assemblies.values()), "forest")
    assert report["triangles_per_object"]["forest-bank"] <= BANK_MAX_TRIANGLES


def _mud_top(mud, x, z):
    """Height of the built mud mesh at (x, z), from the triangle that covers it."""
    for f in mud.faces:
        (ax, ay, az), (bx, by, bz), (cx, cy, cz) = (mud.vertices[i] for i in f)
        det = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz)
        l1 = ((bz - cz) * (x - cx) + (cx - bx) * (z - cz)) / det
        l2 = ((cz - az) * (x - cx) + (ax - cx) * (z - cz)) / det
        if min(l1, l2, 1 - l1 - l2) >= -1e-9:
            return l1 * ay + l2 * by + (1 - l1 - l2) * cy
    raise AssertionError((x, z))


def test_cards_on_the_bank_stand_in_the_mud_not_under_it():
    # Ruling 19: the foot of a card inside the bank footprint is 0.3 m under the mud's top (or the layout's bottom,
    # if that is higher); a hanging card keeps its bottom.
    data, assemblies = _data()
    mud = next(p for p in assemblies["forest-bank"].parts if p.name == "bank-mud")
    (x0, x1), (z0, z1) = data["forest"]["bank"]["x"], data["forest"]["bank"]["z"]
    inside = 0
    for c, quad in _card_parts():
        foot = quad.vertices[0][1] + mayoiga.content(c["kind"])[1] * (quad.vertices[3][1] - quad.vertices[0][1])
        if c["kind"] == "pelican-flower" or not (x0 <= c["x"] <= x1 and z0 <= c["z"] <= z1):
            assert abs(foot - c["bottom"]) < 1e-3, c["id"]
            continue
        inside += 1
        assert abs(foot - max(c["bottom"], _mud_top(mud, c["x"], c["z"]) - 0.3)) < 0.05, c["id"]
    assert inside >= 24


def _bank_row():
    data, _ = _data()
    return [c for c in data["forest"]["cards"] if c["row"] == "bank"]


def test_bank_plants_stand_only_on_the_bank_and_rafflesias_are_rare():
    # r13 決めたこと 7: the bank row draws the ground flowers and the five new plants, the other rows none of them; the
    # rafflesia weighs a quarter of each other kind, so it is a small share of the row.
    data, _ = _data()
    for c in data["forest"]["cards"]:
        assert (c["kind"] in layout.BANK_PLANTS) == (c["row"] == "bank"), c["id"]
    bank = _bank_row()
    kinds = [c["kind"] for c in bank]
    assert set(kinds) == set(layout.BANK_PLANTS)
    assert kinds.count("rafflesia") / len(kinds) < 0.10
    assert all(kinds.count(k) > kinds.count("rafflesia") for k in layout.BANK_PLANTS if k != "rafflesia")
    assert all(not (a == b) for a, b in zip(kinds, kinds[1:]))          # no kind beside itself


def test_parachute_plants_hang_under_the_layer_one_plants_behind_them():
    # r13 決めたこと 7, by r12 Ruling 6's rule: seen from SITE_CENTRE's eye, a parachute plant's quad tops out
    # PARACHUTE_UNDER under the lowest top edge of the standing layer-1 plants (not the bank's own) that cover it;
    # its foot hangs 8-20 m over the floor and nothing is left without a plant behind it.
    data, _ = _data()
    cx, cz = data["forest"]["centre"]
    eye = layout.GROUND_TOP + layout.EYE

    def span(c):
        return sorted(math.atan2(x - cx, cz - z) for x, z in _ends(c))

    plants = [(span(c), c["bottom"] + c["height"], max(math.hypot(x - cx, z - cz) for x, z in _ends(c)))
              for c in data["forest"]["cards"]
              if c["layer"] == 1 and c["row"] != "bank" and c["kind"] not in mayoiga.HANGING]
    vines = [(c, quad) for c, quad in _card_parts() if c["kind"] == "parachute-plant"]
    assert vines
    for c, quad in vines:
        west, east = span(c)
        d = math.hypot(c["x"] - cx, c["z"] - cz)
        caps = [eye + (t - eye) * d / far for (a, b), t, far in plants if a < east and b > west]
        assert caps, c["id"]
        assert max(v[1] for v in quad.vertices) <= min(caps) - layout.PARACHUTE_UNDER + 1e-3, c["id"]
        assert 8.0 - 1e-3 <= c["bottom"] - _floor(c) <= 20.0 + 1e-3, c["id"]


def test_no_card_reaches_into_yarols_lot():
    # r13 決めたこと 7: the lot of Yarol's shop (Task 6) is free of every card's quad, seen in plan.
    (x0, x1), (z0, z1) = layout.YAROL_LOT
    for c, quad in _card_parts():
        pts = [(v[0], v[2]) for v in quad.vertices]
        a, b = pts[0], pts[1]                                       # the bottom edge: the quad's two ends in plan
        for t in (i / 200 for i in range(201)):
            x, z = a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])
            assert not (x0 <= x <= x1 and z0 <= z <= z1), c["id"]
    assert any(abs(c["x"] - (x0 + x1) / 2) < 100 for c in _bank_row())      # the bank still stands beside the lot
