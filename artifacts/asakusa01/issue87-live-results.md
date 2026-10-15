# asakusa01 #87 の実機の結果

- 日付: 2026-10-12（00:57〜03:35 JST）
- 接続先: `ws://localhost:65098/`（セッション「アサクサ01」、#69 から開いたまま）
- ResoLoop: 0.1.0-preview.17.fork.20261009.g84c7932。doctor は成功（Flux-SDK・managed data・ログの警告は従来どおり、`issue87-doctor.json`）
- 統合マニフェスト: `content/asakusa01/asakusa01.json`（ワールドの `main` の `379c5c6` でビルド、`issue87-build.sh`）

## ビルド（オフライン）

| 確かめたこと | 結果 | 記録 |
|---|---|---|
| ビルドした 2 セクタ | props 55 物・389,214、traffic 96 物・47,392（細分の後）。export の警告は波 4 と同じ種類 | `issue87-build.log`、`props-report.json`・`traffic-report.json` |
| ビルドしない 10 セクタ | export（`content/asakusa01/<sector>-v1`）が波 4 の写し（`wave4-content/`）とバイト単位で同じ。組み立てのハッシュが基点（`7030cab`）と違うのは `props` だけ（`traffic` は組み立てが同じで、Meshy の画像とメッシュだけが変わる） | `issue87-assembly-hash-{before,after}.json` |
| 看板とテクスチャの画像 | 賽銭箱の 2 枚（`offering-plaque`・`offering-screen`）が増えただけで、ほかはバイト単位で同じ | `issue87-images-{before,after}.sha256` |
| 全体 | 344 物・757,896 三角形、validate は ok・issues 0、mesh 232・texture 124 | `issue87-validate.json` |
| UV の使用率 | 書き出したメッシュで 43〜70%（meta の `cover` と同じ） | `meshy-texel/texel-props-traffic-issue87.txt` |

## diff と apply

| 手順 | 結果 | 記録 |
|---|---|---|
| 実機に触る前の確認（波 4 の写し） | 変更 0 件、no-op 1969 | `issue87-diff-before.json` |
| 変更前の撮影 | 11 枚（賽銭箱は未作成） | `qa/issue87-before-*.jpg` |
| diff | 作成 107（アセット 91・部品 10・スロット 6）、更新 7（三角形を増やした 5 種と常香炉の煙の位置。外接箱が 1.5〜18mm 変わったため）、削除 0 | `issue87-diff.json` |
| 取り込みの内訳 | 20 種のテクスチャ（albedo・法線・詰めた MetallicMap、発光は 6 種）、props の Meshy の 18 種の持ち主のメッシュ（共有した StaticMesh）と常香炉の煙、traffic のエアカー 2・ドローン 1、賽銭箱のメッシュとテクスチャ 2 | `issue87-diff.json` |
| apply（`--prune` なし、03:07〜03:08） | スロット作成 6・更新 7・削除 0、部品の追加 10・更新 88・削除 0、取り込み 91 | `apply-issue87.json` |
| もう一度の apply | 書き込み 0 件 | `apply-issue87-again.json` |
| その後の diff | 変更 0 件、no-op 1988 | `issue87-diff-after.json` |
| `resoloop test` | 14/14 成功 | `test-issue87.json` |

## inspect

| 対象 | 確かめたこと |
|---|---|
| 共有した StaticMesh | 招き猫の持ち主 `props-e1-0-maneki-neko-1` の StaticMesh は波 4 と同じ `Reso_209BE`。`props-e3-0-maneki-neko-1` の MeshRenderer がそれを参照する。人力車の 2 台目は 1 台目の `Reso_209EE` を参照する（取り込み直しで中身だけが替わり、持ち主は移っていない） |
| 素材 `offering_screen` | UnlitMaterial（Opaque）、AtlasInfo 2×1・2 コマ、UVAtlasAnimator と TimeIntDriver |
| 客引きの albedo | `StaticTexture2D` `Reso_20A56` の URL が新しい `local://…png`、`CrunchCompressed` true |

## 撮影

12 か所の近景（`issue87_capture_manifest.py` の視点、1920×1080）を変更の前後で撮った。並べた画像は `qa/issue87-compare-{a,b,c,d}.jpg`、黒塗りの車の窓枠の等倍は `qa/issue87-compare-car-pillar-crop.jpg`。

- 反映の直後（03:10）は、風神・雷神・客引き・人力車・常香炉・おみくじ機が黒、または読み込み中の格子模様だった。Resonite が新しい 2048 の画像の Crunch 圧縮の版を作り終えるまでの順番待ちで、03:13 に風神とおみくじ機、03:32 までに全部が表示された。`qa/issue87-after-*.jpg` は全部が表示された後（03:33）の撮影
- 窓枠のギザギザが消え、ボンネットの縁とグリルが整い、常香炉の銘・雷おこしの箱の文字・招き猫の目がはっきりした
- 賽銭箱は本堂の外陣の前（中央の柱の間）にあり、札と決済の画面が階段の側から読める

## 利用者の確認と保存

- 2026-10-12 04:1x JST: 利用者が近景を確かめた（「見え方について確認した。いったん OK にする」）。重さの体感は聞いていない
- 2026-10-12 04:2x JST: 利用者がワールドを保存した（「保存は完了しました」）
- 04:29 JST: 保存後の diff は変更 0 件、no-op 1988（`diff-issue87-after-save.json`）。保存で画像の URL が `local://` から `resdb:///` に移っても、state の記録で対応が保たれた
