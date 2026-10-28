"""Sector ``hozomon``: Hozomon (宝蔵門), its lanterns and the great straw sandals (stage 2a).

A two-storey gate (二重門) about 1.2 times the real one: five bays on three rows of pillars, the passage in
the middle bay, guardian bays behind screens on the south face, a skirt roof around the lower storey, a
balcony with a railing, and a hip-and-gable roof (入母屋造) on the upper storey. The great sandals (大わらじ)
hang on the north face. The lanterns are their own object. Stage 4 adds the cameras, the eave LEDs and the
sponsors' holograms over the street south of the gate (A3), each hung on the gate (#288: AR devices,
``sponsor_screens``).
"""
from __future__ import annotations

import math
from typing import Any

from modeling.asakusa01 import geometry as g
from modeling.asakusa01 import fittings, signage
from modeling.asakusa01 import wa
from modeling.asakusa01.ar_screens import Screen, device, two_sided
from modeling.asakusa01.layout import centre_x
from modeling.asakusa01.sectors import register

LOWER_HEAD = 9.0
MAIN_R, SIDE_R = 0.45, 0.4
LOWER_BRACKET, UPPER_BRACKET = 0.85, 1.0
LOWER_OVERHANG = 2.6            # skirt eaves beyond the lower pillars
SKIRT_STOP = 3.6                # the skirt meets the upper storey this far in from its eave
SKIRT_TOP = 11.6                # skirt top above the gate floor
DECK = 12.4                     # balcony floor
BALCONY = 1.1                   # balcony beyond the upper walls
UPPER_HEAD = 19.0
UPPER_OVERHANG = 3.4
RIDGE = 25.2
GABLE = 10.5
LANTERN_H, LANTERN_R = 4.6, 1.75
SANDAL = (1.8, 5.4)             # width, height
VERMILION = "wa_vermilion"
SPONSOR_W = 4.8         # the sponsors' holo panels (2:1): their centre height, distance south of the gate, offsets
SPONSOR_Y, SPONSOR_OUT = 13.0, 3.2
SPONSOR_DEPTH = 0.02    # their front and back faces stand this far apart (the old boards' thickness)
SPONSOR_DX = (-5.4, 0.0, 5.4)


def _frame(prefix: str, xs: list[float], half_z: float, y0: float, head: float, cx: float, zc: float,
           radius: float, scale: float) -> tuple[list[g.MeshData], float, float]:
    """Perimeter pillars of a storey (``xs`` along the long walls, three bays along the ends), head beams,
    bracket sets and purlins; returns the parts, the purlin top and the bracket reach."""
    z_lo, z_hi = zc - half_z, zc + half_z
    ends = (xs[0], xs[-1])
    posts = [(x, z) for x in xs for z in (z_lo, z_hi)]
    posts += [(x, z_lo + 2 * half_z * k / 3) for x in ends for k in (1, 2)]
    parts: list[g.MeshData] = []
    for x, z in posts:
        parts += wa.pillar(f"{prefix}-pillar-{x:+.1f}-{z:.1f}", cx + x, z, y0, head, radius, VERMILION)
        dirs = [(0.0, -1.0)] if z == z_lo else [(0.0, 1.0)] if z == z_hi else []
        dirs += [(math.copysign(1.0, x), 0.0)] if x in ends else []
        parts += wa.bracket(f"{prefix}-bracket-{x:+.1f}-{z:.1f}", cx + x, head, z, dirs, scale, VERMILION)
    width = xs[-1] - xs[0]
    for z in (z_lo, z_hi):
        parts.append(g.box(f"{prefix}-head-{z:.0f}", (cx, head - 0.25, z), (width + 0.5, 0.5, 0.4), VERMILION))
    for x in ends:
        parts.append(g.box(f"{prefix}-head-{x:+.0f}", (cx + x, head - 0.25, zc), (0.4, 0.5, 2 * half_z + 0.5),
                           VERMILION))
    top, reach = head + 1.2 * scale, 1.3 * scale
    for z in (z_lo - reach, z_hi + reach):
        parts.append(g.box(f"{prefix}-purlin-{z:.0f}", (cx, top - 0.18, z), (width + 2 * reach + 0.4, 0.36, 0.36),
                           VERMILION))
    for x in (xs[0] - reach, xs[-1] + reach):
        parts.append(g.box(f"{prefix}-purlin-{x:+.0f}", (cx + x, top - 0.18, zc),
                           (0.36, 0.36, 2 * (half_z + reach) + 0.4), VERMILION))
    return parts, top, reach


def columns(m: dict[str, Any]) -> list[float]:
    """Distances of the pillar lines from the gate centre: passage, between the bays, ends."""
    hw, half = m["opening"]["half_width"], (m["max"][0] - m["min"][0]) / 2
    return [hw + MAIN_R, (hw + MAIN_R + half - SIDE_R) / 2, half - SIDE_R]


def hozomon_parts(m: dict[str, Any]) -> list[g.MeshData]:
    (x0, y0, z0), (x1, _, z1) = m["min"], m["max"]
    cx, zc = centre_x(m), (z0 + z1) / 2
    half, depth = (x1 - x0) / 2, (z1 - z0) / 2
    cols = columns(m)
    head = y0 + LOWER_HEAD
    parts = [g.box("floor", (cx, y0 + 0.06, zc), (2 * half + 1.2, 0.12, 2 * depth + 1.2), "wa_stone")]
    frame, purlin, reach = _frame("lower", sorted([-c for c in cols] + cols), depth, y0, head, cx, zc, SIDE_R,
                                  LOWER_BRACKET)
    parts += frame
    for x in (-cols[0], cols[0]):                       # the centre row of the passage pillars
        parts += wa.pillar(f"lower-pillar-mid{x:+.0f}", cx + x, zc, y0, head, MAIN_R, VERMILION, "wa_stone")
        parts.append(g.box(f"lower-tie{x:+.0f}", (cx + x, head - 0.8, zc), (0.36, 0.5, 2 * depth), VERMILION))
    parts.append(g.box("lower-head-mid", (cx, head - 0.25, zc), (2 * half, 0.5, 0.4), VERMILION))
    wall_top = head - 0.5
    for sx in (-1, 1):
        a, b, c = (cx + sx * v for v in cols)
        ga, gb = min(a, b), max(a, b)                   # guardian bay
        sa, sb = min(b, c), max(b, c)                   # end bay
        parts.append(wa.panel(f"kick{sx:+d}", (ga, z0), (gb, z0), y0, y0 + 1.4, 0.2, VERMILION))
        parts += wa.grille(f"screen{sx:+d}", (ga, z0), (gb, z0), y0 + 1.4, head - 2.4, "wa_grille")
        parts.append(wa.panel(f"transom{sx:+d}", (ga, z0), (gb, z0), head - 2.4, wall_top, 0.16, VERMILION))
        parts.append(wa.panel(f"partition{sx:+d}", (ga, zc), (gb, zc), y0, wall_top, 0.2, "wa_dark"))
        parts.append(g.box(f"plinth{sx:+d}", ((ga + gb) / 2, y0 + 0.7, (z0 + zc) / 2),
                           (gb - ga - 1.0, 1.4, depth - 1.0), "wa_black"))
        parts.append(wa.panel(f"north-wall{sx:+d}", (ga, z1), (gb, z1), y0, wall_top, 0.2, "wa_plaster"))
        parts.append(wa.panel(f"passage-wall{sx:+d}", (a, z0), (a, z1), y0, wall_top, 0.2, VERMILION))
        for z in (z0, z1):
            parts.append(wa.panel(f"end-bay{sx:+d}{z:.0f}", (sa, z), (sb, z), y0, wall_top, 0.2, "wa_plaster"))
        parts.append(wa.panel(f"end-wall{sx:+d}", (c, z0), (c, z1), y0, wall_top, 0.2, "wa_plaster"))
    # The skirt roof sits on the lower purlins; the upper storey stands on its top ring.
    ex, ez = half + LOWER_OVERHANG, depth + LOWER_OVERHANG
    skirt_eave = wa.eave_height(y0 + SKIRT_TOP, SKIRT_STOP, 0.3, ez - depth - reach, purlin + 0.17 + 0.45)
    skirt = wa.Roof("skirt", (cx, zc), (ex, ez), skirt_eave, y0 + SKIRT_TOP, rise=0.5, rise_len=4.0, camber=0.3,
                    stop=SKIRT_STOP)
    parts += skirt.panels("wa_tile") + skirt.soffits("wa_wood") + skirt.ridges("wa_tile", height=0.6, width=0.5)
    parts += skirt.rafters((half + reach, depth + reach), "wa_wood")
    ux, uz = ex - SKIRT_STOP, ez - SKIRT_STOP
    deck, uhead = y0 + DECK, y0 + UPPER_HEAD
    parts.append(g.box("upper-base", (cx, (y0 + SKIRT_TOP - 0.3 + deck) / 2, zc),
                       (2 * ux, deck - y0 - SKIRT_TOP + 0.3, 2 * uz), VERMILION))
    parts.append(g.box("deck", (cx, deck - 0.15, zc), (2 * (ux + BALCONY), 0.3, 2 * (uz + BALCONY)), "wa_wood"))
    bx, bz = ux + BALCONY - 0.15, uz + BALCONY - 0.15
    for k, (a, b) in enumerate((((-bx, -bz), (bx, -bz)), ((-bx, bz), (bx, bz)), ((-bx, -bz), (-bx, bz)),
                                ((bx, -bz), (bx, bz)))):
        parts += wa.railing(f"balcony-{k}", (cx + a[0], zc + a[1]), (cx + b[0], zc + b[1]), deck, 1.0, VERMILION)
    upper_xs = [-ux + 2 * ux * k / 5 for k in range(6)]
    frame, upurlin, ureach = _frame("upper", upper_xs, uz, deck, uhead, cx, zc, 0.36, UPPER_BRACKET)
    parts += frame
    parts.append(g.box("upper-walls", (cx, (deck + uhead - 0.5) / 2, zc),
                       (2 * ux - 0.3, uhead - 0.5 - deck, 2 * uz - 0.3), "wa_plaster"))
    for z in (zc - uz - 0.1, zc + uz + 0.1):            # lattice windows, and a door in the middle bay
        for k in range(5):
            a, b = (cx + upper_xs[k] + 0.45, z), (cx + upper_xs[k + 1] - 0.45, z)
            kind = VERMILION if k == 2 else "wa_grille"
            parts.append(wa.panel(f"upper-{z:.0f}-{k}", a, b, deck + 0.6, uhead - 1.6, 0.12, kind))
    uex, uez = ux + UPPER_OVERHANG, uz + UPPER_OVERHANG
    roof_eave = wa.eave_height(y0 + RIDGE, uez, 0.4, uez - uz - ureach, upurlin + 0.17 + 0.5)
    roof = wa.Roof("irimoya", (cx, zc), (uex, uez), roof_eave, y0 + RIDGE, rise=0.7, rise_len=5.0, camber=0.4,
                   gable=GABLE, verge=0.9, thickness=0.5, rows=8)
    parts += roof.panels("wa_tile") + roof.soffits("wa_wood") + roof.ridges("wa_tile", height=1.2, width=0.8)
    parts += roof.gables(VERMILION, VERMILION)
    parts += roof.rafters((ux + ureach, uz + ureach), "wa_wood")
    return parts


def lantern_parts(m: dict[str, Any]) -> list[g.MeshData]:
    """The great lantern in the passage and two bronze lanterns under the front head beam."""
    (_, y0, z0), (_, _, z1) = m["min"], m["max"]
    cx, top = centre_x(m), y0 + LOWER_HEAD - 0.5
    parts = wa.cyber_lantern("great", cx, top, (z0 + z1) / 2, LANTERN_H, LANTERN_R, 1, "neon_violet", "led")
    profile = [(0.0, 0.0), (0.35, 0.15), (0.45, 1.3), (0.75, 1.45), (0.2, 1.9), (0.0, 2.05)]
    for sx in (-1, 1):
        x = cx + sx * 1.9
        parts.append(wa.lathe(f"bronze{sx:+d}", (x, top - 2.05, z0 + 0.4), profile, 6, "wa_bronze"))
        parts.append(g.torus(f"bronze-led{sx:+d}", (x, top - 0.65, z0 + 0.4), 0.72, 0.04, 12, 6, "led"))
        parts.append(g.cylinder(f"bronze-chain{sx:+d}", (x, top, z0 + 0.4), 0.05, 0.6, 6, "wa_bronze"))
    return parts


def sandal_parts(m: dict[str, Any]) -> list[g.MeshData]:
    """The pair of great straw sandals on the north walls of the guardian bays."""
    y0, z1 = m["min"][1], m["max"][2]
    cx, cols = centre_x(m), columns(m)
    w, h = SANDAL
    outline = [(w / 2 * math.sin(math.tau * k / 20) * (0.85 + 0.15 * math.cos(math.tau * k / 20)),
                h / 2 * math.cos(math.tau * k / 20)) for k in range(20)]
    parts = []
    for sx in (-1, 1):
        x = cx + sx * (cols[0] + cols[1]) / 2
        centre = (x, y0 + 1.6 + h / 2, z1 + 0.35)
        parts.append(wa.slab(f"sandal{sx:+d}", outline, centre, (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), 0.4, "wa_straw"))
        for k, dy in enumerate((h * 0.18, -h * 0.12)):
            parts.append(g.box(f"sandal-strap{sx:+d}{k}", (x, centre[1] + dy, z1 + 0.6), (w * 0.9, 0.14, 0.12),
                               "wa_black"))
    return parts


def sponsor_screens(m: dict[str, Any]) -> list[Screen]:
    """Stage 4b: the sponsors' holograms over the end of Nakamise, above the lower roof (Spec 5.2: a cultural
    asset as a corporate billboard), one per sponsor of ``signage.SPONSORS``. #288: AR advert devices hung on the
    gate, a face to the south and one to the north (read from the precinct too)."""
    y0, z0 = m["min"][1], m["min"][2]
    return [device(f"sponsor-{k}", "sponsor", "hozomon",
                   two_sided((centre_x(m) + dx, y0 + SPONSOR_Y, z0 - SPONSOR_OUT), 180.0, SPONSOR_DEPTH),
                   SPONSOR_W, SPONSOR_W / 2)
            for k, dx in enumerate(SPONSOR_DX)]


@register("hozomon")
def hozomon_assemblies(data: dict[str, Any]) -> list[g.Assembly]:
    m = next(x for x in data["masses"] if x["id"] == "gate-hozomon")
    origin = (0.0, 0.0, 0.0)
    parts = hozomon_parts(m)
    (_, y0, z0), (_, _, z1) = m["min"], m["max"]
    meta = {"masses": [], "parent": "hozomon"}
    head = y0 + LOWER_HEAD
    cameras = [g.Assembly("camera", f"hozomon-camera-{side}", "hozomon", origin,
                          fittings.placed(fittings.camera(yaw, 25.0), (centre_x(m) + sx * 4.5, head - 0.25, z)),
                          dict(meta))
               for side, z, yaw, sx in (("s", z0 - 0.2, 180.0, -1), ("n", z1 + 0.2, 0.0, 1))]
    band = signage.lantern_band("hozomon-lantern-band", "hozomon-lanterns", "hozomon", centre_x(m),
                                y0 + LOWER_HEAD - 0.5 - LANTERN_H / 2, (z0 + z1) / 2, LANTERN_R, "band_hozomon")
    return [g.Assembly("gate", "hozomon", "hozomon", origin, parts, {"masses": [m["id"]], "occludes": []}),
            g.Assembly("lantern", "hozomon-lanterns", "hozomon", origin, lantern_parts(m), {"masses": []}),
            band,
            g.Assembly("sandals", "hozomon-sandals", "hozomon", origin, sandal_parts(m), {"masses": []}),
            g.Assembly("leds", "hozomon-leds", "hozomon", origin, fittings.eave_leds(parts, "led"), dict(meta)),
            *cameras]
