# asakusa01 #288 AR 広告の装置

create-reso-world #288。看板・広告の 34 台を、共有のアトラスと ProtoGraph で再生する AR の装置にした。ブランチは `si/ar288`（worktree `worlds/asakusa01-ar288`）、基点は `main` の `8ff62bb`（実機に反映済みの状態）。

## ビルドとオフラインの検証（Task 6）

2026-10-28 20:15〜20:30 JST。ビルドの対象は `a1d9961`。実機（Resonite）には触れていない（`diff`・`apply`・`capture`・`observe`・`flux deploy` は実行していない）。

### テクスチャ

worktree で `uv run python -m modeling.asakusa01.surfaces`（48 枚）と `uv run python -m modeling.asakusa01.signs`（31 枚）を焼き直した。焼いた 79 枚はすべて `main` の checkout の同名のファイルとバイト単位で一致した。そのため、テクスチャの違いを理由に作り直したセクタは無い。

- `main` の `signs/` にだけある `far-ad-tall-1.png` は、r12 で使わなくなった絵の焼き残りで、どのセクタも参照していない
- worktree の `signs/` には、この作業より前に焼いた旧広告の絵が 32 枚（`ad-*`・`far-ad-*`・`holo-sponsor*`）残っていた。`signs.py` はもう焼かないので、セッションの作業領域（`tmp/agents/asakusa01-ar288.p_xely94/task6/stale-signs/`）へ移した。古い絵を参照するビルドが残っていれば、ここで `FileNotFoundError` で止まる。5 セクタとも止まらなかった

### 組み立ての比較と作り直したセクタ

`artifacts/asakusa01/si-archive/wave3-reviews/assembly_hash.py`（組み立てと、使う `MATERIALS` のハッシュ）を両方の tree で実行した。

| セクタ | main（物・素材・ハッシュ） | si/ar288 | 扱い |
| --- | --- | --- | --- |
| nakamise | 77・40・`a5a2fe27a89a96b2` | 71・29・`ddbb5f1f7cd2cf4d` | 作り直し |
| hozomon | 8・25・`25cd801c3621b0b7` | 7・22・`a517162a4048274b` | 作り直し |
| traffic | 96・9・`727a64045f363768` | 96・1・`6fc951748564ddcc` | 作り直し |
| riverside | 23・22・`a9f295b69a5b0367` | 18・19・`f65f67cb3e8898da` | 作り直し |
| backdrop | 19・25・`0487e6fb8b84a0df` | 19・18・`320e270b7f09ed94` | 作り直し |
| bridge・dojo・fair・forest・gate・hanayashiki・hondo・overhead・plaza・precinct・props・roadway・southbank | 同じ | 同じ | `main` の `content/asakusa01/<s>-v1/` を写した（`diff -rq` で一致） |

看板・提灯などの焼いた絵を使うほかのセクタも、組み立てのハッシュと絵（看板のアトラス `sign-boards.png`・`sign-blades.png` を含む）がどちらも変わっていないので、写した。

export のオプションは `main` の `content/asakusa01/<s>-v1/report.json`（`preserveHierarchy: true`・`providerLayout: slots`、bundle の `slot` は `parent: Root`・`name: <セクタ名>`）と、D・B4 の報告にある `--preserve-hierarchy --pack-pbr` から決めた。この組み合わせが正しいことを、変わらないセクタ bridge を worktree でビルドし、`resoloop blender export … --parent Root --name Bridge --preserve-hierarchy --pack-pbr` で書き出して確かめた。`main` の `bridge-v1` と比べると、`report.json` の絶対パス以外（`model.apply.json`・メッシュ・テクスチャ）はバイト単位で一致した。

作り直した 5 セクタは次の 2 つのコマンドで作った（Blender 5.0.1）。

```
resoloop blender run modeling/asakusa01/build.py --arg=--sector --arg=<s> --arg=--output --arg=artifacts/asakusa01/<s>.blend --json
resoloop blender export artifacts/asakusa01/<s>.blend --output content/asakusa01/<s>-v1 --parent Root --name <S> --preserve-hierarchy --pack-pbr --json
```

| セクタ | 三角形（細分化の前） | 三角形（export） | メッシュ | 素材 | テクスチャ | 描画区画 | 警告 | ビルド・export |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| nakamise | 85,968 → 85,944 | 131,964 → 131,808 | 77 → 71 | 40 → 29 | 28 → 17 | 364 → 353 | 51 → 51 | 20 秒・29 秒 |
| hozomon | 23,366 → 23,330 | 36,906 → 36,870 | 8 → 7 | 25 → 22 | 16 → 13 | 31 → 28 | 7 → 7 | 4 秒・11 秒 |
| traffic | 47,776 → 47,680 | 47,776 → 47,680 | 84 → 84 | 11 → 3 | 15 → 7 | 92 → 84 | 3 → 1 | 3 秒・39 秒 |
| riverside | 8,260 → 8,140 | 8,580 → 8,460 | 23 → 18 | 22 → 19 | 13 → 10 | 54 → 49 | 6 → 6 | 2 秒・4 秒 |
| backdrop | 35,508 → 35,712 | 35,508 → 35,712 | 19 → 19 | 25 → 18 | 29 → 22 | 60 → 53 | 3 → 3 | 5 秒・21 秒 |

- 消えたメッシュは旧広告の面（`nakamise-*-screens` 6・`hozomon-sponsors`・`river-adship-screen`・`river-buoy-*-screen` 4）。消えたテクスチャは旧広告の絵だけ（nakamise 11・hozomon 3・riverside 3・traffic 8・backdrop 7）
- 警告: traffic は「素材が 8 を超える」「テクスチャが 2048 px を超える」が消えた。backdrop は増えていない（修正の前は「三角形が 5 万を超える」と「`backdrop-named` の頂点色」が増えていた）。ほかは種類も数も `main` と同じ（頂点色の警告は今までどおり pipeline が `PBS_VertexColorMetallic` にして扱う）
- backdrop の三角形（修正済み）: 六区の屋上の新しい枠（`rokku-*-frame`・`-post`、24 部品）が摩耗の family を持つ `bldg_metal` を使っていたため、build.py が `backdrop-named` 全体を頂点色の対象にして細分化していた（264 → 42,424）。枠の素材を頂点色を使わない `far_plant`（遠景の設備と同じ金属調）に変えて、細分化されなくなった。`backdrop-named` は 504 三角形（頂点色なし）
- 世界全体の三角形: 細分化の前（ビルドの報告の合計、r13a の Ruling 13 で上限 85 万を見る数）は 782,315 → 782,243。export の合計は 898,563 → 898,359（修正の前は 940,279）

### 統合マニフェストと validate

`uv run python -m modeling.asakusa01.pipeline world` で `content/asakusa01/asakusa01.json` を作った（終了コード 0）。

- `resoloop validate content/asakusa01/asakusa01.json --json`（オフライン）: valid、issues 0。スロット 1,058・コンポーネント 1,524・参照 3,190
- `--strict` は実行していない。ResoLoop 0.2.0 の `--strict` は実機の Reflection で照合するので、ResoniteLink の URL が要る（URL を渡さないと `RESONITE_LINK_URL_MISSING`、終了コード 3）。実機に触るのは controller だけなので、実機の Reflection での照合は controller の作業（`diff` は実機の Reflection での照合も行う）に回した

### 数の確認（一時的な検査、コミットしない）

一時的なスクリプトで、新しい宣言を数えた。すべて合った。

| 項目 | 結果 |
| --- | --- |
| `UVAtlasAnimator` | 70 = AR のレイヤー 68（`ar-<key>-{a,b}-animator`、`AtlasInfo` は `ar-ads-atlas-info`）+ 除外の 2（`holo_goldfish`・`offering_screen`） |
| `TimeIntDriver` | 2（除外の 2 つだけ） |
| 装置 | 34 台。DisplayID は 0〜33 で重複なし、キーは `ar_displays.json` の `device` と一致。各装置に animator が 2 つ |
| `ar-ads-resources` の画像 | `StaticTexture2D` 11（アトラス 6・効果 5）。11 個とも元ファイルがある。装置ごとのテクスチャは無い（`ar-ads-*` のテクスチャは宣言全体で 11 個） |
| 除外の 2 素材 | `holo_goldfish`・`offering_screen` のコンポーネント（各 5）とアセット（各 1）は、実機に反映済みの宣言と完全に一致 |
| 旧広告の名前 | `ad_square`・`ad_wide`・`ad_drone`・`ad_river`・`far_ad`・`holo_sponsor`（とファイル名の形）は宣言に残っていない |

型ごとの数（実機に反映済みの宣言 → 新しい宣言）: `UVAtlasAnimator` 34 → 70、`TimeIntDriver` 34 → 2、`AtlasInfo` 34 → 3、`QuadMesh` 0 → 34、`AssetMultiplexer<ITexture2D>` 0 → 68、`ValueMultiDriver<bool>` 0 → 41、`ValueField<int>` 0 → 34、`Spinner` 4 → 7（空中の広告の 3 台）、`Wiggler` 8 → 8（ドローン、同じもの）。

### 実機に反映済みの宣言との比較

`main` の `content/asakusa01/asakusa01.json` が `main` のコードと bundle から作り直したものとバイト単位で一致することを確かめてから、新しい宣言と比べた。

| 対象 | 実機に反映済み → 新 | 追加 | 削除 | 変更 |
| --- | --- | --- | --- | --- |
| スロット | 865 → 1,058 | 269（すべて `ar-*`） | 76（旧広告の面と、旧広告の素材・絵のプロバイダ） | 30（子の付け替えだけ。名前・位置・回転・拡大は変わらない） |
| コンポーネント | 1,234 → 1,524 | 481（すべて `ar-*`） | 191（旧広告の面・素材・絵・時計と、共有になった skydrone のパネルのメッシュ 7） | 26 |
| アセット | 476 → 436 | 23 | 63 | 0 |

- 変更されたコンポーネント 26 は、すべて広告の枠のもの: 枠のメッシュ 12（`backdrop-named`・`backdrop-ring-a/b`・`bldg-back-{e3,w2,w3}-billboard`・`river-adship`・`river-buoy-1〜4`・`skydrone-01-panel`）の URL と、その描画の素材の並び（旧広告の素材が抜けた）、skydrone のパネル 2〜8 の描画のメッシュ（同じ形になったので `share_meshes` で `skydrone-01-panel` を共有）
- 旧広告の素材が無くなったので、pipeline の `version_advert_assets` は枠のメッシュに内容のハッシュの付いたキーを付けなくなった。12 個のメッシュのアセットのキーが `<key>_sha256_<digest>` から `<key>` に戻る（削除 63 のうち 12、追加 23 のうち 12。残りの追加 11 は `ar-ads-*`、残りの削除 51 は旧広告の面と絵）
- 同じキーで中身が変わるメッシュが 10 個ある。nakamise の店 6 棟（`nakamise-{e1,e2,e3,e4,w3,w4}`）と `bldg-back-{e3,w2,w3}` は、隣の旧広告の面が無くなって AO の焼き込み（頂点色）が 20〜32 頂点だけ変わった。`backdrop-skytree` は 614 頂点の接線が 1e-7 程度の丸めの差で変わった（形・UV・法線は同じ）
- カメラ・テスト・ルートのスロット・所有キーは同じ。`limits.expandedNodes` は 28,859 → 38,883
- 広告に関係しない物（ほかのセクタ、当たり判定、照明、車の Spinner・Wiggler、除外の 2 素材）は、上の 10 個のメッシュの中身（AO の頂点色と接線の丸め）を除いて変わっていない

実機での作業（controller）への申し送り:

- 実機の state（`main` の checkout の `.resoloop/asakusa01/state/asakusa01.json`、読んだだけ）には、上の 22 個（キーが戻る 12 と中身が変わる 10）のキーがすでにあり、`sourceHash` はどれも新しいファイルと違う。`diff` で 22 個とも取り込み直しになることを確かめる。取り込み直しにならないなら、保存済み URL の引き継ぎの問題が出ている。`version_advert_assets` は何もしない関数になったので最終修正で削除した。apply の直後に、12 個のフレームの StaticMesh の URL を observe し、backup の state と違うことを確かめる（同じなら止める）
- `backdrop-skytree` の取り込み直しは、接線の丸めの差だけによるもので、見た目は変わらない

### Flux

- `uv run python -m modeling.asakusa01.ar_runtime`（34 devices、376 bindings）で `flux/ARAds.pg`・`flux/ar-ads.flux.json` を作り直した。`git diff --exit-code flux/` は差分なし（終了コード 0）
- `RESONITE_MANAGED_DATA_PATH=…/resonite-managed-data/2026.9.18.82 resoloop flux check flux/ARAds.pg --project flux --json`: 終了コード 0、診断なし（4 秒）
- 同じ環境で `resoloop flux build flux/ARAds.pg --project flux --out <作業領域>/ARAds.brson --json`: 終了コード 0、ProtoFlux のノード 7,984 個（48 秒）
- `resoloop flux validate-manifest flux/ar-ads.flux.json --json`: valid、ポート 376・バインディング 376

### 成果物

worktree の `artifacts/asakusa01/{nakamise,hozomon,traffic,riverside,backdrop}.blend`・`<s>-report.json`、`content/asakusa01/` の 18 セクタの bundle と `asakusa01.json`（どれも git の追跡対象外）。

### 最終レビュー後の修正

- `pipeline.py`: 何もしない `version_advert_assets` と呼び出しを削除（出力は変わらない）。`pipeline world` が `ar_runtime.main()` も実行し、`flux/ARAds.pg`・`flux/ar-ads.flux.json` を同時に再生成する（`ar_displays.json` の mode を書き換えたときの食い違いを防ぐ）。`AGENTS.md` にその手順を 1 行足した。mode を変えたら apply に加えて flux の再デプロイが要る
- `riverside.py`: ブイの柱を面の裏から四隅の隙間（面の外側）に移し、上の板と灯火を支える。riverside だけビルドと export をやり直し、`pipeline world`・offline `resoloop validate`（問題 0）・数の検査（失敗 0）・`git diff --exit-code flux/`（差分なし）を確かめた
- テスト: 縦横比の検査を `test_ar_screens.py` の 1 件（`screens()` 全体）にまとめ、`SHUTTER_ADS` の同語反復と固定値の写しを削除。`test_ar_runtime.py` の driven 集合に `TextureScale`・`TextureOffset` を追加
- 未使用の `frame_at` と riverside の「cabinet」の語を削除

## 本番の切り替えと受け入れ（Task 8、controller）

2026-10-28 20:37 〜 2026-10-29 01:48 JST。Resonite 2026.10.27.1325・ResoniteLink 0.13.1.0。ResoniteLink のポートは、Resonite のワールドを開き直すたびに 10372 → 50414 → 26745 と変わった。

### 控えとマージ

- `main` の宣言・state・変わる 5 セクタの bundle を、セッションの作業領域（`tmp/agents/asakusa01-ar288.p_xely94/backup/`、sha256 は `backup-sha256.txt`）に控えた
- `si/ar288` を `main` にマージした（`e92103e`）。worktree で作った 5 セクタの bundle と `ar-atlas-v1`・`ar-effects-v1` を `content/asakusa01/` へ写し、`pipeline world` で作り直した。結果は worktree のものと一致した
- diff は作成 783・更新 29・削除 83 だった。削除はすべて旧広告の面・素材・絵・時計と、共有になった skydrone のパネルのメッシュ。除外の 2 素材と所有ルートの外には差分が無い

### apply（2 回）

- 1 回目（10372）: `apply --prune --yes` は終了コード 0。スロットは +269/−76、コンポーネントは +495/~23/−21、取り込んだアセットは 33。同じ apply の書き込みは 0
- その後の Flux の配備でワールドが落ち（下記）、apply の結果は保存前に失われた。開き直したワールドは apply の前に保存した状態だった。旧の広告の部品が残り、新しい装置は無かった
- apply 後の state には旧の部品が載っていないので、prune で消せない。apply の前に控えた state を `.resoloop/asakusa01/state/asakusa01.json` に戻した（apply 後の state も作業領域に控えた）。その state で diff を取り、1 回目と同じ 895 件の操作（783/29/83）であることを確かめてから、apply をやり直した（50414）。件数は 1 回目と同じで、同じ apply の書き込みは 0
- 枠のメッシュ 14 個の URL は、新しい state が記録した URL と一致した。1 回目の確認は「控えの state の URL と違う」を見ていた。保存したワールドでは `local://` の URL が `resdb:///` に書き換わるので、この確認は必ず通り、何も確かめていなかった。2 回目からは一致を見た
- 利用者がワールドを保存した

### Flux の配備: ワールドが落ちた原因と、module の分割

- 1 つの module `ARAds`（34 台・binding 376・ノード 7,984）の配備で、アサクサ01 のワールドが 2 回落ちた（21:08:25 と 0:29:28）
  - Flux-SDK の書き込みが約 4 分続いた直後に、resoloop の次の `slot.get` が 300 秒でタイムアウトした（終了コード 8）
  - その後、ResoniteLink には接続できなかった
  - 利用者の画面では、ワールドから追い出され、ワールドが無くなっていた
- Resonite のログ（`PHOENIX - 2026.10.27.1325 - 2026-10-28 17_51_47.log`）には、2 回とも同じ例外が出ている
  - 例外は `Unhandled Exception when updating world: アサクサ01 … Refresh Stage: ProtoFluxRebuild` と `System.InvalidOperationException: Runtime mismatch, cannot EndStackFrame for another runtime!`
  - 呼び出しは `ExecutionRuntime.MapGlobals` ← `ProtoFluxNodeGroup.Rebuild`
  - Resonite はそのたびにワールドを Cache に退避している
- ProtoFlux.Core（managed data 2026.9.18.82）を逆コンパイルして確かめた
  - `MapGlobals` は `try { BeginStackFrame; MapGlobalsInternal } finally { EndStackFrame }` の形をしている
  - 入れ子の runtime の中で例外が起きると frame が閉じない。そのため finally がこの例外を投げ、最初の例外を隠す
  - 最初の例外はログに残っていないので、根本の原因は特定できていない
  - 3 台分の試作（同じ生成器・同じ `ARState.pg`）は同じ Resonite で配備できた。前の版（2026.9.18.82）で slum02 の 6,900 ノードを配備したログには、この例外が無い
- 対処: 方法変更として、module を試作と同じ大きさに分けた（Task 8a、`264162b`・`ee6cf93`、マージ `4cf0d02`）
  - `make_flux_artifacts(…, devices_per_module=3)` が 3 台ずつの 12 module（`flux/ARAds00.pg`〜`ARAds11.pg`、各 712 ノード、最後は 240）を作る
  - 各 module は、4 つの制御の入力と自分の時計のノードを持つ
  - ポート・対象・mode・式は変えていない。装置の binding 372 件は、分割前と 1 件ずつ一致する
  - テストに、端数の module で装置が欠けない・分かれないことの検査を足した（S）
- 分割した配備（26745）: 00:56:35〜01:00:36。12/12 module を作成し、その間 Resonite は応答し続けた
  - 配備後の diff は 0（変更なし 3,019）
  - binding 420 件はすべて、今の state で解決したメンバーと一致した
  - 利用者がワールドを保存した

### 凍結時刻の照合と排他

`UseTestClock=true`・`PlaybackEnabled=true` で時刻を止めた。34 台の値を observe し、`ar_runtime_verify.verify_runtime_sample` で照合した。

| t | 結果 | D00〜D23 で見えるコマ | 重複 |
| --- | --- | --- | --- |
| 3・4.9・5・6・60・1000005.5 | 34 台とも一致 | 24 | 0 |
| 5.5・5.999・59.9・65.5（切り替わり中） | 34 台とも一致 | 48 | 0 |

- 最初は `PlaybackEnabled` を宣言の既定（false）のまま取った。その標本で食い違ったのは表示の有無だけで、アトラス・コマ・色・マスク・ディゾルブの閾値・走査線の位置は一致していた
- 照合の後、`UseTestClock=false`・`TestSeconds=0`・`PlaybackEnabled=true` にした。controller の値は `initialFields` なので diff は 0 のまま。同じ apply の書き込みも 0。利用者が保存した
- 新しいワールドに作り直すと `PlaybackEnabled` は false（slum02 と同じ）。配備と照合の後に true にする

### 撮影

作業領域の `proto/captures-prod/` に保存した（コミットしない）。bookmark は `content/asakusa01/ar288-capture.json`。

- 実時間: 次の 10 か所で、広告が読める向きで表示されていた
  - 仲見世のシャッター（D00）
  - 裏のビルの屋上（back-w2）
  - 宝蔵門の協賛ホロ 3 面
  - 六区の屋上（rokku-2 と、奥の rokku の屋上）
  - ドローン（drone-04）
  - 広告船
  - ブイ（buoy-1 と隣のブイ）
  - 空中の広告 3 台（回転していて、撮った時刻の角度で写る）
- t=5.5 で止めた効果:
  - D00 クロスフェードは 2 枚が重なる
  - D01 ディゾルブはブロック状に入れ替わる
  - D02 ネオンワイプは面の中ほどにシアンの線が入り、左が新しい広告、右が古い広告になる

### 未検証（利用者に頼む項目）

- 保存→再読み込みの後の再生。Flux を配備した状態のワールドは、読み込み直していない
- 途中参加・複数ユーザでの見え方。各ユーザが同じ `WorldTimeDouble` から計算する設計だが、実機では確かめていない
- 性能（12 module・ノード 8,072 の負荷、描画）
- 同じ面に重なる 2 枚の半透明（Alpha）のちらつき。静止画では見えない
- 夜の見え方。このワールドには夜の空が無い
- `resoloop validate` の参照の数が 3,190 → 3,189 に変わった理由は確かめていない。本番の diff は、確認済みの操作と 1 件ずつ一致した
