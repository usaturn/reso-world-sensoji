# asakusa01 波 4（段階 7）の実機の結果（#69 統合役）

- 日付: 2026-10-11（22:20〜22:29 JST）
- 接続先: `ws://localhost:65098/`（段階 1 からのセッション「アサクサ01」、波 1〜3 と同じ。開いたままだった）
- ResoLoop: 0.1.0-preview.17.fork.20261009.g84c7932。doctor は成功（Flux-SDK・managed data・ログの警告は従来どおり）
- 統合マニフェスト: `content/asakusa01/asakusa01.json`（ワールドの `main` の `5a0bdc9` でビルド）

## ビルド（オフライン）

| 確かめたこと | 結果 | 記録 |
|---|---|---|
| ビルドしない 7 セクタの組み立て | `riverside`・`gate`・`hozomon`・`hondo`・`fair`・`plaza`・`traffic` のハッシュが波 3（`b236fb0`、`28b57ed` とコードは同じ）と一致。違うのは `backdrop`・`precinct`・`nakamise`・`overhead`・`props`（52 → 54）だけ | `si-archive/wave4-reviews/assembly-hash-5a0bdc9.json` |
| 焼き直しで変わった画像 | 新しい看板 4 枚（`far-ad-rokku-tall`・`-wide`・`holo-goldfish`・`incense-smoke`、看板は 22 → 26 枚）と `facade-paint` の 2 枚だけ。`facade-paint` を使う素材 `bldg_paint` は nakamise だけが使う。ほかの画像はバイト単位で同じ | `si-archive/wave4-reviews/images-*-bake.sha256` |
| 焼き直し（22:15:52〜22:16:23）と 5 セクタのビルドと export（22:16:25〜22:22:46） | backdrop 14/19,004、precinct 3/36,000、nakamise 77/105,344、overhead 44/48,136、props 54/315,226（三角形は細分の後）。頂点色と AO の数は一致。export の警告は波 3 と同じ種類 | `wave4-build.log`、`<sector>-report.json` |
| 全体 | 12 セクタ・343 オブジェクト・683,908 三角形（Spec 6.7 の 60〜80 万の内側）。mesh 231・texture 122、MeshRenderer 331、UnlitMaterial 26、照明 11、当たり判定 86。validate は ok・issues 0。D の報告と一致 | `wave4-validate.json` |
| 波 3 の写しとの差 | スロット 668 → 678（追加 10・削除 0）、付け替え 1（`wa_paper` の提供元が overhead → nakamise）、部品の追加 22・削除 0、変わった MeshRenderer 11（`backdrop-named`・`gojunoto-antenna`・`bldg-outer-w04`・店の棟 8 の素材の並び） | `si-archive/wave4-reviews/manifest-diff-wave3-wave4.txt` |

## diff と apply

| 手順 | 結果 | 記録 |
|---|---|---|
| 実機に触る前の確認（波 3 の写し） | 変更 0 件、no-op 1931 | `diff-wave4-pretouch.json` |
| diff | 作成 85（スロット 10・部品 22・アセット 53）、更新 12（MeshRenderer 11・スロットの付け替え 1）、削除 0、no-op 1872 | `diff-wave4.json` |
| 取り込みの内訳 | 新しいアセット 6（テクスチャ 4・メッシュ 2）と取り込み直し 47: nakamise 26（店の棟 8、雑居ビル 16（最上階の窓 10・色味だけ 2・隣の窓で AO だけ 4）、袖看板 2（`bldg-back-e4-blades`・`bldg-back-w1-blades`、AO だけ））、overhead 10（通りのケーブル 8・`lanterns-02`・`holo-garland-02`）、五重塔 2（`gojunoto-antenna` と、AO だけ変わった本体 `gojunoto`）、`backdrop-named`、`facade-paint` 2 枚、props の Meshy の 6 体（`black-car`・`e3-3-vendor-droid`・`fujin`・`raijin`・`rickshaw-1`・`tout`。作り直しの接線の揺れ。StaticMesh の作成・削除は無く、持ち主は移っていない） | `diff-wave4.json` |
| apply（`--prune` なし、22:23〜22:24） | スロット作成 10・更新 1・削除 0、部品の追加 22・更新 58（MeshRenderer 11 とメッシュ・テクスチャの取り込み直し 47）・削除 0、取り込み 53 | `apply-wave4.json` |
| もう一度の apply | 書き込み 0 件 | `apply-wave4-again.json` |
| その後の diff | 変更 0 件、no-op 1969 | `diff-wave4-after.json` |
| `resoloop test` | 14/14 成功（構造の確認） | `test-wave4.json` |

## inspect

| 対象 | 確かめたこと |
|---|---|
| 素材 `holo_smoke` | UnlitMaterial の BlendMode Additive・ZWrite Off・Sidedness Front。Panner2D の `_speed` (0, -0.05)、TextureOffset の y が動いている |
| 素材 `holo_goldfish` | UnlitMaterial の Additive、AtlasInfo の GridSize 4×4・GridFrames 16、UVAtlasAnimator と TimeIntDriver（Frame が進んでいる） |
| 素材 `wa_paper`（付け替え） | 提供元のスロット `Reso_1C854`（部品は PBS_VertexColorMetallic `Reso_1C8D4`）が `Asakusa01_Nakamise/Blender_Providers` の下に移った（同じ ID のまま）。店の棟 `nakamise-e1` と提灯 `lanterns-01` の MeshRenderer がどちらも `Reso_1C8D4` を参照する |
| 共有した StaticMesh | `props-e1-0-maneki-neko-1` の StaticMesh `Reso_209BE` を `props-e3-0-maneki-neko-1` の MeshRenderer が参照する（波 3 と同じ ID。招き猫は取り込み直しの無い種類）。取り込み直しのあった持ち主（売り子 `props-e3-3-vendor-droid`・人力車 `props-rickshaw-1`）は、同じ StaticMesh の部品のまま中身だけが替わった（diff に StaticMesh の作成・削除が無く、統合マニフェストの持ち主 13 スロット・参照 100 が波 3 と同じで、その後の diff が 0 件。最終レビューで確認） |

## 撮影

14 枚（`qa/wave4-*.jpg`）。V1〜V7・overview・alley・cross と、段階 7 で足した物の視点（`goldfish`・`jokoro`・`rokku`・`pagoda-top`）。カメラは `wave4_capture_manifest.py` で統合マニフェストの写し `content/asakusa01/wave4-capture.json` に足した。平均の明るさ 48〜96、真っ黒な画像は無い。

- V2: 波 3 で幹の前にあった 2 列目の提灯と吊り飾りが左右に分かれ、宝蔵門の上のスカイツリーの幹の前が空いた（`qa/wave3-v2.jpg` と比べた）。斜めになった通りのケーブルが幹の前を細く横切る（D のレビューの M-2 のとおり）
- `goldfish`: 金魚すくいの水槽の水面のすぐ上に、光る金魚が見える
- `jokoro`: 常香炉の屋根の上から白い煙のリボンが立つ。加算なので本堂の大提灯の前では薄い
- `rokku`: 六区の西面に CASINO と IDOL LIVE（六区の新しいキャンペーンの 1 コマ）の画面、奥に縦長の画面
- `pagoda-top`: 五重塔の相輪の根元に白い皿 2 枚以上と赤い航空障害灯 4 つが見える（波 3 の撮影では見えなかった）。ドローンが手前を通る（動く物）
- V1: 東の雑居ビルの剥がれが小さく明るくなり、隣の棟と色味が違う
- V3・V5・alley・overview: 物の欠け・向きの誤り・真っ黒な面は無い。連子窓は通りの中央からは店名の板と電光掲示板に隠れてほとんど見えない

静止画では確かめられないもの（利用者に歩いて見てもらう）: 煙が上へ流れるか、金魚が回るか、連子窓の紙と枠のちらつき（D のレビューの M-5）、煙の上の段の模様の折れ（M-6）、ずらした 2 列目の提灯の西端と店名の板の近さ（M-1）
