# asakusa01 C3（Issue #81）段階 6 堤防の広告ブイと LED 画面を積んだ広告船の報告

- 日付: 2026-10-11
- Issue: https://github.com/usaturn/create-reso-world/issues/81（親 #69）
- Spec: `docs/superpowers/specs/2026-10-10-asakusa01-nova-asakusa-design.md`（r4。5.2「堤防」、6.2、6.4、6.5、6.7、8.2 の V6）
- Plan: `docs/superpowers/plans/2026-10-11-asakusa01-c3-river-adverts.md`（文書ブランチ `docs/asakusa01-C3`。承認の内容は `277f70d`。push は未実施）
- コード: ワールドのローカル Git のブランチ `si/C3`（worktree `worlds/asakusa01-C3`、基点 `main` の `5e5fbfe`）
- 進め方: Subagent-driven（Task ごとに実装のサブエージェントと別のレビューのサブエージェント、最後に全体のレビュー）。実機には触っていない

## 作った物（`riverside` セクタに 10 オブジェクト）

| オブジェクト | 中身 | 三角形 |
|---|---|---|
| `river-adship` | 広告船。中心 X -24・Z -44、全長 22m・幅 6m、船首は東。船体（7 角形の平面の柱）、白い帯、両舷の LED の線と手すり、画面の箱と脚と筋交い、船尾の操舵室（窓の帯・屋根・赤い灯の付いたマスト） | 432 |
| `river-adship-screen` | 船の LED 画面（子）。12×3m（1 コマの 4:1）、甲板から 1.3m 上、北（堤防）向き。素材 `ad_river_wide` | 12 |
| `river-buoy-1`〜`-4` | 広告ブイ。X -33・-11・11・33、Z -27・-25・-27・-25。黄色の浮き（半径 0.9m）、黒い防舷の帯、4 本の柱、画面の箱、頂部の赤い灯 | 216 × 4 |
| `river-buoy-<k>-screen` | ブイの LED 画面（子）。四方に 1.1m 角（1 コマの 1:1）。素材 `ad_river_square` | 48 × 4 |

- 画面は持ち主（船体・浮き）の子のオブジェクト（`meta["parent"]`、Spec 6.2）。面は UV の 0..1 全域で、統合マニフェストの `unlit_materials`（A1）が UnlitMaterial にして AtlasInfo・UVAtlasAnimator・TimeIntDriver を付ける
- 広告の絵は川専用の 2 枚（`signs.RIVER_ADS`）。`ad-river-wide`（2×4 のコマ、4.5 秒ごと、青緑。リバークルーズ、屋形船の電脳宴会、水上タクシー、イワサキ海運、義体の防水加工、浄水カートリッジ、N◎VA SKYTREE、欢迎）と `ad-river-square`（4×2 のコマ、3.2 秒ごと、紫。屋形船、乗船受付、水上バス、¥1,200、遊泳禁止、ドローン便、浅草、환영）
- すべて手すりの川側の面（Z -15）から 5m 以上南の川の中。桟橋・渡り板は作らない。階段は堤防の北（通り側）なので届かない
- ブイの頂部は水面から 2.24m。V6 の目から対岸のスラムの裾を見下ろす線より低いので、ブイは水面を背にして見え、スラムを隠さない
- 動きは画面のコマ送りだけ（揺れ・移動なし）。当たり判定・照明なし（照明は 11/12 のまま）。乱数は使わない（固定の表）
- 素材は既存の `rail`・`cam_body`・`led`・`far_plant`・`bldg_glass`・`neon_red`・`crane` と新しい 2 つ。どれも頂点色を持たないので、細分と AO の焼き込みは無い

## 検証（worktree の中で実施）

| 項目 | 結果 |
|---|---|
| `uv run pytest -q` | 154 passed（基点 148 + `tests/test_riverside.py` 6） |
| `uvx ruff check --select F,E9 --line-length 120 modeling tests` | All checks passed |
| 壊した実装での確認 | 船の画面を 2 倍（24×6m）にすると V6 のテストが 23.7% で失敗、ブイを手すりから 3m に置くと手すりの離隔のテストが失敗（確かめた後に元に戻した） |
| 看板の焼き込み（`signs`） | 13 枚（既存 11 + 川の広告 2）。字形の検査も通過 |
| Blender のビルド（`riverside`） | 16 オブジェクト、2,564 三角形、細分の後 2,644（細分は既存のカメラの柱 2 本だけ。頂点色 2、AO 2） |
| export | 成功、2,644 三角形。警告は既存のカメラの柱の頂点色の注意 2 件と、素材 8 個・描画単位 16 個を超える注意（`riverside` の素材が 13 になった） |
| 統合マニフェストの `resoloop validate`（オフライン） | ok、issues 0 件 |
| 統合マニフェストの中身 | 画面 5 個はそれぞれ船体・浮きのスロットの子。`ul_…ad_river_wide`・`ul_…ad_river_square` に UnlitMaterial・AtlasInfo・UVAtlasAnimator・TimeIntDriver。波 1 の統合マニフェストと比べて、スロット 332 → 346、コンポーネント 470 → 500、MeshRenderer 148 → 158、UnlitMaterial 0 → 2、アセット 178 → 190、Light 11 のまま |
| V6 の隠れる割合（テスト、外接箱で多めに測る） | 7.0%（上限 1 割）。船だけで、ブイは 0 |
| 構図の自己確認（Cycles、実機の確認ではない） | V6 で船の画面は右寄りで対岸の裾にかかる程度、画面に入るブイ 2 基は水面を背にする。画像は worktree の `artifacts/asakusa01/preview/c3-v6.png`（Blender はコマ送りをしないので、画面にはシート全体の 8 コマが写る） |

ほかの 10 セクタの束と .blend は、統合の基準（`worlds/asakusa01`、`main` の `5e5fbfe` と同じコードで波 1 に作った物）から worktree に写して使った（元は読んだだけ）。

## 共有のファイルの変更

| ファイル | 変更 | コミット |
|---|---|---|
| `modeling/asakusa01/materials.py` | `MATERIALS` の末尾に `ad_river_wide`・`ad_river_square`（`unlit="Opaque"`、`sprite`） | `a67ed23` |
| `modeling/asakusa01/signs.py`（看板のカタログ） | `WIDE_ADS` の後に別の辞書 `RIVER_ADS` と `RIVER_SPRITE`、`textures()` に 2 行。`SQUARE_ADS`・`WIDE_ADS`・`signage.py` は変えていない | `25fbc0c` |

`sectors.py`・`pipeline.py`・`layout.py`・`build.py` は変えていない。持ち主のファイルは `riverside.py`（追加だけ。既存の物の部品と順は同じ）と `tests/test_riverside.py`（新規）で、コミットは `9dca8f0`・`2c48be1`。

## 統合で気を付けること

- `materials.py` の `MATERIALS` の末尾と `signs.py` の `textures()` は、A2・A3・A4・C1 も足している。どちらも末尾への追加なので、両方の行を残せば解ける（最終レビューの試しのマージの結果は下の「レビュー」）
- マージの後は `signs` を焼き直してから `riverside` をビルドする（川の広告の 2 枚が無いと `FileNotFoundError`）
- `tests/test_traffic.py` のドローンと列の離隔は `riverside` の新しい物も相手にする（このブランチで通ることは確かめた）

## 実機で確かめてほしいこと（統合役）

1. コマ送り: `ul_…ad_river_wide`・`ul_…ad_river_square` を inspect し、画面に 1 コマずつ出て切り替わること（船は 4.5 秒、ブイは 3.2 秒ごと、8 コマ）。もう一度の apply が 0 件で収束すること（駆動される `TextureScale`・`TextureOffset` は宣言していない）
2. 昼の明るさ: 紫のブイの広告が昼の川面で暗すぎないか。暗ければ段階 7 で `RIVER_ADS` の色を明るくする
3. 撮影する視点: V6（統合マニフェストにある）と、撮影用の写しに足す次の 3 つ（波 1 の `wave1-capture.json` と同じ書式。どれも worktree の Cycles で写りを確かめた。`artifacts/asakusa01/preview/c3-*.png`）

   ```json
   "river-ship":  {"position": [-27.0, 2.9, -12.0], "target": [-24.0, 3.85, -43.7], "fieldOfView": 70, "width": 1280, "height": 720},
   "river-east":  {"position": [20.0, 2.9, -12.0],  "target": [-6.0, 1.6, -40.0],   "fieldOfView": 70, "width": 1280, "height": 720},
   "spawn-south": {"position": [0.0, 1.7, 0.0],     "target": [-24.0, 3.85, -43.7], "fieldOfView": 70, "width": 1280, "height": 720}
   ```

   - V6（堤防から南）: 船の画面が右寄りにあり、対岸のスラムがほぼ全体見えること
   - `river-ship`（遊歩道の西寄りから船の画面の中心へ）: 船の画面が正面で読めること。左右にブイ 2 基。X -24 にするとカメラの柱（X -22）が手前に入るので -27 にした
   - `river-east`（遊歩道の東端から南西）: ブイと船を斜めから
   - `spawn-south`（スポーンから船の画面の中心へ）: 船の画面の上の部分が堤防の手すりの上に覗くこと
4. 画面の表裏: 船の画面の裏（南）は箱で隠れ、文字が鏡写しで見える面が無いこと

## 実機の diff の見込み

worktree の統合マニフェスト（C3 だけを足した物）を、波 1 の統合マニフェストの写し（`main` の `artifacts/asakusa01/wave1-content/asakusa01.json` と同じ物）とオフラインで比べた。

- 追加だけ。スロット 14（オブジェクト 10、素材とテクスチャの提供元 4）、コンポーネント 30（メッシュ 10、MeshRenderer 10、テクスチャ 2、`ul_` の素材と部品 8）、アセット 12（メッシュ 10、テクスチャ 2）
- 削除・変更は無い（既存のスロット・コンポーネント・アセットは同じ。違うのは root の `limits.expandedNodes` だけ）。統合の diff で `riverside` に削除の候補や既存の物の変更が出たら、C3 以外が原因
- コマ送りの素材のキー（worktree の統合マニフェストでの値）: `ul_mat_material_Asakusa01_ad_river_wide_1f78db6f`・`ul_mat_material_Asakusa01_ad_river_square_29fe7159`（それぞれ `-atlas`・`-animator`・`-clock` が付く）

## Spec と違う点・決めたこと

Plan の「決めたこと」を参照。要点は、川専用の広告 2 枚を足したこと（A1 の店の広告を使い回さない）、V6 の基準を「スラムの見える部分の 1 割まで」にしたこと、動きを付けないこと。Spec 11 章への記録は統合役に任せる（必要なら「堤防の広告は `riverside` に置き、川専用の広告 `RIVER_ADS` を足した」）。

## レビュー

詳しくは `C3-review.md`。

- Task ごとのレビュー（Sonnet）: Task 1・2 とも Spec ✅・Approved（Minor 4 件、直さない）
- 全体のレビュー（Opus、担当とは別）: マージ可（Yes）。Critical 0、Important 0、Minor 6。致命的な指摘が無いので修正なし
- 兄弟ブランチとの試しのマージ: A2・A3・C1 は衝突なし。A4 は `materials.py` の `MATERIALS` の末尾で衝突し、両方の行を残せば解ける。C3+A3+C1+A4 の木で 162 passed・ruff 成功
- Task 2 の途中で、Plan の「壊した実装での確認」の 1（船を V6 の正面へ）でテストが失敗しないことが分かった。隠れる割合は船の位置にほとんどよらない（V6 の中央はスラムの路地の切れ目）。割合のテストは Issue の条件そのものとして残し、確認を「画面を 2 倍」に替えた（23.7% で失敗）。つまりテストが守るのは「隠す量」で、「船を中央から外す構図」ではない
- V6 の 7.0% は 8px ごとのレイの値（4px なら 8.1%、三角形で厳密に測ると 6.7%）。段階 7 で画面を広げるときは余裕を 2 ポイントほどと見る（16×4m で 11.0% になり上限を超える）
- 直さなかった Minor（段階 7 で触るときに直すとよい）: ブイの東・南・西の画面の向きをテストで見ていない、筐体の半分の奥行きを画面の位置で書き直している（筐体だけ厚くすると画面が埋まる）、テストの南岸の余白 10m に名前が無い、`riverside.py` の docstring が古い

## 所要時間

`timing-C3.md` を参照。
