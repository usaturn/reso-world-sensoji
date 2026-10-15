"""Sector ``gate``: Kaminarimon (雷門) and its great lantern (Spec 4.1, 5.2; stage 2a).

An eight-legged gate (八脚門) about 1.3 times the real one under a gabled tiled roof (切妻造): three rows of
pillars (front, centre, back) on the layout footprint, the passage in the middle bay, and the side bays
closed by screens, where the wind and thunder gods stand from stage 5. The lantern hangs from the centre
head beam over the passage and is its own object, so stage 4 can wrap its electronic band around it.
"""
from __future__ import annotations

from typing import Any

from modeling.asakusa01 import geometry as g
from modeling.asakusa01 import fittings, signage
from modeling.asakusa01 import wa
from modeling.asakusa01.layout import centre_x
from modeling.asakusa01.sectors import register

HEAD = 8.8              # top of the head beams (頭貫) above the gate floor
MAIN_R, SIDE_R = 0.45, 0.36
BRACKET = 0.75          # bracket set scale
RIDGE = 13.5            # roof top at the ridge (the ridge tiles rise about 1.5 m above it)
OVERHANG = 2.7          # eaves beyond the front and back pillar rows
VERGE = 1.8             # roof ends beyond the gable walls
LANTERN_H, LANTERN_R = 5.0, 2.0
VERMILION = "wa_vermilion"
GUIDE_W = 2.4           # the plaza guide's two holo panels (4:1)
# Centre height and z of the Nakamise sign: between the first two lantern rows of ``overhead`` (z 17.0 and 22.7),
# where visitors see it through the passage under the great lantern.
NAKAMISE_HOLO = (6.5, 19.8)


def kaminarimon_parts(m: dict[str, Any]) -> list[g.MeshData]:
    (x0, y0, z0), (x1, _, z1) = m["min"], m["max"]
    cx, zc = centre_x(m), (z0 + z1) / 2
    hw, half, depth = m["opening"]["half_width"], (x1 - x0) / 2, (z1 - z0) / 2
    xs_in, xs_out = hw + MAIN_R, half - MAIN_R
    head = y0 + HEAD
    parts = [g.box("floor", (cx, y0 + 0.06, zc), (2 * half + 1.0, 0.12, 2 * depth + 1.0), "wa_stone")]
    for iz, z in enumerate((z0, zc, z1)):
        r = MAIN_R if iz == 1 else SIDE_R
        for sx in (-1, 1):
            for k, xo in enumerate((xs_in, xs_out)):
                parts += wa.pillar(f"pillar-{iz}{sx:+d}{k}", cx + sx * xo, z, y0, head, r, VERMILION, "wa_stone")
        parts.append(g.box(f"head-beam-{iz}", (cx, head - 0.2, z), (2 * half + 0.6, 0.4, 0.36), VERMILION))
    wall_top = head - 0.4
    for sx in (-1, 1):
        for xo in (xs_in, xs_out):
            parts.append(g.box(f"tie-{sx:+d}{xo:.0f}", (cx + sx * xo, head - 0.75, zc), (0.32, 0.5, 2 * depth),
                               VERMILION))
        a, b = cx + sx * xs_in, cx + sx * xs_out
        lo, hi = min(a, b), max(a, b)
        for z, side in ((z0, "s"), (z1, "n")):           # statue bays: screens towards the street and the shops
            parts.append(wa.panel(f"kick-{side}{sx:+d}", (lo, z), (hi, z), y0, y0 + 1.2, 0.2, VERMILION))
            parts += wa.grille(f"screen-{side}{sx:+d}", (lo, z), (hi, z), y0 + 1.2, head - 2.2, "wa_grille")
            parts.append(wa.panel(f"transom-{side}{sx:+d}", (lo, z), (hi, z), head - 2.2, wall_top, 0.16, VERMILION))
            parts.append(g.box(f"plinth-{side}{sx:+d}", ((lo + hi) / 2, y0 + 0.6, (z + zc) / 2),
                               (hi - lo - 1.0, 1.2, depth - 0.8), "wa_black"))
        parts.append(wa.panel(f"partition{sx:+d}", (lo, zc), (hi, zc), y0, wall_top, 0.2, "wa_dark"))
        parts.append(wa.panel(f"inner-wall{sx:+d}", (a, z0), (a, z1), y0, wall_top, 0.2, VERMILION))
        parts.append(wa.panel(f"outer-wall{sx:+d}", (b, z0), (b, z1), y0, wall_top, 0.2, "wa_plaster"))
    for iz, (z, out) in enumerate(((z0, (0.0, -1.0)), (z1, (0.0, 1.0)))):
        for sx in (-1, 1):
            for k, xo in enumerate((xs_in, xs_out)):
                dirs = [out] + ([(float(sx), 0.0)] if k == 1 else [])
                parts += wa.bracket(f"bracket-{iz}{sx:+d}{k}", cx + sx * xo, head, z, dirs, BRACKET, VERMILION)
    purlin_top, reach = head + 1.2 * BRACKET, 1.3 * BRACKET
    for z, sz in ((z0, -1), (z1, 1)):
        parts.append(g.box(f"purlin-{'n' if sz > 0 else 's'}", (cx, purlin_top - 0.18, z + sz * reach),
                           (2 * half + 2 * VERGE - 0.4, 0.36, 0.36), VERMILION))
    ez = depth + OVERHANG
    eave_y = wa.eave_height(y0 + RIDGE, ez, 0.35, ez - depth - reach, purlin_top + 0.17 + 0.45)
    roof = wa.Roof("kirizuma", (cx, zc), (half + VERGE, ez), eave_y, y0 + RIDGE, rise=0.45, rise_len=4.0, camber=0.35,
                   verge=VERGE, thickness=0.45)
    parts += roof.panels("wa_tile") + roof.soffits("wa_wood") + roof.ridges("wa_tile", height=1.0, width=0.7)
    parts += roof.gables("wa_plaster", VERMILION, head, depth)
    parts += roof.rafters((half + VERGE - 0.3, depth + reach), "wa_wood")
    return parts


def lantern_parts(m: dict[str, Any]) -> list[g.MeshData]:
    (_, y0, z0), (_, _, z1) = m["min"], m["max"]
    return wa.lantern("lantern", centre_x(m), y0 + HEAD - 0.4, (z0 + z1) / 2, LANTERN_H, LANTERN_R, "wa_lantern",
                      "wa_black", "wa_bronze")


@register("gate")
def gate_assemblies(data: dict[str, Any]) -> list[g.Assembly]:
    m = next(x for x in data["masses"] if x["id"] == "gate-kaminarimon")
    parts = kaminarimon_parts(m)
    return [g.Assembly("gate", "kaminarimon", "gate", (0.0, 0.0, 0.0), parts, {"masses": [m["id"]], "occludes": []}),
            g.Assembly("lantern", "kaminarimon-lantern", "gate", (0.0, 0.0, 0.0), lantern_parts(m), {"masses": []}),
            *fitting_assemblies(m, parts),
            *sign_assemblies(m, next(x for x in data["masses"] if x["id"] == "plaza-guide-stand"))]


def fitting_assemblies(m: dict[str, Any], parts: list[g.MeshData]) -> list[g.Assembly]:
    """Stage 4a: eave LEDs, cameras on the front and back head beams, cables wound up the outer front pillars
    (the passage pillars would put the cables into the passage)."""
    (x0, y0, z0), (x1, _, z1) = m["min"], m["max"]
    cx, hw, half = centre_x(m), m["opening"]["half_width"], (x1 - x0) / 2
    head = y0 + HEAD
    meta = {"masses": [], "parent": "kaminarimon"}
    out = [g.Assembly("leds", "kaminarimon-leds", "gate", (0.0, 0.0, 0.0),
                      fittings.eave_leds(parts, "led_magenta"), dict(meta))]
    for side, z, yaw, sx in (("s", z0 - 0.18, 180.0, 1), ("n", z1 + 0.18, 0.0, -1)):
        mount = (cx + sx * (hw + 1.2), head - 0.2, z)
        out.append(g.Assembly("camera", f"kaminarimon-camera-{side}", "gate", (0.0, 0.0, 0.0),
                              fittings.placed(fittings.camera(yaw, 25.0), mount), dict(meta)))
    x_out = half - MAIN_R                                # the outer pillars of the front row
    # The outer wall runs north from each pillar and the screens run towards the passage, so the cables keep
    # to the street side and the outside of the gate (20 degrees clear of either panel).
    sweeps = {1: (20.0, 250.0), -1: (110.0, 340.0)}
    cables = [fittings.cable_wrap(f"cable{sx:+d}{k}", cx + sx * x_out, z0, y0 + 0.3, head - 0.4, SIDE_R, 2.5 + 0.5 * k,
                                  1.3 * k, sweeps[sx])
              for sx in (-1, 1) for k in range(2)]
    out.append(g.Assembly("cables", "kaminarimon-cables", "gate", (0.0, 0.0, 0.0), cables, dict(meta)))
    return out


def sign_assemblies(m: dict[str, Any], stand: dict[str, Any]) -> list[g.Assembly]:
    """Stage 4b: the e-paper band round the great lantern, and the free-standing holograms of this sector (Spec 6.3):
    the multilingual guide on its stand on the plaza, and the Nakamise sign over the street behind the gate."""
    (_, y0, z0), (_, _, z1) = m["min"], m["max"]
    cx = centre_x(m)
    band = signage.lantern_band("kaminarimon-lantern-band", "kaminarimon-lantern", "gate", cx,
                                y0 + HEAD - 0.4 - LANTERN_H / 2, (z0 + z1) / 2, LANTERN_R, "band_kaminarimon")
    (sx0, sy0, sz0), (sx1, sy1, sz1) = stand["min"], stand["max"]
    sx, sz = (sx0 + sx1) / 2, (sz0 + sz1) / 2
    post = [g.box("post", (sx, (sy0 + sy1 - 0.08) / 2, sz), (sx1 - sx0 - 0.06, sy1 - sy0 - 0.08, sz1 - sz0 - 0.06),
                  "bldg_metal"),
            g.box("emitter", (sx, sy1 - 0.04, sz), (sx1 - sx0, 0.08, sz1 - sz0), "led")]
    guide = [signage.holo_panel("guide-senso-ji", (sx, sy1 + 0.55, sz), GUIDE_W, 3, 180.0),     # SENSO-JI ↑ (north)
             signage.holo_panel("guide-kaminarimon", (sx, sy1 + 1.25, sz), GUIDE_W, 4, 180.0)]
    y, z = NAKAMISE_HOLO
    return [band,
            g.Assembly("stand", "plaza-guide-post", "gate", (0.0, 0.0, 0.0), post, {"masses": [stand["id"]]}),
            g.Assembly("holo", "plaza-guide", "gate", (0.0, 0.0, 0.0), guide,
                       {"masses": [], "parent": "plaza-guide-post"}),
            g.Assembly("holo", "nakamise-holo", "gate", (0.0, 0.0, 0.0),
                       [signage.holo_panel("nakamise", (cx, y0 + y, z), 4.8, 5, 180.0)], {"masses": []})]
