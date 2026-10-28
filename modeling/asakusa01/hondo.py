"""Sector ``hondo``: the main hall (本堂), its step canopy and great lantern, and the walls beside it (stage 2a).

A raised hall about 36 m wide under a steep hip-and-gable roof (入母屋造). Visitors climb the front steps
to the porch in front of the outer hall (外陣) and stop there; the hall itself stays closed. The step
canopy (向拝) runs out over the steps on two posts. The hall runs on past the walkable range to the north
so the roof can have its real proportions; only its front and sides are seen.
"""
from __future__ import annotations

from typing import Any

from modeling.asakusa01 import geometry as g
from modeling.asakusa01 import fittings, signage
from modeling.asakusa01 import shapes, wa
from modeling.asakusa01.layout import centre_x
from modeling.asakusa01.sectors import register

HEAD = 10.6             # head beams above the ground
PILLAR_R = 0.5
BRACKET = 1.1
OVERHANG = 3.5
RIDGE = 27.7
CAMBER = 0.45
BAYS_FRONT, BAYS_SIDE = 7, 6
CANOPY_OUT = 1.2        # the canopy eave beyond its posts
LANTERN_BACK = 2.4      # the lantern beam behind the canopy posts
LANTERN_H, LANTERN_R = 3.6, 1.35
VERMILION = "wa_vermilion"


def _masses(data: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {m["id"]: m for m in data["masses"] if m["sector"] == "hondo"}


def _box(name: str, lo: list[float], hi: list[float], material: str) -> g.MeshData:
    return g.box(name, [(lo[k] + hi[k]) / 2 for k in range(3)], [hi[k] - lo[k] for k in range(3)], material)


def _lantern_beam(ms: dict[str, dict[str, Any]]) -> tuple[float, float, float]:
    """Centre x, underside and z of the beam the great lantern hangs from."""
    post = ms["hondo-post-w"]
    return centre_x(ms["hondo"]), post["max"][1] - 1.0, (post["min"][2] + post["max"][2]) / 2 + LANTERN_BACK


def hall_parts(ms: dict[str, dict[str, Any]]) -> list[g.MeshData]:
    hall, porch, steps = ms["hondo"], ms["hondo-porch"], ms["hondo-steps"]
    (x0, y0, z0), (x1, _, z1) = hall["min"], hall["max"]
    cx, zc, half, depth = centre_x(hall), (z0 + z1) / 2, (x1 - x0) / 2, (z1 - z0) / 2
    floor = porch["max"][1]
    head = y0 + HEAD
    parts = [_box("base", [x0, y0, z0], [x1, floor, z1], "wa_stone"),
             _box("porch", porch["min"], porch["max"], "wa_wood")]
    parts += shapes.flight("steps", steps["treads"], "wa_stone")
    post = half - PILLAR_R                                # side and back pillars stand on the base, not over its edge
    front = [cx - post + 2 * post * k / BAYS_FRONT for k in range(BAYS_FRONT + 1)]
    side = [z0 + (2 * depth - PILLAR_R) * k / BAYS_SIDE for k in range(BAYS_SIDE + 1)]
    for x in front:
        parts += wa.pillar(f"pillar-s{x:+.0f}", x, z0, floor, head, PILLAR_R, VERMILION)
    for sx in (-1, 1):
        for z in side[1:]:
            parts += wa.pillar(f"pillar-{sx:+d}-{z:.0f}", cx + sx * post, z, floor, head, PILLAR_R, VERMILION)
    parts.append(_box("walls", [x0 + 0.2, floor, z0 + 0.2], [x1 - 0.2, head, z1 - 0.2], "wa_plaster"))
    for k in range(BAYS_FRONT):                           # lattice doors and transoms across the front
        a, b = (front[k] + PILLAR_R + 0.1, z0 - 0.15), (front[k + 1] - PILLAR_R - 0.1, z0 - 0.15)
        parts.append(wa.panel(f"door-{k}", a, b, floor, head - 3.2, 0.12, "wa_grille"))
        parts.append(wa.panel(f"door-frame-{k}", a, b, head - 3.2, head - 2.8, 0.2, VERMILION))
        parts.append(wa.panel(f"transom-{k}", a, b, head - 2.8, head - 0.6, 0.12, VERMILION))
    for z in (z0, side[-1]):
        parts.append(g.box(f"head-{z:.0f}", (cx, head - 0.3, z), (2 * post + 0.6, 0.6, 0.45), VERMILION))
    for sx in (-1, 1):
        parts.append(g.box(f"head{sx:+d}", (cx + sx * post, head - 0.3, (z0 + side[-1]) / 2),
                           (0.45, 0.6, side[-1] - z0 + 0.6), VERMILION))
    for x in front:
        dirs = [(0.0, -1.0)] + ([(1.0 if x > cx else -1.0, 0.0)] if x in (front[0], front[-1]) else [])
        parts += wa.bracket(f"bracket-s{x:+.0f}", x, head, z0, dirs, BRACKET, VERMILION)
    for sx in (-1, 1):
        for z in side[1:]:
            dirs = [(float(sx), 0.0)] + ([(0.0, 1.0)] if z == side[-1] else [])
            parts += wa.bracket(f"bracket-{sx:+d}-{z:.0f}", cx + sx * post, head, z, dirs, BRACKET, VERMILION)
    top, reach = head + 1.2 * BRACKET, 1.3 * BRACKET
    for z in (z0 - reach, z1 + reach):
        parts.append(g.box(f"purlin-{z:.0f}", (cx, top - 0.2, z), (2 * (half + reach) + 0.4, 0.4, 0.4), VERMILION))
    for sx in (-1, 1):
        parts.append(g.box(f"purlin{sx:+d}", (cx + sx * (half + reach), top - 0.2, zc),
                           (0.4, 0.4, 2 * (depth + reach) + 0.4), VERMILION))
    ex, ez = half + OVERHANG, depth + OVERHANG
    eave = wa.eave_height(y0 + RIDGE, ez, CAMBER, ez - depth - reach, top + 0.17 + 0.6)
    roof = wa.Roof("irimoya", (cx, zc), (ex, ez), eave, y0 + RIDGE, rise=0.9, rise_len=7.0, camber=CAMBER,
                   gable=ex - 0.5 * ez - 0.75, verge=0.75, thickness=0.6, rows=10, cell=2.0)
    parts += roof.panels("wa_tile") + roof.soffits("wa_wood") + roof.ridges("wa_tile", height=1.5, width=1.0)
    parts += roof.gables(VERMILION, VERMILION)
    parts += roof.rafters((half + reach, depth + reach), "wa_wood", spacing=1.0)
    parts += canopy_parts(ms, roof)
    for rail_id in ("hondo-rail-w", "hondo-rail-e", "hondo-rail-w-end", "hondo-rail-e-end"):
        (ax, ay, az), (bx, by, bz) = ms[rail_id]["min"], ms[rail_id]["max"]
        mx, mz = (ax + bx) / 2, (az + bz) / 2
        a, b = ((ax, mz), (bx, mz)) if bx - ax > bz - az else ((mx, az), (mx, bz))
        parts += wa.railing(rail_id, a, b, ay, by - ay, VERMILION)
    return parts


def canopy_parts(ms: dict[str, dict[str, Any]], roof: wa.Roof) -> list[g.MeshData]:
    """The step canopy (向拝): two posts, a tie beam, beams back to the hall, the lantern beam, and a roof
    slope whose ridge hides under the main eave."""
    y0, z0 = ms["hondo"]["min"][1], ms["hondo"]["min"][2]
    posts = [ms["hondo-post-w"], ms["hondo-post-e"]]
    post_z, post_top = (posts[0]["min"][2] + posts[0]["max"][2]) / 2, posts[0]["max"][1]
    xs = [(p["min"][0] + p["max"][0]) / 2 for p in posts]
    mid, span = (xs[0] + xs[1]) / 2, xs[1] - xs[0]
    parts: list[g.MeshData] = []
    for p, x in zip(posts, xs):
        parts += wa.pillar(f"canopy-post{x:+.0f}", x, post_z, y0, post_top, (p["max"][0] - p["min"][0]) / 2,
                           VERMILION, "wa_stone")
        parts.append(g.box(f"canopy-beam{x:+.0f}", (x, post_top - 0.6, (post_z + z0) / 2), (0.4, 0.5, z0 - post_z),
                           VERMILION))
    parts.append(g.box("canopy-tie", (mid, post_top - 0.3, post_z), (span + 0.8, 0.6, 0.45), VERMILION))
    _, beam_low, beam_z = _lantern_beam(ms)
    parts.append(g.box("lantern-beam", (mid, beam_low + 0.2, beam_z), (span, 0.4, 0.35), VERMILION))
    back = roof.centre[1] - roof.eave[1] + 1.6
    canopy = wa.Roof("kirizuma", (mid, back), (span / 2 + CANOPY_OUT, back - post_z + CANOPY_OUT), post_top + 0.5,
                     roof.underside(1.6, mid) - 0.1, rise=0.4, rise_len=3.0, camber=0.2, verge=0.6, thickness=0.4,
                     rows=4)
    slope = canopy.panels("wa_tile") + canopy.soffits("wa_wood") + canopy.ridges("wa_tile", height=0.6, width=0.5)
    slope += canopy.rafters((canopy.eave[0] - 0.4, back - post_z), "wa_wood")
    return parts + [p for p in slope if not p.name.startswith("ridge") and g.bounds([p])[1][2] <= back + 0.3]


def wall_parts(m: dict[str, Any]) -> list[g.MeshData]:
    """A plastered wall block with a stone footing and a tiled coping (築地塀) beside the hall."""
    (x0, y0, z0), (x1, y1, z1) = m["min"], m["max"]
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    return [_box(f"{m['id']}-body", [x0, y0, z0 + 0.1], [x1, y1 - 1.0, z1 - 0.1], "wa_plaster"),
            _box(f"{m['id']}-footing", [x0, y0, z0], [x1, y0 + 1.0, z1], "wa_stone"),
            shapes.frustum(f"{m['id']}-coping", (cx, y1 - 1.0, cz), (x1 - x0, z1 - z0), (x1 - x0, 0.4), 1.0, "wa_tile")]


def lantern_parts(ms: dict[str, dict[str, Any]]) -> list[g.MeshData]:
    x, beam_low, z = _lantern_beam(ms)
    return wa.cyber_lantern("lantern", x, beam_low, z, LANTERN_H, LANTERN_R, 2, "led_gold", "led", band_h=0.6)


@register("hondo")
def hondo_assemblies(data: dict[str, Any]) -> list[g.Assembly]:
    ms = _masses(data)
    hall_ids = [mid for mid, m in ms.items() if m.get("group") == "hondo"]
    # Not named "hondo": the placeholder of that name is pruned, not moved into this sector.
    hall = hall_parts(ms)
    out = [g.Assembly("hondo", "hondo-hall", "hondo", (0.0, 0.0, 0.0), hall, {"masses": hall_ids, "occludes": ["hondo"]}),
           g.Assembly("leds", "hondo-hall-leds", "hondo", (0.0, 0.0, 0.0), fittings.eave_leds(hall, "led_amber"),
                      {"masses": [], "parent": "hondo-hall"}),
           g.Assembly("lantern", "hondo-lantern", "hondo", (0.0, 0.0, 0.0), lantern_parts(ms), {"masses": []})]
    x, beam_low, z = _lantern_beam(ms)                  # stage 4b: the lantern's electronic band
    out.append(signage.lantern_band("hondo-lantern-band", "hondo-lantern", "hondo", x, beam_low - LANTERN_H / 2, z,
                                    LANTERN_R, "band_hondo", height=0.6))
    for mid in ("wall-w", "wall-e"):
        out.append(g.Assembly("wall", f"hondo-{mid}", "hondo", (0.0, 0.0, 0.0), wall_parts(ms[mid]),
                              {"masses": [mid], "occludes": [mid]}))
    return out
