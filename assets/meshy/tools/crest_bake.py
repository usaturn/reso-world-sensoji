"""#94: project a crest's masks (``crest.py``: R = the crest, G = the disc it fills) onto a Meshy GLB's badge and bake
them into the GLB's own UV space, as an image the size of its base colour, for ``source_edit.py`` to paint with.

The masks' square is laid on the plane through ``--center`` facing ``--axis`` (the badge's front), ``--diameter``
wide, its up the world's up; every face that faces the projector (by more than 0.2) and lies within ``--depth`` x the
diameter of that plane takes it (Cycles Emission bake, 4 px margin). The run prints how many texels the disc covers and
how many faces carry the disc in their UVs although they lie farther than the diameter from the badge: a UV shared
with another part would put the crest there too, so it must be 0.

``--center``, ``--axis`` and ``--diameter`` are in the GLB's own frame after Blender's glTF import (Z up). For the black
car they were measured with a grid of rays cast at the front of the grille (the badge's dome).

Run (project directory):
  resoloop blender run assets/meshy/tools/crest_bake.py --arg=--input --arg=<model.glb> --arg=--masks --arg=<masks.png>
    --arg=--center --arg=x,y,z --arg=--axis --arg=-1,0,0 --arg=--diameter --arg=0.05 --arg=--output --arg=<crest-uv.png>
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

FACING = 0.2


def args():
    p = argparse.ArgumentParser()
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--masks", type=Path, required=True)
    p.add_argument("--center", required=True)
    p.add_argument("--axis", required=True)
    p.add_argument("--diameter", type=float, required=True)
    p.add_argument("--depth", type=float, default=0.3)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--output", type=Path, required=True)
    return p.parse_args(sys.argv[sys.argv.index("--") + 1:])


def vec(text: str) -> Vector:
    return Vector(tuple(float(v) for v in text.split(",")))


def projector(centre: Vector, axis: Vector, diameter: float):
    """An empty whose local X/Y span the masks' square (X to the right seen from the front, Y up), Z along ``axis``."""
    up = Vector((0, 0, 1))
    y = (up - axis * up.dot(axis)).normalized()
    x = y.cross(axis)
    empty = bpy.data.objects.new("projector", None)
    bpy.context.scene.collection.objects.link(empty)
    empty.matrix_world = Matrix.LocRotScale(centre, Matrix((x, y, axis)).transposed().to_quaternion(),
                                            Vector((diameter,) * 3))
    return empty


def bake_material(masks: Path, empty, axis: Vector, depth: float, target):
    """Emission = the masks where the face faces the projector and lies near its plane, else black."""
    mat = bpy.data.materials.new("crest-bake")
    tree = mat.node_tree
    tree.nodes.clear()
    n, link = tree.nodes.new, tree.links.new
    out, emit = n("ShaderNodeOutputMaterial"), n("ShaderNodeEmission")
    link(emit.outputs[0], out.inputs["Surface"])
    coord = n("ShaderNodeTexCoord")
    coord.object = empty
    shift = n("ShaderNodeMapping")
    shift.inputs["Location"].default_value = (0.5, 0.5, 0.0)
    link(coord.outputs["Object"], shift.inputs["Vector"])
    tex = n("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(masks.resolve()))
    tex.image.colorspace_settings.name = "Non-Color"
    tex.extension, tex.interpolation = "CLIP", "Cubic"
    link(shift.outputs["Vector"], tex.inputs["Vector"])
    geo, dot = n("ShaderNodeNewGeometry"), n("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = tuple(axis)
    link(geo.outputs["Normal"], dot.inputs[0])
    facing = n("ShaderNodeMath")
    facing.operation = "GREATER_THAN"
    facing.inputs[1].default_value = FACING
    link(dot.outputs["Value"], facing.inputs[0])
    sep, absz, near, keep = (n(t) for t in ("ShaderNodeSeparateXYZ", "ShaderNodeMath", "ShaderNodeMath",
                                             "ShaderNodeMath"))
    link(coord.outputs["Object"], sep.inputs[0])
    absz.operation = "ABSOLUTE"
    link(sep.outputs["Z"], absz.inputs[0])
    near.operation = "LESS_THAN"
    near.inputs[1].default_value = depth
    link(absz.outputs[0], near.inputs[0])
    keep.operation = "MULTIPLY"
    link(facing.outputs[0], keep.inputs[0])
    link(near.outputs[0], keep.inputs[1])
    scale = n("ShaderNodeVectorMath")
    scale.operation = "SCALE"
    link(tex.outputs["Color"], scale.inputs[0])
    link(keep.outputs[0], scale.inputs["Scale"])
    link(scale.outputs[0], emit.inputs["Color"])
    sink = n("ShaderNodeTexImage")
    sink.image = target
    tree.nodes.active = sink
    return mat


def main() -> None:
    a = args()
    if a.output.exists():
        raise SystemExit(f"{a.output} exists; use a new name")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(a.input.resolve()))
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if len(meshes) != 1 or meshes[0].matrix_world != Matrix.Identity(4):
        raise SystemExit("expected one untransformed mesh")
    obj = meshes[0]
    base = next(nd.image for nd in obj.active_material.node_tree.nodes
                if nd.type == "TEX_IMAGE" and nd.image.colorspace_settings.name == "sRGB")
    w, h = base.size
    centre, axis = vec(a.center), vec(a.axis).normalized()
    target = bpy.data.images.new("crest-uv", w, h, alpha=False)
    target.colorspace_settings.name = "Non-Color"
    obj.data.materials.clear()
    obj.data.materials.append(bake_material(a.masks, projector(centre, axis, a.diameter), axis, a.depth, target))
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device, scene.cycles.samples = "CPU", a.samples
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.bake(type="EMIT", use_clear=True, margin=4)
    target.filepath_raw = str(a.output.resolve())
    target.file_format = "PNG"
    target.save()

    px = np.empty(w * h * 4, np.float32)
    target.pixels.foreach_get(px)
    disc = px.reshape(h, w, 4)[..., 1] > 0.02               # rows bottom first, as UV v runs up
    uv = obj.data.uv_layers.active.data
    far = 0
    for poly in obj.data.polygons:
        c = sum((uv[i].uv for i in poly.loop_indices), Vector((0, 0))) / poly.loop_total
        cx, cy = min(max(int(c.x * w), 0), w - 1), min(max(int(c.y * h), 0), h - 1)
        if disc[cy, cx] and (poly.center - centre).length > a.diameter:
            far += 1
    print(f"disc texels {int(disc.sum())} of {w}x{h}")
    print(f"faces carrying the disc far from the badge: {far}")
    if far:
        raise SystemExit("the badge shares its UVs with another part")


if __name__ == "__main__":
    main()
