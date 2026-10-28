"""Material palette. Keys are the strings stored on ``geometry.MeshData.material``; Blender datablocks are
named ``Asakusa01_<key>``. Colours are linear RGB.

Stage 1 and the backdrop use flat Principled colours. Stage 2b gives the Japanese materials a baked
tileable texture (``surface``: ``artifacts/asakusa01/textures/<surface>-albedo/-normal.png`` from
``surfaces.py``, one tile covering ``tile`` metres) and a wear ``family``: their meshes carry vertex
colours (cause-based dirt and baked ambient occlusion, ``vcolor.py``) and the unified manifest turns
their PBS_Metallic into PBS_VertexColorMetallic (``pipeline.vertex_colour_materials``).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from modeling.asakusa01 import PROJECT_ROOT, STOREY

BLENDER_PREFIX = "Asakusa01_"
TEXTURE_DIR = PROJECT_ROOT / "artifacts" / "asakusa01" / "textures"
SIGN_DIR = PROJECT_ROOT / "artifacts" / "asakusa01" / "signs"


@dataclass(frozen=True)
class MaterialSpec:
    base_color: tuple[float, float, float]
    metallic: float = 0.0
    roughness: float = 0.85
    emission: tuple[float, float, float] | None = None
    emission_strength: float = 0.0
    surface: str | None = None       # baked texture (surfaces.SURFACES key); the albedo replaces base_color
    tile: float = 0.0                # metres covered by one texture tile (surfaces.SURFACES[surface].metres)
    # "world": every face projected on its own plane, anchored on the world origin (V up vertical faces);
    # "ground": upward faces on the world ground plane. Explicit part UVs (roof slopes) win over both.
    projection: Literal["world", "ground"] = "world"
    family: str | None = None        # vertex-colour wear profile (vcolor.WEAR); None: no vertex colours
    # Stage 4b signs: ``image`` is a sign texture (``signs.SIGN_DIR / <image>.png``, explicit UVs in texture
    # space, ``tile`` 1); ``unlit`` turns the exported PBS material into an UnlitMaterial with that BlendMode
    # (bright in daylight); ``sprite`` = (columns, rows, frames, seconds per frame) steps a sprite sheet (its
    # faces map the full 0..1 UV range; the animator scales and offsets it to one frame);
    # ``scroll`` = (u, v) per second pans the texture (tickers, the lantern bands).
    image: str | None = None
    unlit: Literal["Opaque", "Cutout", "Alpha", "Additive"] | None = None
    sprite: tuple[int, int, int, float] | None = None
    scroll: tuple[float, float] | None = None
    # r11: alpha test threshold of a ``Cutout`` unlit material, and its face culling ("Double" draws both sides).
    cutoff: float = 0.5
    sidedness: Literal["Front", "Double"] = "Front"


MATERIALS: dict[str, MaterialSpec] = {
    "ground": MaterialSpec((0.24, 0.23, 0.22), roughness=0.95),
    "paving": MaterialSpec((0.40, 0.38, 0.35), roughness=0.9),
    "levee": MaterialSpec((0.46, 0.45, 0.43), roughness=0.9),
    "rail": MaterialSpec((0.22, 0.23, 0.25), metallic=0.8, roughness=0.4),
    # r11: the black polluted river: dark oil with thin iridescent bands, drifting slowly (Panner2D on the PBS).
    # Rough enough that the sky does not mirror on it from the levee (0.08 read pale blue-grey in the r11 captures).
    "water": MaterialSpec((1.0, 1.0, 1.0), roughness=0.55, surface="oil-water", tile=60.0, projection="ground",
                          scroll=(0.004, 0.0015)),
    "blockout": MaterialSpec((0.55, 0.55, 0.55)),
    "blockout_vermilion": MaterialSpec((0.60, 0.09, 0.05), roughness=0.7),
    "blockout_roof": MaterialSpec((0.15, 0.16, 0.17), roughness=0.7),
    "city": MaterialSpec((0.20, 0.22, 0.26), roughness=0.8),
    "slum": MaterialSpec((0.11, 0.10, 0.10), roughness=0.95),
    "skytree": MaterialSpec((0.80, 0.83, 0.86), metallic=0.3, roughness=0.5),
    "tokyo_tower": MaterialSpec((0.72, 0.20, 0.09), metallic=0.4, roughness=0.6),
    "crane": MaterialSpec((0.85, 0.65, 0.10), metallic=0.5, roughness=0.6),
    "led": MaterialSpec((0.02, 0.02, 0.02), emission=(0.25, 0.85, 1.0), emission_strength=3.0),
    "neon_red": MaterialSpec((0.02, 0.0, 0.0), emission=(1.0, 0.08, 0.05), emission_strength=3.0),
    "marker": MaterialSpec((1.0, 0.1, 0.6), emission=(1.0, 0.1, 0.6), emission_strength=5.0),
    # Stage 4a fittings: eave LED lines, cables, cameras, paper lanterns over Nakamise.
    "led_magenta": MaterialSpec((0.02, 0.0, 0.02), emission=(1.0, 0.1, 0.6), emission_strength=4.0),
    "led_amber": MaterialSpec((0.02, 0.01, 0.0), emission=(1.0, 0.55, 0.12), emission_strength=4.0),
    "cable": MaterialSpec((0.03, 0.03, 0.035), metallic=0.1, roughness=0.6),
    "cam_body": MaterialSpec((0.78, 0.79, 0.80), metallic=0.3, roughness=0.4),
    # The main buildings (stage 2a shapes, stage 2b textures and vertex colours).
    "wa_vermilion": MaterialSpec((1.0, 1.0, 1.0), roughness=0.6, surface="lacquer", tile=2.0, family="painted"),
    "wa_tile": MaterialSpec((1.0, 1.0, 1.0), metallic=0.2, roughness=0.55, surface="kawara", tile=2.4, family="roof"),
    "wa_wood": MaterialSpec((1.0, 1.0, 1.0), roughness=0.8, surface="wood", tile=2.0, family="wood"),
    "wa_plaster": MaterialSpec((1.0, 1.0, 1.0), roughness=0.9, surface="plaster", tile=3.0, family="plaster"),
    "wa_stone": MaterialSpec((1.0, 1.0, 1.0), roughness=0.9, surface="stone", tile=2.4, family="stone"),
    "wa_lantern": MaterialSpec((0.66, 0.05, 0.03), roughness=0.7, family="paper"),
    "wa_paper": MaterialSpec((0.85, 0.82, 0.74), roughness=0.8, family="paper"),
    "wa_black": MaterialSpec((0.025, 0.025, 0.025), roughness=0.45, family="painted"),
    "wa_bronze": MaterialSpec((0.30, 0.20, 0.08), metallic=0.85, roughness=0.45, family="metal"),
    "wa_gold": MaterialSpec((0.75, 0.55, 0.18), metallic=1.0, roughness=0.35, family="metal"),
    "wa_straw": MaterialSpec((0.52, 0.42, 0.24), roughness=0.95, family="fabric"),
    "wa_grille": MaterialSpec((0.04, 0.05, 0.045), metallic=0.5, roughness=0.6, family="metal"),
    "wa_dark": MaterialSpec((0.03, 0.025, 0.02), roughness=0.95, family="painted"),
    # Nakamise mixed-use buildings (stage 3): one texture per finish, coloured per building by a vertex-colour
    # tint (``Assembly.meta["tint"]``); glass stays clean, metal fittings wear.
    "bldg_tile": MaterialSpec((1.0, 1.0, 1.0), roughness=0.6, surface="facade-tile", tile=2 * STOREY,
                              family="concrete"),
    "bldg_concrete": MaterialSpec((1.0, 1.0, 1.0), roughness=0.9, surface="facade-concrete", tile=2 * STOREY,
                                  family="concrete"),
    "bldg_paint": MaterialSpec((1.0, 1.0, 1.0), roughness=0.85, surface="facade-paint", tile=2 * STOREY,
                               family="concrete"),
    "bldg_glass": MaterialSpec((0.025, 0.03, 0.035), metallic=0.6, roughness=0.12),
    "bldg_metal": MaterialSpec((0.42, 0.43, 0.44), metallic=0.6, roughness=0.5, family="metal"),
    "bldg_shutter": MaterialSpec((0.36, 0.37, 0.38), metallic=0.5, roughness=0.55, family="metal"),
    # Stage 4b signs (``signage.py`` places them, ``signs.py`` renders the textures).
    "sign_board": MaterialSpec((1.0, 1.0, 1.0), roughness=0.6, image="sign-boards", tile=1.0),
    "sign_board_neon": MaterialSpec((1.0, 1.0, 1.0), image="sign-boards", tile=1.0, unlit="Opaque"),
    "sign_blade": MaterialSpec((1.0, 1.0, 1.0), image="sign-blades", tile=1.0, unlit="Opaque"),
    "ad_square_1": MaterialSpec((1.0, 1.0, 1.0), image="ad-square-1", tile=1.0, unlit="Opaque", sprite=(2, 5, 10, 10.0)),
    "ad_square_2": MaterialSpec((1.0, 1.0, 1.0), image="ad-square-2", tile=1.0, unlit="Opaque", sprite=(2, 5, 10, 10.0)),
    "ad_square_3": MaterialSpec((1.0, 1.0, 1.0), image="ad-square-3", tile=1.0, unlit="Opaque", sprite=(2, 5, 10, 10.0)),
    "ad_square_4": MaterialSpec((1.0, 1.0, 1.0), image="ad-square-4", tile=1.0, unlit="Opaque", sprite=(2, 5, 10, 10.0)),
    "ad_square_5": MaterialSpec((1.0, 1.0, 1.0), image="ad-square-5", tile=1.0, unlit="Opaque", sprite=(2, 5, 10, 10.0)),
    "ad_square_6": MaterialSpec((1.0, 1.0, 1.0), image="ad-square-6", tile=1.0, unlit="Opaque", sprite=(2, 5, 10, 10.0)),
    "ad_square_7": MaterialSpec((1.0, 1.0, 1.0), image="ad-square-7", tile=1.0, unlit="Opaque", sprite=(2, 5, 10, 10.0)),
    "ad_square_8": MaterialSpec((1.0, 1.0, 1.0), image="ad-square-8", tile=1.0, unlit="Opaque", sprite=(2, 5, 10, 10.0)),
    "ad_wide_1": MaterialSpec((1.0, 1.0, 1.0), image="ad-wide-1", tile=1.0, unlit="Opaque", sprite=(2, 5, 10, 10.0)),
    "ad_wide_2": MaterialSpec((1.0, 1.0, 1.0), image="ad-wide-2", tile=1.0, unlit="Opaque", sprite=(2, 5, 10, 10.0)),
    "ad_wide_3": MaterialSpec((1.0, 1.0, 1.0), image="ad-wide-3", tile=1.0, unlit="Opaque", sprite=(2, 5, 10, 10.0)),
    "ticker": MaterialSpec((1.0, 1.0, 1.0), image="ticker", tile=1.0, unlit="Opaque", scroll=(0.04, 0.0)),
    "band_kaminarimon": MaterialSpec((1.0, 1.0, 1.0), image="band-kaminarimon", tile=1.0, unlit="Opaque",
                                     scroll=(0.03, 0.0)),
    "band_hondo": MaterialSpec((1.0, 1.0, 1.0), image="band-hondo", tile=1.0, unlit="Opaque", scroll=(0.02, 0.0)),
    "holo_text": MaterialSpec((1.0, 1.0, 1.0), image="holo", tile=1.0, unlit="Additive"),
    "holo_sponsor": MaterialSpec((1.0, 1.0, 1.0), image="holo-sponsors", tile=1.0, unlit="Opaque",
                                 sprite=(2, 5, 10, 10.0)),
    "holo_sponsor_2": MaterialSpec((1.0, 1.0, 1.0), image="holo-sponsor-2", tile=1.0, unlit="Opaque",
                                   sprite=(2, 5, 10, 10.0)),
    "holo_sponsor_3": MaterialSpec((1.0, 1.0, 1.0), image="holo-sponsor-3", tile=1.0, unlit="Opaque",
                                   sprite=(2, 5, 10, 10.0)),
    # Stage 6 far scenery (backdrop): baked window bands and no wear family, so the big boxes are not subdivided.
    "far_glass": MaterialSpec((1.0, 1.0, 1.0), metallic=0.5, roughness=0.25, surface="tower-glass", tile=8.0),
    "far_ribbon": MaterialSpec((1.0, 1.0, 1.0), roughness=0.7, surface="tower-ribbon", tile=8.0),
    "far_grid": MaterialSpec((1.0, 1.0, 1.0), roughness=0.8, surface="tower-grid", tile=8.0),
    "far_midrise": MaterialSpec((1.0, 1.0, 1.0), roughness=0.85, surface="midrise", tile=2 * STOREY),
    "far_slum": MaterialSpec((1.0, 1.0, 1.0), roughness=0.95, surface="slum-block", tile=2 * STOREY),
    "far_arcology": MaterialSpec((1.0, 1.0, 1.0), metallic=0.4, roughness=0.35, surface="arcology", tile=24.0),
    "far_plant": MaterialSpec((0.4, 0.41, 0.42), metallic=0.5, roughness=0.5),
    # Stage 6 wave 2: giant LED adverts on the far towers (``far_ads.py`` draws the sheets, ``backdrop.ADS`` places
    # them). Every creative sheet steps 2 x 5 frames of 2:1 (512 x 256 px on 1024 x 1280 px), 10 s per frame.
    "far_ad_wide_1": MaterialSpec((1.0, 1.0, 1.0), image="far-ad-wide-1", tile=1.0, unlit="Opaque",
                                  sprite=(2, 5, 10, 10.0)),
    "far_ad_wide_2": MaterialSpec((1.0, 1.0, 1.0), image="far-ad-wide-2", tile=1.0, unlit="Opaque",
                                  sprite=(2, 5, 10, 10.0)),
    "far_ad_wide_3": MaterialSpec((1.0, 1.0, 1.0), image="far-ad-wide-3", tile=1.0, unlit="Opaque",
                                  sprite=(2, 5, 10, 10.0)),
    "far_ad_tall_2": MaterialSpec((1.0, 1.0, 1.0), image="far-ad-tall-2", tile=1.0, unlit="Opaque",
                                  sprite=(2, 5, 10, 10.0)),
    "far_ad_tall_3": MaterialSpec((1.0, 1.0, 1.0), image="far-ad-tall-3", tile=1.0, unlit="Opaque",
                                  sprite=(2, 5, 10, 10.0)),
    # The site ground in front of the gates and in the precinct: granite paving on world-planar UVs.
    "wa_paving": MaterialSpec((1.0, 1.0, 1.0), roughness=0.85, surface="paving", tile=4.0, projection="ground"),
    # Fair stalls (stage 5): the blue tarp of the back walls and the blue awning stripes.
    "fair_tarp": MaterialSpec((0.02, 0.10, 0.45), roughness=0.55, family="fabric"),
    # Holo garlands over Nakamise (A4): added light on black, the pattern drifting down the streamers.
    "holo_garland": MaterialSpec((1.0, 1.0, 1.0), image="holo-garland", tile=1.0, unlit="Additive",
                                 scroll=(0.0, 0.05)),
    # River adverts (stage 6): the LED screens of the advert ship and of the advert buoys (2:1 creative frames).
    "ad_river_wide": MaterialSpec((1.0, 1.0, 1.0), image="ad-river-wide", tile=1.0, unlit="Opaque",
                                  sprite=(2, 5, 10, 10.0)),
    "ad_river_square": MaterialSpec((1.0, 1.0, 1.0), image="ad-river-square", tile=1.0, unlit="Opaque",
                                    sprite=(2, 5, 10, 10.0)),
    "ad_river_sq_2": MaterialSpec((1.0, 1.0, 1.0), image="ad-river-sq-2", tile=1.0, unlit="Opaque",
                                  sprite=(2, 5, 10, 10.0)),
    # Stage 5 (B4): the holo price tags over the Nakamise goods.
    "holo_price": MaterialSpec((1.0, 1.0, 1.0), image="holo-prices", tile=1.0, unlit="Additive"),
    # Stage 7 (D): the Rokku blocks' big LED screens (``backdrop.ROKKU_SCREENS``), in place of stage 1's bare ``led``.
    "far_ad_rokku_wide": MaterialSpec((1.0, 1.0, 1.0), image="far-ad-rokku-wide", tile=1.0, unlit="Opaque",
                                      sprite=(2, 5, 10, 10.0)),
    "far_ad_rokku_tall": MaterialSpec((1.0, 1.0, 1.0), image="far-ad-rokku-tall", tile=1.0, unlit="Opaque",
                                      sprite=(2, 5, 10, 10.0)),
    # Stage 7 (D): the incense burner's smoke drifting up (Spec 6.5) and the holo goldfish over the tub (Spec 5.2).
    "holo_smoke": MaterialSpec((1.0, 1.0, 1.0), image="incense-smoke", tile=1.0, unlit="Additive", scroll=(0.0, -0.05)),
    "holo_goldfish": MaterialSpec((1.0, 1.0, 1.0), image="holo-goldfish", tile=1.0, unlit="Additive",
                                  sprite=(4, 4, 16, 0.15)),
    # #87: the hondo's offering box: the 賽銭 plaque (gold brush letters on black lacquer) and its payment screen,
    # which alternates a Japanese and an English frame.
    "offering_plaque": MaterialSpec((1.0, 1.0, 1.0), roughness=0.4, image="offering-plaque", tile=1.0),
    "offering_screen": MaterialSpec((1.0, 1.0, 1.0), image="offering-screen", tile=1.0, unlit="Opaque",
                                    sprite=(2, 1, 2, 2.5)),
    # r11 roadway: asphalt on world-planar UVs, road paint, kerbs and bollards (r12 took the red barriers away);
    # ``glow_white`` lights the tunnel ceiling and the inside of the gate (``led`` stays the cyan of the stud and
    # bollard rings).
    "asphalt": MaterialSpec((1.0, 1.0, 1.0), roughness=0.9, surface="asphalt", tile=4.0, projection="ground"),
    # r13a: baked surfaces for the promenade, flat roofs (``far_roof`` replaces the plain-colour one: far caps and roofs), the park lawn and paths, and the pond (drifts like ``water``).
    "promenade": MaterialSpec((1.0, 1.0, 1.0), roughness=0.85, surface="promenade", tile=4.0, projection="ground"),
    "far_roof": MaterialSpec((1.0, 1.0, 1.0), roughness=0.9, surface="roof", tile=8.0, projection="ground"),
    "lawn": MaterialSpec((1.0, 1.0, 1.0), roughness=0.95, surface="lawn", tile=8.0, projection="ground"),
    "gravel": MaterialSpec((1.0, 1.0, 1.0), roughness=0.95, surface="gravel", tile=4.0, projection="ground"),
    "pond": MaterialSpec((1.0, 1.0, 1.0), roughness=0.35, surface="pond", tile=30.0, projection="ground",
                         scroll=(0.001, 0.0005)),
    "road_mark": MaterialSpec((0.85, 0.85, 0.85), roughness=0.6),
    "kerb": MaterialSpec((0.45, 0.45, 0.45), roughness=0.85),
    "bollard": MaterialSpec((0.03, 0.03, 0.03), metallic=0.5, roughness=0.5),
    "glow_white": MaterialSpec((0.02, 0.02, 0.02), emission=(1.0, 1.0, 1.0), emission_strength=3.0),
    # r11 bridge and checkpoint: armour plate, hazard stripes, the white patrol car, the army emblem and the road sign.
    "armour": MaterialSpec((0.30, 0.30, 0.30), metallic=0.6, roughness=0.5),
    "hazard_yellow": MaterialSpec((0.85, 0.62, 0.05), roughness=0.6),
    "car_white": MaterialSpec((0.75, 0.75, 0.75), metallic=0.4, roughness=0.35),
    "army_emblem": MaterialSpec((1.0, 1.0, 1.0), image="army-emblem", tile=1.0, unlit="Opaque"),
    "road_sign": MaterialSpec((1.0, 1.0, 1.0), image="kaminarimon-dori", tile=1.0, unlit="Opaque"),
    # r11 forest: wet mud, exposed roots and the alpha-cutout image cards (they keep writing depth).
    "mud": MaterialSpec((1.0, 1.0, 1.0), roughness=0.55, surface="mud", tile=4.0),
    "root": MaterialSpec((0.09, 0.07, 0.05), roughness=0.8),
    "forest_a": MaterialSpec((1.0, 1.0, 1.0), image="forest-a", tile=1.0, unlit="Cutout", cutoff=0.5),
    "forest_b": MaterialSpec((1.0, 1.0, 1.0), image="forest-b", tile=1.0, unlit="Cutout", cutoff=0.5),
    "forest_c": MaterialSpec((1.0, 1.0, 1.0), image="forest-c", tile=1.0, unlit="Cutout", cutoff=0.5),
    # r13 決めたこと 8: the bar Yarol's storefront and its roof neon (unlit and bright, so the neon reads as light).
    "yarol": MaterialSpec((1.0, 1.0, 1.0), image="yarol", tile=1.0, unlit="Cutout", cutoff=0.5),
    "yarol_neon": MaterialSpec((1.0, 1.0, 1.0), image="yarol-neon", tile=1.0, unlit="Cutout", cutoff=0.5),
    # r13 決めたこと 9: Oka Dojo's gate plaque (gold brush letters on dark wood) and the cloth with the cherry-blossom
    # crest (the banners on the image's left half, the noren on its right). Its trees are cards (``park_a``).
    "dojo_plaque": MaterialSpec((1.0, 1.0, 1.0), image="dojo-plaque", tile=1.0, unlit="Opaque"),
    "dojo_banner": MaterialSpec((1.0, 1.0, 1.0), image="dojo-banner", tile=1.0, unlit="Opaque"),
    # r13 決めたこと 10: Hanayashiki's neon signs (``hanayashiki-signs``: glowing letters on transparent, unlit Cutout like
    # ``yarol_neon``), a violet neon for its bands and rims, and the red paint of its rides.
    "hana_signs": MaterialSpec((1.0, 1.0, 1.0), image="hanayashiki-signs", tile=1.0, unlit="Cutout", cutoff=0.5),
    "neon_violet": MaterialSpec((0.02, 0.0, 0.03), emission=(0.62, 0.18, 1.0), emission_strength=4.0),
    "hana_red": MaterialSpec((0.55, 0.03, 0.04), metallic=0.3, roughness=0.45),
    # r13 決めたこと 11, 12: the image cards of ``cards.ATLASES`` (``cards.material``): the park's trees and treeline and
    # Oka Dojo's trees. Crossed cards are seen from every side, so both faces draw (Sidedness ``Double``).
    "park_a": MaterialSpec((1.0, 1.0, 1.0), image="park-a", tile=1.0, unlit="Cutout", cutoff=0.5, sidedness="Double"),
    # r13 決めたこと 13: the slum's cards (``slum-a``) stand facing the site, so only their front draws.
    "slum_a": MaterialSpec((1.0, 1.0, 1.0), image="slum-a", tile=1.0, unlit="Cutout", cutoff=0.5),
    # r13 決めたこと 14: the river's far ends, a picture of the river running on into haze (``river-a``) facing the site,
    # and the mist over its foot (``haze``, ``signs.river_haze``), blended over the seam with the water (no depth write).
    "river_vista": MaterialSpec((1.0, 1.0, 1.0), image="river-a", tile=1.0, unlit="Cutout", cutoff=0.5),
    # r13 決めたこと 15: Hanayashiki's haunted-house storefront and neon panda (``hanayashiki-deco``), facing west.
    "hana_deco": MaterialSpec((1.0, 1.0, 1.0), image="hanayashiki-deco", tile=1.0, unlit="Cutout", cutoff=0.5),
    # r13 決めたこと 16: the arcologies far to the north-west (``arcology-a``, baked toward the sky's blue-grey), facing the site.
    "arcology_a": MaterialSpec((1.0, 1.0, 1.0), image="arcology-a", tile=1.0, unlit="Cutout", cutoff=0.5),
    "river_haze": MaterialSpec((1.0, 1.0, 1.0), image="haze", tile=1.0, unlit="Alpha"),
    # Cyberpunk giant lanterns (Kaminarimon, Hozomon, Hondo): internally glowing crimson chochin body, dark armour
    # frame, cyber-gold neon rings, Hozomon scrolling LED band, high-contrast unlit kanji/circuit emblems and floating
    # additive holographic data rings.
    "cyber_lantern": MaterialSpec((0.88, 0.06, 0.04), roughness=0.35, emission=(0.98, 0.12, 0.06),
                                  emission_strength=1.6),
    "cyber_trim": MaterialSpec((0.04, 0.045, 0.06), metallic=0.85, roughness=0.25),
    "led_gold": MaterialSpec((0.03, 0.02, 0.0), emission=(1.0, 0.78, 0.18), emission_strength=3.8),
    "band_hozomon": MaterialSpec((1.0, 1.0, 1.0), image="band-hozomon", tile=1.0, unlit="Opaque",
                                 scroll=(-0.025, 0.0)),
    "cyber_emblem": MaterialSpec((1.0, 1.0, 1.0), image="cyber-lanterns", tile=1.0, unlit="Opaque"),
    "cyber_holo": MaterialSpec((1.0, 1.0, 1.0), image="cyber-lantern-holo", tile=1.0, unlit="Additive",
                               scroll=(-0.06, 0.0)),
}

# Each drone owns a separate 30-frame reel (three original sheets).
for _drone in range(1, 9):
    MATERIALS[f"ad_drone_{_drone:02d}"] = MaterialSpec(
        (1.0, 1.0, 1.0), image=f"ad-drone-{_drone:02d}", tile=1.0, unlit="Opaque", sprite=(2, 15, 30, 10.0))


def make_blender_materials() -> dict[str, Any]:
    """Create (or reuse) one Principled material per palette key; requires Blender's ``bpy``."""
    import bpy  # type: ignore[import-not-found]

    created: dict[str, Any] = {}
    for name, spec in MATERIALS.items():
        material = bpy.data.materials.get(f"{BLENDER_PREFIX}{name}") or bpy.data.materials.new(f"{BLENDER_PREFIX}{name}")
        if material.node_tree is None:
            material.use_nodes = True
        shader = material.node_tree.nodes.get("Principled BSDF")
        if shader is None:
            raise RuntimeError(f"Blender material {material.name} is missing Principled BSDF")
        shader.inputs["Base Color"].default_value = (*spec.base_color, 1.0)
        shader.inputs["Metallic"].default_value = spec.metallic
        shader.inputs["Roughness"].default_value = spec.roughness
        if spec.emission is not None:
            shader.inputs["Emission Color"].default_value = (*spec.emission, 1.0)
            shader.inputs["Emission Strength"].default_value = spec.emission_strength
        if spec.surface:
            _texture(material, shader, spec.surface)
        if spec.image:
            _image(material, shader, spec.image)
        material.use_fake_user = True
        created[name] = material
    return created


def _texture(material: Any, shader: Any, surface: str) -> None:
    """Wire the baked albedo (sRGB) into Base Color and the normal map (Non-Color) through a Normal Map node,
    the graph the resoloop exporter turns into PBS_Metallic AlbedoTexture and NormalMap."""
    import bpy  # type: ignore[import-not-found]

    nodes, links = material.node_tree.nodes, material.node_tree.links
    for kind, socket in (("albedo", "Base Color"), ("normal", None)):
        path = TEXTURE_DIR / f"{surface}-{kind}.png"
        if not path.is_file():
            raise FileNotFoundError(f"{path} is missing: run `uv run python -m modeling.asakusa01.surfaces` first")
        image = bpy.data.images.load(str(path), check_existing=True)
        image.colorspace_settings.name = "sRGB" if kind == "albedo" else "Non-Color"
        node = nodes.get(f"tex-{kind}") or nodes.new("ShaderNodeTexImage")
        node.name, node.image = f"tex-{kind}", image
        node.interpolation, node.extension, node.projection = "Linear", "REPEAT", "FLAT"
        if socket:
            links.new(node.outputs["Color"], shader.inputs[socket])
        else:
            nmap = nodes.get("normal-map") or nodes.new("ShaderNodeNormalMap")
            nmap.name, nmap.space = "normal-map", "TANGENT"
            links.new(node.outputs["Color"], nmap.inputs["Color"])
            links.new(nmap.outputs["Normal"], shader.inputs["Normal"])


def _image(material: Any, shader: Any, name: str) -> None:
    """Wire a sign texture (sRGB, no normal map) into Base Color: the exporter turns it into AlbedoTexture,
    which the manifest hands to the UnlitMaterial of ``unlit`` signs."""
    import bpy  # type: ignore[import-not-found]

    path = SIGN_DIR / f"{name}.png"
    if not path.is_file():
        raise FileNotFoundError(f"{path} is missing: run `uv run python -m modeling.asakusa01.signs` first")
    image = bpy.data.images.load(str(path), check_existing=True)
    image.colorspace_settings.name = "sRGB"
    nodes, links = material.node_tree.nodes, material.node_tree.links
    node = nodes.get("tex-image") or nodes.new("ShaderNodeTexImage")
    node.name, node.image = "tex-image", image
    node.interpolation, node.extension, node.projection = "Linear", "REPEAT", "FLAT"
    links.new(node.outputs["Color"], shader.inputs["Base Color"])
