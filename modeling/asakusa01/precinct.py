"""Sector ``precinct``: the five-storey pagoda (五重塔) on its stone platform (stage 2a).

The fair stalls are sector ``fair`` and the incense burner and the fortune machine sector ``props`` (stage 5). The
pagoda's five
tiers taper upwards; each lower tier carries a skirt roof whose top ring is the balcony of the next tier,
the top tier has a pyramid roof, and the finial (相輪) rises on a mast (it doubles as an antenna in stage 4).
"""
from __future__ import annotations

from typing import Any

from modeling.asakusa01 import geometry as g
from modeling.asakusa01 import fittings
from modeling.asakusa01 import wa
from modeling.asakusa01.layout import centre_x
from modeling.asakusa01.sectors import register

PLATFORM = 1.2
BODY_HALF = (4.2, 3.8, 3.4, 3.0, 2.6)      # half width of each tier's walls
BODY_H = (5.4, 3.6, 3.6, 3.6, 3.6)
GAP = 2.2                                  # from a tier's head beams to the next tier's floor
OVERHANG = 2.7
BALCONY = 0.6
APEX = 4.3                                 # pyramid roof: apex above the top tier's head beams
FINIAL = 19.2                              # mast of the finial above the apex
SCALE = (0.8, 0.7, 0.7, 0.7, 0.7)


def _tier(i: int, cx: float, cz: float, base: float) -> tuple[list[g.MeshData], float, float]:
    """Walls, pillars, head beams, bracket sets and purlins of tier ``i``; returns parts, purlin top, reach."""
    b, s = BODY_HALF[i], SCALE[i]
    head = base + BODY_H[i]
    parts = [g.box(f"t{i}-walls", (cx, (base + head) / 2, cz), (2 * b - 0.3, head - base, 2 * b - 0.3), "wa_plaster")]
    xs = [-b, -b / 3, b / 3, b]
    for x in xs:
        for z in xs:
            if x in (-b, b) or z in (-b, b):
                parts += wa.pillar(f"t{i}-pillar{x:+.1f}{z:+.1f}", cx + x, cz + z, base, head, 0.28, "wa_vermilion")
    for k, (dx, dz) in enumerate(((0.0, -1.0), (0.0, 1.0), (-1.0, 0.0), (1.0, 0.0))):
        door = (cx + dx * (b + 0.02), cz + dz * (b + 0.02))
        a = (door[0] - abs(dz) * b / 3, door[1] - abs(dx) * b / 3)
        c = (door[0] + abs(dz) * b / 3, door[1] + abs(dx) * b / 3)
        parts.append(wa.panel(f"t{i}-door{k}", a, c, base + 0.3, head - 0.9, 0.12, "wa_vermilion"))
        parts.append(g.box(f"t{i}-head{k}", (cx + dx * b, head - 0.2, cz + dz * b),
                           (abs(dz) * (2 * b + 0.4) + abs(dx) * 0.35, 0.4, abs(dx) * (2 * b + 0.4) + abs(dz) * 0.35),
                           "wa_vermilion"))
    for x in xs:
        for z in xs:
            if x in (-b, b) or z in (-b, b):
                dirs = ([(0.0, -1.0)] if z == -b else []) + ([(0.0, 1.0)] if z == b else [])
                dirs += ([(-1.0, 0.0)] if x == -b else []) + ([(1.0, 0.0)] if x == b else [])
                parts += wa.bracket(f"t{i}-bracket{x:+.1f}{z:+.1f}", cx + x, head, cz + z, dirs, s, "wa_vermilion")
    top, reach = head + 1.2 * s, 1.3 * s
    for k, (dx, dz) in enumerate(((0.0, -1.0), (0.0, 1.0), (-1.0, 0.0), (1.0, 0.0))):
        r = b + reach
        parts.append(g.box(f"t{i}-purlin{k}", (cx + dx * r, top - 0.15, cz + dz * r),
                           (abs(dz) * (2 * r + 0.3) + abs(dx) * 0.3, 0.3, abs(dx) * (2 * r + 0.3) + abs(dz) * 0.3),
                           "wa_vermilion"))
    return parts, top, reach


def pagoda_parts(m: dict[str, Any]) -> list[g.MeshData]:
    (x0, y0, z0), (x1, _, z1) = m["min"], m["max"]
    cx, cz = centre_x(m), (z0 + z1) / 2
    parts: list[g.MeshData] = [g.box("platform", (cx, y0 + PLATFORM / 2, cz), (x1 - x0, PLATFORM, z1 - z0), "wa_stone")]
    base = y0 + PLATFORM
    for i in range(5):
        tier, purlin, reach = _tier(i, cx, cz, base)
        parts += tier
        b, e = BODY_HALF[i], BODY_HALF[i] + OVERHANG
        head = base + BODY_H[i]
        if i < 4:
            nxt = base + BODY_H[i] + GAP                       # next tier's floor
            stop = e - (BODY_HALF[i + 1] + BALCONY)
            eave = wa.eave_height(nxt, stop, 0.3, e - b - reach, purlin + 0.17 + 0.45)
            roof = wa.Roof("skirt", (cx, cz), (e, e), eave, nxt, rise=0.8, rise_len=3.5, camber=0.3, stop=stop,
                           rows=4)
            deck_half = BODY_HALF[i + 1] + BALCONY
            parts.append(g.box(f"t{i + 1}-deck", (cx, nxt - 0.1, cz), (2 * deck_half, 0.3, 2 * deck_half),
                               "wa_wood"))
            r = deck_half - 0.1
            for k, (a, c) in enumerate((((-r, -r), (r, -r)), ((-r, r), (r, r)), ((-r, -r), (-r, r)),
                                        ((r, -r), (r, r)))):
                parts += wa.railing(f"t{i + 1}-rail{k}", (cx + a[0], cz + a[1]), (cx + c[0], cz + c[1]), nxt + 0.05,
                                    0.8, "wa_vermilion", post_spacing=1.6)
            base = nxt
        else:
            apex = head + APEX
            eave = wa.eave_height(apex, e, 0.3, e - b - reach, purlin + 0.17 + 0.45)
            roof = wa.Roof("hogyo", (cx, cz), (e, e), eave, apex, rise=0.8, rise_len=3.5, camber=0.3, rows=5)
        parts += roof.panels("wa_tile") + roof.soffits("wa_wood")
        parts += roof.ridges("wa_tile", height=0.5, width=0.45, segments=4)
        parts += roof.rafters((b + reach, b + reach), "wa_wood", spacing=1.0)
    parts += finial(cx, apex, cz)
    return parts


def finial(cx: float, y: float, cz: float) -> list[g.MeshData]:
    """The finial (相輪): base box, inverted bowl, nine rings on a mast, flame screen and jewel."""
    parts = [g.box("finial-base", (cx, y + 0.4, cz), (1.8, 0.8, 1.8), "wa_bronze"),
             wa.lathe("finial-bowl", (cx, y + 0.8, cz), [(0.9, 0.0), (0.85, 0.6), (0.5, 1.1), (0.25, 1.3)], 12,
                      "wa_bronze"),
             g.cylinder("finial-mast", (cx, y + 2.0 + FINIAL / 2 - 1.0, cz), 0.16, FINIAL - 2.0, 8, "wa_bronze")]
    for k in range(9):
        parts.append(g.cylinder(f"finial-ring{k}", (cx, y + 3.4 + 1.05 * k, cz), 0.75 - 0.03 * k, 0.16, 12, "wa_gold"))
    flame = y + 3.4 + 1.05 * 9 + 0.6
    for k in range(4):
        dx, dz = ((1, 0), (0, 1), (-1, 0), (0, -1))[k]
        parts.append(wa.slab(f"finial-flame{k}", [(-0.15, 0.0), (0.15, 0.0), (0.55, 1.2), (0.0, 2.3), (-0.55, 1.2)],
                             (cx + dx * 0.25, flame, cz + dz * 0.25), (abs(dz), 0.0, abs(dx)), (0.0, 1.0, 0.0), 0.08,
                             "wa_gold"))
    parts.append(wa.lathe("finial-jewel", (cx, y + FINIAL - 1.0, cz),
                          [(0.0, 0.0), (0.35, 0.35), (0.3, 0.7), (0.0, 1.0)], 10, "wa_gold"))
    return parts


@register("precinct")
def precinct_assemblies(data: dict[str, Any]) -> list[g.Assembly]:
    m = next(x for x in data["masses"] if x["id"] == "pagoda")
    # Not named "pagoda": the placeholder of that name is pruned, not moved into this sector.
    parts = pagoda_parts(m)
    lo, hi = g.bounds([p for p in parts if p.name == "finial-base"])
    meta = {"masses": [], "parent": "gojunoto"}
    return [g.Assembly("pagoda", "gojunoto", "precinct", (0.0, 0.0, 0.0), parts, {"masses": [m["id"]]}),
            g.Assembly("leds", "gojunoto-leds", "precinct", (0.0, 0.0, 0.0), fittings.eave_leds(parts, "led"), dict(meta)),
            g.Assembly("antenna", "gojunoto-antenna", "precinct", (0.0, 0.0, 0.0),
                       fittings.antenna((lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2), dict(meta))]
