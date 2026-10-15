"""Contact sheet of a Meshy model: front, side and three-quarter views side by side (Cycles on the CPU).

Run: resoloop blender run assets/meshy/tools/render_views.py --arg=<model.glb|model.blend> --arg=<sheet.png> --json

The front view looks from Blender -Y, the side view from +X, the three-quarter view from front-left above.
A Meshy GLB faces glTF +Z, which the importer turns into Blender -Y, so the front view shows the model's face.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

VIEWS = (("front", Vector((0.0, -1.0, 0.0))), ("side", Vector((1.0, 0.0, 0.0))),
         ("three-quarter", Vector((-0.7, -0.7, 0.45))))
SIZE = 640


def load(path: Path) -> list:
    if path.suffix == ".blend":
        bpy.ops.wm.open_mainfile(filepath=str(path))
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(path))
    return [o for o in bpy.context.scene.objects if o.type == "MESH"]


def bounds(meshes) -> tuple[Vector, Vector]:
    points = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    lo = Vector((min(p.x for p in points), min(p.y for p in points), min(p.z for p in points)))
    hi = Vector((max(p.x for p in points), max(p.y for p in points), max(p.z for p in points)))
    return lo, hi


def main() -> None:
    source, output = (Path(a).resolve() for a in sys.argv[sys.argv.index("--") + 1:][:2])
    meshes = load(source)
    if not meshes:
        raise SystemExit(f"no mesh in {source}")
    lo, hi = bounds(meshes)
    centre, extent = (lo + hi) / 2, max((hi - lo).length, 1e-3)
    scene = bpy.context.scene
    for o in list(scene.objects):
        if o.type in {"CAMERA", "LIGHT"}:
            bpy.data.objects.remove(o, do_unlink=True)
    sun = bpy.data.objects.new("SheetSun", bpy.data.lights.new("SheetSun", "SUN"))
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(40.0), 0.0, math.radians(-35.0))
    scene.collection.objects.link(sun)
    world = bpy.data.worlds.new("SheetSky")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.6, 0.66, 1.0)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.8
    cam = bpy.data.objects.new("SheetCamera", bpy.data.cameras.new("SheetCamera"))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = extent * 1.05
    cam.data.clip_end = extent * 10
    scene.collection.objects.link(cam)
    scene.world, scene.camera = world, cam
    scene.render.engine = "CYCLES"
    scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising = "CPU", 16, False
    scene.render.resolution_x = scene.render.resolution_y = SIZE
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    tiles = []
    for name, direction in VIEWS:
        d = direction.normalized()
        cam.location = centre + d * extent * 3
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        tile = output.with_name(f"{output.stem}-{name}.png")
        scene.render.filepath = str(tile)
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(str(tile))
        tiles.append(np.array(image.pixels[:], dtype=np.float32).reshape(SIZE, SIZE, 4))
        bpy.data.images.remove(image)
        tile.unlink()
    sheet = bpy.data.images.new(output.stem, SIZE * len(tiles), SIZE)
    sheet.pixels[:] = np.concatenate(tiles, axis=1).ravel()
    sheet.filepath_raw = str(output)
    sheet.file_format = "PNG"
    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save()
    size = hi - lo
    print(f"sheet {output} size_m=({size.x:.3f}, {size.y:.3f}, {size.z:.3f}) meshes={len(meshes)} "
          f"triangles={sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)}")


if __name__ == "__main__":
    main()
