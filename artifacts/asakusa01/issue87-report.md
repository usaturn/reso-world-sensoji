# asakusa01 #87 Meshy の物の見た目の改善と本堂の賽銭箱 報告

- Issue: https://github.com/usaturn/create-reso-world/issues/87（親 #69 は close 済み）
- ブランチ: ワールドのローカル Git の `si/87`（worktree `worlds/asakusa01-87`）。`main` へのマージは `b9f2083`（xatlas の版、実機には反映していない）と `379c5c6`（open3d の版、反映した）
- Plan: create-reso-world の `docs/superpowers/plans/2026-10-11-asakusa01-87-meshy-quality.md`、Spec r8（`docs/asakusa01-nova-asakusa`、公開未実施）
- 実機の結果: `issue87-live-results.md`、時間: `timing-87.md`

## 結果

### Meshy の 20 種

手元の原本（`worlds/asakusa01-meshy/content/generated/meshy/<名前>-refine/source/model.glb`）から 20 種を仕上げ直した。Meshy の新しい生成（クレジット）は使っていない。変更前（B3）の仕上げは `worlds/asakusa01-meshy/b3-finish/` に写してある。

| 項目 | 変更前（B3） | 変更後（#87） |
|---|---|---|
| UV | 削減した形を Smart UV Project（66°）で展開 | open3d 0.20.0 の UVAtlas（`compute_uvatlas`、`max_stretch` 1/6、余白 4px） |
| UV の使用率（`meshy-texel/texel.py`） | 5〜47% | 43〜70%（60% 以上は 9 種、56〜60% が 8 種、人力車 43%・屋台の調理機材 49%・お面の陳列 56%） |
| 島・チャートの数 | 664〜6,485 | 18〜1,748 |
| テクスチャ | 彫像・乗り物 2048、小物 13 種 1024 | 20 種とも 2048（Meshy の原本と同じ） |
| 焼きのサンプル数 | 4 | 16 |
| 三角形 | 黒塗りの車 14,700、人力車・風神・雷神 19,600、常香炉 4,900 | 39,200、29,400、14,700（ほかの 15 種は同じで、外接箱も同じ） |

画素の細かさ（2048 換算の px/m、`meshy-texel/texel-props-traffic-issue87.txt`）: 黒塗りの車 92 → 163、人力車 98 → 290、風神 215 → 495、雷神 207 → 518、常香炉 約 100（1024 で 201 の半分）→ 374、売り子 586 → 1,061、客引き 452 → 984、おみくじ機 約 270 → 705。

近景の比較:
- Blender の比較: `meshy-texel/issue87-closeups-open3d/<名前>.png`（上が B3、下が #87）
- 試作: `meshy-texel/proto87/`
- 実機の変更前後: `qa/issue87-compare-{a,b,c,d}.jpg`・`qa/issue87-compare-car-pillar-crop.jpg`

利用者が指摘した黒塗りの車の窓枠のギザギザは消えた。ボンネットの縁のしわとグリルの角張りは減り、ナンバー・箱の文字・常香炉の銘も読めるようになった。

### 本堂の賽銭箱

`props` セクタに手続き的に作った（物 `props-offering-box`）。

- 置き場所: 本堂のポーチの上、中央の 2 本の柱の間・柱の手前
- 形: 幅 3.6m・奥行き 0.8m・高さ 0.95m
- 作り: 黒漆の台と縁、上面の桟 6 本、金の角金具、前面の「賽 銭」の札（金の筆文字）、手をかざす決済の画面（「かざして / お賽銭」と「TAP TO / OFFER」を 2.5 秒ごとに切り替える）、読み取り板と前の LED
- 当たり判定: layout の塊 `offering-box`（画面まで覆う 1.55m）
- 三角形: 512（細分の後）

### 予算と検証

| 項目 | 結果 |
|---|---|
| 全体の三角形（細分の後） | 344 物・757,896（波 4 は 343 物・683,908。Spec 6.7 の 60〜80 万の内側） |
| props の三角形 | 389,214（`PROPS_BUDGET` 400,000 の内側。上限は Spec r8 で 32 万から上げた） |
| pytest | 199 件成功（`main` の 195 件 + 賽銭箱 1 件 + UV の `manifold` 3 件） |
| ruff | `uvx ruff check --select F,E9 --line-length 120 modeling tests assets/meshy/tools` 成功 |
| 物ごとの export・validate | 20 種とも成功（`tools/summary.py`） |
| 統合マニフェストの validate | ok・issues 0（mesh 232・texture 124、BoxCollider 87、UnlitMaterial 27） |
| ビルドしないセクタ | 10 セクタの export が波 4 の写しとバイト単位で同じ。組み立てのハッシュが変わったのは `props` だけ。画像は賽銭箱の 2 枚が増えただけ |
| 実機 | diff の作成 107・更新 7・削除 0、apply の後のもう一度の apply が書き込み 0 件、diff 0 件、`resoloop test` 14/14 |

## 途中で変えたこと

1. **UV の道具を xatlas から open3d に替えた**: 最初は xatlas-python で 20 種を作った。書き出したメッシュを #87 の表と同じ道具（`texel.py`）で測ると、使用率は 40〜65% だった。それまで xatlas の `utilization`（余白を含めてチャートが覆う画素の割合、61〜83%）を使用率として報告していたのは誤りだった。xatlas には Python 3.14 の配布物が無く、Python 3.12 で別に動かす回避もしていた。利用者の指示（「特に理由がなければ次回から open3d を使用して」「libEGL.so.1 を入れていいよ」）で open3d の UVAtlas に替え、20 種を作り直した。xatlas の版（`7d26ad5`）は実機に反映していない
2. **システムのライブラリ**: open3d は `libEGL.so.1` と `libGL.so.1` が無いと読み込めない。apt で `libegl1`・`libgl1` を入れた。Dev Container の定義には入っていないので、rebuild すると消える。仕上げをやり直すときは入れ直すか、`.devcontainer` に足す（create-reso-world の別の作業）
3. **UVAtlas が多様体でない形を拒んだ**: 人形焼きの陳列で「Non-manifold mesh」になった。Voxel Remesh の後に削った形に、同じ 3 頂点で表と裏が向き合った面の組が 71 組あった。`uvatlas_uv.manifold` で、そのような面と頂点の扇の周りだけ頂点を分けてから展開する（UV は面の角ごとに書き戻すので、形は変わらない）。該当は Voxel Remesh をかけた 3 種だけ（人形焼き 213、ジャンクパーツ 1,542、門松 174 頂点）

## 見つかったこと

- **反映の直後は Meshy の物が黒く見える**: 2048 の画像を 70 枚あまり取り込み直したので、Resonite が裏で行う Crunch 圧縮の版の作成が順番待ちになった。風神・雷神・客引き・人力車・常香炉・おみくじ機は、反映から最大で約 24 分のあいだ黒、または読み込み中の格子模様で表示された。部品は新しい画像を正しく参照していて（`StaticTexture2D` の URL は新しい `local://`）、待つだけで全部表示された。次に大量の画像を取り込むときは、撮影の前に表示を確かめる
- **テクスチャのメモリ**: 小物 13 種を 1024 から 2048 に上げたので、Meshy の物のテクスチャは約 2 倍（約 270MB の見込み）になる。重さは利用者が体感で確かめる

## レビュー（担当とは別、サブエージェント）

| 回 | 対象 | 結果 | 採否 |
|---|---|---|---|
| 1 | xatlas の版のコード（`main..si/87`） | Critical・Important なし、Minor 3 件 | 致命的でないので直さない。xatlas の余白の記録と README の使用率の書き方は、open3d に替えたことで当てはまらなくなった。決済の画面が支柱から 6〜16mm 浮いている件は、手の届く距離で斜めから見たときだけ見える隙間として残す |
| 2 | open3d への切り替え（`def4b07..si/87`） | Critical・Important なし、Minor 2 件（`split` を meta に残していない、テストの組み立てが読みにくい） | 致命的でないので直さない。分けた頂点の数はこの報告とコミットのメッセージに書いた |

## 残り

- 完了: 利用者が近景を確かめ（2026-10-12 04:1x JST「いったん OK」）、ワールドを保存した。保存後の diff は 0 件（04:29 JST）。#87 を閉じる
- 続きの Issue: #89（反映の直後に黒く見えた件の検証）、#90（Meshy の仕上げの知見の文書化とスキル化）、#91（open3d を Dev Container に組み込む）、#92（このワールドを専用の GitHub のリポジトリで管理する）
- 風神・雷神の眼と電脳木刀の刀身の発光（B3 の K-18）、レーザー銃の射的の銃は作っていない（#87 の範囲外）
- 引き継ぎの H-6（`tests/test_fittings.py` の `== 8`）は、このファイルを触っていないのでそのまま
