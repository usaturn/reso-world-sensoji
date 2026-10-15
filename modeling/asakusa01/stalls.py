"""Sector ``fair``: the fair stalls (縁日の屋台) in the precinct (Spec 4.1, 5.2; stage 5).

One object per stall (``fair-<trade>``) on its layout mass (``layout.STALL_ROWS``): a pipe frame under a gabled
awning of striped canvas, a valance (幕) with a blank sign panel on the awning's front edge, an LED line under
the valance, two paper lanterns over the counter, blue tarp walls at the back (waist high so the stall stays
open to view, full height behind the shooting range and the mask wall), a battery box with its cable
up the frame, and per trade a counter, a back table, a floor mat or noren (暖簾). Seven materials per stall, all
shared with the rest of the world but the blue tarp, keep the draw calls down. The goods and machines are
Meshy props placed in stage 5 (sub-issue B4): ``meta["mounts"]`` lists where they go, and the space above each
mount is left open. ``meta["sign"]`` is the panel the stall's sign goes on once the lettering exists (A1).

A stall is modelled in local coordinates (x along the front, centred; y up from the ground; z from the front
line back into the stall, so the front faces local -Z) and turned onto its mass; like every object here its
origin is the world origin and its parts are in world coordinates. Nothing is random.
"""
from __future__ import annotations

import math
from typing import Any

from modeling.asakusa01 import geometry as g
from modeling.asakusa01 import wa
from modeling.asakusa01.layout import STALL_HEIGHT
from modeling.asakusa01.sectors import register

EAVE = 2.55              # awning edges (front and back) above the ground
RIDGE = STALL_HEIGHT - 0.05
FRONT_OVER, BACK_OVER, SIDE_OVER = 0.45, 0.1, 0.1
SHEET = 0.02             # canvas thickness (below its top surface)
STRIPE = 0.45            # target width of an awning stripe
VALANCE = 0.3            # the valance hangs this far below the front edge (bottom 2.23 m)
NOREN = 0.5
POST_IN = 0.04           # posts stand this far inside the body's corners
POST_R, PIPE_R = 0.025, 0.02
COUNTER_H, COUNTER = 0.95, (0.08, 0.68)      # counter top; its depth from the front line
TABLE_H, TABLE_D = 0.8, 0.5
BATTERY = (0.4, 0.5, 0.36)                   # x, y, z size of the battery box in the back-left corner
LOW_WALL = 1.1                               # top of the back and side tarps of an open stall
RED = ("wa_lantern", "wa_paper")
BLUE = ("fair_tarp", "wa_paper")
TARP = "fair_tarp"
# trade -> (sign label, awning stripes, noren material or None, layout of the floor: "counter", "range", "mat")
TRADES: dict[str, tuple[str, tuple[str, str], str | None, str]] = {
    "shooting": ("レーザー射的", BLUE, None, "range"),
    "goldfish": ("電脳金魚すくい", BLUE, None, "mat"),
    "lottery": ("ジャンクくじ", RED, None, "counter"),
    "takoyaki": ("たこ焼", RED, "wa_lantern", "counter"),
    "cotton-candy": ("わたあめ", RED, None, "counter"),
    "yakisoba": ("焼そば", BLUE, "fair_tarp", "counter"),
    "choco-banana": ("チョコバナナ", BLUE, None, "counter"),
    "masks": ("お面", RED, None, "counter"),
    "drinks": ("電脳ドリンク", BLUE, None, "counter"),
    "ikayaki": ("いか焼", RED, "wa_paper", "counter"),
}


def _box(name: str, lo, hi, material: str) -> g.MeshData:
    return g.box(name, [(lo[k] + hi[k]) / 2 for k in range(3)], [hi[k] - lo[k] for k in range(3)], material)


class Awning:
    """The gable over a stall of ``width`` x ``depth``: edges at ``EAVE``, ridge (along x) at ``RIDGE``."""

    def __init__(self, width: float, depth: float) -> None:
        self.x = width / 2 + SIDE_OVER
        self.zf, self.zb = -FRONT_OVER, depth + BACK_OVER
        self.zm = (self.zf + self.zb) / 2

    def top(self, z: float) -> float:
        """Height of the canvas's top surface at depth ``z``."""
        return EAVE + (RIDGE - EAVE) * (1.0 - abs(z - self.zm) / (self.zm - self.zf))

    def under(self, z: float) -> float:
        return self.top(z) - SHEET

    def stripes(self, colours: tuple[str, str]) -> list[g.MeshData]:
        n = max(2, round(2 * self.x / STRIPE))
        xs = [-self.x + 2 * self.x * k / n for k in range(n + 1)]
        out = []
        for k in range(n):
            a, b = xs[k], xs[k + 1]
            grid = [[(a, self.top(z), z), (b, self.top(z), z)] for z in (self.zf, self.zm, self.zb)]
            out.append(g.thick_sheet(f"awning-{k}", grid, (0.0, -SHEET, 0.0), colours[k % 2]))
        return out


def frame(width: float, depth: float, aw: Awning) -> list[g.MeshData]:
    """Four posts, rails under the canvas edges at the posts, side rafters, ridge pipe and the front arms."""
    px, zs = width / 2 - POST_IN, (POST_IN, depth - POST_IN)
    parts = []
    for z in zs:
        y = aw.under(z) - PIPE_R
        for sx in (-1, 1):
            parts.append(g.cylinder(f"post{sx:+d}{z:.2f}", (sx * px, y / 2, z), POST_R, y, 8, "bldg_metal"))
        parts.append(g.pipe(f"rail-{z:.2f}", (-px, y, z), (px, y, z), PIPE_R, "bldg_metal", 6))
    ridge, front = aw.under(aw.zm) - PIPE_R, aw.zf + 0.03
    parts.append(g.pipe("ridge", (-px, ridge, aw.zm), (px, ridge, aw.zm), PIPE_R, "bldg_metal", 6))
    parts.append(g.pipe("front-rail", (-px, aw.under(front) - PIPE_R, front), (px, aw.under(front) - PIPE_R, front),
                        PIPE_R, "bldg_metal", 6))
    for sx in (-1, 1):
        x = sx * px
        pts = [(x, aw.under(front) - PIPE_R, front), (x, aw.under(zs[0]) - PIPE_R, zs[0]), (x, ridge, aw.zm),
               (x, aw.under(zs[1]) - PIPE_R, zs[1])]
        for k, (a, b) in enumerate(zip(pts, pts[1:])):
            parts.append(g.pipe(f"rafter{sx:+d}-{k}", a, b, PIPE_R, "bldg_metal", 6))
    return parts


def front(width: float, aw: Awning, colour: str, led: str, noren: str | None) -> tuple[list[g.MeshData], dict]:
    """Valance with its sign panel and LED line on the awning's front edge, lanterns over the counter and the
    noren on the front rail; returns the parts and the sign panel (local centre of its face and size)."""
    zf, top = aw.zf, aw.under(aw.zf)
    parts = [_box("valance", (-aw.x, top - VALANCE, zf - 0.02), (aw.x, top, zf), colour)]
    sw, sh = min(1.8, 0.6 * width), VALANCE - 0.08
    sy = top - VALANCE / 2
    parts.append(_box("sign", (-sw / 2, sy - sh / 2, zf - 0.035), (sw / 2, sy + sh / 2, zf - 0.02), "wa_paper"))
    sign = {"center": (0.0, sy, zf - 0.035), "size": [round(sw, 3), round(sh, 3)]}
    y = top - VALANCE - 0.03
    parts.append(g.outward(g.tube("led", [(-aw.x, y, zf - 0.01), (aw.x, y, zf - 0.01)], 0.02, 6, led)))
    for sx in (-1, 1):
        z = 0.35
        parts += wa.lantern(f"lantern{sx:+d}", sx * (width / 2 - 0.45), aw.under(z) - 0.3, z, 0.34, 0.13,
                            "wa_lantern", "cable", "cable", segments=10)
    if noren:
        z, rail = POST_IN + PIPE_R + 0.01, aw.under(POST_IN) - 2 * PIPE_R
        n = max(3, round(width / 0.75))
        span = width - 2 * POST_IN - 0.1
        w = (span - 0.03 * (n - 1)) / n
        for k in range(n):
            x0 = -span / 2 + k * (w + 0.03)
            parts.append(_box(f"noren-{k}", (x0, rail - NOREN, z), (x0 + w, rail, z + 0.015), noren))
    return parts, sign


def body(trade: str, width: float, depth: float, aw: Awning, colour: str,
         led: str) -> tuple[list[g.MeshData], list[dict]]:
    """Walls, counter, table, mat and the battery box (its lamp in the stall's LED colour); returns the parts and
    the mounts (local) for the props."""
    floor = TRADES[trade][3]
    hx = width / 2
    closed = floor == "range" or trade == "masks"                     # a backdrop for the prize shelf or the masks
    wall_top = aw.under(depth - POST_IN) - 2 * PIPE_R if closed else LOW_WALL
    open_from = COUNTER[1] if floor == "range" else depth / 2         # side walls close the back (the whole range)
    parts = [_box("back-wall", (-hx + POST_IN, 0.05, depth - 0.02), (hx - POST_IN, wall_top, depth), TARP)]
    for sx in (-1, 1):
        x0, x1 = sorted((sx * (hx - 0.01), sx * (hx - 0.03)))
        parts.append(_box(f"side-wall{sx:+d}", (x0, 0.05, open_from), (x1, wall_top, depth - 0.02), TARP))
    bx, by, bz = BATTERY
    b0 = (-hx + 0.08, 0.0, depth - 0.07 - bz)
    parts.append(_box("battery", b0, (b0[0] + bx, by, b0[2] + bz), "bldg_metal"))
    parts.append(_box("battery-lamp", (b0[0] + 0.05, by - 0.12, b0[2] - 0.01), (b0[0] + 0.12, by - 0.06, b0[2]),
                      led))
    cx, cz, side = b0[0] + bx / 2, b0[2] + bz / 2, -hx + POST_IN + 0.06
    cable = [(cx, by - 0.02, cz), (cx, by + 0.1, cz), (side, by + 0.2, depth - POST_IN - 0.06)]
    for z in (depth - POST_IN - 0.06, aw.zm, 0.2):                     # up the back post, along the rafter
        cable.append((side, aw.under(z) - 0.06, z))
    parts.append(g.outward(g.tube("cable", cable, 0.012, 6, "cable")))
    back_x0 = b0[0] + bx + 0.08                                         # the back zone beside the battery
    back = (back_x0 + hx - 0.12) / 2, hx - 0.12 - back_x0
    mounts = []
    if floor in ("counter", "range"):
        z0, z1 = COUNTER
        parts.append(_box("counter", (-hx + 0.06, 0.0, z0), (hx - 0.06, COUNTER_H, z1), "wa_wood"))
        parts.append(_box("counter-skirt", (-hx + 0.06, 0.08, z0 - 0.02), (hx - 0.06, COUNTER_H - 0.07, z0), colour))
        mounts.append({"id": "counter", "surface": "top", "center": (0.0, COUNTER_H, (z0 + z1) / 2),
                       "size": [width - 0.3, z1 - z0 - 0.1]})
    if floor == "mat":
        parts.append(_box("mat", (-hx + 0.15, 0.0, 0.1), (hx - 0.15, 0.02, 1.5), TARP))
        mounts.append({"id": "tank", "surface": "top", "center": (0.0, 0.02, 0.8), "size": [width - 0.4, 1.2]})
    if trade in ("shooting", "lottery"):
        what = "prize-shelf" if trade == "shooting" else "junk-pile"
        mounts.append({"id": what, "surface": "top", "center": (back[0], 0.0, depth - 0.45), "size": [back[1], 0.6]})
    elif trade == "masks":
        mounts.append({"id": "mask-wall", "surface": "wall", "center": (back[0], 1.55, depth - 0.02),
                       "size": [back[1], 1.3]})
    else:
        z1 = depth - 0.12
        parts.append(_box("table", (back_x0, 0.0, z1 - TABLE_D), (hx - 0.12, TABLE_H, z1), "wa_wood"))
        mounts.append({"id": "table", "surface": "top", "center": (back[0], TABLE_H, z1 - TABLE_D / 2),
                       "size": [back[1] - 0.1, TABLE_D - 0.1]})
    return parts, mounts


def stall_parts(m: dict[str, Any], led: str) -> tuple[list[g.MeshData], dict[str, Any]]:
    """A stall on its mass, in world coordinates, and its meta (mounts and sign in world coordinates)."""
    trade, facing = m["trade"], m["facing"]
    label, stripes, noren, _ = TRADES[trade]
    (x0, y0, z0), (x1, _, z1) = m["min"], m["max"]
    back = -math.sin(math.radians(facing))
    width, depth = z1 - z0, x1 - x0
    anchor = (x0 if back > 0 else x1, y0, (z0 + z1) / 2)               # the middle of the front line
    aw = Awning(width, depth)
    parts = aw.stripes(stripes) + frame(width, depth, aw)
    fparts, sign = front(width, aw, stripes[0], led, noren)
    bparts, mounts = body(trade, width, depth, aw, stripes[0], led)
    turn = math.radians(facing) + math.pi                                # local -Z onto the facing bearing

    def place(p) -> list[float]:
        x, y, z = g.rotate_y(p, turn)
        return [round(x + anchor[0], 3), round(y + anchor[1], 3), round(z + anchor[2], 3)]

    meta = {"masses": [m["id"]], "trade": trade, "label": label, "facing": facing,
            "sign": {**sign, "center": place(sign["center"])},
            "mounts": [{**mt, "center": place(mt["center"]), "size": [round(v, 3) for v in mt["size"]], "facing": facing}
                       for mt in mounts]}
    return [g.transformed(p, turn, anchor) for p in parts + fparts + bparts], meta


@register("fair")
def fair_assemblies(data: dict[str, Any]) -> list[g.Assembly]:
    stalls = [m for m in data["masses"] if m.get("sector") == "fair"]
    out = []
    for k, m in enumerate(stalls):
        parts, meta = stall_parts(m, "led" if k % 2 else "led_magenta")
        out.append(g.Assembly("stall", f"fair-{m['trade']}", "fair", (0.0, 0.0, 0.0), parts, meta))
    return out
