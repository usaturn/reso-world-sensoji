"""Technology fittings on the Japanese buildings (Spec 5.1-3, 5.2; stage 4a).

Each fitting is its own object and a child of the building it hangs on (Spec 6.2: signs and lights are
children of their owner from the start), named ``<owner>-<what>`` and carrying ``meta["parent"]``. Like every
object here its origin is the world origin and its parts are in world coordinates:

* ``<owner>-leds``: an LED line along the lower edge of every eave, traced from the roof slope panels
  (the slope UVs put V = 0 on the eave row, see ``wa.Roof.slope_uv``).
* ``<owner>-camera-<k>``: a surveillance camera on a wall plate.
* ``<owner>-cables``: cable bundles wound up pillars.
* ``gojunoto-antenna``: dishes and rods round the pagoda's finial (the spire doubles as an antenna mast).
"""
from __future__ import annotations

import math
from collections.abc import Sequence

from modeling.asakusa01 import geometry as g

LED_RADIUS = 0.05
CABLE_RADIUS = 0.035


def eave_line(panel: g.MeshData) -> list[g.Vec3]:
    """The lower eave edge of a roof slope panel: its V = 0 vertices, the lower of each pair, ordered along U."""
    if panel.uv is None:
        raise ValueError(f"{panel.name} has no slope UVs")
    low: dict[float, g.Vec3] = {}
    for v, (u, w) in zip(panel.vertices, panel.uv):
        if abs(w) < 1e-9:
            key = round(u, 6)
            if key not in low or v[1] < low[key][1]:
                low[key] = v
    return [low[k] for k in sorted(low)]


def eave_leds(parts: Sequence[g.MeshData], material: str, prefixes: tuple[str, ...] = ("roof-",),
              drop: float = 0.06) -> list[g.MeshData]:
    """An LED tube just under the eave edge of every slope panel named with one of ``prefixes`` (roof slopes
    and the shops' pent roofs carry slope UVs with V = 0 on the eave)."""
    out = []
    for k, p in enumerate(q for q in parts if q.name.startswith(prefixes) and q.uv is not None):
        line = [(v[0], v[1] - drop, v[2]) for v in eave_line(p)]
        out.append(g.outward(g.tube(f"led-{k}", line, LED_RADIUS, 6, material)))
    return out


def camera(yaw_deg: float, pitch_deg: float = 20.0, arm: float = 0.35) -> list[g.MeshData]:
    """A camera on a wall plate, in local coordinates with the plate at the origin, looking along ``yaw``
    (degrees clockwise from north, like the layout cameras) and down by ``pitch``."""
    local = [g.box("plate", (0.0, 0.0, 0.02), (0.18, 0.24, 0.04), "cam_body"),
             g.box("arm", (0.0, 0.0, arm / 2), (0.05, 0.05, arm), "bldg_metal"),
             g.box("body", (0.0, -0.02, arm + 0.12), (0.16, 0.14, 0.36), "cam_body"),
             g.box("hood", (0.0, 0.06, arm + 0.16), (0.2, 0.03, 0.42), "cam_body"),
             g.cylinder("lens", (0.0, -0.02, arm + 0.31), 0.045, 0.04, 12, "bldg_glass", axis="Z"),
             g.cylinder("eye", (0.0, -0.02, arm + 0.33), 0.012, 0.01, 8, "neon_red", axis="Z")]
    rx, ry = math.radians(pitch_deg), math.radians(yaw_deg)
    return [g.outward(g.transformed_xyz(p, rx, ry, 0.0, (0.0, 0.0, 0.0))) for p in local]


def cable_wrap(name: str, x: float, z: float, y0: float, y1: float, radius: float, turns: float, phase: float,
               sweep: tuple[float, float], material: str = "cable") -> g.MeshData:
    """One cable climbing a round pillar of ``radius`` from ``y0`` to ``y1``, swinging ``turns`` times back and
    forth across ``sweep`` (bearings in degrees, clockwise from north) — the open side of a pillar that walls
    or screens meet, so the cable never passes through them."""
    steps = max(8, round(turns * 24))
    r = radius + CABLE_RADIUS
    lo, hi = (math.radians(a) for a in sweep)
    pts = []
    for k in range(steps + 1):
        t = k / steps
        a = lo + (hi - lo) * 0.5 * (1.0 - math.cos(math.tau * turns * t + phase))
        pts.append((x + r * math.sin(a), y0 + (y1 - y0) * t, z + r * math.cos(a)))
    return g.outward(g.tube(name, pts, CABLE_RADIUS, 6, material))


# The pagoda's antenna (stage 4a). Stage 7 (stage 4a M-5): the dishes and rods could not be read from V5, 40 m off and
# 50 m below, so the dishes are 1.5 m across on longer arms and the rods carry red aviation lights.
DISH_R, ARM = 0.75, 1.6
ROD, BEACON = 4.5, 0.2


def antenna(cx: float, y: float, cz: float) -> list[g.MeshData]:
    """Dishes on a collar round the pagoda's spire just under its rings, and whip rods with an aviation light on
    the finial base's corners; ``y`` is the top of the roof (the finial's foot, ``precinct.finial``)."""
    collar = y + 2.6                                    # between the inverted bowl (top y + 2.1) and the first ring
    parts = [g.cylinder("collar", (cx, collar, cz), 0.3, 0.3, 12, "bldg_metal")]
    for k, yaw in enumerate((30.0, 150.0, 270.0)):
        a = math.radians(yaw)
        arm_end = (cx + ARM * math.sin(a), collar, cz + ARM * math.cos(a))
        parts.append(g.outward(g.pipe(f"arm-{k}", (cx, collar, cz), arm_end, 0.04, "bldg_metal")))
        dish = g.cylinder(f"dish-{k}", (0.0, 0.0, 0.0), DISH_R, 0.08, 20, "cam_body", axis="Z")
        parts.append(g.outward(g.transformed_xyz(dish, math.radians(-15.0), a, 0.0, arm_end)))
    for k, (sx, sz) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):   # outside the bowl and the rings
        base = (cx + 0.75 * sx, y + 0.8, cz + 0.75 * sz)
        tip = (base[0], base[1] + ROD, base[2])
        parts.append(g.outward(g.pipe(f"rod-{k}", base, tip, 0.04, "bldg_metal")))
        parts.append(g.box(f"beacon-{k}", (tip[0] + 0.05 * sx, tip[1] + BEACON / 2, tip[2] + 0.05 * sz),
                           (BEACON,) * 3, "neon_red"))
    return parts


def placed(parts: Sequence[g.MeshData], at: Sequence[float]) -> list[g.MeshData]:
    """Parts moved by ``at`` (a camera's local parts onto its mount)."""
    return [g.transformed(p, 0.0, at) for p in parts]
