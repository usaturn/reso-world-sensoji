"""Sector ``traffic``: the sky traffic of Spec 5.1-2 and 6.5 (stage 6; wave 3: B3's Meshy shapes, Spec 6.6).

* ``airlane-tree-low`` / ``-high``: rings of air cars round the Sky Tree's trunk, one turning each way, above the
  Hozomon's shoulder as seen from V2. They are 1.4 km away, so their cars are twice the size and cut down hardest.
* ``airlane-ring-in`` / ``-out``: a two-way ring of air cars round the whole site, 100 m up. Its north arc
  crosses the sky over the Hondo in front of the Sky Tree (V2), its south arc the sky over the slum (V6).
* ``skydrone-NN``: advertising drones with an LED panel below, drifting by the signs (the gates' fronts, over
  Nakamise, in the precinct).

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

from modeling.asakusa01 import SEED
from modeling.asakusa01 import geometry as g
from modeling.asakusa01 import props
from modeling.asakusa01.sectors import register

RING_CENTRE = (0.0, -10.0)       # (x, z) of the ring round the site: its north arc runs over Z +250
CAR, DRONE = "aircar", "drone"   # B3's Meshy assets (assets/meshy/<name>/); their noses point -Z
# name, centre ("skytree" or "site"), radius, height above the centre's ground, cars, their scale and triangles,
# speed in degrees per second about +Y (positive turns +Z towards +X, so the bearing grows)
LANES = (
    ("airlane-tree-low", "skytree", 110.0, 520.0, 16, 2.0, 400, 16.0),
    ("airlane-tree-high", "skytree", 80.0, 800.0, 12, 2.0, 400, -20.0),
    ("airlane-ring-in", "site", 260.0, 100.0, 20, 1.0, 500, 5.5),
    ("airlane-ring-out", "site", 272.0, 106.0, 20, 1.0, 500, -5.3),
)
DRONE_TRIS = 2000
HANG = 1.0                       # the drone's middle hangs this far below its pivot, so the Wiggler swings it about
HANGER = 0.12                    # from the drone's feet to the top of its panel
PANEL = (1.0, 0.5625, 0.04)      # the LED advertising panel (16:9)
# name, pivot, panel material: by the Kaminarimon's front, over Nakamise, by the Hozomon's front, in the precinct
DRONES = (
    ("skydrone-01", (-5.0, 11.5, 2.0), "led_magenta"),
    ("skydrone-02", (5.5, 9.5, 1.0), "led"),
    ("skydrone-03", (-4.0, 14.5, 27.0), "led"),
    ("skydrone-04", (4.5, 16.0, 46.0), "led_amber"),
    ("skydrone-05", (-4.5, 15.0, 64.0), "led_magenta"),
    ("skydrone-06", (-7.0, 22.0, 88.5), "led_amber"),
    ("skydrone-07", (8.0, 18.5, 88.5), "led"),
    ("skydrone-08", (-6.5, 26.0, 115.0), "led_magenta"),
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
    if centre == "skytree":
        sky = next(b for b in data["backdrop"] if b["kind"] == "skytree")
        return (sky["position"][0], sky["position"][1], sky["position"][2])
    return (RING_CENTRE[0], data["site_ground"]["max"][1], RING_CENTRE[1])


def lane(name: str, axis: g.Vec3, radius: float, count: int, scale: float, tris: int,
         speed: float) -> list[g.Assembly]:
    """The lane's hub on ``axis`` and ``count`` cars round it, unevenly spaced, nose first for the lane's turn."""
    rng = _rng(name)
    step = 360.0 / count
    out = [hub("airlane", name, axis)]
    for k in range(count):
        phi = math.radians(k * step + rng.uniform(-0.3, 0.3) * step)
        facing = math.degrees(phi) + math.copysign(90.0, speed)     # the bearing of the velocity at bearing phi
        at = (axis[0] + radius * math.sin(phi), axis[1] + rng.uniform(-0.6, 0.6), axis[2] + radius * math.cos(phi))
        out.append(meshy("aircar", f"{name}-{k:02d}", CAR, at, facing, scale, tris, name))
    return out


def drone(name: str, pivot: g.Vec3, panel: str) -> list[g.Assembly]:
    """A pivot hub, the Meshy drone hanging with its middle ``HANG`` below it and an LED panel under the drone."""
    lo, hi = meshy_bounds(DRONE)
    feet = -HANG - (hi[1] - lo[1]) / 2
    top = feet - HANGER
    parts = [g.box(f"{name}-hanger", (0.0, feet - HANGER / 2, 0.0), (0.03, HANGER, 0.03), "rail"),
             g.box(f"{name}-screen", (0.0, top - PANEL[1] / 2, 0.0), PANEL, panel)]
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
    for name, pivot, panel in DRONES:
        out += drone(name, pivot, panel)
    return out


def drivers() -> list[dict[str, Any]]:
    """The drive of every traffic hub for ``pipeline.attach_drivers``: a Spinner per lane, a Wiggler per drone."""
    out: list[dict[str, Any]] = [{"owner": name, "kind": "spin", "speed": [0.0, speed, 0.0]}
                                 for name, *_, speed in LANES]
    for name, _, _ in DRONES:
        rng = _rng(f"wiggle-{name}")
        out.append({"owner": name, "kind": "wiggle", "speed": list(WIGGLE_SPEED), "magnitude": list(WIGGLE_MAGNITUDE),
                    "seed": [round(rng.uniform(0.0, 100.0), 3) for _ in range(3)]})
    return out
