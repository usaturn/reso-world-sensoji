# asakusa01 C1 段階 6 遠景の作り込み（波 1）の報告

- 日付: 2026-10-11
- Issue: https://github.com/usaturn/create-reso-world/issues/79 （親 #69）
- Spec: `docs/superpowers/specs/2026-10-10-asakusa01-nova-asakusa-design.md`（r3。4.2・4.3・5.1-1・6.7・8.1・8.2）
- Plan: `docs/superpowers/plans/2026-10-11-asakusa01-c1-far-scenery.md`（文書ブランチ `docs/asakusa01-C1`。push していない）
- コード: ワールドのローカル Git のブランチ `si/C1`（worktree `worlds/asakusa01-C1`）
- 範囲: 波 1（遠景の箱の重なりの解消、高層の外装）。巨大 LED 広告（波 2）は A1（#71）のマージ後に別の Plan で作る
- 実機: 触っていない（統合役が反映する）

## 作ったもの

- 重なりの解消（`layout.py` の遠景の節）: 遠景の群を `named` → `bridges` → `corridor-far` → `ring-a` → `ring-b` → `northbank` → `slum` の順に置き、後の箱を先の箱の面まで削る（元の長さの半分未満か 8m 未満になるなら外す）。公園の木々の円（+6m）の上の箱も外す。乱数は引き直さない。`validate_layout` が遠景の箱の重なりと公園の上の箱を見つける。箱 786 → 720（ring-a 67 → 59、northbank 185 → 170、slum 430 → 387）
- V2 のスカイツリーの楔: V7 の抜けの仕組みを `view_limit` に一般化し、V2 から幹の基部の幅 + 0.5° の楔の中の箱を、宝蔵門の棟（質量箱の中央の上端、V2 から 16.92°）- 0.5° の下に抑える。`ring-a-001` が 160.2m → 152.7m、`ring-a-003` が 178.6m → 156.3m。楔と抜けの中の箱 39 個に、屋上の設備が足せる高さ `headroom` を記録した（最終レビューの C-1 で、最初の基準（質量箱の手前の上端、17.72°）では ring-a-001 の頂部が実際の棟より上に出て幹の西端にかかっていたので直した）
- 外装（`backdrop.py`）: 窓の帯の焼いたテクスチャ 6 種（`surfaces.py`）と素材 `far_*` 8 種。高層は外装 3 種・セットバック・笠木・機械室・アンテナと航空障害灯・冷却塔。川の南の高層（ring-a 31・ring-b 45）はスラムの外装で、うち 45 本（ring-a 14・ring-b 31）は頂部が崩れている。スラムの川に近い列にネオン 34 枚（赤とシアン）。中層に水槽 62 個。中央区はアーコロジーの外装と尖塔
- 部品の数: 本体 720、セットバックの下段 38、笠木 109、機械室 107、アンテナ 60（航空障害灯 60）、冷却塔 27、水槽 62、崩れた頂部 116、ネオン 34

## テスト・検証

- pytest 107 件成功（段階 4a の 90 件 + テクスチャ 12 + layout 2 + backdrop 3）、ruff（F・E9）成功。Task ごとのコミットの時点でも成功（102・104・107 件）
- 新しいテスト: 遠景の重なりと公園の上の箱の検出、`_settle` の削り方と外し方（`tests/test_layout.py`）、屋上の設備が自分の箱の平面と `headroom` に収まる・V2 で宝蔵門の実際の屋根の輪郭（hozomon セクタの形から方位ごとに求める）より上に、幹の実際の幅の中で遠景の部品が出ない・V7 の抜けに仰角 4.5° より高い遠景の部品が無い（`tests/test_backdrop.py`）。`headroom` を無視すると 2 件、重なりの解消を外すと既存の `test_layout_is_deterministic_and_valid`、スカイツリーの楔を外すと V2 のテストが失敗することを確かめた
- 8 セクタの Blender ビルドと export、統合マニフェストの `resoloop validate` が成功（issues 0 件。メッシュ 120、テクスチャ 30（+12）、PBS_Metallic 25、PBS_VertexColorMetallic 18、Light 11）
- Cycles（CPU）で描画して確かめた（実機ではない）: `artifacts/asakusa01/preview/c1-*.png`（Git の対象外）

## オブジェクト数と三角形（細分の後、Blender の値）

変えたのは backdrop だけ（14 オブジェクトのまま）。

| オブジェクト | 段階 4a | C1 |
|---|---|---|
| backdrop-ring-a | 804 | 3,060 |
| backdrop-ring-b | 1,092 | 4,776 |
| backdrop-slum | 5,160 | 5,052 |
| backdrop-northbank | 2,220 | 2,760 |
| backdrop-named | 108 | 276 |
| backdrop-central | 120 | 180 |
| backdrop-corridor-far | 72 | 96 |
| ほか 7 個（スカイツリー 492 など） | 2,684 | 2,684 |
| **backdrop 計** | **12,260** | **18,884** |

遠景は Spec 6.7 の上限 5 万の内、スカイツリーは 492（1.5 万の内）。全セクタの計は 259,210 → 265,834（60〜80 万の内）。

## 共有のファイルの変更

| ファイル | 変更 | コミット |
|---|---|---|
| `surfaces.py` | `SURFACES` の末尾に 6 種（既存の面の乱数は位置で決まるので変わらない）と焼き込みの関数 | `42d9111` |
| `materials.py` | `MATERIALS` に `far_glass`・`far_ribbon`・`far_grid`・`far_midrise`・`far_slum`・`far_arcology`・`far_roof`・`far_plant`（`# The site ground` の行の前） | `42d9111` |
| `layout.py` | 遠景の節（定数、`view_limit`・`skytree_limit`・`_plan_overlap`・`_on_disc`・`_settle`・`_cap`、`_backdrop(far_clip, masses)`）、`build_layout` の 1 行、`validate_layout` の遠景の検査 | `4cd6166` |

`sectors.py`・`pipeline.py`・`build.py` は変えていない。

## 決めたこと（Spec と違う点・Spec に無い点。Spec 11 章への記録は統合役に頼む）

1. 遠景の箱は平面で重ならない（優先順に削る・外す）。公園に箱を立てない
2. 中央区の摩天楼の錐台の根元の食い込みは残す（箱ではなく 1 メッシュのシルエットで、根元は ring-b の陰）
3. V2 のスカイツリーの楔（V7 の抜けと同じ仕組み）で遠景の高さと屋上の設備を抑える。基準は宝蔵門の棟（質量箱の中央の上端）。幹の右半分の下の隅棟（14.1〜14.6°）は layout の制限では守らず、実形状のテストで守る（隅棟まで守ると ring-a-001 が約 124m になり、ring-a-002 の設備が無くなる）
4. 窓の帯は焼いたテクスチャ（遠景の素材は頂点色を持たず、細分しない）
5. 川の南の高層はスラムの外装、6 割は頂部が崩れている（Spec 4.2 の「壊れた高層ビルの影」）。スラムの川に近い列にネオン（Spec 4.2 の「赤いネオン」）
6. スカイツリーとトーキョー・タワーの形は変えない（段階 7 の候補）

## 統合と実機で確かめてほしいこと

- マージ: 最終レビューで C1 + B1 + B2 + C2 + A0 をスクラッチで 3-way マージして全テスト 135 件成功（C1 とは衝突なし）。A1 とは `materials.py` の同じ位置（`bldg_shutter` の直後）に項目を足しているので衝突する（両方を残せばよい）。`layout.py`（B1・B2 も変えている。`build_layout` の `_backdrop(far_clip, masses)` と `validate_layout` の追加の位置）、`surfaces.py`（末尾に追加。ほかの枝も末尾に足していれば、並びの順でその面の乱数が変わる。既存の面は変わらない）。マージの後に `uv run pytest -q`（視線の閉じ・V2・V7）を回す。B2 は視点を動かし、C2 は空の交通を足す。C2 の `skylane-ring-in` は V2 からスカイツリーの前を意図して横切る（仰角約 22.7°、宝蔵門の棟より上）ので、C1 の「楔に何も入れない」方針と食い違う。V2 の撮影で判断してほしい。ring-a-002 の航空障害灯（V2 から 16.08°、幹の右端から 0.36° 外）が隅棟の上に見えるので、これも V2 で確かめてほしい。ring-a-001 と棟の隙間は 0.24°（約 2.3m）
- 実機の diff: backdrop のメッシュ 7 個の差し替えと、テクスチャ 12 枚の取り込み。削除の候補は `slum` の素材のコンポーネントと古いメッシュのアセット（スロットは消えない）を一覧で確かめる。`componentsUpdated` で素材の差し替えを確かめる
- 撮影する視点: V6（堤防から南。スラム・ネオン・崩れた高層）、V7（タワーの抜け）、V2（宝蔵門の上のスカイツリー）、堤防の東端から東・西端から西（川沿いの ring の塔の窓の帯）、全景。遠くの窓の帯がちらつかないか（モアレ）、削って細くなった塔が不自然でないか
- 重さ: 遠景の素材が 16 種になり、描画の区切りが約 25 増える（段階 4a の最終レビューの M-6 の続き）。保存の依頼のときに体感を聞いてほしい

## 波 2（巨大 LED 広告）への申し送り

- A1（#71）がワールドの `main` にマージされてから、`main` を基点に別の Plan で作る（`MaterialSpec` の `image`・`unlit`・`sprite`、`signs.py`、統合マニフェストの `unlit_materials` が前提）
- 置き場所: 堤防から見える ring-a の塔の敷地側の面（敷地の通りからは外周の建物に隠れる）。V2 の楔と V7 の抜けには置かない。画面は塔の面から 5cm だけ出し、塔の平面の外に出さない（隣の箱が面に接していることがある）。素材は Unlit の新しいキー（`led` は六区の画面と共有）

## 見送った指摘（致命的でないもの。利用者の方針で直していない）

- 最終レビュー m-1: `_settle` の単体テストが「半分未満は外す」「8m 未満は外す」の分岐を確かめていない（重なりが残れば `validate_layout` が見つける）
- 最終レビュー m-2: 屋上の設備のテストは、名前の型に合わない部品を飛ばす。波 2 で新しい接尾辞の部品（LED 画面など）を足すときは、箱の群の全部品が型に合うことを assert に加える
- 最終レビュー m-3: `backdrop._box` が使われなくなった
- 最終レビュー m-4: 中層・スラム・崩れた頂部・セットバックの段の屋根にも窓の帯が出る。目の高さからは見えず、上空の視点（overview）でだけ見える。目立つなら段階 7 で屋根板を載せる
- Task ごとのレビューの Minor 12 件（`surfaces.py` の空行の数、水槽・ネオンの小さい箱向けのガード、24m 未満の箱の崩れ、川をまたぐ箱の南北の扱い、`_cap` の高さの基準、`_cap`・`skytree_limit` の直接のテスト、トーキョー・タワーの足の遮蔽箱が重なりの検査の外、`_settle` のテストの分岐 など）。どれも今の配置では問題にならない（ガードの不足は、起きれば屋上の設備のテストか `validate_layout` が見つける）

## SDD の判断の記録（台帳から写した）

- Ruling: Plan の「決めたこと 6」を「ring-a・ring-b の川の南の塔」に直す（実装どおり。対岸はすべてスラムの側）— cost if wrong: 南の ring-b の崩れた頂部 31 本、`_far_parts` の 1 行
- Ruling: Plan の箱の数を 786 → 720 に直す（787 はトーキョー・タワーの遮蔽箱を含んでいた）— cost if wrong: なし
- Ruling: Task 1〜3 は試作から controller がコミット済みなので実装し直さない（Plan の差分が `modeling/`・`tests/` を完全に再現することを確かめた）。Task ごとにレビューし、修正は実装のサブエージェントに任せる — cost if wrong: Task 1〜3 に実装役の自己レビューが無い（Task レビューが補う）
- Ruling: 05:39 に出した opus のブランチ全体のレビューを最終レビューとする — cost if wrong: 台帳の Minor の一覧を見ていない（この報告で controller が整理した）
- Ruling: 修正の対象は利用者の方針（致命的な指摘だけ直す）に従う。Critical は必ず、Important は #79・Spec の要件か見た目を壊すものだけ — cost if wrong: 致命的でない欠陥が段階 7 まで残る
- Ruling: Task 4〜6 は controller が行い、コードを直したら Task 4 をやり直す — cost if wrong: なし
- Ruling: 最終レビューの m-1〜m-4 と Task ごとの Minor 12 件は見送る（上の「見送った指摘」）— cost if wrong: 箱の大きさが変わったときのガードが無い
- Ruling: 最終レビューの C-1・I-1 を 1 回の修正（opus）に任せ、`layout.py` の `skytree_limit` と `tests/test_backdrop.py` だけを変える — cost if wrong: もう 1 回の修正
- Ruling: 修正の懸念 1（幹の右半分の下の隅棟は layout の制限で守らない）を受け入れる。実形状のテストが見つける — cost if wrong: 将来の設備の変更でテストが失敗し、制限を下げる必要が出る
- Ruling: 修正の懸念 2（ring-a-002 の航空障害灯が隅棟の上、幹の右端から 0.36° 外）は統合役の V2 撮影に任せる — cost if wrong: V2 で幹のすぐ右に赤い灯が見える

## 所要時間

`timing-C1.md` を参照。


---

# 波 2（和の一角を囲む巨大 LED 広告）の報告

- 日付: 2026-10-11（16:33〜 JST）
- Plan: `docs/superpowers/plans/2026-10-11-asakusa01-c1-giant-led-adverts.md`（文書ブランチ `docs/asakusa01-C1`。push していない・公開未実施）
- コード: ワールドのローカル Git のブランチ `si/C1`（worktree `worlds/asakusa01-C1`、基点 `main` の `5e5fbfe`）
- 実機: 触っていない（統合役が反映する）

## 作ったもの

- 遠景の高層 10 本の、敷地を向いた面に、コマ送りで動く巨大 LED 広告を 1 枚ずつ（`backdrop.py` の `ADS`・`facing()`・`ad_screen()`）。画面は外壁（`-body` か、セットバックの下の `-base` の高い方）の面から 5cm 出した厚さ 3cm の板（`signage.board`）で、遠景の群のメッシュの一部（1 群 1 メッシュのまま）。横長 2:1 は壁の幅の 85%、縦長 1:2 は 55%、上端は壁の上端から `max(3m, 壁の高さの 4%)` 下
- 置く塔は、歩ける範囲の 29 視点のどれかから画面の全体が、実際の建物（traffic を除く全セクタの部品の外接箱）に遮られずに見える塔に限った。V2・V7 の楔の箱（`headroom` を持つ箱）には置かない。敷地の東・西・北の高層は、歩ける範囲から全体が見える塔が 1 本も無いので置いていない。結果はすべて川の向こう（方位 105〜259°）で、堤防から見渡せる。仲見世を南へ見ると、雷門の上に川向こうの広告（ring-a-039 の縦長など）が見える
- 絵柄（`far_ads.py` のカタログ、`far_ad_art.py` の描画）: TNX の 6 キャンペーン。横長は千早・ヘイロン（Noto Sans SC）・カーライル（カジノ）、縦長はイワサキ・テラウェア・ブラックハウンド（隊員募集）。2048×2048 の 8 コマ、奇数コマで地と文字の色が入れ替わる。日・英・中・韓の 4 か国語。外部の画像は使っていない
- 素材: Unlit（Opaque）の新しいキー `far_ad_wide_1..3`・`far_ad_tall_1..3`。コマの秒数は 3.0〜5.0 秒に散らした。シートの格子は素材の `sprite` だけに書いた

| 塔 | 方位 | 面 | 素材 |
|---|---|---|---|
| ring-b-029 | 105° | 西 | far_ad_tall_1（イワサキ） |
| ring-a-025 | 114° | 西 | far_ad_wide_2（ヘイロン） |
| ring-a-027 | 123° | 西 | far_ad_tall_2（テラウェア） |
| ring-a-030 | 137° | 西 | far_ad_wide_3（カーライル） |
| ring-a-036 | 161° | 北 | far_ad_wide_1（千早） |
| ring-a-039 | 176° | 北 | far_ad_tall_3（ブラックハウンド） |
| ring-a-042 | 189° | 北 | far_ad_wide_2（ヘイロン） |
| ring-a-051 | 228° | 東 | far_ad_tall_1（イワサキ） |
| ring-a-054 | 242° | 東 | far_ad_wide_3（カーライル） |
| ring-b-072 | 259° | 東 | far_ad_tall_2（テラウェア） |

## テスト・検証

- pytest 151 件成功（波 1 の統合後の 148 件 + backdrop 3）、ruff（F・E9）成功
- 新しいテスト（`tests/test_backdrop.py`）: 画面が自分の壁に掛かる（面から 5cm、壁の面の中、縦横比がコマと同じ、前の面の U が外から見て右・V が上）、歩ける範囲から全体が見える（実際の建物の外接箱で判定）、Pillow 無しでセクタを組める（Blender の Python には Pillow が無い）。屋上の設備のテストの名前の型に `ad` を足し、遠景の群の全部品が型に合うことを assert に加えた（波 1 の最終レビュー m-2）。見えない塔（ring-a-078）を `ADS` に戻すと可視性のテストが失敗し、Pillow を読む旧版の `far_ads.py` では Pillow のテストが失敗することを確かめた
- 11 セクタの Blender ビルドと export、統合マニフェストの `resoloop validate` が成功（issues 0。メッシュ 148、テクスチャ 36（+6）、UnlitMaterial・AtlasInfo・UVAtlasAnimator・TimeIntDriver 各 6）
- Cycles（CPU）の描画（実機ではない。Blender には動きが無いので画面にシートの 8 コマが並んで見える）: `artifacts/asakusa01/preview/c1w2-*.png`（Git の対象外）。堤防から南・南西・南東、仲見世の北端から南・北

## オブジェクト数と三角形（細分の後、Blender の値）

変えたのは backdrop だけ（14 オブジェクトのまま）。

| オブジェクト | 波 1 | 波 2 |
|---|---|---|
| backdrop-ring-a | 3,060 | 3,156 |
| backdrop-ring-b | 4,776 | 4,800 |
| ほか 12 個 | 11,048 | 11,048 |
| **backdrop 計** | **18,884** | **19,004** |

画面 1 枚 12 三角形。遠景は Spec 6.7 の上限 5 万の内。全セクタの計（export の値）は 301,466 → 301,586。

## 共有のファイルの変更

| ファイル | 変更 | コミット |
|---|---|---|
| `materials.py` | `MATERIALS` の `far_plant` の直後に `far_ad_wide_1..3`・`far_ad_tall_1..3` | `e90c943` |
| `signs.py` | `textures()` の末尾を `return out \| far_ads.textures()`（関数の中で import） | `a614efd` |

`sectors.py`・`pipeline.py`・`layout.py`・`build.py`・`signage.py` は変えていない。`signs.py` のカタログ（`SQUARE_ADS`・`WIDE_ADS`）・`signage.py` の `SPRITES` も変えていない。

## 決めたこと（Spec と違う点・Spec に無い点。Spec 11 章への記録は統合役に頼む）

1. 巨大 LED 広告は、歩ける範囲から全体が見える遠景の高層にだけ置く。結果は川の向こうの 10 本で、Spec 4.2 の「全周」のうち東・西・北には無い（敷地の建物と北岸の中層に隠れて、置いても見えない）
2. V2・V7 の楔の箱には置かない。画面は塔の外壁の中に収め、塔より高くしない
3. 絵柄は TNX の四大勢力（千早・イワサキ・テラウェア・ヘイロン）、カーライル、ブラックハウンド。素材は Unlit の新しいキー `far_ad_*`（`led` は変えない）
4. 六区の段階 1 の LED 画面（静止した `led`）は変えない
5. Pillow を使う描画（`far_ad_art.py`）とセクタが読むカタログ（`far_ads.py`）を分ける

## 統合と実機で確かめてほしいこと

#69 の「統合役の手順」の順に書く（2026-10-11 17:45 JST ごろ、完了報告の後に確かめ直した内容）。

### 1. レビュー

- レビューの記録: worktree の `artifacts/asakusa01/sdd-C1w2/`（Git の対象外）。`reviews.md` に Task のレビュー 2 件・最終レビュー・修正の再レビューの要点、`progress.md` に台帳（判断と先送りの Minor）、`review-final-5e5fbfe..3c2c352.diff` と `review-fix-3c2c352..d59c6c4.diff` に差分
- 差分の範囲は `5e5fbfe..75ad97c`（コード 6 コミット + 報告 1 コミット）。基点は今の `main`（`5e5fbfe`）

### 2. マージ

- `si/C1` は今の `main` からの枝なので、単独なら競合しない
- 兄弟の最新版（si/A2 `30c888f`、si/A3 `b51e297`、si/A4 `300a528`、si/C3 `704784c`）とも、`git merge-tree` で競合しない（完了報告に書いた「A4 とは `signs.textures()` の末尾が競合する」は、最終レビューが見た A4 の途中の版の話で、最新版では競合しない）
- 一時 worktree で `main` に A2 → A3 → A4 → C3 → C1 の順にマージして pytest 168 件が成功した（C1 の広告の可視性・Pillow 無しでセクタを組めること・看板の焼き込みの決定性を含む）。兄弟どうしの競合（A2×A3 の `tests/test_signage.py`、A3×A4 の `signs.py`、A4×C3 の `materials.py`）は両方を残す形で機械的に解いた。ruff の指摘はその import の重複だけ（C1 のファイルには無い）。順はどれでもよい
- `signs.textures()` を解くときは、C1 の 2 行（`from modeling.asakusa01 import far_ads` と `return out | far_ads.textures()`）を関数の最後に残す
- マージの後に `tests/test_backdrop.py::test_the_sectors_build_without_pillow` が失敗したら、どこかのセクタのモジュール（`sectors._MODULES`）が Pillow を読み込んでいる。Blender の Python には Pillow が無く、全セクタのビルドが `ModuleNotFoundError: No module named 'PIL'` で止まる（C1 で実際に起きた）。`test_every_giant_advert_is_seen_from_the_walkable_area` が失敗したら、後から足した物が広告の視線を塞いでいる（下の「後から足す物」）
- 文書: `docs/asakusa01-C1`（`066c26c`）は `docs/asakusa01-nova-asakusa`（`335566a`）から fast-forward でき、A2・A3・A4・C3 の文書ブランチとも競合しない
- 片付け: worktree `worlds/asakusa01-C1` と `.worktrees/asakusa01-C1`、ブランチ `si/C1` と `docs/asakusa01-C1`。worktree を消す前に、Git の対象外の `artifacts/asakusa01/sdd-C1w2/`（SDD の作業領域）と `artifacts/asakusa01/preview/c1w2-*.png`（Cycles の描画 5 枚）を `si-archive/C1/` に写す（`si-archive/C1/` には波 1 の分がある。例えば `si-archive/C1/wave2/`）

### 3. ビルド

- 変わったセクタは `backdrop` だけ。ほかのセクタは C1 では変わらない
- 広告のシート 6 枚（`far-ad-wide-1..3.png`・`far-ad-tall-1..3.png`）は、看板の焼き込み `uv run python -m modeling.asakusa01.signs` が `artifacts/asakusa01/signs/` に書く（`surfaces` ではない）。焼かずに backdrop を組むと `FileNotFoundError` で止まる
- C1 の worktree での値: backdrop 14 オブジェクト・19,004 三角形（ring-a 3,156、ring-b 4,800）、validate は issues 0、メッシュ 148、テクスチャ 36

### 4. 実機の diff と apply

統合マニフェストを波 1 の写し `wave1-content/asakusa01.json` とオフラインで比べた結果（C1 だけを足した場合）:

- 追加: スロット 12（素材の provider 6・テクスチャの provider 6）、コンポーネント 30（UnlitMaterial 6、AtlasInfo・UVAtlasAnimator・TimeIntDriver 各 6、StaticTexture2D 6）、テクスチャ 6 枚の取り込み
- 更新: MeshRenderer 2 個（`renderer_backdrop-ring-a_4a4286ab`・`renderer_backdrop-ring-b_d7d3b516` の素材の並び）と、backdrop-ring-a・ring-b のメッシュの取り込み直し（アセットのキーは同じでファイルの中身が変わる）。ResoLoop の diff はアセットの差し替えに伴うコンポーネントの更新を数えないので、apply の `componentsUpdated` で確かめる
- 削除: 0 件の見込み（スロットもコンポーネントも消えない）
- 最初の Unlit: C1 だけを足した統合マニフェストの UnlitMaterial・AtlasInfo・UVAtlasAnimator・TimeIntDriver は C1 の 6 組だけ（A1 の看板の素材はまだどの物も使っていない）。最初の反映で 1 組（例 `ul_mat_material_Asakusa01_far_ad_tall_3_c8abbdf7` とその `-atlas`・`-animator`・`-clock`）を inspect し、コマ送りが動くこと、再 apply が 0 件で収束することを確かめる。`TextureScale`・`TextureOffset` は宣言していない（アニメーターが書く）

### 5. 撮影

- 波 1 の撮影の視点 3 つで 10 本すべてが画角に入る（`wave1_capture_manifest.py` の `EXTRA` と統合マニフェストの `v6`）:
  - `v6`（(0, 2.9, -13) から南）: ring-a-030・036・039・042・051
  - `levee-east`（(38, 2.9, -12) から東）: ring-b-029・ring-a-025・027・030
  - `levee-west`（(-38, 2.9, -12) から西）: ring-a-051・054・ring-b-072
  - 変更前は `qa/wave1-v6.jpg`・`qa/wave1-levee-east.jpg`・`qa/wave1-levee-west.jpg`
- 足すとよい視点 `nak88-s`: position (0, 1.7, 88)、target (0, 12.2, -12)、fieldOfView 60。仲見世の北端から南で、雷門の上に ring-a-030・036・039・042・051 が入る（Cycles の描画では ring-a-039 の縦長がよく見えた）
- 見るもの: 昼の光の中で画面が明るく見えるか、遠くの大きな文字とコマの色の切り替わりが見えるか、文字が鏡像でないか、コマ 0 が左上か（逆でも各コマの向きは正しく、再生の順が変わるだけ）、ring-b-029・072（約 1,070m 先）にノイズ状のちらつきが無いか（あれば `backdrop.AD_PROUD` を 0.3 ほどに。テストは定数で受ける）
- 参考の描画（実機ではない。Blender には動きが無いので画面にシートの 8 コマが並ぶ）: worktree の `artifacts/asakusa01/preview/c1w2-*.png`

### 6. Spec 11 章への記録（r5 の候補）

上の「決めたこと」の 1〜4。特に 1（Spec 4.2 の「全周」のうち、広告は川の向こうの 10 本だけで、東・西・北には無い）

### 7. Issue を閉じる

- 波 2 は C1 の最後の波。実機に反映したら #79 を閉じてよい（#69 の統合役の手順 6）

### 後から足す物の注意

- 可視性のテストは、traffic を除く全セクタの部品の外接箱に反応する。ring-a-042 は全体が見える視点が堤防の東端 (35, 2.9, -12) の 1 点だけなので、そこから南南西の視線に物を足すと失敗する。B4（#78、Meshy の物の配置）や段階 7 で失敗したら、物を動かすか、その広告を `ADS` から外す

## 見送った指摘（致命的でないもの。利用者の方針で直していない）

- Task のレビュー（sonnet）の Minor 8 件: `frame_size` の素材が無いときの例外の型、`signs._frames` の私的利用、`textures()` の戻り値の型、横長のコマの文字の枠の 10px の重なり、7° の間隔が未検査、テストの中の `seen` のクロージャ、`side in "ns"`、`ad_screen` の壁が無い箱の例外。最終レビューがすべて「マージ前に直す必要は無い」と選別した
- 最終レビュー M-1（1km 先で 5cm のちらつき）: 根拠が無いので撮影で確かめる（上）。M-2（コマの順）: 実害は再生の順だけ
- 修正の再レビューの Minor 2 件: Pillow のテストの子プロセスのコードに使われない `SECTORS` の import、箱の面に接する光線を遮られたと数える（安全側）

## SDD の判断の記録（台帳から写した）

- Ruling: Task 1・2 は controller が試作からコミットし、実装のサブエージェントを出し直さない。Task ごとのレビューはサブエージェント — 配置は視線の計算を回しながら選ぶ必要があった — cost if wrong: Task 1・2 に実装役の自己レビューが無い（Task のレビューが補う）
- Ruling: Task 1・2 のレビューは、ファイルで分けた差分で並列に行う（Task 1: far_ads・far_ad_art・materials・signs、Task 2: backdrop・test_backdrop） — コミットが入り組んでいる（3c2c352 が両方に触れる） — cost if wrong: Pillow のテストは Task 2 の差分でレビューされる
- Ruling: Task 3 の最初のビルドの失敗（Blender の中で Pillow が無い）は、controller が 3c2c352 で直してからレビューに出す — 自分の検証で見つけたビルドの阻害 — cost if wrong: その修正に単独のレビューが無い（Task のレビューが補う）
- Ruling: ring-a-078 を外して 10 本にし、可視性のテストを traffic を除く全セクタの部品の外接箱（自分の塔の部品は除く）で判定する — 広告は本当に見えなければならない — cost if wrong: 敷地の北に広告が無い（置いても見えない）
- Ruling: 最終レビュー I-1 は、controller が Task 3 の描画で見つけた F-1 と同じ。修正は 1 回（sonnet、`d59c6c4`）、範囲を絞った再レビュー（sonnet）で対応済み — cost if wrong: なし
- Ruling: 最終レビュー M-1（5cm のちらつき）は直さない（波 1 の申し送りの値で、スラムのネオンも同じ。深度の精度は足りる見込み）。直し方（`AD_PROUD` を 0.3 ほど）を統合役に伝える — cost if wrong: 遠い 2 枚がちらつき、統合役が定数を 1 つ変える
- Ruling: SDD の作業領域 `artifacts/asakusa01/sdd-C1w2/`（Git の対象外）は消さずに残す。統合役が子 Issue の作業領域を `si-archive/<ID>/` に写す（波 1 のやり方） — cost if wrong: 統合役が片付けるまで worktree に残る

## 所要時間

`timing-C1.md` の「波 2」の表を参照。
