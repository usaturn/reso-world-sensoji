"""Parts of Japanese temple architecture for the stage-2 buildings (gates, Hondo, pagoda).

Everything here is pure Python and returns closed, outward ``geometry.MeshData`` parts in Resonite XYZ.

A roof is described in plan by its eave rectangle (centre, half sizes ``ex`` along X and ``ez`` along Z;
the ridge runs along X). Its height depends only on the inward distance ``d`` from the nearest eave edge
and on ``s``, the distance from the nearest corner measured along that edge. Both panels next to a
45-degree hip see the same ``d`` and ``s`` on the hip, so they meet exactly. The slope is concave
(``camber``, 照り) and the eaves lift towards the corners (``rise``, 軒反り).
"""
from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from modeling.asakusa01 import geometry as g

EPS = 0.05          # half width left at the top of a pyramid panel, so no grid row collapses to a point


# --------------------------------------------------------------------------- turned and flat shapes


def lathe(name: str, base: Sequence[float], profile: Sequence[tuple[float, float]], segments: int,
          material: str) -> g.MeshData:
    """Surface of revolution about the vertical axis through ``base``.

    ``profile`` lists ``(radius, height above base)`` from the bottom up. A zero radius at either end
    closes that end to a point; otherwise the end gets a flat cap.
    """
    if len(profile) < 2 or segments < 3 or any(r < 0 for r, _ in profile):
        raise ValueError("lathe needs two or more profile points with radius >= 0 and three segments")
    if any(r == 0 for r, _ in profile[1:-1]):
        raise ValueError("only the ends of a lathe profile may have zero radius")
    bx, by, bz = base
    verts: list[g.Vec3] = []
    rings: list[int | list[int]] = []
    for r, h in profile:
        if r == 0:
            rings.append(len(verts))
            verts.append((bx, by + h, bz))
            continue
        ring = []
        for k in range(segments):
            a = math.tau * k / segments
            ring.append(len(verts))
            verts.append((bx + r * math.cos(a), by + h, bz + r * math.sin(a)))
        rings.append(ring)
    faces: list[tuple[int, ...]] = []
    for lo, hi in zip(rings, rings[1:]):
        if isinstance(lo, int) and isinstance(hi, int):
            raise ValueError("a lathe cannot run between two points")
        for k in range(segments):
            k1 = (k + 1) % segments
            if isinstance(lo, int):
                faces.append((lo, hi[k1], hi[k]))
            elif isinstance(hi, int):
                faces.append((lo[k], lo[k1], hi))
            else:
                faces.append((lo[k], lo[k1], hi[k1], hi[k]))
    if not isinstance(rings[0], int):
        faces.append(tuple(reversed(rings[0])))
    if not isinstance(rings[-1], int):
        faces.append(tuple(rings[-1]))
    return g.outward(g.mesh(name, verts, faces, material))


def slab(name: str, outline: Sequence[tuple[float, float]], origin: Sequence[float], u_axis: Sequence[float],
         v_axis: Sequence[float], thickness: float, material: str) -> g.MeshData:
    """A flat plate: a star-shaped 2-D ``outline`` in the plane ``origin + u*u_axis + v*v_axis``, extruded by
    ``thickness`` along ``u_axis x v_axis`` (centred on the plane). Caps are fans around the centroid."""
    # Drop repeated corners (a gable's eave ends meet its base corners): they would make zero-area faces.
    outline = [p for i, p in enumerate(outline) if abs(p[0] - outline[i - 1][0]) + abs(p[1] - outline[i - 1][1]) > 1e-9]
    if len(outline) < 3 or thickness <= 0:
        raise ValueError("slab needs three distinct outline points and a positive thickness")
    n = len(outline)
    w = g.norm(g.cross(tuple(u_axis), tuple(v_axis)))       # type: ignore[arg-type]
    cu, cv = sum(p[0] for p in outline) / n, sum(p[1] for p in outline) / n

    def at(u: float, v: float, t: float) -> g.Vec3:
        return tuple(origin[k] + u * u_axis[k] + v * v_axis[k] + t * w[k] for k in range(3))  # type: ignore[return-value]

    half = thickness / 2
    verts = [at(u, v, -half) for u, v in outline] + [at(u, v, half) for u, v in outline]
    verts += [at(cu, cv, -half), at(cu, cv, half)]
    faces = []
    for i in range(n):
        k = (i + 1) % n
        faces.append((2 * n, k, i))
        faces.append((2 * n + 1, n + i, n + k))
        faces.append((i, k, n + k, n + i))
    return g.outward(g.mesh(name, verts, faces, material))


# --------------------------------------------------------------------------- roofs


def eave_height(top_y: float, span: float, camber: float, d: float, h: float) -> float:
    """The eave height that puts a roof slope (``Roof.height`` away from the corners) at height ``h`` at
    inward distance ``d``; used to seat a roof on the purlin of its bracket sets."""
    t = d / span
    f = (1 - camber) * t + camber * t * t
    return (h - top_y * f) / (1 - f)


@dataclass(frozen=True)
class Roof:
    """A tiled roof. ``kind``: ``kirizuma`` (gable), ``irimoya`` (hip-and-gable), ``hogyo`` (pyramid) or
    ``skirt`` (a hip ring that stops where an upper body stands on it: pagoda tiers, a two-storey gate)."""

    kind: Literal["kirizuma", "irimoya", "hogyo", "skirt"]
    centre: tuple[float, float]          # plan centre (x, z)
    eave: tuple[float, float]            # half sizes of the eave line (ex along X, ez along Z)
    eave_y: float                        # top surface at the middle of an eave
    top_y: float                         # top surface at the ridge (hogyo: apex; skirt: at ``stop``)
    rise: float = 0.5                    # corner lift of the eave
    rise_len: float = 5.0                # the lift fades over this distance from the corner
    camber: float = 0.4                  # 0: straight slope, larger: more concave
    gable: float = 0.0                   # irimoya: half length of the gable wall from the centre
    verge: float = 0.8                   # kirizuma/irimoya: the roof runs this far past the gable wall
    stop: float = 0.0                    # skirt: inward distance where the upper body begins
    thickness: float = 0.45
    rows: int = 6
    cell: float = 1.6                    # target column spacing along an eave

    def __post_init__(self) -> None:
        ex, ez = self.eave
        if min(ex, ez) <= 0 or self.top_y <= self.eave_y:
            raise ValueError("roof needs a positive eave and a top above the eave")
        if self.kind == "irimoya" and not 0 < self.break_d < ez:
            raise ValueError("irimoya gable must leave a hip below the gable")
        if self.kind == "skirt" and not 0 < self.stop < min(ex, ez):
            raise ValueError("skirt must stop inside the eave")
        if self.kind == "hogyo" and abs(ex - ez) > 1e-6:
            raise ValueError("hogyo roofs are square")

    @property
    def span(self) -> float:
        """Inward distance at which the slope reaches ``top_y``."""
        return self.stop if self.kind == "skirt" else self.eave[1]

    @property
    def break_d(self) -> float:
        """irimoya: inward distance where the hips end at the foot of the gable."""
        return self.eave[0] - self.gable - self.verge

    @property
    def ridge_half(self) -> float:
        return {"kirizuma": self.eave[0], "irimoya": self.gable + self.verge}.get(self.kind, 0.0)

    def height(self, d: float, s: float) -> float:
        """Top surface at inward distance ``d`` and distance ``s`` from the corner along the eave."""
        t = min(max(d / self.span, 0.0), 1.0)
        base = self.eave_y + (self.top_y - self.eave_y) * ((1 - self.camber) * t + self.camber * t * t)
        lift = self.rise * max(0.0, 1.0 - max(s, 0.0) / self.rise_len) ** 2 * (1.0 - t)
        return base + lift

    def side_top(self) -> float:
        """Inward distance where the end (east/west) panels stop."""
        return {"irimoya": self.break_d, "hogyo": self.eave[0] - EPS, "skirt": self.stop}.get(self.kind, 0.0)

    def long_half(self, d: float) -> float:
        """Half length along X of a long panel at inward distance ``d`` (the hips run at 45 degrees)."""
        ex = self.eave[0]
        if self.kind == "kirizuma":
            return ex
        return max(ex - d, self.ridge_half if self.kind == "irimoya" else EPS)

    def hip_rows(self) -> list[float]:
        """Inward distances of the grid rows up the hips; the long and the end panels share them."""
        top = self.side_top()
        n = max(2, round(self.rows * self.break_d / self.eave[1])) if self.kind == "irimoya" else self.rows
        return [top * i / n for i in range(n + 1)]

    def long_rows(self) -> list[float]:
        if self.kind == "kirizuma":
            return [self.eave[1] * i / self.rows for i in range(self.rows + 1)]
        if self.kind == "irimoya":
            hip = self.hip_rows()
            upper = max(2, self.rows - (len(hip) - 1))
            return hip[:-1] + [self.break_d + (self.eave[1] - self.break_d) * i / upper for i in range(upper + 1)]
        return self.hip_rows()

    def long_point(self, d: float, x: float, north: bool) -> g.Vec3:
        cx, cz = self.centre
        z = cz + self.eave[1] - d if north else cz - self.eave[1] + d
        return (x, self.height(d, self.eave[0] - abs(x - cx)), z)

    def end_point(self, d: float, z: float, east: bool) -> g.Vec3:
        cx, cz = self.centre
        x = cx + self.eave[0] - d if east else cx - self.eave[0] + d
        return (x, self.height(d, self.eave[1] - abs(z - cz)), z)

    def slopes(self) -> list[tuple[str, list[list[g.Vec3]], int, float]]:
        """Top-surface grids of the slopes: (side, rows of points from the eave up, eave axis, U sign).

        U runs along the eave to the right of a viewer facing the slope (Resonite is left-handed: +X is to
        the right when looking north), so a texture is not mirrored on any slope.
        """
        cx, cz = self.centre
        ex, ez = self.eave
        out = []
        rows = self.long_rows()
        cols = max(4, round(2 * ex / self.cell))
        for north in (False, True):
            grid = [[self.long_point(d, cx - self.long_half(d) + 2 * self.long_half(d) * j / cols, north)
                     for j in range(cols + 1)] for d in rows]
            out.append(("n" if north else "s", grid, 0, -1.0 if north else 1.0))
        if self.kind != "kirizuma":
            rows = self.hip_rows()
            cols = max(4, round(2 * ez / self.cell))
            for east in (False, True):
                grid = [[self.end_point(d, cz - max(ez - d, EPS) + 2 * max(ez - d, EPS) * j / cols, east)
                         for j in range(cols + 1)] for d in rows]
                out.append(("e" if east else "w", grid, 2, 1.0 if east else -1.0))
        return out

    @staticmethod
    def slope_uv(grid: list[list[g.Vec3]], axis: int, sign: float) -> list[list[g.Vec2]]:
        """Metre UVs of a slope grid: U along the eave, V up the slope (path length from the eave row)."""
        out = [[(sign * p[axis], 0.0) for p in grid[0]]]
        for i in range(1, len(grid)):
            out.append([(sign * q[axis], out[-1][j][1] + math.dist(q, grid[i - 1][j])) for j, q in enumerate(grid[i])])
        return out

    def panels(self, material: str) -> list[g.MeshData]:
        """The tiled slopes as thin closed shells (one per slope), with UVs that run up the slope."""
        return [g.thick_sheet(f"roof-{side}", grid, (0.0, -self.thickness, 0.0), material,
                              self.slope_uv(grid, axis, sign))
                for side, grid, axis, sign in self.slopes()]

    def soffits(self, material: str, gap: float = 0.02, thickness: float = 0.03) -> list[g.MeshData]:
        """Boarded undersides (軒裏) just below the slopes, so the eaves show timber, not tiles, from below.

        The boards take the slope's UVs, so the grain runs with the rafters on the whole underside.
        """
        drop = self.thickness + gap
        out = []
        for side, grid, axis, sign in self.slopes():
            low = [[(p[0], p[1] - drop, p[2]) for p in row] for row in grid]
            out.append(g.thick_sheet(f"soffit-{side}", low, (0.0, -thickness, 0.0), material,
                                     self.slope_uv(low, axis, sign)))
        return out

    def ridges(self, material: str, height: float = 0.8, width: float = 0.6, segments: int = 6) -> list[g.MeshData]:
        """Main ridge with its end tiles (大棟・鬼瓦), hip ridges (隅棟) and verge ridges (降棟)."""
        cx, cz = self.centre
        ex, ez = self.eave
        parts: list[g.MeshData] = []
        if self.kind in ("kirizuma", "irimoya"):
            half = self.ridge_half
            parts.append(g.box("ridge", (cx, self.top_y + height / 2 - 0.15, cz), (2 * half, height, width), material))
            for sx in (-1, 1):                              # end tiles (鬼瓦)
                parts.append(g.box(f"ridge-end-{'e' if sx > 0 else 'w'}",
                                   (cx + sx * (half - 0.2), self.top_y + height * 0.8 - 0.15, cz),
                                   (0.4, height * 1.6, width * 1.8), material))

        def chain(name: str, pts: list[g.Vec3]) -> None:
            for k, (p, q) in enumerate(zip(pts, pts[1:])):
                d = g.sub(q, p)
                n = math.sqrt(g.dot(d, d))
                u = g.mul(d, 0.04 / n)                              # overlap the joints a little
                p0, p1 = g.sub(p, u), (q[0] + u[0], q[1] + u[1], q[2] + u[2])
                parts.append(g.beam(f"{name}-{k}", (p0[0], p0[1] + height * 0.35, p0[2]),
                                    (p1[0], p1[1] + height * 0.35, p1[2]), height * 0.7, width * 0.8, material))

        if self.kind in ("irimoya", "hogyo", "skirt"):
            top = self.side_top()
            for sx in (-1, 1):
                for sz in (-1, 1):
                    pts = [(cx + sx * (ex - d), self.height(d, d), cz + sz * (ez - d))
                           for d in (top * i / segments for i in range(segments + 1))]
                    chain(f"hip-{sx:+d}{sz:+d}", pts)
        if self.kind in ("kirizuma", "irimoya"):
            x_edge = self.ridge_half
            d0 = self.break_d if self.kind == "irimoya" else 0.0
            for sx in (-1, 1):
                for sz in (-1, 1):
                    pts = [(cx + sx * x_edge, self.height(d, ex - x_edge), cz + sz * (ez - d))
                           for d in (d0 + (ez - d0) * i / segments for i in range(segments + 1))]
                    chain(f"verge-{sx:+d}{sz:+d}", pts)
        return parts

    def underside(self, d: float, x: float) -> float:
        """Underside of a long panel at inward distance ``d`` and position ``x``."""
        return self.height(d, self.eave[0] - abs(x - self.centre[0])) - self.thickness

    def gables(self, wall_material: str, board_material: str, wall_bottom: float | None = None,
               wall_half: float | None = None, samples: int = 8) -> list[g.MeshData]:
        """Gable walls (妻壁), bargeboards (破風板) and pendants (懸魚) of a kirizuma or irimoya roof.

        kirizuma: the wall stands ``verge`` inside the roof end, from ``wall_bottom`` up to the roof, over the
        depth ``±wall_half``. irimoya: the wall stands at ``±gable`` on the hips' top, and a flat sill (水切り)
        closes the strip between the wall and the end panels.
        """
        cx, cz = self.centre
        ex, ez = self.eave
        parts: list[g.MeshData] = []
        if self.kind == "kirizuma":
            if wall_bottom is None or wall_half is None:
                raise ValueError("a kirizuma gable needs the wall bottom and half depth")
            x_wall, z_half, y0 = ex - self.verge, wall_half, wall_bottom
        elif self.kind == "irimoya":
            x_wall, z_half = self.gable, ez - self.break_d
            y0 = self.height(self.break_d, self.break_d) - self.thickness
        else:
            raise ValueError("only kirizuma and irimoya roofs have gables")
        x_edge = self.ridge_half
        for sx in (-1, 1):
            side = "e" if sx > 0 else "w"
            zs = [-z_half + 2 * z_half * i / (2 * samples) for i in range(2 * samples + 1)]
            top = [(z, max(y0, self.underside(ez - abs(z), cx + sx * x_wall) - 0.02)) for z in zs]
            outline = [(z_half, y0)] + list(reversed(top)) + [(-z_half, y0)]
            parts.append(slab(f"gable-{side}", outline, (cx + sx * x_wall, 0.0, cz), (0.0, 0.0, 1.0), (0.0, 1.0, 0.0),
                              0.3, wall_material))
            if self.kind == "irimoya":
                sill_x = (x_wall + x_edge) / 2
                parts.append(g.box(f"gable-sill-{side}", (cx + sx * sill_x, y0 + 0.1, cz),
                                   (x_edge - x_wall + 0.3, 0.2, 2 * z_half), board_material))
            d0 = self.break_d if self.kind == "irimoya" else 0.0
            ds = [d0 + (ez - d0) * i / samples for i in range(samples + 1)]
            edge = [self.long_point(d, cx + sx * x_edge, False) for d in ds]
            edge += [self.long_point(d, cx + sx * x_edge, True) for d in reversed(ds[:-1])]
            board_top = [(cx + sx * (x_edge + 0.05), p[1] + 0.05, p[2]) for p in edge]
            board_low = [(p[0], p[1] - 0.75, p[2]) for p in board_top]
            parts.append(g.thick_sheet(f"bargeboard-{side}", [board_top, board_low], (sx * 0.18, 0.0, 0.0),
                                       board_material))
            apex = self.height(ez, ex - x_edge)
            parts.append(slab(f"pendant-{side}", [(-0.5, 0.0), (0.0, -0.5), (0.5, 0.0), (0.0, 0.9)],
                              (cx + sx * (x_edge + 0.15), apex - 1.6, cz), (0.0, 0.0, 1.0), (0.0, 1.0, 0.0), 0.15,
                              board_material))
        return parts

    def rafters(self, wall: tuple[float, float], material: str, spacing: float = 0.9,
                size: tuple[float, float] = (0.16, 0.14)) -> list[g.MeshData]:
        """Rafters (垂木) under the eaves, from the wall line ``(wx, wz)`` (half sizes in plan) out to the eave."""
        cx, cz = self.centre
        ex, ez = self.eave
        wx, wz = wall
        parts: list[g.MeshData] = []
        h = size[0] / 2 + 0.01
        n = max(2, round(2 * wx / spacing))
        for north in (False, True):
            sz = 1 if north else -1
            for j in range(n + 1):
                x = cx - wx + 2 * wx * j / n
                p_in = (x, self.underside(ez - wz, x) - h, cz + sz * wz)
                p_out = (x, self.underside(0.0, x) - h, cz + sz * ez)
                parts.append(g.beam(f"rafter-{'n' if north else 's'}{j}", p_in, p_out, size[0], size[1], material))
        if self.kind == "kirizuma":
            return parts
        n = max(2, round(2 * wz / spacing))
        for east in (False, True):
            sx = 1 if east else -1
            for j in range(1, n):
                z = cz - wz + 2 * wz * j / n
                s = ez - abs(z - cz)
                p_in = (cx + sx * wx, self.height(ex - wx, s) - self.thickness - h, z)
                p_out = (cx + sx * ex, self.height(0.0, s) - self.thickness - h, z)
                parts.append(g.beam(f"rafter-{'e' if east else 'w'}{j}", p_in, p_out, size[0], size[1], material))
        return parts


# --------------------------------------------------------------------------- timber frame


def pillar(name: str, x: float, z: float, y0: float, y1: float, radius: float, material: str,
           stone: str | None = None, segments: int = 12) -> list[g.MeshData]:
    """A round pillar on a square base stone (礎石)."""
    parts = [g.cylinder(name, (x, (y0 + y1) / 2, z), radius, y1 - y0, segments, material)]
    if stone:
        parts.append(g.box(f"{name}-stone", (x, y0 + 0.1, z), (radius * 2.8, 0.24, radius * 2.8), stone))
    return parts


def bracket(name: str, x: float, y: float, z: float, outward: Sequence[tuple[float, float]], scale: float,
            material: str) -> list[g.MeshData]:
    """A bracket set (組物) on a pillar top at ``(x, y, z)``: a bearing block, an arm along the wall with three
    small blocks, and one arm per ``outward`` direction (unit (dx, dz)) reaching out under the eave."""
    s = scale
    parts = [g.box(f"{name}-block", (x, y + 0.225 * s, z), (0.9 * s, 0.45 * s, 0.9 * s), material)]
    arm_y = y + 0.45 * s + 0.175 * s
    along = [(-dz, dx) for dx, dz in outward[:1]] or [(1.0, 0.0)]
    ax, az = along[0]
    parts.append(g.box(f"{name}-arm", (x, arm_y, z), (abs(ax) * 2.4 * s + abs(az) * 0.35 * s, 0.35 * s,
                                                         abs(az) * 2.4 * s + abs(ax) * 0.35 * s), material))
    for k, t in enumerate((-0.9, 0.0, 0.9)):
        parts.append(g.box(f"{name}-small{k}", (x + ax * t * s, arm_y + 0.375 * s, z + az * t * s),
                           (0.45 * s, 0.4 * s, 0.45 * s), material))
    for k, (dx, dz) in enumerate(outward):
        reach = 1.3 * s
        cx, cz = x + dx * reach / 2, z + dz * reach / 2
        parts.append(g.box(f"{name}-out{k}", (cx, arm_y, cz), (abs(dx) * reach + abs(dz) * 0.35 * s, 0.35 * s,
                                                             abs(dz) * reach + abs(dx) * 0.35 * s), material))
        parts.append(g.box(f"{name}-tip{k}", (x + dx * reach, arm_y + 0.375 * s, z + dz * reach),
                           (0.45 * s, 0.4 * s, 0.45 * s), material))
    return parts


def railing(name: str, a: tuple[float, float], b: tuple[float, float], y: float, height: float, material: str,
            post_spacing: float = 1.8) -> list[g.MeshData]:
    """A temple railing (高欄) along X or Z from plan point ``a`` to ``b``, standing on height ``y``."""
    (ax, az), (bx, bz) = a, b
    if abs(ax - bx) > 1e-9 and abs(az - bz) > 1e-9:
        raise ValueError("railings run along X or Z")
    n = max(1, round(math.hypot(bx - ax, bz - az) / post_spacing))
    parts = [g.box(f"{name}-post{k}", (ax + (bx - ax) * k / n, y + height / 2, az + (bz - az) * k / n),
                   (0.14, height, 0.14), material) for k in range(n + 1)]
    for k, (hy, sec) in enumerate(((height, 0.12), (height * 0.55, 0.08), (0.1, 0.1))):
        parts.append(g.box(f"{name}-rail{k}", ((ax + bx) / 2, y + hy - sec / 2, (az + bz) / 2),
                           (abs(bx - ax) + sec, sec, abs(bz - az) + sec), material))
    return parts


def panel(name: str, a: tuple[float, float], b: tuple[float, float], y0: float, y1: float, thickness: float,
          material: str) -> g.MeshData:
    """A wall panel along X or Z between plan points ``a`` and ``b``."""
    (ax, az), (bx, bz) = a, b
    if abs(ax - bx) > 1e-9 and abs(az - bz) > 1e-9:
        raise ValueError("panels run along X or Z")
    return g.box(name, ((ax + bx) / 2, (y0 + y1) / 2, (az + bz) / 2),
                 (max(abs(bx - ax), thickness), y1 - y0, max(abs(bz - az), thickness)), material)


def grille(name: str, a: tuple[float, float], b: tuple[float, float], y0: float, y1: float, material: str,
           spacing: float = 0.3) -> list[g.MeshData]:
    """A screen of vertical bars in a frame (the wire screens in front of gate statues)."""
    (ax, az), (bx, bz) = a, b
    n = max(2, round(math.hypot(bx - ax, bz - az) / spacing))
    parts = [panel(f"{name}-sill", a, b, y0, y0 + 0.12, 0.14, material),
             panel(f"{name}-head", a, b, y1 - 0.12, y1, 0.14, material)]
    for k in range(1, n):
        t = k / n
        parts.append(g.box(f"{name}-bar{k}", (ax + (bx - ax) * t, (y0 + y1) / 2, az + (bz - az) * t),
                           (0.05, y1 - y0 - 0.2, 0.05), material))
    return parts


def lantern(name: str, x: float, top_y: float, z: float, height: float, radius: float, body: str, rim: str,
            metal: str, segments: int = 20) -> list[g.MeshData]:
    """A great hanging paper lantern (大提灯): a barrel of paper between black rims, a metal foot and hanger."""
    rim_h = 0.08 * height
    body_h = height - 2 * rim_h
    y0 = top_y - height
    prof = [(radius * (0.8 + 0.2 * math.sin(math.pi * i / 8)), rim_h + body_h * i / 8) for i in range(9)]
    parts = [lathe(f"{name}-paper", (x, y0, z), prof, segments, body)]
    parts.append(lathe(f"{name}-rim-top", (x, top_y - rim_h, z), [(radius * 0.84, 0.0), (radius * 0.84, rim_h),
                                                                   (radius * 0.6, rim_h)], segments, rim))
    parts.append(lathe(f"{name}-rim-foot", (x, y0, z), [(radius * 0.6, 0.0), (radius * 0.84, 0.0),
                                                         (radius * 0.84, rim_h)], segments, rim))
    parts.append(lathe(f"{name}-foot", (x, y0 - 0.06 * height, z), [(0.0, 0.0), (radius * 0.35, 0.02 * height),
                                                                     (radius * 0.6, 0.06 * height)], segments, metal))
    parts.append(g.cylinder(f"{name}-hanger", (x, top_y + 0.15, z), radius * 0.12, 0.3, 8, metal))
    return parts


def _arc_shell(name: str, cx: float, cz: float, r0: float, r1: float, y0: float, y1: float, a0: float, a1: float,
               uv_rect: tuple[float, float, float, float], material: str, depth: float = 0.03,
               segments: int = 10) -> g.MeshData:
    """A closed curved shell whose outer radius tapers from ``r0`` at ``y0`` to ``r1`` at ``y1`` over angles
    ``a0``..``a1`` (radians from south towards east), mapped to ``uv_rect`` (u0, v0, u1, v1)."""
    u0, v0, u1, v1 = uv_rect
    outer: list[g.Vec3] = []
    inner: list[g.Vec3] = []
    uv: list[tuple[float, float]] = []
    for k in range(segments + 1):
        t = k / segments
        a = a0 + (a1 - a0) * t
        sx, sz = math.sin(a), -math.cos(a)
        for y, r, v in ((y0, r0, v0), (y1, r1, v1)):
            outer.append((cx + r * sx, y, cz + r * sz))
            inner.append((cx + (r - depth) * sx, y, cz + (r - depth) * sz))
            uv.append((u0 + (u1 - u0) * t, v))
    n = len(outer)
    verts = outer + inner
    faces: list[tuple[int, ...]] = []
    for k in range(segments):
        a, b = 2 * k, 2 * (k + 1)
        faces.append((a, b, b + 1, a + 1))
        faces.append((n + a, n + a + 1, n + b + 1, n + b))
        faces.append((a, n + a, n + b, b))
        faces.append((a + 1, b + 1, n + b + 1, n + a + 1))
    last = 2 * segments
    faces.append((0, 1, n + 1, n))
    faces.append((last, n + last, n + last + 1, last + 1))
    m = g.mesh(name, verts, faces, material)
    return g.outward(g.MeshData(m.name, m.vertices, m.faces, m.material, tuple(uv + uv)))


def cyber_lantern(name: str, x: float, top_y: float, z: float, height: float, radius: float, column: int,
                  neon_a: str, neon_b: str, band_h: float = 0.8, segments: int = 20) -> list[g.MeshData]:
    """A cyberpunk giant chochin (大提灯) for Kaminarimon, Hozomon and Hondo: an internally glowing crimson body,
    glowing neon bamboo-rib hoops, high-contrast unlit cyber-kanji emblem shells on the front and back faces,
    floating holographic data rings, diagonal cyber-exoskeleton ribs, radial crown heatsink fins and hanging neon
    energy tassels."""
    from modeling.asakusa01.signage import CYBER_LANTERNS

    rim_h = 0.08 * height
    body_h = height - 2 * rim_h
    y0 = top_y - height
    y_mid = y0 + height / 2
    prof = [(radius * (0.8 + 0.2 * math.sin(math.pi * i / 8)), rim_h + body_h * i / 8) for i in range(9)]
    parts = [lathe(f"{name}-paper", (x, y0, z), prof, segments, "cyber_lantern")]
    parts.append(lathe(f"{name}-rim-top", (x, top_y - rim_h, z), [(radius * 0.86, 0.0), (radius * 0.86, rim_h),
                                                                   (radius * 0.58, rim_h)], segments, "cyber_trim"))
    parts.append(lathe(f"{name}-rim-foot", (x, y0, z), [(radius * 0.58, 0.0), (radius * 0.86, 0.0),
                                                         (radius * 0.86, rim_h)], segments, "cyber_trim"))
    parts.append(lathe(f"{name}-foot", (x, y0 - 0.06 * height, z), [(0.0, 0.0), (radius * 0.38, 0.02 * height),
                                                                     (radius * 0.62, 0.06 * height)], segments,
                       "wa_bronze"))
    parts.append(g.cylinder(f"{name}-hanger", (x, top_y + 0.16, z), radius * 0.14, 0.32, 8, "cyber_trim"))

    # Glowing neon bamboo-rib hoops along the barrel
    rib_r = 0.018 * radius
    for idx, i in enumerate((1, 2, 3, 5, 6, 7)):
        pr, py = prof[i]
        mat = neon_a if idx % 2 == 0 else neon_b
        parts.append(g.torus(f"{name}-rib-{i}", (x, y0 + py, z), pr + rib_r * 0.7, rib_r, 20, 6, mat))

    # Cyber-gold waist guard rings framing the scrolling LED waist band
    for side, dy in (("lo", -(band_h / 2 + 0.035)), ("hi", band_h / 2 + 0.035)):
        parts.append(g.torus(f"{name}-waist-{side}", (x, y_mid + dy, z), radius + 0.028, 0.022 * radius, 20, 6,
                             "led_gold"))

    # Curved cyber-kanji emblem shells on the upper belly (i=5..7) and lower belly (i=1..3), south and north faces
    front_uv = CYBER_LANTERNS.cell_uv(column, 0.02)
    back_uv = CYBER_LANTERNS.cell_uv(column + 3, 0.02)
    for tier, i0, i1 in (("up", 5, 7), ("lo", 1, 3)):
        r0, py0 = prof[i0]
        r1, py1 = prof[i1]
        for face, a0, a1, uv in (("s", -0.58, 0.58, front_uv), ("n", math.pi - 0.58, math.pi + 0.58, back_uv)):
            parts.append(_arc_shell(f"{name}-emblem-{tier}-{face}", x, z, r0 + 0.038, r1 + 0.038,
                                    y0 + py0 + 0.03, y0 + py1 - 0.03, a0, a1, uv, "cyber_emblem", depth=0.024,
                                    segments=8))

    # Floating additive holographic data halo rings outside the upper shoulder and lower hip
    for tier, i0, i1 in (("up", 6, 7), ("lo", 1, 2)):
        r0, py0 = prof[i0]
        r1, py1 = prof[i1]
        hr0, hr1 = r0 + 0.11 * radius, r1 + 0.11 * radius
        for k in (0, 1):
            parts.append(_arc_shell(f"{name}-holo-{tier}-{k}", x, z, hr0, hr1, y0 + py0 + 0.04, y0 + py1 - 0.04,
                                    math.pi * k, math.pi * (k + 1), (2.0 * k, 0.0, 2.0 * (k + 1), 1.0),
                                    "cyber_holo", depth=0.015, segments=12))

    # 4 diagonal cyber-exoskeleton ribs on the upper and lower barrel quarters (clear of waist band & emblems)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        sx, sz = math.sin(a), -math.cos(a)
        for tier, pairs in (("lo", ((0, 1), (1, 2), (2, 3))), ("up", ((5, 6), (6, 7), (7, 8)))):
            for j, (ia, ib) in enumerate(pairs):
                ra, pya = prof[ia]
                rb, pyb = prof[ib]
                pa = (x + (ra + 0.025) * sx, y0 + pya, z + (ra + 0.025) * sz)
                pb = (x + (rb + 0.025) * sx, y0 + pyb, z + (rb + 0.025) * sz)
                parts.append(g.beam(f"{name}-exo-{k}-{tier}{j}", pa, pb, 0.045 * radius, 0.035 * radius, "cyber_trim"))
                pa_led = (x + (ra + 0.052) * sx, y0 + pya, z + (ra + 0.052) * sz)
                pb_led = (x + (rb + 0.052) * sx, y0 + pyb, z + (rb + 0.052) * sz)
                parts.append(g.beam(f"{name}-exo-led-{k}-{tier}{j}", pa_led, pb_led, 0.022 * radius, 0.022 * radius,
                                    neon_a if k % 2 == 0 else neon_b))

    # Top cybernetic crown ring, 8 radial heatsink fins and 4 power conduits
    parts.append(g.torus(f"{name}-crown-led", (x, top_y - rim_h * 0.35, z), radius * 0.88, 0.026 * radius, 20, 6,
                         "led_gold"))
    for k in range(8):
        a = k * math.pi / 4
        sx, sz = math.sin(a), -math.cos(a)
        pa = (x + radius * 0.56 * sx, top_y - rim_h * 0.8, z + radius * 0.56 * sz)
        pb = (x + radius * 0.94 * sx, top_y + 0.04 * height, z + radius * 0.94 * sz)
        parts.append(g.beam(f"{name}-fin-{k}", pa, pb, 0.03 * radius, 0.07 * radius,
                            neon_a if k % 2 == 0 else neon_b))
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        sx, sz = math.sin(a), -math.cos(a)
        pa = (x + radius * 0.52 * sx, top_y - 0.02, z + radius * 0.52 * sz)
        pb = (x + radius * 0.18 * sx, top_y + 0.32, z + radius * 0.18 * sz)
        parts.append(g.beam(f"{name}-conduit-{k}", pa, pb, 0.03 * radius, 0.03 * radius, "led_gold"))

    # Bottom thruster ring, glowing plasma core and 8 hanging neon energy tassels
    parts.append(g.torus(f"{name}-foot-led", (x, y0 + rim_h * 0.3, z), radius * 0.88, 0.026 * radius, 20, 6,
                         "led_gold"))
    tassel_len = 0.10 * height
    parts.append(g.cylinder(f"{name}-core", (x, y0 - 0.06 * height - tassel_len * 0.45, z), radius * 0.14,
                            tassel_len * 0.9, 8, neon_a))
    for k in range(8):
        a = k * math.pi / 4
        tx = x + radius * 0.44 * math.sin(a)
        tz = z - radius * 0.44 * math.cos(a)
        mat = neon_a if k % 2 == 0 else neon_b
        parts.append(g.cylinder(f"{name}-tassel-{k}", (tx, y0 - 0.02 * height - tassel_len / 2, tz),
                                0.022 * radius, tassel_len, 6, mat))
    return parts
