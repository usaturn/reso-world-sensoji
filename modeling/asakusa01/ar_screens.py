"""The faces of the AR advert devices (#288, Spec 2, 4, 5) — the pure-Python half.

A device is one playback state shown on one or more faces: a Slot at ``origin`` under its ``parent`` (an object the
Blender build keeps, or the backdrop's sector Slot), one ``QuadMesh`` of ``width`` x ``height``, and a child Slot per
face at ``Face.centre`` turned by ``face_rotation``. The faces stand where the old advert boards (``signage.board``)
showed their fronts, in the coordinates the boards were built in: every object Slot sits at identity under its sector
and the root, but for a drone's panel, which hangs round its Wiggler's pivot (``traffic.drone``) as the board did.
The Blender build no longer makes the boards (Spec 4.1).

Each sector places its own devices next to what it builds round them (``signage.shutter_screens``, ``billboard_screen``,
``hozomon.sponsor_screens``, ``traffic.drone_screen``, ``riverside.adship_screen``, ``buoy_screen``,
``backdrop.rokku_screen``, ``sky_screen``); ``screens`` collects them in the DisplayID order of Spec 5.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

Vec3 = tuple[float, float, float]

# Which local Z the visible side of a Resonite ``QuadMesh`` faces. slum02's adverts are QuadMesh face Slots checked in
# the world (slum02 ``postprocess.ad_sprite_slots``): a wall advert's facing is local +Z at its layout yaw (``layout._ads``
# and ``_front_reach`` take (sin yaw, cos yaw) as the way it looks out of the wall), and its front quad is turned to
# ``yaw + 180`` ("A QuadMesh shows its face towards its local -Z"), as are its sign quads. So -1.0. The quad's U runs
# along its local +X, which a viewer of that side has on the right. Task 7's prototype checks it again by capture.
QUAD_FRONT = -1.0
# The QuadMesh's corners at UV (0, 0), (1, 0), (1, 1), (0, 1), in units of its Size (U along +X, V along +Y).
QUAD_UV_CORNERS = ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5))
SKY_SPIN = 9.0              # degrees per second about +Y: a sky advert turns once in 40 s (Spec 4.5)


@dataclass(frozen=True)
class Face:
    centre: Vec3            # the face centre, relative to the screen's origin (in the parent's axes)
    yaw: float              # signage.board's yaw of the face's front (degrees, clockwise from north)


@dataclass(frozen=True)
class Screen:
    key: str                # stable device key (e.g. shutter-nakamise-w3-0, billboard-back-w2, sponsor-0,
                            # rokku-1, drone-01, adship, buoy-1, sky-ring-a-019)
    group: str              # shutter | billboard | sponsor | rokku | drone | adship | buoy | sky
    parent: str             # slot name of an object that the build keeps (the device's parent)
    origin: Vec3            # the device slot's position in the parent's frame (the spin axis for "sky")
    width: float
    height: float
    faces: tuple[Face, ...]
    spin: float = 0.0       # degrees per second about +Y ("sky" only, SKY_SPIN)


def normal(yaw: float) -> Vec3:
    """The way a front at ``yaw`` looks (``signage.board``'s local +Z turned by the yaw)."""
    a = math.radians(yaw)
    return (math.sin(a), 0.0, math.cos(a))


def single(centre: Vec3, yaw: float) -> tuple[Vec3, tuple[Face, ...]]:
    """A front-only device whose face is a board's front at ``centre``: its origin and faces."""
    return centre, (Face((0.0, 0.0, 0.0), yaw),)


def two_sided(front: Vec3, yaw: float, depth: float) -> tuple[Vec3, tuple[Face, ...]]:
    """A device seen from both sides, in place of a board of ``depth`` whose front is at ``front``: the front face
    there and a back face turned half round on the board's back, the origin halfway between them."""
    n = normal(yaw)
    origin = tuple(front[i] - n[i] * depth / 2 for i in range(3))
    half = tuple(n[i] * depth / 2 for i in range(3))
    return origin, (Face(half, yaw), Face(tuple(0.0 - c for c in half), (yaw + 180.0) % 360.0))  # type: ignore[arg-type]


def device(key: str, group: str, parent: str, placed: tuple[Vec3, tuple[Face, ...]], width: float, height: float,
           spin: float = 0.0) -> Screen:
    """A ``Screen`` from the (origin, faces) of ``single`` or ``two_sided``."""
    origin, faces = placed
    return Screen(key, group, parent, origin, width, height, faces, spin)


def face_rotation(face: Face) -> tuple[float, float, float, float]:
    """The face Slot's rotation (x, y, z, w): about +Y, so the QuadMesh's visible side looks out of the face's front."""
    turn = (face.yaw + (180.0 if QUAD_FRONT < 0 else 0.0)) % 360.0
    half = math.radians(turn) / 2
    return (0.0, math.sin(half), 0.0, math.cos(half))


def _rotate(q: tuple[float, float, float, float], v: Vec3) -> Vec3:
    """``v`` turned by the unit quaternion ``q`` (x, y, z, w)."""
    x, y, z, w = q
    # v' = v + 2 w (q_v x v) + 2 q_v x (q_v x v)
    tx, ty, tz = 2 * (y * v[2] - z * v[1]), 2 * (z * v[0] - x * v[2]), 2 * (x * v[1] - y * v[0])
    return (v[0] + w * tx + (y * tz - z * ty), v[1] + w * ty + (z * tx - x * tz), v[2] + w * tz + (x * ty - y * tx))


def face_corners(screen: Screen, face: Face) -> list[Vec3]:
    """The QuadMesh's corners at UV (0, 0), (1, 0), (1, 1), (0, 1) in the parent's frame: bottom-left, bottom-right,
    top-right, top-left as seen from the front when the face reads left to right."""
    q = face_rotation(face)
    out = []
    for u, v in QUAD_UV_CORNERS:
        r = _rotate(q, (u * screen.width, v * screen.height, 0.0))
        out.append(tuple(screen.origin[i] + face.centre[i] + r[i] for i in range(3)))
    return out  # type: ignore[return-value]


def screens(layout: dict[str, Any] | None = None) -> list[Screen]:
    """All the devices, in Spec 5's DisplayID order: the shutters (``signage.SHUTTER_ADS``), the billboards
    (``signage.BILLBOARDS``), the sponsors, the Rokku rooftops, the drones, the advert ship, the buoys, the sky."""
    from modeling.asakusa01 import backdrop, hozomon, riverside, signage, traffic
    from modeling.asakusa01.layout import build_layout
    from modeling.asakusa01.nakamise import shop_row

    data = layout if layout is not None else build_layout()
    masses = {m["id"]: m for m in data["masses"]}
    shutters: dict[str, Screen] = {}
    for m in (m for m in data["masses"] if m["kind"] == "shop-row"):
        bays: list[tuple[float, float, bool]] = []
        shop_row(m, bays)
        shutters |= {s.key: s for s in signage.shutter_screens(m["id"].replace("shops-", "nakamise-"), m, bays)}
    order = [signage.shutter_key(row, k) for row, k in signage.SHUTTER_ADS]
    if set(order) != set(shutters):             # a closed shutter left bare, or an entry on an open shop
        raise ValueError(f"closed shutters {sorted(shutters)} differ from SHUTTER_ADS {order}")
    out = [shutters[key] for key in order]
    out += [signage.billboard_screen(f"bldg-{mid}", masses[mid]) for mid in signage.BILLBOARDS]
    out += hozomon.sponsor_screens(masses["gate-hozomon"])
    out += backdrop.rokku_screens(data)
    out += [traffic.drone_screen(name) for name, _ in traffic.DRONES]
    out += riverside.river_screens()
    return out + backdrop.sky_screens(data)
