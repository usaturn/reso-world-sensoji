"""Sector ``forest`` (r11, Spec 12.3 マヨイガモリ, 12.4, 12.6; 決めたこと 10-12): Mayoigamori across the black river.

Seven assemblies, every part in world coordinates (rotation baked in):

* ``forest-l1-a`` ... ``forest-l4``: the image cards of one layer (layer 1 holds the bank's ground flowers too), one
  mesh per layer and atlas (``-a``/``-b``; layers 3 and 4 hold treeline strips of both atlases, so those two meshes
  carry both materials). A card is one 4-vertex quad with explicit UVs: the whole atlas slot is the quad, scaled evenly
  so the plant's content box (``mayoiga.content``) gets the card's width and height, with the content's foot at the
  card's ``bottom`` (Ruling 11) and its horizontal middle at (x, z). The quad faces along ``yaw`` (the materials draw
  only their front); ``mirror`` swaps U. ``forest-l4`` lists the layer-4 occluders (Ruling 3).
* ``forest-bank``: the muddy bank at the water's edge (X over the footprint, Z -170 to -150): a mud band in 10 x 2 m
  cells that starts at the water level on its north edge and rises with noise to 1.2 m over the water, flattened rocks
  and roots that reach out over the water.
"""
from __future__ import annotations

import math
from typing import Any

from modeling.asakusa01 import geometry as g
from modeling.asakusa01 import layout, mayoiga
from modeling.asakusa01.riverside import water_level
from modeling.asakusa01.sectors import register

CELL = (10.0, 2.0)                 # bank cell size along X and Z (the X step is stretched to fit the footprint)
BANK_RISE = 1.2                    # the mud's highest point over the water
EDGE_RISE = 0.2                    # the mud's north edge lies up to this far over the water
ROCKS, ROOTS = 24, 30
ROCK_SIDES, ROCK_LAT = 8, (-0.9, 0.0, 0.9)    # segments round a rock; its rings' latitudes (radians)
ROOT_SIDES, ROOT_POINTS = 6, 5


def _slot_size(kind: str) -> tuple[float, float]:
    """The slot in px as (width, height)."""
    left, top, right, bottom = mayoiga.slot_px(kind)
    return right - left, bottom - top


def card_bottom(card: dict[str, Any], bank: Bank) -> float:
    """Ruling 19: a card standing on the bank keeps its foot 0.3 m under the mud's top (never lower than the layout's
    ``bottom``); a hanging card keeps its bottom."""
    (x0, x1), (z0, z1) = layout.FOREST_X, layout.FOREST_BANK_Z
    if card["kind"] == "pelican-flower" or not (x0 <= card["x"] <= x1 and z0 <= card["z"] <= z1):
        return card["bottom"]
    return max(card["bottom"], round(bank.top(card["x"], card["z"]) - layout.CARD_SINK, 3))


def card_quad(card: dict[str, Any], bottom: float | None = None) -> g.MeshData:
    """One card as a quad with explicit UVs (see the module doc); ``bottom`` overrides the card's."""
    kind = card["kind"]
    u0, v0, u1, v1 = mayoiga.uv_rect(kind)
    cx0, cy0, cx1, cy1 = mayoiga.content(kind)
    slot_w, slot_h = _slot_size(kind)
    side, _, _ = mayoiga.KINDS[kind].size
    per_px = card["height"] / ((cy1 - cy0) * slot_h) if side == "height" else card["width"] / ((cx1 - cx0) * slot_w)
    w, h = slot_w * per_px, slot_h * per_px
    mirror = card["mirror"]
    mid = (1.0 - (cx0 + cx1) / 2) if mirror else (cx0 + cx1) / 2      # the content's middle, from the quad's left
    yaw = math.radians(card["yaw"])
    right = (-math.cos(yaw), math.sin(yaw))                            # to the viewer's right, looking at the front
    y0 = (card["bottom"] if bottom is None else bottom) - cy0 * h
    ends = [(card["x"] + right[0] * (s - mid * w), card["z"] + right[1] * (s - mid * w)) for s in (0.0, w)]
    (lx, lz), (rx, rz) = ends
    left_u, right_u = (u1, u0) if mirror else (u0, u1)
    verts = ((lx, y0, lz), (rx, y0, rz), (rx, y0 + h, rz), (lx, y0 + h, lz))
    uv = ((left_u, v0), (right_u, v0), (right_u, v1), (left_u, v1))
    m = g.MeshData(card["id"], verts, ((0, 1, 2, 3),), "forest_" + mayoiga.atlas_of(kind)[-1], uv)
    n = g.face_normal([m.vertices[i] for i in m.faces[0]])
    if n[0] * math.sin(yaw) + n[2] * math.cos(yaw) < 0.0:
        m = g.MeshData(m.name, m.vertices, ((3, 2, 1, 0),), m.material, m.uv)
    return m


class Bank:
    """The mud band: a grid of vertices whose height over the water is fixed by two noise draws per vertex."""

    def __init__(self, rng) -> None:
        (x0, x1), (z0, z1) = layout.FOREST_X, layout.FOREST_BANK_Z
        self.nx = math.ceil((x1 - x0) / CELL[0])
        self.nz = round((z1 - z0) / CELL[1])
        self.xs = [x0 + (x1 - x0) * i / self.nx for i in range(self.nx + 1)]
        self.zs = [z1 - (z1 - z0) * j / self.nz for j in range(self.nz + 1)]      # north edge first
        self.rise = [[self._rise(j / self.nz, rng.random(), rng.random()) for _ in range(self.nx + 1)]
                     for j in range(self.nz + 1)]            # row by row from the north edge

    @staticmethod
    def _rise(t: float, edge: float, body: float) -> float:
        """Height over the water at distance fraction ``t`` from the north edge."""
        s = t * t * (3.0 - 2.0 * t)
        return EDGE_RISE * edge + (BANK_RISE - EDGE_RISE) * s * (0.45 + 0.55 * body)

    def top(self, x: float, z: float) -> float:
        """Mud height at (x, z), on the same triangles as the mesh."""
        fi = min(max((x - self.xs[0]) / (self.xs[-1] - self.xs[0]) * self.nx, 0.0), self.nx - 1e-9)
        fj = min(max((self.zs[0] - z) / (self.zs[0] - self.zs[-1]) * self.nz, 0.0), self.nz - 1e-9)
        i, j = int(fi), int(fj)
        a, b = fi - i, fj - j
        y = lambda ii, jj: water_level(self.xs[ii], self.zs[jj]) + self.rise[jj][ii]  # noqa: E731
        y00, y10, y01, y11 = y(i, j), y(i + 1, j), y(i, j + 1), y(i + 1, j + 1)
        if a >= b:                                   # the mesh's triangle (i, j) (i+1, j) (i+1, j+1)
            return y00 + a * (y10 - y00) + b * (y11 - y10)
        return y00 + a * (y11 - y01) + b * (y01 - y00)       # the triangle (i, j) (i+1, j+1) (i, j+1)

    def mesh(self) -> g.MeshData:
        verts = [(x, water_level(x, z) + self.rise[j][i], z) for j, z in enumerate(self.zs) for i, x in enumerate(self.xs)]
        stride = self.nx + 1
        faces = []
        for j in range(self.nz):
            for i in range(self.nx):
                a, b, c, d = j * stride + i, j * stride + i + 1, (j + 1) * stride + i + 1, (j + 1) * stride + i
                faces += [(a, b, c), (a, c, d)]
        m = g.MeshData("bank-mud", tuple(verts), tuple(faces), "mud")
        if g.face_normal([m.vertices[i] for i in m.faces[0]])[1] < 0:
            m = g.MeshData(m.name, m.vertices, tuple(tuple(reversed(f)) for f in m.faces), m.material)
        return m


def rock(name: str, centre: tuple[float, float, float], radii: tuple[float, float, float], turn: float) -> g.MeshData:
    """A flattened ball: rings at three latitudes and a point on each pole."""
    cx, cy, cz = centre
    rx, ry, rz = radii
    verts: list[tuple[float, float, float]] = []
    for lat in ROCK_LAT:
        for k in range(ROCK_SIDES):
            a = turn + math.tau * k / ROCK_SIDES
            verts.append((cx + rx * math.cos(lat) * math.cos(a), cy + ry * math.sin(lat), cz + rz * math.cos(lat) * math.sin(a)))
    verts += [(cx, cy + ry * 1.1, cz), (cx, cy - ry * 1.1, cz)]
    top, bottom, n = len(verts) - 2, len(verts) - 1, ROCK_SIDES
    faces = []
    for k in range(n):
        k2 = (k + 1) % n
        for r in range(len(ROCK_LAT) - 1):
            faces += [(r * n + k, r * n + k2, (r + 1) * n + k2), (r * n + k, (r + 1) * n + k2, (r + 1) * n + k)]
        faces += [((len(ROCK_LAT) - 1) * n + k, (len(ROCK_LAT) - 1) * n + k2, top), (k2, k, bottom)]
    return g.outward(g.MeshData(name, tuple(verts), tuple(faces), "mud"))


def bank_parts(data: dict[str, Any]) -> list[g.MeshData]:
    rng = layout.stream("forest-bank")
    bank = Bank(rng)
    (x0, x1), (z0, z1) = layout.FOREST_X, layout.FOREST_BANK_Z
    parts = [bank.mesh()]
    for k in range(ROCKS):
        x, z = rng.uniform(x0 + 20.0, x1 - 20.0), rng.uniform(z0 + 3.0, z1 - 4.0)
        r = rng.uniform(0.9, 2.2)
        radii = (r * rng.uniform(1.0, 1.5), r * rng.uniform(0.5, 0.8), r * rng.uniform(1.0, 1.5))
        parts.append(rock(f"rock-{k:02d}", (x, bank.top(x, z) + radii[1] * 0.2, z), radii, rng.uniform(0.0, math.tau)))
    for k in range(ROOTS):
        x, z = rng.uniform(x0 + 10.0, x1 - 10.0), rng.uniform(z1 - 6.0, z1 - 1.0)
        reach = rng.uniform(8.0, 14.0)                       # how far it runs, mostly north over the water
        bend = rng.uniform(-0.4, 0.4)
        radius = rng.uniform(0.25, 0.55)
        pts = []
        for p in range(ROOT_POINTS):
            f = p / (ROOT_POINTS - 1)
            px, pz = x + bend * reach * f, z + (reach * f if f else 0.0)
            floor = bank.top(px, pz) if pz < z1 else water_level(px, pz)
            pts.append((px, floor + radius * (0.6 if f < 1 else 0.2) + 0.7 * math.sin(math.pi * f) * (1 - f), pz))
        parts.append(g.outward(g.tube(f"root-{k:02d}", pts, radius, ROOT_SIDES, "root")))
    return parts


@register("forest")
def forest_assemblies(data: dict[str, Any]) -> list[g.Assembly]:
    cards = data["forest"]["cards"]
    bank = Bank(layout.stream("forest-bank"))        # the same first draws as bank_parts: the same surface
    groups: dict[str, list[dict[str, Any]]] = {}
    for c in cards:
        layer = c["layer"]
        name = f"forest-l{layer}" if layer > 2 else f"forest-l{layer}-{mayoiga.atlas_of(c['kind'])[-1]}"
        groups.setdefault(name, []).append(c)
    out = []
    for name in sorted(groups):
        meta: dict[str, Any] = {}
        if name == "forest-l4":
            meta["occludes"] = [c["id"] for c in groups[name]]
        out.append(g.Assembly("forest-cards", name, "forest", (0.0, 0.0, 0.0), [card_quad(c, card_bottom(c, bank)) for c in groups[name]], meta))
    out.append(g.Assembly("forest-bank", "forest-bank", "forest", (0.0, 0.0, 0.0), bank_parts(data), {}))
    return out
