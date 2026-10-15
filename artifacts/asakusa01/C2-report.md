# asakusa01 C2（Issue #80）段階 6 空の交通（波 1・仮の形）の報告

- 日付: 2026-10-11
- Issue: https://github.com/usaturn/create-reso-world/issues/80（親 #69）
- Spec: `docs/superpowers/specs/2026-10-10-asakusa01-nova-asakusa-design.md`（r3。5.1 の 2、6.3、6.5、6.7）
- Plan: `docs/superpowers/plans/2026-10-11-asakusa01-c2-sky-traffic.md`（文書ブランチ `docs/asakusa01-C2`。承認の内容は `23994f1`、completed は `ba0d12d`。push は未実施）
- コード: ワールドのローカル Git のブランチ `si/C2`（worktree `worlds/asakusa01-C2`、基点 `main` の `07f3665`）
- 範囲: 波 1（手続きで作る仮の形）。Meshy の形への差し替え（波 3、B3 待ち）は含めない。実機には触っていない

## 作った物（新しいセクタ `traffic`、12 オブジェクト）

| オブジェクト | 中身 | 駆動 | 三角形 |
|---|---|---|---|
| `skylane-tree-low` | スカイツリーの幹の周り、高さ 520m・半径 110m のエアバス（長さ 10m）16 台 | Spinner +16°/s | 768 |
| `skylane-tree-high` | 同じく高さ 800m・半径 80m の 12 台（展望台の間） | Spinner -20°/s | 576 |
| `skylane-ring-in` | 敷地を囲む周回（中心 X 0・Z -10）、半径 260m・高さ 100m のエアカー 20 台 | Spinner +5.5°/s | 3,840 |
| `skylane-ring-out` | 同じ中心の外側、半径 272m・高さ 106m の 20 台（逆回りで往復の流れ） | Spinner -5.3°/s | 3,840 |
| `drone-01`〜`-08` | LED の広告板を下げた広告ドローン。雷門の前 2、仲見世の上 3、宝蔵門の前 2、五重塔の東 1 | Wiggler | 192 × 8 |

- 列は 1 本で 1 メッシュ。スロットの原点を列の回転軸の上に置き、統合マニフェストでそのスロットに Spinner を付ける（Spec 6.5「大きな親スロットを Spinner で回す」）
- ドローンは 1 機で 1 メッシュ。スロットの原点はドローンの 1.2m 上の支点で、Wiggler が回転を揺らすとドローンが振り子のように漂う
- 駆動されるスロットは `managedFields` を `["position", "scale"]` にした（slum02 の教訓。回転を管理すると再 apply が収束しない）
- 「別の列が上空を横切る」は、Spinner が回転しかできないので敷地を囲む大きな周回にした。北の弧（Z 約 +250）が V2 で本堂の上・スカイツリーの手前の空（仰角約 23°）を、南の弧が V6 で対岸のスラムの上を横切る
- 素材は既存の物（`cam_body`・`bldg_glass`・`rail`・`led`・`led_amber`・`led_magenta`・`neon_red`）を使い回した。頂点色が無いので細分と AO の焼き込みは無い
- 当たり判定と照明は付けない

## 検証（worktree の中で実施）

| 項目 | 結果 |
|---|---|
| pytest | 102 件成功（基点の 90 件 + `tests/test_traffic.py` の 12 件） |
| ruff（`uvx ruff check --select F,E9 --line-length 120 modeling tests`） | 成功 |
| Blender のビルド（`traffic`） | 12 オブジェクト、10,560 三角形（細分の後も同じ。頂点色 0、AO 0） |
| export | 成功。警告は「More than 16 submeshes/draw sections」だけ（既存の overhead にも出ている） |
| 統合マニフェストの `resoloop validate`（オフライン） | ok、issues 0 件（スロット 282、コンポーネント 407） |
| 駆動の部品 | 列 4 本に `FrooxEngine.Spinner`、ドローン 8 機に `FrooxEngine.Wiggler`、どれも `managedFields` が `["position","scale"]` |
| 描画の数 | 素材のコンポーネント 36 → 36（共有）、MeshRenderer 120 → 132、素材の枠 383 → 433、メッシュ 120 → 132 |
| 構図の自己確認（Cycles、実機の確認ではない） | V6 で対岸のスラムの上を横切る列、V2 の望遠（画角 28°）でスカイツリーの幹を回る 2 本の列・周回のエアカー・宝蔵門の前のドローン、V2 で仲見世の上のドローン。画像は worktree の `artifacts/asakusa01/preview/c2-*.png` |

ほかの 8 セクタの束と .blend は、統合の基準（`worlds/asakusa01`、`main` の `07f3665` で段階 4a のときに作った物）から worktree に写して使った（元は読んだだけ）。

テストが確かめること: 機首が進む向きを向く、列が他のセクタの部品と 3m 以上離れる・列どうしが離れる、ドローンの揺れの届く範囲（支点から 1.92m）+ 0.5m の中に他のセクタの面が入らない・ドローンどうしが離れる、離隔の検査が建物を実際に見つける（空振りしない）、最も遠い乗り物が描画を確かめた最遠の目印（2000m）より内側（実際は約 1,511m）、予算（`traffic` 15,000 以下、スカイツリーの列 1,344 を backdrop と合わせて 5 万以下）、閉じた殻、駆動が全オブジェクトに 1 つずつ、駆動がスロットの回転を持ち `managedFields` を位置と大きさにする、統合で名前が変わったスロットのキーを駆動が狙う。

## 共有のファイルの変更（コミットを分けた）

| ファイル | 変更 | コミット |
|---|---|---|
| `modeling/asakusa01/sectors.py` | `SECTORS` と `_MODULES` の末尾に `"traffic"` | `0ade7e2` |
| `modeling/asakusa01/pipeline.py` | `from modeling.asakusa01.traffic import drivers as traffic_drivers`、関数 `attach_drivers`、`build_world_manifest` で `attach_lights` の次に `attach_drivers(children, traffic_drivers())` | `dba7387` |
| `tests/test_pipeline.py` | 自動のフィクスチャ `no_lights` に `monkeypatch.setattr(pipeline, "traffic_drivers", lambda: [])` の 1 行（フィクスチャの束に traffic のスロットが無いため） | `dba7387` |

`materials.py`・`layout.py`・`build.py` は変えていない。

## 統合と実機で確かめてほしいこと

1. **マージ**: `sectors.py` の `SECTORS`・`_MODULES` の末尾は B1・B2 なども足すので、全部を残す（`traffic` の位置は問わない）。`pipeline.py` は import 1 行・関数 1 つ・呼び出し 1 行。`tests/test_pipeline.py` のフィクスチャに他の子 Issue も行を足していたら、両方を残す
2. **型とメンバー（実機の Reflection）**: 名前と型は slum02 の Reflection のキャッシュ（2026-09-25 の実機の観測、`worlds/slum02/.resoloop/cache/reflection/a8174006…json`）で確かめた。`FrooxEngine.Wiggler` は `_target`（FieldDrive<floatQ>）・`_offset`（floatQ）・`_speed`・`_magnitude`・`_seed`（float3）、`FrooxEngine.Spinner` は `Range`・`_target`・`_offset`・`_speed`。diff の実機の検査でも通ることを確かめてほしい。未確認なのは `_magnitude` の単位（度の想定）と、宣言していない `_offset` の初期値（初回の apply の後にインスペクターで単位四元数か見てほしい）
3. **diff**: 追加だけなので削除の候補は 0 件の見込み。統合マニフェストで数えると、作成はスロット 13（`sector-traffic` と 12 オブジェクト）、コンポーネント 36（StaticMesh 12、MeshRenderer 12、Spinner 4、Wiggler 8）、メッシュの取り込み 12、テスト 1 件（`sector-traffic-exists`）。素材は既存のキーと同じなので新しい素材は作られない（`traffic` は統合の最後なので、共有の素材のスロットも動かない）
4. **もう一度の apply が 0 件**: 駆動されるスロットの回転を書き戻さないこと（`managedFields`）
5. **回転の向き**: エアカーとエアバスが機首から進むこと。逆なら `traffic.LANES` の速度の符号を 4 つとも反転する（テストは `geometry.rotate_y` の向き = 正の回転で +Z が +X へ向かう、を前提にしている）
6. **ドローンの揺れ**: ゆっくり漂うこと（`_magnitude` は度の想定で (8, 25, 8)、`_speed` (0.35, 0.25, 0.3)）。回り続けたり大きく振れたりすれば `traffic.WIGGLE_SPEED`・`WIGGLE_MAGNITUDE` を小さくする
7. **撮影する視点**: V2（本堂の上・スカイツリーの手前を横切る周回の列、宝蔵門の右肩より上でスカイツリーを回るエアバス、仲見世の上のドローン）、V6（対岸のスラムの上を横切る周回の列）、V1（雷門の前のドローン 2 機）、V4（宝蔵門の前のドローン 2 機）、V5（五重塔の東のドローン）、overview。レビューの Important 1 のとおり、1.4km 先のエアバスは V2 の標準の画角では長さ 4〜7px の点になる（Cycles の V2 でも点、望遠でようやく列と分かる）。列に見えなければ `traffic.airbus` を大きくするか、帯の素材の発光を強める（段階 7 の調整でもよい）。ドローンの揺れ（横に ±0.2m ほど）が小さすぎれば `WIGGLE_MAGNITUDE` か `HANG` を大きくする
8. **後の波とのぶつかり**: A2・A3・A4（看板・ホロ）をマージした後に `uv run pytest -q` を回すと、`test_drones_sway_clear_of_the_world_and_of_each_other` が新しいセクタの面も相手に確かめる。失敗したら `traffic.DRONES` の支点を動かす（C2 の持ち主のファイル）。C1 の遠景の作り込みの後は、`test_traffic_triangle_budget` が backdrop とスカイツリーの列の合計（5 万以下）を、`test_lanes_keep_clear_of_the_world` が新しい遠景との離隔を確かめる
9. **重さ**: MeshRenderer 12、素材の枠 50 が増える（段階 4a の最終レビューの M-6 の続き）

## 担当とは別のレビュー

Opus のサブエージェント（読み取り専用）。判定は **Ready**（Critical 0、Important 1、Minor 8。致命的な指摘なし）。兄弟ブランチ（A0・A1・B1・B2・C1）との統合をスクラッチで試して 141 件が成功し、ぶつかりは `sectors.py` の一覧の行だけだった。全文と担当の判定は `C2-review.md`。

- Important 1（1.4km 先のエアバスが V2 の標準の画角で 4〜7px）: 直さず、統合役の撮影で判断してもらう（上の 7）
- Minor 2（Wiggler は slum02 の Reflection のキャッシュにある）: Plan とこの報告の記述を直した
- Minor 8（波 3 の差し替えの形）: 下の「波 3 への申し送り」に書いた

### 残した軽微な指摘

- `attach_drivers` は木全体からスロットの名前で持ち主を探すので、前のセクタに同じ名前のスロットがあると、そちらに駆動が付く（今は全兄弟ブランチで衝突なし）
- 描画距離のテストは水平の距離で見ている（遠方のクリップは 3D の距離。今は斜めでも最大約 1.7km）
- `_sweep` の内径は頂点から取るので、実際より最大 0.16m 大きい（余裕は 3m）
- `_sphere_hits` は、支点が閉じた立体の中に丸ごと入った場合を見つけられない（8 機とも開けた場所）
- 予算のテストは細分の前の三角形で数える（traffic と遠景は頂点色を持たないので、今は前後で同じ）
- ドローンの揺れが小さい（±8° で横に ±0.17〜0.26m）

## 波 3 への申し送り

- 今は列 1 本が 1 メッシュなので、`VEHICLES` を Meshy の車に替えるだけだと、同じ車が 1 本に 12〜20 回複製される（Spec 6.6「同じ種類は同じメッシュを使い回す」に反し、1 体 1.5 万なら周回 1 本で 30 万三角形）。波 3 では、Spinner で回す親スロットの子に、1 つのメッシュを共有する車のスロットを並べる形と、車 1 体の三角形の削減量を Plan で決める
- 駆動（`traffic.drivers()`・`pipeline.attach_drivers`）とテストの離隔・機首の向きの考え方はそのまま使える

## 所要時間

`timing-C2.md` を参照。

---

# 波 3（Meshy の形への差し替え）の報告

- 日付: 2026-10-11
- Plan: `docs/superpowers/plans/2026-10-11-asakusa01-c2-meshy-traffic.md`（文書ブランチ `docs/asakusa01-C2`。承認の内容は `287f174`。push は未実施）
- コード: ワールドのローカル Git のブランチ `si/C2`（worktree `worlds/asakusa01-C2`、基点 `main` の `b0a0536`）。B4（#78）の 3 コミット（`4358d91` 値札のアトラス、`f363f25` Meshy の取り込み、`3ad5603` メッシュの共有）を取り込んである
- 範囲: 波 1 の列 4 本とドローン 8 機を、B3 の Meshy のエアカーとドローンに差し替えた。実機には触っていない

## 作った物（セクタ `traffic`、96 オブジェクト）

| オブジェクト | 中身 | 駆動 | 三角形 |
|---|---|---|---|
| `airlane-tree-low` とその子 `-00`〜`-15` | スカイツリーの幹の周り、高さ 520m・半径 110m に Meshy のエアカー 16 台（2 倍、長さ約 10m） | ハブに Spinner +16°/s | 400 × 16 |
| `airlane-tree-high` とその子 `-00`〜`-11` | 高さ 800m・半径 80m に 12 台（2 倍） | Spinner -20°/s | 400 × 12 |
| `airlane-ring-in` とその子 `-00`〜`-19` | 敷地を囲む周回（中心 X 0・Z -10）、半径 260m・高さ 100m に 20 台（等倍、長さ 5.06m） | Spinner +5.5°/s | 500 × 20 |
| `airlane-ring-out` とその子 `-00`〜`-19` | 半径 272m・高さ 106m に 20 台（逆回り） | Spinner -5.3°/s | 500 × 20 |
| `skydrone-01`〜`-08` と子 `-body`・`-panel` | 支点の 1.0m 下に Meshy のドローン（幅 1.57m）、その下に 16:9 の LED の板（1.0 × 0.5625m、`led`・`led_amber`・`led_magenta`）。位置は波 1 と同じ（雷門の前 2、仲見世の上 3、宝蔵門の前 2、五重塔の東 1） | 支点に Wiggler | 2,000 × 8 + 24 × 8 |

- ハブ（`airlane-*`・`skydrone-NN`）はメッシュの無いスロット（Blender の Empty）。車・本体・板はハブの子で、統合マニフェストの Spinner・Wiggler がハブを回すと一緒に回る。ハブの `managedFields` は `["position","scale"]`（波 1 と同じ）
- 車とドローンの本体は B4 と同じ `meta["meshy"]`（`asset`・`position`・`facing`・`scale`・`triangles`）。`build.py` が Meshy の物を取り込み、`triangles` が元（14,700）より少なければ Decimate で削った版を作る。同じ物・同じ削減量の複製は 1 つのメッシュを共有する
- 向き: 車の `facing` は進む向きの方位（B3 の物は前が -Z）。ドローンは 180°（前のカメラが南）
- 統合マニフェストでは、B4 の `share_meshes` が `traffic` でも働き（`SHARED_MESH_SECTORS` に `traffic` を足した）、`traffic` の StaticMesh は 84 → 4（スカイツリーの車・周回の車・ドローン・板）
- 当たり判定と照明は付けない。素材は板と吊り具に既存の `led`・`led_amber`・`led_magenta`・`rail`、Meshy の素材 2 つ（エアカー、ドローン。B3 の PBS）

## 検証（worktree の中で実施）

| 項目 | 結果 |
|---|---|
| pytest | 170 件成功（基点 168 + `test_meshy_bounds_turn_blenders_axes_into_resonites` + `test_the_world_manifest_shares_one_mesh_among_a_lanes_cars`。B4 の取り込みでは増減なし） |
| ruff（F・E9） | 成功 |
| Blender のビルド（`traffic`） | 96 オブジェクト、47,392 三角形（細分の後も同じ、頂点色 0）、Empty 12。削った版はエアカー 400・500、ドローン 2,000 で目標どおり |
| export | 成功、47,392 三角形。警告「More than 16 submeshes/draw sections: consider combining static meshes that share materials.」（描画の区切りが多いことへの助言。波 1 の overhead にも出ていた） |
| 統合マニフェストの `resoloop validate`（オフライン） | ok、issues 0 件。ほかの 10 セクタの束は `main` の checkout（波 2 のビルド）から写した |
| 交通の検査（スクリプト） | `sector-traffic` の直下はハブ 12 だけ（と素材の `Blender_Providers`）。各ハブに Spinner か Wiggler が 1 つ、`managedFields` は位置と大きさ。車は 16・12・20・20 台、ドローンの子は本体と板。書き出した四元数で局所の -Z を回した向きと進む向きの内積の最小が 1.0（全車が機首から進む）。車の MeshRenderer は削減量ごとに 1 つの StaticMesh、本体 8 機と板 8 枚もそれぞれ 1 つ |
| 構図の自己確認（Cycles、実機の確認ではない） | V1 で雷門の両脇の上に Meshy のドローン 2 機と LED の板。周回の車の望遠（画角 3°）で車輪を下にして東へ向かう車と、奥にスカイツリーの列の車。V2・V6 の標準の画角では車は点（波 1 と同じ）。画像は worktree の `artifacts/asakusa01/preview/c2w3-*.png` |

テストが確かめること（`tests/test_traffic.py` 14 件）: ハブだけが駆動され、ハブ以外の全オブジェクトがハブの子、車の前が進む向き、`meta.json` の外形の軸の入れ替え、列とほかのセクタの離隔・列どうしの離隔、ドローンの揺れの届く範囲（支点から 1.996m）+ 0.5m の中にほかのセクタの面が無い、描画を確かめた最遠の目印の内側、予算（`traffic` 5 万以下、スカイツリーの列を backdrop と合わせて 5 万以下）、板と代わりの箱が閉じた殻、駆動がハブの回転を持つ、統合で名前が変わったスロットを駆動が狙う、統合マニフェストで列の車が 1 つの StaticMesh を共有しハブに Spinner が残る。

## 三角形と描画の数

- `traffic`: 47,392（波 1 は 10,560、+36,832）。内訳は車 31,200、ドローン 16,000、板と吊り具 192
- 遠景（Spec 6.7 の 5 万以下）: backdrop 19,004 + スカイツリーの列 11,200 = 30,204
- 全体: 波 2 の 317,614 + 36,832 = 354,446（B4 の `props` を除く。Spec 6.7 は 60〜80 万）
- MeshRenderer 205 → 277（+72）、mesh の asset 205 → 197、テクスチャ 51 → 58（Meshy の 7 枚）

## 共有のファイルの変更（コミットを分けた）

| ファイル | 変更 | コミット |
|---|---|---|
| `modeling/asakusa01/build.py` | B4 の `place_meshy` の上に、`cut_mesh`（Decimate で削った版。物と削減量ごとに 1 つ）、`meta["empty"]` を Empty にする分岐、開き直しの検査を Empty を除いた数と比べる、レポートの `empties` | `03f4438` |
| `modeling/asakusa01/pipeline.py` | `SHARED_MESH_SECTORS` に `"traffic"`（とコメント） | `3f56075` |
| B4 の取り込み | `si/B4` の `f363f25`（と親の `4358d91`）・`3ad5603` をマージ | `9446e3a`・`b610b40` |

持ち主のファイル: `traffic.py`・`tests/test_traffic.py`（`68548b9`・`017d043`）。`sectors.py`・`materials.py`・`layout.py` は変えていない。

## 統合と実機で確かめてほしいこと

1. **マージの順**: B4（`si/B4`、**`83324c8` 以降**。`share_meshes` を同じセクタの中だけの共有に直したコミット）→ C2（`si/C2`）。C2 は B4 の `3ad5603` までを含むので、その後の B4 のコミットとだけ合わさる。最終レビューが試しに `main` + B4 `cb1d256` + C2 を合わせ、ぶつかりなし・pytest 185 件成功を確かめた（B4 の `09ca766` までだと `tests/test_props.py` が 1 件失敗する）。`pipeline.py` の `SHARED_MESH_SECTORS` で B4 の行とぶつかったら、`traffic` を残す（落ちると `test_the_world_manifest_shares_one_mesh_among_a_lanes_cars` が失敗する）。B4 が `SECTORS` の末尾に `props` を足しても、C2 は `SECTORS` を変えていないのでぶつからない
2. **ビルド**: worktree では `signs` を焼き直す（`4358d91` の値札のアトラスが増えた）。`traffic` をビルドし直す（ほかのセクタの組み立ては C2 では変わらない）
3. **diff の見込み**（波 2 の統合マニフェストの写しとの比較）: **削除 12 スロット**（波 1 の `skylane-tree-low`・`-tree-high`・`-ring-in`・`-ring-out`、`drone-01`〜`-08`。その StaticMesh・MeshRenderer 各 12、Spinner 4、Wiggler 8、mesh の asset 12）。`--prune` の前に、この 12 個だけであることを確かめてほしい。作成はスロット 106（オブジェクト 96、素材とテクスチャの提供元 10）、コンポーネント 109（MeshRenderer 84、StaticMesh 4、StaticTexture2D 7、PBS_Metallic 2、Spinner 4、Wiggler 8）、取り込み 11（メッシュ 4、テクスチャ 7）。既存の素材の提供元は動かない（`led` などは前のセクタが持つ）
4. **もう一度の apply が 0 件**: ハブの回転を書き戻さないこと。車・本体・板の回転は固定（ハブの子なので管理してよい）
5. **共有のメッシュ**: 実機で、同じ列の車が 1 つの StaticMesh を参照していること（インスペクターで 2 台の MeshRenderer の Mesh）
6. **見た目**: Meshy の車は暗い灰色のスポーツカー型（車輪あり、B3 の K-19）。昼の空では周回の車は下から暗い影に見える。スカイツリーの列は V2 の標準の画角では点のまま（波 1 と同じ。段階 7 で望遠の撮影を基準に見直す）。ドローンが Meshy の形と板で漂い、建物や看板に触れないこと
7. **撮影する視点**: V1（雷門の前のドローン 2 機）、V4（宝蔵門の前の 2 機）、V5（五重塔の東の 1 機）、V2（仲見世の上のドローン、北の空を横切る周回の列）、V6（対岸のスラムの上の周回の列）、スカイツリーへの望遠（`qa/wave1-skytree-tele.jpg` と同じ構図）
8. **重さ**: MeshRenderer が 72 増える（車 68 台と本体・板。メッシュは共有でも描画は 1 台ずつ）。export の警告のとおり描画の区切りが多いので、重いと感じたら段階 7 で台数を減らすか、遠い列だけ 1 メッシュにまとめる案を検討する

## 担当とは別のレビュー

- 各 Task のレビュー（sonnet）: Task 1・2・3 とも承認（Critical・Important 0）
- 最終レビュー（Opus のサブエージェント、読み取りだけ）: **マージ可**（Critical 0、Important 0、Minor 3。条件は上の 1 のマージの順）。全文と担当の判定は `C2-review-w3.md`
- Minor の扱い: Empty の分岐の名前の重複の検査は直さない（今は重複なし。起きれば統合マニフェストを作るときに止まる）。報告への追記（上の 1）は反映した。B4 の `tests/test_props.py` の `HANGING_PREFIX` の `"drone-"` は C2 の改名でドローンを検査しなくなる（C2 のドローンの離隔のテストが props も相手に検査するので穴は無い）ので、#78 に知らせた

## 所要時間

`timing-C2.md` の「波 3」を参照。
