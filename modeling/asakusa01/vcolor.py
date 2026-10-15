"""Pure-Python vertex-colour wear for the textured buildings (multiplicative RGBA, Blender linear).

Ported from slum02's ``vcolor.py``. Dirt only where it has a cause (Spec 6.4): splashes near the ground,
rain streaks down walls, rubbed edges, and a little tone variation; the baked ambient
occlusion is multiplied in later in Blender (``blender_io.combine_ao``). Materials without a wear
``family`` keep white (no change).
"""
from __future__ import annotations

import math
import zlib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from modeling.asakusa01 import SEED
from modeling.asakusa01.geometry import MergedMesh, Vec3
from modeling.asakusa01.geometry import face_normal as _face_normal
from modeling.asakusa01.materials import MATERIALS

GROUND = 0.1          # top of the site ground
SPLASH = 1.2          # splash dirt fades out this far above the ground


@dataclass(frozen=True)
class WearProfile:
    variation: float
    ground_grime: float
    streaks: float
    edge_wear: float
    edge_color: tuple[float, float, float] = (1.0, 1.0, 1.0)


WEAR: dict[str, WearProfile] = {
    "painted": WearProfile(0.10, 0.45, 0.25, 0.35, (0.8, 0.72, 0.68)),
    "roof": WearProfile(0.15, 0.0, 0.0, 0.25, (1.2, 1.2, 1.2)),
    "wood": WearProfile(0.15, 0.5, 0.2, 0.2, (0.85, 0.8, 0.75)),
    "plaster": WearProfile(0.06, 0.55, 0.45, 0.15, (0.9, 0.88, 0.85)),
    "stone": WearProfile(0.12, 0.5, 0.2, 0.2, (1.1, 1.1, 1.08)),
    "paper": WearProfile(0.05, 0.0, 0.1, 0.0),
    "metal": WearProfile(0.1, 0.2, 0.2, 0.3, (1.2, 1.15, 1.1)),
    "fabric": WearProfile(0.15, 0.3, 0.1, 0.0),
    "concrete": WearProfile(0.08, 0.5, 0.3, 0.15, (1.05, 1.05, 1.0)),
}
NONE = WearProfile(0.0, 0.0, 0.0, 0.0)


def wear_seed(name: str) -> int:
    """The wear noise's seed for one object, from its name: adding, removing or reordering the other objects of
    its sector (fittings after their owner, signs in stage 4b) leaves its dirt as it is."""
    return SEED + zlib.crc32(name.encode())


def _hash(ix: int, iy: int, iz: int, seed: int) -> float:
    h = (ix * 374761393 + iy * 668265263 + iz * 2147483647 + seed * 144665) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFFFF) / float(0xFFFFFF)


def value_noise3(x: float, y: float, z: float, seed: int) -> float:
    ix, iy, iz = math.floor(x), math.floor(y), math.floor(z)
    fx, fy, fz = x - ix, y - iy, z - iz
    sx, sy, sz = (t * t * (3 - 2 * t) for t in (fx, fy, fz))

    def lerp(a, b, t):
        return a + (b - a) * t

    c = [[[_hash(ix + dx, iy + dy, iz + dz, seed) for dz in (0, 1)] for dy in (0, 1)] for dx in (0, 1)]
    x00 = lerp(c[0][0][0], c[1][0][0], sx)
    x10 = lerp(c[0][1][0], c[1][1][0], sx)
    x01 = lerp(c[0][0][1], c[1][0][1], sx)
    x11 = lerp(c[0][1][1], c[1][1][1], sx)
    return lerp(lerp(x00, x10, sy), lerp(x01, x11, sy), sz)


def _clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


def _smooth(a, b, x):
    t = _clamp((x - a) / (b - a))
    return t * t * (3 - 2 * t)


def vertex_colors(merged: MergedMesh, origin: Sequence[float], seed: int,
                  tints: Mapping[str, Sequence[float]] | None = None) -> list[tuple[float, float, float, float]]:
    """Wear colours per vertex; ``tints`` multiplies the colour of the named materials (a building's paint)."""
    n = len(merged.vertices)
    normals: list[list[Vec3]] = [[] for _ in range(n)]
    family: list[str | None] = [None] * n
    tint: list[Sequence[float]] = [(1.0, 1.0, 1.0)] * n
    for face, mat in zip(merged.faces, merged.face_materials):
        fn = _face_normal([merged.vertices[i] for i in face])
        name = merged.materials[mat]
        for i in face:
            normals[i].append(fn)
            if family[i] is None:
                family[i] = MATERIALS[name].family
                tint[i] = (tints or {}).get(name, (1.0, 1.0, 1.0))
    out = []
    for idx, v in enumerate(merged.vertices):
        prof = WEAR.get(family[idx] or "", NONE)
        p = (v[0] + origin[0], v[1] + origin[1], v[2] + origin[2])
        base = 1 + prof.variation * (value_noise3(p[0] * 0.35, p[1] * 0.35, p[2] * 0.35, seed) - 0.5)
        rgb = [base * t for t in tint[idx]]
        splash = _clamp(1 - (p[1] - GROUND) / SPLASH)
        rgb = [c * (1 - 0.55 * prof.ground_grime * splash) for c in rgb]
        ns = normals[idx] or [(0.0, 1.0, 0.0)]
        if abs(sum(m[1] for m in ns) / len(ns)) < 0.35 and prof.streaks > 0:      # walls: rain streaks
            col = value_noise3(p[0] * 2.3 + p[2] * 2.3, 0.0, 0.0, seed + 7)
            s = prof.streaks * _smooth(0.55, 0.8, col) * (0.4 + 0.6 * value_noise3(0.0, p[1] * 0.6, 0.0, seed + 11))
            rgb = [c * (1 - 0.4 * s) for c in rgb]
        if prof.edge_wear > 0 and len(ns) > 1:
            min_dot = min(sum(a[k] * b[k] for k in range(3)) for i, a in enumerate(ns) for b in ns[i + 1:])
            e = prof.edge_wear * _smooth(0.3, 1.0, _clamp(1 - min_dot)) * value_noise3(p[0] * 1.7, p[1] * 1.7,
                                                                                        p[2] * 1.7, seed + 3)
            rgb = [c + (c * ec - c) * e for c, ec in zip(rgb, prof.edge_color)]
        out.append((*(round(_clamp(c, 0.05, 1.3), 6) for c in rgb), 1.0))
    return out
