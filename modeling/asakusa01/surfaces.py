"""Tileable Japanese surface textures for asakusa01 (stage 2b): albedo + tangent-space normal map.

Each surface is a periodic height field (metres) and an absolute linear albedo on a ``size`` x ``size``
grid that covers ``Surface.metres`` square, so the maps tile seamlessly. Unlike slum02, the albedo is the
final colour: the Blender exporter turns a Principled Base Color image into the material's albedo texture
directly, with no colour multiplier. The cause-based dirt and the ambient occlusion are vertex colours
(``vcolor.py``), so the textures carry grain, joints and wear but no large-scale dirt of their own.

Image rows run down the image while V runs up it (OpenGL/Unity normal convention: +X along U, +Y along V).
The noise helpers are copied from slum02's ``surfaces.py``.

Run: ``uv run python -m modeling.asakusa01.surfaces`` (writes ``artifacts/asakusa01/textures``).
NumPy is required here only; Blender-side modules never import this file.
"""
from __future__ import annotations

import struct
import zlib
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from modeling.asakusa01 import PROJECT_ROOT, SEED, STOREY
from modeling.asakusa01.layout import GROUND_TOP

OUTPUT_DIR = PROJECT_ROOT / "artifacts" / "asakusa01" / "textures"


# --------------------------------------------------------------------------- periodic noise (slum02)


def _smooth(t: np.ndarray) -> np.ndarray:
    return t * t * t * (t * (t * 6 - 15) + 10)


def value_noise(size: int, cells: int, rng: np.random.Generator) -> np.ndarray:
    """Periodic value noise in [0, 1] with ``cells`` lattice cells across the tile."""
    lattice = rng.random((cells, cells), dtype=np.float32)
    coord = np.arange(size, dtype=np.float32) * (cells / size)
    i0 = np.floor(coord).astype(np.int64)
    f = _smooth(coord - i0)
    i0 %= cells
    i1 = (i0 + 1) % cells
    a, b = lattice[np.ix_(i0, i0)], lattice[np.ix_(i0, i1)]
    c, d = lattice[np.ix_(i1, i0)], lattice[np.ix_(i1, i1)]
    fy, fx = f[:, None], f[None, :]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def fbm(size: int, cells: int, octaves: int, rng: np.random.Generator, gain: float = 0.5) -> np.ndarray:
    """Periodic fractal noise normalised to [0, 1]."""
    total = np.zeros((size, size), dtype=np.float32)
    amp, norm = 1.0, 0.0
    for o in range(octaves):
        total += amp * value_noise(size, cells * 2 ** o, rng)
        norm += amp
        amp *= gain
    total /= norm
    lo, hi = float(total.min()), float(total.max())
    return (total - lo) / (hi - lo)


def streak_noise(size: int, cells_u: int, cells_v: int, rng: np.random.Generator) -> np.ndarray:
    """Periodic value noise in [0, 1] stretched along V: narrow across U, long down the image."""
    lattice = rng.random((cells_v, cells_u), dtype=np.float32)

    def axis(cells: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        coord = np.arange(size, dtype=np.float32) * (cells / size)
        i0 = np.floor(coord).astype(np.int64)
        return i0 % cells, (i0 + 1) % cells, _smooth(coord - i0)

    r0, r1, fy = axis(cells_v)
    c0, c1, fx = axis(cells_u)
    fy, fx = fy[:, None], fx[None, :]
    top = lattice[np.ix_(r0, c0)] * (1 - fx) + lattice[np.ix_(r0, c1)] * fx
    bottom = lattice[np.ix_(r1, c0)] * (1 - fx) + lattice[np.ix_(r1, c1)] * fx
    return top * (1 - fy) + bottom * fy


def _ramp(x: np.ndarray, lo: float, hi: float) -> np.ndarray:
    return np.clip((x - lo) / (hi - lo), 0.0, 1.0)


def _mix(rgb: np.ndarray, colour: tuple[float, float, float], weight: np.ndarray) -> np.ndarray:
    return rgb * (1 - weight[..., None]) + np.asarray(colour, dtype=np.float32) * weight[..., None]


def _uv(size: int, metres: float) -> tuple[np.ndarray, np.ndarray]:
    """Metre coordinates of every pixel: U across the image, V up it (row 0 is the top, V = metres)."""
    t = (np.arange(size, dtype=np.float32) + 0.5) * (metres / size)
    return np.meshgrid(t, metres - t, indexing="xy")


# --------------------------------------------------------------------------- surfaces


def kawara(size: int, metres: float, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Japanese pan-and-round roof tiles (本瓦葺) seen with U across the slope and V up it: rows of round
    tiles (丸瓦) with flat tiles (平瓦) between, every course stepping over the one below."""
    pitch, course = metres / 8, metres / 8                     # 8 columns and 8 courses per tile
    u, v = _uv(size, metres)
    fu, fv = (u / pitch) % 1.0, (v / course) % 1.0
    col = np.floor(u / pitch).astype(np.int64) % 8
    row = np.floor(v / course).astype(np.int64) % 8
    x = (fu - 0.5) * 2                                          # -1..1 across a column, round tile in the middle
    round_w = 0.46
    rnd = np.sqrt(np.clip(1 - (x / round_w) ** 2, 0.0, 1.0)) * 0.055
    flat = -0.012 * np.cos(np.pi * np.clip((np.abs(x) - round_w) / (1 - round_w), 0.0, 1.0)) - 0.012
    lap = 0.018 * (1 - fv) ** 1.5                               # each course is thickest at its lower edge
    on_round = np.abs(x) < round_w
    height = np.where(on_round, rnd + lap * 0.6, flat + lap)
    tone = rng.uniform(0.82, 1.18, (8, 8)).astype(np.float32)[row, col]
    grain = value_noise(size, size // 4, rng)
    base = np.array([0.085, 0.09, 0.098], dtype=np.float32)
    rgb = base * (tone * (0.9 + 0.2 * grain))[..., None]
    rgb = _mix(rgb, (0.16, 0.165, 0.17), _ramp(rnd / 0.055, 0.75, 1.0) * 0.5)          # worn crowns
    rgb = _mix(rgb, (0.035, 0.035, 0.03), (~on_round) * _ramp(fbm(size, 8, 4, rng), 0.55, 0.85) * 0.6)
    rgb = _mix(rgb, (0.03, 0.03, 0.028), _ramp(fv, 0.85, 1.0) * 0.5)                  # shadow under laps
    return height.astype(np.float32), rgb


def lacquer(size: int, metres: float, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Vermilion lacquer (朱塗り) on timber: brush streaks along V, faded patches and small chips of dark wood."""
    streak = streak_noise(size, 96, 6, rng)
    mottle = fbm(size, 4, 4, rng)
    chips = _ramp(fbm(size, 24, 3, rng), 0.82, 0.9)
    grain = streak_noise(size, 160, 3, rng)
    height = 0.0006 * streak - 0.0015 * chips + 0.0004 * grain
    rgb = np.empty((size, size, 3), dtype=np.float32)
    rgb[...] = (0.56, 0.07, 0.033)
    rgb *= (0.9 + 0.12 * streak + 0.08 * mottle)[..., None]
    rgb = _mix(rgb, (0.66, 0.16, 0.08), _ramp(mottle, 0.6, 0.95) * 0.45)                # faded to orange
    rgb = _mix(rgb, (0.05, 0.03, 0.02), chips)
    return height.astype(np.float32), rgb


def wood(size: int, metres: float, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Weathered timber (古材): grain along V, darker latewood lines, grey bleaching and fine checks."""
    grain = streak_noise(size, 220, 4, rng)
    rings = 0.5 + 0.5 * np.sin(grain * 40.0)
    bleach = fbm(size, 5, 4, rng)
    checks = _ramp(streak_noise(size, 300, 10, rng), 0.9, 0.97)
    height = 0.0012 * rings - 0.002 * checks
    rgb = np.empty((size, size, 3), dtype=np.float32)
    rgb[...] = (0.15, 0.095, 0.06)
    rgb *= (0.8 + 0.3 * rings)[..., None]
    rgb = _mix(rgb, (0.17, 0.15, 0.13), _ramp(bleach, 0.45, 0.95) * 0.55)              # sun-greyed
    rgb = _mix(rgb, (0.03, 0.02, 0.015), checks)
    return height.astype(np.float32), rgb


def plaster(size: int, metres: float, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """White lime plaster (漆喰): trowel undulation, fine speckle and faint grey water marks."""
    trowel = fbm(size, 6, 3, rng)
    speck = value_noise(size, size // 2, rng)
    marks = streak_noise(size, 20, 3, rng)
    height = 0.0015 * trowel + 0.0002 * speck
    rgb = np.empty((size, size, 3), dtype=np.float32)
    rgb[...] = (0.74, 0.72, 0.66)
    rgb *= (0.95 + 0.06 * trowel + 0.03 * speck)[..., None]
    rgb = _mix(rgb, (0.55, 0.54, 0.5), _ramp(marks, 0.7, 0.95) * 0.35)
    return height.astype(np.float32), rgb


def _masonry(size: int, metres: float, rng: np.random.Generator, rows: int, lengths: tuple[float, float],
             joint: float, colour: tuple[float, float, float], spread: float) -> tuple[np.ndarray, np.ndarray]:
    """Cut granite in courses: ``rows`` courses per tile, stones of random length (a whole number of stones per
    course so the tile wraps), recessed joints, per-stone tone and a salt-and-pepper grain."""
    u, v = _uv(size, metres)
    h = metres / rows
    r = np.floor(v / h).astype(np.int64) % rows
    edges = []
    for _ in range(rows):
        n = max(1, round(2 * metres / (lengths[0] + lengths[1])))
        w = rng.uniform(*lengths, n)
        cuts = np.concatenate([[0.0], np.cumsum(w)[:-1]]) * (metres / w.sum())
        edges.append(((cuts + rng.uniform(0, metres)) % metres).astype(np.float32))
    stone_id = np.zeros((size, size), dtype=np.int64)
    dist_u = np.full((size, size), np.inf, dtype=np.float32)
    for k in range(rows):
        sel = r == k
        uu = u[sel]
        e = edges[k]
        pos = (uu[:, None] - e[None, :]) % metres
        idx = np.argmin(pos, axis=1)
        stone_id[sel] = k * 100 + idx
        d = np.min(np.minimum(pos, metres - pos), axis=1)
        dist_u[sel] = d
    dist_v = np.minimum((v % h), h - (v % h))
    edge = np.minimum(dist_u, dist_v)
    groove = 1 - _ramp(edge, joint * 0.5, joint * 1.5)
    tones = rng.uniform(1 - spread, 1 + spread, 100 * rows + 100).astype(np.float32)
    tone = tones[stone_id]
    speck = value_noise(size, size // 2, rng)
    wear = fbm(size, 8, 4, rng)
    height = -0.008 * groove + 0.001 * wear + 0.0003 * speck
    rgb = np.empty((size, size, 3), dtype=np.float32)
    rgb[...] = colour
    rgb *= (tone * (0.88 + 0.24 * speck) * (0.94 + 0.12 * wear))[..., None]
    rgb = _mix(rgb, (0.04, 0.04, 0.038), groove * 0.85)
    return height.astype(np.float32), rgb


def stone(size: int, metres: float, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Dressed granite blocks (切石) for platforms, steps and bases: 0.6 m courses."""
    return _masonry(size, metres, rng, 4, (0.7, 1.2), 0.012, (0.36, 0.35, 0.33), 0.12)


def paving(size: int, metres: float, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Worn granite paving (石畳) for the site ground: 0.5 m courses of long slabs."""
    return _masonry(size, metres, rng, 8, (0.6, 1.1), 0.015, (0.3, 0.29, 0.27), 0.16)


def asphalt(size: int, metres: float, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Road asphalt (r11): dark grey with fine aggregate grain, pale chips and oily stains."""
    grain = fbm(size, 256, 2, rng)
    chips = (value_noise(size, 384, rng) > 0.93).astype(np.float32)
    patch = fbm(size, 6, 4, rng)
    stain = _ramp(fbm(size, 10, 4, rng), 0.55, 0.85)
    tone = 0.75 + 0.5 * grain
    rgb = np.empty((size, size, 3), dtype=np.float32)
    rgb[...] = (0.045, 0.045, 0.048)
    rgb *= (tone * (0.85 + 0.3 * patch))[..., None]
    rgb = _mix(rgb, (0.12, 0.12, 0.125), chips * 0.7)
    rgb = _mix(rgb, (0.015, 0.014, 0.014), stain * 0.6)
    height = 0.004 * grain + 0.003 * chips
    return height.astype(np.float32), rgb


def oil_water(size: int, metres: float, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Black polluted river water (r11): a near-black brown base with thin iridescent (thin-film) bands along
    the contour lines of a smooth noise field. The bands cover well under 15% of the area."""
    field = fbm(size, 5, 4, rng)
    ripple = fbm(size, 24, 3, rng)
    phase = field * 9.0
    dist = np.abs(phase - np.round(phase))                 # 0 on a contour line
    band = np.exp(-(dist / 0.045) ** 2) * _ramp(fbm(size, 4, 3, rng), 0.35, 0.65)
    hue = field * 14.0 + ripple * 2.0                      # thin film: the colour cycles with the film thickness
    film = np.stack([0.5 + 0.5 * np.sin(hue * 2 * np.pi + k * 2.09) for k in range(3)], axis=-1)
    rgb = np.empty((size, size, 3), dtype=np.float32)
    rgb[...] = (0.012, 0.010, 0.008)
    rgb *= (0.8 + 0.4 * ripple)[..., None]
    rgb = rgb + (film.astype(np.float32) * np.asarray((0.16, 0.12, 0.2), dtype=np.float32)) * band[..., None]
    return (0.02 * ripple).astype(np.float32), rgb.astype(np.float32)


def mud(size: int, metres: float, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Wet dark mud with small stones (r11 forest floor)."""
    clod = fbm(size, 12, 5, rng)
    fine = fbm(size, 96, 2, rng)
    stones = _ramp(value_noise(size, 64, rng), 0.88, 0.97)
    wet = _ramp(fbm(size, 7, 4, rng), 0.5, 0.75)
    rgb = np.empty((size, size, 3), dtype=np.float32)
    rgb[...] = (0.045, 0.032, 0.022)
    rgb *= (0.7 + 0.6 * clod)[..., None] * (0.9 + 0.2 * fine)[..., None]
    rgb = _mix(rgb, (0.015, 0.012, 0.01), wet * 0.6)
    rgb = _mix(rgb, (0.16, 0.15, 0.14), stones * 0.8)
    height = 0.05 * clod + 0.03 * fine + 0.04 * stones - 0.015 * wet
    return height.astype(np.float32), rgb


def promenade(size: int, metres: float, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Granite pavers for the levee-top promenade (r13): 0.5 x 1.0 m slabs in running bond, dark joints, light grime."""
    u, v = _uv(size, metres)
    rows = int(round(metres / 0.5))
    row = np.floor(v / 0.5).astype(np.int64) % rows
    offset = (row % 2) * 0.5
    col = np.floor((u / 1.0) + offset).astype(np.int64)
    cols = int(round(metres / 1.0))
    paver_id = (row * cols + (col % cols)).astype(np.int64)
    tint = rng.random(rows * cols + 1).astype(np.float32)[paver_id]
    fu = (u / 1.0 + offset) % 1.0
    fv = (v / 0.5) % 1.0
    edge = np.minimum(np.minimum(fu, 1 - fu) * 1.0, np.minimum(fv, 1 - fv) * 0.5)          # metres to the joint
    joint = 1.0 - _ramp(edge, 0.008, 0.016)
    grain = fbm(size, 192, 2, rng)
    speck = _ramp(value_noise(size, 256, rng), 0.8, 0.95)
    grime = _ramp(fbm(size, 8, 4, rng), 0.45, 0.85)
    rgb = np.empty((size, size, 3), dtype=np.float32)
    rgb[...] = (0.30, 0.29, 0.28)
    rgb *= ((0.85 + 0.3 * tint) * (0.85 + 0.3 * grain))[..., None]
    rgb = _mix(rgb, (0.42, 0.41, 0.40), speck * 0.4)
    rgb = _mix(rgb, (0.10, 0.095, 0.09), grime * 0.45)
    rgb = _mix(rgb, (0.04, 0.04, 0.04), joint * 0.9)
    height = 0.003 * grain - 0.012 * joint + 0.002 * tint
    return height.astype(np.float32), rgb.astype(np.float32)


def roof(size: int, metres: float, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Weathered concrete waterproofing for flat roofs (r13): mid grey, 2 m seams, drain streaks and damp stains."""
    u, v = _uv(size, metres)
    grain = fbm(size, 128, 3, rng)
    patch = fbm(size, 5, 4, rng)
    seam_u = 1.0 - _ramp(np.minimum(u % 2.0, 2.0 - u % 2.0), 0.012, 0.025)
    seam_v = 1.0 - _ramp(np.minimum(v % 2.0, 2.0 - v % 2.0), 0.012, 0.025)
    seam = np.maximum(seam_u, seam_v)
    streak = _ramp(streak_noise(size, 40, 3, rng), 0.62, 0.9)
    stain = _ramp(fbm(size, 9, 4, rng), 0.55, 0.85)
    rgb = np.empty((size, size, 3), dtype=np.float32)
    rgb[...] = (0.20, 0.205, 0.20)
    rgb *= ((0.8 + 0.4 * patch) * (0.9 + 0.2 * grain))[..., None]
    rgb = _mix(rgb, (0.07, 0.065, 0.055), streak * 0.55)
    rgb = _mix(rgb, (0.09, 0.085, 0.075), stain * 0.4)
    rgb = _mix(rgb, (0.05, 0.05, 0.05), seam * 0.7)
    height = 0.004 * grain - 0.006 * seam
    return height.astype(np.float32), rgb.astype(np.float32)


def lawn(size: int, metres: float, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Grass with worn bare-soil patches (r13 park)."""
    blade = fbm(size, 256, 2, rng)
    tuft = fbm(size, 40, 3, rng)
    patch = fbm(size, 6, 4, rng)
    bare = _ramp(fbm(size, 9, 4, rng), 0.62, 0.74)
    rgb = np.empty((size, size, 3), dtype=np.float32)
    rgb[...] = (0.045, 0.12, 0.035)
    rgb *= ((0.7 + 0.6 * tuft) * (0.85 + 0.3 * blade))[..., None]
    rgb = _mix(rgb, (0.10, 0.12, 0.04), _ramp(patch, 0.5, 0.8) * 0.5)         # dry, yellower grass
    rgb = _mix(rgb, (0.09, 0.065, 0.04), bare * 0.85)
    height = 0.03 * tuft + 0.02 * blade - 0.02 * bare
    return height.astype(np.float32), rgb.astype(np.float32)


def gravel(size: int, metres: float, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Fine grey-beige gravel for park paths (r13)."""
    pebble = fbm(size, 220, 2, rng)
    coarse = value_noise(size, 110, rng)
    tone = fbm(size, 7, 3, rng)
    light = _ramp(coarse, 0.7, 0.9)
    dark = _ramp(value_noise(size, 150, rng), 0.75, 0.92)
    rgb = np.empty((size, size, 3), dtype=np.float32)
    rgb[...] = (0.30, 0.275, 0.24)
    rgb *= ((0.75 + 0.5 * pebble) * (0.9 + 0.2 * tone))[..., None]
    rgb = _mix(rgb, (0.45, 0.43, 0.39), light * 0.6)
    rgb = _mix(rgb, (0.12, 0.115, 0.105), dark * 0.6)
    height = 0.02 * pebble + 0.015 * coarse
    return height.astype(np.float32), rgb.astype(np.float32)


def pond(size: int, metres: float, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Clear dark-green pond water (r13): smooth green-black with faint ripples and slightly lighter shallows."""
    ripple = fbm(size, 40, 3, rng)
    fine = fbm(size, 120, 2, rng)
    depth = fbm(size, 4, 3, rng)
    rgb = np.empty((size, size, 3), dtype=np.float32)
    rgb[...] = (0.012, 0.045, 0.030)
    rgb *= (0.85 + 0.3 * depth)[..., None]
    rgb = _mix(rgb, (0.03, 0.09, 0.06), _ramp(ripple, 0.6, 0.9) * 0.35)
    height = 0.012 * ripple + 0.004 * fine
    return height.astype(np.float32), rgb.astype(np.float32)


def _storey_dirt(size: int, metres: float, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Dirt hanging below every floor slab and splash-back above it, one storey apart. V is the world height
    and the buildings stand on the site ground, so the slabs sit at ``GROUND_TOP`` plus whole storeys; both
    bands start at a slab's centre line, inside its lip."""
    u, v = _uv(size, metres)
    below = np.mod(GROUND_TOP - v, STOREY)
    above = np.mod(v - GROUND_TOP, STOREY)
    drip = _ramp(streak_noise(size, 40, 2, rng), 0.45, 0.85) * np.exp(-below / 0.9)
    return drip.astype(np.float32), np.exp(-above / 0.25).astype(np.float32)


def facade_tile(size: int, metres: float, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Beige glazed facing tiles (二丁掛, about 0.23 x 0.06 m) in running bond with grey grout."""
    u, v = _uv(size, metres)
    cols, rows = 28, 106
    pw, ph = metres / cols, metres / rows
    row = np.floor(v / ph).astype(np.int64)
    uu = u + (row % 2) * 0.5 * pw
    col = np.floor(uu / pw).astype(np.int64) % cols
    fu, fv = (uu % pw) / pw, (v % ph) / ph
    grout = ((np.minimum(fu, 1 - fu) * pw < 0.004) | (np.minimum(fv, 1 - fv) * ph < 0.004)).astype(np.float32)
    tone = rng.uniform(0.85, 1.15, (rows, cols)).astype(np.float32)[row % rows, col]
    drip, splash = _storey_dirt(size, metres, rng)
    height = -0.003 * grout
    rgb = np.empty((size, size, 3), dtype=np.float32)
    rgb[...] = (0.5, 0.45, 0.36)
    rgb *= tone[..., None]
    rgb = _mix(rgb, (0.42, 0.41, 0.39), grout)
    rgb = _mix(rgb, (0.12, 0.11, 0.1), drip * 0.6)
    rgb *= (1 - 0.25 * splash)[..., None]
    return height.astype(np.float32), rgb


def facade_concrete(size: int, metres: float, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Board-marked concrete (打ち放し) in 1.6 x 0.8 m form panels with tie holes and water streaks."""
    u, v = _uv(size, metres)
    pw, ph = metres / 4, metres / 8
    fu, fv = (u % pw) / pw, (v % ph) / ph
    joint = ((np.minimum(fu, 1 - fu) * pw < 0.006) | (np.minimum(fv, 1 - fv) * ph < 0.006)).astype(np.float32)
    holes = np.zeros((size, size), dtype=np.float32)
    for hu in (0.125, 0.375, 0.625, 0.875):
        for hv in (0.25, 0.75):
            d = np.hypot((fu - hu) * pw, (fv - hv) * ph)
            holes = np.maximum(holes, (d < 0.015).astype(np.float32))
    tone = fbm(size, 6, 4, rng)
    drip, splash = _storey_dirt(size, metres, rng)
    height = -0.004 * joint - 0.01 * holes + 0.001 * tone
    rgb = np.empty((size, size, 3), dtype=np.float32)
    rgb[...] = (0.4, 0.4, 0.39)
    rgb *= (0.88 + 0.24 * tone)[..., None]
    rgb = _mix(rgb, (0.2, 0.2, 0.2), joint * 0.5 + holes * 0.8)
    rgb = _mix(rgb, (0.1, 0.1, 0.1), drip * 0.7)
    rgb *= (1 - 0.2 * splash)[..., None]
    return height.astype(np.float32), rgb


def facade_paint(size: int, metres: float, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Painted mortar: light paint (tinted per building by vertex colour), peeling to grey and hairline cracks.
    Stage 7 (stage 3 M-6): the peeling covers about 7 % (was 10 %) and bares a lighter grey, so the fronts on the
    plaza and the levee stay tidy (Spec 5.1); the cause-based dirt is the vertex colours'."""
    peel = _ramp(fbm(size, 8, 5, rng), 0.76, 0.80)
    cracks = _ramp(streak_noise(size, 70, 9, rng), 0.93, 0.97)
    tone = fbm(size, 5, 4, rng)
    drip, splash = _storey_dirt(size, metres, rng)
    height = -0.0015 * peel - 0.002 * cracks
    rgb = np.empty((size, size, 3), dtype=np.float32)
    rgb[...] = (0.62, 0.62, 0.6)
    rgb *= (0.93 + 0.12 * tone)[..., None]
    rgb = _mix(rgb, (0.42, 0.42, 0.41), peel)
    rgb = _mix(rgb, (0.15, 0.15, 0.15), cracks)
    rgb = _mix(rgb, (0.12, 0.11, 0.1), drip * 0.55)
    rgb *= (1 - 0.2 * splash)[..., None]
    return height.astype(np.float32), rgb



# --------------------------------------------------------------------------- far scenery (stage 6)
#
# Seen from hundreds of metres away, so they carry window bands and little else. Every feature edge stays off
# the tile border (slab bands are centred on the slab line, mullions on the bay line) so the tiles wrap.


def _near(x: np.ndarray, pitch: float, width: float) -> np.ndarray:
    """1 where ``x`` lies within ``width / 2`` of a multiple of ``pitch`` (mullions, joints, fins)."""
    d = x % pitch
    return (np.minimum(d, pitch - d) < width / 2).astype(np.float32)


def tower_glass(size: int, metres: float, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """High-rise curtain wall: two 4 m floors per tile, a grey spandrel band on each slab, dark vision glass
    with a tone per pane (sky in the reflection, brighter towards the pane's top) and mullions every 1.6 m."""
    u, v = _uv(size, metres)
    floor, bay = metres / 2, metres / 5
    fv = (v + 0.45) % floor
    spandrel = (fv < 0.9).astype(np.float32)
    row = np.floor((v + 0.45) / floor).astype(np.int64) % 2
    col = np.floor(u / bay).astype(np.int64) % 5
    tone = rng.uniform(0.7, 1.35, (2, 5)).astype(np.float32)[row, col]
    rgb = np.empty((size, size, 3), dtype=np.float32)
    rgb[...] = (0.05, 0.08, 0.105)
    rgb *= (tone * (0.85 + 0.35 * _ramp(fv, 0.9, floor)))[..., None]
    rgb = _mix(rgb, (0.2, 0.225, 0.25), spandrel)
    mull = _near(u, bay, 0.1)
    rgb = _mix(rgb, (0.32, 0.34, 0.36), mull)
    height = 0.01 * spandrel + 0.02 * mull
    return height.astype(np.float32), rgb


def tower_ribbon(size: int, metres: float, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Office slab with ribbon windows: per 4 m floor a 2.2 m precast band over the slab and a 1.8 m window
    strip, panel joints every 2 m, window mullions every metre and faint streaks under the sills."""
    u, v = _uv(size, metres)
    floor = metres / 2
    fv = (v + 1.1) % floor
    window = (fv >= 2.2).astype(np.float32)
    tone = fbm(size, 6, 4, rng)
    drip = _ramp(streak_noise(size, 24, 2, rng), 0.5, 0.9) * _ramp(2.2 - fv, 0.0, 1.6) * (1 - window)
    rgb = np.empty((size, size, 3), dtype=np.float32)
    rgb[...] = (0.46, 0.46, 0.44)
    rgb *= (0.9 + 0.2 * tone)[..., None]
    rgb = _mix(rgb, (0.24, 0.24, 0.23), drip * 0.5 + _near(u, 2.0, 0.04) * (1 - window) * 0.6)
    col = np.floor(u).astype(np.int64) % int(round(metres))
    row = np.floor((v + 1.1) / floor).astype(np.int64) % 2
    glass = rng.uniform(0.75, 1.3, (2, int(round(metres)))).astype(np.float32)[row, col]
    rgb = _mix(rgb, (0.045, 0.055, 0.065), window * (1 - _near(u, 1.0, 0.06)))
    rgb *= np.where(window > 0, glass, 1.0)[..., None]
    height = -0.03 * window - 0.003 * _near(u, 2.0, 0.04) * (1 - window)
    return height.astype(np.float32), rgb


def tower_grid(size: int, metres: float, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Older tiled tower with punched windows: 4 m floors, 2 m bays, a 1 x 2 m window per bay with a light sill."""
    u, v = _uv(size, metres)
    floor, bay = metres / 2, metres / 4
    fu, fv = u % bay, v % floor
    window = ((np.abs(fu - bay / 2) < 0.5) & (fv > 1.3) & (fv < 3.3)).astype(np.float32)
    sill = ((np.abs(fu - bay / 2) < 0.6) & (fv > 1.18) & (fv <= 1.3)).astype(np.float32)
    row = np.floor(v / floor).astype(np.int64) % 2
    col = np.floor(u / bay).astype(np.int64) % 4
    glass = rng.uniform(0.7, 1.4, (2, 4)).astype(np.float32)[row, col]
    tone = fbm(size, 8, 4, rng)
    rgb = np.empty((size, size, 3), dtype=np.float32)
    rgb[...] = (0.34, 0.29, 0.23)
    rgb *= (0.9 + 0.2 * tone)[..., None]
    rgb = _mix(rgb, (0.5, 0.48, 0.44), sill)
    rgb = _mix(rgb, (0.045, 0.05, 0.055), window)
    rgb *= np.where(window > 0, glass, 1.0)[..., None]
    height = -0.06 * window + 0.02 * sill
    return height.astype(np.float32), rgb


def midrise(size: int, metres: float, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Mid-rise flats and offices: 3.2 m storeys, a light slab edge on each floor, a window per 1.6 m bay and
    an air conditioner beside some of them."""
    u, v = _uv(size, metres)
    bay = metres / 4
    fu, fv = u % bay, v % STOREY
    slab = (((v + 0.12) % STOREY) < 0.24).astype(np.float32)
    window = ((fu > 0.25) & (fu < 1.3) & (fv > 0.85) & (fv < 2.45)).astype(np.float32)
    row = np.floor(v / STOREY).astype(np.int64) % 2
    col = np.floor(u / bay).astype(np.int64) % 4
    has_ac = (rng.random((2, 4)) < 0.5)[row, col]
    ac = (has_ac & (fu > 1.36) & (fu < 1.54) & (fv > 0.9) & (fv < 1.3)).astype(np.float32)
    tone = fbm(size, 6, 4, rng)
    rgb = np.empty((size, size, 3), dtype=np.float32)
    rgb[...] = (0.42, 0.4, 0.36)
    rgb *= (0.88 + 0.24 * tone)[..., None]
    rgb = _mix(rgb, (0.55, 0.54, 0.52), slab)
    rgb = _mix(rgb, (0.05, 0.055, 0.06), window)
    rgb = _mix(rgb, (0.6, 0.6, 0.58), ac)
    height = -0.05 * window + 0.03 * slab + 0.04 * ac
    return height.astype(np.float32), rgb


def slum_block(size: int, metres: float, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Stained concrete blocks across the river: small windows of uneven size (some boarded up, some missing),
    rust and long dark streaks."""
    u, v = _uv(size, metres)
    bay, n = metres / 4, 4
    fu, fv = u % bay, v % STOREY
    row = np.floor(v / STOREY).astype(np.int64) % 2
    col = np.floor(u / bay).astype(np.int64) % n
    present = (rng.random((2, n)) < 0.75)[row, col]
    hw = rng.uniform(0.3, 0.5, (2, n)).astype(np.float32)[row, col]
    hh = rng.uniform(0.4, 0.6, (2, n)).astype(np.float32)[row, col]
    boarded = (rng.random((2, n)) < 0.3)[row, col]
    window = (present & (np.abs(fu - bay / 2) < hw) & (np.abs(fv - 1.7) < hh)).astype(np.float32)
    tone = fbm(size, 6, 5, rng)
    rust = _ramp(fbm(size, 4, 4, rng), 0.62, 0.8)
    streak = _ramp(streak_noise(size, 30, 2, rng), 0.45, 0.9)
    rgb = np.empty((size, size, 3), dtype=np.float32)
    rgb[...] = (0.1, 0.092, 0.085)
    rgb *= (0.8 + 0.4 * tone)[..., None]
    rgb = _mix(rgb, (0.2, 0.08, 0.04), rust * 0.6)
    rgb = _mix(rgb, (0.04, 0.035, 0.03), streak * 0.6)
    rgb = _mix(rgb, np.array((0.15, 0.11, 0.07)), window * boarded)
    rgb = _mix(rgb, (0.02, 0.02, 0.02), window * (~boarded))
    height = -0.04 * window * (~boarded) + 0.003 * tone
    return height.astype(np.float32), rgb


def arcology(size: int, metres: float, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Arcology skin for the central district, read from about 2 km: 12 m mega-floors with a 2.4 m girder band,
    thin floor lines every 4 m and vertical fins every 3 m over pale blue glass."""
    u, v = _uv(size, metres)
    mega, bay = metres / 2, metres / 8
    girder = (((v + 1.2) % mega) < 2.4).astype(np.float32)
    lines = _near(v, 4.0, 0.3) * (1 - girder)
    fins = _near(u, bay, 0.3)
    row = np.floor(v / 4.0).astype(np.int64) % int(round(metres / 4))
    col = np.floor(u / bay).astype(np.int64) % 8
    tone = rng.uniform(0.8, 1.25, (int(round(metres / 4)), 8)).astype(np.float32)[row, col]
    rgb = np.empty((size, size, 3), dtype=np.float32)
    rgb[...] = (0.08, 0.12, 0.16)
    rgb *= tone[..., None]
    rgb = _mix(rgb, (0.42, 0.44, 0.46), girder)
    rgb = _mix(rgb, (0.3, 0.32, 0.34), np.maximum(lines, fins))
    height = 0.05 * girder + 0.03 * np.maximum(lines, fins)
    return height.astype(np.float32), rgb

@dataclass(frozen=True)
class Surface:
    build: Callable[[int, float, np.random.Generator], tuple[np.ndarray, np.ndarray]]
    metres: float                        # square covered by one tile
    size: int = 1024


# New surfaces go at the end: the per-name random stream is keyed on the position.
SURFACES: dict[str, Surface] = {
    "kawara": Surface(kawara, 2.4, 2048),
    "lacquer": Surface(lacquer, 2.0),
    "wood": Surface(wood, 2.0),
    "plaster": Surface(plaster, 3.0),
    "stone": Surface(stone, 2.4),
    "paving": Surface(paving, 4.0, 2048),
    "facade-tile": Surface(facade_tile, 2 * STOREY),
    "facade-concrete": Surface(facade_concrete, 2 * STOREY),
    "facade-paint": Surface(facade_paint, 2 * STOREY),
    # Stage 6 far scenery (backdrop), read from hundreds of metres away.
    "tower-glass": Surface(tower_glass, 8.0, 512),
    "tower-ribbon": Surface(tower_ribbon, 8.0, 512),
    "tower-grid": Surface(tower_grid, 8.0, 512),
    "midrise": Surface(midrise, 2 * STOREY, 512),
    "slum-block": Surface(slum_block, 2 * STOREY, 512),
    "arcology": Surface(arcology, 24.0, 512),
    # r11: the roadway, the polluted river and the forest floor.
    "asphalt": Surface(asphalt, 4.0, 2048),
    "oil-water": Surface(oil_water, 60.0, 1024),
    "mud": Surface(mud, 4.0, 1024),
    # r13a: the levee-top promenade, flat roofs, the park lawn and paths, and the pond.
    "promenade": Surface(promenade, 4.0, 1024),
    "roof": Surface(roof, 8.0, 1024),
    "lawn": Surface(lawn, 8.0, 1024),
    "gravel": Surface(gravel, 4.0, 1024),
    "pond": Surface(pond, 30.0, 1024),
}


# --------------------------------------------------------------------------- maps and PNG (slum02)


def normal_map(height: np.ndarray, metres: float) -> np.ndarray:
    """Unit tangent-space normals (x along U, y along V; V runs up the image) from a periodic height field."""
    px = metres / height.shape[0]
    dhdu = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) / (2 * px)
    dhdv = -(np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) / (2 * px)
    n = np.stack([-dhdu, -dhdv, np.ones_like(height)], axis=-1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def _linear_to_srgb(c: np.ndarray) -> np.ndarray:
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * np.power(c, 1 / 2.4) - 0.055)


def _png(path: Path, rgb8: np.ndarray) -> None:
    h, w, _ = rgb8.shape
    raw = b"".join(b"\x00" + rgb8[r].tobytes() for r in range(h))

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def surface_maps(name: str, size: int | None = None) -> tuple[np.ndarray, np.ndarray]:
    """(albedo sRGB uint8, normal uint8) for one surface; deterministic per name and size."""
    surface = SURFACES[name]
    size = size or surface.size
    rng = np.random.default_rng([SEED, list(SURFACES).index(name)])
    height, linear = surface.build(size, surface.metres, rng)
    albedo = np.round(_linear_to_srgb(linear) * 255).astype(np.uint8)
    normal = np.round((normal_map(height, surface.metres) * 0.5 + 0.5) * 255).astype(np.uint8)
    return albedo, normal


def texture_path(name: str, kind: str, out_dir: Path = OUTPUT_DIR) -> Path:
    return out_dir / f"{name}-{kind}.png"


def write_textures(out_dir: Path = OUTPUT_DIR, size: int | None = None) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for name in SURFACES:
        albedo, normal = surface_maps(name, size)
        for kind, image in (("albedo", albedo), ("normal", normal)):
            path = texture_path(name, kind, out_dir)
            _png(path, image)
            written.append(path)
    return written


if __name__ == "__main__":
    for p in write_textures():
        print(p)
