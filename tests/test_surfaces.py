import numpy as np
import pytest

from modeling.asakusa01 import surfaces as sf
from modeling.asakusa01.materials import MATERIALS
from modeling.asakusa01.vcolor import WEAR


@pytest.mark.parametrize("name", list(sf.SURFACES))
def test_surfaces_tile_without_a_seam(name):
    # The wrap from the last column to the first (and the last row to the first) must look like any
    # step inside the texture: no brighter line where one tile meets the next.
    albedo, normal = sf.surface_maps(name, 128)
    a = albedo.astype(float).mean(axis=2)
    inner_u = np.percentile(np.abs(np.diff(a, axis=1)), 99)
    inner_v = np.percentile(np.abs(np.diff(a, axis=0)), 99)
    assert np.abs(a[:, 0] - a[:, -1]).mean() <= inner_u
    assert np.abs(a[0] - a[-1]).mean() <= inner_v


@pytest.mark.parametrize("name", list(sf.SURFACES))
def test_surface_maps_are_deterministic_and_normals_face_out(name):
    a1, n1 = sf.surface_maps(name, 64)
    a2, n2 = sf.surface_maps(name, 64)
    assert np.array_equal(a1, a2) and np.array_equal(n1, n2)
    n = n1.astype(float) / 255 * 2 - 1
    assert (n[..., 2] > 0.3).all()
    assert np.allclose(np.linalg.norm(n, axis=-1), 1.0, atol=0.03)


def test_textured_materials_match_their_surfaces():
    # A material's UVs are scaled by its ``tile``; the texture covers ``Surface.metres``. They must agree or
    # joints and tile rows come out the wrong size.
    for name, spec in MATERIALS.items():
        if spec.surface:
            assert spec.tile == sf.SURFACES[spec.surface].metres, name
        if spec.family:
            assert spec.family in WEAR, name
