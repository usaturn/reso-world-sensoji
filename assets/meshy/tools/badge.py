"""#94: the black car's grille badge as its own small part, so the crest stays sharp: the finished car spreads one
texture over the whole car (about 21 px across the badge at 2048), this part gives the badge a texture of its own.

The badge's faces are cut out of the full Meshy source (the dome on the grille), put through the same turn, scale
and origin as ``finish.py`` gives the car (so the part sits on the car when both are placed with the car's
position, facing and scale), lifted off the surface by ``--offset`` metres, and mapped straight on from the front
(UV = the crest's own square). The textures are drawn here: black lacquer, the crest in flat gold (metallic) and a
tangent-space normal map that raises the crest a little (``--relief`` metres, edges softened over ``--soften`` px).

``--body`` (the finished car's .blend) checks that the decimated car stays behind the part: rays cast along -axis on a
grid across the part must meet the part at least ``CLEARANCE`` before the car (``clearance_m`` in meta.json is the
least gap; where the car came in front, its own coarse copy of the crest smudged the badge's).

Run (project directory):
  resoloop blender run assets/meshy/tools/badge.py --arg=--input --arg=<source.glb> --arg=--car-meta
    --arg=assets/meshy/black-car/meta.json --arg=--masks --arg=<decal masks png> --arg=--center --arg=x,y,z
    --arg=--axis --arg=-1,0,0 --arg=--diameter --arg=0.05 --arg=--output-dir --arg=assets/meshy/black-car-badge
    [--arg=--body --arg=assets/meshy/black-car/black-car.blend]

``--masks`` is the crest's square (R = the crest, G = the disc it fills), as ``decal.py`` makes it from the crest PNG.
``--center``, ``--axis`` and ``--diameter`` are in the source's own frame (Blender axes after the glTF import, as
measured on the source), ``--diameter`` across the crest's disc.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import finish  # noqa: E402  (the car's import, weld and turn; it also loads the wrapper's checks)

LACQUER = (14, 14, 16)        # sRGB of the disc behind the crest
LACQUER_ROUGHNESS = 0.2
GOLD = (212, 172, 82)         # sRGB of the crest (the user chose flat gold, 2026-10-12)
GOLD_ROUGHNESS = 0.28
CLEARANCE = 0.0003            # metres the finished car must stay behind the badge's face everywhere
GRID = 200                    # rays across the part's square for the clearance check


def args():
    p = argparse.ArgumentParser()
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--car-meta", type=Path, required=True)
    p.add_argument("--masks", type=Path, required=True)
    p.add_argument("--center", required=True)
    p.add_argument("--axis", required=True)
    p.add_argument("--diameter", type=float, required=True)
    p.add_argument("--output-dir", type=Path, required=True)
    p.add_argument("--name", default="black-car-badge")
    p.add_argument("--cover", type=float, default=1.08, help="the part's radius over the crest's")
    p.add_argument("--depth", type=float, default=0.2, help="faces within this x the diameter of the badge's plane")
    p.add_argument("--offset", type=float, default=0.0035, help="metres off the source surface")
    p.add_argument("--texture-size", type=int, default=512)
    p.add_argument("--relief", type=float, default=0.0004, help="metres the crest stands out in the normal map")
    p.add_argument("--soften", type=float, default=1.5, help="px of the crest's softened edge in the normal map")
    p.add_argument("--body", type=Path)
    return p.parse_args(sys.argv[sys.argv.index("--") + 1:])


def vec(text: str) -> Vector:
    return Vector(tuple(float(v) for v in text.split(",")))


def car_frame(obj, car: dict) -> Matrix:
    """The transform ``finish.normalise`` applies to the car (pivot at the bounds, no plan squeeze), from the same
    source: turn by the car's yaw, scale to its height, origin at the bottom centre."""
    if car.get("plan_scale", 1.0) != 1.0 or car.get("origin") != "bottom centre":
        raise SystemExit("the car was finished with a plan squeeze or another pivot; badge.py follows bottom centre")
    turn = Matrix.Rotation(math.radians(car["yaw_deg"]), 4, "Z")
    co = np.empty(len(obj.data.vertices) * 3)
    obj.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3) @ np.array(turn.to_3x3()).T
    lo, hi = co.min(0), co.max(0)
    scale = car["height_m"] / (hi[2] - lo[2])
    if abs(scale / car["scale_from_source"] - 1) > 1e-5:
        raise SystemExit(f"scale {scale} differs from the car's {car['scale_from_source']}: not the car's source")
    centre = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]))
    return Matrix.Diagonal((scale, scale, scale, 1.0)) @ Matrix.Translation(-centre) @ turn


def cut(source, centre: Vector, axis: Vector, radius: float, depth: float):
    """A new object of the source's faces on the badge: within ``radius`` of the axis through ``centre``, within
    ``depth`` of its plane, facing along ``axis``; only the piece connected to the face nearest the centre."""
    bm = bmesh.new()
    bm.from_mesh(source.data)
    bm.normal_update()
    bm.faces.ensure_lookup_table()
    keep = set()
    for f in bm.faces:
        d = f.calc_center_median() - centre
        along = d.dot(axis)
        if abs(along) < depth and (d - axis * along).length < radius and f.normal.dot(axis) > 0.3:
            keep.add(f.index)
    if not keep:
        raise SystemExit("no source face on the badge")
    seed = min(keep, key=lambda i: (bm.faces[i].calc_center_median() - centre).length)
    piece, todo = {seed}, [seed]
    while todo:
        f = bm.faces[todo.pop()]
        for e in f.edges:
            for g in e.link_faces:
                if g.index in keep and g.index not in piece:
                    piece.add(g.index)
                    todo.append(g.index)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index not in piece], context="FACES")
    mesh = bpy.data.meshes.new("badge")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("badge", mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj, len(keep), len(piece)


def lift(obj, offset: float) -> None:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * offset
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def project_uv(obj, centre: Vector, x: Vector, y: Vector, span: float) -> None:
    me = obj.data
    while me.uv_layers:
        me.uv_layers.remove(me.uv_layers[0])
    uv = me.uv_layers.new(name="UVMap")
    for loop in me.loops:
        d = me.vertices[loop.vertex_index].co - centre
        uv.data[loop.index].uv = (d.dot(x) / span + 0.5, d.dot(y) / span + 0.5)


def resample(img: np.ndarray, n: int, share: float) -> np.ndarray:
    """``img`` (square, bottom row first) drawn ``share`` of an ``n`` px canvas wide in its centre, bilinear;
    outside it the edge value of 0 (the masks are 0 at their border)."""
    size = img.shape[0]
    c = (np.arange(n) + 0.5) / n                       # canvas coordinate 0..1
    s = ((c - 0.5) / share + 0.5) * size - 0.5         # source pixel coordinate
    i0 = np.clip(np.floor(s).astype(int), 0, size - 1)
    i1 = np.clip(i0 + 1, 0, size - 1)
    t = np.clip(s - np.floor(s), 0, 1)
    inside = ((s >= -0.5) & (s <= size - 0.5)).astype(np.float32)
    rows = img[i0] * (1 - t)[:, None] + img[i1] * t[:, None]
    out = rows[:, i0] * (1 - t)[None, :] + rows[:, i1] * t[None, :]
    return out * inside[:, None] * inside[None, :]


def soften(a: np.ndarray, sigma: float) -> np.ndarray:
    r = max(1, int(math.ceil(sigma * 3)))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    a = np.apply_along_axis(lambda v: np.convolve(np.pad(v, r, mode="edge"), k, mode="valid"), 0, a)
    return np.apply_along_axis(lambda v: np.convolve(np.pad(v, r, mode="edge"), k, mode="valid"), 1, a)


def save(name: str, rgb: np.ndarray, space: str, path: Path):
    n = rgb.shape[0]
    image = bpy.data.images.new(name, n, n, alpha=False)
    image.colorspace_settings.name = space
    rgba = np.concatenate([rgb, np.ones(rgb.shape[:2] + (1,), np.float32)], -1)
    image.pixels.foreach_set(rgba.astype(np.float32).ravel())
    image.filepath_raw = str(path)
    image.file_format = "PNG"
    image.save()
    image.source, image.filepath = "FILE", str(path)
    image.reload()
    return image


def textures(a, out: Path, span_m: float) -> tuple[dict, dict]:
    """Albedo, metallic, roughness and normal of the badge, ``--texture-size`` px across ``span_m`` metres."""
    n = a.texture_size
    src = bpy.data.images.load(str(a.masks.resolve()))
    src.colorspace_settings.name = "Non-Color"
    w, h = src.size
    if w != h:
        raise SystemExit("the masks must be square")
    px = np.empty(w * h * 4, np.float32)
    src.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)                            # bottom row first, as UV v runs up
    crest = resample(px[..., 0], n, 1 / a.cover)
    disc = np.clip(resample(px[..., 1], n, 1 / a.cover), 0, 1)
    del disc                                            # the whole part is lacquer; the disc is kept for reference
    srgb = lambda c: np.array(c, np.float32) / 255     # noqa: E731  (Blender stores sRGB images as given)
    albedo = srgb(LACQUER) * (1 - crest[..., None]) + srgb(GOLD) * crest[..., None]
    metallic = np.repeat(crest[..., None], 3, -1)
    rough = LACQUER_ROUGHNESS * (1 - crest) + GOLD_ROUGHNESS * crest
    roughness = np.repeat(rough[..., None], 3, -1)
    height = soften(crest, a.soften) * a.relief / (span_m / n)          # in px units
    dv, du = np.gradient(height)                        # rows run up v, columns along u
    normal = np.stack([-du, -dv, np.ones_like(du)], -1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    tex_dir = out / "textures"
    tex_dir.mkdir(parents=True, exist_ok=True)
    maps = {"albedo": (albedo, "sRGB"), "metallic": (metallic, "Non-Color"), "roughness": (roughness, "Non-Color"),
            "normal": (normal * 0.5 + 0.5, "Non-Color")}
    images, info = {}, {}
    for role, (rgb, space) in maps.items():
        path = tex_dir / f"{a.name}-{role}.png"
        images[role] = save(f"{a.name}-{role}", rgb, space, path)
        info[role] = {"file": f"textures/{path.name}", "size": [n, n], "color_space": space}
    return images, info


def material(name: str, images: dict):
    mat = bpy.data.materials.new(f"Asakusa01_meshy_{name}")
    tree = mat.node_tree
    principled = tree.nodes["Principled BSDF"]
    nodes = {}
    for role, image in images.items():
        node = tree.nodes.new("ShaderNodeTexImage")
        node.image = image
        nodes[role] = node
    tree.links.new(nodes["albedo"].outputs["Color"], principled.inputs["Base Color"])
    tree.links.new(nodes["metallic"].outputs["Color"], principled.inputs["Metallic"])
    tree.links.new(nodes["roughness"].outputs["Color"], principled.inputs["Roughness"])
    normal_map = tree.nodes.new("ShaderNodeNormalMap")              # uv_map left empty: the active UV map
    tree.links.new(nodes["normal"].outputs["Color"], normal_map.inputs["Color"])
    tree.links.new(normal_map.outputs["Normal"], principled.inputs["Normal"])
    return mat


def clearance(part, body_blend: Path, centre: Vector, axis: Vector, x: Vector, y: Vector, radius: float):
    """The least gap (metres) between the badge's face and the finished car behind it, over ``GRID`` x ``GRID`` rays
    cast along -axis across the part's square: negative where the car comes in front. Returns (gap, rays on the part)."""
    with bpy.data.libraries.load(str(body_blend), link=False) as (_, dst):
        dst.objects = ["black-car"]
    body = dst.objects[0]
    tree = lambda o: BVHTree.FromPolygons([v.co.copy() for v in o.data.vertices],  # noqa: E731
                                          [p.vertices[:] for p in o.data.polygons])
    car, badge = tree(body), tree(part)
    least, rays = math.inf, 0
    for i in range(GRID):
        for j in range(GRID):
            u, v = (2 * (i + 0.5) / GRID - 1) * radius, (2 * (j + 0.5) / GRID - 1) * radius
            start = centre + x * u + y * v + axis * 0.05
            hit, _, _, to_badge = badge.ray_cast(start, -axis, 0.1)
            if hit is None:
                continue
            rays += 1
            hit, _, _, to_car = car.ray_cast(start, -axis, 0.1)
            least = min(least, (to_car if hit is not None else math.inf) - to_badge)
    bpy.data.objects.remove(body)
    return least, rays


def main() -> None:
    a = args()
    out = a.output_dir.resolve()
    if (out / f"{a.name}.blend").exists():
        raise SystemExit(f"{out} already holds {a.name}.blend; use a new output directory")
    car = json.loads(a.car_meta.read_text(encoding="utf-8"))
    meshes = finish.import_checked(a.input)
    source = finish.join(meshes)
    if source.matrix_world != Matrix.Identity(4):
        raise SystemExit("the source object is transformed; badge.py expects the glTF import's identity")
    finish.weld(source)
    frame = car_frame(source, car)
    centre_src, axis_src = vec(a.center), vec(a.axis).normalized()
    part, near, kept = cut(source, centre_src, axis_src, a.cover * a.diameter / 2, a.depth * a.diameter)
    bpy.data.objects.remove(source, do_unlink=True)
    part.data.transform(frame)
    centre = frame @ centre_src
    axis = (frame.to_3x3() @ axis_src).normalized()
    scale = frame.to_3x3().to_scale()[0]
    diameter = a.diameter * scale
    span = diameter * a.cover
    lift(part, a.offset)
    up = Vector((0, 0, 1))
    y = (up - axis * up.dot(axis)).normalized()
    x = y.cross(axis)
    project_uv(part, centre, x, y, span)
    finish.triangulate(part)
    bpy.ops.object.select_all(action="DESELECT")
    part.select_set(True)
    bpy.context.view_layer.objects.active = part
    bpy.ops.object.shade_smooth()
    images, tex_info = textures(a, out, span)
    part.data.materials.append(material(a.name, images))
    part.name = part.data.name = a.name
    gap, rays = clearance(part, a.body.resolve(), centre, axis, x, y, span / 2) if a.body else (None, 0)
    if gap is not None and gap < CLEARANCE:
        raise SystemExit(f"the car comes within {gap:.5f} m of the badge's face ({rays} rays; at least {CLEARANCE} "
                         f"behind it is needed): raise --offset")
    collection = bpy.data.collections.new(f"Asakusa01Meshy{finish.title(a.name)}Export")
    bpy.context.scene.collection.children.link(collection)
    collection.objects.link(part)
    bpy.context.scene.collection.objects.unlink(part)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    blend = out / f"{a.name}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_mainfile()
    lo, hi = finish.vertex_bounds(part)
    meta = {
        "name": a.name,
        "blend": blend.name,
        "object": part.name,
        "collection": collection.name,
        "materials": [m.name for m in part.data.materials],
        "parent_asset": car["name"],
        "source_glb": {"file": a.input.name, "sha256": hashlib.sha256(a.input.read_bytes()).hexdigest(),
                       "bytes": a.input.stat().st_size},
        "source_faces_on_badge": near,
        "source_faces_kept": kept,
        "triangles": finish.triangles(part),
        "height_m": car["height_m"],
        "yaw_deg": car["yaw_deg"],
        "scale_from_source": round(scale, 6),
        "dimensions_m": [round(float(v), 4) for v in hi - lo],
        "bounds_m": {"min": [round(float(v), 4) for v in lo], "max": [round(float(v), 4) for v in hi]},
        "origin": "the car's (bottom centre of the car)",
        "front": "Blender -Y (glTF +Z)",
        "badge": {"centre_m": [round(v, 4) for v in centre], "axis": [round(v, 4) for v in axis],
                  "crest_diameter_m": round(diameter, 4), "cover": a.cover, "offset_m": a.offset,
                  "clearance_m": None if gap is None else round(gap, 5), "clearance_min_m": CLEARANCE,
                  "clearance_rays": rays, "relief_m": a.relief,
                  "texture_px_per_m": round(a.texture_size / span, 1)},
        "colours": {"lacquer_srgb": LACQUER, "crest_srgb": GOLD, "lacquer_roughness": LACQUER_ROUGHNESS,
                    "crest_roughness": GOLD_ROUGHNESS, "crest_metallic": 1.0},
        "masks": {"file": a.masks.name, "sha256": hashlib.sha256(a.masks.read_bytes()).hexdigest()},
        "textures": tex_info,
        "blender": bpy.app.version_string,
    }
    (out / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"finished {a.name} triangles={meta['triangles']} dims={meta['dimensions_m']} badge={meta['badge']}")


if __name__ == "__main__":
    main()
