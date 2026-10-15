# asakusa01 波 1 の統合の報告（#69 統合役）

- 日付: 2026-10-11（15:20〜 JST）
- Plan: `docs/superpowers/plans/2026-10-11-asakusa01-wave1-integration.md`（create-reso-world の `docs/asakusa01-nova-asakusa`、`abd401e`。SDD の形でレビュー）
- Spec: `docs/superpowers/specs/2026-10-10-asakusa01-nova-asakusa-design.md`（r4 `1c6e3a9`・`ddaee5c`）
- Issue: https://github.com/usaturn/create-reso-world/issues/69（子 Issue #70・#71・#75・#76・#77・#79・#80）
- 接続先: `ws://localhost:65098/`（段階 1 からのセッション「アサクサ01」。所有ルート `Asakusa01_Asakusa` は `Reso_381E`）
- ResoLoop: 0.1.0-preview.17.fork.20261009.g84c7932、Blender 5.0.1

## マージ

ワールドのローカル Git の `main` に、`07f3665`（段階 4a）から次の順でマージした（`--no-ff`）。各マージの差分は、新しいレビュー役（sonnet）が Task のレビュー（仕様の適合と品質）として確かめ、すべて承認（Critical・Important 0）。

| Task | 子 Issue | ブランチの先頭 | マージ | ぶつかり | pytest |
|---|---|---|---|---|---|
| 1 | A0 #70 4a の最終レビューの残り | `f96ae07` | `05c22ed` | なし | 93 |
| 2 | A1 #71 文字の仕組み | `53c3296` | `670f210`、`50fd8d2`（`AGENTS.md` に看板の焼き込み） | なし | 106 |
| 3 | B1 #75 縁日の屋台 `fair` | `c95772f` | `e4b5b7c` | なし（`materials.py` は自動） | 111 |
| 4 | B2 #76 河渡連合の詰所 `plaza` | `3ada119` | `66737cf` | `layout.py`（`build_layout` の返り値）、`sectors.py`（一覧の末尾） | 119 |
| 5 | B3 #77 Meshy の 20 種 | `641e1b5` | `8d4073a` | なし | 119 |
| 6 | C1 #79 遠景（波 1） | `f4a635a` | `041bb87` | `materials.py`（A1 の看板の素材と `far_*` が同じ位置） | 136 |
| 7 | C2 #80 空の交通（波 1） | `7c55bd8` | `c295dde` | `sectors.py`（一覧の末尾） | 148 |

ぶつかりは、どれも両方の行をマージの順で残して解いた。ruff（F・E9）は毎回成功。文書ブランチ `docs/asakusa01-A0`〜`-C2` は `docs/asakusa01-nova-asakusa` にマージした（`a32d0a4`、push なし・公開未実施）。

## ビルド（オフライン）

テクスチャ 30 枚・看板 11 枚を焼き、11 セクタをビルドして export、統合マニフェストを作って validate（issues 0）。

| セクタ | オブジェクト | 三角形（細分の後） |
|---|---|---|
| riverside | 6 | 1,144 |
| backdrop | 14 | 18,884 |
| gate | 6 | 15,526 |
| hozomon | 6 | 32,210 |
| hondo | 5 | 36,674 |
| precinct | 3 | 35,792 |
| nakamise | 44 | 88,988 |
| overhead | 36 | 36,816 |
| fair | 10 | 16,708 |
| plaza | 6 | 8,164 |
| traffic | 12 | 10,560 |
| 計 | 148 | 301,466 |

統合マニフェスト: メッシュ 148、テクスチャ 30、当たり判定 77、照明 11、PBS_Metallic 25、PBS_VertexColorMetallic 19、Spinner 4、Wiggler 8、UnlitMaterial 0（A1 は看板を置かない）。値はすべて子 Issue の報告と一致した。

## 実機

- 実機に触る前の確認: 段階 4a の統合マニフェストの写し（`artifacts/asakusa01/stage4a-content/`）で diff を取り、変更 0 件（no-op 779）。ワールドは段階 4a のままだった
- diff: 作成 300（メッシュの取り込み 124 = A0 の頂点色 89 + 新しい物 28 + 遠景 7、テクスチャ 12、当たり判定 11 など）、更新 9（照明 `light-nakamise-e3`・`-e4` の位置、遠景の描画 7）、削除 1
- 削除の候補: 遠景の旧 `slum` の素材のスロット `provider_mat_material_Asakusa01_slum_0f4f5a32`（`Reso_386F`。子なし、部品は PBS_Metallic 1 つ、新しいマニフェストからは参照なし）。inspect で確かめてから `--prune`。C1 の見込み（「スロットは消えない」）とは違い、素材のスロットごと消えた
- apply: スロット作成 64・更新 2・削除 1、コンポーネント追加 100・更新 103、取り込み 136
- もう一度の apply は書き込み 0 件、その後の diff も 0 件（no-op 981）、`resoloop test` 13/13 成功
- 駆動: `skylane-tree-low` の Spinner は `_speed` (0, 16, 0) で、方位が増える向き（+Z が +X へ）に毎秒 15〜17° 回る。C2 の前提どおり、乗り物は機首から進む。`drone-01` の Wiggler は `_offset` が単位四元数、`_magnitude` (8, 25, 8)（度）で、ドローンは約 19° 揺れている
- 統合マニフェストと束の写し: `artifacts/asakusa01/wave1-content/`（波 2 の「実機に触る前の確認」では、この中の `asakusa01.json` で diff を取る。`wave1-capture.json` は撮影用のカメラを足した写しなので使わない）

## 撮影

`qa/wave1-*.jpg` の 16 枚（V1〜V7・overview・alley・cross と、子 Issue が頼んだ plaza-west・plaza-front・fair-north・skytree-tele・levee-east・levee-west）。撮影用のカメラは `content/asakusa01/wave1-capture.json`（統合マニフェストの写し）に足した。

| 確かめたこと | 結果 |
|---|---|
| A0 照明・ケーブルの束 | 照明 e3・e4 の位置は diff の更新で確かめた。alley で束のブラケットが別々の列に付いている |
| B1 屋台 | V5・fair-north で、参道の両側の屋台の LED の線と提灯が昼に見える。青いシートは浮いていない |
| B2 詰所 | plaza-front で、提灯と板の代紋が読める。赤い LED・スキャナーのシアンが見える。plaza-west で、西の隙間に外周のビルの部品との干渉は見えない |
| C1 遠景 | V6 で対岸のスラムとネオン、V7 でトーキョー・タワーの抜け、overview で外装の窓の帯 |
| C2 空の交通 | V1・V4 で門の前のドローン、V2 で仲見世の上のドローン。skytree-tele でスカイツリーを回るエアバスの輪。V6・V7・levee で周回の列 |

## 判断（台帳 `wave1-sdd-ledger.md` から）

- マージとぶつかりの解消は controller が行い、各マージの差分は新しいレビュー役（sonnet）がレビューした。子 Issue の担当のセッションは終わっているため
- Task のレビューは、次のマージと並行して裏で走らせた（レビュー役はレビュー対象のコミットを `git show` で読む）
- C1（#79）・C2（#80）は後の波があるので開けておく。A0・A1・B1・B2・B3 は波 1 の反映で閉じる
- V2 で `skylane-ring-in` の北の弧がスカイツリーの前を横切るのは受け入れる。動く交通は一時的で、V2 の楔は静的な遠景の箱と屋上の設備が対象（Spec r4 の 6）
- スカイツリーを回るエアバスは、V2 の標準の画角では点にしか見えない（C2 の Important 1）。大きさか発光は段階 7 で、`qa/wave1-skytree-tele.jpg` を基準に見直す（Spec r4 の 5）
- 最終レビューの指摘は記録だけの修正なので、controller が直して範囲を絞った再レビューにかけた
- 最終レビューの m-1（B2 の車の置き場所の中に視線の検査の視点がある）は、今の `main` には害が無いので B4（#78）への申し送りにした

## 最終レビュー

opus、判定は **With fixes**（コードの修正は不要）。全文は `wave1-final-review.md`。

| 指摘 | 対応 |
|---|---|
| I-1 Task 10 の判断 2 つが、波 2・段階 7 の担当が読む所に無い | Spec r4 の 5・6 に追記（`ddaee5c`）、この報告、#79・#80 のコメント |
| I-2 波 1 の統合マニフェストの写しと、ワールドの保存の記録が無い | `artifacts/asakusa01/wave1-content/` に写した。保存は利用者に依頼し、済んだら #69 に記録する |
| m-1 B2 の車の置き場所の中に視点 (-20, 目, -5) がある。B4 が車を layout の塊にするとビルドが止まる | B4（#78）への申し送り（下） |
| m-2 Spec の「状態」の行に r4 が無い | 状態の行に r4 と根拠を追記。1・3・4・5 は #69 で利用者が決めたこと、2・6・7 は利用者の確認待ち |
| m-3 `signage.py`・`signs.py` のカタログが波 2 で事実上の共有のファイルになる | プロジェクトの `AGENTS.md` に、既存の項目の順と中身を変えず末尾か別のリストに足す約束を追加 |

先送りの軽微な指摘（Task のレビューの Minor 8 件）は、最終レビューがすべて「後でよい」か「不要」と選別した。

## 波 2 への申し送り

### 全員

- 基点は `main`（波 1 の統合後）。worktree では `uv sync` の後に `surfaces` と `signs` の両方を焼いてからビルドする（`AGENTS.md`）
- ぶつかりやすい所: `sectors.py` の一覧の末尾、`materials.py` の `MATERIALS`、`signage.py`・`signs.py` のカタログ（`AGENTS.md`）、`pipeline.py`・`layout.py`・`build.py`（B4）
- オブジェクトの名前は全セクタで一意。layout の塊の id と同じ名前を付けない（`tests/test_sectors.py`）。新しい塊は、どこかのセクタでちょうど 1 回作る
- 照明は 11/12 灯（足せるのは 1 灯）。三角形は全体で 301,466（Spec 6.7 は 60〜80 万）、遠景はスカイツリーの列と合わせて 20,228/50,000
- 看板の素材（`image`）は明示の UV が要る（`signage.board`・`arc_band`）。UV が無い面は 1m ごとにテクスチャが繰り返す
- 波 2 は UnlitMaterial・AtlasInfo・UVAtlasAnimator・TimeIntDriver・Panner2D を実機に入れる最初の回。統合役は最初の反映で、コマ送りと流れる文字の素材を 1 つずつ inspect し、再 apply が 0 件で収束することを確かめる
- 素材をどの物も使わなくなると、その素材のスロットが削除の候補に出る。`--prune` の前に inspect する

### A2・A3・A4（看板）

- 店の区画は `nakamise.shop_row(m, bays)` を使う。試作の `b-nakamise.diff` は `bays` の行が入っているので、そのまま当てない
- ドローンの離隔のテスト（`tests/test_traffic.py`）は全セクタの部品を相手にする。雷門の前の `drone-01`・`-02`、宝蔵門の前の `drone-06`・`-07` の近くに看板やホロを置くと失敗することがある。まず自分の看板を動かす。`traffic.DRONES` を動かすなら別のコミットにして #80 に知らせる
- 塊 `gate-hozomon` の id を変えない（`layout.skytree_limit` が探す）
- A3: 広場の案内のホロは `gate` セクタに置く（`plaza` セクタではない）
- 区画: 袖看板 16/16（満杯）、店名 40/64、ホロ 6/8

### C1 の波 2（巨大 LED 広告）

- 広告は `backdrop` セクタに作る。V2・V7 のテストと遠景の予算のテストは `backdrop` の部品だけを見る
- `tests/test_backdrop.py` の名前の型 `PART` に広告の接尾辞を足す（足さないと広告の部品が検査されない）
- V2 の楔は静的な箱が対象で、交通の横切りは受け入れ済み。`led` の素材は変えない

### C3（川の広告）

- コマ送りの画像は、画像ごとにコマの並びを 1 つにする（`signs.sprite_grid`）。素材は新しいキー

### B4（Meshy の配置、波 3）

- 黒塗りの車を layout の塊（当たり判定）にするなら、先に視点 (-20, 目, -5)（`layout.py` の `_viewpoints`）を置き場所 `parking-kawato` の外（例 (-13, 目, -5)）へ移し、`tests/test_plaza.py` の置き場所のテストを車自身の当たり判定を除いて確かめる形に変える（最終レビュー m-1）
- 屋台の上の物を layout の塊にすると `test_fair.py` が失敗する。歩ける当たり判定を足すなら、`test_fair.py` と `test_layout.py` の `WALKABLE` を両方直す
- Meshy の物は `build.py` で append する。開き直しの件数の検査と全体の予算（`meta.json` の `triangles`）では別に数える
- 同じ種類を使い回すには、統合マニフェストで MeshRenderer の `Mesh` を 1 つの StaticMesh に向ける工程が `pipeline.py` に要る。C2 の波 3 も使うので、交通の列にも使える形で作る

### C2 の波 3

- Meshy のエアカー（14,700 三角形）を列のまま 40 台並べると約 59 万三角形。スカイツリーの列は遠景の予算 5 万に数えるので、大きく削るか形を分ける

## 片付け

- worktree `worlds/asakusa01-<ID>`（7 個）と `.worktrees/asakusa01-<ID>`（7 個）、ブランチ `si/<ID>`・`docs/asakusa01-<ID>`（14 本）を片付けた。どれもマージ済みを確かめてから消した
- worktree にだけあった構図の画像（`preview/`）と子 Issue の SDD の作業領域は `artifacts/asakusa01/si-archive/<ID>/` に、Task のレビュー 7 件は `si-archive/wave1-reviews/` に写した（Git の対象外）
- Meshy の原本 `worlds/asakusa01-meshy/` は残した

## ワールドの保存

- 依頼: 2026-10-11（波 1 の反映の後）。保存が済んだら、ここに時刻を書き、#69 の段階 2b・3・4a と波 1 の「ワールドの保存」にチェックを入れる
- 保存の完了: 2026-10-11 16:21 JST に利用者から「保存済」と連絡（段階 2b・3・4a と波 1）。保存後の diff は変更 0 件（no-op 981）

## 利用者の確認

- ワールドの保存（段階 2b・3・4a と波 1）: 済み（上の「ワールドの保存」）
- 2026-10-11 に利用者が「いったん全部OKとします」と回答。B1・B2 の歩行の確認と、Spec r4 の確認（2・6・7 と 5 の後半を含む。承認したのは `664f848` の内容、記録は `335566a`）を済みとした

## 所要時間

`timing.md` の「波 1 の統合」の表を参照。状態の確認と #69 の更新 約 11 分、Plan と台帳 約 5 分、マージ 7 件 約 5 分（レビューは並行）、ビルド 約 3 分、実機の反映 約 3 分、撮影 約 3 分、最終レビュー 約 16 分（記録・片付けと並行）。
