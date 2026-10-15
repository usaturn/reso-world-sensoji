# 波 1 の統合の最終レビュー（07f3665..c295dde と実機の結果）

レビュー役: Claude Opus 5.5（読み取りのみ。作業ツリー・index・ブランチは変えていない）。2026-10-11 15:50〜16:06 JST。

## 良い点

- **マージで失われた作業は無い。** 7 つのマージの第 2 親は、各子 Issue の完了報告にある先頭（A0 `f96ae07`、A1 `53c3296`、B1 `c95772f`、B2 `3ada119`、B3 `641e1b5`、C1 `f4a635a`、C2 `7c55bd8`）とすべて一致する。Task ごとのレビューが `git diff <merge>^2 <merge>` で、各ブランチの行が失われていないことを確かめている。ぶつかりも、マージの順で両方の行を残して解いている。
- **共有のファイルの変更は小さい。** `build.py` は種の切り替えの 3 行だけ。`sectors.py` は一覧の末尾。`pipeline.py` は `build_world_manifest` に 2 行（`attach_lights` の後に `attach_drivers`、`vertex_colour_materials` の後に `unlit_materials`）で、どちらの前提も満たす。`layout.py` は B1・B2・C1 の節が分かれ、`build_layout` で `masses = _site_masses() + _fair_stalls()` と `_backdrop(far_clip, masses)` が合わさっている。
- **実機の結果は Plan の見込みと一致した。** オブジェクト 148、細分の後の三角形 301,466（セクタごとの値もすべて一致）、メッシュ 148、テクスチャ 30、当たり判定 77、照明 11、Spinner 4、Wiggler 8。触る前の diff は 0 件。削除の候補 1 件は `--prune` の前に inspect で中身を確かめている。再 apply は書き込み 0 件、その後の diff も 0 件（no-op 981）、`resoloop test` は 13/13 で成功した。駆動も実機で確かめ、C2 の未確認 2 点（`_offset` の初期値、`_magnitude` の単位）と機首の向きが解決した。
- **セクタをまたぐ検査が、統合後の世界全体に対して実行されている。** 名前の一意（`BUILD_TARGETS` 全体）、頂点色の種の一意、全ての塊がちょうど 1 回作られること、仮置きの名前の禁止、ドローンと列と世界全体の離隔（A0 の束と C1 の遠景を実際に含む）、遠景とスカイツリーの列を合わせた予算、ケーブルと gate・hozomon の部品の離隔（波 2 の看板も対象になる）、B2 の詰所と隣のセクタの部品の離隔。
- 自分でも確かめた: 統合マニフェストのスロット 332 のうちキーの重複は 0、名前の重複は `Blender_Providers`（9 個）だけ。`MATERIALS` は 62 キーで、辞書のリテラルでの重複による上書きは無い。`SURFACES` は C1 が末尾に足しただけ。塊 61・当たり判定 77 の id も重複しない。`test_fair`・`test_plaza`・`test_traffic`・`test_vcolor`・`test_sectors`・`test_layout` の 56 件は今の作業ツリーで成功した。
- Spec 11 章の r4 の 1〜7 は、マージした内容（`KAWATO_POST`・`KAWATO_PARKING`、`fair`/`stalls.py`、`ul_` キー、`managedFields`、B3 の K-17〜K-19 など）と一致する。

## 指摘

### Critical

なし。

### Important

**I-1. Task 10 の 2 つの判断が、波 2 と段階 7 の担当が読む場所に無い**

- 場所: Spec 11 章 r4（`docs/superpowers/specs/2026-10-10-asakusa01-nova-asakusa-design.md:311-321`、コミット `1c6e3a9`）と、`progress.md` の Task 10 の `Ruling:` 2 行
- 内容: 「V2 で `skylane-ring-in` がスカイツリーの前を横切るのは受け入れる（動く交通は一時的。V2 の楔は静的な箱だけが対象）」と、「V2 の標準の画角ではエアバスが点になる（C2 の Important 1）。段階 7 で直す。基準の撮影は `skytree-tele`」の 2 つは、Git の対象外の `progress.md` にしか書かれていない。r4 のコミット（15:43）は撮影（15:47〜15:48）より前で、r4 の 6 は「宝蔵門の上のスカイツリーを隠さない」とだけ書いている
- 影響: C1 の波 2（巨大 LED 広告。置き場所は V2 の楔の近く）の担当が r4 だけを読むと、楔の規則を交通にも当てはめて、C2 の列を直そうとしたり、逆に広告を楔に入れてよいと誤解したりするおそれがある。エアバスの件は記録が無いと段階 7 に引き継がれない
- 直し方: Task 11 の記録に入れる。r4 の 5 か 6 に「V2 の楔は静的な遠景の箱と屋上の設備に限る。動く交通（`skylane-ring-in` の北の弧）は横切ってよい」と「スカイツリーを回るエアバスは V2 の標準の画角では点。大きさか発光は段階 7 で、`qa/wave1-skytree-tele.jpg` を基準に見直す」を 1 行ずつ足す。`wave1-report.md`、#79 と #80 のコメントにも書く

**I-2. 波 2 で「実機に触る前の確認」に使う波 1 の写しと、ワールドの保存の記録が無い**

- 場所: `live-results.md`（保存の記録が無い）、`artifacts/asakusa01/`（`stage4a-content/` はあるが、波 1 の写しは無い）
- 内容: #69 の手順では、実機に触る前に、前回反映した統合マニフェストで diff を取って 0 件を確かめる。波 1 ではそのために `stage4a-content/` を写した。`content/` は Git の対象外なので、波 2 の統合で最初にビルドした時点で、波 1 の統合マニフェストと束は上書きされる。作り直すには、`c295dde` を checkout して 11 セクタを Blender でビルドし直す必要がある。また、ワールドを保存しないまま Resonite のセッションが終わると、ワールドは保存した時点の状態に戻り、state と食い違う
- 影響: 波 2 の統合役が、ワールドが波 1 のままかを確かめられなくなる
- 直し方: 波 2 のビルドの前に `content/asakusa01/` を `artifacts/asakusa01/wave1-content/` に写す（Git には入れない）。利用者にワールドの保存を頼み、保存の時刻を `wave1-report.md` と #69 に記録する（Plan の Task 11 の「保存の依頼」の完了を記録で確認できるようにする）

### Minor

**m-1. B2 の車の置き場所の中に視線の検査の視点があり、B4 が車に当たり判定を付けるとビルドが止まる**

- 場所: `modeling/asakusa01/layout.py:495` の視点 `(-20.0, eye, -5.0)` と、`layout.py:55` の `KAWATO_PARKING`（X -22.9〜-16.9、Z -5.4〜-3.0）。`tests/test_plaza.py:78`
- 内容: B2 は詰所の塊に入った視点 (-20, 目, 3) を (-13, 目, 3) に移したが、置き場所に入る (-20, 目, -5) は残った。B4 が黒塗りの車を layout の塊にすると（当たり判定は塊から作られる）、`validate_layout` が `viewpoint [-20.0, 1.7, -5.0] inside <車の塊>` を返し、`build.py:37` がどのセクタのビルドも止める。スクラッチで塊を足して、この issue が出ることを確かめた。同時に `test_the_kerb_in_front_of_the_post_stays_free_for_the_car` も、置き場所に当たり判定があるので失敗する
- 影響: 今の `main` には害が無い。B4 の最初のビルドで明示的なエラーになるので気付けるが、共有の `layout.py` と B2 のテストを B4 が直すことになる
- 直し方: B4 の Plan で、視点を置き場所の外（例えば (-13, 目, -5)）へ移し（共有の `layout.py`、別のコミット）、置き場所のテストは車自身の当たり判定を除いて確かめるように変える。今 `main` で先に直してもよい

**m-2. Spec の「状態」の行が r4 を反映していない**

- 場所: Spec の 7 行目（「状態: approved（r3 の `2cad4ab` …）」）
- 内容: r4 は新しいセクタ 3 つ、ホロの素材の型の変更、Meshy の未達（K-18・K-19）を含む実質的な変更だが、状態の行には r4 のコミットと、どの実行の許可で進めたかが書かれていない。create-reso-world の AGENTS.md では、承認は内容のコミットに結び付け、実質的な変更は再承認か記録した許可が必要とされている
- 直し方: Task 11 で、状態の行に r4 のコミットと根拠（利用者の継続の指示。Plan の Status と同じ文）を足す。利用者の確認が要ると判断するなら「r4 は確認待ち」と書く

**m-3. 看板のカタログと焼き込み（`signage.py`・`signs.py`）が、波 2 では事実上の共有のファイルになる**

- 場所: `modeling/asakusa01/signage.py:61-93`（`ATLASES`、`SHOP_NAMES`、`BLADE_TEXTS`、`HOLO_TEXTS`）、`signs.py` の `SQUARE_ADS`・`WIDE_ADS`。プロジェクトの `AGENTS.md` の「共有のファイル」の一覧
- 内容: A1 の持ち主のファイルだが、A1 は閉じ、波 2 の A2〜A4・C1 の波 2・C3 がそれぞれ文・広告・素材を足す見込み。試作（`stage4b-prototype/files/modeling/asakusa01/signage.py:174・226`）は `(first + k) % len(SHOP_NAMES)` で区画を選ぶので、誰かがカタログに足すと全ての店の看板の文字が入れ替わり、テクスチャと UV が作り直しになる。袖看板の区画は 16/16 で満杯（店名 40/64、ホロ 6/8）
- 影響: テストでは見つからない（どの文がどこに出るかは固定値のテストにしない約束）。並列のマージでぶつかり、実機に余計な差し替えが出る
- 直し方: `AGENTS.md` の共有のファイルの一覧に `signage.py` のカタログ・`signs.py`・`ATLASES` を加え、「末尾に足すだけ。足す担当は自分の区画を別のリストか別のアトラスに持つ」と決める

## 先送りの軽微な指摘と判断の選別（progress.md の各行）

| progress.md の行 | 選別 | 理由 |
|---|---|---|
| Task 1: `lights.py` 約 40 行目、全区画がシャッターだと素の `ValueError` | 後でよい | 固定シードでは起きない。波 2 で `shop_row` の乱数（`CLOSED_SHARE`・行のシード）を変える予定は無い（変えれば ValueError で止まるので見逃しは無い） |
| Task 1: `tests/test_vcolor.py:53` の逆順の assert は自明に成り立つ | 後でよい | 種の一意と模様の違いの assert が実際の挙動を確かめている。害は無い |
| Task 2: 報告の「uv sync は uv run で暗黙に行われる」が未検証 | 不要 | `pillow` は `uv.lock` にあり、`test_signs.py` が `main` で成功している |
| Task 3: `test_fair.py:11` の `WALKABLE` と塗りつぶしが `test_layout.py:66` の複製、歩行の点が固定の座標 | 後でよい | 今は 2 つの `WALKABLE` が同じ値。波 2 で当たり判定を足すのは B4 だけなので、B4 が歩ける当たり判定を足すときに両方を直せばよい（申し送りに書いた） |
| Task 5: `process.sh`・`process_all.sh` の作業領域の既定が絶対パス | 後でよい | `MESHY_WS` で上書きでき、リポジトリの位置は変わらない |
| Task 5: K-19 が `B3-report.md` にしか無い | 後でよい | Spec r4 の 7 に記録済み。B4 が読む `assets/meshy/README.md` への 1 行は B4 の作業で足せばよい |
| Task 6: `surfaces.py` の空行 3 つ、`skytree_limit` の `next()` に既定が無い | 後でよい | 見た目だけ。`gate-hozomon` の塊の id を変えないことを申し送りに書いた |
| Task 7: 実際の `traffic_drivers()` と `unlit_materials` を一緒に通すテストが無い | 後でよい | 駆動の対象は `$slot-member:<slot>.Rotation`、Unlit の変換が書き換えるのは `$component:`・`$member:` の素材のキーだけで、重ならない。交通の素材（`cam_body`・`rail`・`led*` など）に `unlit` は無い |
| Ruling: マージとぶつかりの解消は controller、差分のレビューは新しい sonnet | 問題なし | 第 2 親がすべて子の先頭と一致し、失われた行は無い |
| Ruling: マージの報告は controller が書く | 問題なし | レビュー役が diff で裏付けている |
| Ruling: C1（#79）と C2（#80）は開けておく | 問題なし | 後の波（C1 の広告、C2 の Meshy の形）が同じ Issue に残る |
| Ruling: Task のレビューを裏で走らせ、次のマージを進める | 問題なし | 全部のレビューが Critical・Important 0 で、修正のコミットは要らなかった |
| Ruling: V2 で `skylane-ring-in` がスカイツリーの前を横切るのを受け入れる | 波 2 の前に記録する | 判断は妥当。C1 の波 2 が楔の規則を読む前に、Spec r4 と報告に残す（I-1） |
| Ruling: エアバスが V2 で点になるのは段階 7 へ | 後でよい（記録は波 2 の前に） | 見た目の調整で、波 2 の土台には影響しない。段階 7 に引き継ぐために記録だけ先に残す（I-1） |

## 波 2 の担当への申し送り

### 全員

- 基点は `main` の `c295dde`。worktree では `uv sync` の後に `surfaces` と `signs` の両方を焼いてからビルドする（`AGENTS.md`）
- ぶつかりやすい所: `sectors.py` の一覧の末尾（B4 の `props`、C3 が新しいセクタを作るならその行）、`materials.py` の `MATERIALS`（A2〜A4・C1・C3 の新しいキー）、`signage.py`・`signs.py`（m-3）、`pipeline.py`（B4 の同じメッシュの使い回し）、`layout.py`（B4 の塊と視点）、`build.py`（B4 の Meshy の append）
- 名前: オブジェクトの名前は `BUILD_TARGETS` 全体で一意。layout の塊の id と同じ名前を付けない（`tests/test_sectors.py:185`。B2 は塊 `kawato-post`、物 `kawato-office` と分けた）。新しい塊は、どこかのセクタの `meta["masses"]` でちょうど 1 回作る（`tests/test_sectors.py:153`）
- 照明は 11/12 灯（`lights.py:12` の `MAX_LIGHTS`、テストで検査）。足せるのは 1 灯だけ
- 三角形は 301,466（Spec 6.7 は全体で 60〜80 万）。遠景はスカイツリーの列と合わせて 20,228/50,000
- 看板の素材（`image` を持つ素材）は明示の UV が要る。UV が無い面は `face_uvs` が 1m ごとにテクスチャを繰り返す（`blender_io.py` の `face_uvs`）。`signage.board`・`arc_band` で作る。コマ送りの素材は面に UV の 0〜1 全体を割り当てる
- 波 2 は UnlitMaterial・AtlasInfo・UVAtlasAnimator・TimeIntDriver・Panner2D を実機に入れる最初の回（波 1 の統合マニフェストでは UnlitMaterial は 0）。統合役は最初の反映で、コマ送りと流れる文字の素材を 1 つずつ inspect し、再 apply が書き込み 0 件で収束すること（駆動される `TextureOffset`・`TextureScale` を宣言していないこと）を確かめる
- 素材をどの物も使わなくなると、その素材のスロット（provider）が削除の候補に出る。波 1 では C1 の見込み（「スロットは消えない」）と違い、`slum` の素材のスロット `Reso_386F` が消えた。波 1 と同じく `--prune` の前に inspect する

### A2・A3・A4（看板）

- 店の区画は A0 の `nakamise.shop_row(m, bays)` を使う。試作の `b-nakamise.diff` は `bays` の行がすでに入っているので、そのまま当てない
- ドローンの離隔（`tests/test_traffic.py:163`）は全セクタの部品を相手に検査する。雷門の前の `drone-01`・`-02`（支点 Y 9.5〜11.5、Z 1〜2）と宝蔵門の前の `drone-06`・`-07`（Z 88.5、Y 18.5〜22）の近くに看板やホロを置くと、到達距離 約 1.92m + 0.5m の内側に入って失敗することがある。まず自分の看板を動かす。ドローンを動かすなら `traffic.DRONES` は C2 の持ち主のファイルなので、別のコミットにして #80 に知らせる
- `test_cables_and_lanterns_miss_the_buildings_parts` は nakamise・gate・hozomon の部品を相手にするので、看板もケーブルとの離隔の検査の対象になる
- 塊 `gate-hozomon` の id を変えない（`layout.py:159` の `skytree_limit` が既定なしの `next()` で探す）
- A3: 広場の案内のホロは `gate` セクタに置く（r4 の 1。名前に plaza とあっても `plaza` セクタではない）。`test_plaza.py` が詰所と gate の部品の離隔を検査する
- 区画: 袖看板 16/16（満杯）、店名 40/64、ホロ 6/8（m-3）

### C1 の波 2（巨大 LED 広告）

- 広告は `backdrop` セクタに作る。V2 の楔・V7 の抜けのテスト（`tests/test_backdrop.py`）と遠景の予算のテスト（`test_backdrop_triangle_budget`、`test_traffic_triangle_budget`）は `backdrop` の部品だけを見る
- 屋上の設備のテストの名前の型（`tests/test_backdrop.py:10` の `PART`）に合わない部品は検査されない（C1 の最終レビュー m-2）。広告の接尾辞を足すか、箱の群の全部品が型に合うことを assert する
- V2 の楔は静的な箱が対象で、交通の横切りは受け入れ済み（I-1 の記録を参照）
- 素材は Unlit の新しいキー。`led` は六区の画面と共有しているので変えない

### C3（川の広告）

- 新しいコマ送りのテクスチャは、画像ごとにコマの並びを 1 つにする（`signs.sprite_grid` が 2 つ以上の並びを拒む）。素材は新しいキー
- V6 では `skylane-ring-out` が対岸のスラムの上（高さ約 100m）を横切る

### B4（Meshy の配置）

- 黒塗りの車に当たり判定を付けるなら m-1（視点の移動と、B2 の置き場所のテストの変更）
- 屋台の検査: `test_fair.py` は屋台の部品が他のセクタの塊に入らないことを検査する。屋台の上の物を layout の塊にすると失敗する。常香炉・おみくじ機の場所は `_walk` が塞いで歩行を検査している。歩ける当たり判定を足すなら、`test_fair.py:11` と `test_layout.py:66` の `WALKABLE` を両方直す
- Meshy の物は `build.py` で append する。開き直しの検査（`len(meshes) != len(assemblies)`）では別に数える。`resource_report` は Meshy の三角形を数えないので、`meta.json` の `triangles` を足して全体の予算を確かめる
- 同じ種類を使い回すには、統合マニフェストで MeshRenderer の `Mesh` を 1 つの StaticMesh に向ける工程が `pipeline.py` に要る（exporter は物ごとにメッシュを書き出す）。C2 の波 3 でも同じ工程を使うので、交通の列にも使える形で作る
- Meshy の素材 `Asakusa01_meshy_*` は `MATERIALS` に無いので、頂点色にも Unlit にも変換されない（README のとおり）。風神・雷神の目と電脳木刀の刀身は光らない（K-18）

### C2 の波 3（後の波）

- 列 1 本が 1 メッシュのままでは、Meshy のエアカー（14,700 三角形）を 40 台並べると約 59 万三角形になる。スカイツリーの列は遠景の予算 5 万に数えるので、エアバスに Meshy の形を使うなら大きく削る必要がある

## 判断しなかったこと

- 撮影の空の色・明るさ（夕暮れのように見える）: Root の空・太陽光は Spec 5.3 の範囲外
- 遠くの窓の帯のちらつき: 静止画では判定できない（段階 7 の確認）
- 歩行と頭上の確認（B1・B2 が頼んだもの）: Plan の Task 10 の対象に入っておらず、撮影では確かめられない
- V3 で照明 e3 が開いた店の奥にあるかの見た目: 実機の diff の更新（e3・e4 の位置）で確かめたことにし、画像では判定していない
- B3 の資産のバイナリ（メッシュ・テクスチャ・利用条件）とクレジット: Task 5 で確認済みで、レビューの差分から除かれている
- export の警告（素材 8 種超、描画の区切り 16 超、nakamise の 5 万三角形超）による描画の重さ: 段階 7 と Spec 10 章の対象
- create-reso-world の文書ブランチのマージ（Task 11）の中身: r4 との照合以外は、このレビューの範囲外
- `main` の未コミットの `artifacts/asakusa01/timing.md`: Task 11 の作業中の記録とみなした

## 判定

**With fixes**（コードの修正は不要） — `main` はコードの土台として健全で、失われた行も Critical もなく、実機の結果は見込みどおりに収束している。波 2 の担当が着手する前に、Task 10 の判断の記録（I-1）と、波 1 の統合マニフェストの写し・ワールドの保存の記録（I-2）を済ませること。

## 所要時間

約 16 分（15:50〜16:06 JST）。入力の読み込み（Plan・Spec・子 Issue 7 件・Task のレビュー）5 分、差分のコードとテストの読み込み 4 分、セクタをまたぐ検査（マニフェストの検査、素材のキー、塊、置き場所の模擬、テスト 56 件）4 分、撮影の確認 1 分、報告 2 分。
