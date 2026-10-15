"""Close-ups of finished Meshy models side by side, to compare finishes (#87): one row per model, one column per view.

Run: blender --background --factory-startup --python assets/meshy/tools/closeup.py -- <sheet.png> <view> [<view> ...]
       --models <label>=<model.blend> [<label>=<model.blend> ...]

A view is ``eye_x,eye_y,eye_z:target_x,target_y,target_z[:lens_mm]`` in metres in the model's own frame (origin at the
bottom centre, front -Y, up +Z), or ``auto-front`` / ``auto-quarter`` / ``auto-top``, derived from the model's bounds.
Each model is rendered alone in Cycles (CPU) under the same sun and sky, so the rows differ only by the finish.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

WIDTH, HEIGHT = 720, 405
SAMPLES = 48


def parse(argv: list[str]) -> tuple[Path, list[str], list[tuple[str, Path]]]:
    split = argv.index("--models")
    sheet, views = Path(argv[0]).resolve(), argv[1:split]
    models = [(label, Path(path).resolve()) for label, path in (m.split("=", 1) for m in argv[split + 1:])]
    return sheet, views, models


def load(path: Path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if len(meshes) != 1:
        raise SystemExit(f"{path}: expected one mesh, found {len(meshes)}")
    return meshes[0]


def camera_for(view: str, obj) -> tuple[Vector, Vector, float]:
    lo = Vector([min(c[k] for c in obj.bound_box) for k in range(3)])
    hi = Vector([max(c[k] for c in obj.bound_box) for k in range(3)])
    size = hi - lo
    extent = max(size)
    if view == "auto-front":                 # close to the upper front-left, as a visitor would stand
        target = Vector((lo.x + size.x * 0.3, lo.y + size.y * 0.2, lo.z + size.z * 0.7))
        return target + Vector((0.35, -0.75, 0.25)).normalized() * extent * 0.45, target, 35.0
    if view == "auto-quarter":
        target = (lo + hi) / 2
        return target + Vector((0.6, -0.75, 0.35)).normalized() * extent * 1.5, target, 40.0
    if view == "auto-top":
        target = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, hi.z))
        return target + Vector((0.25, -0.5, 0.8)).normalized() * extent * 0.5, target, 35.0
    parts = view.split(":")
    eye, target = (Vector(tuple(float(v) for v in p.split(","))) for p in parts[:2])
    return eye, target, float(parts[2]) if len(parts) > 2 else 35.0


def stage(scene) -> object:
    for o in list(scene.objects):
        if o.type in {"CAMERA", "LIGHT"}:
            bpy.data.objects.remove(o, do_unlink=True)
    sun = bpy.data.objects.new("CloseupSun", bpy.data.lights.new("CloseupSun", "SUN"))
    sun.data.energy = 3.0
    sun.data.angle = math.radians(3.0)
    sun.rotation_euler = (math.radians(50.0), 0.0, math.radians(-40.0))
    scene.collection.objects.link(sun)
    world = bpy.data.worlds.new("CloseupSky")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.5, 0.56, 0.65, 1.0)
    world.node_tree.nodes["Background"].inputs[1].default_value = 1.0
    cam = bpy.data.objects.new("CloseupCamera", bpy.data.cameras.new("CloseupCamera"))
    cam.data.clip_start = 0.01
    scene.collection.objects.link(cam)
    scene.world, scene.camera = world, cam
    scene.render.engine = "CYCLES"
    scene.cycles.device, scene.cycles.samples = "CPU", SAMPLES
    scene.cycles.use_denoising = False
    scene.render.resolution_x, scene.render.resolution_y = WIDTH, HEIGHT
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "Standard"
    return cam


def render(scene, path: Path) -> np.ndarray:
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path))
    pixels = np.array(image.pixels[:], dtype=np.float32).reshape(HEIGHT, WIDTH, 4)
    bpy.data.images.remove(image)
    path.unlink()
    return pixels


def main() -> None:
    sheet, views, models = parse(sys.argv[sys.argv.index("--") + 1:])
    rows = []
    for label, path in models:
        obj = load(path)
        scene = bpy.context.scene
        cam = stage(scene)
        tiles = []
        for k, view in enumerate(views):
            eye, target, lens = camera_for(view, obj)
            cam.location = eye
            cam.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()
            cam.data.lens = lens
            tiles.append(render(scene, sheet.with_name(f"{sheet.stem}-{label}-{k}.png")))
        rows.append(np.concatenate(tiles, axis=1))
        print(f"row {label}: {path} triangles={len(obj.data.polygons)}")
    image = bpy.data.images.new(sheet.stem, WIDTH * len(views), HEIGHT * len(models))
    image.pixels[:] = np.concatenate(rows[::-1], axis=0).ravel()      # Blender images start at the bottom row
    image.filepath_raw = str(sheet)
    image.file_format = "PNG"
    sheet.parent.mkdir(parents=True, exist_ok=True)
    image.save()
    print(f"sheet {sheet} rows={[label for label, _ in models]} views={views}")


if __name__ == "__main__":
    main()
