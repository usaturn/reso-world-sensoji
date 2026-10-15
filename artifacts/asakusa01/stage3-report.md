# asakusa01 段階 3（仲見世）の報告

- 日付: 2026-10-11
- Spec: `docs/superpowers/specs/2026-10-10-asakusa01-nova-asakusa-design.md`（r3。4.1・5.2・6.7・7 章の段階 3）
- Plan: `docs/superpowers/plans/2026-10-11-asakusa01-stage3-nakamise.md`（`bbc4aa3`、Subagent-driven）
- Issue: https://github.com/usaturn/create-reso-world/issues/69
- 接続先: `ws://localhost:65098/`（段階 1 から同じセッション。所有ルート `Asakusa01_Asakusa` は `Reso_381E`）
- ResoLoop: 0.1.0-preview.17.fork.20261009.g84c7932、Blender 5.0.1

## 反映した内容

新しいセクタ `nakamise`（36 オブジェクト）:

- 店の棟 8 棟（`nakamise-w1`〜`-w4`・`-e1`〜`-e4`）: 1 棟 5 店で計 40 店。開いた店（土間・台・棚）と 3 割のシャッター、朱塗りの柱と梁、漆喰の 2 階と格子窓、瓦の庇、棟が通りに沿った瓦の切妻屋根。裏は扉・室外機・縦樋
- 雑居ビル 28 棟（裏の 8 棟 `bldg-back-*`、外側の 20 棟 `bldg-outer-*`）: 外装はタイル・打ち放し・塗装の 3 種（新しいテクスチャ。2 階分 6.4m で 1 枚、床下の汚れ入り）から棟ごとに選び、頂点色の色味で棟ごとに色を変えた。見える面に床の縁・窓・室外機・店先か裏口・縦樋、屋上にパラペットと水槽・アンテナ・室外機
- 仮置きの `blockout` セクタをワールドから外した（`--prune` で `Asakusa01_Blockout` を削除。配下 41 スロット・75 コンポーネント）
- 段階 2b の最終レビューの修正（投影の UV の向き、軒裏の UV、縁の面の UV）を反映するため、テクスチャを使う 5 セクタも作り直した
- 確認用のカメラ `alley`（西の裏路地から北）と `cross`（1 本目の横道から東）を加えた

三角形（細分の後は Blender の値）:

| セクタ | オブジェクト | 細分の前 | 細分の後 |
|---|---|---|---|
| riverside | 4 | 728 | 728 |
| backdrop（作り直さない） | 14 | 12,260 | 12,260 |
| gate | 2 | 5,906 | 11,782 |
| hozomon | 3 | 17,070 | 30,610 |
| hondo | 4 | 13,870 | 35,530 |
| precinct | 1 | 21,440 | 33,276 |
| nakamise | 36 | 46,672 | 88,760 |
| 計 | 64 | 117,946 | 212,946 |

Spec 6.7 の全体 60〜80 万に対して 21.3 万、遠景は 1.2 万（上限 5 万）。テクスチャは 18 枚（9 種）。

- apply（`--prune --yes`）: スロット作成 50・削除 1、コンポーネント追加 84・更新 7、取り込み 49（メッシュ 43・テクスチャ 6）。削除は `Asakusa01_Blockout` だけで、diff の一覧と一致
- もう一度の apply は書き込み 0 件、削除の候補 0 件、`resoloop test` 成功
- pytest 78 件成功、ruff（F・E9）成功

## 実機での確認

| 項目 | 結果 | 根拠 |
|---|---|---|
| 構図・素材 | 10 枚とも撮影に成功。V3 で両側の店の並び（朱塗りの柱・庇・瓦屋根・格子窓）と奥の宝蔵門・スカイツリー、alley で打ち放しの雑居ビルと漆喰の裏壁・扉、cross で横道の突き当たりの雑居ビル、全景で仲見世の両側を囲む雑居ビルの街区 | `qa/stage3-*.jpg` |
| 歩行 | 確認していない（当たり判定は layout の箱のままで変わらない。庇が頭上 2.4m より上にあることはテストで確かめた） | — |
| ワールドの保存 | 未実施。最後にまとめて依頼する | — |

## 計画から変えた点

1. 計画の Goal と Review Focus は雑居ビルを「30 棟」と書いていたが、実際は 28 棟（裏 8・外側 20）。コードと試作は 28 棟で一致しており、文書の数え違い
2. Task 3（計画のコマンドの実行だけで、コードを変えない）は controller が Task 2 のレビューと並行して実行した。出力は計画の想定値とすべて一致
3. diff の最初の実行で接続先の指定を忘れ、`--report` の失敗の記録が残ったため、そのファイルを消して実行し直した（`RESONITE_LINK_URL` で指定）
4. 計画は diff の更新を「5 セクタのメッシュ」と見込んだが、diff は更新 0 件で、作り直したメッシュ 7 個の StaticMesh を変更なしとした。apply ではコンポーネントの更新 7 件になり、再 apply 0 件・削除の候補 0 件・test 成功で状態は正しい。ResoLoop の diff は、アセットを取り込み直した後の URL を事前に知らないので、それに伴う更新を数えない。今後のアセットの差し替えは、diff の更新件数ではなく apply の `componentsUpdated` と取り込みの件数で確かめる（ResoLoop の挙動の記録。外部への起票は利用者の指示を待つ）
5. シャッターの店は計画の「3 割」ではなく 40 店のうち 8 店（20%）で、w1・w2 には無い。乱数の出方による。段階 4b で画面の区画を別の乱数で選ぶ（店の棟の乱数は変えない）
6. Review Focus 2（外装の汚れと床の縁）: 最終レビューの実測で、床下の汚れが床の縁の 13cm 下から始まっていた（汚れの帯が地面の高さ 0.1m を考えていなかった）。段階 4a の最初の Task で直す

## 最終レビュー（opus）

判定は Ready（Critical 0、Important 0、Minor 7）。

| 指摘 | 対応 |
|---|---|
| M-1 縦樋が上の階の窓・室外機・店先を横切る（7 棟） | 段階 4a の Task 1 で直す。窓の列の境目に立て、乱数の引き方は変えない。テストを加える |
| M-2 床下の汚れが床の縁の 13cm 下から始まる | 段階 4a の Task 1 で直す（汚れの帯を敷地の地面の高さに合わせる） |
| M-3 外側の棟の室外機・床の縁が裏の棟のパラペットに入り込む | 直さない。通りからほぼ見えず、直すと棟の乱数が引き直しになる |
| M-4 店の棟の破風が門の柱の 2〜6cm 手前。セクタをまたぐ部品どうしの離隔のテストが無い | 段階 4b で看板のセクタに離隔のテストを加える。破風の出は段階 7 |
| M-5 diff の更新件数と apply の実績の食い違い | 上の「計画から変えた点」4 に記録 |
| M-6 格子窓が黒い板に見える、隣り合う棟が同じ色、塗装の剥がれが表通りで強い | 段階 7 |
| M-7 閉じた殻のテストの `blockout` が 0 件を回るだけ | 段階 4a で外す |

## 段階 4 への申し送り

- 段階 4 は 4a（頭上の提灯とケーブル、監視カメラ、軒の LED、照明。文字を使わない物）と 4b（看板の文字、LED 画面、電光掲示板、ホロ）に分ける。文字とアニメーションは仕組みが大きいため
- 看板・照明・設備は持ち主の子として作る（Spec 6.2）。今の統合処理はセクタをまたいだ親子付けができないので、持ち主と同じセクタで作り、Blender の親子付けを `--preserve-hierarchy` で書き出す。照明は統合マニフェストで持ち主のスロットの下に入れる
- シャッター（`bldg_shutter` の箱）を LED 画面にするときは、シャッターの前に画面の板を持ち主の子として重ねる（店の棟のメッシュは変えない）
- 看板の取り付け位置（シャッターの区画、窓と窓の間、無地の壁、屋上の空き）は部品の名前からしか分からない。4b では生成関数と同じ呼び出しで `Assembly.meta` に取り付け位置を出し、看板は別の乱数（例: `{id}:signs`）で選ぶ。店の棟・雑居ビルの乱数の流れには手を入れない
- 雑居ビルの屋上は水槽・アンテナ・室外機が通り側の角に来ることがあり、屋上の看板と重なりやすい。東側の店の棟に高い看板を立てると V2 の宝蔵門の上のスカイツリーを隠しうるので、配置の後に V2 を撮って確かめる
- 素材の型を変えるとき（看板・画面の Unlit など）は新しいキーを付ける（`led` のキーは backdrop が使っている）
- 先送りした軽微な指摘: 雑居ビルの最上階に窓が無い（`outer-w04` などで裏の棟の上に約 4m の無地の壁。段階 7）、開いた店の間に仕切りが無い（段階 5 の商品と一緒に）、色味は汚れの型を持つ素材だけに効く

## 所要時間

`timing.md` の「段階 3」の表を参照。計画づくり（試作を含む）約 25 分（段階 2b の最終レビューと並行）、実装（Task 1・2、レビューを含む）約 6 分、Task 3〜5 約 5 分。

## SDD の判断の記録（台帳から写した）

- Ruling: snapshot-diff reviews (untracked project), implementers do not commit; implementer haiku (plan carries complete verified code), task reviewer sonnet — cost if wrong: extra fix rounds
- Ruling: no walk check (colliders unchanged); world save requested at the end of the issue run — cost if wrong: an unsaved world until the user saves
- Ruling: Task 3 (plan commands only, no code change) is run by the controller while the Task 2 review runs; rerun if the review changes code — cost if wrong: one rerun (~2.5 min)
- Task 1 minors parked: unused loop variable in the tint test (brief-mandated); a tint on an assembly without a wear family is ignored (not the case for bldg_*); the dirt band assumes slabs on world multiples of STOREY (buildings start at the ground top, offset about 0.1 m)
- Task 2 minors parked: no windows on the top storey above the last slab (stage 7); no partitions between the open shops (stage 5); test z-range 14/94 literal; east/west from the x sign (masses never straddle x = 0)
