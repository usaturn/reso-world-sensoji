# asakusa01 A1（段階 4b の文字の仕組み）の報告

子 Issue: https://github.com/usaturn/create-reso-world/issues/71（親 #69）
Plan: `docs/superpowers/plans/2026-10-11-asakusa01-a1-sign-text-system.md`（create-reso-world の文書ブランチ `docs/asakusa01-A1`。push・PR は未実施）

## 結果

- ブランチ `si/A1`（worktree `worlds/asakusa01-A1`、基点 `main` の `07f3665`）。実機には触っていない
- pytest 103 件成功（段階 4a の 90 件 + 13 件）、`uvx ruff check --select F,E9 --line-length 120 modeling tests` 成功
- 看板のテクスチャ 11 枚（`uv run python -m modeling.asakusa01.signs` → `artifacts/asakusa01/signs/`、Git の追跡対象外）
- 8 セクタの Blender ビルドと export が成功。オブジェクト数と三角形（細分の後）は段階 4a と同じ（A1 は看板を置かない）

| セクタ | オブジェクト | 三角形 |
|---|---|---|
| riverside | 6 | 1,144 |
| backdrop | 14 | 12,260 |
| gate | 6 | 15,526 |
| hozomon | 6 | 32,210 |
| hondo | 5 | 36,674 |
| precinct | 3 | 35,792 |
| nakamise | 44 | 88,988 |
| overhead | 36 | 36,616 |
| 計 | 120 | 259,210 |

- 統合マニフェスト: `resoloop validate` 成功（issues 0）。`main` の checkout にある段階 4a の統合マニフェスト（実機に反映した版）と **バイト単位で同じ**。A1 だけをマージしても実機の diff は出ない見込み
- 仕組みの通しの確認（スクラッチパッドの写しで `overhead` に見本の看板 12 種・ホロ・大提灯の帯を足した。コミットしない）: ビルド・export・validate 成功（issues 0）。UnlitMaterial 11（`sign_board` は PBS のまま）、AtlasInfo・UVAtlasAnimator・TimeIntDriver 各 5、Panner2D 3。`holo_text` は Additive で ZWrite Off。帯は見本の板の子

## コミット

| コミット | 内容 |
|---|---|
| `a7b079c` | Pillow（12.3.0）と OFL フォント 4 書体・ライセンス文（`assets/fonts/`） |
| `7b21646` | 共有の `materials.py`: `MaterialSpec` の `image`・`unlit`・`sprite`・`scroll`、`SIGN_DIR`、看板の素材 12 種、Blender の `_image` |
| `1870246` | `signage.py`・`signs.py`（新規）、`blender_io.face_uvs`、テスト |
| `a19885f` | 共有の `pipeline.py`: `unlit_materials` と `build_world_manifest` からの呼び出し、テスト |
| `342e83f` | 共有の `materials.py`: `sprite` の素材は面に UV 0..1 をそのまま割り当てる、という注記（コメントだけ） |
| `e0ec5b9` | 最終レビューの修正: 流れる帯のテクスチャを継ぎ目でつながるように並べる（`strip_layout`）、電光掲示板のテクスチャを 8192 × 128 に、帯の縦横比を `STRIPS` から取る、テストの値を素材の定義から取る |

この報告と時間の記録は、このあとのコミットで加える。

## 共有のファイルの変更

- `materials.py`: `MaterialSpec` に欄 4 つ（既定値 None。既存の素材には影響しない）、`SIGN_DIR`、`MATERIALS` の末尾近く（`bldg_shutter` の後、`wa_paving` の前）に看板の素材 12 種、`make_blender_materials` から `_image`
- `pipeline.py`: `UNLIT` 定数、`unlit_materials`（`attach_lights` の前）、`build_world_manifest` で `vertex_colour_materials(doc)` の直後に `unlit_materials(doc)`
- `pyproject.toml`・`uv.lock`: `pillow>=12.3.0`
- `blender_io.py` の `face_uvs` は 1 行（`image` の素材も明示 UV を使う）

## 統合役に確かめてほしいこと

1. **ビルドの手順に看板のテクスチャを加える**: `make_blender_materials` はすべての素材を作るので、A1 のマージ後は、看板を置かないセクタのビルドにも `artifacts/asakusa01/signs/*.png` が要る。無ければ `FileNotFoundError`（実行するコマンドを示す）で止まる。統合役のビルドの前と、プロジェクトの `AGENTS.md` の「worktree では … surfaces で焼いてからビルドする」に `uv run python -m modeling.asakusa01.signs` を加えてほしい（`AGENTS.md` は A1 の持ち主のファイルではないので変えていない）
2. **マージのぶつかり（2026-10-11 05:40 の時点の各ブランチ）**: A0 とは重ならない。`materials.py` の `MATERIALS` は B1・C1 も同じ所（`bldg_shutter` の後）に素材を足しているので、文字の上でぶつかる（すべて残せばよい）。`pipeline.py` と `tests/test_pipeline.py` は C2 も変えている（`attach_drivers` とテストの末尾への追加）。`build_world_manifest` の呼び出しの並びとファイルの末尾がぶつかる見込み
3. **A2〜A4 が看板を置いた後の実機の確認**（撮影は V1・V3・V4）
   - UnlitMaterial の看板が昼の光で明るく見えるか（V1 の雷門の大提灯の帯、V3 の店の看板・LED 画面・電光掲示板、V4 の協賛ホロ）
   - LED 画面のコマ送り（UVAtlasAnimator のコマ 0 は左上。slum02 の実機と同じ並び）、電光掲示板と大提灯の帯が流れること、継ぎ目で文字が跳ばないこと
   - **電光掲示板の流れる速さ**: テクスチャを 8192 px に広げたため、`ticker` の `scroll`（0.04 U/秒）は高さ 0.24 m の帯で約 0.6 m/秒（試作の 2 倍）。速すぎれば `materials.py` の `scroll` を下げる
   - ホロ（Additive、ZWrite Off）が背後の物を隠さないこと。enum の値（`Opaque`・`Front`・`Off`）と、書き出した UV の V の向きは実機で初めて確かめられる
4. **Spec の改訂**（統合役が 11 章に記録する）: ホロは FresnelMaterial ではなく UnlitMaterial の Additive（6.5。型とメンバーを実機の Reflection で確かめ済みなのは UnlitMaterial のため）。`signage` セクタは作らない（6.3、#69 の決定）

## A2〜A4 が使う仕組み

- `signage.board(name, centre, width, height, yaw_deg, uv, material, depth=0.03)`: 正面が `yaw_deg`（北から時計回り）を向く板。正面から見て U が右、V が上
- `signage.ATLASES[...].cell_uv(index, inset)`: アトラスのセルの UV（`sign-boards` 4×16、`sign-blades` 8×2、`holo` 2×4）。カタログは `SHOP_NAMES`（40）・`BLADE_TEXTS`（16）・`HOLO_TEXTS`（6）
- `sprite` の素材（`ad_square_1`〜`3`、`ad_wide_1`〜`2`）は、面に UV (0, 0, 1, 1) をそのまま割り当てる（アニメーターが 1 コマに縮めてずらす）
- 流れる帯: `signage.strip_uv(length, height, TICKER_ASPECT)` で U の範囲を取る（電光掲示板の 1 回分は高さ × 64）。`signage.lantern_band(name, owner, sector, x, y_mid, z, radius, material)` は大提灯の胴に巻く帯（`meta["parent"] = owner`、縦横比は素材の画像から取る）
- `signage.holo_panel(name, centre, width, cell, yaw)`: `holo_text`（4:1）の板
- 看板の乱数は `signage.rng(owner)`（`{SEED}:signs:{owner}`）
- カタログに文を足したら、`uv run pytest -q tests/test_signs.py` で、フォントに無い字（豆腐）と、流れる帯の継ぎ目・描かれない文が無いことを確かめられる

## Plan・試作から変えたこと

- 試作から加えたこと（Plan の「決めたこと」）: 看板の素材が無いときは変換が何も変えない（試作は部品の無いスロットに空の `components` を足し、段階 4a の実機の版と食い違っていた）。フォントに無い字を描く前に拒む `check_glyphs`。スプライトのコマ割りを素材から取る `sprite_grid`。テスト 4 件
- 最終レビュー（opus、「修正すれば可」）の重要な指摘 1 件を直した: 流れる帯のテクスチャが継ぎ目でつながらず（雷門の帯は「…환영 ◆ 雷|雷門」、本堂の帯は「浅草|浅草寺」）、電光掲示板は 4096 px に文の 6 割しか入らず「本日の降水確率 12%」「N◎VA SKYTREE 展望台 営業中」が描かれていなかった。文を 1 回ずつ欠けずに並べ、余りを文の間に均等に配る `strip_layout` にし、電光掲示板のテクスチャを 8192 × 128 にした（文は 1 回、間 256 px）。大提灯の帯は間 78 px（雷門）・115 px（本堂）。LED の点の間隔は幅と高さを割り切る 4 px。継ぎ目のテストを追加
- 直さなかった軽微な指摘（利用者の方針で致命的なものだけ直す）: `MaterialSpec` の組み合わせの検査（`image` の素材の `tile`、`sprite` と `scroll` の併用）、アトラスのセルの間の余白（遠くでミップマップがにじむおそれ）、フォントの読み直し（ビルドの時間だけ）、電光掲示板の継ぎ目で「★」が 2 つ並ぶこと（カタログの文が「★」で始まり「★」で終わるため。欠けではない）

## 所要時間

着手 05:04、完了報告 05:45 ごろ（約 41 分）。内訳は `timing-A1.md`。
