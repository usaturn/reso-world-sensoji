# Meshy で作った物（asakusa01 段階 5、B3）

Spec 6.6 の物を Meshy（text → preview → refine、`meshy-6`、2K の PBR）で作り、手元の Blender で三角形を減らしたもの。
削減した形には新しい UV を付け、テクスチャは Meshy の元の高ポリから焼き直してある（`tools/finish.py` の冒頭に理由）。
UV は #87 で Smart UV Project から open3d の UVAtlas に替え、テクスチャの使用率（UV の三角形の面積の合計、`artifacts/asakusa01/meshy-texel/texel.py` の測り方）を 5〜47% から 43〜70% に上げた（`meta.json` の `bake.uv` の `cover`）。チャートは 18〜1,748 個で、B3 の島より大幅に少ない。
穴の多い 3 種（人形焼き・門松・ジャンクパーツ）は、削減の前に Blender の Voxel Remesh で穴を閉じた（`tools/assets.tsv` の `voxel` 列、`meta.json` の `voxel_remesh`）。編み目などの見た目は焼いたテクスチャに残る。
配置は B4（#78、`props` セクタ）、エアカーとドローンの差し替えは C2（#80、`traffic` セクタ）が行う。
作り方の記録は `artifacts/asakusa01/meshy-log.md`、計画は create-reso-world の
`docs/superpowers/plans/2026-10-11-asakusa01-b3-meshy-generation.md`。

## 物ごとのファイル

| ファイル | 中身 |
|---|---|
| `<名前>/<名前>.blend` | オブジェクト `<名前>`（1 メッシュ）だけを持つ。コレクション `Asakusa01Meshy<Title>Export`、素材 `Asakusa01_meshy_<名前>`（Principled、画像は相対パス `//textures/...`） |
| `<名前>/textures/` | `<名前>-albedo.jpg`（sRGB）、`-normal.png`（Non-Color、接空間。元の高ポリの細部を含む）、`-metallic.png`・`-roughness.png`（Non-Color、グレー）、`-emission.png`（sRGB。人形焼き・招き猫・エアカー・金魚すくい・客引きドロイド・お面の陳列の 6 種と、#94 で作り直した黒塗りの車（水色の飾りから作った発光マップ）にある。ほかの 13 種は Meshy の元の発光マップがほぼ黒（元の最大値は 0〜28 / 255。風神 18、雷神 9、売り子ドロイド 28、木刀立て 20、門松 20 など）で、焼いた発光マップの最大値が 32/255 を下回るため捨てた。有無と最大値は `meta.json` の `emission`）。大きさは 2048（Meshy の原本と同じ。#87 で小物も 1024 から上げた）。黒塗りの車だけ 4096（#94。原本が 4096 で、近景の差が出た） |
| `<名前>/meta.json` | 三角形（元と削減後）、寸法、テクスチャ、発光マップの有無と最大値（`emission`）、焼きの設定と UV（`bake`。xatlas の chart の数と使用率）、Meshy の task ID と prompt、元の GLB と wrapper の SHA-256 |
| `<名前>/preview.png` | 仕上げた物を正面（-Y から）・側面（+X から）・斜めから描いたもの（Cycles、CPU） |

## 寸法と向きの約束

- 原点は底面の中心。高さは `meta.json` の `height_m`（`tools/assets.tsv` の目安）。置き場所に合わせた拡大は B4・C2 が決める
- 正面は Blender の -Y。ResoLoop の export（`blender_io.resonite_to_blender` の逆）を通すと Resonite の -Z（南）を向く
- 三角形は細分なしで、彫像・人型 20,000 以下、乗り物 15,000 以下、小物 5,000 以下（Spec 6.6）。近くで見る大きな物は #87 で緩めた: 黒塗りの車 40,000、人力車・風神・雷神 30,000、常香炉 15,000 以下（Spec r8。物ごとの目安は `tools/assets.tsv`）

## セクタのビルドでの使い方（B4・C2 向け）

```python
import bpy
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]   # プロジェクトのディレクトリ（modeling/asakusa01/build.py から見て 2 つ上）

def append_meshy(name: str, collection):
    blend = PROJECT_ROOT / "assets" / "meshy" / name / f"{name}.blend"
    with bpy.data.libraries.load(str(blend), link=False) as (src, dst):
        dst.objects = [name]
    obj = dst.objects[0]
    collection.objects.link(obj)
    return obj
```

- append は `build.py` 側に書く（セクタのモジュールは bpy を使わない生成器）。`build.py` は書き出した後でファイルを開き直し、`len(meshes) != len(assemblies)` を検査するので、export 用コレクションの Meshy のオブジェクトは別に数える。`resource_report` は assembly を数えるので、Meshy の三角形は `meta.json` の `triangles` を足す（B3 は `build.py` を変えていない）
- 未保存のシーン（`build.py` の流れ）へ append すると、画像のパスは Blender が絶対パスに直す。保存すると保存先からの相対パスになり、export も通る（風神を 2 体置いたシーンで export と validate を確認、2026-10-11）
- 同じ種類を何か所にも置くときは `obj.copy()`（メッシュのデータは共有）で増やせるが、exporter はオブジェクトごとにメッシュの asset を書き出す（2 体で mesh JSON が 2 つ）。素材とテクスチャは 1 組にまとまる。Resonite 側でも 1 つのメッシュを使い回すには、統合マニフェストで MeshRenderer の `Mesh` を同じ StaticMesh に向ける必要がある。色違いは素材を複製して Base Color の画像に色を掛ける（Spec 6.6「同じ種類は同じメッシュを使い回す」）
- export は `--preserve-hierarchy --pack-pbr`。素材は PBS_Metallic になり、MR の 2 枚は 1 枚の MetallicMap に詰められる。`MATERIALS` に無いキーなので `pipeline.vertex_colour_materials` は変換しない
- 光らせる: `EmissiveColor` を上げても `EmissiveMap` に掛かるだけで、黒い（または無い）発光マップは光らない。風神・雷神の目や電脳木刀の刀身を光らせるには、後の段階で新しい UV に発光マスクを描くか、小さな発光パーツを足す（Plan の K-18）
- 門松は削減のために Voxel Remesh をかけたので、細い小枝が消え、葉の島が約 83 個、茎から離れて浮いている。正面のシルエットは約 9% 小さい。代案は Voxel Remesh なしの 5,198 三角形（目安を 4% 超える）で、利用者が承認した（K-17）。気になるときは B4 が差し替えを決める
- export は Culling を書かない（Meshy の元の素材は doubleSided。損失は利用者が了承済み）。どれも閉じたメッシュなので表から見る分には問題ない
- 物ごとに `resoloop blender export` と `resoloop validate` が通ることを B3 で確かめた（出力は Git 外の作業領域 `worlds/asakusa01-meshy/check/<名前>/`）

## 作り直し

元の GLB と operation.json は Git 外の作業領域 `/workspaces/reso-world/worlds/asakusa01-meshy/` にある（`content/generated/meshy/<名前>-refine/source/model.glb`）。
Meshy 側の出力は 3 日で消えるので、この作業領域を消さない。

```bash
# プロジェクトのディレクトリで。出力先に <名前>.blend があると止まる（上書きしない）
bash assets/meshy/tools/process_all.sh <名前>
```

作り直すときは、物の出力（`<名前>.blend`・`meta.json`・`preview.png`・`textures/`）を消してから流す。#87 で作り直す前の B3 の仕上げは、比べるために Git 外の作業領域 `worlds/asakusa01-meshy/b3-finish/` に写してある。

| 道具 | 役割 |
|---|---|
| `tools/assets.tsv` | 物ごとの区分・高さ・目安の三角形・テクスチャの大きさ・向き・使った operation |
| `tools/process_all.sh`・`process.sh` | `finish.py` → PNG の最適化 → `render_views.py` → export → validate |
| `tools/finish.py` | Blender: wrapper の素材の検査、1 メッシュへの結合と頂点の溶接、寸法、Decimate、新しい UV（open3d の UVAtlas）、Cycles での焼き直し（16 サンプル。最大値が 32/255 未満の発光マップは捨てる） |
| `tools/uvatlas_uv.py` | open3d の UVAtlas（`compute_uvatlas`）で UV を展開する。Blender の Python に open3d が無いので、`finish.py` がプロジェクトの uv の環境（依存グループ `meshy`）で動かす。UVAtlas は多様体でない形を拒むので、重なった両面の小片や多様体でない辺・頂点の周りの面に専用の頂点を持たせてから展開する（Voxel Remesh をかけた人形焼き・ジャンクパーツ・門松の 3 種だけが該当）。open3d はシステムの `libEGL.so.1`・`libGL.so.1`（apt の `libegl1`・`libgl1`）が要る |
| `tools/closeup.py` | Blender: 仕上げの違う版を同じ視点で並べて描く（近景の比較） |
| `tools/render_views.py` | Blender: 3 方向の描画 |
| `tools/meshy_log.py` | 作業領域の操作とクレジットの一覧 |

利用条件は `TERMS.md`。

## N◎VA スカイツリー（#93、遠景）

`skytree/` は遠景のスカイツリー（`backdrop` セクタの `backdrop-skytree`）。ほかの 20 種と違い、Meshy の Web アプリのエージェントが text-to-image → image-to-3d で作った物で（2026-10-12）、meshy-resoloop の wrapper を通していない。task ID は `meta.json` の `meshy`、原本（`model.glb` と `task.json`）は Git 外の作業領域 `worlds/asakusa01-meshy/webapp/skytree/` にある（消さない）。

- 高さ 1,268m。Meshy の物は今までの手続き的な形より太いので、水平だけ 0.716 倍に縮めて基部を約 130m にした（`finish.py --plan-scale 0.716`、`meta.json` の `plan_scale`）
- 原点は底面の中心ではなく、塔の軸（上 3% の中心）の真下（`--pivot top`）。展望台とドローンの発着台が片側に張り出し、外接箱の中心が軸からずれているため
- `meta.json` の `outline` は、高さを 50 等分した区間ごとの X・Y の範囲（原点まわりの m）。`backdrop.skytree` が V2 の検査用の幹の代わりの箱を作るのに使う
- 14,406 三角形、テクスチャ 1024（2048 と比べて望遠でもほぼ同じ）。比較は `artifacts/asakusa01/93-report.md`
- `tools/assets.tsv` には載せない（`process_all.sh` は wrapper の operation を読むため）。作り直しは次のとおり

```bash
# プロジェクトのディレクトリで。meta-extra には Web アプリの task ID などを書く（今の meta.json の meshy・issue・category）
resoloop blender run assets/meshy/tools/finish.py --arg=--input --arg=/workspaces/reso-world/worlds/asakusa01-meshy/webapp/skytree/model.glb \
  --arg=--name --arg=skytree --arg=--height --arg=1268 --arg=--target --arg=14700 --arg=--texture-size --arg=1024 \
  --arg=--plan-scale --arg=0.716 --arg=--pivot --arg=top --arg=--output-dir --arg=<新しい出力先> --arg=--meta-extra --arg=<json> --json
```

## 黒塗りの車の作り直しと代紋のバッジ（#94）

`black-car/` は #94 で作り直した。利用者が Meshy の Web アプリ（image-to-3d）で作り直した物（浮遊の脚の付いたエアカー型のセダン、1,994,618 三角形）で、meshy-resoloop の wrapper を通していない。原本 `model.glb` と代紋の画像 `kawato_gold.png` は Git 外の作業領域 `worlds/asakusa01-meshy/webapp/black-car-v3/` にある（消さない）。比較と試作の画像は `artifacts/asakusa01/emblem/`。

- `finish.py` の入力は、原本のテクスチャを `tools/source_edit.py` で書き直した `source.glb`（形と UV は原本のまま）
  - バッジの円の中: 黒の漆と、金の河渡連合の代紋（丸に四つ目菱）。法線は平らにする
  - roughness の下限: 0.25
  - 発光マップ: 水色の飾りから作る
- 代紋の位置は、原本の座標（glTF の取り込みの後の Blender の軸）で、中心 (−0.9494, −0.0080, −0.0727)、向き (−1, 0, 0)、直径 0.050。正面から光線を格子状に飛ばし、グリルのバッジのふくらみを測った
- `black-car-badge/` はバッジだけの部品（`tools/badge.py`）。車体の 1 枚のテクスチャでは、代紋は直径約 40 画素にしかならない。そこで、原本のバッジの面を切り出し、専用の 512 のテクスチャ（法線で 0.4mm の浮き彫り）を付けた
  - 座標と置き方: 車体と同じ回転・拡大・原点にそろえてあるので、`props.car_badge` が車と同じ位置・向き・大きさで、車の子として置く
  - 浮かせた量と確認: 面から 3.5mm 浮かせてある。`badge.py --body` は、バッジの面に格子状に光線を飛ばし、削った車体がどこでも面より 0.3mm 以上奥にあることを確かめる（`meta.json` の `badge.clearance_m`）。1.5mm では、車体が最大 1.6mm 手前に出て、車体側の粗い家紋が汚れのように透けた（#94 のレビュー）
- テクスチャは 4096（黒塗りの車だけ）。38,220 三角形とバッジ 597 三角形
- `tools/assets.tsv` から `black-car` の行を消した（`process_all.sh` が API の古い原本で作り直さないように）。作り直しは次のとおり（出力先に `.blend` があると止まる）

```bash
# プロジェクトのディレクトリで。WS は Git 外の作業領域
WS=/workspaces/reso-world/worlds/asakusa01-meshy/webapp/black-car-v3
uv run python assets/meshy/tools/crest.py $WS/kawato_gold.png $WS/crest-masks.png --size 1024
resoloop blender run assets/meshy/tools/crest_bake.py --arg=--input --arg=$WS/model.glb --arg=--masks --arg=$WS/crest-masks.png \
  --arg=--center --arg=-0.9494,-0.0080,-0.0727 --arg=--axis --arg=-1,0,0 --arg=--diameter --arg=0.050 --arg=--output --arg=$WS/crest-uv.png
uv run python assets/meshy/tools/source_edit.py $WS/model.glb $WS/crest-uv.png $WS/source.glb \
  --crest 212,172,82,1,0.28 --lacquer 14,14,16,0,0.2 --glow 0.55,0.45 --rough-floor 0.25
resoloop blender run assets/meshy/tools/finish.py --arg=--input --arg=$WS/source.glb --arg=--name --arg=black-car \
  --arg=--height --arg=1.5 --arg=--target --arg=39000 --arg=--texture-size --arg=4096 --arg=--yaw --arg=90 \
  --arg=--output-dir --arg=assets/meshy/black-car --arg=--meta-extra --arg=$WS/finish-extra.json
resoloop blender run assets/meshy/tools/badge.py --arg=--input --arg=$WS/source.glb --arg=--car-meta --arg=assets/meshy/black-car/meta.json \
  --arg=--masks --arg=$WS/crest-masks.png --arg=--center --arg=-0.9494,-0.0080,-0.0727 --arg=--axis --arg=-1,0,0 \
  --arg=--diameter --arg=0.050 --arg=--output-dir --arg=assets/meshy/black-car-badge --arg=--body --arg=assets/meshy/black-car/black-car.blend
```

仕上げた後は、`tools/process.sh` と同じく PNG を最適化し、`render_views.py` で `preview.png` を描き、export と validate で確かめる。
