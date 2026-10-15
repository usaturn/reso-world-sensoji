import math

from modeling.asakusa01 import geometry as g
from modeling.asakusa01 import signage
from modeling.asakusa01.layout import build_layout
from modeling.asakusa01.sectors import SECTORS, sector_assemblies
from tests.test_wa import _paired_edges


def test_every_sign_has_its_own_cell_in_its_atlas():
    # Each catalogue entry gets a cell; cells stay inside the texture and never overlap.
    for name, count in (("sign-boards", len(signage.SHOP_NAMES)), ("sign-blades", len(signage.BLADE_TEXTS)),
                        ("holo", len(signage.HOLO_TEXTS))):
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


def test_blades_and_billboards_miss_their_buildings_fittings():
    # Blade signs stand between window columns and away from the downspout; rooftop adverts stand clear of
    # the parapet, tank, antenna and condensers.
    data = build_layout()
    asm = {a.name: a for a in sector_assemblies(data, "nakamise")}
    fitted = ("-glass", "-frame", "-ac", "door", "downspout", "parapet", "tank", "antenna", "condenser")
    signs = [a for n, a in asm.items() if n.endswith(("-blades", "-billboard"))]
    assert signs
    for a in signs:
        owner = asm[a.meta["parent"]]
        boxes = [g.bounds([p]) for p in owner.parts if any(f in p.name for f in fitted)]
        for p in a.parts:
            lo, hi = g.bounds([p])
            for blo, bhi in boxes:
                assert not all(lo[k] < bhi[k] and blo[k] < hi[k] for k in range(3)), (a.name, p.name)


def test_holograms_float_clear_of_everything():
    # The free-floating holograms (sponsors at the Hozomon, the guides by the Kaminarimon) touch nothing built.
    data = build_layout()
    every = [(a.name, g.bounds([p])) for s in SECTORS for a in sector_assemblies(data, s) for p in a.parts]
    holos = [(a.name, g.bounds([p])) for s in SECTORS for a in sector_assemblies(data, s) for p in a.parts
             if p.material == "holo_text"]
    assert holos
    for name, (lo, hi) in holos:
        for other, (olo, ohi) in every:
            if other == name:
                continue
            assert not all(lo[k] < ohi[k] and olo[k] < hi[k] for k in range(3)), (name, other)
