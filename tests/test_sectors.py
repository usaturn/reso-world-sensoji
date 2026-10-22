import math

from modeling.asakusa01 import geometry as g
from modeling.asakusa01.layout import WATER_LIFT, build_layout, ring_height
from modeling.asakusa01.materials import MATERIALS
from modeling.asakusa01.sectors import BUILD_TARGETS, SECTORS, resource_report, sector_assemblies
from tests.test_wa import _paired_edges


def _all(data):
    return {s: sector_assemblies(data, s) for s in BUILD_TARGETS}


def test_assemblies_use_known_materials_and_unique_names():
    data = build_layout()
    names = []
    for sector, assemblies in _all(data).items():
        for a in assemblies:
            names.append(a.name)
            assert all(p.material in MATERIALS for p in a.parts), a.name
    assert len(names) == len(set(names))


def _shifted(box: tuple[g.Vec3, g.Vec3], origin: g.Vec3) -> tuple[g.Vec3, g.Vec3]:
    return tuple(tuple(c[i] + origin[i] for i in range(3)) for c in box)  # type: ignore[return-value]


def test_every_occluder_is_backed_by_geometry():
    # An occluder lies inside the geometry that backs it: the part named after it where its owner has one (a slum or
    # forest card is the part ``cards.placed``/``forest.card_quad`` names by the card's id), else its owners' bounds.
    # Bounds are taken once per assembly and part (a slum district holds thousands of cards and occluders).
    data = build_layout()
    owners: dict[str, list[str]] = {}
    whole: dict[str, tuple[g.Vec3, g.Vec3]] = {}
    own_part: dict[str, list[tuple[g.Vec3, g.Vec3]]] = {}
    for s in SECTORS:
        for a in sector_assemblies(data, s):
            occludes = set(a.meta.get("occludes", []))
            if not occludes:
                continue
            whole[a.name] = _shifted(g.bounds(a.parts), a.origin)
            for p in a.parts:
                if p.name in occludes:
                    own_part.setdefault(p.name, []).append(_shifted(g.bounds([p]), a.origin))
            for oid in occludes:
                owners.setdefault(oid, []).append(a.name)
    for o in data["occluders"]:
        assert o["id"] in owners, o["id"]
        boxes = own_part.get(o["id"]) or [whole[name] for name in owners[o["id"]]]
        lo = [min(b[0][i] for b in boxes) for i in range(3)]
        hi = [max(b[1][i] for b in boxes) for i in range(3)]
        assert all(lo[i] <= o["min"][i] + 0.05 for i in range(3)), o["id"]
        assert all(hi[i] >= o["max"][i] - 0.05 for i in range(3)), o["id"]


def test_ground_ring_and_water_follow_the_ring_height():
    data = build_layout()
    parts = {a.name: a.parts[0] for a in sector_assemblies(data, "riverside")}
    for x, y, z in parts["ground-ring"].vertices:
        assert abs(y - ring_height(math.hypot(x, z))) < 1e-9
    for x, y, z in parts["river-water"].vertices:
        assert abs(y - ring_height(math.hypot(x, z)) - WATER_LIFT) < 1e-9
    for p in (parts["ground-ring"], parts["river-water"]):
        assert all(g.face_normal([p.vertices[i] for i in f])[1] > 0 for f in p.faces)


BUILDINGS = tuple(s for s in ("gate", "hozomon", "hondo", "precinct") if s in SECTORS)


def test_gate_passages_are_clear():
    # Under a gate only floor slabs and the hanging lanterns may reach into the passage, and the lanterns
    # hang above head height.
    data = build_layout()
    gates = {m["sector"]: m for m in data["masses"] if m["kind"] == "gate" and m["sector"] in SECTORS}
    for sector, m in gates.items():
        cx, hw, ground = (m["min"][0] + m["max"][0]) / 2, m["opening"]["half_width"], m["min"][1]
        for a in sector_assemblies(data, sector):
            for p in a.parts:
                lo, hi = g.bounds([p])
                inside = (lo[0] < cx + hw - 1e-6 and hi[0] > cx - hw + 1e-6
                          and lo[2] < m["max"][2] - 1e-6 and hi[2] > m["min"][2] + 1e-6)
                assert not inside or hi[1] <= ground + 0.3 or lo[1] >= ground + 2.6, (a.name, p.name)


def test_buildings_keep_clear_of_the_other_sectors():
    # Eaves overhang their footprints; they must not cut into a neighbour (the Hozomon's skirt roof once
    # reached into the buildings behind the Nakamise).
    data = build_layout()
    for sector in BUILDINGS:
        others = [m for m in data["masses"] if m["sector"] != sector]
        for a in sector_assemblies(data, sector):
            for p in a.parts:
                lo, hi = g.bounds([p])
                for m in others:
                    assert not all(lo[k] < m["max"][k] - 0.02 and m["min"][k] < hi[k] - 0.02 for k in range(3)), \
                        (a.name, p.name, m["id"])


def test_buildings_stay_under_their_layout_height():
    data = build_layout()
    masses = {m["id"]: m for m in data["masses"]}
    for sector in BUILDINGS:
        for a in sector_assemblies(data, sector):
            if a.meta["masses"]:
                top = max(masses[mid]["max"][1] for mid in a.meta["masses"])
                assert g.bounds(a.parts)[1][1] <= top + 0.05, a.name


def test_main_buildings_triangle_budget():
    # Spec 6.7: 600-800k triangles in all; stage 2a gives the four main buildings at most 100k.
    data = build_layout()
    assert sum(resource_report(sector_assemblies(data, s), s)["triangles"] for s in BUILDINGS) <= 100_000


def _r11_backdrop_names(data):
    """Names of the backdrop assemblies of the r11 groups (their layout dicts carry ``"r11": True``)."""
    return {f"backdrop-{item['id']}" for item in data["backdrop"] if item.get("r11")}


def test_backdrop_triangle_budget():
    # Spec 12.5: the old backdrop (everything but the r11 groups) stays at 50k; r11 has its own frame below. r13a
    # Ruling 15: the park's trees and treeline have their own line too (test_backdrop.test_park_cards_budget).
    from tests.test_backdrop import PARK_CARDS
    data = build_layout()
    r11 = _r11_backdrop_names(data)
    report = resource_report(sector_assemblies(data, "backdrop"), "backdrop")
    old = sum(n for name, n in report["triangles_per_object"].items() if name not in r11 and name not in PARK_CARDS)
    assert old <= 50_000
    assert report["triangles_per_object"]["backdrop-skytree"] <= 15_000


def test_r11_backdrop_frame():
    # Decision 17: roadway, bridge, forest, the r11 backdrop groups and river-flotsam fit 45,616 triangles (the build
    # report's count, before build.py refines wear materials). r13 決めたこと 14: the river ends' towers left the frame.
    data = build_layout()
    r11 = _r11_backdrop_names(data)
    assert r11
    parts = {}
    for sector in ("roadway", "bridge", "forest"):
        parts[sector] = resource_report(sector_assemblies(data, sector), sector)["triangles"]
    per_object = resource_report(sector_assemblies(data, "backdrop"), "backdrop")["triangles_per_object"]
    for name in sorted(r11):
        parts[name] = per_object[name]
    flotsam = [a for a in sector_assemblies(data, "riverside") if a.name == "river-flotsam"]
    parts["river-flotsam"] = resource_report(flotsam, "riverside")["triangles"]
    total = sum(parts.values())
    print(f"r11 frame: {total} / 45616 {parts}")
    assert total <= 45_616


def _area(m, f):
    """Area of a polygon face (fan of triangles from its first corner)."""
    p0 = m.vertices[f[0]]
    total = [0.0, 0.0, 0.0]
    for k in range(1, len(f) - 1):
        c = g.cross(g.sub(m.vertices[f[k]], p0), g.sub(m.vertices[f[k + 1]], p0))
        total = [total[i] + c[i] for i in range(3)]
    return math.sqrt(sum(t * t for t in total)) / 2


def test_closed_shapes_are_outward():
    data = build_layout()
    for s in ("backdrop", *BUILDINGS, "nakamise", "overhead", "fair"):
        for a in sector_assemblies(data, s):
            by_name = {p.name: p for p in a.parts}
            for p in a.parts:
                if p.name in a.meta.get("sheets", ()):
                    continue                                    # r13a: the park's lawn, paths and water (test_backdrop)
                if p.name.endswith("-top") and p.name[:-4] in by_name:
                    continue                                    # r13a: a box's roof quad, checked with its walls
                if f"{p.name}-top" in by_name:                  # the walls and their roof quad close the box together
                    roof = by_name[f"{p.name}-top"]
                    at = {v: i for i, v in enumerate(p.vertices)}   # the roof's corners are the walls' own
                    p = g.mesh(p.name, p.vertices,
                               p.faces + tuple(tuple(at[roof.vertices[i]] for i in f) for f in roof.faces), p.material)
                assert g.signed_volume(p) > 0, p.name
                assert _paired_edges(p), p.name
                assert min(_area(p, f) for f in p.faces) > 1e-9, p.name       # final review M-3


def _surface_height(m, x, z):
    """Height of a single-sided sheet at (x, z) from its triangles (barycentric), or None outside it."""
    for f in m.faces:
        for k in range(1, len(f) - 1):
            a, b, c = m.vertices[f[0]], m.vertices[f[k]], m.vertices[f[k + 1]]
            det = (b[2] - c[2]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[2] - c[2])
            if abs(det) < 1e-12:
                continue
            l1 = ((b[2] - c[2]) * (x - c[0]) + (c[0] - b[0]) * (z - c[2])) / det
            l2 = ((c[2] - a[2]) * (x - c[0]) + (a[0] - c[0]) * (z - c[2])) / det
            l3 = 1 - l1 - l2
            if min(l1, l2, l3) >= -1e-9:
                return l1 * a[1] + l2 * b[1] + l3 * c[1]
    return None


def test_water_stays_above_the_ground_ring_over_the_river():
    data = build_layout()
    parts = {a.name: a.parts[0] for a in sector_assemblies(data, "riverside")}
    low = []
    for x in range(-300, 301, 25):
        for z in range(-150, -14, 5):
            w = _surface_height(parts["river-water"], x, z)
            g = _surface_height(parts["ground-ring"], x, z)
            if w is not None and g is not None and w - g < 0.05:
                low.append((x, z, round(w - g, 3)))
    assert low == []


def test_every_layout_mass_is_built_exactly_once():
    data = build_layout()
    built = [mid for s in SECTORS for a in sector_assemblies(data, s) for mid in a.meta.get("masses", [])]
    assert sorted(built) == sorted(m["id"] for m in data["masses"])


def test_blockout_leaves_out_the_masses_of_a_built_sector(monkeypatch):
    from modeling.asakusa01 import sectors
    data = build_layout()

    def placeholders():
        return {mid for a in sector_assemblies(data, "blockout") for mid in a.meta["masses"]}

    monkeypatch.setattr(sectors, "SECTORS", tuple(s for s in sectors.SECTORS if s != "hozomon"))
    assert "gate-hozomon" in placeholders()
    monkeypatch.setattr(sectors, "SECTORS", (*sectors.SECTORS, "hozomon"))
    assert "gate-hozomon" not in placeholders()


def test_main_buildings_keep_their_distance():
    # Eaves of neighbouring buildings must not crowd each other: the Hozomon's skirt roof once nearly
    # touched the pagoda's lowest roof. Every pair of parts from different buildings stays 1 m apart in plan.
    data = build_layout()
    boxes = {s: [g.bounds([p]) for a in sector_assemblies(data, s) for p in a.parts] for s in BUILDINGS}
    for i, s in enumerate(BUILDINGS):
        for t in BUILDINGS[i + 1:]:
            for lo, hi in boxes[s]:
                for lo2, hi2 in boxes[t]:
                    assert not (lo[0] < hi2[0] + 1.0 and lo2[0] < hi[0] + 1.0 and
                                lo[2] < hi2[2] + 1.0 and lo2[2] < hi[2] + 1.0), (s, t)


def test_built_objects_never_take_a_placeholder_name(monkeypatch):
    # Final review I-2: slot keys come from object names, so a real object named like the placeholder it
    # replaces would move the placeholder's slot into its own sector instead of letting --prune delete it.
    from modeling.asakusa01 import sectors
    data = build_layout()
    for s in SECTORS:
        if s == "blockout":
            continue
        monkeypatch.setattr(sectors, "SECTORS", tuple(x for x in SECTORS if x != s))
        placeholders = {a.name for a in sector_assemblies(data, "blockout")}
        monkeypatch.undo()
        assert not placeholders & {a.name for a in sector_assemblies(data, s)}, s
