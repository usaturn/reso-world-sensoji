"""Sector ``southbank`` (r13 決めたこと 8, Task 6): the south bank across the river, east of the west bridge's end.

Phase A holds one object, the bar Yarol (``southbank-yarol``, one assembly, one mesh), standing on the forest floor
south of the bank's mud at ``layout.YAROL_BUILDING`` before the turn: a dark armoured 14 m box with a roof edge, pipes
up its corners and along its sides, the storefront image (``yarol``, 16 m wide) 0.15 m off the front wall and the blue
neon sign (``yarol_neon``, 14 x 3.5 m) clear over the roof edge (above the card). The bar is built facing north and
then turned, so card and neon face yaw 35 degrees (Ruling 7) and the promenade sees them nearly face-on. Every part is
in world coordinates, the turn baked in.

r13 決めたこと 13 (Task 11): the low slum across the river, one object per district (``southbank-slum-<district>``, one
mesh each): the layout's cards (``layout._slum``), each one quad of the ``slum-a`` atlas facing the site. Each object
backs its cards' ``open_sky`` occluders.
"""
from __future__ import annotations

import math
from typing import Any

from modeling.asakusa01 import cards, layout
from modeling.asakusa01 import geometry as g
from modeling.asakusa01.sectors import register

WALL, ROOF_EDGE = "armour", "rail"
PARAPET = layout.YAROL_ROOF_EDGE     # roof edge: thickness, height over the roof (the neon stands clear over it)
PIPE_R = 0.22
SIDE_PIPES = 4                       # vertical pipes up each of the east and west walls' ends, spread over the depth
BEND = 0.9                           # a pipe's horizontal run bends this far out of the wall before it climbs


def card(name: str, cx: float, z: float, width: float, bottom: float, height: float, material: str) -> g.MeshData:
    """An upright quad facing north (+Z) with the image on it as seen from the north: U runs west (the viewer's right)."""
    xe, xw = cx + width / 2, cx - width / 2
    verts = ((xe, bottom, z), (xw, bottom, z), (xw, bottom + height, z), (xe, bottom + height, z))
    uv = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))
    m = g.MeshData(name, verts, ((0, 1, 2, 3),), material, uv)
    if g.face_normal([m.vertices[i] for i in m.faces[0]])[2] < 0.0:
        m = g.MeshData(name, verts, ((3, 2, 1, 0),), material, uv)
    return m


def turned(m: g.MeshData, centre: tuple[float, float], yaw: float) -> g.MeshData:
    """Turn a part ``yaw`` degrees clockwise (seen from above, north to east) about ``centre``: +Z becomes (sin, cos)."""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    verts = tuple((centre[0] + (x - centre[0]) * c + (z - centre[1]) * s, y, centre[1] - (x - centre[0]) * s + (z - centre[1]) * c)
                  for x, y, z in m.vertices)
    return g.MeshData(m.name, verts, m.faces, m.material, m.uv)


def yarol_parts(y: dict[str, Any]) -> list[g.MeshData]:
    """The bar built facing north, then every part turned to ``y["yaw"]`` about the building's centre (Ruling 7)."""
    return [turned(m, tuple(y["centre"]), y["yaw"]) for m in _north_parts(y)]


def _north_parts(y: dict[str, Any]) -> list[g.MeshData]:
    (x0, gy, z0), (x1, top, z1) = y["building"]["min"], y["building"]["max"]
    xc, zc = (x0 + x1) / 2, (z0 + z1) / 2
    parts = [g.box("yarol-body", (xc, (gy + top) / 2, zc), (x1 - x0, top - gy, z1 - z0), WALL)]
    t, h = PARAPET
    for name, c, s in (("n", (xc, top + h / 2, z1 - t / 2), (x1 - x0, h, t)), ("s", (xc, top + h / 2, z0 + t / 2), (x1 - x0, h, t)),
                       ("w", (x0 + t / 2, top + h / 2, zc), (t, h, z1 - z0 - 2 * t)),
                       ("e", (x1 - t / 2, top + h / 2, zc), (t, h, z1 - z0 - 2 * t))):
        parts.append(g.box(f"yarol-edge-{name}", c, s, ROOF_EDGE))
    for side, x, out in (("w", x0, -1.0), ("e", x1, 1.0)):                   # pipes up the east and west walls
        for k in range(SIDE_PIPES):
            z = z0 + (z1 - z0) * (k + 0.5) / SIDE_PIPES
            pts = [(x + out * BEND, gy + PIPE_R + 0.02, z), (x + out * PIPE_R, gy + 1.2, z), (x + out * PIPE_R, top + h, z)]
            parts.append(g.tube(f"yarol-pipe-{side}{k}", pts, PIPE_R, 6, "rail"))
    for k in range(2):                                                       # two runs along the south face
        parts.append(g.pipe(f"yarol-run-{k}", (x0 + 1.0, gy + 3.0 + 3.5 * k, z0 - PIPE_R),
                            (x1 - 1.0, gy + 3.0 + 3.5 * k, z0 - PIPE_R), PIPE_R, "rail", 8))
    f, n = y["facade"], y["neon"]
    parts.append(card("yarol-storefront", f["x"], f["z"], f["width"], f["bottom"], f["height"], "yarol"))
    parts.append(card("yarol-neon", n["x"], n["z"], n["width"], n["bottom"], n["height"], "yarol_neon"))
    for k, dx in enumerate((-5.0, 5.0)):                                     # posts and arms that carry the neon
        px, zb = n["x"] + dx, z1 - 0.1
        parts.append(g.pipe(f"yarol-post-{k}", (px, top, zb), (px, n["bottom"] + n["height"] - 0.4, zb), 0.18, "rail", 6))
        parts.append(g.pipe(f"yarol-arm-{k}", (px, n["bottom"] + n["height"] - 0.4, zb), (px, n["bottom"] + n["height"] - 0.4, n["z"] - 0.02),
                            0.12, "rail", 6))
    return parts


def slum_assemblies(slum: dict[str, Any]) -> list[g.Assembly]:
    """One object per district: its cards (single quads, ``cards.placed``), in the layout's order."""
    out = []
    for district in slum["districts"]:
        own = [c for c in slum["cards"] if c["district"] == district]
        parts = [cards.placed(c, cross=False) for c in own]
        out.append(g.Assembly("southbank-slum", f"southbank-slum-{district}", "southbank", (0.0, 0.0, 0.0), parts,
                              {"sheets": [p.name for p in parts], "occludes": [c["id"] for c in own]}))
    return out


@register("southbank")
def southbank_assemblies(data: dict[str, Any]) -> list[g.Assembly]:
    return [g.Assembly("southbank-yarol", "southbank-yarol", "southbank", (0.0, 0.0, 0.0), yarol_parts(data["yarol"]), {}),
            *slum_assemblies(data["slum"])]
