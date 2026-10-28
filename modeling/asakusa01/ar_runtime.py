"""The AR advert devices' native parts and the ProtoGraph that drives them (#288, Spec 4.2-4.4).

Run: uv run python -m modeling.asakusa01.ar_runtime   (writes flux/ARAds*.pg and flux/ar-ads.flux.json)

``extend_world_manifest`` adds, under the owned root, ``ar-ads`` (the shared atlases and effect textures, one
``AtlasInfo``, and the controller's ``UseTestClock`` / ``TestSeconds`` / ``PlaybackEnabled`` / ``HoloTint``) and one
device Slot ``ar-<key>`` per ``Screen`` under the Slot named ``Screen.parent``: its DisplayID, one ``QuadMesh``, layers
A and B (``UnlitMaterial`` + ``AssetMultiplexer`` + ``UVAtlasAnimator``) and a neon-wipe device's scan line, each on
its own child Slot with one renderer Slot per face (see ``_device``). The generated ``ARAds*`` modules call ``ARState``
(flux/ARState.pg, slum02's, unchanged) per device and Drives the members the Flux owns: mux ``Index``, animator
``Frame``, material ``TintColor`` (times the controller's ``HoloTint``), renderer ``Enabled`` (behind
``PlaybackEnabled``) and the effect members. Those members, and the mux-driven ``Texture``, are never in ``fields``:
only ``initialFields`` (docs/resonite-ar-ads-runtime.md, create-reso-world #287). No world or state is touched here.
"""
from __future__ import annotations

import json
from typing import Any

from . import PROJECT_ROOT
from .ar_atlas import OUTPUT_DIR as ATLAS_DIR
from .ar_effects import OUTPUT_DIR as EFFECTS_DIR
from .ar_schedule import (
    DISSOLVE_MASK_OFFSET,
    DISSOLVE_MASK_SCALE,
    MODES,
    NEON_LINE_COLOR,
    NEON_MARGIN,
    NEON_MASK_SCALE,
    neon_mask_offset,
)
from .ar_screens import Screen, face_rotation

OWNERSHIP_KEY = "asakusa01"            # pipeline.OWNERSHIP_KEY / ROOT_NAME (pipeline imports this module)
ROOT_NAME = "Asakusa01_Asakusa"
CONTROLLER = "ar-ads-controller"
ATLAS_COUNT = 6
ATLAS_PROVIDER = "ar-ads-texture-{}"   # StaticTexture2D key of atlas i (ar_runtime_verify reads it too)
MUX_TYPE = "[FrooxEngine]FrooxEngine.AssetMultiplexer<[FrooxEngine]FrooxEngine.ITexture2D>"
FIELD_TYPE = "[FrooxEngine]FrooxEngine.ValueField<{}>"
MULTI_DRIVER = "[FrooxEngine]FrooxEngine.ValueMultiDriver<bool>"
HOLO_TINT = [1.2, 1.2, 1.2, 0.8]       # Spec 4.3: a little see-through, brighter than 1 so it glows at night
# Layers draw only their front (the back of a two-sided device is its own face turned half round, Spec 4.1-4.2).
LAYER_MATERIAL = {"BlendMode": "Alpha", "ZWrite": "Off", "Sidedness": "Front"}
MATERIAL_DEFAULTS = {"MaskMode": "MultiplyAlpha", "AlphaCutoff": 0.5}   # UnlitMaterial's own (Reflection enum)
HIDDEN_TINT = [1, 1, 1, 0]
# (component/asset name, file in ar-effects-v1, extra StaticTexture2D fields). The dissolve noise is an alpha-only
# mask: uncompressed and linear so A and 1 - A stay complementary (docs/resonite-ar-ads-runtime.md).
NOISE = {"Uncompressed": True, "PreferredProfile": "Linear"}
EFFECTS = (("mask-a", "mask-a.png", {}), ("mask-b", "mask-b.png", {}), ("neon-line", "neon-line.png", {}),
           ("dissolve-a", "dissolve-a-v2.png", NOISE), ("dissolve-b", "dissolve-b-v2.png", NOISE))
CONTROLS = (("UseTestClock", "use-test-clock", "bool", False), ("TestSeconds", "test-seconds", "double", 0.0),
            ("PlaybackEnabled", "playback-enabled", "bool", False), ("HoloTint", "holo-tint", "colorX", HOLO_TINT))
FLUX_MANIFEST = "flux/ar-ads.flux.json"


def _walk(node: dict[str, Any]):
    yield node
    for child in node.get("children", []):
        yield from _walk(child)


def _node(key: str, name: str, *, position=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0, 1.0), components=(),
          children=()) -> dict[str, Any]:
    slot: dict[str, Any] = {"key": key, "name": name, "position": list(position)}
    if rotation is not None:
        slot["rotation"] = list(rotation)
    slot["scale"] = [1, 1, 1]
    return {"slot": slot, "components": list(components), "children": list(children)}


def devices(screens: list[Screen], registry: dict[str, Any]) -> list[tuple[Screen, dict[str, Any]]]:
    """Each screen with its registry row, by DisplayID. A row without a screen (the registry is append-only) builds
    nothing; a screen without a row, a reused key or DisplayID, or an unknown mode is an error."""
    rows = registry["displays"]
    by_key = {row["device"]: row for row in rows}
    if len(by_key) != len(rows) or len({row["displayID"] for row in rows}) != len(rows):
        raise ValueError("the AR display registry reuses a stable key or a DisplayID")
    if len({s.key for s in screens}) != len(screens):
        raise ValueError("two AR screens share a stable key")
    out = []
    for screen in screens:
        row = by_key.get(screen.key)
        if row is None:
            raise ValueError(f"AR screen {screen.key!r} has no row in the display registry (run ar_displays)")
        display_id = row["displayID"]
        if type(display_id) is not int or display_id < 0:
            raise ValueError(f"{screen.key}: DisplayID {display_id!r} is not a nonnegative integer")
        if row["mode"] not in MODES:
            raise ValueError(f"{screen.key}: unknown effect mode {row['mode']!r}")
        out.append((screen, row))
    return sorted(out, key=lambda pair: pair[1]["displayID"])


def _resources(assets: dict[str, Any]) -> dict[str, Any]:
    """The shared atlases and effect textures (never per device) and the one AtlasInfo (8 x 5, 40 frames)."""
    def add_asset(key: str, source: str) -> None:
        declaration = {"kind": "texture", "source": source}
        if assets.get(key, declaration) != declaration:
            raise ValueError(f"asset {key!r} is already declared otherwise")
        assets[key] = declaration

    providers = []
    for i in range(ATLAS_COUNT):
        add_asset(f"ar-ads-atlas-{i}", f"{ATLAS_DIR.name}/ar-atlas-{i:02d}.png")
        providers.append(_node(f"{ATLAS_PROVIDER.format(i)}-slot", f"AR Atlas {i}", components=[{
            "key": ATLAS_PROVIDER.format(i), "type": "FrooxEngine.StaticTexture2D",
            "fields": {"URL": f"$asset:ar-ads-atlas-{i}", "WrapModeU": "Clamp", "WrapModeV": "Clamp",
                       "FilterMode": "Anisotropic", "AnisotropicLevel": 8, "MipMaps": True}}]))
    for name, source, extra in EFFECTS:
        add_asset(f"ar-ads-{name}", f"{EFFECTS_DIR.name}/{source}")
        providers.append(_node(f"ar-ads-{name}-slot", f"AR Effect {name}", components=[{
            "key": f"ar-ads-{name}", "type": "FrooxEngine.StaticTexture2D",
            "fields": {"URL": f"$asset:ar-ads-{name}", "WrapModeU": "Clamp", "WrapModeV": "Clamp",
                       "FilterMode": "Bilinear", "MipMaps": False, **extra}}]))
    return _node("ar-ads-resources", "AR Ads Resources", components=[{
        "key": "ar-ads-atlas-info", "type": "FrooxEngine.AtlasInfo", "fields": {"GridSize": [8, 5], "GridFrames": 40}}],
        children=providers)


def _controller() -> dict[str, Any]:
    """User-tunable settings, one per Slot (same-type fields apart). ``initialFields`` only: apply never resets what a
    user changed in Resonite; ``PlaybackEnabled`` starts closed (Spec 4.4)."""
    return _node(CONTROLLER, "AR Ads Controller", children=[
        _node(f"ar-ads-{key}-slot", name, components=[
            {"key": f"ar-ads-{key}", "type": FIELD_TYPE.format(kind), "initialFields": {"Value": value}}])
        for name, key, kind, value in CONTROLS])


def _layer_material(key: str, mode: str, layer: str) -> dict[str, Any]:
    """Layer ``layer`` ("a"/"b"). Every mode declares MaskTexture and MaskMode (and AlphaCutoff unless driven), so a
    mode change in the registry clears the former effect's mask: apply writes only declared members."""
    fields: dict[str, Any] = dict(LAYER_MATERIAL)
    initial: dict[str, Any] = {"TintColor": list(HIDDEN_TINT)}
    if mode == "neon-wipe":            # fixed half-white mask; the Flux drives MaskOffset
        fields.update(MaskTexture=f"$component:ar-ads-mask-{layer}", MaskScale=list(NEON_MASK_SCALE),
                      MaskMode="MultiplyAlpha", AlphaCutoff=MATERIAL_DEFAULTS["AlphaCutoff"])
        initial["MaskOffset"] = [neon_mask_offset(-NEON_MARGIN), 0]
    elif mode == "dissolve":           # fixed noise (A = n, B = 1 - n) clipped at the driven AlphaCutoff
        fields.update(MaskTexture=f"$component:ar-ads-dissolve-{layer}", MaskScale=list(DISSOLVE_MASK_SCALE),
                      MaskOffset=list(DISSOLVE_MASK_OFFSET), MaskMode="AlphaClip")
        initial["AlphaCutoff"] = 1.0   # hidden until the Flux drives it
    else:
        fields.update(MaskTexture=None, **MATERIAL_DEFAULTS)
    return {"key": key, "type": "FrooxEngine.UnlitMaterial", "fields": fields, "initialFields": initial}


def _device(screen: Screen, row: dict[str, Any]) -> dict[str, Any]:
    """The device Slot ``ar-<key>`` (DisplayID, the shared QuadMesh, a sky device's Spinner) with one child Slot per
    layer (``-a``, ``-b`` and a neon-wipe device's ``-line``: its material, mux and animator, and the fan-out driver of
    a device with several faces) and, under each layer, one Slot per face holding that layer's renderer. One component
    of a type per Slot, so apply tells them apart after a reconnect (``resoloop validate``'s
    APPLY_COMPONENT_IDENTITY_RISK; slum02 groups its layers the same way)."""
    k = f"ar-{screen.key}"
    mode = row["mode"]
    components: list[dict[str, Any]] = [
        {"key": f"{k}-display-id", "type": FIELD_TYPE.format("int"), "fields": {"Value": row["displayID"]}},
        {"key": f"{k}-quad", "type": "FrooxEngine.QuadMesh", "fields": {"Size": [screen.width, screen.height]}}]
    spun = bool(screen.spin)
    if spun:                           # the Spinner owns the rotation (pipeline.attach_drivers)
        components.append({"key": f"{k}-spinner", "type": "FrooxEngine.Spinner",
                           "fields": {"_target": f"$slot-member:{k}.Rotation",
                                      "_speed": [0.0, float(screen.spin), 0.0]}})
    layers: dict[str, list[dict[str, Any]]] = {}
    for layer in ("a", "b"):
        layers[layer] = [
            _layer_material(f"{k}-{layer}-material", mode, layer),
            {"key": f"{k}-{layer}-mux", "type": MUX_TYPE,
             "fields": {"Assets": [f"$component:{ATLAS_PROVIDER.format(i)}" for i in range(ATLAS_COUNT)],
                        "Target": f"$member:{k}-{layer}-material.Texture"}, "initialFields": {"Index": 0}},
            {"key": f"{k}-{layer}-animator", "type": "FrooxEngine.UVAtlasAnimator",
             "fields": {"AtlasInfo": "$component:ar-ads-atlas-info",
                        "ScaleField": f"$member:{k}-{layer}-material.TextureScale",
                        "OffsetField": f"$member:{k}-{layer}-material.TextureOffset"}, "initialFields": {"Frame": 0}}]
    if mode == "neon-wipe":            # the scan line: a fixed texture whose TextureOffset the Flux drives
        layers["line"] = [{"key": f"{k}-line-material", "type": "FrooxEngine.UnlitMaterial",
                           "fields": {"BlendMode": "Additive", "ZWrite": "Off", "Sidedness": "Front",
                                      "Texture": "$component:ar-ads-neon-line", "TintColor": list(NEON_LINE_COLOR)},
                           "initialFields": {"TextureOffset": [0.5 + NEON_MARGIN, 0]}}]
    faces = range(len(screen.faces))
    children = []
    for layer, parts in layers.items():
        if len(screen.faces) > 1:      # one Drive per layer fans out to every face's renderer
            parts.append({"key": f"{k}-{layer}-visible", "type": MULTI_DRIVER,
                          "fields": {"Drives": [f"$member:{k}-{layer}-f{n}-renderer.Enabled" for n in faces]},
                          "initialFields": {"Value": False}})
        children.append(_node(f"{k}-{layer}", f"{k}-{layer}", components=parts, children=[
            _node(f"{k}-{layer}-f{n}", f"{k}-{layer}-f{n}", position=face.centre, rotation=face_rotation(face),
                  components=[{"key": f"{k}-{layer}-f{n}-renderer", "type": "FrooxEngine.MeshRenderer",
                               "fields": {"Mesh": f"$component:{k}-quad",
                                          "Materials": [f"$component:{k}-{layer}-material"], "ShadowCastMode": "Off"},
                               "initialFields": {"Enabled": False}}])
            for n, face in enumerate(screen.faces)]))
    return _node(k, k, position=screen.origin, rotation=None if spun else (0.0, 0.0, 0.0, 1.0),
                 components=components, children=children)


def extend_world_manifest(doc: dict[str, Any], screens: list[Screen], registry: dict[str, Any]) -> None:
    """Add the shared AR parts and one device per screen to the world manifest ``doc`` (in place)."""
    if (doc.get("ownership", {}).get("key") != OWNERSHIP_KEY or doc.get("slot", {}).get("key") != "root"
            or doc["slot"].get("name") != ROOT_NAME):
        raise ValueError(f"the AR devices belong under the owned root {ROOT_NAME}")
    pairs = devices(screens, registry)
    parents: dict[str, list[dict[str, Any]]] = {}
    for node in _walk(doc):
        parents.setdefault(node["slot"].get("name", ""), []).append(node)
    added = [(doc, _node("ar-ads", "AR Ads", children=[_resources(doc.setdefault("assets", {})), _controller()]))]
    for screen, row in pairs:
        found = parents.get(screen.parent, [])
        if len(found) != 1:
            raise ValueError(f"{screen.key}: {len(found)} slots are named {screen.parent!r}; the device needs one")
        added.append((found[0], _device(screen, row)))
    slot_keys = {n["slot"]["key"] for n in _walk(doc)}
    component_keys = {c["key"] for n in _walk(doc) for c in n.get("components", [])}
    for _, node in added:
        for new in _walk(node):
            if new["slot"]["key"] in slot_keys:
                raise ValueError(f"slot key {new['slot']['key']!r} is already declared")
            slot_keys.add(new["slot"]["key"])
            for component in new["components"]:
                if component["key"] in component_keys:
                    raise ValueError(f"component key {component['key']!r} is already declared")
                component_keys.add(component["key"])
    for parent, node in added:
        parent.setdefault("children", []).append(node)


def _visible(screen: Screen, layer: str) -> str:
    """What a layer's visibility Drives: the fan-out driver of a device with several faces, else its one renderer."""
    k = f"ar-{screen.key}"
    return f"{k}-{layer}-visible.Value" if len(screen.faces) > 1 else f"{k}-{layer}-f0-renderer.Enabled"


def make_flux_artifacts(screens: list[Screen], registry: dict[str, Any],
                        devices_per_module: int = 3) -> dict[str, str]:
    """``flux/ARAds<NN>.pg`` modules and the deploy manifest ``flux/ar-ads.flux.json`` (paths from the project root).

    Every output is a local Drive evaluated by each user from the one shared ``WorldTimeDouble`` (or the frozen
    ``TestSeconds``): no impulses, no synchronized derived state. The registry mode reaches ARState as a constant.
    Each device binds its DisplayID and 8 layer outputs; a dissolve device adds 2 (AlphaCutoff), a neon-wipe device 4
    (MaskOffset x2, the line's TextureOffset and visibility).

    The devices are split, in order, into modules of at most ``devices_per_module`` devices. One module holding all
    of them was a single 8,000-node graph that took Resonite down on deploy; each module is an independent small
    graph with its own clock nodes, and a device never spans two modules.
    """
    rows = devices(screens, registry)
    files: dict[str, str] = {}
    manifest_modules = []
    for index in range(0, len(rows), devices_per_module):
        n = index // devices_per_module
        module = f"ARAds{n:02d}"
        headers = ["// Generated by modeling/asakusa01/ar_runtime.py from ar_screens and ar_displays.json; do not edit.",
                   "// Local presentation: output Drives evaluate for each local user. No impulses or synchronized",
                   "// derived state; one shared WorldTimeDouble. HoloTint is re-packed into the colour profile ARState's",
                   "// Pack_ColorX gives, so the colorX product is per component whatever profile the field was saved in.",
                   f"module {module}"] + [f"in {name}: {kind}" for name, _, kind, _ in CONTROLS]
        bindings: dict[str, dict[str, str]] = {name: {"target": f"$member:ar-ads-{key}.Value", "mode": "source"}
                                               for name, key, _, _ in CONTROLS}
        body = ["    Time = if UseTestClock then TestSeconds else WorldTimeDouble;",
                "    HoloRaw = Unpack_ColorX(HoloTint);",
                "    Holo = Pack_ColorX(HoloRaw.R, HoloRaw.G, HoloRaw.B, HoloRaw.A);"]

        def output(port: str, kind: str, target: str, value: str,
                   headers=headers, bindings=bindings, body=body) -> None:
            headers.append(f"out {port}: {kind}")
            bindings[port] = {"target": f"$member:{target}", "mode": "drive"}
            body.append(f"    {port} = {value};")

        for screen, row in rows[index:index + devices_per_module]:
            k, d, mode = f"ar-{screen.key}", f"D{row['displayID']:02d}", row["mode"]
            headers.append(f"in {d}ID: int")
            bindings[f"{d}ID"] = {"target": f"$member:{k}-display-id.Value", "mode": "source"}
            body.append(f"    {d}State = ARState(DisplayID={d}ID, TimeSeconds=Time, Mode={MODES.index(mode)});")
            for layer in ("A", "B"):
                part = f"{k}-{layer.lower()}"
                output(f"{d}{layer}Atlas", "int", f"{part}-mux.Index", f"{d}State.{layer}Atlas")
                output(f"{d}{layer}Frame", "int", f"{part}-animator.Frame", f"{d}State.{layer}Frame")
                output(f"{d}{layer}Tint", "colorX", f"{part}-material.TintColor", f"{d}State.{layer}Tint * Holo")
                output(f"{d}{layer}Visible", "bool", _visible(screen, layer.lower()),
                       f"if PlaybackEnabled then {d}State.{layer}Visible else false")
            if mode == "dissolve":
                for layer in ("A", "B"):
                    output(f"{d}{layer}Cutoff", "float", f"{k}-{layer.lower()}-material.AlphaCutoff",
                           f"{d}State.{layer}Cutoff")
            elif mode == "neon-wipe":
                for layer in ("A", "B"):
                    output(f"{d}{layer}Mask", "float2", f"{k}-{layer.lower()}-material.MaskOffset",
                           f"{d}State.{layer}Mask")
                output(f"{d}LineOffset", "float2", f"{k}-line-material.TextureOffset", f"{d}State.LineOffset")
                output(f"{d}LineVisible", "bool", _visible(screen, "line"),
                       f"if PlaybackEnabled then {d}State.LineVisible else false")
        files[f"flux/{module}.pg"] = "\n".join(headers + ["use ARState", "where {"] + body + ["}", ""])
        manifest_modules.append({"name": f"ar-ads-{n:02d}", "source": f"{module}.pg", "module": module,
                                 "bindings": bindings})
    manifest = {"schemaVersion": "1", "projectDirectory": ".", "parent": f"$slot:{CONTROLLER}",
                "worldState": "../.resoloop/asakusa01/state/asakusa01.json",
                "deployState": "../.resoloop/asakusa01/flux/ar-ads.json",
                "modules": manifest_modules}
    return {**files, FLUX_MANIFEST: json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"}


def main() -> None:
    from .ar_displays import load_registry
    from .ar_screens import screens

    registry = load_registry()
    artifacts = make_flux_artifacts(screens(), registry)
    for name, text in artifacts.items():
        (PROJECT_ROOT / name).write_text(text, encoding="utf-8")
    for stale in (PROJECT_ROOT / "flux").glob("ARAds[0-9][0-9].pg"):
        if f"flux/{stale.name}" not in artifacts:
            stale.unlink()
    modules = json.loads(artifacts[FLUX_MANIFEST])["modules"]
    bindings = [name for module in modules for name in module["bindings"]]
    devices_count = sum(name.endswith("ID") for name in bindings)
    print(f"{devices_count} devices, {len(modules)} modules, {len(bindings)} bindings -> " + ", ".join(artifacts))


if __name__ == "__main__":
    main()
