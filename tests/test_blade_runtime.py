"""S: a shop silently receiving another shop's sheet, mirrored text, or apply fighting the fade drivers."""
from copy import deepcopy

import pytest

from modeling.asakusa01 import blade_runtime
from modeling.asakusa01.ar_screens import Face, Screen, face_rotation


def _node(key, name):
    return {"slot": {"key": key, "name": name}, "components": [], "children": []}


def _walk(node):
    yield node
    for child in node.get("children", []):
        yield from _walk(child)


def _doc():
    doc = _node("root", "Asakusa01_Asakusa")
    doc["ownership"] = {"key": "asakusa01"}
    # Export orders the parents alphabetically, unlike the physical sign allocation (west, then east).
    doc["children"] = [_node("east", "e-blades"), _node("west", "w-blades"), _node("untouched", "other")]
    return doc


def test_each_shop_keeps_one_sheet_on_both_faces_and_apply_leaves_fade_values_alone():
    screens = [Screen("west-0", "blade", "w-blades", (-10, 9, 20), *blade_runtime.SIZE,
                      (Face((0, 0, -.032), 180), Face((0, 0, .032), 0))),
               Screen("east-0", "blade", "e-blades", (10, 9, 30), *blade_runtime.SIZE,
                      (Face((0, 0, -.032), 180), Face((0, 0, .032), 0)))]
    doc = _doc()
    untouched = deepcopy(doc["children"][2])
    blade_runtime.extend_world_manifest(doc, screens)
    nodes = {n["slot"]["key"]: n for n in _walk(doc)}
    parts = {c["key"]: c for n in nodes.values() for c in n.get("components", [])}
    assert nodes["untouched"] == untouched
    assert len(doc["assets"]) == len(screens)  # No unused sheet is uploaded or assigned.
    tint_targets = {"a": [], "b": []}
    for index, screen in enumerate(screens):
        device = nodes[f"blade-{screen.key}"]
        assert device in nodes["west" if index == 0 else "east"]["children"]
        assert device["slot"]["position"] == list(screen.origin)
        texture = parts[f"blade-sheet-{index:02d}"]
        asset = doc["assets"][texture["fields"]["URL"].removeprefix("$asset:")]
        assert asset["source"].endswith(blade_runtime.SHEET_NAMES[index])
        assert blade_runtime.SHEET_NAMES[index].startswith(f"{index:02d}_")
        for frame, layer in enumerate("ab"):
            material = parts[f"blade-{screen.key}-{layer}-material"]
            fields = material["fields"]
            assert fields["Texture"] == f"$component:{texture['key']}"
            assert fields["TextureScale"] == [.5, 1]
            assert fields["TextureOffset"] == [frame * .5, 0]
            assert "TintColor" not in fields  # Runtime-owned: otherwise reapply silently resets the fade.
            tint_targets[layer].append(f"$member:{material['key']}.TintColor")
            for face_index, face in enumerate(screen.faces):
                node = nodes[f"blade-{screen.key}-{layer}-f{face_index}"]
                assert node["slot"]["rotation"] == list(face_rotation(face))
                assert node["slot"]["position"] == list(face.centre)
                renderer = parts[f"blade-{screen.key}-{layer}-f{face_index}-renderer"]
                assert renderer["fields"]["Materials"] == [f"$component:{material['key']}"]
    for layer in "ab":
        driver = parts[f"blade-fade-{layer}"]
        assert driver["fields"]["Drives"] == tint_targets[layer]
        assert "Value" not in driver["fields"]


def test_foreign_world_is_rejected_without_changing_it():
    # Safety boundary: a plausible root/name alone must not authorize changes to another owner's content.
    doc = _doc()
    doc["ownership"]["key"] = "other-owner"
    before = deepcopy(doc)
    with pytest.raises(ValueError):
        blade_runtime.extend_world_manifest(doc, [])
    assert doc == before
