"""Prevent silently repeated/lost creatives and mirrored or stretched drone adverts."""
import pytest
from PIL import Image

from modeling.asakusa01 import geometry as g
from modeling.asakusa01 import traffic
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
    for drone_index, (_, _, material) in enumerate(traffic.DRONES):
        spec = MATERIALS[material]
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


def test_drone_cards_read_upright_on_both_faces_without_stretching():
    # Missing explicit UVs, mirrored rear faces or the old 16:9 width all silently corrupt the artwork.
    name, pivot, material = traffic.DRONES[0]
    assembly = next(a for a in traffic.drone(name, pivot, material) if a.kind == "drone-panel")
    screens = [p for p in assembly.parts if p.material == material]
    assert screens
    normals = set()
    for screen in screens:
        assert screen.uv is not None
        for face in screen.faces:
            a, b, c = [screen.vertices[i] for i in face[:3]]
            normal = g.cross(g.sub(b, a), g.sub(c, a))
            if abs(normal[2]) < 0.1:
                continue
            sign = 1 if normal[2] > 0 else -1
            normals.add(sign)
            vertices = [screen.vertices[i] for i in face]
            xs, ys = [v[0] for v in vertices], [v[1] for v in vertices]
            width, height = max(xs) - min(xs), max(ys) - min(ys)
            assert width / height == pytest.approx(2.0)
            for i in face:
                x, y, _ = screen.vertices[i]
                u, v = screen.uv[i]
                assert u == pytest.approx((max(xs) - x) / width if sign > 0 else (x - min(xs)) / width)
                assert v == pytest.approx((y - min(ys)) / height)
    assert normals == {-1, 1}
    # Opaque framing must not silently hide the edges of an otherwise correct UV image.
    display_lo, display_hi = g.bounds(screens)
    for rail in (p for p in assembly.parts if "-rail-" in p.name):
        lo, hi = g.bounds([rail])
        assert (hi[0] <= display_lo[0] + 1e-9 or lo[0] >= display_hi[0] - 1e-9
                or hi[1] <= display_lo[1] + 1e-9 or lo[1] >= display_hi[1] - 1e-9)
