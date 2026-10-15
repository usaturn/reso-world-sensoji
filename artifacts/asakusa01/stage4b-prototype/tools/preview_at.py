"""Scratch-only: render the sector blends from an explicit camera (Cycles CPU)."""
import json, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from modeling.asakusa01.sectors import SECTORS


def main():
    import bpy, mathutils
    args = sys.argv[sys.argv.index("--") + 1:]
    px, py, pz, tx, ty, tz, fov = map(float, args[:7])
    out = args[7]
    samples = int(args[8]) if len(args) > 8 else 12
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for sector in SECTORS:
        with bpy.data.libraries.load(str(ROOT / "artifacts" / "asakusa01" / f"{sector}.blend")) as (src, dst):
            dst.objects = list(src.objects)
        for o in dst.objects:
            bpy.context.scene.collection.objects.link(o)
    for mat in bpy.data.materials:                       # preview only: show the vertex colours too
        if not mat.node_tree or not mat.name.startswith("Asakusa01_wa_") or mat.name == "Asakusa01_wa_paving":
            continue
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        bsdf = nodes.get("Principled BSDF")
        if bsdf is None:
            continue
        attr = nodes.new("ShaderNodeVertexColor"); attr.layer_name = "Col"
        mix = nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
        mix.inputs[0].default_value = 1.0
        src = bsdf.inputs["Base Color"].links[0].from_socket if bsdf.inputs["Base Color"].is_linked else None
        if src is not None:
            links.new(src, mix.inputs[6])
        else:
            mix.inputs[6].default_value = bsdf.inputs["Base Color"].default_value
        links.new(attr.outputs["Color"], mix.inputs[7])
        links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    cam = bpy.data.objects.new("C", bpy.data.cameras.new("C"))
    bpy.context.scene.collection.objects.link(cam)
    cam.location = (px, pz, py)
    cam.rotation_euler = mathutils.Vector((tx - px, tz - pz, ty - py)).to_track_quat("-Z", "Y").to_euler()
    cam.data.sensor_fit = "VERTICAL"; cam.data.angle = math.radians(fov); cam.data.clip_end = 5000.0
    sun = bpy.data.objects.new("S", bpy.data.lights.new("S", "SUN"))
    sun.rotation_euler = (math.radians(50.0), 0.0, math.radians(30.0)); sun.data.energy = 3.0
    bpy.context.scene.collection.objects.link(sun)
    w = bpy.data.worlds.new("W"); w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.45, 0.62, 0.85, 1.0)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
    sc = bpy.context.scene; sc.world, sc.camera = w, cam
    sc.render.engine = "CYCLES"; sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = "CPU", samples, False
    sc.render.resolution_x, sc.render.resolution_y = 960, 540
    sc.render.filepath = str(Path(out).resolve()); Path(out).resolve().parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.render.render(write_still=True)


main()
