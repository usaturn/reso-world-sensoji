"""Sky traffic (stage 6): lanes fly nose first and keep clear of the world and of each other, drones sway clear of
it, everything stays inside the drawn range and the budget, and the manifest drives every traffic hub.

A car or a drone is a Meshy copy; its part here is the box of the copy's bounds, which the checks use."""
import json
import math
from functools import cache

import pytest

from modeling.asakusa01 import geometry as g
from modeling.asakusa01 import pipeline, traffic
from modeling.asakusa01.layout import RANGE_MARKERS, build_layout
from modeling.asakusa01.props import MESHY_DIR
from modeling.asakusa01.sectors import SECTORS, resource_report, sector_assemblies
from tests.test_pipeline import _bundle
from tests.test_wa import _paired_edges

MARGIN = 3.0          # clearance round the ring a lane's vehicles sweep (m)
SWAY_MARGIN = 0.5     # clearance round a drone's reach (m)
DRIVES = {"airlane": "spin", "drone": "wiggle"}     # hub kinds


@cache
def _world():
    """Every other sector's parts in world coordinates, with their bounds."""
    data = build_layout()
    parts = []
    for s in SECTORS:
        if s == "traffic":
            continue
        for a in sector_assemblies(data, s):
            for p in a.parts:
                w = g.transformed(p, 0.0, a.origin)
                parts.append((f"{a.name}/{p.name}", w, *g.bounds([w])))
    return parts


def _traffic(kind=None):
    return [a for a in sector_assemblies(build_layout(), "traffic") if kind is None or a.kind == kind]


def _hung(hub):
    """Everything hanging on ``hub``, as outlines about the hub's origin."""
    return [g.transformed(p, 0.0, g.sub(a.origin, hub.origin))
            for a in _traffic() if a.meta.get("parent") == hub.name for p in a.parts]


def _sweep(hub):
    """The ring a lane's cars sweep round its axis: the radii and world heights of all their outlines' corners."""
    parts = _hung(hub)
    rs = [math.hypot(v[0], v[2]) for p in parts for v in p.vertices]
    ys = [v[1] + hub.origin[1] for p in parts for v in p.vertices]
    return min(rs), max(rs), min(ys), max(ys)


def _reach(hub):
    """How far from its pivot any point of a drone or its panel gets, whichever way the Wiggler turns it."""
    return max(math.dist((0.0, 0.0, 0.0), v) for p in _hung(hub) for v in p.vertices)


def _plan_segment(m):
    """r12 Ruling 5: the footprint in plan of a flat upright quad (4 vertices over one line: a forest card) as its two
    ends, or None for any other part."""
    if len(m.vertices) != 4:
        return None
    pts = [(v[0], v[2]) for v in m.vertices]
    a, b = max(((p, q) for p in pts for q in pts), key=lambda pq: math.dist(*pq))
    span = math.dist(a, b)
    if span < 1e-9 or any(abs((p[0] - a[0]) * (b[1] - a[1]) - (p[1] - a[1]) * (b[0] - a[0])) > 1e-6 * span
                          for p in pts):
        return None
    return a, b


def _segment_distance(p, a, b):
    """Distance in plan from the point ``p`` to the segment ``a``-``b``."""
    dx, dz = b[0] - a[0], b[1] - a[1]
    t = min(max(((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / (dx * dx + dz * dz), 0.0), 1.0)
    return math.dist(p, (a[0] + t * dx, a[1] + t * dz))


def _lane_hits(axis, r1, r2, y1, y2, parts):
    """Parts that reach into the ring ``r1``..``r2`` round the vertical axis through ``axis`` (x, z), between the
    heights ``y1``..``y2``. A flat upright quad is judged by its own segment in plan (r12 Ruling 5: its distances from
    the axis run from the segment's nearest point to its farther end); every other part by its bounds."""
    hits = []
    for name, m, lo, hi in parts:
        if hi[1] < y1 or lo[1] > y2:
            continue
        seg = _plan_segment(m)
        if seg:
            near = _segment_distance(axis, *seg)
            far = max(math.dist(axis, e) for e in seg)
        else:
            nx, nz = min(max(axis[0], lo[0]), hi[0]), min(max(axis[1], lo[2]), hi[2])
            near = math.hypot(nx - axis[0], nz - axis[1])
            far = max(math.hypot(x - axis[0], z - axis[1]) for x in (lo[0], hi[0]) for z in (lo[2], hi[2]))
        if near <= r2 and far >= r1:
            hits.append(name)
    return hits


def _closest_on_triangle(p, a, b, c):
    """The point of triangle ``abc`` nearest to ``p`` (Ericson, Real-Time Collision Detection 5.1.5)."""
    ab, ac, ap = g.sub(b, a), g.sub(c, a), g.sub(p, a)
    d1, d2 = g.dot(ab, ap), g.dot(ac, ap)
    if d1 <= 0 and d2 <= 0:
        return a
    bp = g.sub(p, b)
    d3, d4 = g.dot(ab, bp), g.dot(ac, bp)
    if d3 >= 0 and d4 <= d3:
        return b
    vc = d1 * d4 - d3 * d2
    if vc <= 0 and d1 >= 0 and d3 <= 0:
        return tuple(a[i] + ab[i] * d1 / (d1 - d3) for i in range(3))
    cp = g.sub(p, c)
    d5, d6 = g.dot(ab, cp), g.dot(ac, cp)
    if d6 >= 0 and d5 <= d6:
        return c
    vb = d5 * d2 - d1 * d6
    if vb <= 0 and d2 >= 0 and d6 <= 0:
        return tuple(a[i] + ac[i] * d2 / (d2 - d6) for i in range(3))
    va = d3 * d6 - d5 * d4
    if va <= 0 and d4 - d3 >= 0 and d5 - d6 >= 0:
        w = (d4 - d3) / ((d4 - d3) + (d5 - d6))
        return tuple(b[i] + (c[i] - b[i]) * w for i in range(3))
    v, w = vb / (va + vb + vc), vc / (va + vb + vc)
    return tuple(a[i] + ab[i] * v + ac[i] * w for i in range(3))


def _sphere_hits(centre, radius, parts):
    """Parts with a triangle closer than ``radius`` to ``centre``."""
    hits = []
    for name, w, lo, hi in parts:
        if any(lo[i] - radius > centre[i] or hi[i] + radius < centre[i] for i in range(3)):
            continue
        if any(math.dist(_closest_on_triangle(centre, w.vertices[f[0]], w.vertices[f[k]], w.vertices[f[k + 1]]),
                         centre) < radius for f in w.faces for k in range(1, len(f) - 1)):
            hits.append(name)
    return hits


def test_every_traffic_hub_has_one_drive_and_carries_the_rest():
    # Only the hubs are driven; a car or a drone that does not hang on its hub would stay still.
    drives = traffic.drivers()
    assert len({d["owner"] for d in drives}) == len(drives)
    hubs = {a.name: a for a in _traffic() if a.kind in DRIVES}
    assert {n: DRIVES[a.kind] for n, a in hubs.items()} == {d["owner"]: d["kind"] for d in drives}
    assert all(a.meta.get("empty") and not a.parts for a in hubs.values())
    assert all(a.meta.get("parent") in hubs for a in _traffic() if a.name not in hubs)


def test_meshy_bounds_turn_blenders_axes_into_resonites():
    # B3's meta.json gives Blender's x, y (front -Y), z (up); a car read without the swap would stand 5 m tall.
    lo, hi = traffic.meshy_bounds(traffic.CAR)
    assert lo[1] == 0.0 and hi[2] - lo[2] > hi[0] - lo[0] > hi[1] - lo[1]


def test_cars_fly_nose_first():
    # A Spinner with a positive speed about +Y turns +Z towards +X, so the bearing of each car grows; the bearing
    # its front faces must be that of its motion, or the lane flies backwards.
    speeds = {d["owner"]: d["speed"][1] for d in traffic.drivers() if d["kind"] == "spin"}
    hubs = {a.name: a for a in _traffic("airlane")}
    cars = _traffic("aircar")
    assert cars
    for a in cars:
        hub = hubs[a.meta["parent"]]
        rel = g.sub(a.origin, hub.origin)
        phi = math.atan2(rel[0], rel[2])
        sign = math.copysign(1.0, speeds[hub.name])
        motion = (sign * math.cos(phi), 0.0, -sign * math.sin(phi))
        facing = math.radians(a.meta["meshy"]["facing"])
        assert g.dot((math.sin(facing), 0.0, math.cos(facing)), motion) > 0.99, a.name


def test_the_clearance_checks_see_the_world():
    # A ring through Nakamise at roof height and a pivot inside the Kaminarimon's roof must be caught.
    parts = _world()
    assert _lane_hits((0.0, 60.0), 0.0, 30.0, 0.0, 20.0, parts)
    assert _sphere_hits((0.0, 12.0, 10.5), 2.0, parts)
    # r12 Ruling 5: a flat upright quad running diagonally past a ring is caught only where it really crosses it,
    # though its bounds reach in either way; a box with the same bounds is caught.
    def part(name, mesh):
        return (name, mesh, *g.bounds([mesh]))

    def quad(name, x0, z0, x1, z1):
        return part(name, g.MeshData(name, ((x0, 0.0, z0), (x1, 0.0, z1), (x1, 10.0, z1), (x0, 10.0, z0)),
                                     ((0, 1, 2, 3),), "rail"))

    past = quad("past", 100.0, 0.0, 0.0, 100.0)          # nearest the axis at 70.7 m, its bounds' corner at 0 m
    through = quad("through", 100.0, 0.0, 0.0, 40.0)      # crosses the ring of 40-50 m
    box = part("box", g.box("box", (50.0, 5.0, 50.0), (100.0, 10.0, 100.0), "rail"))
    assert _lane_hits((0.0, 0.0), 40.0, 50.0, 0.0, 20.0, [past, through, box]) == ["through", "box"]


def test_lanes_keep_clear_of_the_world():
    parts = _world()
    lanes = _traffic("airlane")
    assert lanes
    for a in lanes:
        r1, r2, y1, y2 = _sweep(a)
        axis = (a.origin[0], a.origin[2])
        assert _lane_hits(axis, r1 - MARGIN, r2 + MARGIN, y1 - MARGIN, y2 + MARGIN, parts) == [], a.name


def test_lanes_keep_clear_of_each_other():
    lanes = _traffic("airlane")
    for i, a in enumerate(lanes):
        for b in lanes[i + 1:]:
            (ar1, ar2, ay1, ay2), (br1, br2, by1, by2) = _sweep(a), _sweep(b)
            apart = (math.dist((a.origin[0], a.origin[2]), (b.origin[0], b.origin[2])) > ar2 + br2 + MARGIN
                     or ay2 + MARGIN < by1 or by2 + MARGIN < ay1)
            same_axis = a.origin[0] == b.origin[0] and a.origin[2] == b.origin[2]
            rings_apart = same_axis and (ar2 + MARGIN < br1 or br2 + MARGIN < ar1)
            assert apart or rings_apart, (a.name, b.name)


def test_drones_sway_clear_of_the_world_and_of_each_other():
    # A drone turns about its pivot, so every point of it and its panel stays within its reach of the pivot:
    # nothing else may come that close (the gates' eaves, the shop rows, the cables, the signs and the holos).
    parts = _world()
    drones = _traffic("drone")
    assert drones
    for a in drones:
        assert _sphere_hits(a.origin, _reach(a) + SWAY_MARGIN, parts) == [], a.name
    for i, a in enumerate(drones):
        for b in drones[i + 1:]:
            assert math.dist(a.origin, b.origin) > _reach(a) + _reach(b) + SWAY_MARGIN, (a.name, b.name)


def test_traffic_stays_inside_the_drawn_range():
    # Stage 1 saw every range marker drawn, out to the farthest; a car beyond it would vanish.
    drawn = max(d for d, _ in RANGE_MARKERS)
    for a in _traffic():
        if a.kind in DRIVES:
            reach = _sweep(a)[1] if a.kind == "airlane" else _reach(a)
            assert math.hypot(a.origin[0], a.origin[2]) + reach <= drawn, a.name


def test_traffic_triangle_budget():
    # Spec 6.7: the far scenery stays within 50k triangles, and the Sky Tree lanes count with the backdrop; the
    # sector stays within 50k (C2), counting every Meshy copy at its cut.
    data = build_layout()
    assemblies = sector_assemblies(data, "traffic")
    tris = {a.name: a.meta["meshy"]["triangles"] if "meshy" in a.meta else sum(g.triangle_count(p) for p in a.parts)
            for a in assemblies}
    assert sum(tris.values()) <= 50_000
    tree = {name for name, centre, *_ in traffic.LANES if centre == "skytree"}
    far = sum(tris[a.name] for a in assemblies if a.meta.get("parent") in tree)
    assert far and resource_report(sector_assemblies(data, "backdrop"), "backdrop")["triangles"] + far <= 50_000


def test_panels_and_stand_ins_are_closed_outward_shells():
    for a in _traffic():
        for p in a.parts:
            assert g.signed_volume(p) > 0 and _paired_edges(p), p.name


def _slots():
    def node(key, name):
        return {"slot": {"key": key, "name": name, "position": [0.0, 0.0, 0.0], "rotation": [0.0, 0.0, 0.0, 1.0],
                         "scale": [1.0, 1.0, 1.0]},
                "components": [{"key": f"renderer-{key}", "type": "FrooxEngine.MeshRenderer", "fields": {}}]}
    return [{"slot": {"key": "sector-traffic", "name": "Asakusa01_Traffic"},
             "children": [node("object_lane", "lane"), node("object_drone", "drone")]}]


WIGGLE = {"owner": "drone", "kind": "wiggle", "speed": [0.3, 0.2, 0.3], "magnitude": [8.0, 25.0, 8.0],
          "seed": [1.0, 2.0, 3.0]}


def test_drivers_own_the_rotation_of_their_slot():
    # A driver turns its slot's rotation at runtime; while the manifest also managed the rotation, every apply
    # wrote it back and never converged (slum02, live). The slot keeps only its position and scale.
    children = _slots()
    pipeline.attach_drivers(children, [{"owner": "lane", "kind": "spin", "speed": [0.0, 5.5, 0.0]}, WIGGLE])
    lane, drone = children[0]["children"]
    spinner = [c for c in lane["components"] if c["type"] == "FrooxEngine.Spinner"]
    assert [c["fields"] for c in spinner] == [{"_target": "$slot-member:object_lane.Rotation", "_speed": [0.0, 5.5, 0.0]}]
    wiggler = [c for c in drone["components"] if c["type"] == "FrooxEngine.Wiggler"]
    assert [c["fields"] for c in wiggler] == [{"_target": "$slot-member:object_drone.Rotation", "_speed": [0.3, 0.2, 0.3],
                                               "_magnitude": [8.0, 25.0, 8.0], "_seed": [1.0, 2.0, 3.0]}]
    assert lane["slot"]["managedFields"] == drone["slot"]["managedFields"] == ["position", "scale"]


def test_a_drive_without_its_slot_or_of_an_unknown_kind_is_an_error():
    with pytest.raises(ValueError, match="no slot named"):
        pipeline.attach_drivers(_slots(), [{**WIGGLE, "owner": "missing"}])
    with pytest.raises(ValueError, match="unknown drive"):
        pipeline.attach_drivers(_slots(), [{**WIGGLE, "kind": "bob"}])


def test_the_world_manifest_drives_a_traffic_slot_under_its_merged_key(tmp_path, monkeypatch):
    # The drives go on after the sectors are merged: the traffic bundle's slot key is taken by an earlier sector,
    # so the merge renames it and the Spinner must target the renamed slot.
    for s in SECTORS:
        _bundle(tmp_path, s)
    path = tmp_path / "traffic-v1" / "model.apply.json"
    bundle = json.loads(path.read_text(encoding="utf-8"))
    bundle["children"][0]["slot"]["name"] = "lane"
    path.write_text(json.dumps(bundle), encoding="utf-8")
    monkeypatch.setattr(pipeline, "layout_lights", lambda layout: [])
    monkeypatch.setattr(pipeline, "traffic_drivers", lambda: [{"owner": "lane", "kind": "spin", "speed": [0.0, 5.5, 0.0]}])
    doc = pipeline.build_world_manifest(tmp_path, build_layout())
    lane = next(n for n in pipeline._walk(doc) if n["slot"].get("name") == "lane")
    assert lane["slot"]["key"] != "object_a"
    spinner = next(c for c in lane["components"] if c["type"] == "FrooxEngine.Spinner")
    assert spinner["fields"]["_target"] == f"$slot-member:{lane['slot']['key']}.Rotation"
    assert lane["slot"]["managedFields"] == ["position", "scale"]


def test_the_world_manifest_shares_one_mesh_among_a_lanes_cars(tmp_path, monkeypatch):
    # Spec 6.6: the exporter writes a mesh for every car; in the manifest the cars of a lane must use one
    # StaticMesh (``pipeline.share_meshes`` over the traffic sector) while the Spinner still turns their hub.
    for s in SECTORS:
        _bundle(tmp_path, s)
    path = tmp_path / "traffic-v1" / "model.apply.json"
    bundle = json.loads(path.read_text(encoding="utf-8"))

    def car(k):
        (path.parent / f"mesh_car{k}.mesh.json").write_text(json.dumps({"vertices": [{"position": [0.0, 0.0, 1.0]}]}),
                                                           encoding="utf-8")
        bundle["assets"][f"mesh_car{k}"] = {"kind": "mesh", "source": f"mesh_car{k}.mesh.json"}
        return {"slot": {"key": f"object_car{k}", "name": f"car{k}", "position": [10.0 * k, 0.0, 0.0],
                         "rotation": [0.0, 0.0, 0.0, 1.0], "scale": [1.0, 1.0, 1.0]},
                "components": [{"key": f"mesh_car{k}", "type": "FrooxEngine.StaticMesh",
                                "fields": {"URL": f"$asset:mesh_car{k}"}},
                               {"key": f"renderer_car{k}", "type": "FrooxEngine.MeshRenderer",
                                "fields": {"Mesh": f"$component:mesh_car{k}", "Materials": []}}]}

    bundle["children"].append({"slot": {"key": "object_hub", "name": "hub", "position": [0.0, 100.0, 0.0],
                                        "rotation": [0.0, 0.0, 0.0, 1.0], "scale": [1.0, 1.0, 1.0]},
                               "components": [], "children": [car(0), car(1)]})
    path.write_text(json.dumps(bundle), encoding="utf-8")
    monkeypatch.setattr(pipeline, "layout_lights", lambda layout: [])
    monkeypatch.setattr(pipeline, "traffic_drivers", lambda: [{"owner": "hub", "kind": "spin", "speed": [0.0, 5.5, 0.0]}])
    doc = pipeline.build_world_manifest(tmp_path, build_layout())
    hub = next(n for n in pipeline._walk(doc) if n["slot"].get("name") == "hub")
    parts = [c for k in hub["children"] for c in k["components"]]
    assert len({c["fields"]["Mesh"] for c in parts if c["type"] == "FrooxEngine.MeshRenderer"}) == 1
    assert sum(c["type"] == "FrooxEngine.StaticMesh" for c in parts) == 1
    assert [c["type"] for c in hub["components"]] == ["FrooxEngine.Spinner"]


def test_the_skytree_lanes_clear_the_tower():
    # #93: the air cars round the Sky Tree keep clear of the Meshy tower. A car sits on its lane with its base within
    # 0.6 m of the lane's height; every slice of the tower's height (meta.json "outline") that the car reaches stays,
    # corners and all, inside the lane's radius less half the car's width and a metre.
    data = build_layout()
    tree = next(a for a in sector_assemblies(data, "backdrop") if a.name == "backdrop-skytree")
    spec = tree.meta["meshy"]
    meta = json.loads((MESHY_DIR / spec["asset"] / "meta.json").read_text(encoding="utf-8"))
    s = spec["scale"]
    z0, z1 = meta["bounds_m"]["min"][2] * s, meta["bounds_m"]["max"][2] * s
    bands = meta["outline"]["xy_m"]
    step = (z1 - z0) / len(bands)
    lo, hi = traffic.meshy_bounds(traffic.CAR)
    checked = 0
    for name, centre, radius, height, _, scale, _, _ in traffic.LANES:
        if centre != "skytree":
            continue
        bottom, top = height - 0.6 - 1.0, height + 0.6 + (hi[1] - lo[1]) * scale + 1.0
        for k, ext in enumerate(bands):
            if ext is None or z0 + (k + 1) * step < bottom or z0 + k * step > top:
                continue
            corner = math.hypot(max(-ext[0], ext[1]), max(-ext[2], ext[3])) * s
            assert corner + (hi[0] - lo[0]) / 2 * scale + 1.0 <= radius, (name, k, corner)
            checked += 1
    assert checked >= 2
