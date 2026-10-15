# asakusa01 段階 2b（和の素材）の報告

- 日付: 2026-10-11
- Spec: `docs/superpowers/specs/2026-10-10-asakusa01-nova-asakusa-design.md`（r3。6.2・6.4・7 章の段階 2b）
- Plan: `docs/superpowers/plans/2026-10-11-asakusa01-stage2b-japanese-materials.md`（`2ae02d0`、Subagent-driven）
- Issue: https://github.com/usaturn/create-reso-world/issues/69
- 接続先: `ws://localhost:65098/`（段階 1 から同じセッション。所有ルート `Asakusa01_Asakusa` は `Reso_381E`）
- ResoLoop: 0.1.0-preview.17.fork.20261009.g84c7932、Blender 5.0.1、NumPy 2.5.3（テクスチャの焼き込みだけ）

## 反映した内容

テクスチャ 6 種（albedo と normal で 12 枚。`artifacts/asakusa01/textures/`）:

| 面 | 素材 | 1 枚の大きさ | 画素 |
|---|---|---|---|
| `kawara`（本瓦葺） | `wa_tile` | 2.4 m | 2048 |
| `lacquer`（朱塗り） | `wa_vermilion` | 2.0 m | 1024 |
| `wood`（古材） | `wa_wood` | 2.0 m | 1024 |
| `plaster`（漆喰） | `wa_plaster` | 3.0 m | 1024 |
| `stone`（切石） | `wa_stone` | 2.4 m | 1024 |
| `paving`（石畳） | `wa_paving`（敷地の地面） | 4.0 m | 2048 |

細分（`geometry.refine`、辺 1.5 m）の前後の三角形:

| セクタ | オブジェクト | 細分の前 | 細分の後（Blender） |
|---|---|---|---|
| gate | 2 | 5,906 | 11,782 |
| hozomon | 3 | 17,070 | 30,610 |
| hondo | 4 | 13,870 | 35,530 |
| precinct | 1 | 21,440 | 33,276 |
| riverside | 4 | 728 | 728 |

主役の 4 棟は細分の前で 58,286（上限 10 万）、細分の後で 111,198（1.9 倍）。細分で増えた分の内訳は、屋根面 10,856 → 15,392、軒裏 10,856 → 15,392、そのほか 36,574 → 80,414（最終レビューの集計）。

- 頂点色: `family` を持つ素材のオブジェクト 10 個に、跳ね汚れ・雨だれ・角の擦れ・色むらと AO（届く距離 1.2 m、強さ 0.7）を付けた。統合マニフェストで 12 種の素材を PBS_VertexColorMetallic にした（キーは `vc_` 付き。下の「計画から変えた点」1）
- テクスチャはセクタごとの写しを中身の sha256 で 1 つにまとめた（12 枚を各 1 回だけ取り込む）
- apply（`--prune --yes`）: スロット作成 13・削除 1、コンポーネント追加 25・更新 22・削除 12、取り込み 23。削除は古い PBS_Metallic の素材 12 と地面の古い provider のスロット 1 で、diff の一覧と一致
- もう一度の apply は書き込み 0 件、削除の候補 0 件、`resoloop test` 成功
- pytest 69 件成功、ruff（F・E9）成功（最終レビューの修正の後）

## 実機での確認

| 項目 | 結果 | 根拠 |
|---|---|---|
| 構図・素材 | V1〜V7 と全景の 8 枚とも撮影に成功。瓦の筋が屋根の 4 面とも斜面に沿い、朱塗り・漆喰・切石・石畳が付き、暗くなりすぎていない | `qa/stage2b-*.jpg` |
| 歩行 | 確認していない（当たり判定と歩ける形は変わらないため。計画どおり） | — |
| ワールドの保存 | 未実施。利用者の「いったん確認はなしで、最後まで進めてください」の指示により、最後にまとめて依頼する | — |

## 計画から変えた点

1. 実機の diff が `APPLY_VALIDATION_FAILED` で止まった（48 件の `COMPONENT_MEMBER_NOT_FOUND`。`VertexColorTarget` などは Reflection では PBS_VertexColorMetallic のメンバーとして見える）。ResoLoop は、同じキーのまま型を変えたコンポーネントを古い型のメンバーで検査する。頂点色の素材に新しいキー（`vc_` + export のキー）を付け、`$component:` の参照を書き換えて回避した。古い素材は削除の候補になるので、一覧を確かめてから `--prune --yes` で消した
2. 最終レビュー（opus）の重要な指摘 2 件と軽微な指摘 4 件を修正した（テスト 4 件を追加、1 件を変更。修正前のコードで 5 件が失敗することを確かめた）。実機への反映は段階 3 の最初の apply にまとめる（全セクタを作り直すため）
   - I-1: 一部のセクタだけ作り直すと、統合のときに後のセクタの素材が `<sector>-mat_...` に改名され、頂点色の素材に変換されずに PBS_Metallic のまま残っていた（エラーも出ない）。キーを先頭からではなく途中から探すようにした
   - I-2: 投影の UV（壁・地面）が屋根の明示の UV と左右逆で、外から見て鏡像だった。今の 6 種は左右対称なので見た目は変わらないが、段階 3・4 で向きのある模様を投影で貼ると鏡像になる。外向きの法線で投影し、地面の V を北向きにした
   - M-1: 軒裏の木目が勾配 25.8° を境に向きが変わり、継ぎ目ができていた。軒裏に斜面の UV を与えた
   - M-2: 屋根の板の縁の面は明示の UV の面積が 0 で、テクスチャの 1 行が引き伸ばされていた。面積 0 の面は投影に戻す
   - M-3: 頂点色の素材の改名が `$member:<key>.Field` の参照を書き換えていなかった。統合の参照の書き換え（`merge._rewrite_references`）を使う
   - M-6: 汚れのテストが調整用の値（0.85 倍）に依存していた。低い位置の方が暗いことだけを確かめる

## 段階 3 への申し送り

- 最終レビューの修正（上の 2）を実機に反映するため、段階 3 では riverside・gate・hozomon・hondo・precinct も作り直す（UV が変わる）
- `blockout` セクタを外す（段階 2a の最終レビュー M-6）。仲見世の店の棟と雑居ビルが最後の仮置きを置き換えるので、仮置き 36 個と `sector-blockout` のスロットが削除の候補になる。一覧を確かめてから `--prune --yes` で消す
- 三角形の予算（Spec 6.7 の全体 60〜80 万）は、細分の後の値（ビルドのレポートの `triangles_blender`）で集計する（最終レビュー M-4）。テストの 10 万の上限は細分の前の値
- ビルドのループで、AO を焼いたオブジェクトの数（`ao.baked`）が頂点色を付けたオブジェクトの数と違えば止める（最終レビュー M-7。AO の焼き込みの失敗はレポートの `ao.error` に残るだけで、ビルドは成功する）
- 素材の数（export の「More than 8 materials」）: 1 つの物を 1 メッシュにする方針（AGENTS.md）では、建物 1 棟が瓦・朱塗り・木・漆喰・石・金具などの素材を持つので、警告は避けられない。素材ごとのサブメッシュとして描かれ、表示の問題は無い。素材をまとめる（テクスチャのアトラス）のは段階 7 で重さが問題になったときだけにする（最終レビュー M-5 の判断の記録）
- ResoLoop の挙動（同じキーのまま型を変えると古い型で検査する）は、段階 4 で素材を Unlit・Fresnel などに変えるときにも起きる。新しいキーを付けて回避する。usaturn/resoloop への Issue の起票は、外部への公開になるので利用者の指示を待つ（最終レビュー M-8）
- 先送りした軽微な指摘: アセットの共有が同じキーの最初のアセットとしか比べない（3 つ目のセクタが別の写しを持ち得る）、本堂の側面・背面の母屋が組物の先から約 0.05 m ずれる（軒下に隠れる。段階 7）

## 所要時間

`timing.md` の「段階 2b」の表を参照。実装（Task 1〜3、レビューと修正を含む）約 11 分、実機（Task 4・5）約 5 分、最終レビュー約 14 分と修正約 4 分。計画づくり（試作を含む）は段階 2a の実機作業と並行。

## SDD の判断の記録（台帳から写した）

- Ruling: snapshot-diff reviews (untracked project), implementers do not commit — cost if wrong: none
- Ruling: no walk check in T5 (colliders and walkable shapes unchanged); world save is requested at the end of the issue run (user said no confirmations) — cost if wrong: an unsaved world until the user saves
- Ruling: Task 3 (tool run with exact expected outputs) reviewed by the controller comparing the outputs, not a reviewer subagent — no code changed — cost if wrong: a missed tool-output anomaly, caught at the live diff
- Ruling: give converted materials new keys (vc_ + exported key) and rewrite $component references in pipeline.vertex_colour_materials; old PBS_Metallic components become --prune candidates (verify the delete list before --prune --yes) — cost if wrong: one extra rename layer in the manifest
- Ruling: final-review fix wave = I-1, I-2, M-1, M-2, M-3, M-6 — all offline; rebuild of every textured sector and the live apply go into stage 3's first apply — cost if wrong: stage 2b live state lags the code until stage 3 apply
- Ruling: M-4/M-7 go into the stage 3 plan; M-5/M-8 recorded in this report (no new GitHub issue without the user's instruction — outward-facing) — cost if wrong: a later stage repeats the check by hand
- Ruling: (b)/(c) of I-1 (raise on a leftover worn PBS_Metallic, stop on the same key with other content) not taken — (a) removes the silent loss; a deliberate stage-7 tweak rebuilds the sectors that use the material — cost if wrong: two versions of a material coexist until the other sectors are rebuilt
- Ruling: the final fix was applied by the controller (pure transcription of a prototype-verified patch) and re-reviewed by a separate reviewer — cost if wrong: none (the re-review gates it)
