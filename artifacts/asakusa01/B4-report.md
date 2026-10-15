# asakusa01 B4（#78）段階 5 Meshy の物の配置 報告

- Issue: https://github.com/usaturn/create-reso-world/issues/78（親 #69）
- ブランチ: ワールドのローカル Git の `si/B4`（worktree `worlds/asakusa01-B4`、基点 `main` の `b0a0536`）。統合役のマージ待ち。実機には触っていない
- Plan: `docs/superpowers/plans/2026-10-11-asakusa01-b4-meshy-props.md`（create-reso-world の `docs/asakusa01-B4`。push・PR なし、公開未実施）。決めたことは 1〜20
- 時間: `artifacts/asakusa01/timing-B4.md`

## コミット

| コミット | 内容 | 共有のファイル |
|---|---|---|
| `4358d91` | ホロの値札のアトラス `holo-prices`・カタログ `PRICE_TAGS`/`PRICE_NOTE`・素材 `holo_price` | `signage.py`・`signs.py`・`materials.py`（どれも末尾に追加） |
| `f363f25` | `build.py` が `meta["meshy"]` の assembly に Meshy の物を置く、`resource_report` が Meshy の三角形を数える | `build.py`・`sectors.py`（`resource_report`）・`blender_io.py` |
| `3ad5603` | 統合マニフェストで同じ形のメッシュを 1 つの StaticMesh にする（`share_meshes`） | `pipeline.py` |
| `b9f6e46` | セクタ `props`（`props.py`）とテスト 14 件 | `sectors.py`（`SECTORS`・`_MODULES` の末尾に `props`） |
| `09ca766` | 床置きの物の部屋と当たり判定（`PROP_ROOMS`）、視点 (-20, 目, -5) → (-13, 目, -5) | `layout.py`、`tests/test_plaza.py` |
| `83324c8` | レビューの修正: メッシュの共有を同じセクタの中だけに、ドローンの離隔を支点の位置で比べる | `pipeline.py` |

どのコミットでも pytest と ruff が通る順にしてある（168 → 168 → 168 → 182 → 182 → 183）。報告と時間の記録は最後のコミット。

## 置いた物

Meshy の物 38 体・18 種と、作った物 14（値札 6・仕切り 8）。ドローンとエアカーは C2 の波 3。

| 場所 | 物 |
|---|---|
| 雷門の南の区画（格子の奥の台座） | 風神（東）・雷神（西）、1.3 倍、通りを向く |
| 仲見世の開いた店の台（店名で選ぶ） | 雷おこしの陳列 5（雷おこし・せんべい・雷おこし本舗）、人形焼の陳列 2、木刀の立て 3（電脳木刀・CYBER KATANA）、お面の陳列 2（義体面・お面）、招き猫 4（招き猫・欢迎光临・PACHI-SOUVENIR）、門松 2（門松） |
| 仲見世の台の後ろ | 売り子ドロイド 3（人形焼・CYBER KATANA・人形焼本舗） |
| 仲見世の商品の上・店の間 | ホロの値札 18 枚（店の棟ごとに 1 オブジェクト、6 棟）、障子の仕切り（隣り合う 2 店が開いている所、8 棟） |
| 屋台 | 射的の景品棚、金魚すくいの水槽、ジャンクの山、調理機材 3（たこ焼・焼そば・いか焼）、お面の陳列（お面の屋台の奥） |
| 広場・雷門通り（当たり判定あり） | 黒塗りの車（詰所の前の置き場所、東向き）、人力車 2（広場の東、南向き）、客引きドロイド 1（人力車の脇、南西向き）、門松 2（詰所の入口の両脇） |
| 境内（当たり判定あり） | 常香炉（参道の中央）、おみくじ機（本堂の階段の東） |

## テストと静的検査

- `uv run pytest -q`: 183 passed（`main` の 168 件 + `tests/test_props.py` の 15 件）
- `uvx ruff check --select F,E9 --line-length 120 modeling tests`: All checks passed!
- 足したテストが守る誤り（計画づくりで、誤りを入れると落ちることを確かめた）: Blender の回転の符号、売り子を台の前に出す、共有の工程を外す、法線・接線も比べる、全セクタを共有の対象にする、セクタをまたいで共有する、値札を商品に埋める、屋台の物を奥の壁に食い込ませる
- 既存のテストが `props` も検査する: A3 の浮いたホロの離隔、C1 の巨大広告の視線（視点の移動の後も通る）、C2 のドローンと列の離隔、名前の一意、塊がちょうど 1 回作られる、全視線、出現点からの歩行（B1 のテストを含む）

## ビルド（worktree の中、オフライン）

- 既存の 11 セクタの組み立ては `main` と同じ（全オブジェクトの部品と meta のハッシュで比較）。`props` だけをビルドし、ほかは `main` の波 2 の export を使った
- `props`: 52 オブジェクト、三角形 314,818（細分の後 315,154）、頂点色 8・AO 8/8。ビルド約 8 秒、export 約 3 分（`--preserve-hierarchy --pack-pbr`、成功。バンドル約 274MB）
- 統合マニフェスト: `resoloop validate` は ok・issues 0。mesh 237・texture 111。Meshy の物 38 体のうち 20 体が最初のコピーの StaticMesh を使う（StaticMesh を持つ Meshy の物は 18 = 種類の数）
- 波 2 の統合マニフェストの写し（`wave2-content/asakusa01.json`）との差: スロットの追加 141（`sector-props` とその下、当たり判定 8）、削除 0、既存のスロットの変更 0、asset の追加 92、カメラは同じ、テストの追加 `sector-props-exists`
- 三角形の合計: 波 2 の 317,614 + 315,154 = 632,768（Spec 6.7 は 60〜80 万）。`props` の予算はテストで 32 万以下
- 照明は足していない（11/12 のまま）

## 共有のファイルの変更

- `sectors.py`: `SECTORS`・`_MODULES` の末尾に `props`。`resource_report` は `meta["meshy"]` の assembly の三角形に meta の値を数える
- `materials.py`: `MATERIALS` の末尾に `holo_price`（UnlitMaterial の Additive、新しいキー）
- `pipeline.py`: `SHARED_MESH_SECTORS = ("props",)`・`share_meshes`（同じセクタの中だけで共有）。`build_world_manifest` で 1 行呼ぶ
- `layout.py`: `KERB_CAR`・`PROP_ROOMS`・`_prop_rooms`（塊 8 つ、`sector="props"`）、視点の移動 1 つ
- `build.py`: `MESHY_DIR`・`place_meshy`、`write_scene` の分岐（Meshy の物は頂点色と AO を付けない）
- カタログ: `signage.ATLASES` の末尾に `holo-prices`、`PRICE_TAGS`・`PRICE_NOTE` を新しく、`signs.textures()` に 1 行。既存の項目の順と中身は変えていない
- `blender_io.py`: `facing_to_blender_z`（純粋な関数）
- `tests/test_plaza.py`（B2 のテスト）: 置き場所のテストで、黒塗りの車自身の当たり判定を除き、それが置き場所の中にあることを確かめる（波 1 の申し送り）

## 統合と実機で確かめてほしいこと（統合役へ）

1. **マージ**: ぶつかりそうなのは `sectors.py` の末尾（C2 の波 3 が触るなら）と `pipeline.py` の `SHARED_MESH_SECTORS`（C2 が `"traffic"` を足す）。マージ後に `uv run python -m modeling.asakusa01.signs`（値札の画像 `holo-prices.png` が増えて 22 枚）を焼いてから、どのセクタもビルドする（看板の画像が無いとビルドが止まる）
2. **ビルド**: 既存の 11 セクタの組み立ては変わらないので、ビルドは `props` だけでよい（C2 の波 3 が `traffic` を変えるなら `traffic` も）。`props` の export は約 3 分
3. **実機の diff**: 期待は追加だけ（スロット約 141、うち当たり判定 8、MeshRenderer 52・StaticMesh 32・PBS_Metallic 18・StaticTexture2D 60・UnlitMaterial 1 と、共有の素材の再利用）、削除 0、既存のスロットの変更 0。Meshy の物のテクスチャ（2048px の彫像・人型・乗り物を含む）の取り込みに時間がかかる見込み
4. **共有した StaticMesh**: 20 体の MeshRenderer が別のスロットの StaticMesh を参照する。実機の Reflection の検査を通るか、もう一度の apply が 0 件で収束するか、見た目が欠けないかを確かめる。StaticMesh は同じ種類の最初のコピー（スロットの並び順で最初）にあるので、インスペクターでそのスロットを消すと同じ種類がすべて消える。並びの前に同じ種類を足すと StaticMesh を持つスロットが移り、prune の候補が出る（レビューの Minor 3。今は直さない）
5. **向き**: 風神が東・雷神が西で通りを向く、人力車の轅が南、黒塗りの車が東、客引きが南西（広場の中央）、店の商品と売り子が通りを向く。逆なら `blender_io.facing_to_blender_z` の符号を疑う（テストは箱の向きと一致することを確かめている）
6. **値札**: 加算のホロで、昼の光で読めるか。小さい（0.44 × 0.11m）ので、通りの中央からの見え方を見る
7. **売り子ドロイド**: 台の後ろに立ち、背中の 0.2m ほどが暗い棚の箱に入っている（Plan の決めたこと 7）。通りから不自然でないか
8. **小さい陳列**: 人形焼の陳列（高さ 0.28m）と雷おこしの陳列（0.38m）は台の奥行きに合わせて小さい。物足りなければ段階 7 で数や置き方を見直す
9. **撮影する視点**: V1（雷門の風神・雷神、広場の人力車・客引き）、V3・V4（仲見世の商品・売り子・値札）、V5（境内の常香炉・屋台の物）、詰所の前（黒塗りの車・門松。例: (-19.9, 1.8, -8.5) から北）、広場の東（人力車。例: (4, 2.6, -3.5) から北東）、仲見世の店先の近景（例: (1.2, 1.6, 64.0) から e3 の人形焼本舗）
10. **Spec 11 章へ**（統合役が記録）: 新しいセクタ `props` の中身、客引きを 1 体にしたこと、詰所の門松の追加、風神・雷神を南の区画に置いたこと（眼は光らない、B3 の K-18 のまま）、色違いを使っていないこと、視点の移動、`share_meshes` の工程、値札と仕切りを持ち主（店の棟）の子にしていないこと（Spec 6.2 と違う。`props` の物はほかのセクタの子にできないため。Plan の決めたこと 17）
11. **古い docstring**: `precinct.py` の冒頭は「段階 5 で屋台・常香炉・おみくじ機を `precinct` に足す」のまま（実際は屋台が `fair`、常香炉とおみくじ機が `props`）。持ち主のファイルではないので直していない

## 担当とは別のレビュー

サブエージェント（general-purpose、読み取りだけ、約 10 分）が `git diff main..si/B4` をレビューした。総合判定は **Ready**（Critical 0、Important 0、Minor 4）。

- 確かめた内容: pytest 182 件・ruff・オフラインの validate、Meshy の物 38 体の export 後のスロットの位置・回転・拡大率が `meta["meshy"]` と 4e-6 以内で一致、共有した 20 体の法線の差 0・接線の差 2e-7 以下、既存の 12 のビルド対象の組み立てが `main` と一致、波 2 の統合マニフェストとの差が追加だけ、`place_meshy` の名前の衝突の扱い、規約（Pillow・名前・カタログ・テストの採用基準）
- Minor 1（直した、`83324c8`）: `share_meshes` がセクタをまたいで最初のコピーを探していた。C2 が `traffic` を足すと、`props` のコピーが `traffic` の StaticMesh を指しうる（実データでは同じ形の物が無いので壊れないが、fixture のテストは落ちる）。キーを (セクタ, 形) にし、既定のセクタを呼び出しのたびに読むようにした。テストを 1 件足した
- Minor 2（直した、`83324c8`）: 離隔のテストがドローンの部品をローカル座標のまま比べていた。支点の位置へ動かしてから比べる（props はドローンから 5cm 以上離れている。実際の離隔は `test_traffic` も検査している）
- Minor 3（記録だけ）: 共有した StaticMesh は同じ種類の最初のコピーのスロットにある（上の「統合と実機で確かめてほしいこと」4）
- Minor 4（記録だけ）: 値札・仕切りを店の棟の子にしていない点と、`precinct.py` の古い docstring を、上の 10・11 に書いた

## 所要時間

`timing-B4.md` を参照。
