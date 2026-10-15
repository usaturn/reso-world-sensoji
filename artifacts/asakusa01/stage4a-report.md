# asakusa01 段階 4a（頭上と設備）の報告

- 日付: 2026-10-11
- Spec: `docs/superpowers/specs/2026-10-10-asakusa01-nova-asakusa-design.md`（r3。5.1・5.2・6.2・6.3・6.5・7 章の段階 4）
- Plan: `docs/superpowers/plans/2026-10-11-asakusa01-stage4a-overhead-fittings.md`（`3d5cb56`、Subagent-driven）
- Issue: https://github.com/usaturn/create-reso-world/issues/69
- 接続先: `ws://localhost:65098/`（段階 1 から同じセッション。所有ルート `Asakusa01_Asakusa` は `Reso_381E`。discover はこのポートを返すが、コマンドには `RESONITE_LINK_URL=ws://localhost:65098/` を付ける）
- ResoLoop: 0.1.0-preview.17.fork.20261009.g84c7932、Blender 5.0.1

## 反映した内容

- 段階 3 の最終レビューの残り: 縦樋を窓の列の境目に立てる（窓・室外機・店先を横切らない。25 本 → 20 本、ほかの部品と乱数の流れは段階 3 と同じ）、外装の床下の汚れを敷地の地面の高さにそろえる（床の縁の中から始まる）、閉じた殻のテストから `blockout` を外す
- 設備（持ち主の子。`meta["parent"]` → Blender の親子付け → `--preserve-hierarchy` で持ち主のスロットの下）:
  - 軒の LED: 雷門（マゼンタ）、宝蔵門・五重塔（シアン）、本堂（アンバー）、仲見世の 8 棟の庇（マゼンタとシアンを交互）
  - 監視カメラ: 雷門と宝蔵門の前後の頭貫に 2 台ずつ。堤防の川側の胸壁にカメラの柱 2 本（riverside、`levee-camera-w`・`-e`）
  - 雷門の前列の外側の柱 2 本にケーブル（壁板・格子の無い側だけを往復）
  - 五重塔の相輪のアンテナ（皿 3 枚とロッド 4 本）
- `overhead` セクタ（36 オブジェクト）: 提灯の列 12 本（赤と白、針金の端は庇の上の梁の中）、通りを渡るケーブルの束 8 本（裏の雑居ビルどうし、窓の列の中央で窓と床の縁の間の高さ）、裏路地のケーブルの束 16 本（店の裏壁の軒下から裏の棟の 1 階の床の縁の下へ）
- 照明 11 灯（点光源、影なし。持ち主のスロットの子）: 雷門と宝蔵門の大提灯の下、本堂の向拝の前、仲見世の 8 棟の店の奥

三角形（細分の後、Blender の値）: riverside 1,144、backdrop 12,260、gate 15,526、hozomon 32,210、hondo 36,674、precinct 35,792、nakamise 88,988、overhead 36,616。計 259,210（Spec 6.7 の 60〜80 万の内）。テクスチャ 18 枚、メッシュ 120。

- apply: スロット作成 75・更新 3、コンポーネント追加 128・更新 46、取り込み 102。削除 0。更新 3 件は共有の素材（`bldg_metal`・`bldg_glass`・`neon_red`）のスロットが、最初に使う riverside（カメラの柱）の下へ移ったもの（同じキーのまま）
- もう一度の apply は書き込み 0 件、削除の候補 0 件、`resoloop test` 成功
- pytest 90 件成功、ruff（F・E9）成功

## 実機での確認

| 項目 | 結果 | 根拠 |
|---|---|---|
| 構図・設備 | 10 枚とも撮影に成功。V3 で庇のマゼンタの LED、通りの上の提灯の列、店の奥の暖色の照明、宝蔵門のシアンの軒の LED。V1 で雷門の軒の LED、柱のケーブル、大提灯の下の照明 | `qa/stage4a-*.jpg` |
| 昼の発光 | LED は昼の光でも見える（Review Focus 2） | 同上 |
| 歩行 | 確認していない（当たり判定は変わらない。通りの上の物が 2.6m より上にあることはテストで確かめた） | — |
| ワールドの保存 | 未実施。最後にまとめて依頼する | — |

## 計画から変えた点（Task 3 のレビューの修正 3 回）

1. 修正 1（タスクレビューの I-1・I-2 と軽微 4 件）: 裏路地のケーブルが店の棟の裏の屋根の張り出しを貫通していた（5 本）。テストが layout の箱しか見ていなかった。→ 裏路地のケーブルを軒下から裏の棟の 1 階の床の縁の下へ、通りを渡るケーブルを窓の列の中央の窓と床の縁の間へ、提灯の針金を梁の中心へ、柱のケーブルを壁板の無い側の往復に、金具を壁の法線方向に。建物の部品と交差しないこと・門の壁板に入らないことのテストを追加。`nakamise.window_columns` を切り出した（動作は同じ）
2. 修正 2（再レビューの重大な指摘）: 修正 1 の高さの条件が全組で空になり、通りを渡るケーブルが 0 本になっていた。→ 帯の下限を 9.0m に、たるみを 0.8〜1.4m に。ケーブルがあることのテストを追加
3. 修正 3: そのテストが本数の下限だけを見ていた。→ 向かい合う組ごと・店の棟ごとに、金具の位置でケーブルの両端を確かめる形に
4. このため Task 4 のビルドは 3 回やり直した。計画の想定値から gate（15,526）と overhead（36 オブジェクト、36,616）の三角形が変わった

## 最終レビュー

判定は Ready（Critical 0、Important 0、Minor 8）。全文は `stage4a-final-review.md`（この報告と同じフォルダ）。

| 指摘 | 対応 |
|---|---|
| M-1 仲見世 e3・e4 の店の照明がシャッターの奥にある（テストは棟の箱しか見ない） | 4b の最初の Task。照明を開いた店の区画に置き、区画にシャッターが無いことをテストする |
| M-2 頂点色の種が assembly の並び順（`SEED + k`）で決まり、設備を挟むと関係の無い物の汚れの模様が変わり、メッシュの取り込み直しが増える | 4b の最初の Task。種を名前から作る（例: `SEED + zlib.crc32(name)`） |
| M-3 頭上の物と建物の部品の照合が頂点だけ・nakamise だけ・名前で除外 | 4b の最初の Task。中心線を 5cm おきに見て、gate・hozomon も相手にし、除外を針金の両端とブラケットに絞る。名前で部品を選ぶテストに空振りの検査を足す |
| M-4 同じ組の 2 本の束が同じ取り付け位置を選び、ブラケットが重なる（`cables-street-03`/`-04`、`cables-alley-03`/`-04`） | 4b で overhead を作り直すときに `rng.sample` で別の列を選ぶ |
| M-5 五重塔のアンテナが V5 から読めない | 段階 7 |
| M-6 描画の数が 64 → 120（素材の枠 248 → 383） | 段階 7。保存を依頼するときに重さの体感も聞く |
| M-7 通りを渡るケーブルが全部同じ高さで通りに直角 | 段階 7 |
| M-8 4b への申し送りに Spec 5.2 の残りと `signage` セクタの扱いが無い | 下の申し送りに追記した |

## 段階 4b への申し送り

- 試作を `artifacts/asakusa01/stage4b-prototype/` に退避した（README を参照）。4b の Plan はこの試作から作る: Task 1 文字の仕組み（フォント、Pillow、看板のテクスチャ、素材の `image`・`unlit`・`sprite`・`scroll`）、Task 2 配置（店の看板・シャッターの LED 画面・電光掲示板・袖看板・屋上広告・提灯の帯・協賛ホロ・案内ホロ）、Task 3 統合マニフェストで Unlit に変換してコマ送りとスクロールの部品を付ける
- 店の棟の庇の上の梁は提灯の針金の端を受けている。電光掲示板は梁の下（4.92〜5.16m）に置き、針金（5.35m）と干渉しないことを試作で確かめた
- のぼり旗は通りに柱を立てる場所が無いので作らない（看板・暖簾で「文字の洪水」を作る）。ホロの値札は段階 5 の商品と一緒に作る
- 段階 3 の最終レビューの M-4（セクタをまたぐ部品どうしの離隔）は、4b の浮いたホロについて試作でテストを加えた
- Spec 5.2 の残りの割り振り（最終レビュー M-8）: 4b = 雷門の大提灯の電子ペーパーの帯、本堂の電子表示付きの大提灯、仲見世の看板・閉まった店の LED 画面・屋根の上の LED 看板・電光掲示板・ホロの吊り飾り、宝蔵門の協賛企業のホロ、広場の多言語のホロ案内板。段階 5 = 河渡連合の詰所と代紋入りの提灯、商品・売り子・ホロの値札、屋台、人力車・客引き・黒塗りの車（Meshy）。段階 6 = 堤防の広告ブイと LED 画面を積んだ広告船、遠景の巨大 LED 広告、空の交通。のぼり旗は作らない（通りに柱を立てる場所が無い）
- セクタの扱い: 建物に付く看板は持ち主のセクタで作る（Spec 6.2。6.3 の `signage` セクタは作らない）。独立した物（広場の案内ホロ、仲見世の入口のホロ）は近くの建物のセクタ（gate）に置く。Spec 11 章に記録する
- `led` の素材は backdrop の大画面と共有している。4b の画面・文字は新しいキーの素材にする

## 所要時間

`timing.md` の「段階 4a」の表を参照。計画づくり（試作を含む）約 35 分（段階 3 の最終レビューと並行）、実装（Task 1〜3、レビューと修正 4 回を含む）約 30 分、Task 4〜6 約 20 分（ビルドのやり直しを含む）。

## SDD の判断の記録（台帳から写した）

- Ruling: snapshot-diff reviews; implementers haiku (complete verified code), task reviewer sonnet; Task 4 run by the controller — cost if wrong: extra fix rounds
- Ruling: no walk check (colliders unchanged; overhead clearance tested); world save at the end of the issue run — cost if wrong: an unsaved world until the user saves
- Ruling: the one-line test assertion of Task 2 fix round 1 re-reviewed by the controller — cost if wrong: a weak assert stays
- Ruling: Task 3 fix round 1 took I-1, I-2 and M-1..M-4 (prototype-verified; the two new tests fail on the old code) — cost if wrong: one more fix round
- Ruling: Task 3 fix round 2 = band from 9.0 m under top - 0.8, sag 0.8-1.4, one draw for the far end's target, and a presence test — cost if wrong: one more round
- Ruling: Task 3 fix round 3 (test only) re-reviewed by the controller: the per-pair / per-row check fails on the round-1 bug — cost if wrong: a weak test
- Parked minors: Task 1 (the downspout test passes vacuously with no downspouts; a picked span without a seam has no downspout; five buildings have no lip on the top slab line), Task 2 (five minors in task-2-review.md), Task 3 (m-2: exclusions by part name)
