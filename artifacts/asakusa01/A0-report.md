# asakusa01 A0（#70）報告: 段階 4a の最終レビューの残り（M-1〜M-4）

- 子 Issue: usaturn/create-reso-world#70（親 #69）。担当は Claude Code のセッション（2026-10-11）
- コード: ワールドのローカル Git、ブランチ `si/A0`（基点 `main` の `07f3665`）、worktree `worlds/asakusa01-A0/`
- 文書: Plan `docs/superpowers/plans/2026-10-11-asakusa01-a0-stage4a-review-fixes.md`（create-reso-world のブランチ `docs/asakusa01-A0`。push・PR は未実施）
- 実機（Resonite）には触っていない。ワールドの保存も依頼していない

## 直したこと

| 指摘 | 変更 | テスト |
|---|---|---|
| M-1 e3・e4 の店の照明がシャッターの奥 | `nakamise.shop_row(m, bays=None)` が店の区画 `(za, zb, closed)` を集める（乱数の引き方は同じ）。`lights.py` はシャッターの無い区画のうち棟の中央に最も近いもの（同じ距離なら z の小さい方）の中心に照明を置く。e3 は z 63.75 → 60.25、e4 は 85.25 → 88.75。ほかの 6 棟は中央の区画が開いていて位置は同じ | `test_shop_lights_stay_inside_the_open_shops` を書き換え（照明の z にシャッターの部品が無く、台がある。全棟に 1 灯）。`test_collecting_the_bays_leaves_the_row_as_it_is` を追加（`bays` を渡しても部品が同じ、`bays` のシャッターと部品のシャッターが一致） |
| M-2 頂点色の種が並び順 | `vcolor.wear_seed(name) = SEED + zlib.crc32(name.encode())`。`build.py` は `SEED + k` をやめてこれを使う | `test_wear_seeds_follow_the_names_not_the_order`（全セクタの 120 個の名前で、並びを逆にしても同じ種、種はすべて別、種で模様が変わる） |
| M-3 離隔のテストが粗い | テストだけ。ケーブルと提灯の針金を中心線（`geometry.tube` の輪の中心）に沿って 5cm おきに調べ、相手に gate・hozomon の部品を加えた。除外はブラケットと、提灯の針金の両端 0.6m だけ。名前で部品を選ぶテストに空振りの検査（門の壁板、縦樋の数） | 今の配置で約 2.6 万点・衝突 0。除外を 0 にすると `lanterns-01` の針金の端（梁の中）で失敗することを確かめた |
| M-4 2 本の束が同じ取り付け位置 | `overhead.py` で、通りの束は西の棟の窓の列を `rng.sample` で 2 つ選び、東の端は使っていない列から選ぶ。裏路地の束は裏のビルの列を `rng.sample` で 2 つ選ぶ（列が 1 つなら 1 本） | `test_bundles_take_their_own_brackets`（別の束のブラケットが重ならない）。修正前は `cables-street-03`/`-04`・`cables-alley-03`/`-04` が重なっていた |

## コミット（`si/A0`）

| コミット | 内容 |
|---|---|
| `4275885` | M-2: `vcolor.wear_seed` とテスト |
| `41a8ca0` | M-2: `build.py` の種の切り替え（共有のファイル、別コミット） |
| `96c7571` | M-1: `shop_row` の `bays`、`lights.py`、テスト |
| `37cab7c` | M-3: 離隔のテストの強化と空振りの検査 |
| `320101d` | M-4: 束の取り付け位置とテスト |

報告と時間の記録は、このあとのコミットに入れる。

## テストと検査

- `uv run pytest -q`: 93 passed（90 件から +3。書き換え 3 件）
- `uvx ruff check --select F,E9 --line-length 120 modeling tests`: 通過
- worktree でテクスチャ 18 枚、8 セクタのビルド（AO の数は頂点色の数と一致）と export、統合マニフェスト、`resoloop validate content/asakusa01/asakusa01.json` は `{"ok":true,"issues":[]}`（メッシュ 120、テクスチャ 18、照明 11）。export の警告は main と同じ種類だけ

## セクタごとのオブジェクト数と三角形（細分の後、`triangles_blender`）

| セクタ | オブジェクト | 三角形 | main（4a）との差 |
|---|---|---|---|
| riverside | 6 | 1,144 | 0 |
| backdrop | 14 | 12,260 | 0 |
| gate | 6 | 15,526 | 0 |
| hozomon | 6 | 32,210 | 0 |
| hondo | 5 | 36,674 | 0 |
| precinct | 3 | 35,792 | 0 |
| nakamise | 44 | 88,988 | 0 |
| overhead | 36 | 36,816 | +200（裏路地の束の本数の変化で、3 本の束が 6 → 7） |
| 計 | 120 | 259,410 | +200 |

## 共有のファイルの変更

- `build.py`: `from modeling.asakusa01 import SEED` を外し、`vertex_colors` の種を `SEED + k` から `wear_seed(a.name)` に（ループの `enumerate` も外した）。3 行の追加・4 行の削除、別コミット `41a8ca0`
- `sectors.py`・`materials.py`・`pipeline.py`・`layout.py` は変えていない

## 決めたこと

- e3 は開いた区画 1 と 3 が中央から同じ距離なので、z の小さい区画 1 にした
- `wear_seed` は新しいモジュールにせず `vcolor.py` に置いた
- 離隔のテストの相手は部品の箱（傾いた板も箱）。今の配置で衝突 0 件なので、箱で足りる
- 4b の試作にあるシャッターの位置の変更（x を 3cm 手前へ）は A2 の作業なので入れていない
- backdrop は頂点色が無く A0 では変わらない。worktree で統合マニフェストを作るためだけにビルドした

## 統合役への申し送り

1. **マージの順**: #69 のとおり波 1 の最初に `si/A0` をマージする。A2・A4 は `shop_row(m, bays)` の形（`list[tuple[float, float, bool]]`）をそのまま使える
2. **頂点色の取り込み直し**: 種の切り替えで、頂点色を持つメッシュ 89 個（riverside 2・gate 4・hozomon 5・hondo 4・precinct 2・nakamise 36・overhead 36）のバイトが main と変わる。diff・apply でメッシュの取り込み直しが 89 件前後出る見込み。形・三角形は overhead 以外変わらない。backdrop のメッシュは同じなので作り直さなくてよい
3. **照明**: 統合マニフェストで変わるのは `light-nakamise-e3`（z 63.75 → 60.25）と `light-nakamise-e4`（85.25 → 88.75）のスロットの位置だけ。ほかの 9 灯は同じ
4. **overhead**: ケーブルの束 24 本の位置・たるみ・本数が変わる（提灯の列 12 本は同じ）。オブジェクトの名前は同じなので、スロットは作り直しではなく更新になる見込み
5. **実機で確かめてほしいこと**: 再 apply が 0 件で収束すること、照明の位置の更新が 2 件だけであること

## 撮影する視点

- V3: e3 の中央のシャッターの奥が暗くなり、隣の開いた店（北寄りの区画 1）の奥が暖色に光ること（最終レビューの V3 の拡大と比べる）
- alley: 裏路地の束が別々の窓の列に付き、ブラケットが重ならないこと
- V2: 通りをまたぐ束（位置が変わった）とスカイツリーの重なり
- V1・V5: 建物の汚れと色むらの模様が変わる（質は同じはず）

## レビュー

担当とは別のレビュー役（サブエージェント、opus、読み取りのみ）が `07f3665..320101d` をレビューした。判定は **マージ可**（Critical 0 / Important 0 / Minor 2）。Plan の Review Focus の 5 項目は、Base と Head の生成物を比べるプローブで確かめられた（7 セクタの部品は頂点・面・UV・素材まで同じ、`bays` の有無で部品は同じ、照明の変化は 2 灯だけ、新しい束も建物の部品に 1cm を超えて入らない、中心線の照合は頂点だけの照合が見逃す 4cm の板を検出する）。

Minor は致命的ではないので直していない（統合役の判断に任せる）:

1. `tests/test_vcolor.py:53` の「並びを逆にしても同じ種」の assert は、dict の比較が順序を見ないため純粋関数なら必ず成り立ち、`build.py` が名前で種を作ることまでは確かめていない（種が重ならないこと・種で模様が変わることの assert には意味がある）
2. `lights.py:40` は、全区画がシャッターの棟があると `min()` が素の `ValueError` を出す。今の固定シードでは起きず、起きても止まるだけで照明を誤った位置に置くことは無い

### Task ごとのレビュー（追加、2026-10-11）

利用者の選択で、実装済みのコミットに対して Subagent-driven の手順の Task ごとのレビュー（サブエージェント、sonnet、読み取りのみ）を 4 件行った。4 件とも仕様に適合・品質は承認（Critical・Important 0）で、修正は無い。コードの範囲は全体のレビューから変わっていないので、全体のレビューはやり直していない。Minor（直さない）:

- Task 1: `test_vcolor.py` の名前の直接参照（`seeds["kaminarimon"]`）は、名前が変わると KeyError になる
- Task 2: 中央に最も近い・同じ距離なら z の小さい方、という選び方そのものはテストで固定していない（テストは開いた店の中にあることだけを見る）
- Task 3: `_centreline` は最後の面をふたとみなす（`geometry.tube` の面の並びが変わると気づけない）。針金の端の 0.6m は名前の無い数
- Task 4: ブラケットの無い束があってもテストは気づかない（M-4 の症状は捕まえる）

## 所要時間

着手 05:04 から完了報告（05:25）まで約 21 分（JST）。内訳は `timing-A0.md`。
