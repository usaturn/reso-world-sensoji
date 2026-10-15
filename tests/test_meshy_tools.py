"""The Meshy finishing tools that run outside Blender (#87)."""
import importlib.util
import io
import struct

import numpy as np
from PIL import Image, ImageDraw

from modeling.asakusa01 import PROJECT_ROOT

_spec = importlib.util.spec_from_file_location("uvatlas_uv", PROJECT_ROOT / "assets/meshy/tools/uvatlas_uv.py")
uvatlas_uv = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(uvatlas_uv)

TETRA = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]], dtype=np.float32)
TETRA_FACES = np.array([[0, 2, 1], [0, 1, 3], [0, 3, 2], [1, 2, 3]])


def _same_corners(positions, faces, new_positions, new_faces):
    # Every face keeps its order and the positions of its corners: the UVs come back per original face corner.
    return np.array_equal(positions[faces], new_positions[new_faces])


def test_a_manifold_mesh_comes_back_unchanged():
    p, f, split = uvatlas_uv.manifold(TETRA, TETRA_FACES)
    assert split == 0 and np.array_equal(f, TETRA_FACES) and np.array_equal(p, TETRA)


def test_a_two_sided_sliver_is_split_off():
    # ningyoyaki-display (#87): a triangle and its reversed twin on the same vertices made UVAtlas fail
    # ("Non-manifold mesh"); the twin gets vertices of its own.
    faces = np.vstack([TETRA_FACES, [[1, 2, 3], [3, 2, 1]]])
    positions = TETRA
    p, f, split = uvatlas_uv.manifold(positions, faces[[0, 1, 2, 3, 5]])
    assert split == 3 and len({tuple(sorted(t)) for t in f.tolist()}) == 5
    assert _same_corners(positions, faces[[0, 1, 2, 3, 5]], p, f)


def test_an_edge_on_three_faces_and_a_bowtie_vertex_are_split():
    positions = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [-1, 0, 0], [-1, 1, 0]],
                         dtype=np.float32)
    fin = np.array([[0, 1, 2], [1, 0, 3], [0, 1, 4]])        # edge 0-1 on three faces
    p, f, split = uvatlas_uv.manifold(positions, fin)
    assert split == 3 and _same_corners(positions, fin, p, f)
    bowtie = np.array([[0, 1, 2], [0, 5, 6]])                  # two fans meet only at vertex 0
    p, f, split = uvatlas_uv.manifold(positions, bowtie)
    assert split == 1 and f[0][0] != f[1][0] and _same_corners(positions, bowtie, p, f)


def _load(name):
    spec = importlib.util.spec_from_file_location(name, PROJECT_ROOT / f"assets/meshy/tools/{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


crest = _load("crest")
source_edit = _load("source_edit")


def test_a_crest_fills_its_ring_and_drops_specks_outside_it():
    # #94: the crest (kawato_gold.png) is opaque on transparency; the disc behind it is the ring's inside, and stray
    # opaque specks outside the ring (left by cutting the picture out) belong to neither.
    im = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((20, 20, 180, 180), fill=(200, 160, 60, 255))
    d.ellipse((40, 40, 160, 160), fill=(0, 0, 0, 0))
    d.rectangle((85, 85, 115, 115), fill=(200, 160, 60, 255))
    d.rectangle((24, 24, 27, 27), fill=(200, 160, 60, 255))           # a speck outside the ring, inside its square
    m = np.asarray(crest.crest_masks(im, 64)).astype(int)
    assert m.shape == (64, 64, 3)
    assert m[32, 32, 0] > 200 and m[32, 32, 1] > 200                  # the middle piece, on the disc
    assert m[32, 17, 0] < 30 and m[32, 17, 1] > 200                   # the ring's hole: disc, no crest
    assert m[32, 2, 0] > 200                                          # the ring reaches the square's edge
    assert m[2, 2].max() < 30 and m[4, 4].max() < 30                  # the speck and the corner: nothing


def _glb(tmp_path):
    """A GLB with one triangle (positions in buffer view 0) and one 2x2 PNG base colour (buffer view 1)."""
    positions = struct.pack("<9f", 0, 0, 0, 1, 0, 0, 0, 1, 0)
    png = io.BytesIO()
    Image.new("RGB", (2, 2), (10, 20, 30)).save(png, "PNG")
    blob = positions + png.getvalue()
    gltf = {"asset": {"version": "2.0"}, "buffers": [{"byteLength": len(blob)}],
            "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": len(positions)},
                            {"buffer": 0, "byteOffset": len(positions), "byteLength": len(png.getvalue())}],
            "images": [{"mimeType": "image/png", "bufferView": 1}], "textures": [{"source": 0, "sampler": 0}],
            "samplers": [{}], "materials": [{"pbrMetallicRoughness": {"baseColorTexture": {"index": 0}}}]}
    path = tmp_path / "in.glb"
    source_edit.write_glb(path, gltf, blob, {})
    return path, positions


def test_rewriting_a_glb_swaps_only_the_images_and_wires_the_emission(tmp_path):
    # #94: source_edit.py rewrites the Meshy GLB's textures; the geometry's bytes must come back untouched, every
    # buffer view on a 4-byte boundary, the header's length the file's, and a new emission image on the material.
    path, positions = _glb(tmp_path)
    gltf, blob = source_edit.read_glb(path)
    new = io.BytesIO()
    Image.new("RGB", (2, 2), (200, 100, 50)).save(new, "PNG")
    glow = io.BytesIO()
    Image.new("RGB", (2, 2), (0, 255, 255)).save(glow, "PNG")
    k = source_edit.add_emission(gltf, gltf["materials"][0], 0)
    out = tmp_path / "out.glb"
    source_edit.write_glb(out, gltf, blob, {0: new.getvalue(), k: glow.getvalue()})
    raw = out.read_bytes()
    assert struct.unpack_from("<I", raw, 8)[0] == len(raw)
    g2, b2 = source_edit.read_glb(out)
    views = g2["bufferViews"]
    assert all(v["byteOffset"] % 4 == 0 for v in views)
    assert b2[views[0]["byteOffset"]:views[0]["byteOffset"] + views[0]["byteLength"]] == positions
    assert source_edit.image_array(g2, b2, 0)[0, 0].tolist() == [200, 100, 50]
    material = g2["materials"][0]
    assert material["emissiveFactor"] == [1.0, 1.0, 1.0]
    assert g2["textures"][material["emissiveTexture"]["index"]]["source"] == k
    assert source_edit.image_array(g2, b2, k)[0, 0].tolist() == [0, 255, 255]


def test_only_bright_saturated_cyan_glows():
    # The neon trim glows; the dull blue-green reflections painted on the body, white chrome and red lamps do not.
    base = np.array([[[80, 230, 245], [40, 70, 80], [240, 240, 240], [220, 30, 30]]], dtype=np.float32)
    out = source_edit.glow(base, 0.55, 0.45)
    assert np.allclose(out[0, 0], base[0, 0], atol=1.0)
    assert out[0, 1:].max() < 1.0


def test_the_roughness_floor_lifts_only_glossy_texels():
    # glTF packs roughness in G and metallic in B; R (unused by glTF) and B stay as they are.
    mr = np.array([[[255, 30, 0], [255, 200, 255]]], dtype=np.float32)
    out = source_edit.floor_roughness(mr, 0.25)
    assert out[0, 0].tolist() == [255, 63.75, 0] and out[0, 1].tolist() == [255, 200, 255]


def test_inside_the_disc_the_badge_turns_to_lacquer_and_crest_with_a_flat_normal():
    # Outside the disc nothing changes; on the disc the old badge becomes black lacquer and its relief goes flat; on
    # the crest, gold metal. The metallic-roughness map can be smaller than the masks (2048 against 4096).
    base = np.full((4, 4, 3), 90.0, np.float32)
    mr = np.full((2, 2, 3), 100.0, np.float32)
    normal = np.full((4, 4, 3), 60.0, np.float32)
    masks = np.zeros((4, 4, 3), np.float32)
    masks[:2, :, 1] = 255.0                                    # the top half is the disc
    masks[:2, :2, 0] = 255.0                                   # its left quarter the crest
    gold, lacquer = ((212, 172, 82), 1.0, 0.28), ((14, 14, 16), 0.0, 0.2)
    b, m, n = source_edit.paint(base, mr, normal, masks, gold, lacquer)
    assert b[0, 0].tolist() == [212, 172, 82] and b[0, 3].tolist() == [14, 14, 16] and b[3, 3].tolist() == [90] * 3
    assert n[0, 3].tolist() == [128, 128, 255] and n[3, 3].tolist() == [60] * 3
    assert np.allclose(m[0, 0], [100, 0.28 * 255, 255]) and m[1, 1].tolist() == [100] * 3
