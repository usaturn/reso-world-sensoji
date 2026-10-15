"""Finish one Meshy refine GLB for asakusa01: one low-poly mesh, normalised size, textures baked from the source.

Run (project directory):
  resoloop blender run assets/meshy/tools/finish.py --arg=--input --arg=<refine model.glb> --arg=--name --arg=fujin
    --arg=--height --arg=2.6 --arg=--target --arg=20000 --arg=--texture-size --arg=2048
    --arg=--output-dir --arg=assets/meshy/fujin [--arg=--yaw --arg=0] [--arg=--meta-extra --arg=<json file>]

The material checks are the meshy-resoloop wrapper's own (``meshy_blender.preflight`` and ``adapt_material``:
opaque Principled, direct images, glTF metallic/roughness split into grayscale images). One difference: the
glTF importer of Blender 5 names the UV map on every Normal Map node (``uv_map = "UVMap"``), which the wrapper's
convert rejects although it is the active UV map. Such a node is reset to the active UV map (``uv_map = ""``),
which renders the same; any other UV map is still rejected (approved by the user on 2026-10-11, Issue #77).
Culling is not preserved (accepted by the user on 2026-10-11).

A Meshy mesh has 0.3-2 million triangles and arrives split along every UV seam; the coincident vertices are
welded first (``weld``), otherwise the patches shrink apart in the decimation and open dark cracks. Decimating to a
few thousand triangles distorts Meshy's UVs (smeared labels), so the decimated copy gets a new UV map (open3d's
UVAtlas, ``uvatlas_uv.py``; #87 replaced B3's Smart UV Project, whose thousands of small islands used 5-47 % of the
texture) and every map is baked onto it from the full source with Cycles (selected to active): albedo,
metallic, roughness and emission through an Emission shader, the normal map as a tangent-space normal bake, which
also keeps the source's fine detail. The bake margin fills the gaps between the new islands.

A baked emission map whose brightest pixel is below 32/255 is dropped (Meshy's maps are practically black for
most assets); ``meta.json`` records ``emission: {kept, max_255}``.

Output: ``<name>.blend`` (object ``<name>`` in collection ``Asakusa01Meshy<Title>Export``, one material
``Asakusa01_meshy_<name>``), ``textures/<name>-albedo.jpg``, ``textures/<name>-<role>.png`` and ``meta.json``.
The origin is the bottom centre, the height is ``--height`` metres, the front faces Blender -Y (the glTF +Z
front of a Meshy model).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECT_ROOT / ".agents" / "skills" / "meshy-resoloop" / "scripts"))
import meshy_blender as mb  # noqa: E402

DECIMATE_FACTORS = (0.98, 0.9, 0.8, 0.7, 0.6, 0.5)
TOP_BAND = 0.03             # --pivot top: the origin goes under the centre of the top 3 % of the height
OUTLINE_BANDS = 50          # meta.json "outline": the extent in 2 % slices of the height
EMISSION_MIN = 32 / 255      # a baked emission map whose brightest pixel is below this is dropped (practically black)
# uvatlas_uv.py runs in the project's uv environment with the "meshy" group (open3d): Blender's Python has no open3d.
UVATLAS_RUN = ("uv", "run", "--project", str(PROJECT_ROOT), "--group", "meshy", "python")


def title(name: str) -> str:
    return "".join(part.capitalize() for part in name.split("-"))


def triangles(obj) -> int:
    obj.data.calc_loop_triangles()
    return len(obj.data.loop_triangles)


def vertex_bounds(obj) -> tuple[np.ndarray, np.ndarray]:
    co = np.empty(len(obj.data.vertices) * 3, dtype=np.float64)
    obj.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    return co.min(axis=0), co.max(axis=0)


def import_checked(path: Path) -> list:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path))
    objects = list(bpy.context.scene.objects)
    meshes = [o for o in objects if o.type == "MESH"]
    if not meshes:
        raise mb.Rejected(path.name, "no_meshes")
    for obj in objects:
        if obj.type not in {"MESH", "EMPTY"} or obj.animation_data or obj.constraints or obj.instance_type != "NONE":
            raise mb.Rejected(obj.name, "static_mesh_hierarchy_required")
        if obj.type == "MESH":
            if obj.data.shape_keys or obj.modifiers:
                raise mb.Rejected(obj.name, "rig_shape_keys_modifiers_unsupported")
            if not obj.data.uv_layers.active:
                raise mb.Rejected(obj.name, "active_uv_required")
            if any(slot is None for slot in obj.data.materials) or not obj.data.materials:
                raise mb.Rejected(obj.name, "material_required")
    return meshes


def reset_normal_uv_maps(meshes) -> list[str]:
    """Normal Map nodes naming the active UV map behave like the default (empty) one; reset them."""
    active = {o.data.uv_layers.active.name for o in meshes}
    if len(active) != 1:
        raise mb.Rejected(meshes[0].name, "single_active_uv_name_required")
    (uv_name,) = active
    reset = []
    for material in {m for o in meshes for m in o.data.materials}:
        for node in material.node_tree.nodes:
            if node.type == "NORMAL_MAP" and node.uv_map:
                if node.uv_map != uv_name:
                    raise mb.Rejected(material.name, "normal_map_on_other_uv")
                node.uv_map = ""
                reset.append(material.name)
    return sorted(set(reset))


def principled_defaults() -> dict:
    temporary = bpy.data.materials.new("MeshyDefaults")
    defaults = {s.name: mb.socket_value(s) for s in temporary.node_tree.nodes.get("Principled BSDF").inputs
                if hasattr(s, "default_value")}
    bpy.data.materials.remove(temporary)
    return defaults


def join(meshes):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in meshes:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    if len(meshes) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    for other in list(bpy.context.scene.objects):
        if other is not obj:
            bpy.data.objects.remove(other, do_unlink=True)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return obj


def weld(obj, dist: float = 1e-6) -> int:
    """Weld coincident vertices. glTF splits a vertex wherever its UV or normal changes, so a Meshy mesh arrives as
    a patchwork of separate UV islands (about 110,000 open edges on stall-griddle; the importer's merge_vertices
    keeps them apart because the normals differ). Decimated unwelded, the patches shrink apart and open dark cracks.
    The UVs stay per face corner, so the seams survive. Returns the number of vertices removed."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    before = len(bm.verts)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=dist)
    removed = before - len(bm.verts)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return removed


def normalise(obj, height: float, yaw: float, plan: float = 1.0, pivot: str = "bounds") -> float:
    """Turn by ``yaw``, scale to ``height`` and squeeze the plan (Blender X and Y) by ``plan`` (#93: the Sky Tree keeps
    its height but takes the current trunk's 130 m base). The origin goes to the bottom, under the centre of the
    bounding box, or with ``pivot`` "top" under the centre of the top ``TOP_BAND`` of the height (a tower's spire, whose
    axis is off the box's centre when decks or pads stick out to one side). Returns the height's scale."""
    obj.data.transform(Matrix.Rotation(math.radians(yaw), 4, "Z"))
    lo, hi = vertex_bounds(obj)
    if not math.isfinite(hi[2] - lo[2]) or hi[2] - lo[2] <= 1e-8:
        raise mb.Rejected(obj.name, "positive_model_height_required")
    scale = height / (hi[2] - lo[2])
    if pivot == "top":
        co = np.empty(len(obj.data.vertices) * 3, dtype=np.float64)
        obj.data.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        top = co[co[:, 2] >= hi[2] - TOP_BAND * (hi[2] - lo[2])]
        centre = ((top[:, 0].min() + top[:, 0].max()) / 2, (top[:, 1].min() + top[:, 1].max()) / 2)
    else:
        centre = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2)
    obj.data.transform(Matrix.Diagonal((scale * plan, scale * plan, scale, 1.0))
                       @ Matrix.Translation(-Vector((centre[0], centre[1], lo[2]))))
    obj.data.update()
    return scale


def outline(obj, bands: int = OUTLINE_BANDS) -> list[list[float]]:
    """The model's extent in each of ``bands`` equal slices of its height, bottom first: [x min, x max, y min, y max]
    in metres about the origin (Blender axes: X across, -Y the front). A placement check reads it from meta.json."""
    co = np.empty(len(obj.data.vertices) * 3, dtype=np.float64)
    obj.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    lo, hi = co[:, 2].min(), co[:, 2].max()
    k = np.minimum(((co[:, 2] - lo) / (hi - lo) * bands).astype(int), bands - 1)
    out = []
    for band in range(bands):
        s = co[k == band]
        out.append([round(float(v), 3) for v in (s[:, 0].min(), s[:, 0].max(), s[:, 1].min(), s[:, 1].max())]
                   if len(s) else None)
    return out


def voxel_remesh(obj, size: float) -> dict:
    """Blender's voxel remesh, for a mesh with so many holes (woven straw, heaped scrap) that collapse stalls far
    above the target: it closes holes thinner than ``size`` metres. The look of the closed holes comes back in the
    bake from the untouched source."""
    before = triangles(obj)
    mod = obj.modifiers.new("Remesh", "REMESH")
    mod.mode, mod.voxel_size, mod.adaptivity = "VOXEL", size, 0.0
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    return {"voxel_size_m": round(size, 5), "before": before, "after": triangles(obj)}


def decimate(obj, target: int) -> list[dict]:
    """Collapse-decimate to ``target`` triangles at most. Collapse lands a little above the asked ratio and cannot
    shrink a closed part below a few triangles, so a mesh of many small closed parts stalls just over the target
    (ningyoyaki-display: 5,094 after any number of passes). Each attempt starts again from the full mesh with a
    lower ratio until the result fits."""
    full = obj.data.copy()
    before = triangles(obj)
    steps = []
    if before <= target:
        bpy.data.meshes.remove(full)
        return steps
    for factor in DECIMATE_FACTORS:
        if steps:                                   # start again from the full mesh
            spent = obj.data
            obj.data = full.copy()
            bpy.data.meshes.remove(spent)
        ratio = target / before * factor
        mod = obj.modifiers.new("Decimate", "DECIMATE")
        mod.decimate_type, mod.ratio, mod.use_collapse_triangulate = "COLLAPSE", ratio, True
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
        steps.append({"before": before, "ratio": round(ratio, 6), "after": triangles(obj)})
        if steps[-1]["after"] <= target:
            break
    bpy.data.meshes.remove(full)
    if triangles(obj) > target:
        raise mb.Rejected(obj.name, f"decimate_did_not_reach_{target}")
    return steps


def clean_normals(obj, angle: float = 40.0) -> None:
    """Drop the custom split normals the glTF importer brought in: after decimation they no longer fit the faces
    and shade as dark cracks. Shade smooth, sharp above ``angle`` degrees (no modifier is added)."""
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.mesh.customdata_custom_splitnormals_clear()
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle))

def triangulate(obj) -> None:
    """Make every face a triangle (Voxel Remesh leaves quads when the collapse has nothing to cut)."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def unwrap_smart(obj) -> dict:
    """B3's unwrap: one Smart UV Project map. It cut the decimated meshes into hundreds to thousands of islands and
    used 5-47 % of the texture (#87), so it is kept only to compare against (``--uv smart``)."""
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.004)
    bpy.ops.object.mode_set(mode="OBJECT")
    return {"method": "Smart UV Project 66 deg, island margin 0.004"}


def unwrap_uvatlas(obj, size: int, gutter: float) -> dict:
    """open3d's UVAtlas charts packed into a ``size`` px square, ``gutter`` px between them (``uvatlas_uv.py`` through
    ``UVATLAS_RUN``)."""
    me = obj.data
    positions = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.vertices.foreach_get("co", positions)
    faces = np.empty(len(me.polygons) * 3, dtype=np.int32)
    me.polygons.foreach_get("vertices", faces)
    with tempfile.TemporaryDirectory() as tmp:
        src, dst = Path(tmp) / "mesh.npz", Path(tmp) / "uv.npz"
        np.savez(src, positions=positions.reshape(-1, 3), faces=faces.reshape(-1, 3))
        run = subprocess.run([*UVATLAS_RUN, str(Path(__file__).with_name("uvatlas_uv.py")), str(src), str(dst),
                              "--size", str(size), "--gutter", str(gutter)], capture_output=True, text=True)
        if run.returncode:
            raise RuntimeError(f"uvatlas_uv.py failed: {run.stderr[-2000:]}")
        result = np.load(dst)
        corner_uv = result["uv"].reshape(-1, 2)
        info = {"method": f"open3d {result['version']} UVAtlas", "charts": int(result["charts"]),
                "cover": round(float(result["cover"]), 4), "stretch": round(float(result["stretch"]), 4),
                "gutter_px": gutter}
    starts = np.empty(len(me.polygons), dtype=np.int64)
    me.polygons.foreach_get("loop_start", starts)
    uv = np.empty((len(me.loops), 2), dtype=np.float32)
    for corner in range(3):                          # triangles: loop_start + corner is the face's corner-th loop
        uv[starts + corner] = corner_uv[corner::3]
    me.uv_layers["UVMap"].data.foreach_set("uv", uv.ravel())
    return info


def unwrap(obj, method: str, size: int) -> dict:
    """Replace the UV maps with one new map (the decimated mesh's old UVs cross Meshy's island gaps)."""
    me = obj.data
    while me.uv_layers:
        me.uv_layers.remove(me.uv_layers[0])
    me.uv_layers.new(name="UVMap")
    if method == "smart":
        return unwrap_smart(obj)
    triangulate(obj)
    return unwrap_uvatlas(obj, size, max(2, size // 512))


def shaders(obj):
    """(material, principled, output) for every material of the source, following the active output's link."""
    found = []
    for material in obj.data.materials:
        output = next(n for n in material.node_tree.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
        found.append((material, output.inputs["Surface"].links[0].from_node, output))
    return found


def emit_from(source, socket: str) -> list:
    """Show ``socket`` of every source material as emission (its image, or its constant value). Returns undo info."""
    undo = []
    for material, principled, output in shaders(source):
        tree = material.node_tree
        emission = tree.nodes.new("ShaderNodeEmission")
        emission.inputs["Strength"].default_value = 1.0
        value = principled.inputs[socket]
        if value.is_linked:
            tree.links.new(value.links[0].from_socket, emission.inputs["Color"])
        else:
            v = value.default_value
            emission.inputs["Color"].default_value = tuple(v) if hasattr(v, "__len__") else (v, v, v, 1.0)
        tree.links.new(emission.outputs["Emission"], output.inputs["Surface"])
        undo.append((tree, emission, principled, output))
    return undo


def restore(undo) -> None:
    for tree, emission, principled, output in undo:
        tree.links.new(principled.outputs["BSDF"], output.inputs["Surface"])
        tree.nodes.remove(emission)


def has_emission(source) -> bool:
    for _, principled, _ in shaders(source):
        colour = principled.inputs["Emission Color"]
        if principled.inputs["Emission Strength"].default_value > 0 and (
                colour.is_linked or max(colour.default_value[:3]) > 0):
            return True
    return False


BAKES = (  # role, principled socket (None: normal bake), colour space, file suffix
    ("albedo", "Base Color", "sRGB", "jpg"),
    ("metallic", "Metallic", "Non-Color", "png"),
    ("roughness", "Roughness", "Non-Color", "png"),
    ("normal", None, "Non-Color", "png"),
    ("emission", "Emission Color", "sRGB", "png"),
)


def bake_maps(source, low, name: str, size: int, samples: int, out: Path) -> tuple[dict, dict, dict]:
    """Bake every map from ``source`` onto ``low`` (new material), save them under textures/, wire the material."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device, scene.cycles.samples = "CPU", samples
    lo, hi = vertex_bounds(low)
    extent = float(max(hi - lo))
    settings = scene.render.bake
    settings.use_selected_to_active, settings.use_cage = True, False
    settings.cage_extrusion = 0.02 * extent
    settings.max_ray_distance = 0.06 * extent
    settings.margin, settings.margin_type = max(4, size // 128), "EXTEND"
    settings.target, settings.use_clear = "IMAGE_TEXTURES", True
    material = bpy.data.materials.new(f"Asakusa01_meshy_{name}")
    low.data.materials.clear()
    low.data.materials.append(material)
    tree = material.node_tree
    principled = tree.nodes["Principled BSDF"]
    bpy.ops.object.select_all(action="DESELECT")
    source.select_set(True)
    low.select_set(True)
    bpy.context.view_layer.objects.active = low
    tex_dir = out / "textures"
    tex_dir.mkdir(parents=True, exist_ok=True)
    textures, nodes = {}, {}
    emission_info = {"kept": False, "max_255": None}      # None: the source has no emission
    emissive = has_emission(source)
    for role, socket, space, suffix in BAKES:
        if role == "emission" and not emissive:
            continue
        image = bpy.data.images.new(f"{name}-{role}", size, size, alpha=False)
        image.colorspace_settings.name = space
        if role == "normal":
            image.generated_color = (0.5, 0.5, 1.0, 1.0)
        node = tree.nodes.new("ShaderNodeTexImage")
        node.image = image
        tree.nodes.active = node
        if socket is None:
            bpy.ops.object.bake(type="NORMAL", normal_space="TANGENT")
        else:
            undo = emit_from(source, socket)
            try:
                bpy.ops.object.bake(type="EMIT")
            finally:
                restore(undo)
        path = tex_dir / f"{name}-{role}.{suffix}"
        image.filepath_raw = str(path)
        image.file_format = "JPEG" if suffix == "jpg" else "PNG"
        image.save(quality=95)
        image.source, image.filepath = "FILE", str(path)
        image.reload()
        if role == "emission":
            pixels = np.empty(size * size * 4, dtype=np.float32)
            image.pixels.foreach_get(pixels)
            peak = float(pixels.reshape(-1, 4)[:, :3].max())
            emission_info = {"kept": peak >= EMISSION_MIN, "max_255": int(round(peak * 255))}
            if not emission_info["kept"]:
                Path(image.filepath_raw).unlink()
                tree.nodes.remove(node)
                bpy.data.images.remove(image)
                continue
        nodes[role] = node
        textures[role] = {"file": f"textures/{path.name}", "size": [size, size], "color_space": space}
    links = tree.links
    links.new(nodes["albedo"].outputs["Color"], principled.inputs["Base Color"])
    links.new(nodes["metallic"].outputs["Color"], principled.inputs["Metallic"])
    links.new(nodes["roughness"].outputs["Color"], principled.inputs["Roughness"])
    normal_map = tree.nodes.new("ShaderNodeNormalMap")          # uv_map left empty: the active UV map
    links.new(nodes["normal"].outputs["Color"], normal_map.inputs["Color"])
    links.new(normal_map.outputs["Normal"], principled.inputs["Normal"])
    if "emission" in nodes:
        links.new(nodes["emission"].outputs["Color"], principled.inputs["Emission Color"])
        principled.inputs["Emission Strength"].default_value = 1.0
    bake = {"method": "Cycles selected-to-active", "samples": scene.cycles.samples,
            "cage_extrusion_m": round(settings.cage_extrusion, 4), "max_ray_distance_m": round(settings.max_ray_distance, 4),
            "margin_px": settings.margin}
    return textures, bake, emission_info


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--height", type=float, required=True)
    p.add_argument("--target", type=int, required=True)
    p.add_argument("--texture-size", type=int, required=True)
    p.add_argument("--output-dir", type=Path, required=True)
    p.add_argument("--yaw", type=float, default=0.0)
    p.add_argument("--meta-extra", type=Path)
    p.add_argument("--voxel", type=float, default=0.0, help="voxel size as a fraction of the height (0: no remesh)")
    p.add_argument("--uv", choices=("uvatlas", "smart"), default="uvatlas")
    p.add_argument("--samples", type=int, default=16, help="Cycles samples per bake pixel")
    p.add_argument("--plan-scale", type=float, default=1.0, help="squeeze across (X and Y) after the height")
    p.add_argument("--pivot", choices=("bounds", "top"), default="bounds",
                   help="origin under the bounding box's centre or under the top 3 %% of the height")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1:])
    out = args.output_dir.resolve()
    if (out / f"{args.name}.blend").exists():
        raise SystemExit(f"{out} already holds {args.name}.blend; use a new output directory")
    culling = mb.preflight(args.input, allow_culling_change=True)
    meshes = import_checked(args.input)
    source_triangles = sum(triangles(o) for o in meshes)
    normal_reset = reset_normal_uv_maps(meshes)
    defaults, cache = principled_defaults(), {}
    for material in sorted({m for o in meshes for m in o.data.materials}, key=lambda m: m.name):
        mb.adapt_material(material, defaults, cache)
    source = join(meshes)
    source.name = f"{args.name}-source"
    welded = weld(source)
    if not 0.0 < args.plan_scale <= 1.0:
        raise SystemExit("--plan-scale must be in (0, 1]")
    scale = normalise(source, args.height, args.yaw, args.plan_scale, args.pivot)
    low = source.copy()
    low.data = source.data.copy()
    bpy.context.scene.collection.objects.link(low)
    low.name = low.data.name = args.name
    remeshed = None
    if args.voxel:                                  # only for meshes whose holes stop the collapse (meta records it)
        remeshed = voxel_remesh(low, args.voxel * args.height)
    steps = decimate(low, args.target)
    low.data.name = args.name                        # a retry replaces the mesh data; keep the name free of ".001"
    clean_normals(low)
    uv_info = unwrap(low, args.uv, args.texture_size)
    lo, hi = vertex_bounds(low)
    textures, bake, emission = bake_maps(source, low, args.name, args.texture_size, args.samples, out)
    bpy.data.objects.remove(source, do_unlink=True)
    collection = bpy.data.collections.new(f"Asakusa01Meshy{title(args.name)}Export")
    bpy.context.scene.collection.children.link(collection)
    collection.objects.link(low)
    bpy.context.scene.collection.objects.unlink(low)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0      # no <name>.blend1 backup beside the asset
    blend = out / f"{args.name}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_mainfile()
    meta = {
        "name": args.name,
        "blend": blend.name,
        "object": low.name,
        "collection": collection.name,
        "materials": [m.name for m in low.data.materials],
        "source_glb": {"file": args.input.name, "sha256": hashlib.sha256(args.input.read_bytes()).hexdigest(),
                       "bytes": args.input.stat().st_size},
        "triangles_source": source_triangles,
        "triangles": triangles(low),
        "triangle_target": args.target,
        "welded_vertices": welded,
        "decimate": steps,
        "voxel_remesh": remeshed,
        "height_m": args.height,
        "yaw_deg": args.yaw,
        "scale_from_source": round(scale, 6),
        "plan_scale": args.plan_scale,
        "dimensions_m": [round(float(v), 4) for v in hi - lo],
        "bounds_m": {"min": [round(float(v), 4) for v in lo], "max": [round(float(v), 4) for v in hi]},
        "origin": "bottom centre" if args.pivot == "bounds" else "bottom, under the centre of the top 3 %",
        "outline": {"bands": OUTLINE_BANDS, "xy_m": outline(low)},
        "front": "Blender -Y (glTF +Z)",
        "textures": textures,
        "emission": emission,
        "bake": {**bake, "uv": uv_info},
        "normal_uv_map_reset": normal_reset,
        "material_culling_source": culling,
        "wrapper_meshy_blender_sha256": hashlib.sha256(Path(mb.__file__).read_bytes()).hexdigest(),
        "blender": bpy.app.version_string,
    }
    if args.meta_extra:
        meta.update(json.loads(args.meta_extra.read_text(encoding="utf-8")))
    (out / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"finished {args.name} triangles={meta['triangles']} dims={meta['dimensions_m']} textures={sorted(textures)}")


if __name__ == "__main__":
    main()
