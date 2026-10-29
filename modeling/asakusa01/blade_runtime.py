"""Fixed shop sheets on the existing blade signs; local, shared-clock crossfades.

Each physical sign owns one two-column sheet. Both faces read normally and use the same two frames.
Additive unlit layers make the delivered opaque black backgrounds see-through without modifying image pixels.
The Blender assemblies contain only open rims and brackets, not an opaque backing plate.
"""
from __future__ import annotations

import json
from typing import Any

from . import PROJECT_ROOT
from .ar_screens import Face, Screen, face_rotation

SHEET_SIZE = (793, 1983)
HEIGHT = 3.6
SIZE = (HEIGHT * SHEET_SIZE[0] / 2 / SHEET_SIZE[1], HEIGHT)
SHEET_NAMES = (
    "00_kawato_consultation_redone.png", "01_tsugihagi_repair_redone.png",
    "02_chokketsudo_neuro_redone.png", "03_cultured_sushi_redone.png",
    "04_natural_meat_redone.png", "05_nezu_detective_redone.png",
    "06_tetsu_no_eri_redone.png", "07_gozouroppu_izakaya_redone.png",
    "08_mirage_holo_salon_redone.png", "09_bar_2_seconds_redone.png",
)
CONTROLLER = "blade-signs"


def _node(key, name, *, position=(0, 0, 0), rotation=(0, 0, 0, 1), components=(), children=()):
    return {"slot": {"key": key, "name": name, "position": list(position), "rotation": list(rotation),
                     "scale": [1, 1, 1]}, "components": list(components), "children": list(children)}


def _walk(node):
    yield node
    for child in node.get("children", []):
        yield from _walk(child)


def screens(layout: dict[str, Any]) -> list[Screen]:
    """Existing layout order: west w1..w4, then east e1..e4; each building's signs run south to north.

    Read the same placement metadata that builds the rims, not the export's alphabetically sorted Slot order.
    """
    from .sectors import sector_assemblies

    return [Screen(f"{assembly.name.removeprefix('bldg-').removesuffix('-blades')}-{index}", "blade",
                   assembly.name, tuple(centre), *SIZE,
                   (Face((0, 0, -.032), 180), Face((0, 0, .032), 0)))
            for assembly in sector_assemblies(layout, "nakamise") if assembly.kind == "blades"
            for index, centre in enumerate(assembly.meta["blade_centres"])]


def extend_world_manifest(doc: dict[str, Any], displays: list[Screen]) -> None:
    if (doc.get("ownership", {}).get("key") != "asakusa01" or doc["slot"].get("key") != "root"
            or doc["slot"].get("name") != "Asakusa01_Asakusa"):
        raise ValueError("Blade signs belong only under the owned Asakusa01_Asakusa root")
    if len(displays) > len(SHEET_NAMES):
        raise ValueError("There are more blade signs than assigned shop sheets")
    parents: dict[str, list[dict]] = {}
    for node in _walk(doc):
        parents.setdefault(node["slot"]["name"], []).append(node)
    for screen in displays:
        if len(parents.get(screen.parent, [])) != 1:
            raise ValueError(f"{screen.key}: expected exactly one parent {screen.parent!r}")

    resources = []
    drives: dict[str, list[str]] = {"a": [], "b": []}
    for index, screen in enumerate(displays):
        key = f"blade-{screen.key}"
        texture = f"blade-sheet-{index:02d}"
        doc.setdefault("assets", {})[texture] = {
            "kind": "texture", "source": f"../../assets/nova_tatekan/{SHEET_NAMES[index]}"}
        resources.append(_node(f"{texture}-slot", SHEET_NAMES[index], components=[{
            "key": texture, "type": "FrooxEngine.StaticTexture2D",
            "fields": {"URL": f"$asset:{texture}", "WrapModeU": "Clamp", "WrapModeV": "Clamp",
                       "FilterMode": "Anisotropic", "AnisotropicLevel": 8, "MipMaps": True}}]))
        layers = []
        for frame, layer in enumerate("ab"):
            material = f"{key}-{layer}-material"
            drives[layer].append(f"$member:{material}.TintColor")
            layers.append(_node(f"{key}-{layer}", f"Frame {frame}", components=[{
                "key": material, "type": "FrooxEngine.UnlitMaterial",
                "fields": {"Texture": f"$component:{texture}", "TextureScale": [.5, 1],
                           "TextureOffset": [frame * .5, 0], "BlendMode": "Additive", "ZWrite": "Off",
                           "Sidedness": "Front"}, "initialFields": {"TintColor": [1, 1, 1, 1 - frame]}}],
                children=[_node(f"{key}-{layer}-f{n}", f"Face {n}", position=face.centre,
                                rotation=face_rotation(face), components=[{
                                    "key": f"{key}-{layer}-f{n}-renderer", "type": "FrooxEngine.MeshRenderer",
                                    "fields": {"Mesh": "$component:blade-quad", "Materials": [f"$component:{material}"],
                                               "ShadowCastMode": "Off"}}]) for n, face in enumerate(screen.faces)]))
        parent = parents[screen.parent][0]
        parent.setdefault("children", []).append(_node(key, key, position=screen.origin, children=layers))
        if not any(c["type"] == "FrooxEngine.ObjectRoot" for c in parent.get("components", [])):
            parent.setdefault("components", []).append({"key": f"{parent['slot']['key']}-object-root",
                                                        "type": "FrooxEngine.ObjectRoot"})
    resources.extend(_node(f"blade-fade-{layer}-slot", f"Crossfade {layer.upper()}", components=[{
        "key": f"blade-fade-{layer}", "type": "[FrooxEngine]FrooxEngine.ValueMultiDriver<colorX>",
        "fields": {"Drives": targets}, "initialFields": {"Value": [1, 1, 1, 1 if layer == "a" else 0]}}])
        for layer, targets in drives.items())
    doc.setdefault("children", []).append(_node(CONTROLLER, "Blade Sign Playback", components=[
        {"key": "blade-quad", "type": "FrooxEngine.QuadMesh", "fields": {"Size": list(SIZE)}},
        {"key": "blade-use-test-clock", "type": "[FrooxEngine]FrooxEngine.ValueField<bool>",
         "initialFields": {"Value": False}},
        {"key": "blade-test-seconds", "type": "[FrooxEngine]FrooxEngine.ValueField<double>",
         "initialFields": {"Value": 0.0}}], children=resources))


def write_flux_artifacts() -> None:
    manifest = {
        "schemaVersion": "1", "projectDirectory": ".", "parent": f"$slot:{CONTROLLER}",
        "worldState": "../.resoloop/asakusa01/state/asakusa01.json",
        "deployState": "../.resoloop/asakusa01/flux/blade-signs.json",
        "modules": [{"name": "blade-crossfade", "source": "BladeCrossfade.pg", "module": "BladeCrossfade",
                     "bindings": {
                         "UseTestClock": {"target": "$member:blade-use-test-clock.Value", "mode": "source"},
                         "TestSeconds": {"target": "$member:blade-test-seconds.Value", "mode": "source"},
                         "ATint": {"target": "$member:blade-fade-a.Value", "mode": "drive"},
                         "BTint": {"target": "$member:blade-fade-b.Value", "mode": "drive"}}}]}
    path = PROJECT_ROOT / "flux" / "blade-signs.flux.json"
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
