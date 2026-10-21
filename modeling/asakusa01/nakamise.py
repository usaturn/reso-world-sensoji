"""Sector ``nakamise``: the Nakamise shop rows (仲見世) and the mixed-use buildings (雑居ビル) behind them and
around the site (Spec 4.1, 5.1; stage 3).

Shop rows: two storeys of vermilion posts and plastered upper walls with lattice windows under a low gabled
tile roof whose ridge runs along the street. The ground floor opens into shallow shops (counters now, goods
in stage 5) or is closed by roll shutters (LED screens in stage 4); a tiled pent roof shades the shop fronts.
The back faces the alley with plain walls, doors, air-conditioners and pipes.

Mixed-use buildings: tiled, concrete or painted boxes of 3.2 m storeys with windows, slab lips, shop fronts or
back doors, air-conditioners and roof clutter on the faces seen from the site; each takes one of three facade
textures, coloured per building by a vertex-colour tint. Windows hidden behind a neighbour are left out.

Object names avoid the placeholders' ids (``shops-w1``, ``back-w1``, ``outer-w01``), so the placeholders are
pruned rather than moved into this sector (their slot keys come from the names).
"""
from __future__ import annotations

import math
import random
from typing import Any

from modeling.asakusa01 import SEED, STOREY
from modeling.asakusa01 import geometry as g
from modeling.asakusa01 import fittings, signage
from modeling.asakusa01 import wa
from modeling.asakusa01.sectors import register

SHOP_BAY = 3.5           # target width of one shop
GROUND = 3.3             # top of the shops' storey above the ground
UPPER = 5.4              # top of the upper walls
RIDGE = 6.7              # roof top at the ridge
RECESS = 1.3             # depth of the open shops under the upper floor
PENT = 0.9               # pent roof over the street
OVERHANG = 0.6
VERGE = 0.2              # the roof ends just past the gables, 17 cm or more off the gates' posts (stage 3 M-4)
POST_R = 0.14
CLOSED_SHARE = 0.3       # shops shut behind roll shutters
LATTICE = 0.11           # spacing of the bars of the latticed windows
FINISHES = ("bldg_tile", "bldg_concrete", "bldg_paint")
TINTS = {
    "bldg_tile": ((1.0, 1.0, 1.0), (1.08, 1.0, 0.9), (0.92, 0.95, 1.0), (1.05, 0.96, 0.92)),
    "bldg_concrete": ((1.0, 1.0, 1.0), (0.95, 0.97, 1.02), (1.04, 1.02, 0.97)),
    "bldg_paint": ((1.15, 1.02, 0.95), (0.9, 1.02, 1.12), (1.0, 1.1, 0.92), (1.15, 1.15, 1.1), (1.1, 0.92, 0.95)),
}
VERMILION = "wa_vermilion"
TOP_ROOM = 2.6           # a top storey this tall or taller (from its slab to the roof) gets windows (stage 7)


def _rng(mid: str) -> random.Random:
    return random.Random(f"{SEED}:nakamise:{mid}")


def _box(name: str, lo, hi, material: str) -> g.MeshData:
    return g.box(name, [(lo[k] + hi[k]) / 2 for k in range(3)], [hi[k] - lo[k] for k in range(3)], material)


# --------------------------------------------------------------------------- shop rows


def shop_row(m: dict[str, Any], bays: list[tuple[float, float, bool]] | None = None) -> list[g.MeshData]:
    """The row's parts; ``bays`` (if given) collects each shop's (z from, z to, closed) for the fittings."""
    (x0, y0, z0), (x1, _, z1) = m["min"], m["max"]
    s = 1.0 if x0 > 0 else -1.0                       # +1: east row (street on its low-x face)
    street, back = (x0, x1) if s > 0 else (x1, x0)
    depth, length = x1 - x0, z1 - z0
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    rng = _rng(m["id"])
    n = max(3, round(length / SHOP_BAY))
    zs = [z0 + length * k / n for k in range(n + 1)]
    inner = street + s * RECESS

    def xs(a: float, b: float) -> tuple[float, float]:
        return (min(a, b), max(a, b))

    ground, upper = y0 + GROUND, y0 + UPPER
    xi = xs(inner, back)
    parts = [_box("body", (xi[0], y0, z0), (xi[1], ground, z1), "wa_plaster"),
             _box("upper", (min(street, back), ground, z0), (max(street, back), upper, z1), "wa_plaster"),
             _box("shop-floor", (min(street, inner), y0, z0), (max(street, inner), y0 + 0.12, z1), "wa_wood")]
    parts.append(_box("floor-beam", (min(street, street - s * 0.12), ground - 0.1, z0),
                      (max(street, street - s * 0.12), ground + 0.25, z1), VERMILION))
    parts.append(_box("eave-beam", (min(street, street - s * 0.12), upper - 0.3, z0),
                      (max(street, street - s * 0.12), upper, z1), VERMILION))
    for k, z in enumerate(zs):
        parts += wa.pillar(f"post{k}", street + s * POST_R, z, y0, ground, POST_R, VERMILION)
    for k in range(n):
        za, zb = zs[k] + POST_R + 0.05, zs[k + 1] - POST_R - 0.05
        closed = rng.random() < CLOSED_SHARE
        if bays is not None:
            bays.append((za, zb, closed))
        if closed:                                      # 3 cm back: stage 4b's LED screen is the shop's face
            parts.append(_box(f"shutter{k}", (min(street + s * 0.03, street + s * 0.11), y0, za),
                              (max(street + s * 0.03, street + s * 0.11), ground - 0.45, zb), "bldg_shutter"))
            parts.append(_box(f"shutter-box{k}", (min(street, street + s * 0.3), ground - 0.45, za),
                              (max(street, street + s * 0.3), ground - 0.1, zb), "bldg_shutter"))
        else:
            parts.append(_box(f"counter{k}", (min(street + s * 0.15, street + s * 0.7), y0, za + 0.15),
                              (max(street + s * 0.15, street + s * 0.7), y0 + 0.9, zb - 0.15), "wa_wood"))
            parts.append(_box(f"shelves{k}", (min(inner, inner - s * 0.35), y0, za + 0.1),
                              (max(inner, inner - s * 0.35), y0 + 2.3, zb - 0.1), "wa_dark"))
        parts += lattice_window(f"window{k}", street, s, ground + 0.55, upper - 0.65, za + 0.4, zb - 0.4)
        if rng.random() < 0.6:                          # back of the shop: a door or an air-conditioner
            bz = (za + zb) / 2
            parts.append(_box(f"back-door{k}", (min(back, back + s * 0.06), y0, bz - 0.45),
                              (max(back, back + s * 0.06), y0 + 2.0, bz + 0.45), "wa_dark"))
        else:
            bz = za + 0.9
            parts.append(_box(f"back-ac{k}", (min(back, back + s * 0.35), y0 + 2.2, bz - 0.4),
                              (max(back, back + s * 0.35), y0 + 2.8, bz + 0.4), "bldg_metal"))
    for k in (0, n):                                    # downspouts at both ends of the back wall
        z = zs[k] + (0.15 if k == 0 else -0.15)
        parts.append(g.cylinder(f"pipe{k}", (back + s * 0.12, (y0 + upper) / 2, z), 0.06, upper - y0, 8, "bldg_metal"))
    parts += pent_roof(street, s, ground, z0, z1)
    ez = depth / 2 + OVERHANG
    eave = wa.eave_height(y0 + RIDGE, ez, 0.2, OVERHANG, upper + 0.1)       # the roof rests on the upper walls
    roof = wa.Roof("kirizuma", (0.0, 0.0), (length / 2 + VERGE, ez), eave, y0 + RIDGE, rise=0.25, rise_len=2.5,
                   camber=0.2, verge=VERGE, thickness=0.3, rows=4, cell=2.0)
    local = roof.panels("wa_tile") + roof.soffits("wa_wood") + roof.ridges("wa_tile", height=0.4, width=0.35)
    local += roof.gables("wa_plaster", VERMILION, upper, depth / 2)
    # The roof is authored with its ridge along X; a quarter turn lays it along the street (Z).
    parts += [g.transformed(p, math.pi / 2, (cx, 0.0, cz)) for p in local]
    return parts


def lattice_window(name: str, street: float, s: float, y0: float, y1: float, z0: float, z1: float) -> list[g.MeshData]:
    """A latticed window (連子窓) on the upper wall's street face: a paper screen 3 cm proud of the wall behind a frame
    and vertical bars ``LATTICE`` apart that stand 3 cm further out (stage 3 M-6: one dark box read as a board)."""
    def box(part: str, a: float, b: float, ya: float, yb: float, za: float, zb: float, material: str) -> g.MeshData:
        xa, xb = street - s * a, street - s * b
        return _box(f"{name}-{part}", (min(xa, xb), ya, za), (max(xa, xb), yb, zb), material)

    parts = [box("paper", 0.0, 0.03, y0, y1, z0, z1, "wa_paper"),
             box("head", 0.0, 0.06, y1 - 0.06, y1, z0, z1, "wa_grille"),
             box("sill", 0.0, 0.06, y0, y0 + 0.06, z0, z1, "wa_grille"),
             box("jamb-a", 0.0, 0.06, y0 + 0.06, y1 - 0.06, z0, z0 + 0.06, "wa_grille"),
             box("jamb-b", 0.0, 0.06, y0 + 0.06, y1 - 0.06, z1 - 0.06, z1, "wa_grille")]
    n = max(2, round((z1 - z0 - 0.12) / LATTICE))
    for j in range(1, n):
        z = z0 + 0.06 + (z1 - z0 - 0.12) * j / n
        parts.append(box(f"bar{j}", 0.03, 0.06, y0 + 0.06, y1 - 0.06, z - 0.02, z + 0.02, "wa_grille"))
    return parts


def pent_roof(street: float, s: float, ground: float, z0: float, z1: float) -> list[g.MeshData]:
    """A tiled pent roof (庇) over the shop fronts, sloping down towards the street."""
    hi, lo = ground + 0.75, ground + 0.4
    cols = max(2, round((z1 - z0) / 2.0))
    zs = [z0 + (z1 - z0) * k / cols for k in range(cols + 1)]
    grid = [[(street - s * PENT, lo, z) for z in zs], [(street, hi, z) for z in zs]]
    slope = math.hypot(PENT, hi - lo)
    uv = [[(-s * z, 0.0) for z in zs], [(-s * z, slope) for z in zs]]
    return [g.thick_sheet("pent", grid, (0.0, -0.12, 0.0), "wa_tile", uv),
            g.thick_sheet("pent-soffit", [[(p[0], p[1] - 0.14, p[2]) for p in row] for row in grid],
                          (0.0, -0.03, 0.0), "wa_wood")]


# --------------------------------------------------------------------------- mixed-use buildings


def _faces(m: dict[str, Any], data: dict[str, Any]) -> list[str]:
    """Faces seen from the site: towards the street (``in``), and an end over a cross street or the levee."""
    seen = ["in"]
    if m["id"].startswith("back-"):
        return seen + ["zlo", "zhi"]
    if m["min"][2] <= data["levee"]["body"]["max"][2] + 1e-6:
        seen.append("zlo")
    return seen


def _open(face_x: float, a: float, b: float, y: float, m: dict[str, Any],
          data: dict[str, Any]) -> list[tuple[float, float]]:
    """Stretches of [a, b] along an outer building's inner face (at x = ``face_x``) that are not covered at
    height ``y`` by a mass standing against that face (the buildings behind the shops, the walls by the Hondo)."""
    spans = [(a, b)]
    for o in data["masses"]:
        if o is m or not (abs(o["min"][0] - face_x) < 0.01 or abs(o["max"][0] - face_x) < 0.01):
            continue
        if y > o["max"][1] + 0.3:
            continue
        lo, hi = o["min"][2] - 0.5, o["max"][2] + 0.5
        spans = [piece for sa, sb in spans for piece in ((sa, min(sb, lo)), (max(sa, hi), sb))
                 if piece[1] - piece[0] > 0.05]
    return spans


def window_columns(a: float, b: float) -> tuple[int, list[float]]:
    """The window columns of a face spanning ``a``..``b``: their count and centres (about 3 m apart). The seams
    between columns (``a + (b - a) * k / n``) carry the downspout and the blade signs; the centres are 1.5 m
    or more from any seam."""
    n = max(1, int((b - a) // 3.0))
    return n, [a + (b - a) * (k + 0.5) / n for k in range(n)]


def building(m: dict[str, Any], data: dict[str, Any]) -> tuple[list[g.MeshData], str]:
    (x0, y0, z0), (x1, y1, z1) = m["min"], m["max"]
    rng = _rng(m["id"])
    finish = rng.choice(FINISHES)
    inward = 1.0 if x0 < 0 else -1.0                   # direction from the building towards the street
    x_in = x1 if inward > 0 else x0
    floors = max(2, int((y1 - y0 - 0.4) // STOREY))
    pas = m.get("passage")                              # r11: a road tunnel through the building, full width in X
    if pas:
        (pz0, pz1), top = pas["z"], y0 + pas["height"]
        parts = [_box("body-s", (x0, y0, z0), (x1, y1, pz0), finish),
                 _box("body-n", (x0, y0, pz1), (x1, y1, z1), finish),
                 _box("body-top", (x0, top, pz0), (x1, y1, pz1), finish)]
    else:
        parts = [_box("body", (x0, y0, z0), (x1, y1, z1), finish)]

    def in_void(axis: int, a: float, b: float, ya: float) -> bool:
        """A fitting along z = a..b on the street face whose lowest point ``ya`` is in or just above the tunnel.
        Fittings are skipped after their draws so the random streams keep their order and count."""
        return bool(pas) and axis == 0 and b > pz0 - 0.3 and a < pz1 + 0.3 and ya < top + 0.3

    def face_frame(face: str) -> tuple[float, float, float, tuple[float, float]]:
        """(face position, outward sign, axis 0=x/2=z, span along the face)."""
        if face == "in":
            return x_in, inward, 0, (z0, z1)
        return (z0, -1.0, 2, (x0, x1)) if face == "zlo" else (z1, 1.0, 2, (x0, x1))

    def slab(name: str, at: float, out: float, axis: int, a: float, b: float, ya: float, yb: float, depth: float,
             material: str) -> g.MeshData:
        lo, hi = sorted((at, at + out * depth))
        if axis == 0:
            return _box(name, (lo, ya, a), (hi, yb, b), material)
        return _box(name, (a, ya, lo), (b, yb, hi), material)

    for face in _faces(m, data):
        at, out, axis, (a, b) = face_frame(face)

        def spans(y: float) -> list[tuple[float, float]]:
            outer_in = face == "in" and m["id"].startswith("outer-")
            return _open(at, a, b, y, m, data) if outer_in else [(a, b)]

        width = b - a
        n, centres = window_columns(a, b)
        for f in range(1, floors + 1):
            y = y0 + f * STOREY
            cut = spans(y)
            if pas and axis == 0 and y - 0.11 < top + 0.3:          # no draws here: split the lip around the void
                cut = [q for sa, sb in cut for q in ((sa, min(sb, pz0 - 0.3)), (max(sa, pz1 + 0.3), sb))
                       if q[1] - q[0] > 0.05]
            for j, (sa, sb) in enumerate(cut):
                parts.append(slab(f"{face}-lip{f}-{j}", at, out, axis, sa, sb, y - 0.11, y + 0.11, 0.12,
                                  "bldg_concrete"))
        def windows(f: int, draw: random.Random) -> None:
            yb = y0 + f * STOREY + 0.8
            free = spans(yb - 0.65)                 # free down to the air-conditioner under the window
            for k, c in enumerate(centres):
                if not any(sa <= c - 0.75 and c + 0.75 <= sb for sa, sb in free):
                    continue
                if in_void(axis, c - 0.75, c + 0.75, yb - 0.6):
                    draw.random()                           # the air-conditioner's draw, kept
                    continue
                parts.append(slab(f"{face}-frame{f}-{k}", at, out, axis, c - 0.71, c + 0.71, yb - 0.06, yb + 1.56,
                                  0.04, "bldg_metal"))
                parts.append(slab(f"{face}-glass{f}-{k}", at + out * 0.03, out, axis, c - 0.65, c + 0.65, yb, yb + 1.5,
                                  0.04, "bldg_glass"))
                if draw.random() < 0.3:
                    parts.append(slab(f"{face}-ac{f}-{k}", at, out, axis, c - 0.38, c + 0.38, yb - 0.6, yb - 0.05, 0.3,
                                      "bldg_metal"))

        for f in range(1, floors):
            windows(f, rng)
        if y1 - (y0 + floors * STOREY) >= TOP_ROOM:  # stage 7: the top storey too, from its own stream
            windows(floors, _rng(f"{m['id']}:top-{face}"))
        if face == "in":
            free = spans(2.7)
            for k, c in enumerate(centres):                 # ground floor: shop fronts, shutters or back doors
                if not any(sa <= c - 1.35 and c + 1.35 <= sb for sa, sb in free):
                    continue
                if m["id"].startswith("back-"):
                    if rng.random() < 0.5:
                        parts.append(slab(f"door{k}", at, out, axis, c - 0.45, c + 0.45, y0, y0 + 2.1, 0.06, "wa_dark"))
                elif rng.random() < 0.5:
                    if not in_void(axis, c - 1.35, c + 1.35, y0):
                        parts.append(slab(f"front-shutter{k}", at, out, axis, c - 1.3, c + 1.3, y0, y0 + 2.6, 0.08,
                                          "bldg_shutter"))
                elif not in_void(axis, c - 1.35, c + 1.35, y0):
                    parts.append(slab(f"front-glass{k}", at, out, axis, c - 1.3, c + 1.3, y0 + 0.1, y0 + 2.6, 0.05,
                                      "bldg_glass"))
            # A downspout runs between two window columns (clear of every window, air-conditioner and shop front
            # on all floors) inside a stretch free at the ground; the draws are as before, so the roof keeps its stream.
            full = [(sa, sb) for sa, sb in spans(y0 + 0.1) if sb - sa > 0.8]
            seams: list[float] = []
            if full:
                sa, sb = full[0] if rng.random() < 0.5 else full[-1]
                pick_end = rng.random()
                seams = [a + width * k / n for k in range(1, n) if sa + 0.3 <= a + width * k / n <= sb - 0.3]
            if seams:
                pz = seams[0] if pick_end < 0.5 else seams[-1]
            if seams and not in_void(axis, pz - 0.1, pz + 0.1, y0):
                px = at + out * 0.12
                pipe_at = (px, (y0 + y1) / 2, pz) if axis == 0 else (pz, (y0 + y1) / 2, px)
                parts.append(g.cylinder("downspout", pipe_at, 0.07, y1 - y0, 8, "bldg_metal"))
    parts += _rooftop(x0, x1, z0, z1, y1, finish, rng)
    return parts, finish


def _rooftop(x0: float, x1: float, z0: float, z1: float, top: float, finish: str,
             rng: random.Random) -> list[g.MeshData]:
    """A parapet, and some of: a water tank on legs, an antenna mast, air-conditioner condensers."""
    t, h = 0.2, 0.9
    parts = [_box("parapet-s", (x0, top, z0), (x1, top + h, z0 + t), finish),
             _box("parapet-n", (x0, top, z1 - t), (x1, top + h, z1), finish),
             _box("parapet-w", (x0, top, z0 + t), (x0 + t, top + h, z1 - t), finish),
             _box("parapet-e", (x1 - t, top, z0 + t), (x1, top + h, z1 - t), finish)]
    cx, cz = (x0 + x1) / 2 + rng.uniform(-2.0, 2.0), (z0 + z1) / 2 + rng.uniform(-3.0, 3.0)
    if rng.random() < 0.6:
        parts.append(_box("tank-stand", (cx - 0.9, top, cz - 0.9), (cx + 0.9, top + 1.2, cz + 0.9), "bldg_metal"))
        parts.append(g.cylinder("tank", (cx, top + 2.1, cz), 0.85, 1.8, 12, "bldg_metal"))
    if rng.random() < 0.5:
        ax, az = x0 + 1.2, z1 - 1.2
        parts.append(g.cylinder("antenna", (ax, top + 2.0, az), 0.05, 4.0, 6, "bldg_metal"))
        parts.append(_box("antenna-arm", (ax - 0.6, top + 3.6, az - 0.03), (ax + 0.6, top + 3.66, az + 0.03),
                          "bldg_metal"))
    for k in range(rng.randint(1, 3)):
        ux, uz = x1 - 1.5 - 1.2 * k, z0 + 1.5
        parts.append(_box(f"condenser{k}", (ux - 0.45, top, uz - 0.35), (ux + 0.45, top + 0.75, uz + 0.35),
                          "bldg_metal"))
    return parts


def touching(a: dict[str, Any], b: dict[str, Any], gap: float = 0.1) -> bool:
    """Two masses whose footprints meet (or come within ``gap``), corners included."""
    return all(max(a["min"][k], b["min"][k]) - min(a["max"][k], b["max"][k]) <= gap for k in (0, 2))


def _tint(m: dict[str, Any], finish: str, built: dict[str, tuple[str, tuple[float, float, float]]],
          data: dict[str, Any]) -> tuple[float, float, float]:
    """The building's tint: its own draw, unless a building it touches already has the same finish and tint (they
    would read as one block; stage 3 M-6). Then the tint of the finish farthest from those neighbours'."""
    options = TINTS[finish]
    tint = _rng(m["id"] + ":tint").choice(options)
    masses = {x["id"]: x for x in data["masses"]}
    near = [t for mid, (f, t) in built.items() if f == finish and touching(masses[mid], m)]
    if tint not in near:
        return tint
    return max(options, key=lambda o: min(sum((o[i] - t[i]) ** 2 for i in range(3)) for t in near))


@register("nakamise")
def nakamise_assemblies(data: dict[str, Any]) -> list[g.Assembly]:
    out = []
    origin = (0.0, 0.0, 0.0)
    shops = blades = 0                                  # the sign cells taken so far (stage 4b)
    built: dict[str, tuple[str, tuple[float, float, float]]] = {}       # mass id -> finish, tint
    for m in data["masses"]:
        if m["sector"] != "nakamise":
            continue
        if m["kind"] == "shop-row":
            name = m["id"].replace("shops-", "nakamise-")
            bays: list[tuple[float, float, bool]] = []
            parts = shop_row(m, bays)
            out.append(g.Assembly("shop-row", name, "nakamise", origin, parts,
                                  {"masses": [m["id"]], "occludes": [m["id"]]}))
            # Stage 4a: an LED line under the pent roof's street edge (庇の LED), magenta and cyan in turn.
            led = "led_magenta" if int(m["id"][-1]) % 2 else "led"
            out.append(g.Assembly("leds", f"{name}-leds", "nakamise", origin,
                                  fittings.eave_leds(parts, led, prefixes=("pent",)), {"masses": [], "parent": name}))
            # Stage 4b: shop-name boards, LED screens on the closed shops and a ticker under the eave beam.
            out += signage.shop_signs(name, m, bays, shops)
            shops += len(bays)
        else:
            parts, finish = building(m, data)
            tint = _tint(m, finish, built, data)
            built[m["id"]] = (finish, tint)
            # Storey-high cells are enough for dirt and AO on these big walls (1.5 m would triple the triangles).
            out.append(g.Assembly("building", f"bldg-{m['id']}", "nakamise", origin, parts,
                                  {"masses": [m["id"]], "occludes": [m["id"]], "tint": {finish: tint},
                                   "refine": STOREY}))
            if m["id"].startswith("back-"):              # stage 4b: blade signs, and rooftop adverts on a few
                out += signage.blade_signs(f"bldg-{m['id']}", m, parts, blades)
                blades += 2
                if m["id"] in signage.BILLBOARDS:
                    out.append(signage.billboard(f"bldg-{m['id']}", m, signage.BILLBOARDS[m["id"]]))
    return out
