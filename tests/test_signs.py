import pytest

from modeling.asakusa01 import signs


def test_sign_textures_are_drawn_the_same_every_time():
    # Drawing them also checks that every catalogue character has a glyph in the font it is drawn with.
    first, second = signs.textures(), signs.textures()
    assert first.keys() == second.keys()
    for name in first:
        assert first[name].tobytes() == second[name].tobytes(), name


def test_fit_shrinks_a_long_text_into_its_box():
    f = signs.fit("PACHI-SOUVENIR", "dela", (460, 80), 96)
    left, top, right, bottom = f.getbbox("PACHI-SOUVENIR")
    assert right - left <= 460 and bottom - top <= 80


def test_runs_pick_a_font_that_has_their_script():
    assert signs.script("환영합니다", "dela") == "kr"
    assert signs.script("欢迎光临", "dela") == "sc"
    assert signs.script("雷おこし", "yuji") == "yuji"


def test_a_character_missing_from_the_font_is_refused():
    # Pillow draws a character its font lacks as an empty box (tofu) without complaint; the signs refuse it,
    # so a catalogue entry in a script the font cannot draw fails the render instead of reaching the world.
    dela = signs.font("dela", 64)
    signs.check_glyphs("雷おこし N◎VA ★◆↑¥", dela)
    with pytest.raises(ValueError, match="환영"):
        signs.check_glyphs("환영", dela)


def test_scrolling_strips_wrap_without_cutting_a_glyph():
    # The strips were laid out until they ran off the edge, so the wrap showed half a glyph ("雷|雷門") and a
    # long ticker never reached its last runs. Now whole cycles fit: nothing touches the edge columns.
    for name, args in signs.scrolling_strips().items():
        size, bg = args[0], args[2]
        img = signs.strip(*args)
        for x in (0, size[0] - 1):
            assert {img.getpixel((x, y)) for y in range(size[1])} == {bg}, (name, x)


def test_every_run_of_a_scrolling_strip_is_drawn_the_same_number_of_times():
    for name, (size, text, _bg, _fg, kind, _dots) in signs.scrolling_strips().items():
        placed = signs.strip_layout(size, text, kind)
        counts = {p.run: sum(1 for q in placed if q.run == p.run) for p in placed}
        assert len(set(counts.values())) == 1, (name, counts)
        assert all(0 <= p.x and p.x + p.width <= size[0] for p in placed), name
