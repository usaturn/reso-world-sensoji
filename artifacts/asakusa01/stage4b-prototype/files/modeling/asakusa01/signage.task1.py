"""Signs, screens and holograms (Spec 5.1-4, 5.2, 6.4, 6.5; stage 4b) — the pure-Python half.

The sign textures are atlases of fixed cells (``ATLASES``); ``signs.py`` renders the text into them with
Pillow, and the geometry here maps each sign's front face onto its cell with explicit UVs (U to the viewer's
right, V up). Every sign is a child of the object it hangs on (Spec 6.2), built in that object's sector:

* ``<row>-signs``: a shop-name board on the outer edge of each shop's pent roof (lit, like painted wood);
* ``<row>-screens``: an LED screen over each closed shutter (a sprite-sheet advert, unlit);
* ``<row>-ticker``: a scrolling LED strip under the eave beam;
* ``bldg-back-*-blades``: vertical blade signs between the window columns of the buildings behind the shops;
* ``bldg-back-*-billboard``: a rooftop advert screen on a frame;
* ``kaminarimon-lantern-band`` / ``hondo-lantern-band``: an e-paper band scrolling round the great lanterns;
* ``hozomon-sponsors``: sponsors' holograms in front of the Hozomon; ``plaza-guide``: a multilingual guide.

Sign choices use their own random streams (``{SEED}:signs:{owner}``), so the buildings keep theirs.
"""
from __future__ import annotations

import math
import random
from collections.abc import Sequence
from dataclasses import dataclass

from modeling.asakusa01 import SEED
from modeling.asakusa01 import geometry as g

UV = tuple[float, float, float, float]          # u0, v0, u1, v1


@dataclass(frozen=True)
class Atlas:
    """A sign texture of ``size`` pixels split into a ``grid`` of equal cells (row 0 at the top of the image)."""
    name: str
    size: tuple[int, int]
    grid: tuple[int, int]

    @property
    def cells(self) -> int:
        return self.grid[0] * self.grid[1]

    def cell_px(self, index: int) -> tuple[int, int, int, int]:
        """Pixel box (left, top, right, bottom) of a cell."""
        cols, rows = self.grid
        if not 0 <= index < self.cells:
            raise IndexError(f"{self.name} has no cell {index}")
        w, h = self.size[0] // cols, self.size[1] // rows
        c, r = index % cols, index // cols
        return (c * w, r * h, (c + 1) * w, (r + 1) * h)

    def cell_uv(self, index: int, inset: float = 0.0) -> UV:
        """UV rectangle of a cell (V up, so image row 0 is at the top), shrunk by ``inset`` of a cell."""
        cols, rows = self.grid
        left, top, right, bottom = self.cell_px(index)
        u0, u1 = left / self.size[0], right / self.size[0]
        v0, v1 = 1.0 - bottom / self.size[1], 1.0 - top / self.size[1]
        du, dv = (u1 - u0) * inset, (v1 - v0) * inset
        return (u0 + du, v0 + dv, u1 - du, v1 - dv)


ATLASES: dict[str, Atlas] = {
    "sign-boards": Atlas("sign-boards", (2048, 2048), (4, 16)),      # 512 x 128 cells, 4:1 boards
    "sign-blades": Atlas("sign-blades", (2048, 2048), (8, 2)),       # 256 x 1024 cells, 1:4 blades
    "holo": Atlas("holo", (2048, 1024), (2, 4)),                     # 1024 x 256 cells, 4:1 panels
}
SPRITES = {f"ad-square-{k}": (2048, 1024) for k in (1, 2, 3)} | {f"ad-wide-{k}": (2048, 1024) for k in (1, 2)}
STRIPS = {"ticker": (4096, 128), "band-kaminarimon": (2048, 128), "band-hondo": (2048, 128)}

# Shop names on the pent-roof boards (cell k of ``sign-boards``): souvenirs and N◎VA's cyber goods (Spec F-6, 5.2).
SHOP_NAMES: tuple[tuple[str, str], ...] = (
    ("雷おこし", "kawara"), ("人形焼", "red"), ("電脳木刀", "neon"), ("扇子・和傘", "kawara"), ("手拭い", "indigo"),
    ("義体面", "neon"), ("招き猫", "red"), ("せんべい", "kawara"), ("甘酒・団子", "indigo"), ("門松", "kawara"),
    ("SOUVENIR", "neon"), ("揚げまんじゅう", "red"), ("簪・櫛", "indigo"), ("電脳おみくじ", "neon"),
    ("きびだんご", "kawara"), ("木刀", "red"), ("ネオ人形焼", "neon"), ("和紙", "indigo"), ("CYBER KATANA", "neon"),
    ("江戸切子", "kawara"), ("欢迎光临", "red"), ("기념품", "indigo"), ("提灯", "red"), ("お面", "kawara"),
    ("光る招き猫", "neon"), ("佃煮", "indigo"), ("草履", "kawara"), ("義眼レンズ", "neon"), ("雷おこし本舗", "red"),
    ("あんみつ", "indigo"), ("PACHI-SOUVENIR", "neon"), ("刃物", "kawara"), ("浮世絵", "indigo"),
    ("人形焼本舗", "red"), ("電脳根付", "neon"), ("七味", "kawara"), ("두부과자", "indigo"), ("扇子", "red"),
    ("ホロ写真", "neon"), ("こけし", "kawara"),
)
# Vertical blade signs (cell k of ``sign-blades``): the mixed-use buildings' tenants, in four scripts.
BLADE_TEXTS: tuple[tuple[str, str], ...] = (
    ("義体クリニック", "cyan"), ("雀荘", "red"), ("居酒屋", "amber"), ("按摩", "magenta"), ("質屋", "amber"),
    ("ネットカフェ", "cyan"), ("中華料理", "red"), ("한식당", "magenta"), ("カラオケ", "magenta"),
    ("ホテル", "cyan"), ("両替", "amber"), ("占い", "magenta"), ("BAR", "red"), ("電脳診療所", "cyan"),
    ("麻雀", "amber"), ("拉面", "red"),
)
# Holo panels (cell k of ``holo``): sponsors from TNX (Spec 5.2: a cultural asset as a corporate billboard).
HOLO_TEXTS: tuple[tuple[str, str], ...] = (
    ("IWASAKI GROUP", "イワサキ・グループ"), ("YAOYOROZU", "ヤオヨロズ・グループ"),
    ("TERRAWARE", "テラウェア・コーポレーション"), ("SENSO-JI ↑", "浅草寺 / 浅草寺 / 센소지"),
    ("KAMINARIMON", "雷門 / 雷门 / 가미나리몬"), ("NAKAMISE", "仲見世 / 仲见世 / 나카미세"),
)
TICKER_TEXT = ("★ ようこそ浅草へ ★ WELCOME TO ASAKUSA ★ 欢迎来到浅草 ★ 아사쿠사에 오신 것을 환영합니다 ★ "
               "本日の降水確率 12% ★ N◎VA SKYTREE 展望台 営業中 ★ ")
BAND_TEXTS = {"band-kaminarimon": "雷門 ◆ KAMINARIMON ◆ 欢迎 ◆ 환영 ◆ ", "band-hondo": "浅草寺 ◆ SENSO-JI ◆ 南無観世音菩薩 ◆ "}
TICKER_ASPECT = STRIPS["ticker"][0] / STRIPS["ticker"][1]


def rng(owner: str) -> random.Random:
    return random.Random(f"{SEED}:signs:{owner}")


def board(name: str, centre: Sequence[float], width: float, height: float, yaw_deg: float, uv: UV, material: str,
          depth: float = 0.03) -> g.MeshData:
    """A thin board whose front faces ``yaw_deg`` (clockwise from north), its UVs on the front reading left to
    right as seen from the front. The back carries the same UVs (mirrored, seen only from behind)."""
    u0, v0, u1, v1 = uv
    # Local frame: the front faces +Z, so a viewer looks along -Z and has -X on the right.
    grid = [[(width / 2, -height / 2, 0.0), (-width / 2, -height / 2, 0.0)],
            [(width / 2, height / 2, 0.0), (-width / 2, height / 2, 0.0)]]
    uvs = [[(u0, v0), (u1, v0)], [(u0, v1), (u1, v1)]]
    local = g.thick_sheet(name, grid, (0.0, 0.0, -depth), material, uvs)
    placed = g.transformed_xyz(local, 0.0, math.radians(yaw_deg), 0.0, centre)
    return g.MeshData(placed.name, placed.vertices, placed.faces, placed.material, local.uv)


def arc_band(name: str, cx: float, cz: float, radius: float, y0: float, y1: float, a0: float, a1: float,
             u0: float, u1: float, material: str, depth: float = 0.03, segments: int = 24) -> g.MeshData:
    """A closed curved band (an arc of a ring between angles ``a0``..``a1``, radians from south towards east),
    its outer face mapped U ``u0``..``u1`` around the arc (to the right as seen from outside) and V 0..1 up."""
    outer: list[g.Vec3] = []
    inner: list[g.Vec3] = []
    uv: list[tuple[float, float]] = []
    for k in range(segments + 1):
        t = k / segments
        a = a0 + (a1 - a0) * t
        sx, sz = math.sin(a), -math.cos(a)
        for y, v in ((y0, 0.0), (y1, 1.0)):
            outer.append((cx + radius * sx, y, cz + radius * sz))
            inner.append((cx + (radius - depth) * sx, y, cz + (radius - depth) * sz))
            uv.append((u0 + (u1 - u0) * t, v))
    n = len(outer)
    verts = outer + inner
    faces: list[tuple[int, ...]] = []
    for k in range(segments):
        a, b = 2 * k, 2 * (k + 1)                      # bottom vertices of this column and the next
        faces.append((a, b, b + 1, a + 1))              # outer
        faces.append((n + a, n + a + 1, n + b + 1, n + b))     # inner
        faces.append((a, n + a, n + b, b))              # bottom
        faces.append((a + 1, b + 1, n + b + 1, n + a + 1))     # top
    last = 2 * segments
    faces.append((0, 1, n + 1, n))                      # end caps
    faces.append((last, n + last, n + last + 1, last + 1))
    m = g.mesh(name, verts, faces, material)
    return g.outward(g.MeshData(m.name, m.vertices, m.faces, m.material, tuple(uv + uv)))


def strip_uv(length: float, height: float, aspect: float) -> tuple[float, float]:
    """U range of a scrolling strip: the texture keeps its aspect, so one repeat covers ``height * aspect``."""
    return (0.0, length / (height * aspect))
