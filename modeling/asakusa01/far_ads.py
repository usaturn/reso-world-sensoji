"""Giant LED adverts on the far high-rises (Spec 4.2 全周, 5.1-1; stage 6 wave 2) — the campaign catalogue.

Each sheet is one advert campaign of a TNX megacorp, drawn from text and shapes only (Spec 6.4) in eight
frames that the sheet's material steps through (``materials.MATERIALS["far_ad_*"].sprite``). Wide sheets have
2:1 frames, tall sheets 1:2. ``far_ad_art.py`` draws them with Pillow when the signs are baked
(``uv run python -m modeling.asakusa01.signs``). This module stays free of Pillow: the backdrop sector reads
the frame sizes inside Blender, whose Python has no Pillow.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from modeling.asakusa01 import PROJECT_ROOT
from modeling.asakusa01.materials import MATERIALS

RGB = tuple[int, int, int]


@dataclass(frozen=True)
class Campaign:
    shape: Literal["wide", "tall"]
    bg: RGB                                    # the campaign's dark ground
    fg: RGB                                    # its brand colour (logo, big text)
    logo: Literal["circle", "diamond", "hexagon", "triangle", "ring", "bars"]
    texts: tuple[tuple[str, str], ...]         # (big, small) per frame; big is drawn top to bottom on tall sheets
    font: str = "dela"                         # signs.FONTS key for the big text (sc/kr runs are picked per text)


SHEET = (1024, 1280)                       # every creative sheet steps 2 x 5 frames of 512 x 256 (2:1)
FRAMES = 10
NOVA_FAR_ADS: dict[str, str] = {
    "far-ad-wide-1": "nova_sprite_01.png",
    "far-ad-tall-3": "nova_sprite_02.png",
    "far-ad-wide-2": "nova_sprite_03.png",
    "far-ad-rokku-wide": "nova_sprite_04.png",
    "far-ad-rokku-tall": "nova_sprite_05.png",
    "far-ad-wide-3": "nova_sprite_06.png",
    "far-ad-tall-2": "nova_sprite_07.png",
}
CAMPAIGNS: dict[str, Campaign] = {
    "far-ad-wide-1": Campaign("wide", (70, 6, 10), (255, 236, 236), "circle", (
        ("千早", "CHIHAYA GROUP"), ("世界の千早", "WORLD No.1"), ("次の身体へ", "NEXT BODY"),
        ("サイバーウェア", "CYBERWARE"), ("CHIHAYA", "千早グループ"), ("新作 2XXX", "FASHION"),
        ("千早", "CHIHAYA"), ("N◎VA", "TOKYO"))),
    "far-ad-wide-2": Campaign("wide", (4, 30, 18), (255, 200, 60), "hexagon", (
        ("黑龙集团", "HEILONG GROUP"), ("ヘイロン", "HEILONG"), ("金融・物流", "FINANCE"),
        ("投資は今", "INVEST NOW"), ("헤이룽", "HEILONG"), ("龍の時代", "DRAGON AGE"),
        ("HEILONG", "ヘイロン・グループ"), ("黑龙", "N◎VA")), "sc"),
    "far-ad-wide-3": Campaign("wide", (40, 0, 46), (255, 70, 210), "diamond", (
        ("CARLYLE", "カーライル"), ("CASINO", "カジノ"), ("777", "JACKPOT"), ("¥10億", "今夜の賞金"),
        ("카지노", "CASINO"), ("24H", "OPEN"), ("勝て", "WIN"), ("VIP", "グリーンエリア"))),
    "far-ad-tall-2": Campaign("tall", (0, 34, 24), (120, 255, 150), "ring", (
        ("テラウェア", "TERRAWARE"), ("義体", "CYBER"), ("新型義手", "NEW ARM"), ("強く", "STRONG"),
        ("テラウェア", "TERRAWARE"), ("北米品質", "USA"), ("買収", "WE BUY"), ("未来", "FUTURE"))),
    "far-ad-tall-3": Campaign("tall", (12, 12, 12), (255, 214, 0), "bars", (
        ("隊員募集", "RECRUIT"), ("ハウンド", "BLACKHOUND"), ("治安を守れ", "JOIN US"), ("BH", "N◎VA"),
        ("隊員募集", "RECRUIT"), ("市民の盾", "PROTECT"), ("통보", "REPORT"), ("通報", "CALL 110"))),
    # Stage 7 (D): the big screens of the Rokku entertainment blocks east of Nakamise (Spec 4.2 東の大型 LED 画面).
    "far-ad-rokku-wide": Campaign("wide", (14, 4, 40), (255, 96, 170), "ring", (
        ("浅草六区", "ASAKUSA ROKKU"), ("映画", "CINEMA"), ("演芸", "ENGEI HALL"), ("花やしき", "HANAYASHIKI"),
        ("アイドル", "IDOL LIVE"), ("ROKKU", "六区 興行街"), ("劇場", "THEATER"), ("電脳座", "CYBER-ZA"))),
    "far-ad-rokku-tall": Campaign("tall", (0, 22, 40), (90, 255, 230), "bars", (
        ("六区", "ROKKU"), ("劇場", "THEATER"), ("映画", "CINEMA"), ("寄席", "YOSE"),
        ("興行", "SHOW"), ("電脳座", "CYBER-ZA"), ("満員", "FULL HOUSE"), ("今夜", "TONIGHT"))),
}


def frame_size(name: str) -> tuple[int, int]:
    """Pixel size of one frame of a sheet, as its material steps it (``signs.sprite_grid`` draws with the same)."""
    cols, rows = next(spec.sprite[:2] for spec in MATERIALS.values() if spec.image == name and spec.sprite)
    return SHEET[0] // cols, SHEET[1] // rows


def textures() -> dict[str, Any]:
    """The sheets as Pillow images, for the signs bake (Pillow is imported only here)."""
    from PIL import Image
    nova_dir = PROJECT_ROOT / "assets" / "nova_creative"
    return {name: Image.open(nova_dir / NOVA_FAR_ADS[name]).convert("RGB") for name in CAMPAIGNS}
