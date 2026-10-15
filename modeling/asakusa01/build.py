"""Sector .blend builder.

Run: resoloop blender run modeling/asakusa01/build.py --arg=--sector --arg=riverside
     --arg=--output --arg=artifacts/asakusa01/riverside.blend --json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from modeling.asakusa01.geometry import merge_assembly, refine  # noqa: E402
from modeling.asakusa01.layout import build_layout, validate_layout  # noqa: E402
from modeling.asakusa01.materials import MATERIALS, make_blender_materials  # noqa: E402
from modeling.asakusa01.sectors import BUILD_TARGETS, resource_report, sector_assemblies  # noqa: E402
from modeling.asakusa01.vcolor import vertex_colors, wear_seed  # noqa: E402

REFINE = 1.5          # longest quad edge on objects with vertex colours (``meta["refine"]`` overrides it)
MESHY_DIR = PROJECT_ROOT / "assets" / "meshy"


def title(sector: str) -> str:
    return "".join(part.capitalize() for part in sector.split("-"))


def _triangles(mesh) -> int:
    return sum(len(p.vertices) - 2 for p in mesh.polygons)


def cut_mesh(bpy, mesh, triangles: int, collection):
    """``mesh`` cut down to ``triangles`` with Decimate (collapse); its UVs, and so B3's textures, carry over (C2:
    the air cars 1.4 km away need far fewer triangles than B3's 14,700)."""
    temp = bpy.data.objects.new("asakusa01-cut", mesh)
    collection.objects.link(temp)
    temp.modifiers.new("cut", "DECIMATE").ratio = triangles / _triangles(mesh)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    depsgraph.update()
    cut = bpy.data.meshes.new_from_object(temp.evaluated_get(depsgraph))
    bpy.data.objects.remove(temp, do_unlink=True)
    if abs(_triangles(cut) - triangles) > triangles // 20:
        raise RuntimeError(f"{mesh.name}: cut to {_triangles(cut)} triangles, not {triangles}")
    return cut


def place_meshy(bpy, a, collection, models: dict):
    """Stage 5 (B4): the Meshy model of an assembly with ``meta["meshy"]``, in place of its stand-in box. The first
    copy of a kind is appended from its blend (``assets/meshy/<asset>``); later copies share its mesh. The object
    keeps its transform (the model's rotation mode is a quaternion, so it is switched to Euler first). ``triangles``
    below the model's own cuts it down (``cut_mesh``), one mesh per asset and cut (C2)."""
    from modeling.asakusa01 import blender_io as io

    spec = a.meta["meshy"]
    asset = spec["asset"]
    if asset in models:
        obj = models[asset].copy()
    else:
        with bpy.data.libraries.load(str(MESHY_DIR / asset / f"{asset}.blend"), link=False) as (_, dst):
            dst.objects = [asset]
        obj = models[asset] = dst.objects[0]
        models[("mesh", asset)] = obj.data
    collection.objects.link(obj)
    full = models[("mesh", asset)]
    want = spec["triangles"]
    if want < _triangles(full):
        if (asset, want) not in models:
            models[(asset, want)] = cut_mesh(bpy, full, want, collection)
        obj.data = models[(asset, want)]
    else:
        obj.data = full
    obj.name = a.name
    if obj.name != a.name:
        raise RuntimeError(f"object name {a.name!r} is taken")
    obj.location = io.resonite_to_blender(spec["position"])
    obj.rotation_mode = "XYZ"
    obj.rotation_euler = (0.0, 0.0, io.facing_to_blender_z(spec["facing"]))
    obj.scale = (spec["scale"],) * 3
    return obj


def write_scene(sector: str, output: Path, ao_samples: int = 16) -> dict:
    import bpy
    from modeling.asakusa01 import blender_io as io

    if sector not in BUILD_TARGETS or output.suffix != ".blend":
        raise ValueError("bad sector or output")
    data = build_layout()
    if issues := validate_layout(data):
        raise RuntimeError(f"layout invalid: {issues[:4]}")
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    collection_name = f"Asakusa01{title(sector)}Export"
    export = bpy.data.collections.new(collection_name)
    bpy.context.scene.collection.children.link(export)
    lookup = make_blender_materials()
    assemblies = sector_assemblies(data, sector)
    report = resource_report(assemblies, sector)
    coloured = []
    objects = {}
    models: dict = {}
    for a in assemblies:
        if a.meta.get("empty"):                   # a hub a driver turns (C2): a transform with no mesh
            obj = bpy.data.objects.new(a.name, None)
            obj.location = io.resonite_to_blender(a.origin)
            export.objects.link(obj)
        elif "meshy" in a.meta:
            obj = place_meshy(bpy, a, export, models)
        else:
            merged = merge_assembly(a)
            worn = any(MATERIALS[m].family for m in merged.materials)
            if worn:
                merged = refine(merged, a.meta.get("refine", REFINE))
            obj = io.create_object(bpy, merged, a.origin, lookup)
            if worn:
                io.write_colors(obj, vertex_colors(merged, a.origin, wear_seed(a.name), a.meta.get("tint")))
                coloured.append(obj)
            export.objects.link(obj)
        obj["asakusa01_kind"] = a.kind
        obj["asakusa01_sector"] = sector
        objects[a.name] = obj
    bpy.context.view_layer.update()
    for a in assemblies:                          # fittings hang on their owner (Spec 6.2), kept where they are
        if a.meta.get("parent"):
            child, owner = objects[a.name], objects[a.meta["parent"]]
            child.parent = owner
            child.matrix_parent_inverse = owner.matrix_world.inverted()
    report["coloured"] = len(coloured)          # objects with vertex colours; AO is baked into each of them
    report["empties"] = sum(bool(a.meta.get("empty")) for a in assemblies)
    report["ao"] = io.bake_ao(bpy, coloured, samples=ao_samples) if coloured else {"baked": 0}
    for obj in coloured:
        io.combine_ao(obj)
    names = {o.name for o in coloured}             # the objects themselves go away when the file is reopened
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output.resolve()))
    bpy.ops.wm.open_mainfile(filepath=str(output.resolve()))
    meshes = [o for o in bpy.data.collections[collection_name].objects if o.type == "MESH"]
    meshed = sum(not a.meta.get("empty") for a in assemblies)
    if len(meshes) != meshed or any(not o.data.uv_layers for o in meshes):
        raise RuntimeError(f"expected {meshed} meshes with UV0 after reopen, got {len(meshes)}")
    for o in meshes:
        if o.name in names and (o.data.color_attributes.get("Col") is None or o.data.color_attributes.get("AO")):
            raise RuntimeError(f"{o.name}: missing Col or leftover AO after reopen")
    report.update({"blend_path": str(output.resolve()), "blender_version": bpy.app.version_string,
                   "export_collection": collection_name,
                   "triangles_blender": sum(len(p.vertices) - 2 for o in meshes for p in o.data.polygons)})
    (output.parent / f"{sector}-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                                         encoding="utf-8")
    return report


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--sector", choices=BUILD_TARGETS, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    report = write_scene(args.sector, args.output)
    print("ASAKUSA01_SECTOR_REPORT=" + json.dumps({k: v for k, v in report.items() if k != "triangles_per_object"},
                                                  ensure_ascii=False))


if __name__ == "__main__":
    main()
