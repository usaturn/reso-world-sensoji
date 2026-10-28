import math

import pytest

from modeling.asakusa01 import geometry as g
from modeling.asakusa01 import signage
from modeling.asakusa01.ar_screens import normal
from modeling.asakusa01.layout import build_layout, skytree_limit
from modeling.asakusa01.materials import MATERIALS
from modeling.asakusa01.nakamise import shop_row
from modeling.asakusa01.sectors import SECTORS, sector_assemblies
from tests import ar_faces
from tests.test_wa import _paired_edges

# The Nakamise signs (A2) by the ends of their object names, and those that face the street with their text on the
# side towards it (blade signs stand across the street's axis and carry the text on both faces). #288: the LED screens
# over the shutters and on the rooftop frames (``-billboard``: the frame and posts) are AR devices (``STREET_DEVICES``).
SIGNS = ("-signs", "-ticker", "-blades", "-billboard")
FACING = ("-signs", "-ticker")
STREET_DEVICES = ("shutter", "billboard")

FLOATING = ("plaza-guide", "nakamise-holo")     # the free-standing holograms (stage 4b, A3); and the sponsors' devices
HOLO_CLEARANCE = 0.05


def test_every_sign_has_its_own_cell_in_its_atlas():
    # Each catalogue entry gets a cell; cells stay inside the texture and never overlap.
    for name, count in (("sign-boards", len(signage.SHOP_NAMES)), ("sign-blades", len(signage.BLADE_TEXTS)),
                        ("holo", len(signage.HOLO_TEXTS)), ("holo-sponsors", len(signage.SPONSORS))):
        atlas = signage.ATLASES[name]
        assert count <= atlas.cells, name
        rects = [atlas.cell_uv(k) for k in range(atlas.cells)]
        for k, (u0, v0, u1, v1) in enumerate(rects):
            assert 0.0 <= u0 < u1 <= 1.0 and 0.0 <= v0 < v1 <= 1.0
            for a0, b0, a1, b1 in rects[k + 1:]:
                assert not (u0 < a1 and a0 < u1 and v0 < b1 and b0 < v1), name


def test_a_board_reads_left_to_right_from_the_front():
    # Seen from in front (looking against its facing), U runs to the viewer's right and V up, at any heading.
    for yaw in (0.0, 90.0, 180.0, 270.0, 33.0):
        n = (math.sin(math.radians(yaw)), 0.0, math.cos(math.radians(yaw)))
        right = (-n[2], 0.0, n[0])                       # facing n, the viewer looks along -n
        b = signage.board("b", (4.0, 2.0, -3.0), 2.0, 0.5, yaw, (0.0, 0.0, 1.0, 1.0), "sign_board")
        front = [(v, uv) for v, uv in zip(b.vertices, b.uv)
                 if abs(sum((v[k] - (4.0, 2.0, -3.0)[k]) * n[k] for k in range(3))) < 1e-6]
        assert len(front) == 4
        for v, (u, w) in front:
            side = sum((v[k] - (4.0, 2.0, -3.0)[k]) * right[k] for k in range(3))
            assert (u > 0.5) == (side > 0) and (w > 0.5) == (v[1] > 2.0), yaw


def test_band_halves_are_closed_and_read_left_to_right():
    # A lantern band is two closed half rings; on the outer face U grows to the right of a viewer outside.
    halves = [signage.arc_band(f"band-{k}", 1.0, 10.0, 2.0, 4.6, 5.4, math.pi * k, math.pi * (k + 1), k / 2,
                               (k + 1) / 2, "band_kaminarimon") for k in (0, 1)]
    for p in halves:
        assert g.signed_volume(p) > 0 and _paired_edges(p), p.name
    south = halves[0]                                    # the half from the south face towards the east
    outer = [(v, uv) for v, uv in zip(south.vertices, south.uv) if math.hypot(v[0] - 1.0, v[2] - 10.0) > 1.99]
    lowest = sorted((uv[0], v[0]) for v, uv in outer if uv[1] == 0.0)
    assert lowest[0][1] < lowest[3][1]                   # from the south face, U grows towards +X (the right)


def test_a_lantern_band_wraps_its_text_without_a_jump():
    # Where the two half rings meet, U differs by a whole number of texture repeats (none at the middle seam,
    # the full turn at the start), so the scrolling text shows no jump; the band hangs on its lantern.
    band = signage.lantern_band("kaminarimon-lantern-band", "kaminarimon", "gate", 0.0, 4.0, -1.0, 1.6,
                                "band_kaminarimon")
    assert band.meta["parent"] == "kaminarimon" and band.sector == "gate"
    at: dict[tuple[float, ...], list[tuple[float, float]]] = {}
    for part in band.parts:
        for v, uv in zip(part.vertices, part.uv):
            at.setdefault(tuple(round(c, 6) for c in v), []).append(uv)
    seams = [uvs for uvs in at.values() if len(uvs) == 2]
    assert len(seams) == 8                                # 2 seams x top and bottom x outer and inner
    for (u0, v0), (u1, v1) in seams:
        assert v0 == v1 and u0 - u1 == pytest.approx(round(u0 - u1), abs=1e-9)


def _nakamise_signs(data):
    asm = sector_assemblies(data, "nakamise")
    return asm, [a for a in asm if a.name.endswith(SIGNS)]


def _cell(p):
    """The atlas cell a sign face shows, by the corner of its UVs."""
    return (round(min(u for u, _ in p.uv), 6), round(min(v for _, v in p.uv), 6))


def test_nakamise_signs_read_left_to_right_from_the_street():
    # Boards, LED screens, tickers and rooftop adverts face the street: on their side nearer the centre line U grows
    # to the right of a visitor looking at them and V upwards, so no text shows mirrored or turned to the wall.
    data = build_layout()
    seen = set()
    for s in ar_faces.of(*STREET_DEVICES):
        for f, (bl, br, _, tl) in zip(s.faces, ar_faces.world_faces(s), strict=True):
            n = normal(f.yaw)
            assert n[0] * bl[0] < -0.99 * abs(bl[0]), s.key                 # its front looks at the centre line
            right = (-n[2], 0.0, n[0])                                       # of a visitor looking along -n
            assert g.dot(g.sub(br, bl), right) > 0 and tl[1] > bl[1], s.key
        seen.add(s.group)
    for a in (a for a in _nakamise_signs(data)[1] if a.name.endswith(FACING)):
        for p in (p for p in a.parts if MATERIALS[p.material].image):
            near = min(abs(v[0]) for v in p.vertices)
            front = [(v, uv) for v, uv in zip(p.vertices, p.uv) if abs(v[0]) < near + 1e-6]
            assert len(front) == 4, (a.name, p.name)
            right = -1.0 if front[0][0][0] > 0 else 1.0       # looking east, the visitor's right is south (-Z)
            across = sorted(front, key=lambda t: t[0][2] * right)
            up = sorted(front, key=lambda t: t[0][1])
            assert max(uv[0] for _, uv in across[:2]) < min(uv[0] for _, uv in across[2:]), (a.name, p.name)
            assert max(uv[1] for _, uv in up[:2]) < min(uv[1] for _, uv in up[2:]), (a.name, p.name)
            seen.add(a.name.rsplit("-", 1)[1])
    assert seen == {f.lstrip("-") for f in FACING} | set(STREET_DEVICES)


def test_every_shop_shows_its_own_name_and_every_closed_shop_a_screen():
    # One name board per shop, over its own shop, and no name twice along the street (each board its own cell).
    # Every closed shop's shutter, and only those, has an LED screen in front (#288: an AR device of the row): within
    # the shutter's width, over most of its height, its face on the row's street face and the shutter behind it.
    data = build_layout()
    asm = {a.name: a for a in sector_assemblies(data, "nakamise")}
    devices = ar_faces.of("shutter")
    cells, shops = set(), 0
    for m in (m for m in data["masses"] if m["kind"] == "shop-row"):
        name = m["id"].replace("shops-", "nakamise-")
        bays: list[tuple[float, float, bool]] = []
        shop_row(m, bays)
        boards = asm[f"{name}-signs"].parts
        assert len(boards) == len(bays), name
        for (za, zb, _), b in zip(bays, boards):
            lo, hi = g.bounds([b])
            assert za < lo[2] and hi[2] < zb, (name, b.name)
            cells.add(_cell(b))
        shops += len(bays)
        street = abs(m["min"][0] if m["min"][0] > 0 else m["max"][0])
        shutters = {p.name.removeprefix("shutter"): g.bounds([p]) for p in asm[name].parts
                    if p.name.startswith("shutter") and "box" not in p.name}
        at = {s.key.rsplit("-", 1)[1]: g.bounds([q]) for s in devices if s.parent == name
              for q in ar_faces.quads([s])}
        assert at.keys() == shutters.keys(), name
        for k, (lo, hi) in at.items():
            slo, shi = shutters[k]
            assert slo[2] <= lo[2] and hi[2] <= shi[2] and slo[1] <= lo[1] and hi[1] <= shi[1], (name, k)
            assert math.isclose((hi[2] - lo[2]) / (hi[1] - lo[1]), 2.0, rel_tol=1e-6), (name, k)
            assert min(abs(lo[0]), abs(hi[0])) == pytest.approx(street), (name, k)
            assert max(abs(lo[0]), abs(hi[0])) < min(abs(slo[0]), abs(shi[0])), (name, k)
    assert len(cells) == shops


def test_closed_shutter_adverts_do_not_repeat_or_omit_assigned_sheets():
    # S: a repeated shutter entry silently gives two devices one key (one DisplayID, the same advert) and an entry out
    # of order another's number. #288: one device per ``SHUTTER_ADS`` entry, its own key, in that order.
    keys = [s.key for s in ar_faces.of("shutter")]
    assert keys == [signage.shutter_key(row, bay) for row, bay in signage.SHUTTER_ADS]
    assert len(set(keys)) == len(keys) == len(signage.SHUTTER_ADS)


def test_nakamise_signs_keep_out_of_everything_around_them():
    # A sign touches what holds it but never cuts into anything (1 cm of play): LED screens stand in front of the
    # shutters, tickers under the eave beams and over the windows, below the lantern wires; blade signs between the
    # window columns clear of the slab lips, air-conditioners and downspouts; rooftop adverts clear of the parapet,
    # tank, antenna and condensers. The sloping roofs of a sign's own row are left out (their boxes reach far past
    # the slopes): a name board stands on the pent roof (the next test), and a ticker stays under the eave beam
    # (a box, checked here) on which the main roof rests.
    data = build_layout()
    asm, signs = _nakamise_signs(data)
    lanterns = [a for a in sector_assemblies(data, "overhead") if a.name.startswith("lanterns-")]
    around = [(b, q.name, g.bounds([q])) for b in asm + lanterns for q in b.parts]
    assert {a.name.rsplit("-", 1)[1] for a in signs} == {k.lstrip("-") for k in SIGNS}
    # Each part with its own sign object and the object that sign hangs on. #288: an LED screen's face (an AR device)
    # hangs on its shop row, or on its rooftop frame (``-billboard``, a sign of its building).
    held = [(a.name, a.meta["parent"], p) for a in signs for p in a.parts]
    for s in ar_faces.of(*STREET_DEVICES):
        own, parent = (None, s.parent) if s.group == "shutter" else (s.parent, s.parent.removesuffix("-billboard"))
        held += [(own, parent, q) for q in ar_faces.quads([s])]
    for own, parent, p in held:
        lo, hi = g.bounds([p])
        for b, q, (qlo, qhi) in around:
            if b.name == own or (b.name == parent and q.startswith(("pent", "roof-", "soffit-"))):
                continue
            assert not all(lo[k] < qhi[k] - 0.01 and qlo[k] < hi[k] - 0.01 for k in range(3)), \
                (own, p.name, b.name, q)


def test_name_boards_stand_on_their_pent_roofs():
    # Each name board's lower edge lies on the pent roof's sloping top, front and back (1 cm into it to 2 cm over
    # it), so the board neither floats nor sinks into the tiles.
    data = build_layout()
    asm = {a.name: a for a in sector_assemblies(data, "nakamise")}
    boards = 0
    for a in (a for a in asm.values() if a.name.endswith("-signs")):
        pent = next(p for p in asm[a.meta["parent"]].parts if p.name == "pent")
        edge, wall = sorted({round(v[0], 6) for v in pent.vertices}, key=abs)       # the street edge is nearer x = 0
        ye, yw = (max(v[1] for v in pent.vertices if abs(v[0] - x) < 1e-6) for x in (edge, wall))
        for b in a.parts:
            low = min(v[1] for v in b.vertices)
            for x, y, _ in (v for v in b.vertices if v[1] < low + 1e-6):
                assert -0.01 <= y - (ye + (yw - ye) * (x - edge) / (wall - edge)) <= 0.02, (a.name, b.name)
            boards += 1
    assert boards


def test_every_back_building_carries_blade_signs_with_their_own_tenants():
    # Each building behind the shops gets blade signs (a building the seam rules leave bare is a bug, not a quiet
    # gap), and the buildings take the next cells of ``sign-blades`` in turn, so no tenant shows twice.
    data = build_layout()
    blades = [a for a in _nakamise_signs(data)[1] if a.name.endswith("-blades")]
    backs = {f"bldg-{m['id']}" for m in data["masses"] if m["id"].startswith("back-")}
    assert {a.meta["parent"] for a in blades} == backs
    faces = [p for a in blades for p in a.parts if p.material == "sign_blade" and p.name.endswith("-s")]
    assert len({_cell(p) for p in faces}) == len(faces)


def test_signs_leave_the_skytree_over_the_hozomon_in_view():
    # Spec 8.2 V2: from just inside the Kaminarimon the Sky Tree's trunk shows over the Hozomon. No sign may rise
    # into that wedge above the Hozomon's roof line (``layout.skytree_limit``, the limit the far scenery keeps);
    # each part's footprint is checked every 0.5 m, so a long board crossing the wedge is caught too.
    data = build_layout()
    sky = next(item for item in data["backdrop"] if item["id"] == "skytree")
    limit = skytree_limit(sky, data["masses"])
    parts = [p for a in _nakamise_signs(data)[1] for p in a.parts]
    for p in parts + ar_faces.quads(ar_faces.of(*STREET_DEVICES)):         # #288: and the LED screens' faces
        lo, hi = g.bounds([p])
        nx, nz = (max(1, math.ceil((hi[k] - lo[k]) / 0.5)) for k in (0, 2))
        for i in range(nx + 1):
            for j in range(nz + 1):
                cap = limit(lo[0] + (hi[0] - lo[0]) * i / nx, lo[2] + (hi[2] - lo[2]) * j / nz, 0.0)
                assert cap is None or hi[1] <= cap, (p.name, round(cap, 2))


def test_floating_holograms_touch_nothing():
    # Stage 3 M-4: the free-standing holograms (the guide over its stand on the plaza, the Nakamise sign behind the
    # Kaminarimon, the sponsors in front of the Hozomon) keep 5 cm clear of every part of every sector, their own
    # stand and their neighbours included, so none cuts into a roof, a lantern row or a cable. #288: the sponsors'
    # are AR devices; each of their faces keeps clear.
    data = build_layout()
    parts = [(a.name, p, g.bounds([p])) for s in SECTORS for a in sector_assemblies(data, s) for p in a.parts]
    holos = [(n, p, b) for n, p, b in parts if n in FLOATING]
    assert {n for n, _, _ in holos} == set(FLOATING)
    assert all(holo.material.startswith("holo") for _, holo, _ in holos)
    sponsors = ar_faces.of("sponsor")
    assert len(sponsors) == len(signage.SPONSORS)
    holos += [("hozomon", q, g.bounds([q])) for q in ar_faces.quads(sponsors)]
    for name, holo, (lo, hi) in holos:
        for other, p, (olo, ohi) in parts:
            if p is holo:
                continue
            assert not all(lo[k] - HOLO_CLEARANCE < ohi[k] and olo[k] < hi[k] + HOLO_CLEARANCE for k in range(3)), \
                (name, holo.name, other, p.name)


def test_lantern_bands_wrap_the_waist_of_their_lanterns():
    # The e-paper band hangs with its great lantern (a child of it), round the waist of the paper and never inside
    # it, so the paper does not poke through the scrolling text.
    data = build_layout()
    for sector, name in (("gate", "kaminarimon-lantern-band"), ("hozomon", "hozomon-lantern-band"),
                         ("hondo", "hondo-lantern-band")):
        asm = {a.name: a for a in sector_assemblies(data, sector)}
        band = asm[name]
        paper = next(p for p in asm[band.meta["parent"]].parts if p.name.endswith("-paper"))
        (plo, phi), (blo, bhi) = g.bounds([paper]), g.bounds(band.parts)
        cx, cz = (plo[0] + phi[0]) / 2, (plo[2] + phi[2]) / 2
        assert abs((blo[1] + bhi[1]) / 2 - (plo[1] + phi[1]) / 2) < 0.05, name
        inner = min(math.hypot(v[0] - cx, v[2] - cz) for p in band.parts for v in p.vertices)
        waist = max(math.hypot(v[0] - cx, v[2] - cz) for v in paper.vertices if blo[1] <= v[1] <= bhi[1])
        assert waist <= inner + 1e-6, name
