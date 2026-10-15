"""Sector ``plaza``: the post (詰所) of Kawato Rengo on the west side of the Kaminarimon plaza (Spec 4.1, 5.2;
stage 5).

A small single-storey townhouse, the face the alliance keeps up for the tourists: a stone plinth, black boards
below and plaster above between timber posts, and a tiled gable roof whose ridge runs along the street. The
entrance is set back into the front wall under a small pent roof (庇), with a lattice door, a board above it
and a palm scanner beside it. Two paper lanterns with the alliance's crest (代紋) hang either side of the door;
the crest also stands on the east gable, towards the plaza, and on the board. A red LED line under the front
eave, a camera on the south-east corner and an air-conditioner on the east wall put the technology on top.

The front faces the street (south): the kerb in front (``layout.KAWATO_PARKING``) stays free for the black car
of stage 5. Lanterns, crest, LEDs and camera are children of the house (``meta["parent"]``), like the stage-4a
fittings. The crest is geometry, not a texture, so it does not wait for the stage-4b lettering.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from typing import Any

from modeling.asakusa01 import fittings
from modeling.asakusa01 import geometry as g
from modeling.asakusa01 import wa
from modeling.asakusa01.sectors import register

POST_ID = "kawato-post"          # the layout mass; it is also the placeholder's name, so the house is called:
OWNER = "kawato-office"
PLINTH = 0.3                     # heights are above the ground
WALL = 3.8                       # top of the walls
RIDGE = 5.9                      # roof top at the ridge
OVERHANG, VERGE, CAMBER = 0.7, 0.4, 0.25
SKIN = 0.04                      # boards and beams stand this far proud of the walls
POST = 0.06                      # posts stand further out, so their faces never lie on a board's
DOOR_HALF, DOOR_TOP, ALCOVE = 1.0, 2.55, 0.6     # the entrance: half width, top, set back into the front wall
PENT_HALF, PENT_REACH = 1.2, 0.9                 # the pent roof over the entrance
BOARD = (0.8, 2.9, 3.35)         # the board over the pent roof: half width, bottom, top
LANTERN_X, LANTERN_OUT = 1.75, 0.55              # lanterns hang either side of the door, out from the wall
LANTERN_TOP, LANTERN_H, LANTERN_R = 2.7, 0.75, 0.27
LANTERN_FACING = 135.0           # the crests face the street and the plaza (bearing, clockwise from north)
GABLE_DISC = (4.55, 0.5)         # the crest board on the east gable: centre height, radius
CREST_SIZE = {"lantern": 0.15, "gable": 0.42, "board": 0.17}     # crest radius in metres
LIFT, STROKE = 0.004, 0.003      # crest strokes stand this far off their surface, this thick

# The crest in unit coordinates (radius 1): a ring, a diamond (菱) and the three strokes of 川 inside it —
# the river the alliance's name crosses (河渡).
RING = (0.84, 1.0)
DIAMOND, FRAME = 0.66, 0.14
BARS = ((-0.2, 0.155), (0.0, 0.36), (0.2, 0.155))   # (centre, half height); each keeps 0.06 inside the diamond
BAR_HALF = 0.045
STEP = 0.12                      # longest stroke edge, so the strokes follow a curved lantern

Strip = tuple[list[tuple[float, float]], list[tuple[float, float]]]


def _box(name: str, lo: Sequence[float], hi: Sequence[float], material: str) -> g.MeshData:
    return g.box(name, [(lo[k] + hi[k]) / 2 for k in range(3)], [hi[k] - lo[k] for k in range(3)], material)


def _on(face: str, plane: float, name: str, u: tuple[float, float], v: tuple[float, float],
        w: tuple[float, float], material: str) -> g.MeshData:
    """A box on a wall: ``u`` along the face (x on the south face, z on the east face), ``v`` up, ``w`` out."""
    if face == "s":
        lo, hi = (u[0], v[0], plane - w[1]), (u[1], v[1], plane - w[0])
    elif face == "e":
        lo, hi = (plane + w[0], v[0], u[0]), (plane + w[1], v[1], u[1])
    else:
        raise ValueError(face)
    return _box(name, lo, hi, material)


# --------------------------------------------------------------------------- crest


def _split(a: tuple[float, float], b: tuple[float, float], n: int) -> list[tuple[float, float]]:
    return [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n + 1)]


def _strip(a0, a1, b0, b1) -> Strip:
    """A stroke between the edges a0-a1 and b0-b1, cut along them so no piece is longer than ``STEP``."""
    n = max(1, math.ceil(max(math.dist(a0, a1), math.dist(b0, b1)) / STEP))
    return _split(a0, a1, n), _split(b0, b1, n)


def crest_strokes() -> list[Strip]:
    ri, ro = RING
    strokes = []
    for half in range(2):
        angles = [math.pi * (half + k / 12) for k in range(13)]
        strokes.append(([(ri * math.cos(a), ri * math.sin(a)) for a in angles],
                        [(ro * math.cos(a), ro * math.sin(a)) for a in angles]))
    inner = DIAMOND - FRAME * math.sqrt(2)
    outer_pts = [(DIAMOND, 0.0), (0.0, DIAMOND), (-DIAMOND, 0.0), (0.0, -DIAMOND)]
    inner_pts = [(inner, 0.0), (0.0, inner), (-inner, 0.0), (0.0, -inner)]
    for k in range(4):
        strokes.append(_strip(outer_pts[k], outer_pts[(k + 1) % 4], inner_pts[k], inner_pts[(k + 1) % 4]))
    for u, h in BARS:
        strokes.append(_strip((u - BAR_HALF, -h), (u - BAR_HALF, h), (u + BAR_HALF, -h), (u + BAR_HALF, h)))
    return strokes


Surface = Callable[[float, float], g.Vec3]


def crest(name: str, surface: Surface, size: float, normal: g.Vec3, material: str) -> g.MeshData:
    """The crest's strokes laid on a surface: ``surface(u, v)`` is the point ``u`` metres to the right of and
    ``v`` up from the crest's centre (seen from outside), ``LIFT`` off the surface; ``normal`` points out of
    the surface at the centre. One closed thin shell per stroke, joined into one part."""
    sheets = [g.thick_sheet(f"{name}-{k}", [[surface(size * u, size * v) for u, v in row] for row in strip],
                            g.mul(normal, -STROKE), material) for k, strip in enumerate(crest_strokes())]
    return g.combine(name, sheets)


def flat(centre: Sequence[float], right: g.Vec3, normal: g.Vec3) -> Surface:
    def at(u: float, v: float) -> g.Vec3:
        return tuple(centre[k] + u * right[k] + v * (0.0, 1.0, 0.0)[k] + LIFT * normal[k]  # type: ignore[return-value]
                     for k in range(3))
    return at


def lantern_radius(top: float, height: float, radius: float) -> Callable[[float], float]:
    """Radius of a ``wa.lantern`` paper barrel at height ``y``: the curve its profile samples (rims of 8 % of
    the height, a sine bulge from 0.8 to 1.0 of the radius). The faceted barrel lies inside it."""
    rim, body = 0.08 * height, 0.84 * height

    def at(y: float) -> float:
        t = min(max((y - (top - height) - rim) / body, 0.0), 1.0)
        return radius * (0.8 + 0.2 * math.sin(math.pi * t))
    return at


def barrel(x: float, z: float, y_mid: float, radius_at: Callable[[float], float], facing: float) -> Surface:
    """The paper of a lantern around the axis (x, z), the crest centred at height ``y_mid`` facing ``facing``."""
    rc = radius_at(y_mid)

    def at(u: float, v: float) -> g.Vec3:
        a = math.radians(facing) - u / rc            # a viewer facing the crest has lower bearings on the right
        r = radius_at(y_mid + v) + LIFT
        return (x + r * math.sin(a), y_mid + v, z + r * math.cos(a))
    return at


def bearing(deg: float) -> g.Vec3:
    return (math.sin(math.radians(deg)), 0.0, math.cos(math.radians(deg)))


# --------------------------------------------------------------------------- the house


def _window(face: str, plane: float, name: str, u: tuple[float, float], v: tuple[float, float]) -> list[g.MeshData]:
    """A barred window: dark glass, a timber frame and iron bars in front."""
    (a, b), (c, d) = u, v
    parts = [_on(face, plane, f"{name}-glass", u, v, (0.0, 0.02), "bldg_glass"),
             _on(face, plane, f"{name}-head", (a - 0.06, b + 0.06), (d, d + 0.06), (0.0, 0.05), "wa_wood"),
             _on(face, plane, f"{name}-sill", (a - 0.06, b + 0.06), (c - 0.06, c), (0.0, 0.05), "wa_wood"),
             _on(face, plane, f"{name}-jamb0", (a - 0.06, a), (c, d), (0.0, 0.05), "wa_wood"),
             _on(face, plane, f"{name}-jamb1", (b, b + 0.06), (c, d), (0.0, 0.05), "wa_wood")]
    n = max(2, round((b - a) / 0.11))
    for k in range(1, n):
        x = a + (b - a) * k / n
        parts.append(_on(face, plane, f"{name}-bar{k}", (x - 0.0125, x + 0.0125), (c, d), (0.02, 0.045), "wa_grille"))
    return parts


def _skin(x0: float, x1: float, z0: float, z1: float, base: float, top: float) -> list[g.MeshData]:
    """Black boards (腰板) round the foot of the walls, corner posts and the head beam, proud of the walls."""
    s, p, low = SKIN, POST, base + 0.9
    parts = [_box("boards-e", (x1, base, z0), (x1 + s, low, z1), "wa_dark"),
             _box("boards-w", (x0 - s, base, z0), (x0, low, z1), "wa_dark"),
             _box("boards-n", (x0, base, z1), (x1, low, z1 + s), "wa_dark"),
             _box("beam-s", (x0 - s, top - 0.3, z0 - s), (x1 + s, top, z0), "wa_wood"),
             _box("beam-n", (x0 - s, top - 0.3, z1), (x1 + s, top, z1 + s), "wa_wood"),
             _box("beam-e", (x1, top - 0.3, z0), (x1 + s, top, z1), "wa_wood"),
             _box("beam-w", (x0 - s, top - 0.3, z0), (x0, top, z1), "wa_wood")]
    for k, (x, z) in enumerate(((x0, z0), (x1, z0), (x1, z1), (x0, z1))):
        xa, xb = (x - p, x + 0.18) if x == x0 else (x - 0.18, x + p)
        za, zb = (z - p, z + 0.18) if z == z0 else (z - 0.18, z + p)
        parts.append(_box(f"post{k}", (xa, base, za), (xb, top - 0.3, zb), "wa_wood"))
    return parts


def _entrance(cx: float, z0: float, y0: float, base: float) -> list[g.MeshData]:
    """The lattice door at the back of the alcove, the lintel beam, the posts beside it, the pent roof and the
    board above it, and the palm scanner."""
    dx0, dx1, top = cx - DOOR_HALF, cx + DOOR_HALF, y0 + DOOR_TOP
    za = z0 + ALCOVE
    parts = [_box("door-glass", (dx0 + 0.05, base, za - 0.03), (dx1 - 0.05, top, za), "bldg_glass"),
             _box("door-top", (dx0, top - 0.1, za - 0.07), (dx1, top, za - 0.03), "wa_wood"),
             _box("door-foot", (dx0, base, za - 0.07), (dx1, base + 0.15, za - 0.03), "wa_wood"),
             _box("door-rail", (dx0, base + 0.9, za - 0.07), (dx1, base + 1.0, za - 0.03), "wa_wood"),
             _box("lintel-beam", (dx0, top, z0 - SKIN), (dx1, top + 0.15, z0), "wa_wood")]
    for k, (a, b) in enumerate(((dx0, dx0 + 0.08), (cx - 0.04, cx + 0.04), (dx1 - 0.08, dx1))):
        parts.append(_box(f"door-stile{k}", (a, base, za - 0.07), (b, top, za - 0.03), "wa_wood"))
    for leaf, (a, b) in enumerate(((dx0 + 0.08, cx - 0.04), (cx + 0.04, dx1 - 0.08))):
        n = round((b - a) / 0.1)
        for k in range(1, n):
            x = a + (b - a) * k / n
            parts.append(_box(f"door-bar{leaf}{k}", (x - 0.015, base + 0.15, za - 0.06), (x + 0.015, top - 0.1, za - 0.04),
                              "wa_wood"))
    for k, x in enumerate((dx0 - 0.2, dx1)):                      # posts either side of the alcove
        parts.append(_box(f"door-post{k}", (x, base, z0 - POST), (x + 0.2, top, z0 + 0.18), "wa_wood"))
    hi, lo = y0 + 2.85, y0 + 2.62
    xs = [cx - PENT_HALF + 2 * PENT_HALF * k / 3 for k in range(4)]
    grid = [[(x, lo, z0 - PENT_REACH) for x in xs], [(x, hi, z0) for x in xs]]
    slope = math.hypot(PENT_REACH, hi - lo)
    uv = [[(x, 0.0) for x in xs], [(x, slope) for x in xs]]      # U to the right of a viewer facing the slope
    parts.append(g.thick_sheet("pent", grid, (0.0, -0.1, 0.0), "wa_tile", uv))
    parts.append(g.thick_sheet("pent-soffit", [[(p[0], p[1] - 0.12, p[2]) for p in row] for row in grid],
                               (0.0, -0.03, 0.0), "wa_wood"))
    reach = 0.6                                                   # the struts end this far out from the wall
    under = lo - 0.15 + (hi - lo) * (PENT_REACH - reach) / PENT_REACH   # the soffit's underside there
    for k, x in enumerate((dx0 - 0.1, dx1 + 0.1)):
        # the end's centre sits 3 cm under it, so the strut's slanted square end meets the soffit
        parts.append(g.beam(f"pent-strut{k}", (x, y0 + 2.2, z0), (x, under - 0.03, z0 - reach), 0.08, 0.08, "wa_wood"))
    bw, b0, b1 = BOARD
    parts.append(_box("board", (cx - bw, y0 + b0, z0 - 0.06), (cx + bw, y0 + b1, z0), "wa_black"))
    scan = cx + DOOR_HALF + 0.33
    parts.append(_on("s", z0, "scanner", (scan - 0.08, scan + 0.08), (y0 + 1.25, y0 + 1.55), (0.0, 0.05),
                     "bldg_metal"))
    parts.append(_on("s", z0, "scanner-glass", (scan - 0.05, scan + 0.05), (y0 + 1.35, y0 + 1.5),
                     (0.05, 0.055), "led"))
    return parts


def roof(m: dict[str, Any]) -> wa.Roof:
    (x0, y0, z0), (x1, _, z1) = m["min"], m["max"]
    half_x, half_z = (x1 - x0) / 2, (z1 - z0) / 2
    ez = half_z + OVERHANG
    eave = wa.eave_height(y0 + RIDGE, ez, CAMBER, OVERHANG, y0 + WALL + 0.1)   # the roof rests on the walls
    return wa.Roof("kirizuma", ((x0 + x1) / 2, (z0 + z1) / 2), (half_x + VERGE, ez), eave, y0 + RIDGE, rise=0.2,
                   rise_len=2.0, camber=CAMBER, verge=VERGE, thickness=0.3, rows=4, cell=1.6)


def house_parts(m: dict[str, Any]) -> list[g.MeshData]:
    (x0, y0, z0), (x1, _, z1) = m["min"], m["max"]
    cx = (x0 + x1) / 2
    base, top = y0 + PLINTH, y0 + WALL
    dx0, dx1, za = cx - DOOR_HALF, cx + DOOR_HALF, z0 + ALCOVE
    parts = [_box("plinth", (x0, y0 - 0.05, z0), (x1, base, z1), "wa_stone"),
             _box("body", (x0, base, za), (x1, top, z1), "wa_plaster"),
             _box("front-w", (x0, base, z0), (dx0, top, za), "wa_plaster"),
             _box("front-e", (dx1, base, z0), (x1, top, za), "wa_plaster"),
             _box("lintel", (dx0, y0 + DOOR_TOP, z0), (dx1, top, za), "wa_plaster"),
             _box("boards-sw", (x0, base, z0 - SKIN), (dx0, base + 0.9, z0), "wa_dark"),
             _box("boards-se", (dx1, base, z0 - SKIN), (x1, base + 0.9, z0), "wa_dark")]
    parts += _skin(x0, x1, z0, z1, base, top)
    parts += _entrance(cx, z0, y0, base)
    parts += _window("s", z0, "window-sw", (x0 + 0.55, x0 + 1.45), (y0 + 1.3, y0 + 2.2))
    parts += _window("s", z0, "window-se", (x1 - 1.45, x1 - 0.55), (y0 + 1.3, y0 + 2.2))
    parts += _window("e", x1, "window-e", (z0 + 1.7, z0 + 3.1), (y0 + 1.3, y0 + 2.2))
    ac = (z1 - 1.7, z1 - 0.9)                                    # air-conditioner high on the east wall
    parts += [_on("e", x1, "ac", ac, (y0 + 2.5, y0 + 3.1), (0.0, 0.32), "bldg_metal"),
              _on("e", x1, "ac-shelf", (ac[0] - 0.05, ac[1] + 0.05), (y0 + 2.42, y0 + 2.5), (0.0, 0.34), "bldg_metal"),
              g.cylinder("ac-fan", (x1 + 0.33, y0 + 2.8, (ac[0] + ac[1]) / 2), 0.22, 0.02, 16, "wa_grille", axis="X")]
    r = roof(m)
    parts += r.panels("wa_tile") + r.soffits("wa_wood") + r.ridges("wa_tile", height=0.5, width=0.45)
    parts += [p for p in r.gables("wa_plaster", "wa_black", top, (z1 - z0) / 2) if p.name != "pendant-e"]
    parts += r.rafters(((x1 - x0) / 2 + VERGE - 0.25, (z1 - z0) / 2), "wa_wood")
    return parts


# --------------------------------------------------------------------------- fittings


def lantern_parts(m: dict[str, Any], side: int) -> list[g.MeshData]:
    """A crested paper lantern hanging from an iron bracket on the front wall, ``side`` -1 west of the door."""
    (x0, y0, z0), (x1, _, _) = m["min"], m["max"]
    x, z, top = (x0 + x1) / 2 + side * LANTERN_X, z0 - LANTERN_OUT, y0 + LANTERN_TOP
    parts = wa.lantern("lantern", x, top, z, LANTERN_H, LANTERN_R, "wa_paper", "wa_black", "wa_bronze", segments=24)
    surface = barrel(x, z, top - LANTERN_H / 2, lantern_radius(top, LANTERN_H, LANTERN_R), LANTERN_FACING)
    parts.append(crest("crest", surface, CREST_SIZE["lantern"], bearing(LANTERN_FACING), "neon_red"))
    arm = top + 0.32                                             # the lantern's hanger reaches top + 0.3
    parts += [_box("bracket-plate", (x - 0.06, arm - 0.12, z0 - 0.02), (x + 0.06, arm + 0.06, z0), "wa_grille"),
              _box("bracket-arm", (x - 0.02, arm - 0.02, z - 0.03), (x + 0.02, arm + 0.02, z0), "wa_grille"),
              g.beam("bracket-brace", (x, arm - 0.35, z0 - 0.01), (x, arm - 0.01, z0 - 0.3), 0.03, 0.03, "wa_grille")]
    return parts


def crest_parts(m: dict[str, Any]) -> list[g.MeshData]:
    """The crest on a black disc on the east gable (where the pendant 懸魚 would hang) and on the door's board."""
    (x0, y0, z0), (x1, _, z1) = m["min"], m["max"]
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    yc, radius = y0 + GABLE_DISC[0], GABLE_DISC[1]
    face = x1 + 0.15                                             # the gable wall is 0.3 thick on the wall line
    disc = g.cylinder("gable-disc", (face + 0.04, yc, cz), radius, 0.08, 32, "wa_black", axis="X")
    east, south = (1.0, 0.0, 0.0), (0.0, 0.0, -1.0)
    board = (cx, y0 + (BOARD[1] + BOARD[2]) / 2, z0 - 0.06)
    return [disc,
            crest("gable-crest", flat((face + 0.08, yc, cz), (0.0, 0.0, 1.0), east), CREST_SIZE["gable"], east,
                  "wa_gold"),
            crest("board-crest", flat(board, (1.0, 0.0, 0.0), south), CREST_SIZE["board"], south, "wa_gold")]


def camera_mount(m: dict[str, Any]) -> g.Vec3:
    """On the south-east corner post, under the eave and below its rafters; the plate's lower back edge meets the
    post's corner (the camera tilts down, so its upper edge stands off the post)."""
    (_, y0, z0), (x1, _, _) = m["min"], m["max"]
    return (x1 + POST + 0.029, y0 + 2.9, z0 - POST - 0.029)


@register("plaza")
def plaza_assemblies(data: dict[str, Any]) -> list[g.Assembly]:
    m = next(x for x in data["masses"] if x["id"] == POST_ID)
    parts = house_parts(m)
    meta = {"masses": [], "parent": OWNER}
    return [g.Assembly("office", OWNER, "plaza", (0.0, 0.0, 0.0), parts, {"masses": [m["id"]], "occludes": []}),
            g.Assembly("crest", f"{OWNER}-crest", "plaza", (0.0, 0.0, 0.0), crest_parts(m), dict(meta)),
            *(g.Assembly("lantern", f"{OWNER}-lantern-{side}", "plaza", (0.0, 0.0, 0.0), lantern_parts(m, sx),
                         dict(meta)) for side, sx in (("w", -1), ("e", 1))),
            g.Assembly("leds", f"{OWNER}-leds", "plaza", (0.0, 0.0, 0.0),
                       fittings.eave_leds(parts, "neon_red", ("roof-s",)), dict(meta)),
            g.Assembly("camera", f"{OWNER}-camera", "plaza", (0.0, 0.0, 0.0),
                       fittings.placed(fittings.camera(135.0, 25.0, arm=0.25), camera_mount(m)), dict(meta))]
