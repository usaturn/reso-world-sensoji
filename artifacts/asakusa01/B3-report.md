# asakusa01 B3（#77）段階 5 Meshy の生成 報告

- Issue: https://github.com/usaturn/create-reso-world/issues/77（親 #69）
- ブランチ: ワールドのローカル Git の `si/B3`（worktree `worlds/asakusa01-B3`）。文書は create-reso-world の `docs/asakusa01-B3`（push・PR なし、公開未実施）
- Plan: `docs/superpowers/plans/2026-10-11-asakusa01-b3-meshy-generation.md`（決めたことは K-1〜K-19）
- 操作の記録: `artifacts/asakusa01/meshy-log.md`、時間: `artifacts/asakusa01/timing-B3.md`
- 仕上げた物: `assets/meshy/<名前>/`（使い方は `assets/meshy/README.md`、利用条件は `assets/meshy/TERMS.md`）

## 結果

Spec 6.6 の 20 種をすべて作った。Meshy の消費は 45 件・700 クレジット（上限 900、残り 200。公式料金からの計算で、残高の照会はしていない）。
20 種とも三角形は目安以下で、物ごとの `resoloop blender export --preserve-hierarchy --pack-pbr` と `resoloop validate` が成功した。

| 名前 | 区分 | 三角形（元 → 削減後 / 目安） | 寸法 X×Y×Z (m) | テクスチャ | export | validate | 大きさ |
|---|---|---|---|---|---|---|---|
| fujin | statue | 787,848 → 19,600 / 20,000 | 1.46×1.16×2.60 | 2048px（albedo,metallic,normal,roughness） | 成功 | 成功 | 7.9 MB |
| raijin | statue | 778,118 → 19,600 / 20,000 | 1.43×1.53×2.60 | 2048px（albedo,metallic,normal,roughness） | 成功 | 成功 | 8.9 MB |
| vendor-droid | statue | 371,904 → 19,600 / 20,000 | 0.57×0.48×1.70 | 2048px（albedo,metallic,normal,roughness） | 成功 | 成功 | 7.4 MB |
| tout-droid | statue | 495,794 → 19,600 / 20,000 | 0.79×0.48×1.80 | 2048px（albedo,emission,metallic,normal,roughness） | 成功 | 成功 | 9.2 MB |
| drone | vehicle | 288,148 → 14,700 / 15,000 | 1.57×1.37×0.50 | 2048px（albedo,metallic,normal,roughness） | 成功 | 成功 | 6.8 MB |
| black-car | vehicle | 754,888 → 14,700 / 15,000 | 2.32×5.56×1.49 | 2048px（albedo,metallic,normal,roughness） | 成功 | 成功 | 6.5 MB |
| maneki-neko | prop | 272,696 → 4,900 / 5,000 | 0.31×0.30×0.60 | 1024px（albedo,emission,metallic,normal,roughness） | 成功 | 成功 | 3.1 MB |
| mask-rack | prop | 626,518 → 4,898 / 5,000 | 0.97×0.70×1.60 | 1024px（albedo,emission,metallic,normal,roughness） | 成功 | 成功 | 3.6 MB |
| bokken-stand | prop | 566,724 → 4,900 / 5,000 | 0.63×0.39×1.10 | 1024px（albedo,metallic,normal,roughness） | 成功 | 成功 | 3.3 MB |
| okoshi-display | prop | 1,484,810 → 4,900 / 5,000 | 1.28×1.27×1.00 | 1024px（albedo,metallic,normal,roughness） | 成功 | 成功 | 3.5 MB |
| ningyoyaki-display | prop | 1,244,538 → 4,900 / 5,000 | 1.70×1.70×0.98 | 1024px（albedo,emission,metallic,normal,roughness） | 成功 | 成功 | 3.6 MB |
| jokoro | prop | 1,209,830 → 4,900 / 5,000 | 2.00×1.60×2.39 | 1024px（albedo,metallic,normal,roughness） | 成功 | 成功 | 3.8 MB |
| omikuji-kiosk | prop | 330,608 → 4,900 / 5,000 | 0.60×0.65×1.70 | 1024px（albedo,metallic,normal,roughness） | 成功 | 成功 | 2.8 MB |
| stall-griddle | prop | 1,278,204 → 4,900 / 5,000 | 1.21×0.81×1.01 | 1024px（albedo,metallic,normal,roughness） | 成功 | 成功 | 3.6 MB |
| junk-pile | prop | 1,953,000 → 4,900 / 5,000 | 2.65×2.33×0.89 | 1024px（albedo,metallic,normal,roughness） | 成功 | 成功 | 3.5 MB |
| rickshaw-droid | statue | 1,480,778 → 19,600 / 20,000 | 1.54×2.59×1.90 | 2048px（albedo,metallic,normal,roughness） | 成功 | 成功 | 7.2 MB |
| aircar | vehicle | 298,378 → 14,700 / 15,000 | 2.31×5.06×1.20 | 2048px（albedo,emission,metallic,normal,roughness） | 成功 | 成功 | 6.2 MB |
| goldfish-tub | prop | 571,814 → 4,900 / 5,000 | 1.26×1.04×0.70 | 1024px（albedo,emission,metallic,normal,roughness） | 成功 | 成功 | 3.1 MB |
| prize-shelf | prop | 775,192 → 4,900 / 5,000 | 0.81×0.81×1.81 | 1024px（albedo,metallic,normal,roughness） | 成功 | 成功 | 3.7 MB |
| kadomatsu | prop | 744,450 → 4,900 / 5,000 | 0.73×0.59×1.59 | 1024px（albedo,metallic,normal,roughness） | 成功 | 成功 | 3.4 MB |

20 種、三角形の合計 200,898。すべて目安以下で export・validate とも成功

## 作り方

1. Meshy: text → preview（形だけ、`meshy-6`、20）→ 形を描画して確認 → refine（2K の PBR、10）。操作ごとに利用者の承認を得た（承認の記録は meshy-log）。preview の形が使えない 5 種は prompt を直して 1 回ずつやり直した
2. 仕上げ（`assets/meshy/tools/finish.py`、Blender 5.0.1）: wrapper の素材の検査 → 1 メッシュに結合 → 同じ位置の頂点を溶接 → 寸法（底面の中心が原点、高さ、正面 -Y）→（穴の多い 3 種だけ Voxel Remesh）→ Collapse で目安まで削減 → カスタム法線を消して 40° で平滑化 → 新しい UV → 元の高ポリから Cycles で albedo・metallic・roughness・emission・法線を焼き直す（発光マップは最大値が 32/255 未満なら捨てる）。最終レビューの修正で、この方式のまま 20 種を作り直した
3. 確認（`tools/process.sh`）: 3 方向の描画（`preview.png`）、export と validate（出力は Git 外の作業領域 `worlds/asakusa01-meshy/check/`）

## 見つかったこと

- **wrapper の不具合**: ワールド同梱（ResoLoop 由来）と create-reso-world の `scripts/meshy_blender.py` の `convert` は、法線マップ付きの GLB をすべて `tangent_normal_active_uv_required` で拒否する。Blender 5.0.1 の glTF 取り込みが Normal Map ノードに必ず `uv_map='UVMap'` を入れるため。Meshy の PBR の refine は必ず法線マップを持つので、今の wrapper では Meshy の refine を convert できない。既存の fixture テストに法線マップが無く見つかっていなかった。起票（create-reso-world と usaturn/resoloop）は利用者の指示を待つ
- **Meshy のメッシュは UV の継ぎ目ごとに頂点が分かれている**: そのまま強く削減すると島の縁が離れて暗いひび割れが出る。取り込みの `merge_vertices` は法線の違う頂点を結合しないので効かない。1e-6 の溶接で閉じた形になる（屋台の調理機材で縁の辺 110,504 本 → 0）
- **穴の多い形は Collapse に下限がある**: 藁の籠や積み重なったジャンクは穴が数百〜数千あり、Collapse が目安の手前で止まる。Voxel Remesh で穴を閉じてから削り、見た目は焼き直しで戻した（利用者が承認）
- **exporter は同じメッシュを共有するオブジェクトでもメッシュの asset を別々に書き出す**: 同じ種類を何か所にも置く B4 は、統合マニフェストで MeshRenderer の `Mesh` を同じ StaticMesh に向けないと、Resonite 側で使い回しにならない（README に記載）

## 共有のファイルの変更

なし（`sectors.py`・`materials.py`・`pipeline.py`・`layout.py`・`build.py` は変えていない）。B3 はセクタを持たないので、セクタのビルドの代わりに物ごとの export と validate を行った。

## 統合と実機で確かめてほしいこと（B4・C2・統合役へ）

- 置いたときの大きさ: 高さは目安（`assets.tsv`）で、ジャンクパーツは幅 2.6m、黒塗りの車は長さ 5.6m などの寸法になっている。置き場所に合わせて B4・C2 が拡大する
- 正面は Blender の -Y（Resonite の -Z）。乗り物と人力車は `yaw` で正面を -Y に向けた。置くときの向きは B4・C2 が決める
- 発光は EmissiveMap に入る。目に見えて光るのは人形焼き・招き猫・エアカー（側面の帯）・金魚すくい（金魚）・客引きドロイド（看板）・お面の陳列の 6 種だけで、この 6 種に発光マップがある（元の最大値は 185・114・136・86・86・78 / 255）。昼の光で見え方を撮影で確かめる。
- **Spec 5.2「眼が光る風神・雷神」「刀身が光る電脳木刀」は満たせていない（K-18）**。ほかの 14 種は Meshy の元の発光マップがほぼ黒で、焼いた最大値が 32/255 未満なので発光マップを捨てた（`meta.json` の `emission: {kept, max_255}`）。元の最大値は風神 18・雷神 9・売り子ドロイド 28・木刀立て 20・門松 20・ドローン 9・黒塗りの車 4・人力車 8・ほか 0〜7 で、目や刀身に信号が無い。アルベドの色でマスクを作ると金の角や銅鑼、緑の肌まで光るので、B3 はマスクを描かなかった。`EmissiveColor` を上げても `EmissiveMap` に掛かるだけで効かない。光らせるなら、後の段階で新しい UV に発光マスクを描くか、小さな発光パーツを足す。統合役は Spec 5.2 と 11 章を改訂してほしい
- Culling は書き出されない（PBS_Metallic の既定）。どれも閉じた形なので表からは問題ないはずだが、薄い葉（門松）や布（風神）の裏側の見え方を確かめる
- 人力車（やり直し後）は幌付きの 4 輪の車で、ドロイドは座席の陰で見えない。エアカーは車輪の付いたスポーツカー型（遠くを飛ぶので許容した）。Spec 5.2「ドロイドが引く人力車」とは違う形で、どちらも 1 回のやり直しの後に妥協して採った（K-19）。統合役は Spec 11 章に書いてほしい
- 門松は Voxel Remesh（K-17）で細い小枝が消え、葉の島が約 83 個、茎から離れて浮いている。正面のシルエットは約 9% 小さい。代案は Voxel Remesh なしの 5,198 三角形（目安を 4% 超える）で、利用者が承認した形を採った
- 撮影する視点: V1（雷門の風神・雷神）、V3（仲見世の売り子・商品）、V5（境内の常香炉・おみくじ機・屋台の物）、広場（人力車・客引き・黒塗りの車）、スカイツリーの周り（エアカー・ドローン）
- 三角形の合計は 20 種で約 20 万（1 体ずつ）。同じ種類を何か所にも置くと Spec 6.7 の全体の予算（60〜80 万）に効くので、B4 で置く数と使い回しを決める

## テストと静的検査

- `uv run pytest -q`: 90 passed（B3 はテストを足していないので既存の 90 件）
- `uvx ruff check --select F,E9 --line-length 120 modeling tests assets/meshy/tools`: All checks passed!
- テストは足していない。書いたコードは Blender の中で動く仕上げの道具で、守る挙動（目安以下、1 メッシュ、底面の中心、高さ、export・validate）は 20 種の実物で `tools/summary.py` が確かめる（AGENTS.md の採用基準）

## 所要時間

| 区間（JST、10-11） | 内容 | 時間 |
|---|---|---|
| 05:04〜05:14 | Issue・Spec・手順書・wrapper・料金・規約の確認、doctor、Plan | 10 分 |
| 05:14〜05:31 | 試しの 1 種、20 件の送信と収集、描画と仕上げの道具、wrapper の不具合の特定 | 17 分 |
| 05:31〜12:13 | 利用者の承認待ち | （6 時間 42 分） |
| 12:13〜12:27 | 19 件と 5 件の送信・収集、やり直しの確認、1 回目の仕上げ、README・TERMS | 14 分 |
| 12:27〜13:25 | ひび割れの原因の調査（焼き直し・UV・溶接）、削減の下限の調査、Voxel Remesh の試作と承認 | 58 分 |
| 13:25〜13:56 | 20 種の仕上げ直し、集計、報告 | 31 分 |
| 13:56〜14:08 | 担当とは別のレビュー（サブエージェント、約 11 分）。致命的 1 件（発光の記述）・重要 2 件（prompt の記録、エアカーの高さ） | 12 分 |
| 14:08〜14:12 | レビューの指摘の修正、完了報告 | 4 分 |
| 14:17〜14:35 | 最終の全ブランチのレビュー（SDD、opus、利用者の選択）。重要 1 件（発光）・軽微 8 件 | 18 分 |
| 14:36〜15:01 | 最終レビューの修正（発光マップの破棄、道具の堅牢化、README・記録）と 20 種の再実行（約 23 分） | 25 分 |

作業時間は承認待ちを除いて約 3 時間 9 分（2 回のレビューと修正を含む。14:12〜14:17 は集計していない）。主要な Task 別: 計画と事前確認 10 分、生成と形の確認 約 30 分、仕上げの道具と方式の調査 約 1 時間、仕上げと記録 約 30 分、レビューと修正 約 59 分。
