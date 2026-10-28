"""S: an AR device wired to another device's (or the other layer's) parts, a driven member pinned by apply, a spun
Slot whose rotation apply writes back, or an excluded material touched -- none of these raises."""
from __future__ import annotations

import json
from copy import deepcopy

from modeling.asakusa01 import ar_runtime
from modeling.asakusa01.ar_screens import Face, Screen, face_rotation

GOLDFISH = "ul_mat_material_Asakusa01_holo_goldfish_0123abcd"


def _walk(node):
    yield node
    for child in node.get("children", []):
        yield from _walk(child)


def _slot(key, name, children=(), components=()):
    return {"slot": {"key": key, "name": name, "position": [0, 0, 0], "rotation": [0, 0, 0, 1], "scale": [1, 1, 1]},
            "components": list(components), "children": list(children)}


def _doc():
    goldfish = _slot("provider_goldfish", GOLDFISH, components=[
        {"key": GOLDFISH, "type": "FrooxEngine.UnlitMaterial",
         "fields": {"Texture": "$component:tex_goldfish", "TintColor": [1, 1, 1, 1], "BlendMode": "Additive"}},
        {"key": f"{GOLDFISH}-atlas", "type": "FrooxEngine.AtlasInfo", "fields": {"GridSize": [4, 4], "GridFrames": 16}},
        {"key": f"{GOLDFISH}-animator", "type": "FrooxEngine.UVAtlasAnimator",
         "fields": {"AtlasInfo": f"$component:{GOLDFISH}-atlas", "ScaleField": f"$member:{GOLDFISH}.TextureScale",
                    "OffsetField": f"$member:{GOLDFISH}.TextureOffset"}}])
    gate = _slot("object_hozomon_1", "hozomon", components=[
        {"key": "renderer_hozomon", "type": "FrooxEngine.MeshRenderer",
         "fields": {"Materials": [f"$component:{GOLDFISH}"]}}])
    return {"schemaVersion": "1", "ownership": {"key": "asakusa01"},
            "slot": {"key": "root", "name": "Asakusa01_Asakusa", "parent": "Root", "position": [0, 0, 0],
                     "rotation": [0, 0, 0, 1], "scale": [1, 1, 1]},
            "assets": {"tex_goldfish": {"kind": "texture", "source": "props-v1/goldfish.png"}}, "components": [],
            "children": [_slot("sector-precinct", "Asakusa01_Precinct", [gate, goldfish]),
                         _slot("sector-backdrop", "Asakusa01_Backdrop")]}


def _member(binding, parts):
    """The (component, member) a binding targets, which must be one of ``parts``."""
    key, member = binding["target"].removeprefix("$member:").split(".", 1)
    assert key in parts, f"{binding} targets a component outside the device"
    return parts[key], member


def test_world_extension_binds_each_device_to_its_own_layers():
    screens = [
        Screen("sponsor-0", "sponsor", "hozomon", (-5.4, 13.1, 91.8), 4.8, 2.4,
               (Face((0.0, 0.0, 0.1), 0.0), Face((0.0, 0.0, -0.1), 180.0))),
        Screen("sky-a", "sky", "Asakusa01_Backdrop", (540.0, 200.0, 44.0), 60.0, 30.0,
               (Face((0.0, 0.0, 0.0), 90.0),), spin=9.0),
    ]
    # IDs out of screen order (a device must take its own row, not its position); the append-only registry keeps a
    # row whose screen is gone, which builds nothing.
    registry = {"schemaVersion": 1, "displays": [
        {"device": "sky-a", "displayID": 0, "mode": "dissolve"},
        {"device": "sponsor-0", "displayID": 1, "mode": "neon-wipe"},
        {"device": "gone", "displayID": 2, "mode": "crossfade"}]}
    doc = _doc()
    before = deepcopy(doc)
    ar_runtime.extend_world_manifest(doc, screens, registry)
    artifacts = ar_runtime.make_flux_artifacts(screens, registry, devices_per_module=1)
    bindings = {}
    for module in json.loads(artifacts["flux/ar-ads.flux.json"])["modules"]:
        bindings |= module["bindings"]
    nodes = {n["slot"]["key"]: n for n in _walk(doc)}
    named = {n["slot"]["name"]: n for n in _walk(doc)}
    components = [c for n in _walk(doc) for c in n.get("components", [])]

    # (b) Nothing that was declared changes (the excluded holo_goldfish material and animator included).
    for node in _walk(before):
        after = nodes[node["slot"]["key"]]
        assert after["slot"] == node["slot"] and after["components"] == node["components"]
        assert [c["slot"]["key"] for c in after["children"][:len(node["children"])]] == [
            c["slot"]["key"] for c in node["children"]]
    assert nodes["provider_goldfish"] == before["children"][0]["children"][1]
    assert doc["assets"]["tex_goldfish"] == before["assets"]["tex_goldfish"]
    assert not any(k.startswith("ar-gone") for k in nodes) and not any(b.startswith("D02") for b in bindings)

    # (a) Every output of a device drives its own layer's parts; the layers are wired to themselves.
    driven = set()
    for screen in screens:
        row = next(r for r in registry["displays"] if r["device"] == screen.key)
        prefix = f"D{row['displayID']:02d}"
        device = nodes[f"ar-{screen.key}"]
        assert device in named[screen.parent]["children"]
        assert device["slot"]["position"] == list(screen.origin)
        parts = {c["key"]: c for n in _walk(device) for c in n.get("components", [])}
        display_id, member = _member(bindings[f"{prefix}ID"], parts)
        assert member == "Value" and bindings[f"{prefix}ID"]["mode"] == "source"
        assert display_id["fields"]["Value"] == row["displayID"]
        materials = []
        for layer in "AB":
            material, member = _member(bindings[f"{prefix}{layer}Tint"], parts)
            assert member == "TintColor" and material["type"] == "FrooxEngine.UnlitMaterial"
            mux, member = _member(bindings[f"{prefix}{layer}Atlas"], parts)
            assert member == "Index" and mux["fields"]["Target"] == f"$member:{material['key']}.Texture"
            animator, member = _member(bindings[f"{prefix}{layer}Frame"], parts)
            assert member == "Frame" and (animator["fields"]["ScaleField"], animator["fields"]["OffsetField"]) == (
                f"$member:{material['key']}.TextureScale", f"$member:{material['key']}.TextureOffset")
            visible, member = _member(bindings[f"{prefix}{layer}Visible"], parts)
            enabled = (visible["fields"]["Drives"] if member == "Value"
                       else [bindings[f"{prefix}{layer}Visible"]["target"]])
            renderers = [_member({"target": t}, parts) for t in enabled]
            assert all(m == "Enabled" and r["fields"]["Materials"] == [f"$component:{material['key']}"]
                       for r, m in renderers)
            faces = [n for n in _walk(device) if any(c in n.get("components", []) for c, _ in renderers)]
            assert len(faces) == len(renderers) == len(screen.faces)
            for face_node, face in zip(faces, screen.faces):
                assert face_node["slot"]["position"] == list(face.centre)
                assert face_node["slot"]["rotation"] == list(face_rotation(face))
            materials.append(material["key"])
            driven |= {f"{mux['key']}.Index", f"{animator['key']}.Frame", f"{material['key']}.TintColor",
                       f"{material['key']}.Texture", f"{material['key']}.TextureScale",
                       f"{material['key']}.TextureOffset"} | {t.removeprefix("$member:") for t in enabled}
        assert materials[0] != materials[1]
        for port, binding in bindings.items():
            if port.startswith(prefix) and binding["mode"] == "drive":
                driven.add(_member(binding, parts)[0]["key"] + "." + binding["target"].split(".", 1)[1])
    # S (create-reso-world #287): a driven member that apply also manages is written back on every apply, and a driven
    # reference in the declaration breaks the material's identity, so the next apply duplicates it.
    for component in components:
        for member in component.get("fields", {}):
            assert f"{component['key']}.{member}" not in driven, f"{component['key']}.{member} is driven"

    # (c) The spun device leaves its rotation to the Spinner (a managed rotation never converges).
    sky = nodes["ar-sky-a"]
    assert "rotation" not in sky["slot"]
    spinners = [c for c in sky["components"] if c["type"] == "FrooxEngine.Spinner"]
    assert [s["fields"] for s in spinners] == [{"_target": "$slot-member:ar-sky-a.Rotation", "_speed": [0.0, 9.0, 0.0]}]


def test_flux_modules_keep_every_device_whole_when_the_last_chunk_is_partial():
    # 3 devices at 2 per module: modules of 2 and 1. Dropping the partial chunk, or splitting a device's ID binding
    # from its outputs, would leave an advert dark with no error.
    screens = [Screen(f"s{i}", "sky", "Asakusa01_Backdrop", (float(i), 0.0, 0.0), 6.0, 3.0,
                      (Face((0.0, 0.0, 0.0), 0.0),)) for i in range(3)]
    registry = {"schemaVersion": 1, "displays": [
        {"device": f"s{i}", "displayID": i, "mode": ("crossfade", "dissolve", "neon-wipe")[i]} for i in range(3)]}
    modules = json.loads(ar_runtime.make_flux_artifacts(screens, registry, devices_per_module=2)[
        "flux/ar-ads.flux.json"])["modules"]
    controls = {name for name, _, _, _ in ar_runtime.CONTROLS}
    assert len(modules) == 2
    seen = []
    for module in modules:
        assert controls <= module["bindings"].keys()    # each module is self-contained: it declares the controls
        device_ports = module["bindings"].keys() - controls
        ids = sorted(port[:3] for port in device_ports if port.endswith("ID"))
        assert {port[:3] for port in device_ports} == set(ids)    # every output sits with its device's ID binding
        seen += ids
    assert seen == ["D00", "D01", "D02"]
