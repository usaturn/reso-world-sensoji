"""Eight disjoint drone advert reels, three unmodified creative sheets per reel."""
from pathlib import Path

from PIL import Image

from modeling.asakusa01 import PROJECT_ROOT

SOURCE_DIR = PROJECT_ROOT / "assets" / "nova_creative"


def textures(source_dir: Path = SOURCE_DIR) -> dict[str, Image.Image]:
    """Stack consecutive triples bottom-first: native sprite V starts at the bottom.

    Keep source pixels and each sheet's orientation intact; only the sheet order on
    the larger canvas changes. Small source sheets work too for offline checks.
    """
    out = {}
    for drone in range(8):
        sheets = []
        for index in range(drone * 3 + 1, drone * 3 + 4):
            with Image.open(source_dir / f"nova_sprite_{index:02d}.png") as source:
                sheets.append(source.convert("RGB"))
        width, height = sheets[0].size
        atlas = Image.new("RGB", (width, height * 3))
        for k, sheet in enumerate(sheets):
            if sheet.size != (width, height):
                raise ValueError("Drone creative sheets must have matching dimensions")
            atlas.paste(sheet, (0, (2 - k) * height))
        out[f"ad-drone-{drone + 1:02d}"] = atlas
    return out
