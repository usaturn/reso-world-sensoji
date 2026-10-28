"""Unified manifests for asakusa01.

``build_world_manifest`` merges the sector bundles (``content/asakusa01/<sector>-v1/model.apply.json``)
into the owned root ``Asakusa01_Asakusa`` (ownership ``asakusa01``) with one ``sector-<name>`` child per
sector, adds the box colliders from the layout, the camera bookmarks (Spec 8.2) and existence tests.
``build_range_manifest`` turns the ``range-test`` bundle into the throw-away ``ResoLoop_Test_Asakusa01_Range``
document with its own ownership key (Spec 7.3).

Stage 2b: every sector bundle carries its own copy of the baked textures, so an asset whose file is the same
as an earlier sector's shares that asset (and the identical texture providers then merge as well). The
materials with a wear ``family`` become PBS_VertexColorMetallic so the meshes' vertex colours show.

``ROOT_POSITION`` / ``ROOT_YAW_DEG`` move the whole world when the spawn point is not at the origin
facing north (Spec 7.3); cameras move with it.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any

from modeling.asakusa01 import PROJECT_ROOT, ar_displays, ar_runtime, ar_screens
from modeling.asakusa01.geometry import rotate_y
from modeling.asakusa01.layout import build_layout
from modeling.asakusa01.lights import lights as layout_lights
from modeling.asakusa01.materials import MATERIALS
from modeling.asakusa01.merge import _claim_key, _count_json_nodes, _merge_bundle_slots, _rewrite_references
from modeling.asakusa01.sectors import SECTORS
from modeling.asakusa01.traffic import drivers as traffic_drivers

CONTENT_DIR = PROJECT_ROOT / "content" / "asakusa01"
BUNDLE_SUFFIX = "-v1"
BUNDLE_APPLY_NAME = "model.apply.json"
WORLD_NAME = "asakusa01.json"
RANGE_NAME = "range-test.json"
OWNERSHIP_KEY = "asakusa01"
ROOT_NAME = "Asakusa01_Asakusa"
RANGE_OWNERSHIP_KEY = "asakusa01-range-test"
RANGE_ROOT_NAME = "ResoLoop_Test_Asakusa01_Range"
ROOT_POSITION = [0.0, 0.0, 0.0]
ROOT_YAW_DEG = 0.0
# The exporter keys materials by name; the merge prefixes a later sector's key (``<sector>-mat_...``) when its
# content differs, so the key is searched, not matched from the start.
MATERIAL_KEY = re.compile(r"mat_material_Asakusa01_(.+)_[0-9a-f]{8}$")
PBS_METALLIC = "FrooxEngine.PBS_Metallic"
VC_METALLIC = "FrooxEngine.PBS_VertexColorMetallic"
UNLIT = "FrooxEngine.UnlitMaterial"
# Stage 5 (B4) and the sky traffic (C2): sectors whose objects with the same geometry share one StaticMesh (``share_meshes``).
SHARED_MESH_SECTORS: tuple[str, ...] = ("props", "traffic")
STATIC_MESH = "FrooxEngine.StaticMesh"
RANGE_EYE_HEIGHT = 300.0           # above the site and the ring buildings, so all four markers are in view
RANGE_LOOK_DOWN_DEG = 8.0


def _title(sector: str) -> str:
    return "".join(part.capitalize() for part in sector.split("-"))


def _yaw_quaternion(degrees: float) -> list[float]:
    h = math.radians(degrees) / 2
    return [0.0, round(math.sin(h), 8), 0.0, round(math.cos(h), 8)]


def world_point(p: list[float]) -> list[float]:
    """A root-local point in world coordinates (the root's yaw then its position)."""
    x, y, z = rotate_y(p, math.radians(ROOT_YAW_DEG))
    return [round(x + ROOT_POSITION[0], 3), round(y + ROOT_POSITION[1], 3), round(z + ROOT_POSITION[2], 3)]


def _load_bundle(bundle_dir: Path, name: str) -> dict[str, Any]:
    path = Path(bundle_dir) / f"{name}{BUNDLE_SUFFIX}" / BUNDLE_APPLY_NAME
    if not path.is_file():
        raise ValueError(f"missing bundle {path}")
    bundle = json.loads(path.read_text(encoding="utf-8"))
    if bundle.get("schemaVersion") != "1" or bundle.get("slot", {}).get("key") != "root":
        raise ValueError(f"unexpected bundle structure in {path}")
    return bundle


def _merge(bundle_dir: Path, sectors: tuple[str, ...], used: set[str]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    components_by_key: dict[str, Any] = {}
    used_assets: set[str] = set()
    assets: dict[str, Any] = {}
    digests: dict[str, str] = {}
    children: list[dict[str, Any]] = []
    for sector in sectors:
        bundle = _load_bundle(bundle_dir, sector)
        renames: dict[str, str] = {}
        for key, asset in bundle.get("assets", {}).items():
            entry = dict(asset)
            source = str(entry.get("source", ""))
            digest = ""
            if source and "://" not in source:
                entry["source"] = f"{sector}{BUNDLE_SUFFIX}/{source}"
                digest = hashlib.sha256((Path(bundle_dir) / entry["source"]).read_bytes()).hexdigest()
                if key in assets and digests.get(key) == digest:
                    continue                    # the same file from an earlier sector: share its asset
            final = _claim_key(key, sector, used_assets)
            digests[final] = digest
            if final != key:
                renames[key] = final
            assets[final] = entry
        children.append({
            "slot": {"key": _claim_key(f"sector-{sector}", sector, used), "name": f"Asakusa01_{_title(sector)}",
                     "position": [0, 0, 0], "rotation": [0, 0, 0, 1], "scale": [1, 1, 1]},
            "children": _merge_bundle_slots(list(bundle.get("children", [])), sector, used, components_by_key, renames),
        })
    return assets, children


def _walk(node: dict[str, Any]):
    yield node
    for child in node.get("children", []):
        yield from _walk(child)


def vertex_colour_materials(doc: dict[str, Any]) -> None:
    """Turn the exported PBS_Metallic of every material with a wear ``family`` into PBS_VertexColorMetallic,
    keeping its fields (textures included) and showing the meshes' vertex colours on the albedo.

    The converted component gets a new key (``vc_`` + the exported key) and every ``$component:`` reference
    follows it: ResoLoop checks a component whose type changes under the same key against the old type's
    members (measured live on 2026-10-11), so the world built in stage 2a would refuse the new fields. The
    old PBS_Metallic components become ``--prune`` candidates.
    """
    renames: dict[str, str] = {}
    for node in _walk(doc):
        for component in node.get("components", []):
            match = MATERIAL_KEY.search(str(component.get("key", "")))
            if component.get("type") != PBS_METALLIC or not match:
                continue
            spec = MATERIALS.get(match.group(1))
            if spec is None or not spec.family:
                continue
            renames[component["key"]] = f"vc_{component['key']}"
            component["key"] = renames[component["key"]]
            component["type"] = VC_METALLIC
            component["fields"] = {**component.get("fields", {}), "VertexColorTarget": "Albedo",
                                   "VertexColorInterpolationSpace": "Linear", "AlphaHandling": "Opaque",
                                   "Culling": "Back"}
    if renames:                     # renderers ($component:) and drivers of a member ($member:<key>.Field)
        for node in _walk(doc):
            for component in node.get("components", []):
                component["fields"] = _rewrite_references(component.get("fields", {}), {}, renames)


def _collider_group(layout: dict[str, Any]) -> dict[str, Any]:
    slots = [{"slot": {"key": c["id"], "name": c["id"], "position": c["center"], "rotation": [0, 0, 0, 1],
                       "scale": [1, 1, 1]},
              "components": [{"key": f"{c['id']}-box", "type": "FrooxEngine.BoxCollider",
                              "fields": {"Enabled": True, "Type": "Static", "CharacterCollider": True,
                                         "Offset": [0.0, 0.0, 0.0], "Size": c["size"]}}]}
             for c in layout["colliders"]]
    return {"slot": {"key": "colliders", "name": "Asakusa01_Colliders", "position": [0, 0, 0],
                     "rotation": [0, 0, 0, 1], "scale": [1, 1, 1]}, "children": slots}


def _cameras(cams: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    out = {}
    for name, cam in cams.items():
        c = dict(cam)
        c["position"], c["target"] = world_point(cam["position"]), world_point(cam["target"])
        out[name] = c
    return out


def _finish(doc: dict[str, Any], tests: list[dict[str, Any]]) -> dict[str, Any]:
    doc["tests"] = tests
    doc["limits"] = {"expandedNodes": math.ceil(_count_json_nodes(doc) * 1.2)}
    return doc


def unlit_materials(doc: dict[str, Any]) -> None:
    """Stage 4b signs: exported PBS materials whose spec has ``unlit`` become UnlitMaterial (bright in daylight)
    under a new ``ul_`` key (a type change needs a new key, stage 2b), keeping the sign texture. A ``sprite``
    material gets an atlas, an animator and a clock on its provider slot; a ``scroll`` material a Panner2D.
    The animated members (TextureScale, TextureOffset) are left undeclared, so apply never fights the drivers."""
    # The exporter cuts material slugs to 40 characters and ``material_Asakusa01_`` takes 19, so a longer unlit key
    # would no longer match MATERIAL_KEY's spec lookup and silently stay PBS.
    for name, spec in MATERIALS.items():
        if spec.unlit is not None and len(name) > 21:
            raise ValueError(f"unlit material key {name!r} is {len(name)} characters; the exporter keeps at most 21")
    renames: dict[str, str] = {}
    for node in _walk(doc):
        extra: list[dict[str, Any]] = []
        for component in node.get("components", []):
            match = MATERIAL_KEY.search(str(component.get("key", "")))
            if component.get("type") != PBS_METALLIC or not match:
                continue
            spec = MATERIALS.get(match.group(1))
            if spec is None:
                continue
            if spec.unlit is None:
                if spec.scroll:                  # a scrolling PBS material (the river): same Panner2D on its provider
                    extra.append({"key": f"{component['key']}-panner", "type": "FrooxEngine.Panner2D",
                                  "fields": {"_target": f"$member:{component['key']}.TextureOffset",
                                             "_speed": list(spec.scroll), "_repeat": [1.0, 1.0]}})
                continue
            new = renames[component["key"]] = f"ul_{component['key']}"
            fields: dict[str, Any] = {"Texture": component.get("fields", {}).get("AlbedoTexture"),
                                      "TintColor": [1.0, 1.0, 1.0, 1.0], "BlendMode": spec.unlit, "Sidedness": spec.sidedness}
            if spec.unlit == "Cutout":
                fields["AlphaCutoff"] = spec.cutoff
            if spec.unlit in ("Alpha", "Additive"):          # Opaque and Cutout keep writing depth
                fields["ZWrite"] = "Off"
            component.update(key=new, type=UNLIT, fields=fields)
            if spec.sprite:
                cols, rows, frames, seconds = spec.sprite
                extra += [
                    {"key": f"{new}-atlas", "type": "FrooxEngine.AtlasInfo",
                     "fields": {"GridSize": [cols, rows], "GridFrames": frames}},
                    {"key": f"{new}-animator", "type": "FrooxEngine.UVAtlasAnimator",
                     "fields": {"AtlasInfo": f"$component:{new}-atlas", "ScaleField": f"$member:{new}.TextureScale",
                                "OffsetField": f"$member:{new}.TextureOffset"}},
                    {"key": f"{new}-clock", "type": "FrooxEngine.TimeIntDriver",
                     "fields": {"Scale": 1.0 / seconds, "Repeat": frames, "PingPong": False,
                                "Target": f"$member:{new}-animator.Frame"}}]
            if spec.scroll:
                extra.append({"key": f"{new}-panner", "type": "FrooxEngine.Panner2D",
                              "fields": {"_target": f"$member:{new}.TextureOffset", "_speed": list(spec.scroll),
                                         "_repeat": [1.0, 1.0]}})
        if extra:
            node.setdefault("components", []).extend(extra)
    if renames:
        for node in _walk(doc):
            for component in node.get("components", []):
                component["fields"] = _rewrite_references(component.get("fields", {}), {}, renames)


def version_advert_assets(doc: dict[str, Any], bundle_dir: Path) -> None:
    """Give advert images and display meshes content keys instead of inheriting old saved asset URLs.

    Follow the converted material and renderer references, not exporter filenames/provider names. Only
    asset keys and their references change; slots, components and source paths remain stable. This is a
    recovery path for stale asset state, not a fix for ResoLoop's saved-URL migration itself.
    """
    nodes = list(_walk(doc))
    components = {c["key"]: c for node in nodes for c in node.get("components", [])}
    parents = {id(child): node for node in nodes for child in node.get("children", [])}
    adverts: set[str] = set()
    selected: set[str] = set()

    def add_provider_asset(reference: Any) -> None:
        if not isinstance(reference, str) or not reference.startswith("$component:"):
            return
        provider = components.get(reference[len("$component:"):], {})
        url = provider.get("fields", {}).get("URL", "")
        if isinstance(url, str) and url.startswith("$asset:"):
            selected.add(url[len("$asset:"):])

    for key, component in components.items():
        match = MATERIAL_KEY.search(key)
        if (component.get("type") == UNLIT and match and match.group(1) in MATERIALS
                and match.group(1).startswith(("ad_", "far_ad_", "holo_sponsor"))):
            adverts.add(f"$component:{key}")
            add_provider_asset(component.get("fields", {}).get("Texture"))
    for node in nodes:
        for component in node.get("components", []):
            fields = component.get("fields", {})
            if component.get("type") != "FrooxEngine.MeshRenderer" or not any(
                    material in adverts for material in fields.get("Materials", [])):
                continue
            add_provider_asset(fields.get("Mesh"))
            parent = parents.get(id(node), {})
            if re.fullmatch(r"river-(?:adship|buoy-[0-9]+)", parent.get("slot", {}).get("name", "")):
                for housing in parent.get("components", []):
                    if housing.get("type") == "FrooxEngine.MeshRenderer":
                        add_provider_asset(housing.get("fields", {}).get("Mesh"))
    renames: dict[str, str] = {}
    for key in selected:
        asset = doc["assets"][key]
        source = asset.get("source", "")
        if asset.get("kind") in ("texture", "mesh") and source and "://" not in source:
            digest = hashlib.sha256((Path(bundle_dir) / source).read_bytes()).hexdigest()
            renames[key] = f"{key}_sha256_{digest}"
    if renames:
        doc["assets"] = {renames.get(key, key): asset for key, asset in doc["assets"].items()}
        for component in components.values():
            component["fields"] = _rewrite_references(component.get("fields", {}), renames, {})


def attach_lights(children: list[dict[str, Any]], specs: list[dict[str, Any]]) -> None:
    """Put one ``FrooxEngine.Light`` slot per spec under the slot named by its owner (Spec 6.2)."""
    owners: dict[str, dict[str, Any]] = {}
    for top in children:
        for node in _walk(top):
            owners.setdefault(str(node.get("slot", {}).get("name", "")), node)
    for spec in specs:
        owner = owners.get(spec["owner"])
        if owner is None:
            raise ValueError(f"{spec['id']}: no slot named {spec['owner']!r} to hang the light on")
        at = owner["slot"].get("position", [0.0, 0.0, 0.0])
        fields = {"LightType": spec["type"], "Intensity": spec["intensity"], "Color": list(spec["color"]),
                  "Range": spec["range"], "ShadowType": spec["shadow"]}
        owner.setdefault("children", []).append({
            "slot": {"key": spec["id"], "name": spec["id"], "position": [spec["position"][k] - at[k] for k in range(3)],
                     "rotation": [0.0, 0.0, 0.0, 1.0], "scale": [1.0, 1.0, 1.0]},
            "components": [{"key": f"{spec['id']}-light", "type": "FrooxEngine.Light", "fields": fields}]})


def attach_drivers(children: list[dict[str, Any]], specs: list[dict[str, Any]]) -> None:
    """Put a Spinner (``kind`` "spin") or a Wiggler ("wiggle") on the slot named by each spec's owner (Spec 6.5).

    The driver turns the slot's rotation at runtime, so the slot manages only its position and scale: with the
    rotation managed, every re-apply wrote it back and never converged (slum02, measured live).
    """
    owners: dict[str, dict[str, Any]] = {}
    for top in children:
        for node in _walk(top):
            owners.setdefault(str(node.get("slot", {}).get("name", "")), node)
    for spec in specs:
        owner = owners.get(spec["owner"])
        if owner is None:
            raise ValueError(f"no slot named {spec['owner']!r} to drive")
        key = owner["slot"]["key"]
        target = f"$slot-member:{key}.Rotation"
        if spec["kind"] == "spin":
            component = {"key": f"spinner-{key}", "type": "FrooxEngine.Spinner",
                         "fields": {"_target": target, "_speed": list(spec["speed"])}}
        elif spec["kind"] == "wiggle":
            component = {"key": f"wiggler-{key}", "type": "FrooxEngine.Wiggler",
                         "fields": {"_target": target, "_speed": list(spec["speed"]),
                                    "_magnitude": list(spec["magnitude"]), "_seed": list(spec["seed"])}}
        else:
            raise ValueError(f"{spec['owner']}: unknown drive {spec['kind']!r}")
        owner.setdefault("components", []).append(component)
        owner["slot"]["managedFields"] = ["position", "scale"]


def _geometry_digest(path: Path) -> str:
    """A mesh file's geometry: everything but the per-vertex normals and tangents, which the exporter computes per
    object and which differ in the last digits between copies of one mesh (measured on two black cars)."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict) and isinstance(data.get("vertices"), list):
        data = {**data, "vertices": [{k: v for k, v in vertex.items() if k not in ("normal", "tangent")}
                                     if isinstance(vertex, dict) else vertex for vertex in data["vertices"]]}
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode("utf-8")).hexdigest()


def share_meshes(doc: dict[str, Any], bundle_dir: Path, sectors: tuple[str, ...] | None = None) -> dict[str, int]:
    """Spec 6.6 (the same kind reuses the same mesh): the exporter writes one mesh asset and one StaticMesh per
    object, even for copies of one Blender mesh. Within each sector named here (``SHARED_MESH_SECTORS`` when None),
    objects whose mesh files hold the same geometry (``_geometry_digest``) keep only the first object's StaticMesh:
    the others lose theirs and their renderers (and anything else that referred to it) point at the first, and the
    unused mesh assets go. A sector never points at another's mesh, so each stays whole on its own. Slots stay
    where they are, so copies under a spinning parent (the traffic lanes) work the same way."""
    tops = {f"sector-{s}" for s in (SHARED_MESH_SECTORS if sectors is None else sectors)}
    meshes: list[tuple[str, dict[str, Any], dict[str, Any], str]] = []
    for top in doc["children"]:
        if top["slot"]["key"] not in tops:
            continue
        for node in _walk(top):
            for component in node.get("components", []):
                url = str(component.get("fields", {}).get("URL", ""))
                if component.get("type") == STATIC_MESH and url.startswith("$asset:"):
                    meshes.append((top["slot"]["key"], node, component, url[len("$asset:"):]))
    first: dict[tuple[str, str], str] = {}
    renames: dict[str, str] = {}
    dropped: set[str] = set()
    for sector, node, component, asset in meshes:
        key = (sector, _geometry_digest(Path(bundle_dir) / doc["assets"][asset]["source"]))
        if key not in first:
            first[key] = component["key"]
            continue
        renames[component["key"]] = first[key]
        node["components"] = [c for c in node["components"] if c is not component]
        dropped.add(asset)
    if renames:
        for node in _walk(doc):
            for component in node.get("components", []):
                component["fields"] = _rewrite_references(component.get("fields", {}), {}, renames)
    used = json.dumps(doc["children"])
    removed = [a for a in sorted(dropped) if f'"$asset:{a}"' not in used]
    for asset in removed:
        del doc["assets"][asset]
    return {"meshes": len(meshes), "shared": len(renames), "assets_removed": len(removed)}


def build_world_manifest(bundle_dir: Path = CONTENT_DIR, layout: dict[str, Any] | None = None) -> dict[str, Any]:
    layout = layout or build_layout()
    used = {"root", "colliders"}
    assets, children = _merge(bundle_dir, SECTORS, used)
    children.append(_collider_group(layout))
    attach_lights(children, layout_lights(layout))
    attach_drivers(children, traffic_drivers())
    doc = {
        "schemaVersion": "1", "ownership": {"key": OWNERSHIP_KEY},
        "slot": {"key": "root", "name": ROOT_NAME, "parent": "Root", "position": list(ROOT_POSITION),
                 "rotation": _yaw_quaternion(ROOT_YAW_DEG), "scale": [1, 1, 1]},
        "assets": assets, "components": [], "children": children, "cameras": _cameras(layout["cameras"]),
    }
    share_meshes(doc, bundle_dir)
    vertex_colour_materials(doc)
    unlit_materials(doc)
    version_advert_assets(doc, bundle_dir)
    ar_runtime.extend_world_manifest(doc, ar_screens.screens(layout), ar_displays.load_registry())
    tests = [{"name": "root-exists", "assertions": [{"target": "$slot:root", "exists": True}]},
             {"name": "colliders-exist", "assertions": [{"target": "$slot:colliders", "exists": True}]}]
    tests += [{"name": f"sector-{s}-exists", "assertions": [{"target": f"$slot:sector-{s}", "exists": True}]}
              for s in SECTORS]
    return _finish(doc, tests)


def build_range_manifest(bundle_dir: Path = CONTENT_DIR, layout: dict[str, Any] | None = None) -> dict[str, Any]:
    layout = layout or build_layout()
    assets, children = _merge(bundle_dir, ("range-test",), {"root"})
    eye = [0.0, RANGE_EYE_HEIGHT, 0.0]
    mid = sum(m["bearing"] for m in layout["range_markers"]) / len(layout["range_markers"])
    drop = 100 * math.tan(math.radians(RANGE_LOOK_DOWN_DEG))
    target = [round(100 * math.sin(math.radians(mid)), 2), round(RANGE_EYE_HEIGHT - drop, 2),
              round(100 * math.cos(math.radians(mid)), 2)]
    doc = {
        "schemaVersion": "1", "ownership": {"key": RANGE_OWNERSHIP_KEY},
        "slot": {"key": "root", "name": RANGE_ROOT_NAME, "parent": "Root", "position": [0, 0, 0],
                 "rotation": [0, 0, 0, 1], "scale": [1, 1, 1]},
        "assets": assets, "components": [], "children": children,
        "cameras": {"range": {"position": list(eye), "target": target, "fieldOfView": 70,
                              "width": 1280, "height": 720, "representative": True}},
    }
    return _finish(doc, [{"name": "range-root-exists", "assertions": [{"target": "$slot:root", "exists": True}]}])


def write(doc: dict[str, Any], path: Path) -> None:
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("target", choices=("world", "range"))
    args = p.parse_args()
    if args.target == "world":
        write(build_world_manifest(), CONTENT_DIR / WORLD_NAME)
    else:
        write(build_range_manifest(), CONTENT_DIR / RANGE_NAME)


if __name__ == "__main__":
    main()
