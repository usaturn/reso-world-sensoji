"""Composition preview for self-review (not a live check).

Appends the sector .blend files and renders one camera bookmark of the world manifest with Cycles on
the CPU (Eevee needs EGL, which the container does not have).

Run: resoloop blender run modeling/asakusa01/preview.py --arg=v2 --arg=artifacts/asakusa01/preview/v2.png --json
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from modeling.asakusa01.sectors import SECTORS  # noqa: E402


def main() -> None:
    import bpy
    import mathutils

    camera_name, output = sys.argv[sys.argv.index("--") + 1:][:2]
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for sector in SECTORS:
        with bpy.data.libraries.load(str(PROJECT_ROOT / "artifacts" / "asakusa01" / f"{sector}.blend")) as (src, dst):
            dst.objects = list(src.objects)
        for o in dst.objects:
            bpy.context.scene.collection.objects.link(o)
    manifest = json.loads((PROJECT_ROOT / "content" / "asakusa01" / "asakusa01.json").read_text(encoding="utf-8"))
    cam_def = manifest["cameras"][camera_name]
    p, t = cam_def["position"], cam_def["target"]
    cam = bpy.data.objects.new("PreviewCamera", bpy.data.cameras.new("PreviewCamera"))
    bpy.context.scene.collection.objects.link(cam)
    cam.location = (p[0], p[2], p[1])
    cam.rotation_euler = mathutils.Vector((t[0] - p[0], t[2] - p[2], t[1] - p[1])).to_track_quat("-Z", "Y").to_euler()
    cam.data.sensor_fit = "VERTICAL"
    cam.data.angle = math.radians(cam_def["fieldOfView"])
    cam.data.clip_end = 5000.0
    sun = bpy.data.objects.new("PreviewSun", bpy.data.lights.new("PreviewSun", "SUN"))
    sun.rotation_euler = (math.radians(50.0), 0.0, math.radians(30.0))
    bpy.context.scene.collection.objects.link(sun)
    world = bpy.data.worlds.new("PreviewSky")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.45, 0.62, 0.85, 1.0)
    scene = bpy.context.scene
    scene.world, scene.camera = world, cam
    scene.render.engine = "CYCLES"
    scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising = "CPU", 12, False
    scene.render.resolution_x, scene.render.resolution_y = 960, 540
    scene.render.filepath = str(Path(output).resolve())
    Path(output).resolve().parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
