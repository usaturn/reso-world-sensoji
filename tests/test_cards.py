"""Image cards (r13 決めたこと 11, Task 10): the fitting tool, the atlas packing, the bake and the quads that stand a card
in the world (one card, and two crossed at right angles)."""
import importlib.util
import json
import math

import pytest
from PIL import Image, ImageDraw

from modeling.asakusa01 import PROJECT_ROOT, cards
from modeling.asakusa01 import geometry as g

_spec = importlib.util.spec_from_file_location("cards_prepare", PROJECT_ROOT / "assets/cards/tools/prepare.py")
prepare = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(prepare)


def test_prepare_fits_each_source_into_the_slot_of_its_shape(tmp_path):
    # A source taller than wide gets a portrait slot, one wider than tall a wide slot; the picture stands on the slot's
    # bottom edge, centred, inside a transparent margin, and cards.json records the slot and the picture's box.
    src, out = tmp_path / "source", tmp_path / "set"
    src.mkdir()
    tall = Image.new("RGBA", (200, 300), (0, 0, 0, 0))
    ImageDraw.Draw(tall).rectangle((50, 40, 149, 239), fill=(30, 140, 40, 254))          # 100 x 200
    tall.save(src / "tall.png")
    wide = Image.new("RGBA", (300, 200), (0, 0, 0, 0))
    ImageDraw.Draw(wide).rectangle((0, 100, 299, 179), fill=(140, 40, 30, 254))          # 300 x 80
    wide.save(src / "wide.png")
    prepare.prepare(src, out)
    table = json.loads((out / "cards.json").read_text(encoding="utf-8"))
    m = prepare.MARGIN
    assert table["tall"]["slot"] == [1024, 1536] and table["wide"]["slot"] == [1536, 1024]
    x0, y0, x1, y1 = table["tall"]["content"]
    assert y1 == 1536 - m and y1 - y0 == 1536 - 2 * m and abs((x0 + x1) / 2 - 512) <= 1      # height-limited, centred
    x0, y0, x1, y1 = table["wide"]["content"]
    assert y1 == 1024 - m and x0 == m and x1 == 1536 - m                                     # width-limited
    for name, size in (("tall", (1024, 1536)), ("wide", (1536, 1024))):
        img = Image.open(out / "cards" / f"{name}.png")
        assert img.size == size and img.mode == "RGBA"
        alpha = img.getchannel("A")
        for box in ((0, 0, size[0], m), (0, size[1] - m, size[0], size[1]), (0, 0, m, size[1]),
                    (size[0] - m, 0, size[0], size[1])):
            assert alpha.crop(box).getextrema() == (0, 0), (name, box)


def test_prepare_keeps_only_the_crop_box_of_a_source(tmp_path):
    # r13 決めたこと 14: a crop file cuts a source to a box (the river vistas drop their wide near water) before the
    # picture is cut to its opaque pixels; sources it does not name are fitted whole.
    src, out = tmp_path / "source", tmp_path / "set"
    src.mkdir()
    img = Image.new("RGBA", (300, 200), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 40, 299, 119), fill=(200, 200, 200, 255))           # banks and haze: 300 x 80
    d.rectangle((0, 120, 299, 199), fill=(10, 10, 10, 255))             # the near water: 300 x 80
    img.save(src / "vista.png")
    img.save(src / "whole.png")
    crop = tmp_path / "crop.json"
    crop.write_text(json.dumps({"vista": [0, 0, 300, 120]}), encoding="utf-8")
    table = prepare.prepare(src, out, crop)
    x0, y0, x1, y1 = table["vista"]["content"]
    assert (x0, x1) == (prepare.MARGIN, 1536 - prepare.MARGIN)
    assert (x1 - x0) / (y1 - y0) == pytest.approx(300 / 80, rel=0.01)               # the near water is gone
    x0, y0, x1, y1 = table["whole"]["content"]
    assert (x1 - x0) / (y1 - y0) == pytest.approx(300 / 160, rel=0.01)
    fitted = Image.open(out / "cards" / "vista.png").convert("RGB")
    assert max(fitted.getpixel((768, 1024 - prepare.MARGIN - 2))) > 150              # its foot is the haze's row


def test_packing_fills_the_grid_row_by_row_and_refuses_an_overflow():
    # Seven portraits and a wide strip (the park), or seven wide strips and a portrait (the slum), share one atlas
    # without overlapping; a ninth portrait does not fit beside eight.
    for shapes in (["portrait"] * 7 + ["wide"], ["wide"] * 7 + ["portrait"], ["portrait"] + ["wide"] * 7):
        boxes = cards.pack(shapes)
        assert len(boxes) == len(shapes)
        for shape, (left, top, right, bottom) in zip(shapes, boxes):
            assert (right - left, bottom - top) == cards.SHAPES[shape]
            assert 0 <= left and right <= cards.ATLAS_SIZE and 0 <= top and bottom <= cards.ATLAS_SIZE
        for i, a in enumerate(boxes):
            for b in boxes[i + 1:]:
                assert a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1], (shapes, a, b)
    assert cards.pack(["portrait"] * 8)[4] == (0, 1536, 1024, 3072)        # the second row starts at the left
    with pytest.raises(ValueError):
        cards.pack(["portrait"] * 9)
    # Final review M-10: a smaller atlas packs on its own grid: two wide strips stack in 2048 x 2048, a wide strip and a
    # portrait stand side by side in 4096 x 2048 but not in 2048 x 2048.
    assert cards.pack(["wide", "wide"], (2048, 2048)) == [(0, 0, 1536, 1024), (0, 1024, 1536, 2048)]
    assert cards.pack(["wide", "portrait"], (4096, 2048)) == [(0, 0, 1536, 1024), (1536, 0, 2560, 1536)]
    with pytest.raises(ValueError):
        cards.pack(["wide", "portrait"], (2048, 2048))


def test_every_card_has_a_prepared_image_of_its_shape_in_its_slot():
    for name, card in cards.CARDS.items():
        u0, v0, u1, v1 = cards.uv_rect(name)
        assert 0 <= u0 < u1 <= 1 and 0 <= v0 < v1 <= 1
        left, top, right, bottom = cards.slot_px(name)
        assert (right - left, bottom - top) == cards.SHAPES[card.shape]
        assert cards.table(card.folder)[name]["slot"] == list(cards.SHAPES[card.shape]), name
        x0, y0, x1, y1 = cards.content(name)
        assert 0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1
    for atlas, names in cards.ATLASES.items():
        boxes = [cards.slot_px(n) for n in names]
        assert len(set(boxes)) == len(boxes), atlas
        w, h = cards.atlas_size(atlas)
        assert all(0 <= b[0] and b[2] <= w and 0 <= b[1] and b[3] <= h for b in boxes), atlas


def test_the_baked_atlas_holds_each_card_in_its_slot():
    from modeling.asakusa01 import cards_bake
    atlases = cards_bake.atlases()
    assert set(atlases) == set(cards.ATLASES)
    for atlas, names in cards.ATLASES.items():
        img = atlases[atlas]
        assert img.size == cards.atlas_size(atlas) and img.mode == "RGBA"
        for name in names:
            left, top, right, bottom = cards.slot_px(name)
            x0, y0, x1, y1 = cards.content(name)                     # fractions from the slot's left and bottom
            px = round(left + (x0 + x1) / 2 * (right - left))
            # the content box's middle across, a fifth of the way up (rows down): a tree's trunk, a building's front,
            # a river vista's water (the vistas' middle is sky); a neon panda's belly is a window of glow, not solid,
            # so only its window is wider (a wide window would reach past the narrower cards' slots)
            py = round(bottom - (y0 + 0.2 * (y1 - y0)) * (bottom - top))
            r = 120 if name == "panda-neon" else 40
            assert img.crop((px - r, py - r, px + r, py + r)).getchannel("A").getextrema()[1] > 200, name
            m = 8                                                    # the slot's outer rows stay transparent
            assert img.crop((left, top, right, top + m)).getchannel("A").getextrema() == (0, 0), name


def _content_of(quad_verts, quad_uv, name):
    """The content box of one card quad in the world: (foot y, top y, left end, right end in plan) from its corners,
    using the card's content fractions along the quad (U measured from the corner with the smaller U)."""
    cx0, cy0, cx1, cy1 = cards.content(name)
    lo = min(range(4), key=lambda i: (quad_uv[i][1], quad_uv[i][0]))           # bottom corner with the smaller U
    hi = min(range(4), key=lambda i: (quad_uv[i][1], -quad_uv[i][0]))          # bottom corner with the larger U
    y0, y1 = min(v[1] for v in quad_verts), max(v[1] for v in quad_verts)
    a, b = quad_verts[lo], quad_verts[hi]
    at = lambda f: (a[0] + (b[0] - a[0]) * f, a[2] + (b[2] - a[2]) * f)   # noqa: E731
    return y0 + cy0 * (y1 - y0), y0 + cy1 * (y1 - y0), at(cx0), at(cx1)


@pytest.mark.parametrize("mirror", [False, True])
def test_a_card_stands_upright_on_its_foot_facing_its_yaw(mirror):
    # The quad is upright and faces ``yaw``; its content box has the asked height, its foot at ``bottom`` and its
    # middle on (x, z); the slot's UVs cover it, swapped left to right when mirrored.
    name = "zelkova"
    m = cards.card("t", name, 10.0, -20.0, 3.0, 25.0, 30.0, mirror)
    assert len(m.vertices) == 4 and len(m.faces) == 1 and m.material == "park_a"
    n = g.face_normal([m.vertices[i] for i in m.faces[0]])
    yaw = math.radians(30.0)
    assert abs(n[1]) < 1e-9 and n[0] * math.sin(yaw) + n[2] * math.cos(yaw) > 0.999
    foot, top, left, right = _content_of(m.vertices, m.uv, name)
    assert abs(foot - 3.0) < 1e-6 and abs(top - foot - 25.0) < 1e-6
    mid = ((left[0] + right[0]) / 2, (left[1] + right[1]) / 2)
    assert math.dist(mid, (10.0, -20.0)) < 1e-6
    (u0, v0, u1, v1) = cards.uv_rect(name)
    assert {round(u, 9) for u, _ in m.uv} == {round(u0, 9), round(u1, 9)}
    assert {round(v, 9) for _, v in m.uv} == {round(v0, 9), round(v1, 9)}
    rx, rz = -math.cos(yaw), math.sin(yaw)                       # a viewer facing the card has its right here
    by_u = sorted(range(4), key=lambda i: m.uv[i][0])
    a, b = m.vertices[by_u[0]], m.vertices[by_u[-1]]
    du = (b[0] - a[0]) * rx + (b[2] - a[2]) * rz
    assert (du < 0) == mirror                                     # U grows to the viewer's right unless mirrored


def test_a_crossed_card_is_two_upright_quads_at_right_angles_through_the_trunk():
    name = "sakura"
    m = cards.crossed("t", name, 5.0, 7.0, 1.0, 12.0, 10.0, False)
    assert len(m.vertices) == 8 and len(m.faces) == 2 and m.material == "park_a"
    normals = [g.face_normal([m.vertices[i] for i in f]) for f in m.faces]
    assert all(abs(n[1]) < 1e-9 for n in normals)
    assert abs(g.dot(normals[0], normals[1])) < 1e-9                            # at right angles
    mirrored = []
    for f in m.faces:
        verts, uv = [m.vertices[i] for i in f], [m.uv[i] for i in f]
        foot, top, left, right = _content_of(verts, uv, name)
        assert abs(foot - 1.0) < 1e-6 and abs(top - foot - 12.0) < 1e-6
        assert math.dist(((left[0] + right[0]) / 2, (left[1] + right[1]) / 2), (5.0, 7.0)) < 1e-6   # both on the trunk
        n = g.face_normal(verts)
        rx, rz = -n[2], n[0]                                     # the viewer's right, facing this quad
        by_u = sorted(range(4), key=lambda i: uv[i][0])
        a, b = verts[by_u[0]], verts[by_u[-1]]
        mirrored.append((b[0] - a[0]) * rx + (b[2] - a[2]) * rz < 0)
    assert mirrored == [False, True]                                             # the second reads mirrored
