# asakusa01 C2（Issue #80）波 3 の担当とは別のレビュー

- レビュー役: Opus のサブエージェント（読み取り専用、superpowers の code-reviewer の型。SDD の最終レビュー）。2026-10-11 19:31〜19:45 JST（約 14 分）
- 対象: ブランチ `si/C2` の `3ad5603..017d043`（C2 の 4 コミットと B4 の取り込みのマージ 2 つ。B4 自身のコードは対象外で、C2 との関わりは対象）、Plan `docs/superpowers/plans/2026-10-11-asakusa01-c2-meshy-traffic.md`（`287f174`）
- 判定: **マージ可**（Critical 0、Important 0、Minor 3。条件: B4 を `83324c8` 以降でマージしてから C2 をマージする）
- 各 Task のレビュー（sonnet）: Task 1・2・3 とも承認（Critical・Important 0）。軽微な指摘は SDD の台帳に記録し、下の「台帳の軽微な指摘」で最終レビューが仕分けた

以下はレビュー役の報告の要約（体裁だけ整えた）。

## よい点

- Spec r4 の 5 と Plan のとおり。列はメッシュの無いハブと子の車で、統合マニフェストでは各ハブに Spinner か Wiggler がちょうど 1 つ、`managedFields` は `["position","scale"]`。名前が波 1 と違うので削除は限られて分かっている。`main` の統合マニフェストとオフラインで比べると、消えるのは 12 スロット（`skylane-*` 4、`drone-01`〜`-08`）、増えるのは 106（オブジェクト 96、`traffic` の `Blender_Providers`、素材 2、PBR 2、テクスチャ 5）で、報告の 3 と一致
- 向きの約束が一つ。代わりの箱は `facing + π` で -Z の前を回し（traffic.py）、ビルドは `facing_to_blender_z`、テストは進む向きの方位を使い、書き出した四元数が 3 つと一致する
- ビルドのつなぎが正しい。親子付けは全オブジェクトを作った後の 2 つ目の繰り返しなので、`Object.copy()` がハブの親を受け継がない。削った版は（物、削減量）ごとに覚え、元のメッシュを残すので、400 の後の 500 も元から削る。開き直しの検査は Empty を除く
- 板の共有で色が崩れない。8 枚の板の `Materials` はどれも `[rail, led*]` で同じ部分メッシュの順なので、1 つの StaticMesh で色が入れ替わらない（`asakusa01.json` で確認）
- 新しい統合マニフェストのテストは本物の後退を防ぐ。`SHARED_MESH_SECTORS` に `"traffic"` が無いと失敗する（写しで確認）
- 予算が妥当。`traffic` 47,392（波 1 は 10,560）、遠景 19,004 + 11,200 = 30,204 / 5 万、全体は 317,614 + 36,832 + B4 の props 314,818 = 669,264 で Spec 6.7 の 60〜80 万の中（80 万まで約 13 万の余裕）

## 指摘

### Critical・Important

C2 の範囲には無い。ただしマージの条件が 1 つある。レビュー中に `si/B4` が進んだ（`83324c8`、`cb1d256`）。

- B4 の前の先頭 `09ca766` と `main` と C2 を合わせると、ぶつかりは無いがテストが 1 件失敗した（183 件成功、`tests/test_props.py::test_copies_of_one_mesh_share_the_first_copys_static_mesh` が StopIteration）。`share_meshes` が共有のセクタ全体で 1 つの「最初のコピー」の表を使っていたため、`SECTORS` で props より前の traffic のテストの束のメッシュを、props のコピーが指した
- B4 の `83324c8` は最初のコピーを（セクタ、形）で覚え、セクタの一覧を呼ぶたびに読む。`cb1d256` と合わせると `git merge-tree` はぶつからず、合わせた木で全テスト **185 件成功**
- よって統合役は `si/B4` を `83324c8` 以降でマージしてから C2 をマージする。影響はテストだけで、本物の traffic と props の束は形の digest を共有していない（4 と 32）

### Minor

1. `build.py` の Empty の分岐に名前の重複の検査が無い（`place_meshy` にはある）。Blender がハブを `.001` に改名すると、統合マニフェストを作るときの `attach_drivers`（「no slot named …」）で初めて分かる。今は重複なし
2. `C2-report.md` の「統合と実機で確かめてほしいこと」1 に、B4 を `83324c8` 以降でマージすることと、試しのマージの結果（`main` + B4 `cb1d256` + C2: ぶつかりなし、185 件成功）を足す
3. B4 のテスト（C2 の範囲外）: `si/B4` の `tests/test_props.py:23` の `HANGING_PREFIX` に `"drone-"` が残る。C2 の改名で該当する traffic の物が無くなり、`test_props_keep_clear_of_the_signs_holograms_and_wires` のドローンの部分は何も検査しない。C2 の `test_drones_sway_clear_of_the_world_and_of_each_other` が props を含む全セクタを相手に揺れの球を検査し、合わせた木でも通るので、検査の穴は無い。直すなら `"skydrone-"` にするか項目を外す（B4 か統合役）

## 台帳の軽微な指摘（最終レビューの仕分け）

マージ前に直すべきものは無い。

- Task 1 `_hung` が呼ぶたびに layout を作り直す: テストの時間だけ。直さない
- Task 1 軸の入れ替えのテストがエアカーだけ: 全物が同じコードを通り、B3 の資産は固定、ドローンは代わりの箱と離隔のテストで覆われる。直さない
- Task 1 予算のテストが meta の三角形を自分で足す: `resource_report` は `f363f25` から Meshy の三角形を数えるので、置き換えれば重複が減る。任意
- Task 1 向きのテストが代わりの箱の回転を見ない: 箱は高さ 100m 以上か 1.4km 先の離隔にしか使わない。直さない
- Task 1 ドローンの本体が x・z の外形の中心を原点と仮定: `meta.json` の z は -0.6858〜+0.6856 で 0.1mm の差。直さない
- Task 2 `models` の鍵の形が混ざる: 読みやすさだけ。B4 が `place_meshy` をまた直すときに整える
- Task 3 描画が小さすぎて目で判断できない: controller の望遠（画角 3°、`preview/c2w3-tele-ring.png`）で解決
- Task 3 報告の書き方: `C2-report.md` で覆われる。直さない

## 判断しなかったこと

- B4 自身のコード（`place_meshy` の元、`facing_to_blender_z`、形の digest、`resource_report`、props セクタ）: B4 のレビューで扱う
- 400・500 三角形に削った車の見え方（エアカーの青い発光の帯が UV の崩れで残るか）: 実機で見る必要がある。望遠の描画では極端な拡大でだけ角張った暗い車体
- エアカーに車輪がある: B3 の妥協（K-19）
- V2 の標準の画角でスカイツリーの列の車が点: r4 の 5 で段階 7 へ
- 描画の数: `traffic` の描画は 12（約 50 区切り）から 84（92 区切り）に増え、export が「More than 16 submeshes」と警告する。Spec に描画の数の予算は無く、報告の 8 に書いて段階 7 に任せた
- 2K の PBR テクスチャのメモリ: Spec 6.6 の要求
- `meshy_bounds` と `props.model` の重複: Plan が段階 7 に回した
- 実機の diff・削除・収束: 統合役の作業
- Spec r4 の 5・6 の文に `skylane-ring-in` が残る: Spec の改訂は統合役
- Task 2 のコミットの共著者の行のモデル名: 手続きの話でコードではない

## 勧め

- `si/B4` を `cb1d256` 以降でマージし、次に `si/C2` をマージして、`main` で `uv run pytest` を全部回す（写しで 185 件成功）
- B4 が `place_meshy` をまた直したら、ぶつかりの解決で C2 の削減のブロックと `SHARED_MESH_SECTORS` の `"traffic"` を残す
- `--prune --yes` の前に、削除が波 1 の 12 スロットちょうどであることを確かめる
- 実機の確認（V2・V6・望遠）で、削った車のテクスチャが残っているかを見る。UV が崩れて見えれば、周回の列を 800 三角形にしても約 +1.2 万で予算の中

## 担当の判定

- Critical・Important が無いので、修正の作業は出さない（利用者の方針「致命的な指摘だけ直す」）
- Minor 2 は報告に反映した（`C2-report.md` の「統合と実機で確かめてほしいこと」1）
- Minor 1 は直さず残す（今は重複が無く、起きれば統合マニフェストを作るときにエラーで止まる）
- Minor 3 は B4 の持ち主のファイルなので、#78 に知らせた
