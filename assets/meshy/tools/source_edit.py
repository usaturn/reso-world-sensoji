"""#94: edit a Meshy GLB's textures before ``finish.py`` bakes them: the crest on the badge, a roughness floor and an
emission map for the neon trim. The geometry and UVs are not touched (only image buffers change, stored as PNG).

* ``paint``: inside the disc of the crest masks (``crest_bake.py`` projects ``crest.py``'s masks into the GLB's own
  UVs) the old badge turns to black lacquer, its relief in the normal map goes flat, and the crest is painted on it.
* ``floor_roughness``: no texel glossier than the floor (the black paint's glints and wobbles show less).
* ``glow``: the base colour where it is bright, saturated cyan (the hover pods, wheel arches and sills), as an
  emission map; the dull blue-green reflections painted on the body stay dark.

Run (project directory):
  uv run python assets/meshy/tools/source_edit.py <in.glb> <crest-uv.png> <out.glb> --crest 212,172,82,1,0.28
    --lacquer 14,14,16,0,0.2 --glow 0.55,0.45 --rough-floor 0.25
"""
from __future__ import annotations

import argparse
import io
import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image

GLB, JSON, BIN = 0x46546C67, 0x4E4F534A, 0x004E4942
FLAT_NORMAL = (128.0, 128.0, 255.0)
SOFT = 0.1                    # glow: the weight runs from 0 to 1 over this much brightness or saturation


def read_glb(path) -> tuple[dict, bytes]:
    raw = Path(path).read_bytes()
    magic, version, length = struct.unpack_from("<III", raw, 0)
    if magic != GLB or version != 2 or length != len(raw):
        raise SystemExit(f"{path}: not a GLB 2.0 file")
    n, kind = struct.unpack_from("<II", raw, 12)
    if kind != JSON:
        raise SystemExit(f"{path}: the first chunk is not JSON")
    gltf = json.loads(raw[20:20 + n])
    m, kind = struct.unpack_from("<II", raw, 20 + n)
    if kind != BIN:
        raise SystemExit(f"{path}: the second chunk is not BIN")
    return gltf, raw[28 + n:28 + n + m]


def write_glb(path, gltf: dict, binary: bytes, images: dict[int, bytes]) -> None:
    """Write ``gltf`` with ``binary``'s buffer views laid out again on 4-byte boundaries; the images in ``images``
    (image index -> PNG bytes) take new bytes. ``gltf`` is updated in place."""
    swap = {gltf["images"][k]["bufferView"]: data for k, data in images.items()}
    for k in images:
        gltf["images"][k]["mimeType"] = "image/png"
    blob = bytearray()
    for i, view in enumerate(gltf["bufferViews"]):
        start = view.get("byteOffset", 0)
        data = swap[i] if i in swap else binary[start:start + view["byteLength"]]
        blob += b"\0" * (-len(blob) % 4)
        view["byteOffset"], view["byteLength"] = len(blob), len(data)
        blob += data
    blob += b"\0" * (-len(blob) % 4)
    gltf["buffers"][0]["byteLength"] = len(blob)
    text = json.dumps(gltf, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    body = struct.pack("<II", len(text), JSON) + text + struct.pack("<II", len(blob), BIN) + bytes(blob)
    Path(path).write_bytes(struct.pack("<III", GLB, 2, 12 + len(body)) + body)


def image_array(gltf: dict, binary: bytes, k: int) -> np.ndarray:
    view = gltf["bufferViews"][gltf["images"][k]["bufferView"]]
    start = view.get("byteOffset", 0)
    return np.asarray(Image.open(io.BytesIO(binary[start:start + view["byteLength"]])).convert("RGB")).astype(np.float32)


def add_emission(gltf: dict, material: dict, like: int) -> int:
    """Append an image (its bytes come with ``write_glb``) and a texture with the sampler of image ``like``'s
    texture, and make it the material's emission. Returns the new image's index."""
    gltf["bufferViews"].append({"buffer": 0, "byteOffset": 0, "byteLength": 0})
    gltf["images"].append({"mimeType": "image/png", "bufferView": len(gltf["bufferViews"]) - 1})
    sampler = next((t["sampler"] for t in gltf["textures"] if t["source"] == like and "sampler" in t), None)
    gltf["textures"].append({"source": len(gltf["images"]) - 1, **({} if sampler is None else {"sampler": sampler})})
    material["emissiveTexture"] = {"index": len(gltf["textures"]) - 1, "texCoord": 0}
    material["emissiveFactor"] = [1.0, 1.0, 1.0]
    return len(gltf["images"]) - 1


def glow(base: np.ndarray, value: float, saturation: float) -> np.ndarray:
    rgb = base / 255
    top, low = rgb.max(-1), rgb.min(-1)
    sat = (top - low) / np.maximum(top, 1e-6)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    cyan = (g > r * 1.4) & (b > r * 1.4) & (np.abs(g - b) < 0.35)
    weight = cyan * np.clip((top - value) / SOFT + 0.5, 0, 1) * np.clip((sat - saturation) / SOFT + 0.5, 0, 1)
    return base * weight[..., None]


def floor_roughness(mr: np.ndarray, floor: float) -> np.ndarray:
    out = mr.copy()
    out[..., 1] = np.maximum(out[..., 1], floor * 255)
    return out


def _fit(masks: np.ndarray, shape) -> np.ndarray:
    if masks.shape[:2] == shape[:2]:
        return masks / 255
    im = Image.fromarray(np.clip(masks, 0, 255).round().astype(np.uint8))
    return np.asarray(im.resize((shape[1], shape[0]), Image.BOX)).astype(np.float32) / 255


def paint(base, mr, normal, masks, crest, lacquer):
    """``crest`` and ``lacquer`` are (sRGB, metallic, roughness); ``masks`` R is the crest and G its disc."""
    layers = ((lacquer, 1), (crest, 0))                     # the disc first, the crest over it

    def over(target, values):
        m = _fit(masks, target.shape)
        out = target.copy()
        for value, channel in values:
            w = m[..., channel:channel + 1]
            out = out * (1 - w) + np.asarray(value, np.float32) * w
        return out

    base = over(base, [(look[0], channel) for look, channel in layers])
    keep = mr[..., 0:1].copy()                             # R is not glTF's: keep it as it was
    mr = over(mr, [((0.0, look[2] * 255, look[1] * 255), channel) for look, channel in layers])
    mr[..., 0:1] = keep
    normal = over(normal, [(FLAT_NORMAL, 1)])
    return base, mr, normal


def _look(text: str) -> tuple[tuple[float, float, float], float, float]:
    r, g, b, metal, rough = (float(v) for v in text.split(","))
    return (r, g, b), metal, rough


def _png(a: np.ndarray) -> bytes:
    out = io.BytesIO()
    Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8)).save(out, "PNG", compress_level=6)
    return out.getvalue()


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("glb")
    p.add_argument("masks")
    p.add_argument("out")
    p.add_argument("--crest", type=_look, required=True)
    p.add_argument("--lacquer", type=_look, required=True)
    p.add_argument("--glow", required=True, help="value,saturation")
    p.add_argument("--rough-floor", type=float, required=True)
    a = p.parse_args()
    if Path(a.out).exists():
        raise SystemExit(f"{a.out} exists; use a new name")
    gltf, binary = read_glb(a.glb)
    if len(gltf["materials"]) != 1:
        raise SystemExit("expected one material")
    material = gltf["materials"][0]
    pbr = material["pbrMetallicRoughness"]
    tex = gltf["textures"]
    kb, km = tex[pbr["baseColorTexture"]["index"]]["source"], tex[pbr["metallicRoughnessTexture"]["index"]]["source"]
    kn = tex[material["normalTexture"]["index"]]["source"]
    if "emissiveTexture" in material:
        raise SystemExit("the material already has an emission map")
    masks = np.asarray(Image.open(a.masks).convert("RGB")).astype(np.float32)
    base, mr, normal = (image_array(gltf, binary, k) for k in (kb, km, kn))
    if masks.shape[:2] != base.shape[:2]:
        raise SystemExit("the masks must be the base colour's size")
    base, mr, normal = paint(base, mr, normal, masks, a.crest, a.lacquer)
    mr = floor_roughness(mr, a.rough_floor)
    emission = glow(base, *(float(v) for v in a.glow.split(",")))
    ke = add_emission(gltf, material, kb)
    write_glb(a.out, gltf, binary, {kb: _png(base), km: _png(mr), kn: _png(normal), ke: _png(emission)})
    print(f"{a.out}: glow on {float((emission.max(-1) > 1).mean()):.4f} of the texels, "
          f"disc on {float((masks[..., 1] > 127).mean()):.6f}")


if __name__ == "__main__":
    main()
