"""Sector ``props``: the Meshy models of stage 5 put in place (Spec 5.2, 6.6; sub-issue B4).

The models (``assets/meshy/<name>/``, sub-issue B3) are Blender objects, so this generator only decides where each
one goes: an assembly with ``meta["meshy"]`` (asset, position, facing, scale, triangles) stands for one copy, and
its single part is the copy's bounding box turned to its facing (material ``PROXY``), so the layout tests, the
clearance tests of the other sectors and the budget see it. ``build.py`` appends the model there instead of
building the box; copies of one kind share one Blender mesh, and ``pipeline.share_meshes`` points them at one
StaticMesh in the unified manifest (Spec 6.6: the same kind reuses the same mesh).

* the wind and thunder gods on the plinths behind the screens of the Kaminarimon's south bays (風神 east, 雷神 west);
* goods on the counters of the open Nakamise shops whose names sell them (``SHOP_GOODS``), vendor droids behind three
  counters, a holo price tag over each of the goods (``signage.PRICE_TAGS``) and shoji partitions between
  neighbouring open shops — the tags and the partitions of a shop row are one object each;
* the fair's goods and machines on the mounts the stalls keep for them (``stalls``' ``meta["mounts"]``);
* the floor-standing props with a collider in their layout rooms (``layout.PROP_ROOMS``): the black car, the
  rickshaws and a tout on the plaza, the incense burner and the fortune machine, the kadomatsu at the post's door.
* the hondo's electronic offering box (Spec 4.1, 5.2; #87) on the porch in front of the outer hall, built from boxes
  here (not Meshy) in its layout mass ``offering-box`` (a collider).

Stage 7 (D) adds two effects as children of their models: the incense burner's smoke (Spec 6.5; crossed ribbons
whose wisps a Panner2D drifts up, the Spec's fallback for particles) and holo goldfish circling over the goldfish tub
(Spec 5.2 電脳金魚すくい; a sprite sheet on a sheet over the water).

A model's front is Resonite -Z (south) as B3 left it; ``facing`` is the bearing it is turned to. Nothing is random.
Props cannot be children of another sector's objects (``build.py`` looks for a parent in the sector's own scene),
so only the effects have a ``meta["parent"]``, a model of this sector.
"""
from __future__ import annotations

import json
import math
from functools import cache
from typing import Any

from modeling.asakusa01 import PROJECT_ROOT
from modeling.asakusa01 import geometry as g
from modeling.asakusa01 import gate, nakamise, shapes, signage, stalls
from modeling.asakusa01.sectors import register

MESHY_DIR = PROJECT_ROOT / "assets" / "meshy"
PROXY = "blockout"                # the stand-in box's material (never built)
STATUE_SCALE = 1.3                # like the gate, 1.3 times life size (3.4 m)
VENDOR_SCALE = 1.0
# Shop name (``signage.SHOP_NAMES``) -> the Meshy goods on its counter and how many.
SHOP_GOODS: dict[str, tuple[str, int]] = {
    "雷おこし": ("okoshi-display", 2), "人形焼": ("ningyoyaki-display", 1), "電脳木刀": ("bokken-stand", 2),
    "義体面": ("mask-rack", 1), "招き猫": ("maneki-neko", 2), "せんべい": ("okoshi-display", 1),
    "門松": ("kadomatsu", 2), "CYBER KATANA": ("bokken-stand", 1), "欢迎光临": ("maneki-neko", 1),
    "お面": ("mask-rack", 1), "雷おこし本舗": ("okoshi-display", 2), "PACHI-SOUVENIR": ("maneki-neko", 1),
    "人形焼本舗": ("ningyoyaki-display", 1),
}
VENDORS = ("人形焼", "CYBER KATANA", "人形焼本舗")
VENDOR_CLEAR = 0.02               # gap between a vendor's back and the shelves behind it
# Goods scale: each fits the counter's depth (0.55 m) with a few centimetres to spare.
GOODS = {"okoshi-display": 0.38, "ningyoyaki-display": 0.29, "bokken-stand": 1.0, "mask-rack": 0.7,
         "maneki-neko": 0.6, "kadomatsu": 0.6}
GOODS_AT = {1: (0.5,), 2: (0.25, 0.75)}           # along the counter, as a share of its length
BESIDE_VENDOR = {1: (0.8,), 2: (0.2, 0.8)}        # the same with a vendor in the middle behind the counter
TAG = (0.44, 0.11, 0.12)          # price tag: width, height, gap above its goods
PARTITION_TOP, KICK = 2.4, 0.3    # shoji partitions: top above the ground, kick board height
# Fair stall trade -> (asset, mount id, scale). Floor mounts and the mask wall put the prop's back to the stall's
# back wall; the junk pile reaches from there to just behind the counter, so customers see it over the counter.
STALL_PROPS: dict[str, tuple[str, str, float]] = {
    "shooting": ("prize-shelf", "prize-shelf", 0.74), "goldfish": ("goldfish-tub", "tank", 1.1),
    "lottery": ("junk-pile", "junk-pile", 0.62), "takoyaki": ("stall-griddle", "counter", 0.6),
    "yakisoba": ("stall-griddle", "counter", 0.6), "ikayaki": ("stall-griddle", "counter", 0.6),
    "masks": ("mask-rack", "mask-wall", 1.0),
}
AGAINST_WALL = ("prize-shelf", "junk-pile", "mask-wall")
# Stage 7 (D) effects. The smoke: SMOKE_RIBBONS ribbons crossed on the burner's axis from SMOKE_FROM of its height
# (the bowl's mouth under its roof) to SMOKE_RISE over its top, SMOKE_WIDTHS wide at the foot, just over the roof and
# at the top; the texture's period covers SMOKE_TILE (signs.SMOKE). The goldfish: a sheet FISH_SHARE of the tub's
# footprint at FISH_AT of its height (the water under the rim).
SMOKE_RIBBONS, SMOKE_FROM, SMOKE_RISE = 3, 0.62, 2.2
SMOKE_WIDTHS = (0.5, 1.1, 0.35)
SMOKE_TILE = (0.9, 3.6)
FISH_SHARE, FISH_AT = 0.8, 0.85
WALL_GAP = 0.03                   # from the stall's back edge (its tarp is 2 cm thick) to the prop's back
# #87: the offering box (賽銭箱) in its layout mass: a lacquered plinth and top frame round a wooden chest, slats
# across the top, gold corner plates, the 賽銭 plaque on the front, and on the frame's front ledge a payment screen on
# a post with a reader pad beside it (visitors hold up a hand to pay). Heights above the porch; the mass's height
# also covers the screen.
OFFERING_TOP, OFFERING_PLINTH, OFFERING_FRAME = 0.95, 0.1, 0.12   # box top, plinth and frame heights
OFFERING_INSET = 0.04             # the chest inside the plinth and the frame
OFFERING_LEDGE, OFFERING_RAIL = 0.18, 0.08                          # frame depth: front ledge, the other rails
OFFERING_SLATS = 6
OFFERING_PLAQUE = (1.3, 0.4)      # width, height on the chest's front
OFFERING_SCREEN = (0.48, 0.36, 0.38)                                # width, height, centre above the box top


@cache
def model(asset: str) -> dict[str, Any]:
    """A Meshy model's bounds in Resonite local coordinates (x across, y up, z depth with the front at -z) and its
    triangles, from B3's ``meta.json`` (Blender bounds: x across, y depth, z up)."""
    meta = json.loads((MESHY_DIR / asset / "meta.json").read_text(encoding="utf-8"))
    (x0, y0, z0), (x1, y1, z1) = meta["bounds_m"]["min"], meta["bounds_m"]["max"]
    return {"lo": (x0, z0, y0), "hi": (x1, z1, y1), "triangles": meta["triangles"]}


def size(asset: str, scale: float = 1.0) -> tuple[float, float, float]:
    """Width, height and depth of a model at ``scale``."""
    m = model(asset)
    return tuple((m["hi"][k] - m["lo"][k]) * scale for k in range(3))  # type: ignore[return-value]


def front(facing: float) -> tuple[float, float]:
    """Unit (x, z) of the bearing ``facing``."""
    b = math.radians(facing)
    return math.sin(b), math.cos(b)


def placed(name: str, asset: str, at: tuple[float, float, float], facing: float, scale: float,
           masses: tuple[str, ...] = ()) -> g.Assembly:
    """One copy of ``asset`` at ``scale`` turned to ``facing``: the centre of its footprint at ``at`` (x, z) and its
    base on ``at``'s height. Its part is the copy's bounding box (``PROXY``)."""
    m = model(asset)
    lo, hi = [v * scale for v in m["lo"]], [v * scale for v in m["hi"]]
    centre = [(lo[k] + hi[k]) / 2 for k in range(3)]
    turn = math.radians(facing) + math.pi                 # local -Z (the front) onto the bearing
    cx, _, cz = g.rotate_y((centre[0], 0.0, centre[2]), turn)
    position = (at[0] - cx, at[1] - lo[1], at[2] - cz)
    box = g.box("proxy", centre, [hi[k] - lo[k] for k in range(3)], PROXY)
    meta = {"masses": list(masses), "meshy": {"asset": asset, "position": [round(v, 4) for v in position],
                                              "facing": facing, "scale": scale, "triangles": m["triangles"]}}
    return g.Assembly("meshy", name, "props", (0.0, 0.0, 0.0), [g.transformed(box, turn, position)], meta)


def top(asm: g.Assembly) -> float:
    return g.bounds(asm.parts)[1][1]


# --------------------------------------------------------------------------- the Kaminarimon


def statues(data: dict[str, Any]) -> list[g.Assembly]:
    """The wind god (east) and the thunder god (west) on the plinths of the south bays, behind the screens."""
    m = next(x for x in data["masses"] if x["id"] == "gate-kaminarimon")
    plinths = {p.name: g.bounds([p]) for p in gate.kaminarimon_parts(m) if p.name.startswith("plinth-s")}
    out = []
    for asset, side in (("fujin", "+1"), ("raijin", "-1")):
        lo, hi = plinths[f"plinth-s{side}"]
        at = ((lo[0] + hi[0]) / 2, hi[1], (lo[2] + hi[2]) / 2)
        out.append(placed(f"props-{asset}", asset, at, 180.0, STATUE_SCALE))
    return out


# --------------------------------------------------------------------------- Nakamise


def shops(data: dict[str, Any]) -> list[dict[str, Any]]:
    """Every Nakamise shop in row order: row (``w1``..), bay, name (as ``signage.shop_signs`` picks it), closed,
    street x and side (+1 east row), and the bounds of its counter and shelves (open shops only)."""
    out, first = [], 0
    for m in data["masses"]:
        if m["sector"] != "nakamise" or m["kind"] != "shop-row":
            continue
        bays: list[tuple[float, float, bool]] = []
        parts = {p.name: p for p in nakamise.shop_row(m, bays)}
        s = 1.0 if m["min"][0] > 0 else -1.0
        for k, (za, zb, closed) in enumerate(bays):
            shop = {"row": m["id"].removeprefix("shops-"), "bay": k, "z": (za, zb), "closed": closed,
                    "name": signage.SHOP_NAMES[signage.shop_cell(first, k)][0],
                    "street": m["min"][0] if s > 0 else m["max"][0], "side": s, "mass": m,
                    "floor": g.bounds([parts["shop-floor"]])[1][1]}
            if not closed:
                shop["counter"] = g.bounds([parts[f"counter{k}"]])
                shop["shelves"] = g.bounds([parts[f"shelves{k}"]])
            out.append(shop)
        first += len(bays)
    return out


def shop_assemblies(data: dict[str, Any]) -> list[g.Assembly]:
    out: list[g.Assembly] = []
    tags: dict[str, list[g.MeshData]] = {}
    cells = {asset: k for k, (asset, _) in enumerate(signage.PRICE_TAGS)}
    atlas = signage.ATLASES["holo-prices"]
    listing = shops(data)
    for shop in listing:
        if shop["closed"] or shop["name"] not in SHOP_GOODS:
            continue
        asset, n = SHOP_GOODS[shop["name"]]
        s = shop["side"]
        facing = 270.0 if s > 0 else 90.0                         # towards the street
        (clo, chi) = shop["counter"]
        cx = (clo[0] + chi[0]) / 2
        vendor = shop["name"] in VENDORS
        prefix = f"props-{shop['row']}-{shop['bay']}"
        for j, t in enumerate((BESIDE_VENDOR if vendor else GOODS_AT)[n]):
            z = clo[2] + (chi[2] - clo[2]) * t
            goods = placed(f"{prefix}-{asset}-{j + 1}", asset, (cx, chi[1], z), facing, GOODS[asset])
            out.append(goods)
            w, h, gap = TAG
            tags.setdefault(shop["row"], []).append(signage.board(
                f"tag-{shop['bay']}-{j}", (cx, top(goods) + gap + h / 2, z), w, h, facing,
                atlas.cell_uv(cells[asset], 0.005), "holo_price", depth=0.02))
        if vendor:                                                # behind the counter, facing the street
            # The outstretched hands make the front of the model's box and its head and back sit at the back, so
            # the box's back goes against the shelves (the head would hide in them); the legs stand inside the
            # counter, which hides them from the street, and the hands reach over its top.
            depth = size("vendor-droid", VENDOR_SCALE)[2]
            slo, shi = shop["shelves"]
            face = min(slo[0], shi[0]) if s > 0 else max(slo[0], shi[0])     # the shelves' face to the street
            x = face - s * (VENDOR_CLEAR + depth / 2)
            out.append(placed(f"{prefix}-vendor-droid", "vendor-droid", (x, shop["floor"], (shop["z"][0] + shop["z"][1]) / 2),
                              facing, VENDOR_SCALE))
    for row, parts in tags.items():
        out.append(g.Assembly("tags", f"props-{row}-prices", "props", (0.0, 0.0, 0.0), parts, {"masses": []}))
    out += partitions(listing)
    return out


def partitions(listing: list[dict[str, Any]]) -> list[g.Assembly]:
    """A shoji partition (a kick board, a paper panel in a wooden frame) on the line between two neighbouring open
    shops, from just behind the street posts to the back wall of the shops; one object per shop row."""
    rows: dict[str, list[g.MeshData]] = {}
    for a, b in zip(listing, listing[1:]):
        if a["row"] != b["row"] or a["closed"] or b["closed"]:
            continue
        s, street, y0 = a["side"], a["street"], a["floor"]
        z = (a["z"][1] + b["z"][0]) / 2
        x0, x1 = street + s * (2 * nakamise.POST_R + 0.04), street + s * nakamise.RECESS
        xa, xb = min(x0, x1), max(x0, x1)
        stile = (min(x0, x0 + s * 0.05), max(x0, x0 + s * 0.05))
        ground = a["mass"]["min"][1]
        top_y = ground + PARTITION_TOP
        k = a["bay"]
        rows.setdefault(a["row"], []).extend([
            g.box(f"kick-{k}", ((xa + xb) / 2, (y0 + y0 + KICK) / 2, z), (xb - xa, KICK, 0.04), "wa_wood"),
            g.box(f"rail-{k}", ((xa + xb) / 2, top_y - 0.06, z), (xb - xa, 0.12, 0.04), "wa_wood"),
            g.box(f"stile-{k}", ((stile[0] + stile[1]) / 2, (y0 + KICK + top_y - 0.12) / 2, z),
                  (0.05, top_y - 0.12 - y0 - KICK, 0.04), "wa_wood"),
            _paper(k, s, stile, xa, xb, y0 + KICK, top_y - 0.12, z)])
    return [g.Assembly("partitions", f"props-{row}-partitions", "props", (0.0, 0.0, 0.0), parts, {"masses": []})
            for row, parts in rows.items()]


def _paper(k: int, s: float, stile: tuple[float, float], xa: float, xb: float, y0: float, y1: float,
           z: float) -> g.MeshData:
    """The paper panel between the stile and the back wall, thinner than its frame."""
    lo, hi = (stile[1], xb) if s > 0 else (xa, stile[0])
    return g.box(f"paper-{k}", ((lo + hi) / 2, (y0 + y1) / 2, z), (hi - lo, y1 - y0, 0.02), "wa_paper")


# --------------------------------------------------------------------------- the fair and the floor props


def stall_assemblies(data: dict[str, Any]) -> list[g.Assembly]:
    masses = {m["id"]: m for m in data["masses"]}
    out = []
    for stall in stalls.fair_assemblies(data):
        trade = stall.meta["trade"]
        if trade not in STALL_PROPS:
            continue
        asset, mount_id, scale = STALL_PROPS[trade]
        mount = next(mt for mt in stall.meta["mounts"] if mt["id"] == mount_id)
        facing = stall.meta["facing"]
        fx, fz = front(facing)
        x, y, z = mount["center"]
        if mount_id in AGAINST_WALL:                    # the prop's back to the back wall, standing on the ground
            m = masses[stall.meta["masses"][0]]
            back = min(fx * cx + fz * cz for cx in (m["min"][0], m["max"][0]) for cz in (m["min"][2], m["max"][2]))
            shift = back + WALL_GAP + size(asset, scale)[2] / 2 - (fx * x + fz * z)
            x, y, z = x + fx * shift, m["min"][1], z + fz * shift
        out.append(placed(f"props-fair-{trade}-{asset}", asset, (x, y, z), facing, scale))
    return out


def room_assemblies(data: dict[str, Any]) -> list[g.Assembly]:
    """Each layout room of the sector holds its model, scaled to fit the room and centred in it."""
    out = []
    for m in data["masses"]:
        if m["sector"] != "props" or m["kind"] != "prop":
            continue
        w, d, h = m["room"]
        sw, sh, sd = size(m["asset"])
        at = ((m["min"][0] + m["max"][0]) / 2, m["min"][1], (m["min"][2] + m["max"][2]) / 2)
        out.append(placed(f"props-{m['id'].removeprefix('prop-')}", m["asset"], at, m["facing"],
                          round(min(w / sw, d / sd, h / sh), 4), (m["id"],)))
    return out


# --------------------------------------------------------------------------- the hondo's offering box (#87)


def offering_box(data: dict[str, Any]) -> g.Assembly:
    """The electronic offering box (Spec 4.1, 5.2) filling its layout mass, its front to the south (the steps)."""
    m = next(x for x in data["masses"] if x["id"] == "offering-box")
    (x0, y0, z0), (x1, _, z1) = m["min"], m["max"]
    cx, top, i = (x0 + x1) / 2, y0 + OFFERING_TOP, OFFERING_INSET
    frame = top - OFFERING_FRAME
    plinth = y0 + OFFERING_PLINTH

    def block(name: str, lo: tuple[float, float, float], hi: tuple[float, float, float], material: str) -> g.MeshData:
        return g.box(name, [(lo[k] + hi[k]) / 2 for k in range(3)], [hi[k] - lo[k] for k in range(3)], material)

    parts = [block("plinth", (x0, y0, z0), (x1, plinth, z1), "wa_black"),
             block("chest", (x0 + i, plinth, z0 + i), (x1 - i, frame, z1 - i), "wa_wood"),
             block("ledge", (x0, frame, z0), (x1, top, z0 + OFFERING_LEDGE), "wa_black"),
             block("rail-back", (x0, frame, z1 - OFFERING_RAIL), (x1, top, z1), "wa_black")]
    for name, a, b in (("rail-w", x0, x0 + OFFERING_RAIL), ("rail-e", x1 - OFFERING_RAIL, x1)):
        parts.append(block(name, (a, frame, z0 + OFFERING_LEDGE), (b, top, z1 - OFFERING_RAIL), "wa_black"))
    za, zb = z0 + OFFERING_LEDGE, z1 - OFFERING_RAIL       # the slats between the frame's rails, ridges up
    step = (zb - za) / OFFERING_SLATS
    for k in range(OFFERING_SLATS):
        parts.append(shapes.frustum(f"slat-{k}", (cx, frame, za + step * (k + 0.5)),
                                    (x1 - x0 - 2 * OFFERING_RAIL, step), (x1 - x0 - 2 * OFFERING_RAIL, 0.004),
                                    OFFERING_FRAME - 0.02, "wa_wood"))
    for sx, xc in ((1, x0 + i), (-1, x1 - i)):              # gold plates round the chest's four corners
        for sz, zc in ((1, z0 + i), (-1, z1 - i)):
            tag = f"{'w' if sx > 0 else 'e'}{'s' if sz > 0 else 'n'}"
            parts.append(block(f"corner-{tag}-x", (min(xc, xc + sx * 0.14), plinth, zc - 0.005),
                               (max(xc, xc + sx * 0.14), frame, zc + 0.005), "wa_gold"))
            parts.append(block(f"corner-{tag}-z", (xc - 0.005, plinth, min(zc, zc + sz * 0.14)),
                               (xc + 0.005, frame, max(zc, zc + sz * 0.14)), "wa_gold"))
    w, h = OFFERING_PLAQUE
    parts.append(signage.board("plaque", (cx, (plinth + frame) / 2, z0 + i - 0.01), w, h, 180.0, (0.0, 0.0, 1.0, 1.0),
                               "offering_plaque", depth=0.02))
    parts.append(block("led-strip", (x0 + 0.02, frame - 0.015, z0 + 0.005), (x1 - 0.02, frame, z0 + 0.015), "led"))
    sw, sh, above = OFFERING_SCREEN
    zs = z0 + OFFERING_LEDGE / 2
    parts.append(block("screen-post", (cx - 0.03, top, zs), (cx + 0.03, top + above, zs + 0.06), "wa_black"))
    parts.append(signage.board("screen-back", (cx, top + above, zs + 0.01), sw + 0.04, sh + 0.04, 180.0,
                               (0.0, 0.0, 0.0, 0.0), "wa_black", depth=0.02))
    parts.append(signage.board("screen", (cx, top + above, zs - 0.011), sw, sh, 180.0, (0.0, 0.0, 1.0, 1.0),
                               "offering_screen", depth=0.005))
    parts.append(block("reader", (cx + sw / 2 + 0.08, top, zs - 0.06), (cx + sw / 2 + 0.28, top + 0.02, zs + 0.06),
                       "led"))
    return g.Assembly("offering", "props-offering-box", "props", (0.0, 0.0, 0.0), parts, {"masses": [m["id"]]})


# --------------------------------------------------------------------------- stage 7 (D): effects on the models


def incense_smoke(burner: g.Assembly) -> g.Assembly:
    """The burner's smoke: ribbons crossed on its axis, rising from inside its bowl to over its roof (the roof hides
    their middle), the wisps' texture running up them (V up in the texture's proportions)."""
    lo, hi = g.bounds(burner.parts)
    cx, cz = (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2
    heights = (lo[1] + SMOKE_FROM * (hi[1] - lo[1]), hi[1] + 0.4, hi[1] + SMOKE_RISE)
    parts = []
    for k in range(SMOKE_RIBBONS):
        a = math.pi * k / SMOKE_RIBBONS
        ux, uz = math.cos(a), math.sin(a)
        grid = [[(cx - ux * w / 2, y, cz - uz * w / 2), (cx + ux * w / 2, y, cz + uz * w / 2)]
                for y, w in zip(heights, SMOKE_WIDTHS)]
        uv = [[(0.0, (y - heights[0]) / SMOKE_TILE[1]), (1.0, (y - heights[0]) / SMOKE_TILE[1])] for y in heights]
        parts.append(g.thick_sheet(f"smoke-{k}", grid, (-uz * 0.004, 0.0, ux * 0.004), "holo_smoke", uv))
    return g.Assembly("smoke", f"{burner.name}-smoke", "props", (0.0, 0.0, 0.0), parts,
                      {"masses": [], "parent": burner.name})


def goldfish_holo(tub: g.Assembly) -> g.Assembly:
    """Holo goldfish circling over the tub's water: a level sheet showing the sprite sheet from above."""
    spec = tub.meta["meshy"]
    w, h, d = size(spec["asset"], spec["scale"])
    lo, hi = g.bounds(tub.parts)
    hw, hd = w * FISH_SHARE / 2, d * FISH_SHARE / 2
    grid = [[(-hw, 0.0, -hd), (hw, 0.0, -hd)], [(-hw, 0.0, hd), (hw, 0.0, hd)]]   # rows north, columns east: faces up
    sheet = g.thick_sheet("goldfish", grid, (0.0, -0.004, 0.0), "holo_goldfish", [[(0.0, 0.0), (1.0, 0.0)],
                                                                                   [(0.0, 1.0), (1.0, 1.0)]])
    at = ((lo[0] + hi[0]) / 2, lo[1] + FISH_AT * h, (lo[2] + hi[2]) / 2)
    return g.Assembly("goldfish", f"{tub.name}-holo", "props", (0.0, 0.0, 0.0),
                      [g.transformed(sheet, math.radians(spec["facing"]), at)], {"masses": [], "parent": tub.name})


# --------------------------------------------------------------------------- #94: the black car's crest badge

BADGE_ASSET = "black-car-badge"   # its own small model, so the crest stays sharp (the car's one texture is too coarse)


def car_badge(car: g.Assembly) -> g.Assembly:
    """The Kawato crest badge on the black car's grille. ``badge.py`` cut it from the car's source in the car's own
    frame, so it takes the car's position, facing and scale; it hangs on the car."""
    spec = car.meta["meshy"]
    m, s = model(BADGE_ASSET), spec["scale"]
    lo, hi = [v * s for v in m["lo"]], [v * s for v in m["hi"]]
    box = g.box("proxy", [(lo[k] + hi[k]) / 2 for k in range(3)], [hi[k] - lo[k] for k in range(3)], PROXY)
    meta = {"masses": [], "parent": car.name,
            "meshy": {"asset": BADGE_ASSET, "position": spec["position"], "facing": spec["facing"], "scale": s,
                      "triangles": m["triangles"]}}
    return g.Assembly("meshy", f"{car.name}-badge", "props", (0.0, 0.0, 0.0),
                      [g.transformed(box, math.radians(spec["facing"]) + math.pi, spec["position"])], meta)


@register("props")
def props_assemblies(data: dict[str, Any]) -> list[g.Assembly]:
    out = [*statues(data), *shop_assemblies(data), *stall_assemblies(data), *room_assemblies(data)]
    models = {a.name: a for a in out}
    return out + [incense_smoke(models["props-jokoro"]), goldfish_holo(models["props-fair-goldfish-goldfish-tub"]),
                  offering_box(data), car_badge(models["props-black-car"])]
