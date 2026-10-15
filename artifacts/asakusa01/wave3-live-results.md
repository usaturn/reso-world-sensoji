# asakusa01 波 3 の実機の結果（#69 統合役）

- 日付: 2026-10-11（20:11〜20:20 JST）
- 接続先: `ws://localhost:65098/`（段階 1 からのセッション「アサクサ01」、波 1・2 と同じ）。Resonite 2026.9.18.82、ResoniteLink 0.13.1.0
- ResoLoop: 0.1.0-preview.17.fork.20261009.g84c7932。doctor は成功（Flux-SDK・managed data・ログの警告は従来どおり）
- 統合マニフェスト: `content/asakusa01/asakusa01.json`（ワールドの `main` の `b236fb0` でビルド）

## diff と apply

| 手順 | 結果 | 記録 |
|---|---|---|
| 実機に触る前の確認（波 2 の写し） | 変更 0 件、no-op 1361 | `diff-wave3-pretouch.json` |
| diff | 作成 630（スロット 247・部品 280・アセット 103）、更新 0、付け替え 0、削除 12 | `diff-wave3.json` |
| 削除の候補 | `Asakusa01_Traffic` の下の `drone-01`〜`-08`・`skylane-ring-in`・`-ring-out`・`-tree-high`・`-tree-low` の 12 スロット（どれも「1 つの管理下のスロット」で子は無い）。`drone-01`（`Reso_1D6FC`）を inspect: StaticMesh・MeshRenderer・Wiggler、子 0 | `inspect-wave3-delete-drone-01.json` |
| apply `--prune --yes`（20:12〜20:13） | スロット作成 247・更新 0・削除 12、部品の追加 280・更新 0・削除 0、取り込み 103。既存のメッシュの取り込み直しは無い | `apply-wave3.json` |
| もう一度の apply | 書き込み 0 件 | `apply-wave3-again.json` |
| その後の diff | 変更 0 件、no-op 1931 | `diff-wave3-after.json` |
| `resoloop test` | 14/14 成功（構造の確認。セクタのスロットがあることを確かめる。波 2 より 1 件多い） | `test-wave3.json` |

部品の追加 280 の内訳: MeshRenderer 136・StaticMesh 36・StaticTexture2D 67・PBS_Metallic 20・BoxCollider 8・Wiggler 8・Spinner 4・UnlitMaterial 1。B4（171）と C2（109）の報告の合計と一致した。

## inspect

| 対象 | 確かめたこと |
|---|---|
| `airlane-ring-in-00`・`-01` | `-00` に StaticMesh `Reso_206AD`、`-01` の MeshRenderer の `Mesh` も `Reso_206AD`（同じ列の車が 1 つの StaticMesh を共有） |
| `props-e1-0-maneki-neko-1`・`props-e3-0-maneki-neko-1` | e1 に StaticMesh `Reso_209BE`、e3 の MeshRenderer の `Mesh` も `Reso_209BE`（同じ種類の物が 1 つの StaticMesh を共有）。統合マニフェストでは、ほかのスロットの StaticMesh を指す MeshRenderer が 100 個（traffic 80・props 20） |
| `airlane-tree-low` | Spinner の `_speed` (0, 16, 0)、子 16 台 |
| `skydrone-01` | Wiggler の `_magnitude` (8, 25, 8)、`_speed` (0.35, 0.25, 0.3)、子 2（本体と板） |
| 素材 `holo_price` | UnlitMaterial の BlendMode Additive・ZWrite Off・Sidedness Front |

## 撮影

14 枚（`qa/wave3-*.jpg`）。V1〜V7・overview・alley・cross と、子 Issue が頼んだ視点（`post-front`・`plaza-east`・`shop-e3`・`skytree-tele`）。カメラは `wave3_capture_manifest.py` で統合マニフェストの写し `content/asakusa01/wave3-capture.json` に足した。平均の明るさ 45〜106、真っ黒な画像は無い。

- B4
  - V1: 雷門の両脇の区画に風神（東、緑）と雷神（西、赤）が通りを向いて立つ。右端に客引き
  - `plaza-east`: 広場の東に人力車 2 台と客引き。人力車の轅の向きは静止画では判別しにくい（テストは箱の向きと一致することを確かめている）
  - `post-front`: 詰所の前に黒塗りの車（前が東）、詰所の戸口の両脇に門松
  - `shop-e3`・V2: 台の上の商品、台の後ろの売り子ドロイド、値札（V2 の左に「¥800」が読める）。V3・V4 の通りの中央からは、台の上の商品は小さくほとんど目立たない（開いた 32 店のうち商品を置いたのは 13 店、台の上の商品は 18 点）
  - V5: 屋台の間に常香炉
- C2
  - V1: 雷門の上にドローン 2 機と LED の板（マゼンタ・シアン）
  - V2: 仲見世の上にドローンと板、スカイツリーの周りに車の列（点）
  - `skytree-tele`: スカイツリーを回る車の列が影の形で見える。手前の提灯の列の上にドローン
  - V6: 対岸のスラムの上を周回の列の車が横切る（暗い影）
- 明らかな不具合（物の欠け、向きが逆、鏡写し、真っ黒）は見つからなかった。好みの調整（台の上の商品の見え方、値札の大きさ、車の明るさ）は段階 7（#82）へ申し送る
- 撮影では判断できなかった項目: 売り子ドロイドの背中が暗い棚の箱に 0.2m 入っている見え方（B4 の確認 7。`shop-e3` では背中が見えない角度）、V4・V5 のドローンと板（画面の外か小さい）、エアカーにテクスチャが残っているか（V6・`skytree-tele` では暗い影の形で、削減で UV が崩れていないかは撮影の距離で判断できない）、人力車の轅の向き。V2 では仲見世の上のドローンが加算のホロ `nakamise-holo` の文字に重なって見える（離れていて触れてはいない）
- 共有した StaticMesh の持ち主（その種類で exporter の書き出し順、つまり名前の辞書順で最初のコピー）: `airlane-ring-in-00`（周回の 2 本の 40 台）、`airlane-tree-high-00`（スカイツリーの 2 本の 28 台）、`skydrone-01-body`・`skydrone-01-panel`（各 8）、`props-e1-0-maneki-neko-1`（招き猫 4）、`props-e1-3-mask-rack-1`（お面の陳列 3。縁日の屋台の分を含む）、`props-e2-3-okoshi-display-1`（雷おこし 5）、`props-e3-3-ningyoyaki-display-1`（人形焼 2）、`props-e3-3-vendor-droid`（売り子 3）、`props-fair-ikayaki-stall-griddle`（調理機材 3）、`props-kadomatsu-e`（門松 4。仲見世 w2-4 の 2 つを含む）、`props-rickshaw-1`（人力車 2）、`props-w1-2-bokken-stand-1`（木刀の立て 3）。インスペクターでこれらのスロットを消すと、同じ種類のコピーがすべて見えなくなる
