"""Prevent silently repeated/lost creatives and mirrored or stretched drone adverts."""
from PIL import Image

from modeling.asakusa01.materials import MATERIALS


def test_drone_atlases_keep_all_input_frames_in_disjoint_native_order(tmp_path):
    # Reusing a source group, dropping a sheet or stacking top-first silently loses/reorders adverts.
    from modeling.asakusa01 import drone_ads

    expected = {}
    for sheet in range(24):
        image = Image.new("RGB", (8, 10))
        for frame in range(10):
            ident = sheet * 10 + frame + 1
            cell = Image.new("RGB", (4, 2))
            cell.putdata([(ident, x * 30, y * 70) for y in range(2) for x in range(4)])
            expected[ident] = cell.tobytes()
            image.paste(cell, ((frame % 2) * 4, (4 - frame // 2) * 2))
        image.save(tmp_path / f"nova_sprite_{sheet + 1:02d}.png")

    atlases = drone_ads.textures(tmp_path)
    seen = set()
    for drone_index in range(8):
        spec = MATERIALS[f"ad_drone_{drone_index + 1:02d}"]
        atlas = atlases[spec.image]
        cols, rows, frames, _seconds = spec.sprite
        assert frames == cols * rows == 30
        assert atlas.size == (8, 30)
        actual = []
        for k in range(frames):
            left, top = (k % cols) * 4, (rows - 1 - k // cols) * 2
            cell = atlas.crop((left, top, left + 4, top + 2))
            ident = cell.getpixel((0, 0))[0]
            assert cell.tobytes() == expected[ident]
            actual.append(ident)
        assert actual == list(range(drone_index * 30 + 1, drone_index * 30 + 31))
        assert seen.isdisjoint(actual)
        seen.update(actual)
    assert seen == set(range(1, 241))
