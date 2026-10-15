"""bpy-side helpers (only imported inside Blender).

UVs: a part's explicit UVs (roof slopes) win; a textured material otherwise projects each face anchored on
the world origin (``projection``); flat materials keep the metric face-local islands of stage 1. Every UV
is divided by the material's texture tile so one tile of the texture covers ``tile`` metres. Explicit and
projected UVs take the same orientation: seen from outside, U runs to the right and V up the face (the frame
``tangent, normal x tangent`` of the outward Blender normal), so no texture is mirrored.

Vertex colours (stage 2b) are a ``FLOAT_COLOR`` / ``POINT`` attribute named ``Col`` (slum02 measured that
the exporter copies them verbatim, Linear and unclamped); the AO bake writes a second attribute that is
multiplied in and removed (``combine_ao``).
"""
from __future__ import annotations

import math
import time
from typing import Any

from modeling.asakusa01.geometry import MergedMesh, Vec3
from modeling.asakusa01.materials import MATERIALS
from modeling.asakusa01.uv import metric_face_uvs, world_face_uvs, world_planar_uvs

UV_PER_METER = 0.5
COLOR_TYPE = "FLOAT_COLOR"
COLOR_DOMAIN = "POINT"


def resonite_to_blender(p) -> Vec3:
    return (p[0], p[2], p[1])


def facing_to_blender_z(facing: float) -> float:
    """Blender Z rotation (radians) that turns a model whose front is Blender -Y (Resonite -Z, bearing 180) to the
    bearing ``facing`` (clockwise from north): the XZY swap mirrors the sense of the turn (stage 5, Meshy props)."""
    return -math.radians(facing - 180.0)


def face_uvs(points, normal, spec, explicit) -> list[tuple[float, float]]:
    """UVs of one Blender face (``points`` and ``normal`` in Blender coordinates, world-anchored)."""
    if spec.surface is None and spec.image is None:
        return metric_face_uvs(points, tuple(-c for c in normal), uv_per_meter=UV_PER_METER)
    scale = 1.0 / spec.tile
    if explicit is not None and abs(uv_area(explicit)) > 1e-9:     # a sheet's rim has no UV area: project it
        return [(u * scale, v * scale) for u, v in explicit]
    if spec.projection == "ground" and normal[2] > 0.9:
        return world_planar_uvs([(p[0], p[1]) for p in points], uv_per_meter=scale)
    return world_face_uvs(points, normal, uv_per_meter=scale)


def uv_area(uvs) -> float:
    """Signed area of a UV polygon (positive when counter-clockwise)."""
    return 0.5 * sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(uvs, [*uvs[1:], uvs[0]]))


def create_object(bpy, merged: MergedMesh, origin, material_lookup):
    me = bpy.data.meshes.new(f"Asakusa01_{merged.name}_Mesh")
    # Generators author outward/CCW faces in Resonite XYZ. The XZY swap mirrors them, so every face
    # is reversed to keep the normals outward in Blender (same convention as slum02).
    me.from_pydata([resonite_to_blender(v) for v in merged.vertices], [], [list(reversed(f)) for f in merged.faces])
    me.update()
    for name in merged.materials:
        me.materials.append(material_lookup[name])
    for poly, mat in zip(me.polygons, merged.face_materials):
        poly.material_index = mat
    uv_layer = me.uv_layers.new(name="UV0")
    offset = resonite_to_blender(origin)
    for poly in me.polygons:
        ids = list(poly.loop_indices)
        vids = [me.loops[i].vertex_index for i in ids]
        pts = [tuple(me.vertices[v].co[k] + offset[k] for k in range(3)) for v in vids]
        explicit = [merged.uvs[v] for v in vids] if merged.uvs else None
        if explicit is not None and any(uv is None for uv in explicit):
            explicit = None
        spec = MATERIALS[merged.materials[poly.material_index]]
        for i, uv in zip(ids, face_uvs(pts, tuple(poly.normal), spec, explicit)):
            uv_layer.data[i].uv = uv
    obj = bpy.data.objects.new(merged.name, me)
    obj.location = resonite_to_blender(origin)
    return obj


def _set_render_color(me, attr) -> None:
    me.color_attributes.active_color = attr
    me.color_attributes.render_color_index = [a.name for a in me.color_attributes].index(attr.name)


def write_colors(obj, colors, name: str = "Col") -> None:
    me = obj.data
    attr = me.color_attributes.get(name) or me.color_attributes.new(name=name, type=COLOR_TYPE, domain=COLOR_DOMAIN)
    attr.data.foreach_set("color", [c for rgba in colors for c in rgba])
    _set_render_color(me, attr)


AO_DISTANCE = 1.2     # metres: contact shadows in corners and under fittings, not whole eaves gone black


def bake_ao(bpy, objects, samples: int = 16) -> dict[str, Any]:
    """Bake ambient occlusion into an ``AO`` vertex-colour attribute of every object (Cycles on the CPU)."""
    scene = bpy.context.scene
    start = time.time()
    try:
        if scene.world is None:
            scene.world = bpy.data.worlds.new("Asakusa01_AO")
        scene.world.light_settings.distance = AO_DISTANCE
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = samples
        scene.render.bake.target = "VERTEX_COLORS"
        view_layer = bpy.context.view_layer
        view_layer.update()
        for obj in objects:
            me = obj.data
            ao = me.color_attributes.get("AO") or me.color_attributes.new(name="AO", type=COLOR_TYPE,
                                                                           domain=COLOR_DOMAIN)
            me.color_attributes.active_color = ao
            for o in view_layer.objects:
                if o is not None:
                    o.select_set(False)
            obj.select_set(True)
            view_layer.objects.active = obj
            bpy.ops.object.bake(type="AO")
        return {"baked": len(objects), "seconds": round(time.time() - start, 1), "samples": samples}
    except Exception as exc:  # AO is an enhancement: keep the wear colours, record the failure
        for obj in objects:
            ao = obj.data.color_attributes.get("AO")
            if ao is not None:
                obj.data.color_attributes.remove(ao)
            col = obj.data.color_attributes.get("Col")
            if col is not None:
                _set_render_color(obj.data, col)
        return {"baked": 0, "error": f"{type(exc).__name__}: {exc}", "seconds": round(time.time() - start, 1)}


def combine_ao(obj, strength: float = 0.7) -> None:
    """Multiply the baked AO into ``Col`` and drop the AO attribute."""
    me = obj.data
    col, ao = me.color_attributes.get("Col"), me.color_attributes.get("AO")
    if col is None or ao is None:
        return
    n = len(col.data)
    cv, av = [0.0] * (4 * n), [0.0] * (4 * n)
    col.data.foreach_get("color", cv)
    ao.data.foreach_get("color", av)
    for i in range(n):
        f = 1 - strength + strength * av[4 * i]
        for k in range(3):
            cv[4 * i + k] *= f
    col.data.foreach_set("color", cv)
    me.color_attributes.remove(ao)
    _set_render_color(me, me.color_attributes.get("Col"))
