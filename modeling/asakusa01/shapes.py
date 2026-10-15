"""Shapes the slum02 primitives lack: tapered boxes, stacked domes and flights of steps."""
from __future__ import annotations

from collections.abc import Sequence

from modeling.asakusa01 import geometry as g

_BOX_FACES = ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))


def frustum(name: str, base: Sequence[float], base_size: Sequence[float], top_size: Sequence[float],
            height: float, material: str) -> g.MeshData:
    """Closed tapered box: ``base`` is the bottom centre, sizes are (x, z) at the bottom and the top.

    It keeps the box topology of ``geometry.box`` (outward, CCW), so a zero-ish top makes a pyramid.
    """
    if height <= 0 or min(*base_size, *top_size) <= 0:
        raise ValueError("frustum needs a positive height and sizes")
    bx, by, bz = base
    verts = []
    for y, (sx, sz) in ((by, base_size), (by + height, top_size)):
        hx, hz = sx / 2, sz / 2
        verts.append(((bx - hx, y, bz - hz), (bx + hx, y, bz - hz), (bx + hx, y, bz + hz), (bx - hx, y, bz + hz)))
    lo, hi = verts
    # geometry.box order: 0..3 at z-, 4..7 at z+ ; map our bottom/top rings onto it.
    v = (lo[0], lo[1], hi[1], hi[0], lo[3], lo[2], hi[2], hi[3])
    return g.mesh(name, v, _BOX_FACES, material)


def dome(name: str, base: Sequence[float], radius: float, height: float, rings: int, segments: int,
         material: str) -> list[g.MeshData]:
    """A dome as stacked cylinders whose radius follows a quarter ellipse (cheap backdrop silhouette)."""
    parts = []
    step = height / rings
    for i in range(rings):
        t = (i + 0.5) / rings
        r = radius * (1 - t * t) ** 0.5
        parts.append(g.cylinder(f"{name}-{i}", (base[0], base[1] + step * (i + 0.5), base[2]), max(r, 0.05),
                                step, segments, material))
    return parts


def flight(name: str, treads: Sequence[dict], material: str) -> list[g.MeshData]:
    """One solid box per tread from the ground up to its top (``treads`` come from the layout)."""
    return [g.box(f"{name}-{i}", [(t["min"][k] + t["max"][k]) / 2 for k in range(3)],
                  [t["max"][k] - t["min"][k] for k in range(3)], material) for i, t in enumerate(treads)]
