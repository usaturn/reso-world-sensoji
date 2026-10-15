from modeling.asakusa01 import signs


def test_sign_textures_are_drawn_the_same_every_time():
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
