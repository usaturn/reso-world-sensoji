"""Mayoigamori card images: the fitting tool and the catalogue (Spec 12.4, 12.6; r11)."""
import importlib.util

from PIL import Image, ImageDraw

from modeling.asakusa01 import PROJECT_ROOT, mayoiga

_spec = importlib.util.spec_from_file_location("mayoiga_prepare", PROJECT_ROOT / "assets/mayoiga/tools/prepare.py")
prepare = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(prepare)


def test_fit_into_slot_keeps_aspect_and_stands_on_the_bottom():
    img = Image.new("RGBA", (300, 200), (0, 0, 0, 0))
    ImageDraw.Draw(img).rectangle((100, 50, 199, 149), fill=(200, 30, 30, 254))   # a 100 x 100 plant
    out, (x0, y0, x1, y1) = prepare.fit_into_slot(img, (1024, 1536))
    assert out.size == (1024, 1536)
    m = prepare.MARGIN                                # a transparent margin on every side keeps sampling inside the slot
    assert y1 == 1536 - m and x1 - x0 == 1024 - 2 * m and y1 - y0 == 1024 - 2 * m and x0 == m
    assert out.getchannel("A").crop((0, 0, 1024, m)).getextrema() == (0, 0)


def test_bleed_spreads_colour_but_not_alpha():
    img = Image.new("RGBA", (16, 16), (255, 255, 255, 0))
    img.putpixel((8, 8), (10, 120, 20, 254))
    out = prepare.bleed(img)
    assert out.getpixel((9, 8))[:3] == (10, 120, 20) and out.getpixel((9, 8))[3] == 0
    assert out.getpixel((8, 8)) == (10, 120, 20, 254)


def test_every_card_has_a_slot_and_a_prepared_image():
    for name in mayoiga.KINDS:
        u0, v0, u1, v1 = mayoiga.uv_rect(name)
        assert 0 <= u0 < u1 <= 1 and 0 <= v0 < v1 <= 1
        x0, y0, x1, y1 = mayoiga.content(name)
        assert 0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1
    slots = [mayoiga.uv_rect(n) for n in mayoiga.KINDS]
    assert len(set(zip(map(mayoiga.atlas_of, mayoiga.KINDS), slots))) == len(slots)    # no two share a slot


def test_the_baked_atlas_holds_each_card_in_its_slot():
    from modeling.asakusa01 import mayoiga_bake
    atlases = mayoiga_bake.atlases()
    for atlas, names in mayoiga.ATLASES.items():
        assert atlases[atlas].size == (4096, 4096) and atlases[atlas].mode == "RGBA"
        for name in names:
            u0, v0, u1, v1 = mayoiga.uv_rect(name)
            x0, y0, x1, y1 = mayoiga.content(name)             # fractions from the slot's left and bottom
            w, h = (u1 - u0) * 4096, (v1 - v0) * 4096
            px = round(u0 * 4096 + (x0 + x1) / 2 * w)
            py = round((1 - v0) * 4096 - (y0 + y1) / 2 * h)    # the middle of the content box, image rows down
            near = atlases[atlas].crop((px - 40, py - 40, px + 40, py + 40)).getchannel("A")
            assert near.getextrema()[1] > 200, name           # a card is drawn there
