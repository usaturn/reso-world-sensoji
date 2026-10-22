"""Procedural hero plants of asakusa01's Mayoigamori, rendered as transparent cards (Spec 12.4; r11).

Run: blender -b --factory-startup --python forest_cards.py -- asset=tree|pitcher|flytrap|treeline out=DIR
     [samples=64] [seed=7]
tree, pitcher and flytrap render into a fixed 1024 x 1536 frame; treeline (a row of eight twisted trees with
leaf masses between them, the far forest bands of layers 3 and 4) renders into 4096 x 1024.

The camera looks the way a visitor on the levee does: horizontally, from EYE metres up, VIEW_DISTANCE metres
in front (-Y) of the plant, with the sun straight behind it SUN_ELEVATION degrees up (the world's Light points
south and 15 degrees down). The card is the camera frame on the plane y = 0; its size and centre are written
next to the image, so a vertical card of that size at the plant's place shows the same view.
"""
import json
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

VIEW_DISTANCE, EYE = 160.0, 3.0
SUN_ELEVATION = 15.0
MARGIN = 0.04
FRAMES = {"tree": (1024, 1536), "pitcher": (1024, 1536), "flytrap": (1024, 1536), "treeline": (4096, 1024)}


def parse() -> dict[str, str]:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return dict(a.split("=", 1) for a in argv)


ARGS = parse()
rng = random.Random(int(ARGS.get("seed", "7")))


# --------------------------------------------------------------------------- materials

def material(name: str):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except (AttributeError, TypeError):
        pass
    nt = m.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None) or nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m, nt, bsdf


def set_in(bsdf, name: str, value) -> None:
    if name in bsdf.inputs:
        bsdf.inputs[name].default_value = value


def ramp(nt, fac, stops):
    r = nt.nodes.new("ShaderNodeValToRGB")
    el = r.color_ramp.elements
    el[0].position, el[0].color = stops[0][0], (*stops[0][1], 1.0)
    el[1].position, el[1].color = stops[-1][0], (*stops[-1][1], 1.0)
    for p, c in stops[1:-1]:
        e = el.new(p)
        e.color = (*c, 1.0)
    nt.links.new(fac, r.inputs["Fac"])
    return r.outputs["Color"]


def mix(nt, fac, a, b):
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    if isinstance(fac, float):
        m.inputs[0].default_value = fac
    else:
        nt.links.new(fac, m.inputs[0])
    for sock, val in ((m.inputs[6], a), (m.inputs[7], b)):
        if isinstance(val, tuple):
            sock.default_value = (*val, 1.0)
        else:
            nt.links.new(val, sock)
    return m.outputs[2]


def noise_tex(nt, vec, scale: float, detail: float = 6.0, rough: float = 0.55):
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = rough
    if vec is not None:
        nt.links.new(vec, n.inputs["Vector"])
    return n


def voronoi(nt, vec, scale: float):
    v = nt.nodes.new("ShaderNodeTexVoronoi")
    v.inputs["Scale"].default_value = scale
    if vec is not None:
        nt.links.new(vec, v.inputs["Vector"])
    return v


def maprange(nt, value, lo: float, hi: float):
    m = nt.nodes.new("ShaderNodeMapRange")
    m.inputs["From Min"].default_value, m.inputs["From Max"].default_value = lo, hi
    nt.links.new(value, m.inputs["Value"])
    return m.outputs["Result"]


def math_node(nt, op: str, a, b):
    m = nt.nodes.new("ShaderNodeMath")
    m.operation = op
    for sock, val in ((m.inputs[0], a), (m.inputs[1], b)):
        if isinstance(val, float):
            sock.default_value = val
        else:
            nt.links.new(val, sock)
    return m.outputs["Value"]


def bump(nt, bsdf, height, strength: float, distance: float) -> None:
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = strength
    b.inputs["Distance"].default_value = distance
    nt.links.new(height, b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])


def bark_material():
    m, nt, bsdf = material("bark")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 1.0, 0.3)          # furrows run along the trunk
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    base = noise_tex(nt, tc.outputs["Object"], 0.35, 8.0)
    col = ramp(nt, base.outputs["Fac"], [(0.3, (0.05, 0.04, 0.035)), (0.55, (0.13, 0.10, 0.08)),
                                         (0.75, (0.24, 0.20, 0.16))])
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Normal"], sep.inputs["Vector"])
    mossn = noise_tex(nt, tc.outputs["Object"], 0.25, 4.0)
    moss_fac = math_node(nt, "MULTIPLY", maprange(nt, sep.outputs["Z"], 0.05, 0.6),
                         maprange(nt, mossn.outputs["Fac"], 0.42, 0.62))
    moss = ramp(nt, mossn.outputs["Fac"], [(0.3, (0.07, 0.15, 0.03)), (0.7, (0.19, 0.31, 0.06))])
    nt.links.new(mix(nt, moss_fac, col, moss), bsdf.inputs["Base Color"])
    set_in(bsdf, "Roughness", 0.85)
    furrow = voronoi(nt, mp.outputs["Vector"], 1.6)
    fine = noise_tex(nt, tc.outputs["Object"], 3.0, 6.0)
    bump(nt, bsdf, math_node(nt, "ADD", furrow.outputs["Distance"], fine.outputs["Fac"]), 0.7, 0.4)
    return m


def leaf_material(name="leaves", dark=(0.022, 0.085, 0.018), mid=(0.065, 0.21, 0.032), light=(0.16, 0.35, 0.055)):
    m, nt, bsdf = material(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    big = noise_tex(nt, tc.outputs["Object"], 0.12, 4.0)
    col = ramp(nt, big.outputs["Fac"], [(0.35, dark), (0.5, mid), (0.68, light)])
    cells = voronoi(nt, tc.outputs["Object"], 2.5)
    bw = nt.nodes.new("ShaderNodeRGBToBW")
    nt.links.new(cells.outputs["Color"], bw.inputs["Color"])
    cellc = ramp(nt, bw.outputs["Val"], [(0.0, dark), (1.0, light)])
    nt.links.new(mix(nt, 0.35, col, cellc), bsdf.inputs["Base Color"])
    set_in(bsdf, "Roughness", 0.6)
    leafy = voronoi(nt, tc.outputs["Object"], 9.0)
    bump(nt, bsdf, leafy.outputs["Distance"], 0.9, 0.25)
    return m


def plain_material(name, color, rough=0.6, coat=0.0):
    m, nt, bsdf = material(name)
    set_in(bsdf, "Base Color", (*color, 1.0))
    set_in(bsdf, "Roughness", rough)
    set_in(bsdf, "Coat Weight", coat)
    return m


def pitcher_material():
    """Lime-yellow below, blood red towards the mouth, mottled with maroon spots; waxy."""
    m, nt, bsdf = material("pitcher")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    grad = ramp(nt, sep.outputs["Z"], [(0.05, (0.26, 0.33, 0.05)), (0.4, (0.30, 0.13, 0.035)),
                                       (0.75, (0.28, 0.025, 0.03))])
    spots = voronoi(nt, tc.outputs["Object"], 1.4)
    wobble = noise_tex(nt, tc.outputs["Object"], 2.0, 3.0)
    spot_fac = maprange(nt, math_node(nt, "ADD", spots.outputs["Distance"],
                                      math_node(nt, "MULTIPLY", wobble.outputs["Fac"], 0.25)), 0.32, 0.22)
    col = mix(nt, spot_fac, grad, (0.10, 0.008, 0.016))
    nt.links.new(col, bsdf.inputs["Base Color"])
    set_in(bsdf, "Roughness", 0.35)
    set_in(bsdf, "Coat Weight", 0.25)
    bump(nt, bsdf, wobble.outputs["Fac"], 0.25, 0.3)
    return m


def veined_material(name, base, vein, scale=4.0, rough=0.4):
    m, nt, bsdf = material(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    w = nt.nodes.new("ShaderNodeTexWave")
    w.wave_type = "BANDS"
    w.inputs["Scale"].default_value = scale
    w.inputs["Distortion"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], w.inputs["Vector"])
    nt.links.new(mix(nt, maprange(nt, w.outputs["Fac"], 0.75, 0.95), base, vein), bsdf.inputs["Base Color"])
    set_in(bsdf, "Roughness", rough)
    set_in(bsdf, "Coat Weight", 0.25)
    bump(nt, bsdf, w.outputs["Fac"], 0.3, 0.2)
    return m


# --------------------------------------------------------------------------- geometry helpers

def link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


def tubes(name: str, paths, mat, bevel_res: int = 4):
    """One curve object with a round tube per (points, radii) path."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = 1.0
    cu.bevel_resolution = bevel_res
    cu.use_fill_caps = True
    for pts, radii in paths:
        sp = cu.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        sp.use_smooth = True
        for p, c, r in zip(sp.points, pts, radii):
            p.co = (c[0], c[1], c[2], 1.0)
            p.radius = r
    ob = bpy.data.objects.new(name, cu)
    ob.data.materials.append(mat)
    return link(ob)


def mesh_object(name: str, bm, mats, smooth: bool = True):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    for m in mats:
        me.materials.append(m)
    return link(bpy.data.objects.new(name, me))


def fbm(p: Vector, octaves: int = 3) -> float:
    return sum(noise.noise(p * (2.0 ** i)) / (2.0 ** i) for i in range(octaves))


def blob(bm, center: Vector, radius: float, squash: float, seed: float, subdiv: int = 3, rough: float = 0.28):
    """A lumpy, flattened sphere (a clump of leaves seen from afar)."""
    ret = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    off = Vector((seed * 13.1, seed * 7.7, seed * 3.3))
    for v in ret["verts"]:
        d = v.co.normalized()
        rr = radius * (1.0 + rough * fbm(d * 1.6 + off))
        v.co = Vector((center.x + d.x * rr, center.y + d.y * rr, center.z + d.z * rr * squash))
    return ret["verts"]


def blade(bm, base: Vector, yaw: float, length: float, width: float, rise: float, droop: float, m: int = 16):
    """A long tapering leaf: the spine rises and droops, the blade is cupped (V cross-section)."""
    rot = Matrix.Rotation(yaw, 3, "Z")
    rows = []
    for i in range(m + 1):
        s = i / m
        w = width * math.sin(math.pi * min(s, 0.985)) ** 0.6 * (1.0 - 0.3 * s)
        z = rise * math.sin(math.pi * s * 0.75) - droop * s * s
        spine = Vector((length * s, 0.0, z))
        row = [spine + Vector((0.0, w, 0.18 * w)), spine, spine + Vector((0.0, -w, 0.18 * w))]
        rows.append([bm.verts.new(base + rot @ p) for p in row])
    for i in range(m):
        a, b = rows[i], rows[i + 1]
        bm.faces.new((a[0], a[1], b[1], b[0]))
        bm.faces.new((a[1], a[2], b[2], b[1]))


def cone(bm, tip_base: Vector, direction: Vector, length: float, radius: float, segments: int = 6):
    d = direction.normalized()
    rot = Vector((0.0, 0.0, 1.0)).rotation_difference(d).to_matrix().to_4x4()
    mat = Matrix.Translation(tip_base + d * (length / 2)) @ rot
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=radius, radius2=0.0, depth=length,
                          matrix=mat)


def sweep_ring(bm, path, radii, sides: int = 10):
    """A closed tube along a closed loop of points (the ribbed lip of a pitcher)."""
    n = len(path)
    centre = sum(path, Vector()) / n
    rings = []
    for i, p in enumerate(path):
        t = (path[(i + 1) % n] - path[i - 1]).normalized()
        nrm = (p - centre)
        nrm = (nrm - t * nrm.dot(t)).normalized()
        b = t.cross(nrm)
        rings.append([bm.verts.new(p + (nrm * math.cos(2 * math.pi * k / sides) +
                                        b * math.sin(2 * math.pi * k / sides)) * radii[i]) for k in range(sides)])
    for i in range(n):
        a, c = rings[i], rings[(i + 1) % n]
        for k in range(sides):
            bm.faces.new((a[k], c[k], c[(k + 1) % sides], a[(k + 1) % sides]))


# --------------------------------------------------------------------------- the twisted giant tree

def build_tree() -> None:
    bark, leaves = bark_material(), leaf_material()
    vine_mat = plain_material("vine", (0.06, 0.08, 0.03), 0.7)

    def c(t: float) -> Vector:       # trunk centre line: leans out east, then bows back like a drawn bow
        return Vector((6.5 * math.sin(math.pi * t * 0.85) - 3.0 * t, 1.2 * math.sin(2.1 * t + 0.4),
                       27.0 * t + 1.5 * math.sin(math.pi * t)))

    def spread(t: float) -> float:
        return (1.8 * (1 - 0.55 * t) + 1.8 * (1 - t) ** 5) * (1.0 + 0.18 * math.sin(9.0 * t + 1.3))

    def strand_r(t: float) -> float:
        return 0.95 * (1 - 0.5 * t) + 1.0 * (1 - t) ** 6

    n_strands, twist = 5, 1.3
    strands = []
    for k in range(n_strands):           # rope-like trunk: strands winding round each other
        pts, rad = [], []
        for i in range(81):
            t = i / 80
            a = 2 * math.pi * k / n_strands + 2 * math.pi * twist * t
            pts.append(c(t) + Vector((math.cos(a), math.sin(a), 0.0)) * spread(t))
            rad.append(strand_r(t))
        strands.append((pts, rad))
    tubes("trunk", strands, bark, bevel_res=5)

    roots = []
    base = c(0.0)
    for k in range(9):                   # buttress roots arching out and down into the bank
        th = 2 * math.pi * k / 9 + rng.uniform(-0.25, 0.25)
        length = rng.uniform(6.0, 11.0)
        arch = rng.uniform(0.6, 1.6)
        pts, rad = [], []
        for i in range(31):
            s = i / 30
            rr = 1.4 + length * s
            z = 3.4 * (1 - s) ** 1.6 + arch * math.sin(math.pi * s) - 0.3
            pts.append(base + Vector((math.cos(th) * rr, math.sin(th) * rr, z)))
            rad.append(1.05 * (1 - s) ** 0.8 + 0.12)
        roots.append((pts, rad))
    tubes("roots", roots, bark)

    branches, tips = [], []
    for k in range(9):                   # the crown: limbs rising then drooping, wider across than in depth
        phi = 2 * math.pi * k / 9 + rng.uniform(-0.3, 0.3)
        d = Vector((math.cos(phi), 0.65 * math.sin(phi), 0.0))
        length = rng.uniform(8.0, 15.0)
        start = c(rng.uniform(0.62, 1.0) if k % 3 == 0 else rng.uniform(0.84, 1.0))
        pts, rad = [], []
        for i in range(31):
            s = i / 30
            pts.append(start + d * length * s + Vector((0.0, 0.0, 6.5 * s - 3.3 * s * s + 0.6 * math.sin(7 * s + k))))
            rad.append(0.95 * (1 - 0.8 * s) + 0.12)
        branches.append((pts, rad))
        tips.append(pts[-1])
        for side in (-1, 1):             # two smaller limbs off each one
            p0 = pts[rng.randint(12, 20)]
            d2 = Matrix.Rotation(side * rng.uniform(0.5, 0.9), 3, "Z") @ d
            l2 = rng.uniform(4.0, 7.0)
            sub = [p0 + d2 * l2 * (i / 15) + Vector((0.0, 0.0, 2.5 * (i / 15) - 1.0 * (i / 15) ** 2)) for i in range(16)]
            branches.append((sub, [0.45 * (1 - 0.75 * i / 15) + 0.08 for i in range(16)]))
            tips.append(sub[-1])
    tubes("limbs", branches, bark)

    knot = bmesh.new()
    blob(knot, c(1.0), 1.9, 1.0, 3.0, subdiv=3, rough=0.35)
    mesh_object("crown-knot", knot, [bark])

    canopy = bmesh.new()
    clumps = []
    for j, tip in enumerate(tips):       # separate flat leaf clumps at each limb's end: a tiered, gappy crown
        for _ in range(rng.randint(3, 5)):
            ctr = tip + Vector((rng.uniform(-4.5, 4.5), rng.uniform(-2.0, 2.0), rng.uniform(-1.5, 2.2)))
            clumps.append((ctr, rng.uniform(2.0, 3.8)))
    for (pts, _rad) in branches[:: 2]:   # leafy tufts along the limbs
        for idx in (10, 18):
            clumps.append((pts[min(idx, len(pts) - 1)] + Vector((0.0, 0.0, 0.7)), rng.uniform(0.9, 1.6)))
    surface = []
    for i, (ctr, r) in enumerate(clumps):
        surface += [v.co.copy() for v in blob(canopy, ctr, r, 0.48, i * 0.37 + 1.0, rough=0.34)]
    mesh_object("canopy", canopy, [leaves])

    tufts = bmesh.new()                  # small clusters on the crown's surface break up its outline
    for i, p in enumerate(rng.sample(surface, min(len(surface), 2600))):
        blob(tufts, p + Vector((rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4), rng.uniform(-0.6, 0.5))),
             rng.uniform(0.4, 0.95), 0.75, i * 0.11, subdiv=2, rough=0.35)
    mesh_object("leaf-tufts", tufts, [leaves])

    vines = []
    for j in range(13):                  # lianas hanging from the limbs
        pts = rng.choice(branches)[0]
        p0 = pts[rng.randint(len(pts) // 3, len(pts) - 2)]
        length = rng.uniform(5.0, 18.0)
        ph = rng.uniform(0, 6.28)
        thick = rng.uniform(0.06, 0.16)
        path = [p0 + Vector((0.7 * math.sin(u * 4 + ph) * u, 0.4 * math.cos(u * 3 + ph), -length * u))
                for u in (i / 24 for i in range(25))]
        vines.append((path, [thick * (1 - 0.4 * i / 24) for i in range(25)]))
    for j in range(5):                   # loops sagging between two limbs
        a, b = rng.sample(branches[::3], 2)          # main limbs (each is followed by its two smaller ones)
        pa, pb = a[0][rng.randint(14, 28)], b[0][rng.randint(14, 28)]
        sag = rng.uniform(4.0, 9.0)
        path = [pa.lerp(pb, u) - Vector((0.0, 0.0, sag * 4 * u * (1 - u))) for u in (i / 30 for i in range(31))]
        vines.append((path, [0.1] * 31))
    path, rad = [], []                   # one thick creeper wound round the trunk
    for i in range(161):
        t = 0.02 + 0.85 * i / 160
        b = 2 * math.pi * 2.6 * t + 0.6 * math.sin(11 * t)
        path.append(c(t) + Vector((math.cos(b), math.sin(b), 0.0)) * (spread(t) + 0.8 * strand_r(t)))
        rad.append(0.28 * (1 - 0.5 * t))
    vines.append((path, rad))
    tubes("vines", vines, vine_mat, bevel_res=2)


# --------------------------------------------------------------------------- the far forest band

def build_treeline() -> None:
    """Eight twisted trees (seeds 1-8) in one row, about 18 m apart (+-4 m), 0.7-1.2 times as big, with leaf
    masses filling the gaps; the ``seed`` argument only varies the row and the fill."""
    global rng
    row = random.Random(int(ARGS.get("seed", "7")))
    leaves = leaf_material()
    x = 0.0
    for k in range(8):
        before = set(bpy.context.scene.objects)
        rng = random.Random(k + 1)
        build_tree()
        scale = row.uniform(0.7, 1.2)
        place = Matrix.Translation(Vector((x, row.uniform(-3.0, 3.0), 0.0))) @ Matrix.Scale(scale, 4)
        for ob in set(bpy.context.scene.objects) - before:
            ob.matrix_world = place @ ob.matrix_world
        x += 18.0 + row.uniform(-4.0, 4.0)
    fill = bmesh.new()
    for i in range(70):                  # masses of foliage between the crowns, low ones hide the gaps
        cx = row.uniform(-10.0, x + 10.0)
        cz = row.uniform(6.0, 30.0)
        blob(fill, Vector((cx, row.uniform(-4.0, 4.0), cz)), row.uniform(3.5, 7.5), 0.55, i * 0.29 + 2.0, rough=0.36)
    mesh_object("treeline-fill", fill, [leaves])


# --------------------------------------------------------------------------- the giant pitcher plants

PITCHER_PROFILE = ((0.09, 0.0), (0.16, 0.04), (0.20, 0.12), (0.205, 0.22), (0.18, 0.33), (0.135, 0.46),
                   (0.11, 0.58), (0.105, 0.68), (0.115, 0.78), (0.14, 0.87), (0.16, 0.94), (0.165, 0.975))


def pitcher(H: float, origin: Vector, yaw: float, mats) -> None:
    body, inner, lip, leaf = mats
    n, tilt = 64, 0.9
    bm = bmesh.new()
    rings = []
    off = Vector((H * 0.7, H * 0.3, 0.0))
    for (r, z) in PITCHER_PROFILE:
        w = min(max((z - 0.72) / 0.26, 0.0), 1.0)
        ring = []
        for i in range(n):
            a = 2 * math.pi * i / n
            p = Vector((r * H * math.cos(a), r * H * math.sin(a), z * H + tilt * r * H * math.sin(a) * w))
            radial = Vector((math.cos(a), math.sin(a), 0.0))
            p += radial * fbm(p / H * 4.0 + off, 2) * 0.03 * H
            ring.append(bm.verts.new(p))
        rings.append(ring)
    for j in range(len(rings) - 1):
        for i in range(n):
            bm.faces.new((rings[j][i], rings[j][(i + 1) % n], rings[j + 1][(i + 1) % n], rings[j + 1][i]))
    bm.faces.new(list(reversed(rings[0])))
    rim = [v.co.copy() for v in rings[-1]]
    ob = mesh_object(f"pitcher-{H:g}", bm, [body, inner])
    so = ob.modifiers.new("wall", "SOLIDIFY")
    so.thickness, so.offset, so.material_offset = 0.025 * H, -1.0, 1

    lbm = bmesh.new()                    # the ribbed lip (peristome)
    sweep_ring(lbm, rim, [0.045 * H * (1.0 + 0.45 * (0.5 + 0.5 * math.cos(2 * math.pi * 32 * i / n)))
                          for i in range(n)], sides=10)
    lp = mesh_object(f"pitcher-lip-{H:g}", lbm, [lip])

    top_back = max(rim, key=lambda p: p.y)
    dbm = bmesh.new()                    # the lid, tipped back over the mouth
    ret = bmesh.ops.create_uvsphere(dbm, u_segments=32, v_segments=16, radius=1.0)
    lid_rot = Matrix.Rotation(math.radians(-58), 3, "X")
    centre = Vector((0.0, top_back.y * 0.9, top_back.z + 0.07 * H))
    for v in ret["verts"]:
        q = Vector((v.co.x * 0.19 * H, (v.co.y * 0.17 + 0.05) * H, v.co.z * 0.028 * H))
        v.co = centre + lid_rot @ q
    bmesh.ops.create_cone(dbm, cap_ends=True, segments=8, radius1=0.04 * H, radius2=0.025 * H, depth=0.14 * H,
                          matrix=Matrix.Translation(Vector((0.0, top_back.y, top_back.z + 0.06 * H))))
    ld = mesh_object(f"pitcher-lid-{H:g}", dbm, [body])

    place = Matrix.Translation(origin) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
    for o in (ob, lp, ld):
        o.matrix_world = place

    tendril = []                          # a curling tendril from the back of the pitcher to the ground
    for i in range(31):
        s = i / 30
        p = Vector((0.15 * H * math.sin(s * 9.0), 0.28 * H + 0.12 * H * s, 0.35 * H * (1 - s) + 0.25 * H * math.sin(s * 3.1) * s))
        tendril.append(place @ p)
    tubes(f"pitcher-tendril-{H:g}", [(tendril, [0.025 * H] * len(tendril))], leaf, bevel_res=2)


def build_pitcher() -> None:
    body = pitcher_material()
    inner = plain_material("pitcher-inner", (0.12, 0.008, 0.015), 0.5)
    lip = veined_material("peristome", (0.26, 0.01, 0.018), (0.08, 0.003, 0.006), scale=6.0, rough=0.25)
    leaf = veined_material("pitcher-leaf", (0.07, 0.20, 0.03), (0.24, 0.07, 0.025), scale=2.0, rough=0.45)
    mats = (body, inner, lip, leaf)
    for H, x, y, yaw in ((14.0, 0.0, 0.0, 15.0), (10.5, -4.2, 2.0, 70.0), (8.0, 3.9, 2.6, -60.0), (5.0, -1.9, -2.4, 35.0),
                         (6.5, 6.6, -0.6, -110.0), (4.0, 2.2, -2.8, -20.0)):
        pitcher(H, Vector((x, y, 0.0)), yaw, mats)
    rosette = bmesh.new()
    for k in range(18):
        yaw = 2 * math.pi * k / 18 + rng.uniform(-0.15, 0.15)
        blade(rosette, Vector((rng.uniform(-2, 2), rng.uniform(-1, 1.5), 0.2)), yaw, rng.uniform(4.0, 8.0),
              rng.uniform(0.5, 0.9), rng.uniform(1.0, 2.5), rng.uniform(1.5, 3.0))
    mesh_object("pitcher-leaves", rosette, [leaf])


# --------------------------------------------------------------------------- the giant flytraps

def trap_head(name: str, R: float, place: Matrix, mats, gape: float = 48.0) -> None:
    outer, inner, teeth_m = mats
    for half, sign in (("upper", 1), ("lower", -1)):
        bm = bmesh.new()
        ret = bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=1.0)
        for v in ret["verts"]:
            v.co = Vector((v.co.x * 0.95 * R, v.co.y * R - R, v.co.z * 0.42 * R))
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z * sign < -1e-5], context="VERTS")
        hinge = Matrix.Rotation(math.radians(-sign * gape), 4, "X")
        lobe = mesh_object(f"{name}-{half}", bm, [outer, inner])
        so = lobe.modifiers.new("wall", "SOLIDIFY")
        so.thickness, so.offset, so.material_offset = 0.05 * R, -1.0, 1
        lobe.matrix_world = place @ hinge
        tb = bmesh.new()                 # the teeth along the rim, curving towards the other lobe
        for i in range(52):
            a = 2 * math.pi * i / 52
            p = Vector((0.95 * R * math.cos(a), -R + R * math.sin(a), 0.0))
            if p.y > -0.2 * R:
                continue
            out = Vector((math.cos(a) / 0.95, math.sin(a), 0.0)).normalized()
            cone(tb, p, out + Vector((0.0, 0.0, -0.55 * sign)), 0.7 * R, 0.04 * R)
        teeth = mesh_object(f"{name}-{half}-teeth", tb, [teeth_m])
        teeth.matrix_world = place @ hinge


def build_flytrap() -> None:
    outer = veined_material("trap-outer", (0.15, 0.28, 0.04), (0.32, 0.04, 0.03), scale=3.0, rough=0.4)
    inner = veined_material("trap-inner", (0.42, 0.02, 0.035), (0.15, 0.005, 0.012), scale=5.0, rough=0.3)
    teeth_m = plain_material("trap-teeth", (0.30, 0.20, 0.05), 0.5)
    stalk_m = veined_material("stalk", (0.10, 0.22, 0.035), (0.26, 0.06, 0.025), scale=1.5, rough=0.5)
    mats = (outer, inner, teeth_m)
    stalks = []
    for H, R, x0, y0, ph, yaw in ((15.0, 2.4, 0.0, 0.0, 0.3, 75.0), (11.5, 2.0, -4.2, 1.6, 2.1, -65.0),
                                  (9.0, 1.7, 3.8, 1.2, 4.0, 115.0), (6.5, 1.3, -7.0, -0.5, 1.0, -100.0)):
        pts, rad = [], []
        for i in range(41):              # a serpentine stalk that rears up and hooks forward like a cobra
            s = i / 40
            pts.append(Vector((x0 + 2.4 * math.sin(2 * math.pi * 0.9 * s + ph) * s, y0 - 2.6 * s ** 4,
                               H * s - 0.8 * s ** 6)))
            rad.append(0.13 * R + 0.22 * R * (1 - s) + 0.08 * R * math.sin(math.pi * s))
        stalks.append((pts, rad))
        place = (Matrix.Translation(pts[-1]) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @
                 Matrix.Rotation(math.radians(12), 4, "X"))
        trap_head(f"trap-{H:g}", R, place, mats)
    tubes("stalks", stalks, stalk_m, bevel_res=4)
    rosette = bmesh.new()
    for k in range(16):
        yaw = 2 * math.pi * k / 16 + rng.uniform(-0.15, 0.15)
        blade(rosette, Vector((rng.uniform(-2.5, 2.5), rng.uniform(-1, 1.5), 0.2)), yaw, rng.uniform(3.0, 6.5),
              rng.uniform(0.45, 0.8), rng.uniform(0.8, 2.0), rng.uniform(1.0, 2.5))
    mesh_object("trap-leaves", rosette, [stalk_m])
    for k, (x, y) in enumerate(((-2.2, -2.2), (1.8, -2.6), (4.8, -1.0), (-4.5, -2.0))):   # small traps by the ground
        place = (Matrix.Translation(Vector((x, y, 1.0 + 0.3 * k))) @ Matrix.Rotation(math.radians(rng.uniform(60, 120) * (-1) ** k), 4, "Z")
                 @ Matrix.Rotation(math.radians(35), 4, "X"))
        trap_head(f"trap-small-{k}", 0.8, place, mats, gape=40.0)


# --------------------------------------------------------------------------- scene, camera, render

def setup_render(out_dir: Path, name: str) -> None:
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = int(ARGS.get("samples", "64"))
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces, sc.cycles.diffuse_bounces, sc.cycles.glossy_bounces = 6, 3, 2
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"

    world = bpy.data.worlds.new("sky")
    sc.world = world
    try:
        world.use_nodes = True
    except (AttributeError, TypeError):
        pass
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.42, 0.58, 0.85, 1.0)
    bg.inputs["Strength"].default_value = 0.9

    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = 4.0
    sun.angle = math.radians(1.5)
    sun_ob = link(bpy.data.objects.new("sun", sun))
    sun_ob.rotation_euler = (math.radians(90 - SUN_ELEVATION), 0.0, 0.0)   # from behind the camera, 15 deg up

    dg = bpy.context.evaluated_depsgraph_get()
    lo, hi = Vector((1e9, 1e9, 1e9)), Vector((-1e9, -1e9, -1e9))
    for ob in sc.objects:
        if ob.type not in {"MESH", "CURVE"}:
            continue
        ev = ob.evaluated_get(dg)
        for corner in ev.bound_box:
            w = ob.matrix_world @ Vector(corner)
            lo = Vector(tuple(map(min, lo, w)))
            hi = Vector(tuple(map(max, hi, w)))
    x0, x1, z0, z1 = lo.x, hi.x, min(lo.z, 0.0), hi.z
    w, h = x1 - x0, z1 - z0
    x0, x1, z0, z1 = x0 - MARGIN * w, x1 + MARGIN * w, z0 - MARGIN * h, z1 + MARGIN * h
    w, h = x1 - x0, z1 - z0
    rx, ry = FRAMES[name]                # fixed frame per asset; grow the box to its aspect, never crop
    aspect = rx / ry
    if w / h < aspect:
        w = h * aspect
    else:
        h = w / aspect
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = rx, ry, 100

    cam = bpy.data.cameras.new("cam")
    cam.sensor_fit = "AUTO"
    cam.sensor_width = 36.0
    cam.lens = VIEW_DISTANCE * 36.0 / max(w, h)
    cam.shift_x = 0.0
    cam.shift_y = (cz - EYE) / max(w, h)
    cam.clip_end = VIEW_DISTANCE * 3
    cam_ob = link(bpy.data.objects.new("cam", cam))
    cam_ob.location = (cx, -VIEW_DISTANCE, EYE)
    cam_ob.rotation_euler = (math.radians(90), 0.0, 0.0)
    sc.camera = cam_ob

    sc.render.filepath = str(out_dir / f"{name}.png")
    bpy.ops.render.render(write_still=True)
    meta = {"asset": name, "card_width_m": round(w, 3), "card_height_m": round(h, 3),
            "card_centre_x_m": round(cx, 3), "card_centre_z_m": round(cz, 3),
            "card_bottom_z_m": round(cz - h / 2, 3), "view_distance_m": VIEW_DISTANCE, "eye_m": EYE,
            "sun_elevation_deg": SUN_ELEVATION, "resolution": [rx, ry], "samples": sc.cycles.samples,
            "bounds_m": {"min": [round(v, 2) for v in lo], "max": [round(v, 2) for v in hi]}}
    (out_dir / f"{name}.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")


def main() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    asset = ARGS["asset"]
    {"tree": build_tree, "pitcher": build_pitcher, "flytrap": build_flytrap, "treeline": build_treeline}[asset]()
    out = Path(ARGS["out"])
    out.mkdir(parents=True, exist_ok=True)
    setup_render(out, asset)


main()
