"""Sector ``bridge`` (r11, Spec 12.3 西の橋と検問所; 決めたこと 9): the deck clears the black river and meets the roads,
the piers carry it, the checkpoint's gate keeps the carriageway open, the queue keeps to the left on the deck, the
emblems and the stay cables sit where they show, and the sector fits its share of the r11 far frame (Spec 12.5)."""
from functools import cache

from modeling.asakusa01 import build, layout, riverside, roadway
from modeling.asakusa01 import geometry as g
from modeling.asakusa01.materials import MATERIALS
from modeling.asakusa01.sectors import resource_report, sector_assemblies
from tests.test_sectors import _surface_height

LANES_X = (-457.0, -450.0, -443.0)      # the gate's west edge, the centre line, its east edge


@cache
def _bridge():
    data = layout.build_layout()
    return data, {a.name: a for a in sector_assemblies(data, "bridge")}


def _parts(name, prefix=""):
    return [p for p in _bridge()[1][name].parts if p.name.startswith(prefix)]


def _deck_floor(deck, z0, z1):
    """Highest deck top between ``z0`` and ``z1`` (clipped to the bridge): the polyline's ends and knees."""
    lo, hi = sorted((min(max(z, deck[-1][0]), deck[0][0]) for z in (z0, z1)))
    return max(layout.deck_top(deck, z) for z in [lo, hi, *(k for k, _ in deck if lo < k < hi)])


def test_bridge_deck_stays_above_the_water_and_meets_the_roads():
    # Ruling 12: 決めたこと 9's ramps put the deck top 6 m over the water only from Z -38 to -128; elsewhere over the
    # river it still clears the water, and it meets the riverside road (Z -8) and the south road (Z -170) flush.
    data, _ = _bridge()
    (road,) = _parts("bridge-deck", "top-road")
    for x in LANES_X:
        def top(z):
            return _surface_height(road, x, z)
        for z in range(-128, -37):
            assert top(z) >= riverside.water_level(x, z) + 6.0 - 0.05, (x, z)
        for z in range(-150, -14):
            assert top(z) > riverside.water_level(x, z), (x, z)
        for z in data["bridge"]["z"]:
            assert abs(top(z) - roadway.road_y(x, z)) <= 0.05, (x, z)


def test_piers_carry_the_deck_without_a_gap():
    # The piers stop BRIDGE_DECK_DEPTH under the deck top (layout); the slab is that deep, so it rests on them.
    data, _ = _bridge()
    slab = _parts("bridge-deck", "deck-")
    for k, pier in enumerate(data["bridge"]["piers"]):
        lo, hi = g.bounds(_parts("bridge-deck", f"pier-{k}-"))
        xc, zc = (pier["min"][0] + pier["max"][0]) / 2, (pier["min"][2] + pier["max"][2]) / 2
        assert abs(hi[1] - pier["max"][1]) < 1e-6 and lo[1] < riverside.water_level(xc, zc), k
        bottom = [h for p in slab if (h := _surface_height(p, -450.0, zc)) is not None]
        assert bottom and abs(min(bottom) - pier["max"][1]) <= 0.01, k


def test_checkpoint_gate_leaves_the_carriageway_open():
    # Nothing of the checkpoint stands in the gate's X range from the deck up to the gate's height anywhere along the
    # bridge; the tower does span the gate higher up (so the check is looking at the tower).
    data, _ = _bridge()
    (gx0, gx1), gh = data["bridge"]["tower"]["gate"]["x"], data["bridge"]["tower"]["gate"]["height"]
    deck = data["bridge"]["deck"]
    blocked, spans = [], []
    for p in _parts("bridge-checkpoint"):
        lo, hi = g.bounds([p])
        if hi[0] <= gx0 + 1e-6 or lo[0] >= gx1 - 1e-6:
            continue
        floor = _deck_floor(deck, lo[2], hi[2])
        if lo[1] < floor + gh - 0.01 and hi[1] > floor + 0.01:
            blocked.append(p.name)
        if lo[0] <= gx0 and hi[0] >= gx1:
            spans.append(p.name)
    assert blocked == []
    assert spans


def test_waiting_cars_keep_left_and_every_vehicle_stands_on_the_deck():
    # Left-hand traffic: the queue south of the gate runs north in the west lane (X -457..-450 in the gate); the body
    # sits ahead of the cabin, so body centre minus cabin centre points to a car's front. Every vehicle's lowest point
    # rests on the deck top under it (the deck slopes, so a wrong height floats or sinks it).
    data, _ = _bridge()
    deck = data["bridge"]["deck"]
    traffic = _parts("bridge-traffic")
    vehicles = {"-".join(p.name.split("-")[:2]) for p in traffic}         # "car-3-body" -> "car-3"
    cars = sorted(n for n in vehicles if n.startswith("car-"))
    armour = sorted(n for n in vehicles if n.startswith("armour-"))
    assert len(cars) == len(data["bridge"]["cars"]) and len(armour) == len(data["bridge"]["armour"])
    for n in cars:
        centre = {}
        for part in ("body", "cabin"):
            lo, hi = g.bounds([p for p in traffic if p.name == f"{n}-{part}"])
            centre[part] = (lo[2] + hi[2]) / 2
        assert centre["body"] > centre["cabin"], n
        lo, hi = g.bounds([p for p in traffic if p.name.startswith(n + "-")])
        assert -457.0 <= lo[0] and hi[0] <= -450.0, n
    for n in cars + armour:
        lo, hi = g.bounds([p for p in traffic if p.name.startswith(n + "-")])
        floor = layout.deck_top(deck, (lo[2] + hi[2]) / 2)
        assert floor - 0.01 <= lo[1] <= floor + 0.1, n


def test_emblems_face_the_site_with_the_whole_image():
    # The east and the north emblem face out of the tower with the whole image on that face, upright and reading
    # left to right from outside (the back carries it mirrored), and nothing of the checkpoint stands in front of it.
    parts = _parts("bridge-checkpoint")
    for name, axis, right in (("emblem-e", 0, (0.0, 0.0, 1.0)), ("emblem-n", 2, (-1.0, 0.0, 0.0))):
        out = tuple(float(k == axis) for k in range(3))
        board = next(p for p in parts if p.name == name)
        face = max(board.faces, key=lambda f: g.dot(g.face_normal([board.vertices[i] for i in f]), out))
        pts, uvs = [board.vertices[i] for i in face], [board.uv[i] for i in face]
        assert g.dot(g.face_normal(pts), out) > 0.999, name
        c = [sum(p[k] for p in pts) / len(pts) for k in range(3)]
        assert sorted((round(u, 6), round(v, 6)) for u, v in uvs) == [(0, 0), (0, 1), (1, 0), (1, 1)], name
        for p, (u, v) in zip(pts, uvs):
            assert (round(u), round(v)) == (int(g.dot(g.sub(p, c), right) > 0), int(p[1] > c[1])), name
        lo, hi = g.bounds([board])
        for p in parts:
            plo, phi = g.bounds([p])
            if p is not board and all(plo[k] < hi[k] and lo[k] < phi[k] for k in range(3) if k != axis):
                assert phi[axis] <= hi[axis] + 1e-6, (name, p.name)


def test_stay_cables_hang_the_deck_from_the_tower_clear_of_the_corridor():
    # Each cable runs from high on the tower down to the deck's edge, and passes outside the glass corridor.
    data, _ = _bridge()
    tower, deck = data["bridge"]["tower"], data["bridge"]["deck"]
    cables = [p for p in _parts("bridge-checkpoint") if p.material == "cable"]
    corridor = g.bounds(_parts("bridge-checkpoint", "corridor-"))
    assert len(cables) >= 8
    for c in cables:
        lo, hi = g.bounds([c])
        north = hi[2] > tower["max"][2]
        far = hi[2] - tower["max"][2] if north else tower["min"][2] - lo[2]     # how far it reaches from the tower
        top = layout.deck_top(deck, hi[2] if north else lo[2])                  # the deck at its lower end
        assert far > 5.0 and hi[1] > tower["min"][1] + 10.0, c.name
        assert top - 1.0 < lo[1] < top, c.name
        assert not all(lo[k] < corridor[1][k] and corridor[0][k] < hi[k] for k in range(3)), c.name


def test_bridge_is_cheap_enough_for_the_r11_frame():
    # Spec 12.5: the bridge and the checkpoint take about 20,000 of the r11 far frame. The build refines an object with
    # vertex colours to its ``refine`` grid before export (build.REFINE, 1.5 m, would make the far tower about six
    # times heavier), so each object must leave the build with the triangles the report counts.
    _, objs = _bridge()
    report = resource_report(list(objs.values()), "bridge")
    assert report["triangles"] <= 20_000
    for a in objs.values():
        m = g.merge_assembly(a)
        if any(MATERIALS[k].family for k in m.materials):
            m = g.refine(m, a.meta.get("refine", build.REFINE))
        assert sum(len(f) - 2 for f in m.faces) == report["triangles_per_object"][a.name], a.name
