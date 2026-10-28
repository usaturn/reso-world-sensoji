"""Sector ``riverside``: ground ring, river water, levee and the site ground slab (Spec 4.1, 4.3), the camera poles
on the levee (stage 4a), the advert ship and buoys on the river (Spec 5.2; stage 6, C3) and, r13 決めたこと 14, the
pictures of the river running on into haze across its two far ends (``river-vista-e``, ``-w``)."""
from __future__ import annotations

import math
from typing import Any

from modeling.asakusa01 import cards, fittings, layout
from modeling.asakusa01 import geometry as g
from modeling.asakusa01.ar_screens import Face, Screen, device, face_corners, single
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
    # r11: the west bridge's deck passes over the levee, so body and parapet are cut at the bridge's X range (the deck
    # fills the gap): the west piece keeps the layout name, the east piece gets an "-e" suffix.
    x0, x1 = data["bridge"]["x"]
    parts = []
    for key in ("body", "top", "parapet"):
        b = lv[key]
        west = {**b, "max": [x0, *b["max"][1:]]}
        east = {**b, "id": f"{b['id']}-e", "min": [x1, *b["min"][1:]]}
        # r13a: the top is the baked ``promenade`` paving, a slab over the body; sides and the parapet stay ``levee``
        material = "promenade" if key == "top" else "levee"
        parts += [_solid(west, material), _solid(east, material)]
    parts += [_solid(t, "levee") for t in lv["treads"]]
    return parts


# --------------------------------------------------------------------------- r13a: the promenade's lookouts and fence

RAIL_POSTS_EVERY = 1.4             # posts along a lookout rail
FENCE_POSTS_EVERY = 2.5            # posts along the north fence (決めたこと 3)
BENCH_AT = (3.0, 8.0)              # the benches stand this far in from each end, on the north half, facing the river
BENCH_Z = -10.9
LAMP_AT = (1.5, -10.2)             # the street lamp: distance in from the end, Z


def _rails(name: str, x0: float, x1: float, z0: float, z1: float, y: float, along: str, every: float) -> list[g.MeshData]:
    """A railing standing on ``y``: a top bar named ``name``, a mid bar and posts every ``every`` m along ``along`` (X or Z)."""
    h, bar = layout.FENCE_HEIGHT, 0.06
    top = _box(name, (x0, y + h - bar, z0), (x1, y + h, z1), "rail")
    mid = _box(f"{name}-mid", (x0, y + 0.5, z0), (x1, y + 0.5 + bar, z1), "rail")
    r = min(x1 - x0, z1 - z0, 0.1) / 2
    lo, hi = ((x0, x1) if along == "X" else (z0, z1))
    lo, hi = lo + r, hi - r                              # the end posts stay inside the railing's footprint
    n = max(1, round((hi - lo) / every))
    posts = []
    for k in range(n + 1):
        t = lo + (hi - lo) * k / n
        px, pz = (t, (z0 + z1) / 2) if along == "X" else ((x0 + x1) / 2, t)
        posts.append(_box(f"{name}-post-{k}", (px - r, y, pz - r), (px + r, y + h - bar, pz + r), "rail"))
    return [top, mid, *posts]


def _bench(k: int, x: float, y: float) -> list[g.MeshData]:
    """A park bench at (x, BENCH_Z) facing the river (south): a black seat and back, rail legs."""
    w, d = 1.8, 0.5
    parts = [_box(f"bench-seat-{k}", (x - w / 2, y + 0.42, BENCH_Z - d / 2), (x + w / 2, y + 0.48, BENCH_Z + d / 2), "wa_black"),
             _box(f"bench-back-{k}", (x - w / 2, y + 0.55, BENCH_Z + d / 2 - 0.05), (x + w / 2, y + 0.95, BENCH_Z + d / 2),
                  "wa_black")]
    for side, lx in (("a", x - w / 2 + 0.1), ("b", x + w / 2 - 0.1)):
        parts.append(_box(f"bench-leg-{k}{side}", (lx - 0.04, y, BENCH_Z - d / 2 + 0.05), (lx + 0.04, y + 0.42, BENCH_Z + d / 2 - 0.05),
                          "rail"))
    return parts


def _lamp(x: float, y: float) -> list[g.MeshData]:
    """A street lamp: a rail pole with a glowing head (an emissive material only, no Light component)."""
    z = LAMP_AT[1]
    return [g.cylinder("lamp-base", (x, y + 0.15, z), 0.14, 0.3, 10, "rail"),
            g.cylinder("lamp-pole", (x, y + 2.2, z), 0.05, 4.0, 10, "rail"),
            _box("lamp-head", (x - 0.25, y + 4.2, z - 0.15), (x + 0.25, y + 4.45, z + 0.15), "glow_white")]


def promenade_assemblies(data: dict[str, Any]) -> list[g.Assembly]:
    """Per end a lookout (the closing rail, two benches, a lamp) and, per side, the fence along the north edge."""
    lv, y = data["levee"], layout.PROMENADE_TOP
    out = []
    for rail in lv["lookouts"]:
        side, sign = rail["id"][-1], (-1.0 if rail["id"].endswith("w") else 1.0)
        lo, hi = rail["min"], rail["max"]
        parts = _rails("rail", lo[0], hi[0], lo[2], hi[2], y, "Z", RAIL_POSTS_EVERY)
        for k, d in enumerate(BENCH_AT):
            parts += _bench(k, sign * (layout.PROMENADE_END_X - d), y)
        parts += _lamp(sign * (layout.PROMENADE_END_X - LAMP_AT[0]), y)
        out.append(_assembly(f"promenade-lookout-{side}", parts))
    for fence in lv["fences"]:
        lo, hi = fence["min"], fence["max"]
        out.append(_assembly(f"promenade-fence-{fence['id'][-1]}",
                             _rails("fence-rail", lo[0], hi[0], lo[2], hi[2], y, "X", FENCE_POSTS_EVERY)))
    return out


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
# the middle of V6, and from V6 they hide at most a tenth of the slum across the river (tests/test_riverside.py). #288:
# every screen is an AR advert device (``adship_screen``, ``buoy_screen``) on its frame, a child of its hull or float
# (Spec 6.2).

RIVER_CLEAR = 5.0                  # the adverts stay this far south of the parapet's river face
ADSHIP = ("river-adship", -24.0, -44.0)                   # name, centre x, centre z; the bow points east
HULL_LENGTH, HULL_BEAM, HULL_DRAFT, HULL_FREEBOARD = 22.0, 6.0, 0.8, 0.9
SHIP_SCREEN = (6.0, 3.0, 1.3)      # width, height (2:1, one frame of the wide sprite), bottom above the deck
BUOYS = (("river-buoy-1", -33.0, -27.0), ("river-buoy-2", -11.0, -25.0), ("river-buoy-3", 11.0, -27.0),
         ("river-buoy-4", 33.0, -25.0))
BUOY_RADIUS, BUOY_DRAFT, BUOY_FREEBOARD = 0.9, 0.5, 0.45
BUOY_SCREEN = (1.1, 0.85)          # width of each 2:1 face (height = width / 2), bottom above the water
SCREEN_PROUD = 0.02                # a screen's front stands this far out of its frame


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
    # The screen's frame on two legs amidships, braced to the deck behind it (to its lower bar); the screen faces
    # north (the levee).
    top = deck + lift + sh
    # (a border of four 0.2 m bars round the screen's rectangle, nothing behind it: the translucent advert shows the
    # sky through, Spec revision 1)
    y0 = deck + lift
    for n, lo, hi in (("top", (x - sw / 2 - 0.2, top, z - 0.25), (x + sw / 2 + 0.2, top + 0.2, z + 0.25)),
                      ("bottom", (x - sw / 2 - 0.2, y0 - 0.2, z - 0.25), (x + sw / 2 + 0.2, y0, z + 0.25)),
                      ("side-w", (x - sw / 2 - 0.2, y0, z - 0.25), (x - sw / 2, top, z + 0.25)),
                      ("side-e", (x + sw / 2, y0, z - 0.25), (x + sw / 2 + 0.2, top, z + 0.25))):
        parts.append(_box(f"frame-{n}", lo, hi, "far_plant"))
    for side, lx in (("w", x - sw / 2 + 0.6), ("e", x + sw / 2 - 0.6)):
        parts.append(_box(f"leg-{side}", (lx - 0.15, deck - 0.02, z - 0.15), (lx + 0.15, deck + lift - 0.18, z + 0.15),
                          "far_plant"))
        parts.append(g.beam(f"brace-{side}", (lx, deck, z - 2.2), (lx, y0 - 0.1, z - 0.26), 0.12, 0.12, "far_plant"))
    # The wheelhouse at the stern, with a band of windows, a roof and a mast with a red light.
    cx = x - h + 2.0
    parts += [_box("wheelhouse", (cx - 1.5, deck - 0.02, z - 2.0), (cx + 1.5, deck + 2.4, z + 2.0), "cam_body"),
              _box("windows", (cx - 1.52, deck + 1.3, z - 2.02), (cx + 1.52, deck + 2.0, z + 2.02), "bldg_glass"),
              _box("roof", (cx - 1.7, deck + 2.38, z - 2.2), (cx + 1.7, deck + 2.53, z + 2.2), "far_plant"),
              g.cylinder("mast", (cx, deck + 3.75, z), 0.06, 2.45, 8, "far_plant"),
              _box("mast-light", (cx - 0.1, deck + 4.95, z - 0.1), (cx + 0.1, deck + 5.15, z + 0.1), "neon_red")]
    return parts


def adship_screen(x: float, z: float) -> Screen:
    """The advert ship's AR device: one face ``SCREEN_PROUD`` in front of its frame, facing north (the levee)."""
    sw, sh, lift = SHIP_SCREEN
    centre = (x, water_level(x, z) + HULL_FREEBOARD + lift + sh / 2, z + 0.25 + SCREEN_PROUD)
    return device("adship", "adship", ADSHIP[0], single(centre, 0.0), sw, sh)


def buoy_parts(x: float, z: float) -> list[g.MeshData]:
    w = water_level(x, z)
    side, lift = BUOY_SCREEN
    top = w + lift + side / 2
    parts = [g.cylinder("float", (x, w + (BUOY_FREEBOARD - BUOY_DRAFT) / 2, z), BUOY_RADIUS,
                        BUOY_FREEBOARD + BUOY_DRAFT, 16, "crane"),
             g.cylinder("fender", (x, w + 0.33, z), BUOY_RADIUS + 0.05, 0.12, 16, "rail"),
             # Open on all four sides (the translucent adverts show what is behind them, Spec revision 1): only a
             # thin plate under the screens, on the posts, and one over them, under the beacon.
             _box("plate-bottom", (x - side / 2 - 0.05, w + lift - 0.05, z - side / 2 - 0.05),
                  (x + side / 2 + 0.05, w + lift, z + side / 2 + 0.05), "far_plant"),
             _box("plate-top", (x - side / 2 - 0.05, top, z - side / 2 - 0.05),
                  (x + side / 2 + 0.05, top + 0.05, z + side / 2 + 0.05), "far_plant"),
             g.cylinder("beacon", (x, top + 0.17, z), 0.1, 0.24, 10, "neon_red")]
    for k, (dx, dz) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        # In the corner gap beside the faces (a face reaches side / 2, the post starts just outside it), so no
        # post stands behind a face; the posts carry the bottom plate and, through it, the top plate and beacon.
        px, pz = x + dx * (side / 2 + 0.03), z + dz * (side / 2 + 0.03)
        parts.append(_box(f"post-{k}", (px - 0.025, w + BUOY_FREEBOARD - 0.02, pz - 0.025),
                          (px + 0.025, top + 0.02, pz + 0.025), "far_plant"))
    return parts


def buoy_screen(name: str, x: float, z: float) -> Screen:
    """A buoy's AR device: one 2:1 face ``SCREEN_PROUD`` out of each side of its frame (north, east, south, west)."""
    side, lift = BUOY_SCREEN
    h = side / 2
    out = side / 2 + 0.05 + SCREEN_PROUD
    faces = tuple(Face((out * math.sin(math.radians(yaw)), 0.0, out * math.cos(math.radians(yaw))), yaw)
                  for yaw in (0.0, 90.0, 180.0, 270.0))
    return Screen(f"buoy-{name.rsplit('-', 1)[1]}", "buoy", name, (x, water_level(x, z) + lift + h / 2, z), side, h,
                  faces)


def river_screens() -> list[Screen]:
    """The river's AR advert devices: the advert ship's, then the buoys' (DisplayID order, Spec 5)."""
    _, x, z = ADSHIP
    return [adship_screen(x, z), *(buoy_screen(name, x, z) for name, x, z in BUOYS)]


def river_adverts(data: dict[str, Any]) -> list[g.Assembly]:
    """The advert ship and the buoys (their screens are AR devices, ``river_screens``)."""
    name, x, z = ADSHIP
    return [_assembly(name, adship_parts(x, z)), *(_assembly(name, buoy_parts(x, z)) for name, x, z in BUOYS)]


# --------------------------------------------------------------------------- r11: sludge and driftwood

FLOTSAM_BLOBS, FLOTSAM_LOGS = 14, 8
FLOTSAM_X = 140.0                  # scattered across X +-140 in front of the site
FLOTSAM_BANK = (6.0, 25.0)         # distance from the north or the south bank
FLOTSAM_FLOAT = 0.05               # lift above water_level


def _blob(name: str, x: float, y: float, z: float, rx: float, ry: float, rz: float, yaw: float) -> g.MeshData:
    """A squashed sphere (8 around, 5 rings) of black sludge, turned by ``yaw`` about Y."""
    rings, around = 5, 8
    verts: list[g.Vec3] = [(0.0, ry, 0.0)]
    for i in range(1, rings):
        phi = math.pi * i / rings
        for k in range(around):
            th = 2 * math.pi * k / around
            verts.append((rx * math.sin(phi) * math.cos(th), ry * math.cos(phi), rz * math.sin(phi) * math.sin(th)))
    verts.append((0.0, -ry, 0.0))
    faces = [(0, 1 + (k + 1) % around, 1 + k) for k in range(around)]
    for i in range(rings - 2):
        a, b = 1 + i * around, 1 + (i + 1) * around
        faces += [(a + k, a + (k + 1) % around, b + (k + 1) % around, b + k) for k in range(around)]
    last, base = len(verts) - 1, 1 + (rings - 2) * around
    faces += [(last, base + k, base + (k + 1) % around) for k in range(around)]
    m = g.mesh(name, verts, faces, "mud")
    return g.outward(g.transformed(m, math.radians(yaw), (x, y, z)))


def flotsam_parts(data: dict[str, Any]) -> list[g.MeshData]:
    """14 sludge lumps and 8 driftwood logs on the black river, 6-25 m off either bank, clear of the adverts."""
    rng = layout.stream("flotsam")
    keep = [g.bounds([p]) for a in river_adverts(data) for p in a.parts]
    keep += [g.bounds([g.mesh("face", face_corners(s, f), [(0, 1, 2, 3)], "rail")]) for s in river_screens()
             for f in s.faces]                     # #288: the screens' faces (AR devices) stand out of their frames

    def spot(margin: float) -> tuple[float, float]:
        while True:
            x = rng.uniform(-FLOTSAM_X, FLOTSAM_X)
            d = rng.uniform(*FLOTSAM_BANK)
            z = RIVER_Z[0] + d if rng.random() < 0.5 else RIVER_Z[1] - d
            if all(not (x - margin < hi[0] + RIVER_CLEAR and x + margin > lo[0] - RIVER_CLEAR
                        and z - margin < hi[2] + RIVER_CLEAR and z + margin > lo[2] - RIVER_CLEAR)
                   for lo, hi in keep):
                return x, z

    parts = []
    for i in range(FLOTSAM_BLOBS):
        rx = rng.uniform(0.7, 2.0)
        x, z = spot(rx + 0.1)
        ry = rng.uniform(0.15, 0.3)
        parts.append(_blob(f"sludge-{i}", x, water_level(x, z) + FLOTSAM_FLOAT, z,
                           rx, ry, rx * rng.uniform(0.6, 1.0), rng.uniform(0.0, 180.0)))
    for i in range(FLOTSAM_LOGS):
        length, r = rng.uniform(2.0, 5.0), rng.uniform(0.08, 0.18)
        yaw = rng.uniform(0.0, math.pi)
        x, z = spot(length / 2 + 0.1)
        y = water_level(x, z) + FLOTSAM_FLOAT + r
        dx, dz = math.cos(yaw) * length / 2, math.sin(yaw) * length / 2
        bend = rng.uniform(-0.15, 0.15)
        pts = [(x - dx, y, z - dz), (x - dx / 3, y + 0.04, z - dz / 3 + bend), (x + dx / 3, y + 0.04, z + dz / 3 + bend),
               (x + dx, y, z + dz)]
        parts.append(g.tube(f"driftwood-{i}", pts, r, 6, "root"))
    return parts


def river_flotsam(data: dict[str, Any]) -> list[g.Assembly]:
    return [_assembly("river-flotsam", flotsam_parts(data))]


# --------------------------------------------------------------------------- r13 決めたこと 14: the river's far ends

HAZE_INSET = 2 / 256               # the haze's UVs stay two texels inside ``signs.river_haze`` (no wrap at its edges)


def vista_parts(v: dict[str, Any]) -> list[g.MeshData]:
    """A river vista (``layout._river_vistas``): the card, one quad of ``river-a`` (``cards.card``), and the mist in
    front of its foot, an upright quad facing the same way with the texture's dense foot at its foot and U running to
    the viewer's right."""
    card = cards.card("vista", v["kind"], v["x"], v["z"], v["bottom"], v["size"], v["yaw"], v["mirror"])
    h, a = v["haze"], math.radians(v["yaw"])
    (cx, cz), half = h["centre"], h["width"] / 2
    rx, rz = -math.cos(a), math.sin(a)                                   # to the viewer's right (``cards.ends``)
    (lx, lz), (qx, qz) = (cx - rx * half, cz - rz * half), (cx + rx * half, cz + rz * half)
    verts = [(lx, h["bottom"], lz), (qx, h["bottom"], qz), (qx, h["top"], qz), (lx, h["top"], lz)]
    i0, i1 = HAZE_INSET, 1.0 - HAZE_INSET
    face = (0, 1, 2, 3)
    n = g.face_normal(verts)
    if n[0] * math.sin(a) + n[2] * math.cos(a) < 0.0:
        face = (3, 2, 1, 0)
    haze = g.MeshData("haze", tuple(verts), (face,), "river_haze", ((i0, i0), (i1, i0), (i1, i1), (i0, i1)))
    return [card, haze]


def vista_assemblies(data: dict[str, Any]) -> list[g.Assembly]:
    """One object per end of the river (card and haze, one mesh), backing the card's occluder."""
    return [g.Assembly("river-vista", v["id"], "riverside", (0.0, 0.0, 0.0), vista_parts(v), {"occludes": [v["id"]]})
            for v in data["river_vistas"]]


@register("riverside")
def riverside_assemblies(data: dict[str, Any]) -> list[g.Assembly]:
    return [*camera_poles(data),
        _assembly("ground-ring", ring_parts(data)),
        _assembly("river-water", water_parts(data)),
        _assembly("levee", levee_parts(data)),
        *promenade_assemblies(data),
        _assembly("site-ground", [_solid({"id": "site-ground", **data["site_ground"]}, "wa_paving")]),
        *river_adverts(data),
        *river_flotsam(data),
        *vista_assemblies(data),
    ]
