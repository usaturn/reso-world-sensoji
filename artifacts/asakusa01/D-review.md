# asakusa01 D（段階 7 仕上げ、#82）コードレビュー

- 対象: `git diff main..si/D`（main `28b57ed`、si/D `864fa2f`、10 コミット・19 ファイル）
- 基準: Plan `docs/superpowers/plans/2026-10-11-asakusa01-d-stage7-finish.md`（決めたこと 1〜12・Review Focus 1〜5）、Spec r6、`AGENTS.md`（テストの採用基準）
- レビュー担当: 実装担当とは別のサブエージェント（読み取りと計算だけ。コードの変更・コミット・実機・Blender のビルドはしていない）
- 所要時間: 約 25 分（21:40〜22:05 JST。テストの実行と main との比較 10 分、Review Focus の計算 10 分、記述 5 分）

## 判定

**Ready**（Critical 0・Important 0・Minor 7）

致命的な欠陥は無い。Minor はどれも見た目の確認事項か統合役への申し送りで、マージを止める理由にはならない。

---

## 指摘

### M-1（Minor）2 列目の提灯と 2 本目の吊り飾りが、ずらした先で看板に近づいた

- 場所: `modeling/asakusa01/overhead.py:45`（`ROW_SHIFT`）、`:59`、`:137`
- 問題: 列ごと 0.5m ずらしたため、外側の端の物が隣の店の看板のすぐそばに来た（main では 0.25m 以内に何も無かった）
  - `lanterns-02` の `lantern-0`（x = -2.5）は、`nakamise-w1-signs` の `board-2` の真上に来る。外接箱で見ると、x は 3cm、z は 0.38m 重なり、提灯の下端（foot）は店名の板の上端の 4.5cm 上にある。提灯が店名の板に載っているように見えるおそれがある
  - `holo-garland-02` の東の吹き流し（x = 2.2）は、玉 `ball-2` が `nakamise-e1-signs` の `board-3` の 6cm 上・22cm 手前に、吹き流しが `nakamise-e1-leds` の `led-0` の 21cm 手前に来る。吹き流しは 2.95m まで垂れるので、通りの中央から見ると店名の板の一部の前にかかる（Additive なので文字は透けて見える）
  - 既存の離隔のテストは 1cm の遊びしか求めないので通る
- 直し方: 統合役の撮影（V2 と、w1 の 2 軒目・e1 の 3 軒目の前）で確かめる。気になるなら、幹の前にあった物（提灯は `lantern-3`、吊り飾りは東の 1 本）だけをずらすか、ずらし幅を小さくする（幹の外側の余裕は今 0.87° ある）

### M-2（Minor）V2 で幹の前を横切る細いケーブルが 1 束増えた

- 場所: `modeling/asakusa01/overhead.py:213`（Task 5）
- 問題: V2 の視線を辺に沿って 2cm おきに調べると、幹の前を横切る細い物は main では `cables-street-02` と 3 列の針金・吊り具だったが、si/D では `cables-street-04`（東端が 12.4m に上がった束）の 3 本が加わる。Plan の決めたこと 1 は細いケーブルを許しているので、仕様どおりではある
- 直し方: 統合役の V2 の撮影で 1〜2px の線が気にならないか確かめる。直すなら、`cables-street-04` の組の乱数で高い方を西側にする、または V2 の幹の方位に入る束だけ高さを揃える

### M-3（Minor）`wa_paper` の素材の提供元が overhead から nakamise へ移る

- 場所: `modeling/asakusa01/nakamise.py:132`（連子窓の紙）、`modeling/asakusa01/merge.py`（最初に使うセクタに提供元を置く）
- 問題: SECTORS の順で最初に `wa_paper` を使うセクタが `overhead` → `nakamise` に変わる（ほかに変わるのは新しい 4 素材だけ）。統合マニフェストでは `wa_paper` の提供元のスロットが `sector-overhead` から `sector-nakamise` へ付け替わり、実機の `diff --brief` に同じ鍵の `relocate` が出る。Spec 11 章（波 2 の `far_plant`・`crane`・`led`）と同じ動きで、作り直し・削除は起きない。Plan の決めたこと 11 は StaticMesh の持ち主だけを挙げていて、この付け替えに触れていない
- 直し方: コードの変更は不要。`D-report.md` の統合役への申し送りに「`wa_paper` の提供元の relocate は想定どおり」と書く

### M-4（Minor）main で再ビルドする前に看板とテクスチャの焼き直しが要る

- 場所: `modeling/asakusa01/materials.py`（`make_blender_materials` は全素材の画像を読む）、`modeling/asakusa01/surfaces.py:273`
- 問題: `far-ad-rokku-wide`・`far-ad-rokku-tall`・`incense-smoke`・`holo-goldfish` の画像が無いと、どのセクタのビルドも `FileNotFoundError` で止まる。`facade-paint` は焼き直さなくてもエラーにならず、剥がれの多い古いテクスチャのままビルドされてしまう（気づきにくい）
- 直し方: `D-report.md` の申し送りに書く。main に取り込んだあと、どのセクタでも再ビルドする前に `uv run python -m modeling.asakusa01.signs` と `uv run python -m modeling.asakusa01.surfaces` を実行する。5 セクタの bundle（`content/` は git の追跡対象外）を worktree から持ってくる手順も書く

### M-5（Minor）連子窓の紙と枠が同じ面を共有している（z-fighting の細い帯）

- 場所: `modeling/asakusa01/nakamise.py:132-136`
- 問題: 紙の箱（壁から 0〜3cm、y0〜y1、z0〜z1）と枠の箱（0〜6cm）が、上面（y1）・下面（y0）・両側面（z0・z1）で同じ平面・同じ向きの面を持つ。1 つのメッシュの中で重なる 3cm 幅の帯が、`wa_paper` と `wa_grille` の間でちらつく。下面は庇の陰、上面は上向きなので見えにくく、通りに沿って斜めに見たときの側面が残る
- 直し方: 紙を枠の内側だけにする（`box("paper", 0.0, 0.03, y0 + 0.06, y1 - 0.06, z0 + 0.06, z1 - 0.06, ...)`）。外形も三角形の数も変わらない

### M-6（Minor）煙のリボンの台形のマスで、流れる模様が対角線で折れる

- 場所: `modeling/asakusa01/props.py:72`（`SMOKE_WIDTHS`）、`:274-282`
- 問題: リボンは高さ 3 段・幅 0.5 → 1.1 → 0.35m で、U はどの段も 0〜1。上のマス（屋根の上、1.8m で幅 1.1 → 0.35m）は 3:1 の台形で、書き出しで三角形 2 枚に割ると UV が三角形ごとの一次補間になり、模様が対角線で折れ曲がる。Panner2D で上へ流すと、煙の筋が対角線のところでずれて流れて見える。煙はぼかした模様なので目立たない可能性もある
- 直し方: Cycles の描画か実機の撮影で確かめる。気になるなら段を増やして（例: 6〜8 段で幅を補間）1 マスあたりの台形の差を小さくする

### M-7（Minor）テストに配置の数をそのまま書いている

- 場所: `tests/test_fittings.py:202`（`assert len(bundles) == 8`）、`tests/test_nakamise.py:87`（`assert faces > 40`）
- 問題: どちらも配置（`layout.py`）が変わると、守りたい挙動（束が全部同じ高さ・直角ではない、最上階の窓の上に無地の帯が無い）が保たれていても落ちる。AGENTS.md の作らない型 3（運用で変わる値をテストに写す）に近い。束の数の網羅は既存の `test_every_pair_of_back_buildings_is_strung_together` が別に見ている
- 直し方: `assert bundles`（空でない）や、`len(bundles) >= 4` のように空振りを防ぐだけの下限にする。急ぎではない

---

## 情報（直さなくてよい）

- `overhead.py:213` の `or be` は、両端の棟の帯の数が 2 段以上違うと 1 階分を超える差を許す。今の配置では差は全部 0 か 3.2m なので問題は出ない
- `street_cables` の乱数は 1 束あたり 1 回多く引くので、同じ組の弛みとケーブルの広がりも変わる。組ごとのシード（`street-<id>`）なので、ほかの物には影響しない（Task 5 で作り直す束なので意図どおり）
- `test_pagoda_antenna_keeps_clear_of_the_finial` の `reach` は相輪の頂点だけを見る（頂点の無い高さでは 0 になる）。辺を 2cm おきに取り直しても余裕は同じ（皿 0.617m、ロッド 0.121m、灯 0.30m）
- `precinct.py:3-4` の docstring の改行が不自然（「The\npagoda's five」）
- `test_each_shops_goods_follow_its_name_board`・`HANGING_PREFIX` の接頭辞ごとの確認・値札のテストの床の引き方は、変更前のコードでも通る。前の 2 つは再発防止（看板を読み戻す、改名で黙って外れるのを防ぐ）、最後はテスト自体の修正なので問題ない

---

## 確かめたこと（問題なし）

### テストと静的検査

- `uv run pytest -q`（si/D）: **195 passed**（106.5 秒）
- `uvx ruff check --select F,E9 --line-length 120 modeling tests`: All checks passed
- 新しいテストが変更前のコードで落ちるか: main のコードに si/D のテストを載せて実行した（scratchpad に書き出した木。import できるよう `nakamise.touching` と `backdrop.ROKKU_SCREENS` の定義だけを足した）。11 件が期待どおりの理由で落ちる
  - V2: `holo-garland-02` の `ball-2`・`lens-2`・`pod-2`・`streamer-2-*`、`lanterns-02` の `lantern-3-*`
  - 六区: `rokku-1-led` が床面から外れる（far fittings）、壁に掛かっていない（`hosts == []`）
  - 最上階: `('bldg-back-w1', 'in', 4.1)`、色味: `back-w1` と `outer-w03` が同じ `bldg_concrete (1.04, 1.02, 0.97)`
  - 門: `('nakamise-w1', 'bargeboard-e', 'kaminarimon', 'pillar-2-10', 0.06)`
  - ケーブル: `assert 0 >= 2`、アンテナ: `{'dish', 'rod'} != {'beacon', 'dish', 'rod'}`
  - 煙と金魚: 物が無い、`signs.incense_smoke` が無い
- テストの採用基準: 文言の照合・設定値の写し・削除だけの確認は無い。どれもコードを実行して位置・離隔・色味・テクスチャを確かめている（数の書き方だけ M-7）

### 組み立てと共有のファイル

- セクタごとの組み立てのダイジェスト（名前・種類・meta・部品の頂点・面・UV）を main と比べると、変わるのは `backdrop`・`precinct`・`nakamise`・`overhead`・`props` だけ。`traffic` は同じ（`meshy_bounds` を `props.model` 経由にしても値は同じ）
- 共有のファイル: `materials.py` の変更は 2 コミット（`57b996c`・`2b3b0fb`）に分かれ、どちらも `MATERIALS` の末尾に新しいキーを足すだけ。既存のキー・型は変えていない。`far_ads.CAMPAIGNS` も末尾に追加。`signage.py` は関数 `shop_cell` を足しただけで、`SHOP_NAMES`・`ATLASES` などのカタログは変えていない。`pipeline.py`・`layout.py`・`build.py`・`sectors.py` は変更なし
- 素材を最初に使うセクタ（提供元の置き場所）の変化は、新しい 4 素材と `wa_paper`（M-3）だけ。`led` は `riverside` が先に使うので、六区で使わなくなっても提供元は動かない。`neon_red`（灯）も `riverside` のまま
- 三角形（細分の後、Meshy は自身の数）: 669,600 → 683,908（+14,308。nakamise +14,004、precinct +208、props +72、overhead +24）。Spec 6.7 の 60〜80 万に収まる。backdrop は 19,004 で変わらない（5 万以下）

### Review Focus

1. **V2 の幹の前**: 宝蔵門の線（`_outline`）は、幹の方位では `ridge`・`hip-*`・`verge-*`・`ridge-end-e` だけで決まり、屋根の線になっている。頂点だけでなく辺を 2cm おきに調べ直しても、太い物は幹の前に無い（最も近いのは `lanterns-02` の `lantern-4-paper` で、幹の輪郭の外 0.87°）。除外は名前が `wire`・`cable-`・`hanger-`・`-hanger` の部品だけで、太さは 1.4〜4.8cm。広すぎない
2. **最上階の窓**: 窓が増えたのは 13 棟。最上階の窓・枠・室外機の外接箱は、どの量塊（`masses`）にも 3cm 以内で接しない。ほかの部品との接触は、ケーブルの束の外接箱どうしの重なりだけ（`test_cables_and_lanterns_miss_the_buildings_parts` が中心線で確かめていて通る）。`windows(floors, ...)` は下の階と同じ `spans(yb - 0.65)` を使うので、外周の棟の内側の面では `_open` の空きの判定が最上階にも効く。乱数は別のシード `<id>:top-<face>` で、店の正面・縦樋・屋上の流れは変わらない
3. **色味の付け替え**: 付け替わるのは `outer-w03`・`outer-e02`・`outer-e04` の 3 棟だけ。どれも先に作った接する同じ外装の棟の色味と自分の抽選が同じだった直接の衝突で、連鎖して替わった棟は無い。同じ外装で接する棟は最大 3 棟（`bldg_concrete` は 3 色）で、今の配置では選び直しが重ならない
4. **煙・金魚の素材**: `unlit_materials` に通すと、`holo_smoke` は UnlitMaterial（Additive・ZWrite Off・Sidedness Front）と Panner2D（`_speed` [0, -0.05]）、`holo_goldfish` は UnlitMaterial と AtlasInfo（4 × 4、16 コマ）・UVAtlasAnimator・TimeIntDriver（Scale 6.67）になる。六区の 2 素材は Opaque と AtlasInfo（2 × 4／4 × 2、8 コマ）。煙の V は上向きで、吹き流し（`holo_garland`、+0.05 で下へ流れる）と符号が逆なので上へ流れる
5. **連子窓と看板・頭上の物**: 連子窓の部品は元の箱（壁から 6cm、同じ y・z の範囲）に収まる。看板の離隔のテスト（`test_nakamise_signs_keep_out_of_everything_around_them`）と頭上の物のテスト（`test_cables_and_lanterns_miss_the_buildings_parts`）は、nakamise の全部品を見るので新しい部品も対象になり、どちらも通る。`shop_row` の乱数は使わないので、`bays`・照明（`lights.py`）・看板の区画は変わらない

### 煙と金魚の親子付け

- `props_assemblies` の末尾に 2 物（`props-jokoro-smoke` 60 三角形、`props-fair-goldfish-goldfish-tub-holo` 12 三角形）を足すだけで、既存の物の並びと Meshy の物の名前・数は変わらない
- `build.py` は同じセクタの `objects` から持ち主を引き、`matrix_parent_inverse` で位置を保つ。持ち主は Meshy の物（`place_meshy` で位置・向き・一様な拡大 1.1975／1.1）。resoloop の書き出し（`--preserve-hierarchy`）は子の局所変換を `parent.matrix_world.inverted() @ obj.matrix_world` で作るので、拡大と回転を持つ親の下でも世界での位置は保たれる。拡大は一様なので、せん断の検査（`hierarchy transform has shear`）にも当たらない
- 煙と金魚の素材には `family` が無いので、頂点色・AO・細分の対象にならない。`share_meshes` は入れ子のスロットも辿るが、2 物とも形が他と違うので共有されない
- 位置: 煙は常香炉の軸上で、高さ 1.88〜5.17m（常香炉は 0.10〜2.97m）。金魚の板は水槽の外形の 0.8（0.918 × 1.11m、向き 90° に合わせて回っている）、高さ 0.769〜0.773m（水槽は 0.12〜0.889m）。ほかのセクタの物と 0.15m 以内に近づかない
- テクスチャ: 金魚は 16 コマとも明るい画素が約 5% あり、コマの縁は真っ黒（隣のコマへのにじみ無し）。煙は縦に継ぎ目なくつながる。六区の 2 枚の文字も正しく出る

### その他

- 通りを渡るケーブル: 8 束のうち 5 束が斜め（z の差 3.2〜6.0m）、5 束が 1 階分の高さ違い（3.2m）。束どうしは交差せず、最も近い組でも 3.21m 離れる。ほかのセクタの部品の外接箱から 2cm 以内に入る点は無い
- 五重塔のアンテナ: 腕が心柱に接する（首輪で留める作り）ほかは、どのセクタの部品の箱にも入らない。皿とロッドの間も 0.35m 以上空く
- 六区の画面: 4 棟とも敷地向き（`b["led"] == facing(b)`）の壁に AD_PROUD で掛かり、縦横比と U の向きが巨大広告と同じ検査を通る。ADS には入れていない（決めたこと 2 のとおり）
- 破風: `VERGE = 0.2` で、店の棟の全部品と雷門・宝蔵門の全部品の外接箱が 10cm 以上離れる
