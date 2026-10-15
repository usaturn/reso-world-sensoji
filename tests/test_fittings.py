import itertools
import math

from modeling.asakusa01 import fittings
from modeling.asakusa01 import geometry as g
from modeling.asakusa01 import wa
from modeling.asakusa01.layout import STREET_HALF, build_layout
from modeling.asakusa01.lights import MAX_LIGHTS, lights
from modeling.asakusa01.overhead import CLEARANCE
from modeling.asakusa01.sectors import SECTORS, sector_assemblies


def test_fittings_hang_on_an_owner_of_their_sector():
    # The build parents each fitting to its owner's object, which must exist in the same sector and come first.
    data = build_layout()
    for s in SECTORS:
        names: list[str] = []
        for a in sector_assemblies(data, s):
            if a.meta.get("parent"):
                assert a.meta["parent"] in names, (s, a.name)
            names.append(a.name)


def test_eave_leds_run_along_the_eaves():
    # Each LED line follows the lower eave edge of its slope: as long as the eave and at the eave's height.
    roof = wa.Roof("irimoya", (0.0, 0.0), (8.0, 5.0), 6.0, 10.0, gable=3.0, verge=0.6, thickness=0.3)
    panels = roof.panels("wa_tile")
    leds = fittings.eave_leds(panels, "led")
    assert len(leds) == len(panels) == 4
    for panel, led in zip(panels, leds):
        line = fittings.eave_line(panel)
        lo, hi = g.bounds([led])
        eave_lo = [min(p[k] for p in line) for k in range(3)]
        eave_hi = [max(p[k] for p in line) for k in range(3)]
        span = max(eave_hi[0] - eave_lo[0], eave_hi[2] - eave_lo[2])
        assert span >= 2 * 5.0 - 1e-6                                   # corner to corner along its side
        assert max(hi[0] - lo[0], hi[2] - lo[2]) >= span - 1e-6         # the LED runs the whole eave
        assert hi[1] <= eave_hi[1] and lo[1] >= eave_lo[1] - 0.2         # just under the eave edge


def test_nothing_overhead_hangs_into_the_streets():
    data = build_layout()
    ground = data["site_ground"]["max"][1]
    for a in sector_assemblies(data, "overhead"):
        for p in a.parts:
            lo, hi = g.bounds([p])
            assert lo[1] >= ground + CLEARANCE, (a.name, p.name)


def test_wires_end_on_walls_without_entering_buildings():
    data = build_layout()
    for a in sector_assemblies(data, "overhead"):
        for p in a.parts:
            lo, hi = g.bounds([p])
            for m in data["masses"]:
                assert not all(lo[k] < m["max"][k] - 0.02 and m["min"][k] < hi[k] - 0.02 for k in range(3)), \
                    (a.name, p.name, m["id"])


def test_lights_belong_to_built_objects_and_stay_few():
    data = build_layout()
    names = {a.name for s in SECTORS for a in sector_assemblies(data, s)}
    specs = lights(data)
    assert len(specs) <= MAX_LIGHTS
    assert len({s["id"] for s in specs}) == len(specs)
    for spec in specs:
        assert spec["owner"] in names, spec["id"]
        assert spec["shadow"] == "None"                                  # daylight: no shadowed lights


def test_shop_lights_stay_inside_the_open_shops():
    # Each shop row's light hangs in an open shop over its counter, never behind a roll shutter (where it would
    # light nothing the visitors see, and stage 4b covers the shutters with LED screens).
    data = build_layout()
    rows = {m["id"].replace("shops-", "nakamise-"): m for m in data["masses"] if m["kind"] == "shop-row"}
    parts = {a.name: a.parts for a in sector_assemblies(data, "nakamise")}
    lit = 0
    for spec in lights(data):
        m = rows.get(spec["owner"])
        if m is None:
            continue
        lit += 1
        x, y, z = spec["position"]
        assert m["min"][0] < x < m["max"][0] and abs(x) > STREET_HALF and m["min"][2] < z < m["max"][2]

        def at_z(prefix):
            return [p.name for p in parts[spec["owner"]]
                    if p.name.startswith(prefix) and g.bounds([p])[0][2] <= z <= g.bounds([p])[1][2]]

        assert not at_z("shutter"), (spec["id"], at_z("shutter"))
        assert at_z("counter"), spec["id"]
    assert lit == len(rows)


def _centreline(p):
    """A tube's centre line: the middle of each ring of its vertices (``geometry.tube`` closes both ends with a
    cap face of one ring)."""
    sides = len(p.faces[-1])
    vs = p.vertices
    return [tuple(sum(v[i] for v in vs[k:k + sides]) / sides for i in range(3)) for k in range(0, len(vs), sides)]


def _along(line, step=0.05):
    """Points at most ``step`` apart along a polyline, each with its distance from the start; and the length."""
    out, run = [], 0.0
    for a, b in zip(line, line[1:]):
        length = math.dist(a, b)
        n = max(1, math.ceil(length / step))
        out += [(tuple(a[i] + (b[i] - a[i]) * j / n for i in range(3)), run + length * j / n) for j in range(n)]
        run += length
    return out + [(tuple(line[-1]), run)], run


def test_cables_and_lanterns_miss_the_buildings_parts():
    # No wire, cable or lantern may pass through a part of the shop rows, the mixed-use buildings or the two gates
    # (roof eaves, windows, air-conditioners, slab lips, the signs of stage 4b). Wires and cables are followed along
    # their centre lines every 5 cm, so a thin board between two of their vertices is caught too. Only the brackets
    # (they stand on the walls) and the last 0.6 m of each lantern wire (it ends in the eave beams, under the roofs'
    # eaves) are left out.
    data = build_layout()
    boxes = [g.bounds([p]) for s in ("nakamise", "gate", "hozomon") for a in sector_assemblies(data, s)
             for p in a.parts]
    tubes = 0
    for a in sector_assemblies(data, "overhead"):
        for p in a.parts:
            if p.name.startswith("bracket"):
                continue
            plo, phi = g.bounds([p])
            near = [(lo, hi) for lo, hi in boxes if all(lo[k] < phi[k] and plo[k] < hi[k] for k in range(3))]
            if p.name == "wire" or p.name.startswith("cable-"):
                tubes += 1
                points, length = _along(_centreline(p))
                end = 0.6 if p.name == "wire" else 0.0
                points = [q for q, run in points if end <= run <= length - end]
            else:
                points = list(p.vertices)
            for q in points:
                assert not any(all(lo[k] + 0.01 < q[k] < hi[k] - 0.01 for k in range(3)) for lo, hi in near), \
                    (a.name, p.name, q)
    assert tubes


def test_gate_cables_keep_out_of_the_walls():
    # The cables on the Kaminarimon's outer pillars swing round the open side only, clear of the gate's
    # wall and screen panels.
    data = build_layout()
    gate = {a.name: a for a in sector_assemblies(data, "gate")}
    panels = [g.bounds([p]) for p in gate["kaminarimon"].parts
              if p.name.startswith(("outer-wall", "kick", "screen", "transom"))]
    assert panels and gate["kaminarimon-cables"].parts
    for p in gate["kaminarimon-cables"].parts:
        for v in p.vertices:
            assert not any(all(lo[k] + 0.005 < v[k] < hi[k] - 0.005 for k in range(3)) for lo, hi in panels), p.name


def test_every_pair_of_back_buildings_is_strung_together():
    # Each pair of buildings facing each other across Nakamise carries a street cable between their faces, and
    # every shop row an alley cable from its back wall: a stretch the anchoring rules leave without a bundle is
    # a bug, not a quiet gap. A bundle's brackets mark its two ends.
    data = build_layout()

    def ends(a):
        return [tuple((lo[k] + hi[k]) / 2 for k in range(3))
                for lo, hi in (g.bounds([p]) for p in a.parts if p.name.startswith("bracket"))]

    def on(point, m, face_x):
        return abs(abs(point[0]) - abs(face_x)) < 0.2 and m["min"][2] <= point[2] <= m["max"][2]

    cables = sector_assemblies(data, "overhead")
    street = [ends(a) for a in cables if a.name.startswith("cables-street-")]
    alley = [ends(a) for a in cables if a.name.startswith("cables-alley-")]
    backs = {s: sorted((m for m in data["masses"] if m["id"].startswith(f"back-{s}")), key=lambda m: m["min"][2])
             for s in "we"}
    for w, e in zip(backs["w"], backs["e"]):
        assert any(on(a, w, w["max"][0]) and on(b, e, e["min"][0]) for a, b in street), (w["id"], e["id"])
    for row in (m for m in data["masses"] if m["kind"] == "shop-row"):
        back = row["max"][0] if row["min"][0] > 0 else row["min"][0]
        assert any(on(a, row, back) for a, _ in alley), row["id"]


def test_bundles_take_their_own_brackets():
    # Two bundles never share a mounting point: overlapping brackets of different objects flicker (their faces
    # fight, and their vertex colours differ). A pair of buildings or a shop row takes two different columns.
    data = build_layout()
    brackets = [(a.name, g.bounds([p])) for a in sector_assemblies(data, "overhead") for p in a.parts
                if p.name.startswith("bracket")]
    assert brackets
    for (na, (alo, ahi)), (nb, (blo, bhi)) in itertools.combinations(brackets, 2):
        if na != nb:
            assert not all(alo[k] < bhi[k] and blo[k] < ahi[k] for k in range(3)), (na, nb)


def test_street_bundles_do_not_all_hang_level_and_square():
    # Stage 4a M-7 (stage 7): all eight bundles over Nakamise ran level at 9.2 m and square to the street, so V2
    # showed parallel lines. Some now run aslant along the street and some end a storey higher on one side.
    bundles = [a for a in sector_assemblies(build_layout(), "overhead") if a.name.startswith("cables-street-")]
    ends = []
    for a in bundles:
        (alo, ahi), (blo, bhi) = (g.bounds([p]) for p in sorted(a.parts, key=lambda p: p.name)
                                  if p.name.startswith("bracket-"))
        ends.append(((alo[1] + ahi[1]) / 2 - (blo[1] + bhi[1]) / 2, (alo[2] + ahi[2]) / 2 - (blo[2] + bhi[2]) / 2))
    assert len(bundles) == 8
    assert sum(abs(dy) > 1.0 for dy, _ in ends) >= 2
    assert sum(abs(dz) > 2.0 for _, dz in ends) >= 2


def test_pagoda_antenna_keeps_clear_of_the_finial():
    # Stage 7 (stage 4a M-5): the dishes grew to 1.5 m on longer arms and the rods to 4.5 m with an aviation light,
    # to read from V5. Every part but the collar and the arms that hold it on the mast keeps 10 cm off the finial
    # (its bowl, mast, rings, flames and jewel) at its own height; the rods stand on the finial's base box.
    data = build_layout()
    pagoda, antenna = (next(a for a in sector_assemblies(data, "precinct") if a.name == n)
                       for n in ("gojunoto", "gojunoto-antenna"))
    finial = [v for p in pagoda.parts if p.name.startswith("finial-") and p.name != "finial-base" for v in p.vertices]
    lo, hi = g.bounds([p for p in pagoda.parts if p.name == "finial-base"])
    cx, cz = (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2

    def reach(y: float) -> float:
        return max((math.hypot(v[0] - cx, v[2] - cz) for v in finial if abs(v[1] - y) <= 0.15), default=0.0)

    parts = [p for p in antenna.parts if not p.name.startswith(("collar", "arm-"))]
    assert {p.name.split("-")[0] for p in parts} == {"dish", "rod", "beacon"}
    for p in parts:
        for v in p.vertices:
            assert math.hypot(v[0] - cx, v[2] - cz) >= reach(v[1]) + 0.1, (p.name, v)
