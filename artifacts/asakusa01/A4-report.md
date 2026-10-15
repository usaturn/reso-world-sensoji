# asakusa01 A4（段階 4b 仲見世の上のホロの吊り飾り）の報告

子 Issue: https://github.com/usaturn/create-reso-world/issues/74（親 #69）
Plan: `docs/superpowers/plans/2026-10-11-asakusa01-a4-holo-garlands.md`（create-reso-world の文書ブランチ `docs/asakusa01-A4`。push・PR は未実施）

## 作った物

仲見世の通りの上、提灯の列の間に、ホロの吹き流しの吊り飾りを 8 本吊った（`overhead` セクタの `holo-garland-01`〜`-08`）。

- 各店の棟の長さの 0.335 と 0.665（提灯の列 0.17・0.5・0.83 の中間）に 1 本ずつ。線は提灯の列と同じ高さ（軒桁の中ほど、地面から 5.25 m）で、両端を軒桁に 5 cm 差し込む。たるみ 0.25 m
- 1 本の線に吹き流しを 3 つ。真ん中は玉の半径 0.3 m・帯 12 本で裾は地面から 2.8 m 以上、両脇（X ±1.7）は半径 0.24 m・帯 10 本で 2.95 m 以上。帯の長さは 0.85〜1.0 倍にばらし、裾をそろえない
- 吹き流しは、白い投影機（`cam_body`）と光るレンズ（`led`）の下に浮かぶホロの玉と、裾が広がる帯の輪。ホロは新しい素材 `holo_garland`（UnlitMaterial の Additive、ZWrite Off）
- 模様は新しいテクスチャ `holo-garland`（512 × 2048、4 列）に Pillow で焼く: 桜（桃色）・◎（水色、N◎VA の輪）・菱（琥珀色）・青海波（紫）。黒は加算で透明。縦に継ぎ目なく繰り返し、Panner2D で 0.05 V/秒（帯の上で約 0.1 m/秒）下へ流れる。真ん中の吹き流しは吊り飾りごとに色を順に変え、両脇は 2 つ先の色
- 文字は入れない（帯の輪の向こう側は鏡に映った向きで見えるため）。Spinner は使わない（線ごと回るため。動きは流れる模様で出す）。照明は足さない（11/12 灯のまま）

## 結果

- ブランチ `si/A4`（worktree `worlds/asakusa01-A4`、基点 `main` の `5e5fbfe`）。実機には触っていない
- pytest 151 件成功（148 + 3）、`uvx ruff check --select F,E9 --line-length 120 modeling tests` 成功
- `overhead` の Blender ビルドと export が成功（ほかのセクタは変えていないので、`main` の checkout から波 1 の `.blend` と書き出し物を写した）

| セクタ | オブジェクト | 三角形（細分の後） |
|---|---|---|
| overhead（A4 の後） | 44 | 48,112 |
| overhead（波 1） | 36 | 36,816 |
| うち吊り飾り 8 本 | 8 | 11,296 |

- 吊り飾りは汚れの系統の素材を使わないので、細分・頂点色・AO の対象外（`coloured` は 36 のまま）
- export の警告は「16 を超えるサブメッシュ」の 1 件だけで、波 1 の `overhead` と同じ
- 統合マニフェスト: `resoloop validate` 成功（issues 0）。波 1 の統合マニフェストの写し（`main` の `artifacts/asakusa01/wave1-content/asakusa01.json`）と比べ、違うのは `sector-overhead` だけ: スロット 8 個（`object_holo-garland-0N_<hash>`）と素材の provider 2 個（`holo_garland` の素材とテクスチャ）、アセット 9 個（メッシュ 8・テクスチャ 1）の追加。既存のスロット・アセットは変わらず、並びも同じ
- 素材の変換: `ul_mat_material_Asakusa01_holo_garland_<hash>` が UnlitMaterial（`BlendMode` Additive、`Sidedness` Front、`ZWrite` Off、`TextureOffset` は宣言しない）、`…-panner` が Panner2D（`_target` は `TextureOffset`、`_speed` [0.0, 0.05]、`_repeat` [1.0, 1.0]）。統合マニフェスト全体で UnlitMaterial 1・Panner2D 1（A4 単独の数。A2・A3 の看板と合わせると増える）
- 構図の自己確認（Cycles の CPU、ホロは発光と透過で近似。実機の確認の代わりではない）: `artifacts/asakusa01/preview/a4-v3.png`（V3）・`a4-under.png`（吊り飾りの下から見上げ）。提灯の列の間に 4 色の吹き流しが並ぶ

## コミット

| コミット | 内容 |
|---|---|
| `7fbacb0` | 共有の `materials.py`: 素材 `holo_garland` を `MATERIALS` の末尾に追加 |
| `a5ac1ab` | `signage.GARLAND`（ファイルの末尾）、`signs.py` の模様と `garland_column`・`holo_garland`、`textures()` の末尾の 1 項目、テスト（継ぎ目） |
| `3c3fd1d` | `overhead.py` の吊り飾り（`streamer`・`holo_ball`・`fukinagashi`・`holo_garland`・`holo_garlands`）、テスト 2 件 |
| `b06b600` | 最終レビューの修正: テストから吊り飾りの本数（固定値）を外す。`textures()` の吊り飾りの行を、他のブランチが変える箇所から離す |

この報告と時間の記録は、このあとのコミットで加える。

## 共有のファイルの変更

- `materials.py`: `MATERIALS` の末尾（`fair_tarp` の後）に `holo_garland` を 1 項目（単独のコミット `7fbacb0`）
- `signage.py`: ファイルの末尾に定数 `GARLAND` を追加。`ATLASES`・`SHOP_NAMES`・`BLADE_TEXTS`・`HOLO_TEXTS` などのカタログは変えていない
- `signs.py`: import に `GARLAND` を追加、`textures()` の末尾に 1 項目、`write_signs` の前に新しい節。既存の看板・広告の描き方とカタログ（`SQUARE_ADS`・`WIDE_ADS`）は変えていない
- `sectors.py`・`pipeline.py`・`layout.py`・`build.py` は変えていない

## マージのぶつかり（2026-10-11 17:15 JST の時点の各ブランチと `git merge-tree` で確認）

- `si/A2`・`si/C1`: ぶつからない（C1 は `textures()` の `return` の行を変えるので、A4 の行を `SQUARE_ADS` のループの後へ移した。`b06b600`）
- `si/A3`: `signs.py` の `from modeling.asakusa01.signage import (...)` の行だけ（A4 は `GARLAND`、A3 は `SPONSORS` を足した）。1 つの import に両方の名前を入れて解く（2 行とも残すと、同じ名前の重複で ruff の F811 になる）
- `si/C3`: `materials.py` の `MATERIALS` の末尾だけ（A4 の `holo_garland` と C3 の川の広告の素材 2 つ）。すべて残せばよい
- 最終レビュー役が `main` + A2 + A3（`5240bde`）+ C1 + C3 + A4 を合成した写しで全テスト 168 件が通ることを確かめた（A3 の `test_floating_holograms_touch_nothing` と既存の `test_cables_and_lanterns_miss_the_buildings_parts` が吊り飾りも対象にして通る）。マージの後は `uv run python -m modeling.asakusa01.signs` を流し直してからビルドする

## 統合と実機で確かめてほしいこと

撮影の視点: **V3**（仲見世の中央から北）と、仲見世の中から吊り飾りを見上げる視点（例: 位置 (1.2, 1.6, 56)、注視点 (0, 4.4, 63)）。V4 にも奥の吊り飾りが写る。

1. **昼の明るさ**: 加算のホロが昼の空を背にして見えるか（Spec 5.1 の「半透明のホロは補助」）。暗すぎれば `signs.py` の帯の地の濃さ（`colour * 0.2`）と走査線（`* 0.3`）を上げる。明るすぎて白っぽければ下げる
2. **流れる向きと速さ**: 模様が下へ流れるか（Panner2D の `_speed` [0, 0.05]。書き出した UV の V の向きは実機で初めて確かめられる。上へ流れたら `materials.py` の `scroll` を (0.0, -0.05) にする）。速さは帯の上で約 0.1 m/秒の見込み
3. **継ぎ目**: 流れる模様に横の線や模様の欠けが出ないこと（テクスチャは縦に継ぎ目なく繰り返す。テストで確認済み）
4. **重なり**: 加算・ZWrite Off なので、吹き流しの向こうの提灯や建物が隠れないこと。玉と帯の重なりが明るくなるのは意図どおり
5. **再 apply**: 波 2 の看板と一緒に、2 回目の apply が書き込み 0 件で収束すること（`TextureOffset` は素材に宣言せず、回転も管理しない）
6. **A2 の看板と並べたとき**: 庇の外端の店名の看板（|X| 約 2.66 m）と軒桁の下の電光掲示板（上端 約 5.16 m、|X| 3.47 m〜）とは離れている（線以外の部品は |X| 1.98 m まで、線の端は |X| 3.45 m）。マージ後の pytest（`test_cables_and_lanterns_miss_the_buildings_parts`）が吊り飾りと看板の交差を確かめる
7. **A3 の入口のホロとの上下の並び（V2）**: A3 の知らせ（#74 のコメント）の箱（X ±2.4、高さ 5.9〜7.1 m、Z 19.8）は避けている。ただし `holo-garland-01`（Z 19.86）の線は、その真下 0.5〜0.9 m を通る。V2 で看板が線から吊られているように見えたり、詰まって見えたりするなら、A3 のホロの Z をずらすか、`overhead.py` で 1 本目の吊り飾りを外す
8. **玉の模様の速さ**: 玉は直径（0.48〜0.6 m）に列の幅を当てているので、同じ 0.05 V/秒でも模様は約 0.4〜0.5 m/秒で流れる（帯の約 5 倍）。速すぎて見えるなら、玉にだけ別の素材（`scroll` を小さくした新しいキー）を使う

## レビュー

- Task 1・2 のレビュー（sonnet）: どちらも Spec どおり・承認。軽微な指摘 4 件（`garland_column` の 8 px の前提、線の作りが提灯の列と重複、列の割り当てのテストが無い、`_hits` の絞り込み）は、最終レビューの選別でどれもマージ前に直す必要なしとした
- 最終レビュー（opus）: 「マージ可」。致命的・重要な指摘なし。軽微 4 件のうち、テストの採用基準に反する 1 件（テストに吊り飾りの本数を固定値で写していた）と、C1 とのマージで吊り飾りのテクスチャが書かれなくなる罠（`textures()` の `return` の直前の行）を `b06b600` で直した。再レビュー（sonnet）で 2 件とも対応済み。残りの 2 件（A3 の入口のホロとの上下の並び、玉の模様の速さ）は、上の「統合と実機で確かめてほしいこと」の 7・8 にした

## Plan から変えたこと

- 最終レビューの修正（`b06b600`）: `tests/test_garlands.py` の `assert len(garlands) == 8 and others` を `assert garlands and others` に、`signs.textures()` の `out[GARLAND.name] = holo_garland()` を `SQUARE_ADS` のループの後へ移した。形・テクスチャの画素・統合マニフェストは変わらない

## 所要時間

着手 16:33、完了報告 17:20 ごろ（約 47 分）。内訳は `timing-A4.md`。
