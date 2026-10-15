# asakusa01 段階 2a（主役の建物の形）の報告

- 日付: 2026-10-11
- Spec: `docs/superpowers/specs/2026-10-10-asakusa01-nova-asakusa-design.md`（r3 `2cad4ab` 承認、五重塔の位置の更新 `8b5eea8`）
- Plan: `docs/superpowers/plans/2026-10-11-asakusa01-stage2a-main-building-shapes.md`（`5a6f974` 承認、Subagent-driven）
- Issue: https://github.com/usaturn/create-reso-world/issues/69
- 接続先: `ws://localhost:65098/`（段階 1 のセッションが開いたまま。所有ルートの ID は段階 1 と同じ `Reso_381E`）
- ResoLoop: 0.1.0-preview.17.fork.20261009.g84c7932、Blender 5.0.1

## 反映した内容

| セクタ | オブジェクト | 三角形 |
|---|---|---|
| gate（雷門、大提灯） | 2 | 5,186 |
| hozomon（宝蔵門、提灯 3 基、大わらじ） | 3 | 13,694 |
| hondo（本堂 `hondo-hall`、大提灯、両脇の塀 2） | 4 | 10,710 |
| precinct（五重塔 `gojunoto`） | 1 | 17,872 |
| blockout（仮置き。置き換えた 6 個を除く） | 36 | 496 |
| backdrop（遠景。乱数の流れの分離で 1 回だけ組み直し） | 14 | 12,260 |
| riverside（変更なし） | 4 | 728 |

主役の 4 棟は合計 47,462 三角形（上限 10 万）。

- 段階 1 の申し送り 3 件を実装: 乱数の流れを群ごとに分ける（`layout.stream`）、仮置きを担当のセクタごとに外す（mass の `sector`）、門の開口を門の中心から計算する
- apply（`--prune --yes`）: スロット作成 35・更新 30・削除 6（置き換えた仮置き `gate-kaminarimon`・`gate-hozomon`・`hondo`・`pagoda`・`wall-w`・`wall-e`。オフラインの予測と一致）、コンポーネント追加 38・更新 65、メッシュの取り込み 43（新規 10、内容が変わった 33）
- もう一度の apply は書き込み 0 件。削除の候補 0 件。`resoloop test` は 9 件すべて成功
- pytest 45 件成功、ruff（F・E9）成功（最終レビューの修正の後）

## 実機での確認

| 項目 | 結果 | 根拠 |
|---|---|---|
| 構図 | V1 で雷門と大提灯の全体、V2 で宝蔵門の右上にスカイツリーと左に五重塔の相輪、V4 で宝蔵門の二層と大提灯・青銅の灯籠、V5 で宝蔵門の北面の大わらじ・五重塔の全体・本堂の向拝、V7 で抜けの先にトーキョー・タワー（上半分） | 実機の撮影 `qa/stage2a-{v1..v7,overview}.jpg`。Blender の描画 `preview/stage2a-*.png` と同じ構図 |
| 歩行 | 問題なし（門の通り口、像の区画に入れない、本堂の階段・縁側・高欄、五重塔の基壇、段階 1 の持ち越し: 堤防の階段・外周・スポーン） | 利用者の歩行確認 |
| 重さ | 気にならない | 利用者の回答 |
| ワールドの保存 | 利用者が保存。保存後の diff は作成・更新・削除 0 件。メッシュの参照先はこのセッションでは `local://` のまま | `diff-after-save-stage2a.json` |

## 計画から変えた点

1. `wa.lathe` の平らな蓋の向きを直した（Task 3 のレビュー。蓋の辺が側面と同じ向きで、提灯の天地の面が裏返っていた）。辺の向きがそろっていることを確かめるテスト（`_paired_edges`）を `test_wa.py` に加え、Task 4 で全セクタの閉じた部品にも広げた
2. 五重塔を北へ 3m 動かした（Z 106〜118 → 109〜121。Task 8 の描画で、宝蔵門の下層の屋根と五重塔の最下層の屋根の軒先が触れ合うほど近かった）。あわせて視線の検査の視点（-22, 120）を（-22, 123.5）に、V5 の方位を 261° から 265° にし、主役の建物どうしの部品が平面で 1m 以上離れていることのテストを加えた。Spec の五重塔の位置も更新した
3. Task 5〜7 は同じ形の作業なので、1 回の依頼と 1 回のレビューにまとめた
4. 最終レビュー（opus）の重要な指摘 2 件を修正: I-1 `Roof.gables()` が屋根の中心 X = 0 を前提にしていた（中心をずらした屋根で妻壁が屋根を突き抜ける。今の 4 棟は中心が X = 0 なので形は変わらない）、I-2 本物の建物が置き換える仮置きと同じ名前を使わないことのテスト。どちらもテストを追加

## 段階 2b への申し送り

- 和の素材のテクスチャは slum02 の `surfaces.py`・`vcolor.py`・`postprocess.py` を写して入れる（Spec 6.2・6.4）。単色の `wa_*` を置き換える。素材の数を減らす（export の「More than 8 materials」が backdrop・gate・hozomon・hondo で出ている）
- 瓦のテクスチャは屋根の流れに沿わせる。`wa.Roof` の屋根面は、行が軒からの距離 `d`、列が軒に沿った位置の格子なので、U = 軒に沿った位置、V = 軒から斜面に沿った長さ、で頂点ごとの UV を与えられる。`geometry.MeshData` に UV を持たせ、`blender_io.create_object` で使う変更が要る。面ごとの投影（`uv.world_face_uvs`）は原点から遠い所で面の境目の瓦の筋がずれる
- 先送りした軽微な指摘（SDD の台帳から）: 素材 `test_wa` の裳階の頂部の検査が緩い、`lathe` が輪郭の高さの増加を検査しない、`precinct` の `apex` がループの else 節でだけ代入される、組物の骨組みの処理が 3 棟で重複している（計画のコードどおり）、本堂の向拝の部品の選別が部品名の「ridge」に頼っている、距離のテストが軸に沿った箱で判定する（安全側）、`blockout` の `m["sector"]` は sector の無い mass で KeyError、`tests/test_layout.py` の末尾の空行
- 段階 1 から持ち越した軽微な指摘（`stage1-report.md` の一覧）は、この段階では触れていない

## 所要時間

`timing.md` の「段階 2a」の表を参照。計画づくり（試作を含む）約 52 分、実装（Task 1〜8、レビューと修正を含む）約 25 分、実機（Task 9・10）約 5 分と利用者の確認。

## SDD の判断の記録（台帳から写した）

- Ruling: implementers do not commit; controller snapshots modeling/tests/pyproject/timing.md before each task under snap/taskN-before and builds review packages with `diff -ruN -x __pycache__` — project is untracked (AGENTS.md: no branch/commit for worlds) — cost if wrong: none, git history unaffected.
- Ruling: T1's V7 corridor test passes before the change by design (regression guard for the reshuffle) — plan states it — cost if wrong: one test that never went RED.
- Ruling: Tasks 9-11 run in the controller (user interaction, live Resonite) — subagents cannot ask the user — cost if wrong: none.
- Ruling: implementer model haiku (plan carries complete verified code; transcription), task reviewer sonnet — cost if wrong: extra fix rounds.
- Task 3: Ruling: lathe flat-cap winding (plan-mandated code, wa.py lathe) is a real defect — fix it (Spec 6.2/plan constraint: closed outward shells; caps would be back-face culled on the lanterns) and add an edge-pairing check to test_wa — cost if wrong: none (geometry only gets consistent); plan text's wa.py/test_wa.py now differ from the implementation, to be recorded in the plan's completion notes
- Ruling: Task 4 also asserts `_paired_edges` (imported from tests.test_wa) in test_closed_shapes_are_outward for every closed part of blockout/backdrop/buildings — the Task 3 defect showed signed volume alone misses inconsistent winding; probe on the prototype: all parts of all six closed sectors pass — cost if wrong: one extra assertion to relax
- Ruling: Tasks 5-7 batched into one implementer dispatch and one review (same shape: register sector + add verified module, no new tests) — cost if wrong: a single larger review package
- Ruling: promote the Task 5-7 minor (Hozomon skirt eave vs pagoda tier-0 eave crowding) to a fix after Task 8 — preview shows the eaves nearly touching; move the pagoda mass to Z 109..121 (centre Z ~115), viewpoint (-22, 120) -> (-22, 123.5), V5 bearing 261 -> 265, add test_main_buildings_keep_their_distance (parts of different buildings >= 1 m apart in plan; RED before, 42 passed after, verified on the prototype); rebuild/export precinct + manifest; Spec r3 4.1 text Z +112 -> +115 — under the user's "推奨案で最後まで" authority — cost if wrong: one layout tweak to revert
- Ruling: M-1 (Hondo pillars overhang the base by 0.5 m), M-3 (zero-area gable faces), M-4 (roof part names without prefix), M-8 (keep the APPLY_ASSET_MIGRATION_UNVERIFIED stop rule) go into the stage-2b plan — they touch meshes 2b rebuilds anyway — cost if wrong: visible until 2b is applied
- Ruling: M-2 (pillars/sandals outside colliders), M-5 (roofs() accessor for eave LEDs), M-6 (retiring the blockout sector) are deferred to stages 7, 4 and 3 respectively — cost if wrong: none now (walk test passed)
- Ruling: M-7 handled in Task 11 (plan completion notes: lathe fix, _paired_edges, pagoda move 8b5eea8, final test count)
