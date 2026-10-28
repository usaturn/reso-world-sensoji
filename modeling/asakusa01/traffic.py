"""Sector ``traffic``: the sky traffic of Spec 5.1-2 and 6.5 (stage 6; wave 3: B3's Meshy shapes, Spec 6.6).

* ``airlane-tree-low`` / ``-high``: rings of air cars round the Sky Tree's trunk, one turning each way, above the
  Hozomon's shoulder as seen from V2. They are 1.4 km away, so their cars are twice the size and cut down hardest.
* ``airlane-ring-in`` / ``-out``: a two-way ring of air cars round the whole site, 100 m up. Its north arc
  crosses the sky over the Hondo in front of the Sky Tree (V2); its south arc flies among Mayoigamori's tree crowns
  (V6; r12: the forest stands round it, shortened under it, so the cars pass in and out of sight).
* ``skydrone-NN``: advertising drones with an LED panel below, drifting by the signs (the gates' fronts, over
  Nakamise, in the precinct). #288: the panel's screen is an AR advert device (``drone_screen``) in its frame.

A lane is a hub on its axis with no mesh of its own; the unified manifest spins the hub with a Spinner and its cars
are its children. A drone's hub is a pivot ``HANG`` above the drone; a Wiggler sways it there, and the drone and its
panel hang from it (``drivers``). Cars and drones are copies of B3's Meshy assets cut down to ``tris`` triangles by
the sector build, so every copy of one asset at one cut shares a mesh, and the unified manifest shares it in
Resonite too (Spec 6.6). Wave 1's provisional shapes (``skylane-*``, ``drone-NN``) are gone under their own names.
"""
from __future__ import annotations

import math
import random
from typing import Any

from modeling.asakusa01 import SEED, props
from modeling.asakusa01 import geometry as g
from modeling.asakusa01.ar_screens import Screen, device, two_sided
from modeling.asakusa01.layout import AIR_CAR as CAR
from modeling.asakusa01.layout import AIR_LANE_SWAY, air_lane_centre
from modeling.asakusa01.layout import (
    AIR_LANES as LANES,  # r12: the lanes are laid out with the forest
)
from modeling.asakusa01.sectors import register

DRONE = "drone"                  # B3's Meshy asset (assets/meshy/drone/), like the air car; their noses point -Z
DRONE_TRIS = 2000
HANG = 1.0                       # the drone's middle hangs this far below its pivot, so the Wiggler swings it about
HANGER = 0.12                    # from the drone's feet to the top of its panel
PANEL = (1.125, 0.5625, 0.04)    # 2:1 creative frames; preserve the original height
# name, pivot: by the Kaminarimon's front, over Nakamise, by the Hozomon's front, in the precinct
DRONES = (
    ("skydrone-01", (-5.0, 11.5, 2.0)),
    ("skydrone-02", (5.5, 9.5, 1.0)),
    ("skydrone-03", (-4.0, 14.5, 27.0)),
    ("skydrone-04", (4.5, 16.0, 46.0)),
    ("skydrone-05", (-4.5, 15.0, 64.0)),
    ("skydrone-06", (-7.0, 22.0, 88.5)),
    ("skydrone-07", (8.0, 18.5, 88.5)),
    ("skydrone-08", (-6.5, 26.0, 115.0)),
)
WIGGLE_SPEED = (0.35, 0.25, 0.3)
WIGGLE_MAGNITUDE = (8.0, 25.0, 8.0)     # degrees about each axis


def _rng(name: str) -> random.Random:
    return random.Random(f"{SEED}:traffic:{name}")


def meshy_bounds(asset: str) -> tuple[g.Vec3, g.Vec3]:
    """A Meshy asset's bounds at scale 1 in Resonite coordinates (``props.model`` reads B3's ``meta.json``)."""
    m = props.model(asset)
    return m["lo"], m["hi"]


def meshy(kind: str, name: str, asset: str, at: g.Vec3, facing: float, scale: float, triangles: int,
          parent: str) -> g.Assembly:
    """A copy of a Meshy asset with its bottom centre at ``at``, its front turned to the bearing ``facing`` (clockwise
    from north), scaled, cut down to ``triangles`` and hung on ``parent``. ``build.py`` puts the model in from
    ``meta["meshy"]`` (the form of B4's props); the part is only the box of the copy's bounds, for the checks."""
    lo, hi = meshy_bounds(asset)
    box = g.box(f"{name}-proxy", [(lo[i] + hi[i]) / 2 * scale for i in range(3)],
                [(hi[i] - lo[i]) * scale for i in range(3)], "rail")
    at = (round(at[0], 4), round(at[1], 4), round(at[2], 4))
    return g.Assembly(kind, name, "traffic", at, [g.transformed(box, math.radians(facing) + math.pi, (0.0, 0.0, 0.0))],
                      {"meshy": {"asset": asset, "position": list(at), "facing": round(facing % 360.0, 4),
                                 "scale": scale, "triangles": triangles}, "parent": parent})


def hub(kind: str, name: str, at: g.Vec3) -> g.Assembly:
    """A slot with no mesh (an Empty in the sector build) for a driver to turn, its children turning with it."""
    return g.Assembly(kind, name, "traffic", at, [], {"empty": True})


def lane_centre(data: dict[str, Any], centre: str) -> g.Vec3:
    """A lane's axis on the ground: the Sky Tree's position, or the ring's centre on the site ground."""
    return air_lane_centre(data["backdrop"], centre)


def lane(name: str, axis: g.Vec3, radius: float, count: int, scale: float, tris: int,
         speed: float) -> list[g.Assembly]:
    """The lane's hub on ``axis`` and ``count`` cars round it, unevenly spaced, nose first for the lane's turn."""
    rng = _rng(name)
    step = 360.0 / count
    out = [hub("airlane", name, axis)]
    for k in range(count):
        phi = math.radians(k * step + rng.uniform(-0.3, 0.3) * step)
        facing = math.degrees(phi) + math.copysign(90.0, speed)     # the bearing of the velocity at bearing phi
        at = (axis[0] + radius * math.sin(phi), axis[1] + rng.uniform(-AIR_LANE_SWAY, AIR_LANE_SWAY),
              axis[2] + radius * math.cos(phi))
        out.append(meshy("aircar", f"{name}-{k:02d}", CAR, at, facing, scale, tris, name))
    return out


def _panel_y() -> tuple[float, float]:
    """Heights below the pivot of the drone's feet and of the middle of its panel."""
    lo, hi = meshy_bounds(DRONE)
    feet = -HANG - (hi[1] - lo[1]) / 2
    return feet, feet - HANGER - PANEL[1] / 2


def drone(name: str, pivot: g.Vec3) -> list[g.Assembly]:
    """A pivot hub, the Meshy drone hanging with its middle ``HANG`` below it and an LED panel's frame under the
    drone; the panel's screen is an AR device (``drone_screen``)."""
    feet, centre_y = _panel_y()
    parts = [g.box(f"{name}-hanger", (0.0, feet - HANGER / 2, 0.0), (0.03, HANGER, 0.03), "rail")]
    # Keep the full artwork visible: the opaque frame sits outside the display rectangle.
    rim = 0.008
    for side in (-1, 1):
        parts.append(g.box(f"{name}-rail-x{side}", (side * (PANEL[0] + rim) / 2, centre_y, 0.0),
                           (rim, PANEL[1] + 2 * rim, PANEL[2] + 0.002), "rail"))
        parts.append(g.box(f"{name}-rail-y{side}", (0.0, centre_y + side * (PANEL[1] + rim) / 2, 0.0),
                           (PANEL[0], rim, PANEL[2] + 0.002), "rail"))
    return [hub("drone", name, pivot),
            meshy("drone-body", f"{name}-body", DRONE, (pivot[0], pivot[1] + feet, pivot[2]), 180.0, 1.0, DRONE_TRIS,
                  name),
            g.Assembly("drone-panel", f"{name}-panel", "traffic", pivot, parts, {"parent": name})]


@register("traffic")
def traffic_assemblies(data: dict[str, Any]) -> list[g.Assembly]:
    out = []
    for name, centre, radius, height, count, scale, tris, speed in LANES:
        cx, cy, cz = lane_centre(data, centre)
        out += lane(name, (cx, cy + height, cz), radius, count, scale, tris, speed)
    for name, pivot in DRONES:
        out += drone(name, pivot)
    return out


def drone_screen(name: str) -> Screen:
    """The AR advert device of a drone's panel (#288; a child of ``<name>-panel``, round the pivot): a face to the
    north and one to the south, where the old board's front and back stood inside the panel's frame."""
    _, centre_y = _panel_y()
    return device(f"drone-{name.removeprefix('skydrone-')}", "drone", f"{name}-panel",
                  two_sided((0.0, centre_y, PANEL[2] / 2), 0.0, PANEL[2]), PANEL[0], PANEL[1])


def drivers() -> list[dict[str, Any]]:
    """The drive of every traffic hub for ``pipeline.attach_drivers``: a Spinner per lane, a Wiggler per drone."""
    out: list[dict[str, Any]] = [{"owner": name, "kind": "spin", "speed": [0.0, speed, 0.0]}
                                 for name, *_, speed in LANES]
    for name, _ in DRONES:
        rng = _rng(f"wiggle-{name}")
        out.append({"owner": name, "kind": "wiggle", "speed": list(WIGGLE_SPEED), "magnitude": list(WIGGLE_MAGNITUDE),
                    "seed": [round(rng.uniform(0.0, 100.0), 3) for _ in range(3)]})
    return out
