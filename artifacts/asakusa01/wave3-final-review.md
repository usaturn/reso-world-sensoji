# asakusa01 波 3 の統合 最終レビュー（`b0a0536..b236fb0` と実機の結果）

- レビュー担当: opus（読み取りのみ。checkout・index・HEAD・ブランチは変更していない。Resonite には接続していない。Blender は動かしていない）
- 日時: 2026-10-11 20:19〜20:35 JST ごろ（差分・Plan・台帳の読み込み 〜20:22、マージと記録の照合 〜20:26、撮影の確認 〜20:28、執筆 〜20:35）
- 対象: ワールドのローカル Git の `b0a0536..b236fb0`（マージ 2 本: `3a4ca4d` si/B4、`b236fb0` si/C2）、`wave3-live-results.md`、`artifacts/asakusa01/` の diff・apply・test・inspect の JSON と `wave3-build.log`、オフラインの比較（`manifest-diff-wave2-wave3.txt`・`assembly-hash-*.json`）、撮影 `qa/wave3-*.jpg`。Task 6（記録）は対象外だが、作成途中の Spec r6 の数の誤りだけは M-1 に書いた
- 確かめた方法
  - レビュー用の差分 `review-b0a0536..b236fb0.diff` を全部読み、`b236fb0` の `pipeline.py`・`merge.py`・`nakamise.py`・`signage.py`・`geometry.py` の関係する所を読んだ
  - マージの中身: `git diff cb1d256 3a4ca4d` が空、`git diff 3ad5603 cb1d256` と `git diff 48864b2 b236fb0` が index の行だけ違う同じ差分、`git diff cb1d256 b236fb0` が C2 自身の 7 ファイルだけであることを確かめた
  - 適用した統合マニフェスト（`content/asakusa01/asakusa01.json`。`wave3-content/` の写しと同じバイト列）をスクラッチのスクリプトで調べた: MeshRenderer の数、ほかのスロットの StaticMesh を指す MeshRenderer の数と持ち主、セクタをまたぐ参照、traffic のハブの `managedFields` と駆動。カメラは波 2 の写しと同じ
  - `diff-wave3*.json`・`apply-wave3*.json`・`test-wave3.json`・`inspect-wave3-*.json`・`doctor-wave3.json`・`wave3-validate.json` を読み、記録の数と照らした
  - プロジェクトの `.venv` で `props.shops`・`sector_assemblies(…, "props")`・`resource_report` を実行した（読み取りだけ）
  - 撮影 9 枚（v1・v2・v4・v5・v6・plaza-east・post-front・shop-e3・skytree-tele）を見た

## Strengths

- **マージに欠落も重複も無い**。B4 のマージ `3a4ca4d` は `si/B4` の先頭 `cb1d256` と完全に同じ木になる。C2 のマージ `b236fb0` で入った B4 側の変更（`48864b2..b236fb0`）は、C2 がまだ取り込んでいなかった B4 の `3ad5603..cb1d256` と同じ差分で（違いは `pipeline.py` の index の行だけ）、C2 が先に取り込んだ `4358d91`・`f363f25`・`3ad5603` が二重に入っていない。`SHARED_MESH_SECTORS = ("props", "traffic")` も 1 行で残った
- **共有のファイルの変更が、ほかのセクタの組み立てを変えていない**。`build.py` の既存の経路は `export.objects.link` を else 側へ動かしただけ、`blender_io.py` は純粋な関数の追加だけ、`MATERIALS`・`ATLASES`・`PRICE_TAGS` は末尾の追加か別の名前、`layout.py` は塊を末尾に足して視点を 1 つ動かしただけ。ビルドしない 10 セクタの `sector_assemblies`（dataclass の `repr` なので頂点・面・UV・meta まで）と使う `MATERIALS` の項目のハッシュが `b0a0536` と一致し、統合マニフェストでも既存の部品の変化 0・付け替え 0・カメラ同一。新しいセクタ `props` は `SECTORS` の末尾なので、共有の素材の提供元を動かさない（r5 の 6 の約束どおり）
- **`share_meshes` の作りが堅い**。鍵が (セクタ, 形の digest) で、セクタをまたいで参照しない（実データでもセクタをまたぐ参照 0）。参照の書き換えは全部の部品の `fields` に効くので、MeshRenderer 以外が StaticMesh を指しても追従する。使われなくなったメッシュのアセットだけを消す。法線と接線を除く digest は、頂点色を含むので、頂点色の違う物を誤って共有しない
- **実機の記録が生の JSON で裏付けられる**。触る前の diff 0（no-op 1361）。diff は作成 630（スロット 247・部品 280・アセット 103）、更新 0、付け替え 0、削除はちょうど 12（`Asakusa01_Traffic` の `drone-01`〜`-08`・`skylane-*` 4。どれも「1 managed Slot と 3 Component」）。apply は作成 247・削除 12・部品の追加 280・更新 0・取り込み 103・既存のアセット 244 は変化なし（波 2 の 256 − 12）。再 apply は全項目 0、その後の diff 0（no-op 1931）、`resoloop test` 14/14。inspect の 5 件（`airlane-ring-in-00`/`-01` の `Reso_206AD`、招き猫 e1/e3 の `Reso_209BE`、`airlane-tree-low` の Spinner (0,16,0) と子 16、`skydrone-01` の Wiggler と子 2、`holo_price` の Additive・ZWrite Off・Front）は記録どおり。マニフェストの共有の参照は traffic 80・props 20 の計 100、StaticMesh は traffic 4・props 32、MeshRenderer は全体で 329
- **見込みと結果が全項目で合っている**。スロット 433 − 12 + 247 = 668、部品の追加の内訳（MeshRenderer 136 = 52 + 84 など）が B4 の 171 と C2 の 109 の和、validate の slots 668 と apply の 247 + 421 が一致。三角形 669,600 と遠景 30,204 も報告の値から計算が合う
- **撮影で向きと共有メッシュの描画が確かめられる**。V1 で風神（緑）が東、雷神（赤）が西で通りを向く。`post-front` で黒塗りの車の前照灯が東、尾灯が西（`facing_to_blender_z` の符号が実機で正しい）。V1・V2 でドローンの下に LED の板。`skytree-tele` と V6 で列の車が描かれている（共有した StaticMesh を指す 80 台の MeshRenderer が実際に描画されている）
- **テストが採用基準に合っている**。足したテストは、回転の符号・箱と模型の向き・置き場所・共有の工程・セクタをまたがないこと・駆動とハブの親子・予算を、コードを実行して確かめる。C2 の `test_the_world_manifest_shares_one_mesh_among_a_lanes_cars` は `SHARED_MESH_SECTORS` から `traffic` を外すと落ちる本物の回帰防止。文言照合や固定値の写しは無い

## Issues

### Critical

なし。実機の状態は所有ルートの配下だけが変わり、削除は見込みの 12 スロットちょうどで、再 apply が 0 件で収束している。

### Important

#### I-1 「重さの体感」の確認（Spec 10 章）が、増え方が最も大きい波 3 の記録の手順に無い

- 場所: Plan `2026-10-11-asakusa01-wave3-integration.md` の Task 6「ワールドの保存と見た目の確認を利用者に依頼する」（115 行目）、`wave3-live-results.md`
- 内容: Spec 10 章は「三角形と描画の数が増えて重くなる」への対策として「重さは段階ごとに利用者に体感を確かめてもらう」としている。段階 4a の最終レビュー M-6 も「保存を依頼するときに重さの体感も聞く」と仕分け、C1 の報告も同じことを頼んでいる。記録に残る利用者の回答は段階 2a の「気にならない」だけで、波 1・波 2 でも聞いていない。波 3 は三角形が 317,614 → 669,600（2.1 倍）、MeshRenderer が 205 → 329、テクスチャが 51 → 118（新しい 67 枚の多くは Meshy の 2K の PBR）、export の警告（16 を超える区切り、props の 5 万三角形超、8 を超える素材）と、これまでで最も重さが増える波なのに、Task 6 の依頼は「保存と見た目」だけになっている
- なぜ問題か: 波 3 で #78・#80 を閉じる。重いと分かったときの直し方（車の台数、遠い列を 1 メッシュにまとめる、台の上の陳列の数、Meshy のテクスチャの解像度）はどれもこの 2 つの子 Issue の範囲で、段階 7 が優先順を決めるには利用者の回答が要る。聞かずに閉じると、Spec 10 の対策がどの段階でも実行されないまま段階 7 に入る
- 直し方（コードの変更は要らない）: Task 6 の保存の依頼に、重さの体感（フレームレート、歩いたときの引っかかり、Meshy のテクスチャの読み込みの待ち）の質問を 1 行足し、上の数字を添える。回答を `wave3-report.md` と #82 の申し送りに書く。すぐに回答が得られないときは、#82 に「重さは未確認」と明記してから #78・#80 を閉じる

### Minor

#### M-1 「開いた 32 店のうち商品を置いたのは 18 店」は 13 店の誤り

- 場所: `artifacts/asakusa01/wave3-live-results.md:40`、作成途中の Spec r6 の 1（`docs/superpowers/specs/2026-10-10-asakusa01-nova-asakusa-design.md:339`「開いた 32 店のうち 18 店の台に置き」）
- 内容: `props.shops` を実行すると、開いた店 32 のうち `SHOP_GOODS` の店名を持つのは 13 店で、商品を置いた台も 13（w1-0・w1-1・w1-2・w2-0・w2-1・w2-2・w2-4・w4-3・e1-0・e1-3・e2-3・e3-0・e3-3）。18 は台の上の商品の数（＝値札 18 枚）
- 直し方: Task 6 で r6 をコミットする前に「開いた 32 店のうち 13 店の台に 18 点の商品」と直す。`wave3-live-results.md` も同じ

#### M-2 共有した StaticMesh の持ち主は exporter の名前順で決まり、別の場所の物が持ち主になっている

- 場所: `modeling/asakusa01/pipeline.py:278-308`（`share_meshes`、`first[key]` は 301 行目）、B4 の報告の 4、作成途中の Spec r6 の 4
- 内容: 「最初のコピー」は統合マニフェストのスロットの並びで決まり、その並びは exporter の書き出し順（名前の辞書順）で、`props.py`・`traffic.py` の組み立ての順ではない。実データの持ち主は次のとおりで、場所をまたぐものがある
  - `props-kadomatsu-e`（広場の詰所の門松、当たり判定つき）が、仲見世 w2-4 の門松 2 つと詰所の西の門松の StaticMesh を持つ
  - `props-e1-3-mask-rack-1`（仲見世）が、縁日のお面の屋台 `props-fair-masks-mask-rack` の分を持つ
  - `props-e3-3-vendor-droid` が売り子 3 体、`props-rickshaw-1` が人力車 2 台、`props-fair-ikayaki-stall-griddle` が調理機材 3 つ、ほか 4 種
  - `airlane-tree-high-00` がスカイツリーの 2 本の列（逆回りの `airlane-tree-low` の 16 台を含む）の 28 台、`airlane-ring-in-00` が周回の 2 本の 40 台、`skydrone-01-body`・`-panel` がドローン 8 機
- 起きること: 記録の「並びの前に同じ種類を足すと」は、組み立ての順で前に足すことと読める。実際は、名前が前に来る物を足す・消す・改名すると持ち主が移る（例: 段階 7 で Spec に無い追加の詰所の門松を外すと、門松の StaticMesh が `props-kadomatsu-w` へ移り、作成 1・メッシュの取り込み 1・`--prune` の候補が出る）。壊れはしないが、インスペクターで `props-kadomatsu-e` を消すと仲見世の門松も消える
- 直し方: r6 の 4 と #82 の申し送りに「持ち主は名前の辞書順で最初のコピー」と上の一覧を書く。保存を依頼するとき、利用者にもこの数スロットを消さないよう伝える。コードは直さない

#### M-3 `tests/test_props.py` の `HANGING_PREFIX` の `"drone-"` が何も検査しない（事前の裁定どおり #82 へ）

- 場所: `tests/test_props.py:23`
- 内容: C2 の改名で `drone-` で始まる物は無くなった（`modeling`・`tests` を grep して確認）。C2 の `test_drones_sway_clear_of_the_world_and_of_each_other` の `_world()` は traffic 以外の全セクタ（props を含む）の部品を相手に、揺れの届く範囲 + 0.5m の球を検査するので、5cm の離隔より厳しく、穴は無い
- 直し方（段階 7 で）: `"skydrone-"` に替えるか項目を外す。あわせて、接尾辞と同じように「接頭辞ごとに 1 つ以上当たる」ことを確かめる行を足すと、次の改名でも気づける

#### M-4 予算のテストの余裕が小さく、段階 7 の調整で先に止まる

- 場所: `tests/test_props.py:24`（`PROPS_BUDGET = 320_000`、細分の前の props は 314,818。コメントの「318k before stage 5, the sky traffic's Meshy cars to come」は古い）、`tests/test_traffic.py:207`（traffic 50,000 に対して 47,392）
- 内容: 全体は 669,600 で Spec 6.7 の上限 80 万まで約 13 万の余裕があるが、セクタの上限は props が約 5,000、traffic が約 2,600 しか残っていない。C2 の最終レビューが勧める「周回の列を 800 三角形に」は +12,000 で、`test_traffic.py:207` を超える
- 直し方: 段階 7 への申し送りに書く。セクタの上限を上げるなら、全体の 80 万と遠景の 5 万の内側であることを同じ変更で示す

#### M-5 `props.shops` が店名の区画の選び方を写しで持っている

- 場所: `modeling/asakusa01/props.py:137`（`signage.SHOP_NAMES[(first + k) % len(...)]`）、元は `modeling/asakusa01/nakamise.py:298` の `signage.shop_signs(name, m, bays, shops)` と `signage.py:192`
- 内容: 今は数え方が同じで、撮影でも店名の板と商品が合っている（V2 の人形焼の店に人形焼の陳列と ¥800）。ただ、商品と看板の対応を確かめるテストが無いので、段階 7 で A2 側の選び方か店の棟の並びを変えると、商品と看板が黙ってずれる
- 直し方: 申し送りに書く。直すなら `shop_signs` と `shops` が同じ関数から店名を得る形にする

#### M-6 撮影の記録に、Plan Task 5 の「見るもの」の一部が文字になっていない

- 場所: `artifacts/asakusa01/wave3-live-results.md` の「撮影」
- 内容: Plan Task 5 の見るもののうち、「売り子の背中」（B4 の報告の 7、背中が暗い棚の箱に 0.2m 入る）、「V4・V5 のドローンと板」、「車にテクスチャが残る」が記録に無い。V6・`skytree-tele` の車は暗い影の形で、テクスチャが残っているかは撮影の距離では判断できない
- 直し方: `wave3-report.md` の撮影の節で、判断できなかった項目として書き、「車のテクスチャ（削減で UV が崩れていないか）」を C2 の 800 三角形の案とあわせて #82 に渡す

#### M-7 オフラインの比較の道具と `resoloop test` の読み方

- 場所: `.superpowers/sdd/2026-10-11-asakusa01-wave3-integration/manifest_diff.py`、`artifacts/asakusa01/test-wave3.json`
- 内容: `manifest_diff.py` はスロットの鍵と親、部品の中身、アセットだけを比べ、スロットの位置・回転・大きさとカメラを比べない。波 3 では実機の diff（更新 0）と、このレビューでのカメラの比較（同一）で補えている。`resoloop test` の 14/14 は `structuralOnly: true`・`verification: "partial"` で、セクタのスロットがあることだけを確かめる
- 直し方: 段階 7 の統合で同じ道具を使うなら、スロットの変換とカメラも比べる。記録では「test 14/14（存在の確認）」と書くと読み違いが無い

## Deferred-minor triage（台帳の `minor (deferred)` と ⚠️）

| 台帳の行 | 判定 | 理由 |
|---|---|---|
| Task 1: facing のテストが `facing_to_blender_z` を回転行列で書き直している | 直さない | `facing_to_blender_z` を実行し、`props.front` と比べるので符号の誤りは落ちる。実機の `post-front` で黒塗りの車の前が東であることも見えた |
| Task 1・2: `HANGING_PREFIX` の `"drone-"` が死んでいる | 直さない、#82 へ | M-3。C2 のドローンのテストが props を含めてより厳しく検査する |
| Task 1: 共有した StaticMesh は最初のコピーのスロットにある | 直さない、記録を具体的にして #82 へ | M-2。持ち主が名前順で決まることと一覧を記録に足す |
| Task 1: `test_props.py:133` が `masses[0]` を地面の高さとして使う | 直さない | 今の `masses[0]` は `gate-kaminarimon`（min y 0.1 = 地面）。段階 7 で塊を先頭に足すと上限がずれるので、申し送りに 1 行書けば足りる |
| Task 1: `signs.py` の import が 2 文に分かれている | 直さない | 体裁だけ。ruff の F・E9 は通る |
| Task 2: `build.py` の Empty の分岐に名前の重複の検査が無い | 直さない | 重複すると Blender が `.001` に改名し、統合マニフェストを作るときに `attach_drivers` が「no slot named …」で止まる。黙って壊れない |
| Task 2: `models` の鍵が str と tuple の混在 | 直さない | 読みやすさだけ |
| Task 1・2 の ⚠️（実機の数、Blender のビルド） | 解決済み | 上の Strengths のとおり、build log・validate・diff・apply・inspect で全部確かめられた |

## Rulings judged（台帳の `Ruling:`）

| 裁定 | 判定 | 理由 |
|---|---|---|
| マージは controller、各マージの差分は新しい sonnet のレビュー役、致命的な指摘だけ修正担当へ | 妥当 | 2 本ともぶつかりが無く、機械的なマージ。このレビューでも両側の内容がそのまま入ったことを `git diff` で確かめた |
| マージの記録は controller が書く | 妥当 | 記録の主張（stat、pytest 183・185、ruff）はマージの差分と矛盾しない。Task のレビュー役が差分で裏を取っている |
| ビルドは props と traffic だけ、ほかの 10 セクタは組み立てのハッシュで守る | 妥当 | ハッシュは dataclass の `repr` で中身まで比べ、使う `MATERIALS` も含む。Blender 側の経路（`build.py` の既存の分岐、`blender_io` の既存の関数、`vcolor`・`geometry`）は変わっていない。統合マニフェストでも既存の部品の変化 0、実機でも更新 0・取り込み直し 0 |
| `HANGING_PREFIX` の `"drone-"` は直さず #82 へ | 妥当 | M-3 のとおり検査の穴は無い |
| #78・#80 は反映と撮影の後に閉じる | 妥当（条件つき） | 両方とも最後の波で、反映と撮影は終わっている。閉じる前に、I-1 の重さの回答（または未確認の明記）と下の「段階 7 へ渡すもの」を #82 に書く |

## 段階 7（#82）へ渡すもの（#78・#80 を閉じる前に）

1. 重さの体感の回答か「未確認」（I-1）と、三角形 669,600・MeshRenderer 329・テクスチャ 118・export の警告の数
2. 共有した StaticMesh の持ち主の一覧と、名前順で持ち主が移ること、インスペクターで消さないスロット（M-2）
3. props と traffic を作り直すと全部のコピーが書き出し直しになり、接線の揺れで持ち主のメッシュが取り込み直しになりうる（見た目は変わらないが時間がかかる。diff の asset の理由を見る）
4. `HANGING_PREFIX` の `"drone-"`（M-3）、`test_props.py:133` の `masses[0]` の前提
5. セクタの予算のテストの余裕（props 約 5,000、traffic 約 2,600）と、車を 800 三角形にする案との関係（M-4）
6. 店名と商品の対応が写しの計算に頼っていること（M-5）
7. `props` の物はほかのセクタの物の子にできない（`build.py` はセクタのシーンの中で親を探す）。値札と仕切りを店の棟に付けたいなら、セクタを移すか、`attach_lights` のように統合マニフェストで名前から付け替える仕組みが要る
8. 見た目の調整: 通りの中央から台の上の商品と値札が目立たない（V3・V4）、値札は近くでだけ読める、車は昼の空で暗い影、車のテクスチャは撮影の距離で判断できない（M-6）、人力車の轅の向きは静止画で判断しにくい、V2 で仲見世の上のドローンが加算のホロ `nakamise-holo` の文字に重なって見える（離れているので触れてはいない）
9. B4 の報告の 11（`precinct.py` の冒頭の docstring が古い）と、`traffic.meshy_bounds` と `props.model` の重複

## Declined to judge

- 台の上の商品の見え方、値札の大きさ、車の明るさなどの好み: Plan Task 5 が段階 7 に回すと決めている
- 人力車・客引き・Meshy の物の前の向きが B3 の模型で本当に -Z か: B3 の資産の範囲。回転の関数は黒塗りの車で実機の向きが合っている
- Meshy の模型の品質（K-17〜K-19、風神・雷神の眼と電脳木刀の刀身が光らない）: B3 の範囲で、r4 の 7 に記録済み
- Meshy の 2K の PBR テクスチャのメモリ: Spec 6.6 の要求で、Spec にメモリの予算が無い（重さとしては I-1 で利用者の体感に含める）
- 描画の数（MeshRenderer・区切り）の上限: Spec に数の予算が無く、10 章は利用者の体感で確かめるとしている（I-1）
- ドローンが本体と板の 2 メッシュをハブの子に持つこと（「1 つの物は 1 メッシュ」との関係）: Meshy のメッシュを共有するには別のスロットが要り、r4 の 5 の「子のスロットに並べる形」の決定の延長
- export の警告（16 を超える区切り、5 万三角形超、8 を超える素材）: 波 1 からの作り方で、段階 2b の M-5 と同じ扱い
- Spec 5.2 の境内の「ホロの金魚」「レーザー銃の射的」、6.5 の常香炉の煙: 波 3 の Plan の範囲外（屋台の作りは B1、煙は段階 7）
- B4・C2 の Plan の中で決めて承認された判断（客引き 1 体、詰所の門松、視点の移動、車の削減量）: 子の Plan とレビューで扱い済みで、統合の観点では Spec r6 に記録することだけを見る
- Task 6 の記録（Spec r6 の本文、`wave3-report.md`、`timing.md`、Issue の更新、worktree の片付け）: 進行中でレビューの対象外。M-1 の数の誤りだけは、同じ誤りが実機の記録にあるので書いた
- `resoloop test` の中身の設計（存在の確認だけ）: 段階 1 からの作りで、波 3 では変わっていない
- slum02〜04 など所有範囲の外: 波 3 では触っておらず、diff・apply の対象も所有ルートの下だけ

## Assessment

**Ready to merge?** With fixes

**Reasoning:** マージは両側の内容をそのまま保ち、ほかの 10 セクタは変わらず、実機は見込みどおりの 630 作成・12 削除で再 apply が 0 件に収束しているので、コードと実機の状態に直すべき所は無い。波を閉じる前に、Task 6 の中で I-1（重さの体感を聞いて記録する。回答が無ければ #82 に未確認と書く）と M-1（13 店への訂正）を済ませ、「段階 7 へ渡すもの」を #82 に書いてから #78・#80 を閉じる。
