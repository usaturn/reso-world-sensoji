"""Sector ``riverside``: ground ring, river water, levee and the site ground slab (Spec 4.1, 4.3), the camera poles
on the levee (stage 4a) and the advert ship and buoys on the river (Spec 5.2; stage 6, C3)."""
from __future__ import annotations

import math
from typing import Any

from modeling.asakusa01 import fittings, signage
from modeling.asakusa01 import geometry as g
from modeling.asakusa01.layout import (GROUND_RADIUS, RIVER_HALF_X, RIVER_Z, WATER_LIFT, ring_height)
from modeling.asakusa01.sectors import register

RING_SEGMENTS = 64
RING_RADII = (300.0, 600.0, 1200.0, GROUND_RADIUS)
WATER_COLUMNS = 24


def _up(face: tuple[int, ...], verts: list[g.Vec3]) -> tuple[int, ...]:
    """Flip a face so its normal points up (+Y); single-sided ground sheets are seen from above."""
    return face if g.face_normal([verts[i] for i in face])[1] > 0 else tuple(reversed(face))


def _rect_loop(lo: list[float], hi: list[float], n: int) -> list[tuple[float, float]]:
    w, d = hi[0] - lo[0], hi[2] - lo[2]
    per = 2 * (w + d)
    pts = []
    for k in range(n):
        s = per * k / n
        if s < w:
            pts.append((lo[0] + s, lo[2]))
        elif s < w + d:
            pts.append((hi[0], lo[2] + s - w))
        elif s < 2 * w + d:
            pts.append((hi[0] - (s - w - d), hi[2]))
        else:
            pts.append((lo[0], hi[2] - (s - 2 * w - d)))
    return pts


def ring_parts(data: dict[str, Any]) -> list[g.MeshData]:
    sg = data["site_ground"]
    loops = [_rect_loop(sg["min"], sg["max"], RING_SEGMENTS)]
    for r in RING_RADII:
        loops.append([(r * math.cos(math.atan2(z, x)), r * math.sin(math.atan2(z, x))) for x, z in loops[0]])
    verts = [(x, ring_height(math.hypot(x, z)), z) for loop in loops for x, z in loop]
    faces = []
    n = RING_SEGMENTS
    for j in range(len(loops) - 1):
        for k in range(n):
            q = (j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k)
            faces.append(_up(q, verts))
    return [g.mesh("ground-ring", verts, faces, "ground")]


def water_parts(data: dict[str, Any]) -> list[g.MeshData]:
    xs = [-RIVER_HALF_X + 2 * RIVER_HALF_X * i / WATER_COLUMNS for i in range(WATER_COLUMNS + 1)]
    zs = [RIVER_Z[0], (RIVER_Z[0] + RIVER_Z[1]) / 2, RIVER_Z[1]]
    verts = [(x, ring_height(math.hypot(x, z)) + WATER_LIFT, z) for z in zs for x in xs]
    m = len(xs)
    faces = [_up((j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i), verts)
             for j in range(len(zs) - 1) for i in range(m - 1)]
    return [g.mesh("river-water", verts, faces, "water")]


def _solid(b: dict[str, Any], material: str) -> g.MeshData:
    return g.box(b["id"], [(b["min"][i] + b["max"][i]) / 2 for i in range(3)],
                 [b["max"][i] - b["min"][i] for i in range(3)], material)


def levee_parts(data: dict[str, Any]) -> list[g.MeshData]:
    lv = data["levee"]
    parts = [_solid(lv["body"], "levee"), _solid(lv["parapet"], "levee")]
    parts += [_solid(t, "levee") for t in lv["treads"]]
    parts += [_solid(b, "rail") for b in lv["barriers"]]
    return parts


def _assembly(name: str, parts: list[g.MeshData], **meta: Any) -> g.Assembly:
    return g.Assembly("riverside", name, "riverside", (0.0, 0.0, 0.0), parts, meta)


LEVEE_CAMERAS = (("w", -22.0), ("e", 22.0))        # poles on the river parapet, watching the river (stage 4a)
POLE_H = 3.6


def camera_pole(x: float, y: float, z: float) -> list[g.MeshData]:
    """A camera pole standing at (x, y, z), the camera facing south over the river."""
    pole = [g.cylinder("pole", (x, y + POLE_H / 2, z), 0.08, POLE_H, 10, "bldg_metal"),
            g.box("pole-cap", (x, y + POLE_H + 0.03, z), (0.2, 0.06, 0.2), "bldg_metal")]
    return pole + fittings.placed(fittings.camera(180.0, 20.0, arm=0.25), (x, y + POLE_H - 0.2, z - 0.08))


def camera_poles(data: dict[str, Any]) -> list[g.Assembly]:
    lo, hi = data["levee"]["parapet"]["min"], data["levee"]["parapet"]["max"]
    return [_assembly(f"levee-camera-{side}", camera_pole(x, hi[1], (lo[2] + hi[2]) / 2)) for side, x in LEVEE_CAMERAS]


# --------------------------------------------------------------------------- river adverts (stage 6)
#
# Spec 5.2: advert buoys and an advert ship carrying an LED screen float on the river in front of the levee. They
# keep RIVER_CLEAR metres south of the parapet (nothing leans on the rail or reaches the steps); the ship lies west of
# the middle of V6, and from V6 they hide at most a tenth of the slum across the river (tests/test_riverside.py). Every
# screen shows a river sprite advert (``signs.RIVER_ADS``) on faces mapping the whole 0..1 UV range, and is a child of
# its hull or float (Spec 6.2).

RIVER_CLEAR = 5.0                  # the adverts stay this far south of the parapet's river face
ADSHIP = ("river-adship", -24.0, -44.0)                   # name, centre x, centre z; the bow points east
HULL_LENGTH, HULL_BEAM, HULL_DRAFT, HULL_FREEBOARD = 22.0, 6.0, 0.8, 0.9
SHIP_SCREEN = (12.0, 3.0, 1.3)     # width, height (4:1, one frame of the wide sprite), bottom above the deck
BUOYS = (("river-buoy-1", -33.0, -27.0), ("river-buoy-2", -11.0, -25.0), ("river-buoy-3", 11.0, -27.0),
         ("river-buoy-4", 33.0, -25.0))
BUOY_RADIUS, BUOY_DRAFT, BUOY_FREEBOARD = 0.9, 0.5, 0.45
BUOY_SCREEN = (1.1, 0.85)          # side of each square face, bottom above the water
SCREEN_PROUD = 0.02                # a screen's front stands this far out of its cabinet


def water_level(x: float, z: float) -> float:
    return ring_height(math.hypot(x, z)) + WATER_LIFT


def _box(name: str, lo: g.Vec3, hi: g.Vec3, material: str) -> g.MeshData:
    return g.box(name, [(lo[i] + hi[i]) / 2 for i in range(3)], [hi[i] - lo[i] for i in range(3)], material)


def _hull_outline(x: float, z: float, grow: float = 0.0) -> list[tuple[float, float]]:
    """The hull in plan: a square stern to the west, a pointed bow to the east; ``grow`` widens it all round."""
    h, b = HULL_LENGTH / 2 + grow, HULL_BEAM / 2 + grow
    return [(x - h, z - b), (x + h - 4.0, z - b), (x + h - 1.0, z - b / 2), (x + h, z), (x + h - 1.0, z + b / 2),
            (x + h - 4.0, z + b), (x - h, z + b)]


def adship_parts(x: float, z: float) -> list[g.MeshData]:
    w = water_level(x, z)
    deck = w + HULL_FREEBOARD
    h, b = HULL_LENGTH / 2, HULL_BEAM / 2
    sw, sh, lift = SHIP_SCREEN
    parts = [g.fan_prism("hull", _hull_outline(x, z), w - HULL_DRAFT, deck, "rail"),
             g.fan_prism("stripe", _hull_outline(x, z, 0.03), deck - 0.3, deck - 0.12, "cam_body")]
    for side, sz in (("n", z + b - 0.15), ("s", z - b + 0.15)):            # LED lines and rails along the sides
        parts.append(_box(f"led-{side}", (x - h + 0.5, deck, sz - 0.05), (x + h - 4.5, deck + 0.08, sz + 0.05), "led"))
        parts.append(_box(f"rail-{side}", (x - h + 4.0, deck + 0.95, sz - 0.03), (x + h - 4.5, deck + 1.0, sz + 0.03),
                          "far_plant"))
        for k in range(8):
            px = x - h + 4.0 + k * (HULL_LENGTH - 8.5) / 7
            parts.append(_box(f"stanchion-{side}-{k}", (px - 0.025, deck, sz - 0.025),
                              (px + 0.025, deck + 0.96, sz + 0.025), "far_plant"))
    # The screen's cabinet on two legs amidships, braced to the deck behind it; the screen faces north (the levee).
    top = deck + lift + sh
    parts.append(_box("cabinet", (x - sw / 2 - 0.2, deck + lift - 0.2, z - 0.25),
                      (x + sw / 2 + 0.2, top + 0.2, z + 0.25), "far_plant"))
    for side, lx in (("w", x - sw / 2 + 0.6), ("e", x + sw / 2 - 0.6)):
        parts.append(_box(f"leg-{side}", (lx - 0.15, deck - 0.02, z - 0.15), (lx + 0.15, deck + lift - 0.18, z + 0.15),
                          "far_plant"))
        parts.append(g.beam(f"brace-{side}", (lx, deck, z - 2.2), (lx, top, z - 0.26), 0.12, 0.12, "far_plant"))
    # The wheelhouse at the stern, with a band of windows, a roof and a mast with a red light.
    cx = x - h + 2.0
    parts += [_box("wheelhouse", (cx - 1.5, deck - 0.02, z - 2.0), (cx + 1.5, deck + 2.4, z + 2.0), "cam_body"),
              _box("windows", (cx - 1.52, deck + 1.3, z - 2.02), (cx + 1.52, deck + 2.0, z + 2.02), "bldg_glass"),
              _box("roof", (cx - 1.7, deck + 2.38, z - 2.2), (cx + 1.7, deck + 2.53, z + 2.2), "far_plant"),
              g.cylinder("mast", (cx, deck + 3.75, z), 0.06, 2.45, 8, "far_plant"),
              _box("mast-light", (cx - 0.1, deck + 4.95, z - 0.1), (cx + 0.1, deck + 5.15, z + 0.1), "neon_red")]
    return parts


def adship_screen(x: float, z: float) -> list[g.MeshData]:
    sw, sh, lift = SHIP_SCREEN
    centre = (x, water_level(x, z) + HULL_FREEBOARD + lift + sh / 2, z + 0.25 + SCREEN_PROUD)
    return [signage.board("screen", centre, sw, sh, 0.0, (0.0, 0.0, 1.0, 1.0), "ad_river_wide",
                          depth=SCREEN_PROUD + 0.01)]


def buoy_parts(x: float, z: float) -> list[g.MeshData]:
    w = water_level(x, z)
    side, lift = BUOY_SCREEN
    top = w + lift + side
    parts = [g.cylinder("float", (x, w + (BUOY_FREEBOARD - BUOY_DRAFT) / 2, z), BUOY_RADIUS,
                        BUOY_FREEBOARD + BUOY_DRAFT, 16, "crane"),
             g.cylinder("fender", (x, w + 0.33, z), BUOY_RADIUS + 0.05, 0.12, 16, "rail"),
             _box("cabinet", (x - side / 2 - 0.05, w + lift - 0.05, z - side / 2 - 0.05),
                  (x + side / 2 + 0.05, top + 0.05, z + side / 2 + 0.05), "far_plant"),
             g.cylinder("beacon", (x, top + 0.17, z), 0.1, 0.24, 10, "neon_red")]
    for k, (dx, dz) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        px, pz = x + dx * side * 0.4, z + dz * side * 0.4
        parts.append(_box(f"post-{k}", (px - 0.04, w + BUOY_FREEBOARD - 0.02, pz - 0.04),
                          (px + 0.04, w + lift - 0.03, pz + 0.04), "far_plant"))
    return parts


def buoy_screen(x: float, z: float) -> list[g.MeshData]:
    side, lift = BUOY_SCREEN
    y = water_level(x, z) + lift + side / 2
    out = side / 2 + 0.05 + SCREEN_PROUD
    return [signage.board(f"screen-{facing}",
                          (x + out * math.sin(math.radians(yaw)), y, z + out * math.cos(math.radians(yaw))),
                          side, side, yaw, (0.0, 0.0, 1.0, 1.0), "ad_river_square", depth=SCREEN_PROUD + 0.01)
            for facing, yaw in (("n", 0.0), ("e", 90.0), ("s", 180.0), ("w", 270.0))]


def river_adverts(data: dict[str, Any]) -> list[g.Assembly]:
    name, x, z = ADSHIP
    out = [_assembly(name, adship_parts(x, z)), _assembly(f"{name}-screen", adship_screen(x, z), parent=name)]
    for name, x, z in BUOYS:
        out += [_assembly(name, buoy_parts(x, z)), _assembly(f"{name}-screen", buoy_screen(x, z), parent=name)]
    return out


@register("riverside")
def riverside_assemblies(data: dict[str, Any]) -> list[g.Assembly]:
    return [*camera_poles(data),
        _assembly("ground-ring", ring_parts(data)),
        _assembly("river-water", water_parts(data)),
        _assembly("levee", levee_parts(data)),
        _assembly("site-ground", [_solid({"id": "site-ground", **data["site_ground"]}, "wa_paving")]),
        *river_adverts(data),
    ]
