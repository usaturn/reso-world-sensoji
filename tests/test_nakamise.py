import re

from modeling.asakusa01 import geometry as g
from modeling.asakusa01.layout import STREET_HALF, build_layout
from modeling.asakusa01 import nakamise
from modeling.asakusa01.nakamise import shop_row, touching
from modeling.asakusa01.sectors import sector_assemblies


def test_the_street_stays_clear_below_head_height():
    # Shop fronts, counters, posts and shutters stand on the rows' street faces; only the pent roofs reach
    # over the street, and they hang above head height.
    data = build_layout()
    ground = data["site_ground"]["max"][1]
    for a in sector_assemblies(data, "nakamise"):
        for p in a.parts:
            lo, hi = g.bounds([p])
            if lo[0] < STREET_HALF - 1e-6 and hi[0] > -STREET_HALF + 1e-6 and 14.0 < hi[2] and lo[2] < 94.0:
                assert lo[1] >= ground + 2.4, (a.name, p.name)


def test_mixed_use_buildings_keep_out_of_every_other_mass():
    # Windows, lips and pipes on a face hidden by a building in front are left out, so nothing cuts into
    # the buildings behind the shops or the walls by the Hondo. A fitting set into its owner would name the owner's
    # mass as ``inside`` (the LED screens in the shop fronts did until #288 made them AR devices).
    data = build_layout()
    for a in sector_assemblies(data, "nakamise"):
        others = [m for m in data["masses"] if m["id"] not in a.meta["masses"] + a.meta.get("inside", [])]
        for p in a.parts:
            lo, hi = g.bounds([p])
            for m in others:
                assert not all(lo[k] < m["max"][k] - 0.02 and m["min"][k] < hi[k] - 0.02 for k in range(3)), \
                    (a.name, p.name, m["id"])


def test_downspouts_keep_clear_of_windows_and_shop_fronts():
    # A downspout runs the full height of its face, so it must miss the windows, air-conditioners and
    # ground-floor fronts on every floor of its own building.
    data = build_layout()
    fitted = ("-glass", "-frame", "-ac", "front-", "door")
    spouts = 0
    for a in sector_assemblies(data, "nakamise"):
        pipes = [g.bounds([p]) for p in a.parts if p.name == "downspout"]
        spouts += len(pipes)
        for p in a.parts:
            if not any(f in p.name for f in fitted):
                continue
            lo, hi = g.bounds([p])
            for plo, phi in pipes:
                assert not all(lo[k] < phi[k] and plo[k] < hi[k] for k in range(3)), (a.name, p.name)
    assert spouts                                     # the rule must not pass by having no downspout at all


def test_collecting_the_bays_leaves_the_row_as_it_is():
    # The lights (and the stage 4b signs) read each row's shops through ``bays``; asking for them must not change
    # the row's random draws, or every shop row would be rebuilt.
    data = build_layout()
    for m in (m for m in data["masses"] if m["kind"] == "shop-row"):
        bays: list[tuple[float, float, bool]] = []
        assert shop_row(m, bays) == shop_row(m), m["id"]
        shutters = {p.name for p in shop_row(m) if p.name.startswith("shutter") and "box" not in p.name}
        assert {f"shutter{k}" for k, (_, _, closed) in enumerate(bays) if closed} == shutters, m["id"]
        assert all(za < zb for za, zb, _ in bays) and len(bays) >= 3


WINDOW = re.compile(r"^(in|zlo|zhi)-glass\d+-")     # a window's pane on a face (not a shop front's glass)
BARE_TOP = 3.5   # about a storey: the band from the top slab to the roof when that storey is too short for windows


def test_no_face_shows_a_bare_band_over_its_top_windows():
    # Stage 3 (put off to stage 7): a building whose top storey had room for windows showed up to 4.4 m of bare wall
    # under its roof (outer-w04 over the building behind the shops). Every face with windows now has them up to the
    # top storey wherever that storey is TOP_ROOM tall, so no face shows more than about a storey of bare wall.
    data = build_layout()
    masses = {m["id"]: m for m in data["masses"]}
    faces = 0
    for a in sector_assemblies(data, "nakamise"):
        if a.kind != "building":
            continue
        top = masses[a.meta["masses"][0]]["max"][1]
        highest: dict[str, float] = {}
        for p in a.parts:
            if m := WINDOW.match(p.name):
                highest[m.group(1)] = max(highest.get(m.group(1), 0.0), g.bounds([p])[1][1])
        for face, y in highest.items():
            faces += 1
            assert top - y <= BARE_TOP, (a.name, face, round(top - y, 2))
    assert faces >= 36


def test_touching_buildings_of_one_finish_differ_in_tint():
    # Stage 3 M-6: two buildings that meet with the same finish and tint read as one block. A building takes another
    # tint of its finish than the buildings it touches.
    data = build_layout()
    masses = {m["id"]: m for m in data["masses"]}
    built = [(masses[a.meta["masses"][0]], a.meta["tint"]) for a in sector_assemblies(data, "nakamise")
             if a.kind == "building"]
    pairs = [(m["id"], n["id"]) for i, (m, t) in enumerate(built) for n, u in built[i + 1:]
             if touching(m, n) and set(t) == set(u)]
    assert pairs                                       # some neighbours do share a finish
    for i, (m, t) in enumerate(built):
        for n, u in built[i + 1:]:
            if touching(m, n):
                assert t != u, (m["id"], n["id"], t)


def test_shop_rows_keep_clear_of_the_gates():
    # Stage 3 M-4: the bargeboards at the rows' gable ends stood 2-6 cm in front of the Kaminarimon's and the
    # Hozomon's posts, so a slip of either would cut through the other. Every part of a shop row keeps 10 cm off
    # every part of the gates.
    data = build_layout()
    gates = [(a.name, p.name, *g.bounds([p])) for s in ("gate", "hozomon") for a in sector_assemblies(data, s)
             if a.name in ("kaminarimon", "hozomon") for p in a.parts]
    assert len({n for n, *_ in gates}) == 2
    for a in sector_assemblies(data, "nakamise"):
        if a.kind != "shop-row":
            continue
        for p in a.parts:
            lo, hi = g.bounds([p])
            for gate, part, glo, ghi in gates:
                gap = max(max(glo[k] - hi[k], lo[k] - ghi[k]) for k in range(3))
                assert gap >= 0.1, (a.name, p.name, gate, part, round(gap, 3))


def test_outer_buildings_leave_the_road_passage_open():
    # r11: Kaminarimon-dori runs through the two outer buildings; nothing may be built inside the void.
    data = build_layout()
    for mid in ("outer-w01", "outer-e01"):
        m = next(x for x in data["masses"] if x["id"] == mid)
        (z0, z1), h = m["passage"]["z"], m["passage"]["height"]
        y0 = m["min"][1]
        parts, _ = nakamise.building(m, data)
        for p in parts:
            lo, hi = g.bounds([p])
            inside = lo[2] < z1 - 1e-6 and hi[2] > z0 + 1e-6 and lo[1] < y0 + h - 1e-6
            assert not inside, (mid, p.name)
        plain = {k: v for k, v in m.items() if k != "passage"}      # same building without the tunnel
        solid, _ = nakamise.building(plain, {**data, "masses": [plain if x is m else x for x in data["masses"]]})
        lo, hi = g.bounds(parts)
        slo, shi = g.bounds(solid)
        assert lo[0] == slo[0] and hi[0] == shi[0]      # the building still spans the same X extent


def test_outer_and_back_buildings_stay_low_for_sky_sightlines_and_use_four_cyberpunk_styles():
    data = build_layout()
    outers = [m for m in data["masses"] if m["id"].startswith("outer-")]
    backs = [m for m in data["masses"] if m["id"].startswith("back-")]
    assert max(m["max"][1] for m in outers) <= 7.5
    assert max(m["max"][1] for m in backs) <= 14.0
    styles_seen: set[str] = set()
    roof_signatures = {
        "visor": "cyber-penthouse-1",
        "industrial": "cyber-vessel-a",
        "data": "cyber-server-deck",
        "zaibatsu": "cyber-reactor",
    }
    for a in sector_assemblies(data, "nakamise"):
        if a.kind != "building":
            continue
        mid = a.meta["masses"][0]
        style = nakamise.building_style(mid)
        styles_seen.add(style)
        names = {p.name for p in a.parts}
        assert roof_signatures[style] in names, (a.name, style)
        assert "cyber-crown-s" in names, a.name
    assert styles_seen == set(nakamise.CYBER_STYLES)
