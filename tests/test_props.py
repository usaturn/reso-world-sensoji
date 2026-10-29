"""The Meshy props of stage 5 (sector ``props``; sub-issue B4)."""
import json
import math
from functools import cache

import pytest

from modeling.asakusa01 import blender_io, gate, pipeline, props, signage, signs
from modeling.asakusa01 import geometry as g
from modeling.asakusa01.layout import build_layout
from modeling.asakusa01.nakamise import GROUND
from modeling.asakusa01.sectors import SECTORS, resource_report, sector_assemblies
from tests import ar_faces
from tests.test_fair import _walk
from tests.test_pipeline import _bundle
from tests.test_sectors import _area
from tests.test_wa import _paired_edges

# What the props keep 5 cm clear of: the signs of A2, the free-standing holograms of A3, the garlands of A4, the
# lantern rows and cables over the streets, and the drones (their own Wiggler sway is checked in test_traffic). #288:
# and the faces of the AR advert devices (the LED screens over the shutters, the rooftop adverts, the sponsors' holos,
# the drones' panels).
CLEARANCE = 0.05
HANGING = ("-signs", "-ticker", "-blades", "-billboard", "plaza-guide", "nakamise-holo")
HANGING_PREFIX = ("holo-garland-", "lanterns-", "cables-", "skydrone-")
# Spec 6.7: 600-800k in all. #87 (Spec r8) gave the near Meshy models more triangles: props about 389k of 758k.
PROPS_BUDGET = 400_000


@cache
def _data():
    return build_layout()


@cache
def _props():
    return sector_assemblies(_data(), "props")


def _meshy(asset=None):
    return [a for a in _props() if "meshy" in a.meta and (asset is None or a.meta["meshy"]["asset"] == asset)]


def _inside(lo, hi, box_lo, box_hi, axes=(0, 2), tol=1e-6):
    return all(box_lo[k] - tol <= lo[k] and hi[k] <= box_hi[k] + tol for k in axes)


def _overlap(lo, hi, lo2, hi2, tol=0.0):
    return all(lo[k] < hi2[k] - tol and lo2[k] < hi[k] - tol for k in range(3))


def test_a_stand_in_box_is_the_model_turned_to_its_facing():
    # The box is the model's bounds at its scale, turned so that the model's front (local -Z) points along the
    # facing, its footprint centred on the requested point and its base on the requested height.
    for facing in (0.0, 90.0, 180.0, 225.0, 270.0):
        a = props.placed("p", "black-car", (3.0, 0.5, -2.0), facing, 1.5)
        w, h, d = props.size("black-car", 1.5)
        lo, hi = g.bounds(a.parts)
        assert abs((lo[0] + hi[0]) / 2 - 3.0) < 1e-6 and abs((lo[2] + hi[2]) / 2 + 2.0) < 1e-6
        assert abs(lo[1] - 0.5) < 1e-6 and abs(hi[1] - lo[1] - h) < 1e-6
        box = a.parts[0]
        fx, fz = props.front(facing)
        along = [v[0] * fx + v[2] * fz for v in box.vertices]
        across = [v[0] * fz - v[2] * fx for v in box.vertices]
        assert abs(max(along) - min(along) - d) < 1e-6 and abs(max(across) - min(across) - w) < 1e-6, facing


def test_blender_turns_a_model_the_same_way_as_its_stand_in():
    # build.py turns the model by ``facing_to_blender_z`` about Blender's Z; the model's front is Blender -Y. Mapped
    # back to Resonite (x, z) = (Blender x, Blender y), the front must point along the facing, like the box's.
    for facing in (0.0, 90.0, 180.0, 225.0, 270.0, 33.0):
        phi = blender_io.facing_to_blender_z(facing)
        bx, by = 0.0 * math.cos(phi) + 1.0 * math.sin(phi), 0.0 * math.sin(phi) - 1.0 * math.cos(phi)
        fx, fz = props.front(facing)
        assert abs(bx - fx) < 1e-9 and abs(by - fz) < 1e-9, facing


def test_the_gods_stand_on_the_south_plinths_behind_the_screens():
    # Seen from the street the wind god stands on the right (east) and the thunder god on the left, each on the
    # plinth of a south bay, between the screen in front and the partition behind, inside the bay's walls.
    m = next(x for x in _data()["masses"] if x["id"] == "gate-kaminarimon")
    parts = {p.name: g.bounds([p]) for p in gate.kaminarimon_parts(m)}
    for name, side in (("props-fujin", "+1"), ("props-raijin", "-1")):
        a = next(x for x in _props() if x.name == name)
        lo, hi = g.bounds(a.parts)
        plo, phi = parts[f"plinth-s{side}"]
        assert abs(lo[1] - phi[1]) < 1e-6 and (lo[0] > 0) == (side == "+1"), name
        assert parts[f"screen-s{side}-sill"][1][2] < lo[2] and hi[2] < parts[f"partition{side}"][0][2], name
        walls = sorted([parts[f"inner-wall{side}"], parts[f"outer-wall{side}"]], key=lambda b: b[0][0])
        assert walls[0][1][0] < lo[0] and hi[0] < walls[1][0][0], name
        assert plo[0] < (lo[0] + hi[0]) / 2 < phi[0] and plo[2] < (lo[2] + hi[2]) / 2 < phi[2], name
        assert a.meta["meshy"]["facing"] == 180.0, name


def test_goods_sit_on_the_counters_of_open_shops():
    # Every piece of goods stands on the counter of an open shop, its footprint on the counter top; a vendor stands
    # on the shop floor inside the shop row, its whole box in front of the shelves (the model's head and back sit at
    # the back of its box, so a box sunk into the shelves hides the head) and behind the counter's street face.
    shops = {(s["row"], s["bay"]): s for s in props.shops(_data())}
    vendors = 0
    for a in _meshy():
        if not a.name.startswith(("props-w", "props-e")):
            continue
        row, bay = a.name.split("-")[1:3]
        shop = shops[(row, int(bay))]
        assert not shop["closed"], a.name
        lo, hi = g.bounds(a.parts)
        clo, chi = shop["counter"]
        if a.meta["meshy"]["asset"] == "vendor-droid":
            vendors += 1
            slo, shi = shop["shelves"]
            assert abs(lo[1] - shop["floor"]) < 1e-6, a.name
            assert max(abs(lo[0]), abs(hi[0])) <= min(abs(slo[0]), abs(shi[0])), a.name     # clear of the shelves
            assert min(abs(lo[0]), abs(hi[0])) > min(abs(clo[0]), abs(chi[0])), a.name      # out of the street
            assert _inside(lo, hi, shop["mass"]["min"], shop["mass"]["max"]), a.name
            assert shop["z"][0] < lo[2] and hi[2] < shop["z"][1], a.name
        else:
            assert abs(lo[1] - chi[1]) < 1e-6 and _inside(lo, hi, clo, chi), a.name
    assert vendors == len(props.VENDORS)


def test_each_price_tag_floats_over_its_goods_and_shows_its_price():
    # A tag hangs over the middle of its goods, above them and under the shop's upper floor, shows the cell of
    # ``signage.PRICE_TAGS`` priced for that kind of goods, and reads from the street (U to the visitor's right).
    atlas = signage.ATLASES["holo-prices"]
    goods = {a.name: a for a in _meshy()}
    tags = {(a.name.split("-")[1], p.name): p for a in _props() if a.name.endswith("-prices") for p in a.parts}
    assert tags
    count = 0
    for a in goods.values():
        if not a.name.startswith(("props-w", "props-e")) or a.meta["meshy"]["asset"] == "vendor-droid":
            continue
        row, bay, j = a.name.split("-")[1], a.name.split("-")[2], a.name.rsplit("-", 1)[1]
        tag = tags[(row, f"tag-{bay}-{int(j) - 1}")]
        count += 1
        lo, hi = g.bounds(a.parts)
        tlo, thi = g.bounds([tag])
        assert lo[0] < (tlo[0] + thi[0]) / 2 < hi[0] and lo[2] < (tlo[2] + thi[2]) / 2 < hi[2], a.name
        floor = next(m for m in _data()["masses"] if m["id"] == f"shops-{row}")["min"][1]
        assert hi[1] < tlo[1] and thi[1] < floor + GROUND, a.name
        cell = [k for k, (asset, _) in enumerate(signage.PRICE_TAGS) if asset == a.meta["meshy"]["asset"]][0]
        u0, v0, u1, v1 = atlas.cell_uv(cell, 0.005)
        assert all(u0 - 1e-9 <= u <= u1 + 1e-9 and v0 - 1e-9 <= v <= v1 + 1e-9 for u, v in tag.uv), a.name
        near = min(abs(v[0]) for v in tag.vertices)
        front = [(v, uv) for v, uv in zip(tag.vertices, tag.uv) if abs(v[0]) < near + 1e-6]
        right = -1.0 if front[0][0][0] > 0 else 1.0           # looking east, the visitor's right is south (-Z)
        across = sorted(front, key=lambda t: t[0][2] * right)
        assert max(uv[0] for _, uv in across[:2]) < min(uv[0] for _, uv in across[2:]), a.name
    assert count == len(tags)


def test_partitions_stand_between_open_shops_clear_of_their_counters_shelves_and_posts():
    # A partition stands on the line between two open neighbours and touches none of the row's posts, counters or
    # shelves (1 cm of play); it rises from the shop floor and stays inside the row.
    rows = {m["id"].removeprefix("shops-"): m for m in _data()["masses"] if m["kind"] == "shop-row"}
    from modeling.asakusa01.nakamise import shop_row
    for a in (a for a in _props() if a.name.endswith("-partitions")):
        m = rows[a.name.split("-")[1]]
        bays: list = []
        row_parts = [p for p in shop_row(m, bays) if p.name.startswith(("post", "counter", "shelves"))]
        lines = {round((x[1] + y[0]) / 2, 6) for x, y in zip(bays, bays[1:]) if not x[2] and not y[2]}
        for p in a.parts:
            lo, hi = g.bounds([p])
            assert round((lo[2] + hi[2]) / 2, 6) in lines, (a.name, p.name)
            assert _inside(lo, hi, m["min"], m["max"]), (a.name, p.name)
            for q in row_parts:
                assert not _overlap(lo, hi, *g.bounds([q]), 0.01) or q.name.startswith("shop-floor"), (a.name, p.name, q.name)


def test_stall_props_stand_on_their_mounts_inside_their_stalls():
    # The fair's goods and machines stand inside the body of their stall, on the surface of their mount (the counter,
    # the mat) or on the ground for the floor mounts and the mask wall, clear of the counter.
    data = _data()
    masses = {m["id"]: m for m in data["masses"]}
    stalls = {a.meta["trade"]: a for a in sector_assemblies(data, "fair")}
    for a in _meshy():
        if not a.name.startswith("props-fair-"):
            continue
        trade = a.name.removeprefix("props-fair-").rsplit("-" + a.meta["meshy"]["asset"], 1)[0]
        stall = stalls[trade]
        asset, mount_id, _ = props.STALL_PROPS[trade]
        m = masses[stall.meta["masses"][0]]
        lo, hi = g.bounds(a.parts)
        assert _inside(lo, hi, m["min"], m["max"]), a.name
        mount = next(mt for mt in stall.meta["mounts"] if mt["id"] == mount_id)
        base = m["min"][1] if mount_id in props.AGAINST_WALL else mount["center"][1]
        assert abs(lo[1] - base) < 1e-6, a.name
        if mount_id in props.AGAINST_WALL:
            counter = next(p for p in stall.parts if p.name == "counter")
            assert not _overlap(lo, hi, *g.bounds([counter])), a.name


def test_floor_props_fill_their_rooms_so_the_colliders_cover_them():
    # Each prop with a layout room lies inside the room's mass (its collider), filling it on its tightest side.
    data = _data()
    colliders = {c["id"]: c for c in data["colliders"]}
    rooms = {m["id"]: m for m in data["masses"] if m["sector"] == "props"}
    seen = set()
    for a in _props():
        for mid in a.meta.get("masses", []):
            m = rooms[mid]
            seen.add(mid)
            lo, hi = g.bounds(a.parts)
            assert _inside(lo, hi, m["min"], m["max"], (0, 1, 2), 1e-3), a.name
            assert f"col-{mid}" in colliders
            fill = max((hi[k] - lo[k]) / (m["max"][k] - m["min"][k]) for k in range(3))
            assert fill > 0.97, (a.name, fill)
    assert seen == set(rooms)


def test_props_keep_clear_of_the_signs_holograms_and_wires():
    data = _data()
    hanging = [(a.name, p.name, g.bounds([g.transformed(p, 0.0, a.origin)])) for s in SECTORS if s != "props"
               for a in sector_assemblies(data, s) if a.name.endswith(HANGING) or a.name.startswith(HANGING_PREFIX)
               for p in a.parts]                    # a drone's parts are round its pivot (``a.origin``)
    assert {n.rsplit("-", 1)[1] for n, _, _ in hanging if n.endswith(HANGING[:4])} == {"signs", "ticker", "blades",
                                                                                         "billboard"}
    faces = ar_faces.quads()
    assert {q.name.split("-")[0] for q in faces} >= {"shutter", "billboard", "sponsor", "drone"}
    hanging += [(q.name, q.name, g.bounds([q])) for q in faces]
    for prefix in HANGING_PREFIX:                    # a renamed kind would drop out unnoticed (C2's drone- prefix did)
        assert any(n.startswith(prefix) for n, _, _ in hanging), prefix
    for a in _props():
        for p in a.parts:
            lo, hi = g.bounds([p])
            for name, part, (qlo, qhi) in hanging:
                assert not _overlap([v - CLEARANCE for v in lo], [v + CLEARANCE for v in hi], qlo, qhi), \
                    (a.name, p.name, name, part)


def test_visitors_still_walk_everywhere_round_the_props():
    # With the props' colliders in the layout: the gate's passage, both shop fronts down Nakamise, the guide on the
    # plaza, the post's door between the kadomatsu, the front of each rickshaw and of the incense burner and the
    # fortune machine stay reachable from the spawn (the precinct's spots count as blocked, as for the stalls).
    reached = _walk(_data())
    for x, z in ((0.0, 10.5), (-3.0, 50.0), (3.0, 50.0), (0.0, 93.0), (-9.0, 2.2), (-19.9, 0.0), (0.0, 120.0)):
        assert reached(x, z), (x, z)
    for m in (m for m in _data()["masses"] if m["sector"] == "props"):
        fx, fz = props.front(m["facing"])
        cx, cz = (m["min"][0] + m["max"][0]) / 2, (m["min"][2] + m["max"][2]) / 2
        reach = max(m["max"][0] - m["min"][0], m["max"][2] - m["min"][2]) / 2 + 1.0     # past the grid's margin
        if m["id"] in ("prop-jokoro", "prop-omikuji"):
            reach += 2.6                                  # outside the spot the prop stands on
        assert reached(cx + fx * reach, cz + fz * reach), m["id"]


def test_the_burner_smokes_and_holo_goldfish_circle_over_the_tub():
    # Stage 7 (D; Spec 6.5, 5.2): the smoke hangs on the incense burner and rises from inside its bowl (its foot
    # within the burner's box, below the roof) to well over its roof; the holo goldfish hang on the goldfish tub,
    # level, inside its footprint, at the water under the rim.
    effects = {a.name: a for a in _props() if a.kind in ("smoke", "goldfish")}
    assert sorted(effects) == ["props-fair-goldfish-goldfish-tub-holo", "props-jokoro-smoke"]
    models = {a.name: a for a in _meshy()}
    for a in effects.values():
        owner = models[a.meta["parent"]]
        lo, hi = g.bounds(a.parts)
        olo, ohi = g.bounds(owner.parts)
        assert _inside(lo, hi, olo, ohi), a.name
        if a.kind == "smoke":
            assert {p.material for p in a.parts} == {"holo_smoke"}
            assert olo[1] + 0.5 * (ohi[1] - olo[1]) < lo[1] < ohi[1] - 0.5 and hi[1] > ohi[1] + 1.5, a.name
        else:
            assert {p.material for p in a.parts} == {"holo_goldfish"} and hi[1] - lo[1] < 0.01, a.name
            assert olo[1] + 0.5 * (ohi[1] - olo[1]) < lo[1] and hi[1] < ohi[1], a.name


def test_the_black_car_wears_its_crest_badge_on_its_grille():
    # #94: the crest badge is its own small model (badge.py) in the car's frame, so it goes where the car goes: the
    # car's position, facing and scale; it sits at the car's front end and hangs on the car. Lifted off the grille's
    # dome (so the decimated car stays behind it), it stands a millimetre proud of the car's box, but stays inside the
    # car's room, its collider.
    models = {a.name: a for a in _meshy()}
    car, badge = models["props-black-car"], models["props-black-car-badge"]
    assert badge.meta["parent"] == car.name and badge.meta["masses"] == []
    assert all(badge.meta["meshy"][k] == car.meta["meshy"][k] for k in ("position", "facing", "scale"))
    lo, hi = g.bounds(badge.parts)
    clo, chi = g.bounds(car.parts)
    room = next(m for m in _data()["masses"] if m["id"] == car.meta["masses"][0])
    assert _inside(lo, hi, room["min"], room["max"], (0, 1, 2), 1e-6)
    fx, fz = props.front(car.meta["meshy"]["facing"])
    centre = [(lo[k] + hi[k]) / 2 for k in range(3)]
    middle = [(clo[k] + chi[k]) / 2 for k in range(3)]
    reach = (centre[0] - middle[0]) * fx + (centre[2] - middle[2]) * fz
    half = max((v[0] - middle[0]) * fx + (v[2] - middle[2]) * fz for p in car.parts for v in p.vertices)
    assert half - 0.15 < reach <= half, (reach, half)


def test_the_smoke_texture_repeats_up_the_ribbons_without_a_seam():
    # The Panner2D drifts the smoke texture up for ever, so its top row must run on into its bottom row like any two
    # neighbouring rows do (each strand makes whole waves down the picture, drawn over the ends before the blur).
    rows = signs.incense_smoke().convert("L")
    w, h = rows.size
    px = rows.load()

    def step(a, b):
        return sum(abs(px[x, a] - px[x, b]) for x in range(w)) / w

    inner = max(step(y, y + 1) for y in range(h - 1))
    assert step(h - 1, 0) <= inner + 1.0


def test_generated_props_are_closed_and_outward():
    for a in (a for a in _props() if "meshy" not in a.meta):
        for p in a.parts:
            assert g.signed_volume(p) > 0 and _paired_edges(p), (a.name, p.name)
            assert min(_area(p, f) for f in p.faces) > 1e-9, (a.name, p.name)


def test_props_triangle_budget():
    assert resource_report(_props(), "props")["triangles"] <= PROPS_BUDGET


# --------------------------------------------------------------------------- one mesh per kind (pipeline)


def _vertex(x, n):
    return {"position": {"x": x, "y": 0.0, "z": 0.0}, "normal": {"x": 0.0, "y": n, "z": 1.0},
            "tangent": {"x": n, "y": 0.0, "z": 0.0, "w": -1.0}, "uvs": [{"$type": "2D", "uv": {"x": x, "y": 0.0}}]}


def _props_bundle(root, meshes):
    """The ``props`` bundle with one object per ``meshes`` entry (name -> vertex x values), each with its own mesh."""
    d = root / "props-v1"
    bundle = json.loads((d / "model.apply.json").read_text(encoding="utf-8"))
    bundle["children"] = bundle["children"][1:]           # keep the providers, drop the fixture's object
    for k, (name, xs) in enumerate(meshes.items()):
        mesh = {"submeshes": [{"$type": "triangles", "indices": [0, 1, 2]}],
                "vertices": [_vertex(x, 0.1 * k) for x in xs]}       # normals/tangents differ like the exporter's
        (d / f"mesh_{name}.mesh.json").write_text(json.dumps(mesh), encoding="utf-8")
        bundle["assets"][f"mesh_{name}"] = {"kind": "mesh", "source": f"mesh_{name}.mesh.json"}
        bundle["children"].insert(k, {"slot": {"key": f"object_{name}", "name": name}, "components": [
            {"key": f"mesh_{name}", "type": "FrooxEngine.StaticMesh", "fields": {"URL": f"$asset:mesh_{name}"}},
            {"key": f"renderer_{name}", "type": "FrooxEngine.MeshRenderer",
             "fields": {"Mesh": f"$component:mesh_{name}", "Materials": ["$component:mat_shared"]}}]})
    (d / "model.apply.json").write_text(json.dumps(bundle), encoding="utf-8")


@pytest.fixture
def shared(tmp_path, monkeypatch):
    for k, s in enumerate((*SECTORS, "range-test")):
        _bundle(tmp_path, s)         # every sector's object: the same geometry, tangents as the exporter leaves them
        mesh = {"submeshes": [{"$type": "triangles", "indices": [0, 1, 2]}],
                "vertices": [_vertex(x, 0.01 * k) for x in (0.0, 1.0, 2.0)]}
        (tmp_path / f"{s}-v1" / "mesh_a.mesh.json").write_text(json.dumps(mesh), encoding="utf-8")
    _props_bundle(tmp_path, {"cat-1": [0.0, 1.0, 2.0], "cat-2": [0.0, 1.0, 2.0], "car": [0.0, 1.0, 3.0],
                             "cat-3": [0.0, 1.0, 2.0]})
    monkeypatch.setattr(pipeline, "layout_lights", lambda layout: [])
    monkeypatch.setattr(pipeline.ar_runtime, "extend_world_manifest", lambda doc, screens, registry: None)
    monkeypatch.setattr(pipeline, "traffic_drivers", lambda: [])
    monkeypatch.setattr(pipeline.blade_runtime, "extend_world_manifest", lambda doc, screens: None)
    return pipeline.build_world_manifest(tmp_path, build_layout())


def _node(doc, name):
    return next(n for n in pipeline._walk(doc) if n["slot"].get("name") == name)


def test_copies_of_one_mesh_share_the_first_copys_static_mesh(shared):
    # Objects whose mesh files hold the same geometry (normals and tangents aside) render the first one's StaticMesh;
    # the copies lose their own and their mesh assets go. A different mesh keeps its own.
    first = _node(shared, "cat-1")
    key = next(c["key"] for c in first["components"] if c["type"] == "FrooxEngine.StaticMesh")
    for name in ("cat-2", "cat-3"):
        node = _node(shared, name)
        assert [c["type"] for c in node["components"]] == ["FrooxEngine.MeshRenderer"], name
        assert node["components"][0]["fields"]["Mesh"] == f"$component:{key}", name
    car = _node(shared, "car")
    assert {c["type"] for c in car["components"]} == {"FrooxEngine.StaticMesh", "FrooxEngine.MeshRenderer"}
    meshes = {a["source"] for a in shared["assets"].values() if a["kind"] == "mesh"}
    assert {"props-v1/mesh_cat-1.mesh.json", "props-v1/mesh_car.mesh.json"} <= meshes
    assert not {"props-v1/mesh_cat-2.mesh.json", "props-v1/mesh_cat-3.mesh.json"} & meshes


def test_other_sectors_keep_their_own_meshes(shared):
    # Only the sectors in SHARED_MESH_SECTORS share: every other sector has an object with the same mesh, and each
    # keeps its StaticMesh.
    for top in shared["children"]:
        if top["slot"]["key"] in ("sector-props", "colliders"):
            continue
        types = [c["type"] for n in pipeline._walk(top) for c in n.get("components", [])]
        assert "FrooxEngine.StaticMesh" in types, top["slot"]["key"]


def test_a_sector_shares_only_its_own_meshes(tmp_path, monkeypatch):
    # With a second sector sharing too (C2 adds traffic, which comes before props): the fixture's traffic object has
    # the same geometry as the props cats, yet the cats keep pointing at a props StaticMesh and traffic keeps its own.
    for k, s in enumerate((*SECTORS, "range-test")):
        _bundle(tmp_path, s)
        mesh = {"submeshes": [{"$type": "triangles", "indices": [0, 1, 2]}],
                "vertices": [_vertex(x, 0.01 * k) for x in (0.0, 1.0, 2.0)]}
        (tmp_path / f"{s}-v1" / "mesh_a.mesh.json").write_text(json.dumps(mesh), encoding="utf-8")
    _props_bundle(tmp_path, {"cat-1": [0.0, 1.0, 2.0], "cat-2": [0.0, 1.0, 2.0]})
    monkeypatch.setattr(pipeline, "layout_lights", lambda layout: [])
    monkeypatch.setattr(pipeline.ar_runtime, "extend_world_manifest", lambda doc, screens, registry: None)
    monkeypatch.setattr(pipeline, "traffic_drivers", lambda: [])
    monkeypatch.setattr(pipeline.blade_runtime, "extend_world_manifest", lambda doc, screens: None)
    monkeypatch.setattr(pipeline, "SHARED_MESH_SECTORS", ("traffic", "props"))
    doc = pipeline.build_world_manifest(tmp_path, build_layout())
    props_keys = {c["key"] for t in doc["children"] if t["slot"]["key"] == "sector-props" for n in pipeline._walk(t)
                  for c in n.get("components", []) if c["type"] == "FrooxEngine.StaticMesh"}
    assert len(props_keys) == 1
    assert _node(doc, "cat-2")["components"][0]["fields"]["Mesh"] == f"$component:{next(iter(props_keys))}"
    traffic = next(t for t in doc["children"] if t["slot"]["key"] == "sector-traffic")
    assert any(c["type"] == "FrooxEngine.StaticMesh" for n in pipeline._walk(traffic) for c in n.get("components", []))


def test_each_shops_goods_follow_its_name_board():
    # Wave 3 M-5: ``props.shops`` names a shop by the cell its board shows (``signage.shop_cell``). Read the boards
    # back from the built signs, so a change to how rows or cells are counted cannot silently put the goods of one
    # shop under another shop's name.
    data = _data()
    atlas = signage.ATLASES["sign-boards"]
    cells = {atlas.cell_uv(k, 0.01): k for k in range(atlas.cells)}
    boards = {a.name.removeprefix("nakamise-").removesuffix("-signs"): {p.name: p for p in a.parts}
              for a in sector_assemblies(data, "nakamise") if a.name.endswith("-signs")}
    listing = props.shops(data)
    assert len(listing) == sum(len(b) for b in boards.values())
    for shop in listing:
        board = boards[shop["row"]][f"board-{shop['bay']}"]
        us, vs = [u for u, _ in board.uv], [v for _, v in board.uv]
        cell = cells[(min(us), min(vs), max(us), max(vs))]
        assert signage.SHOP_NAMES[cell % len(signage.SHOP_NAMES)][0] == shop["name"], (shop["row"], shop["bay"])


def test_the_offering_box_stands_on_the_porch_clear_of_the_hall():
    # #87 (Spec 4.1, 5.2): the offering box stands on the hondo's porch, inside its footprint, clear of the hall's
    # pillars and doors (another sector's geometry), and leaves the porch viewpoint in front of it; its screen and
    # plaque face the steps (south).
    data = _data()
    masses = {m["id"]: m for m in data["masses"]}
    porch = masses["hondo-porch"]
    box = next(a for a in _props() if a.name == "props-offering-box")
    lo, hi = g.bounds(box.parts)
    assert abs(lo[1] - porch["max"][1]) < 1e-6 and _inside(lo, hi, porch["min"], porch["max"])
    hall = next(a for a in sector_assemblies(data, "hondo") if a.name == "hondo-hall")
    for p in (p for p in hall.parts if p.name.startswith(("pillar-s", "door-"))):
        assert not _overlap([v - CLEARANCE for v in lo], [v + CLEARANCE for v in hi], *g.bounds([p])), p.name
    eye = next(v for v in data["viewpoints"] if abs(v[1] - (porch["max"][1] + 1.6)) < 1e-6)
    assert eye[2] < masses["offering-box"]["min"][2]
    for name in ("screen", "plaque"):                # read left to right from the south: U grows eastwards (+X)
        part = next(p for p in box.parts if p.name == name)
        south = min(v[2] for v in part.vertices)
        face = sorted((v[0], uv[0]) for v, uv in zip(part.vertices, part.uv) if v[2] < south + 1e-6)
        assert face[0][1] < face[-1][1], name
