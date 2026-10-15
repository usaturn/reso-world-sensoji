# asakusa01 段階 4a（頭上と設備）Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 段階 3 の最終レビューの残り（縦樋・床下の汚れ）を直したうえで、サイバーパンクの層の前半として、文字を使わない物（仲見世の上の提灯の列とケーブル、裏路地の配線、監視カメラ、軒と庇の LED ライン、柱に巻き付くケーブル、五重塔の相輪のアンテナ、影になる場所の照明）を作り、建物に付く物は持ち主の子として実機に反映する。

**Architecture:** 建物に付く設備（`fittings.py`）は、持ち主と同じセクタで作り、`Assembly.meta["parent"]` で持ち主を指す。ビルドが Blender で親子付けし、`--preserve-hierarchy` の export で持ち主のスロットの子になる（Spec 6.2。今の統合処理はセクタをまたいだ親子付けができないため）。軒の LED は、屋根の斜面の板の UV（軒で V = 0）から軒の線をたどって作る。通りをまたぐ提灯とケーブルは新しいセクタ `overhead`。照明（`lights.py`、11 灯）は統合マニフェストで持ち主のスロットの下に `FrooxEngine.Light` のスロットとして入れる。発光は既存の素材の仕組み（Principled の Emission → export の EmissiveColor）を使う。

**Tech Stack:** Python >= 3.12（uv）、pytest、Blender 5.0.1、ResoLoop 0.1.0-preview.17.fork.20261009.g84c7932、ResoniteLink。

**Spec:** `docs/superpowers/specs/2026-10-10-asakusa01-nova-asakusa-design.md`（r3。5.1・5.2・6.2・6.3・6.5・7 章の段階 4）

**Issue:** https://github.com/usaturn/create-reso-world/issues/69

**前の段階:** `docs/superpowers/plans/2026-10-11-asakusa01-stage3-nakamise.md`（completed）と、プロジェクトの `artifacts/asakusa01/stage3-report.md` の「段階 4 への申し送り」

**Status:** approved（2026-10-11。利用者の継続の指示「この先、推奨案で Issue を最後まで完了させてください」「いったん確認はなしで、最後まで進めてください」により、個別の確認を求めずに推奨案で実行する。実行は Subagent-driven）

**試作:** この計画のコードは、計画づくりの際にスクラッチパッドの使い捨ての試作で動かして確かめた。Task 1〜3 の後の状態で pytest がすべて成功（79 件、84 件、87 件）、ruff（F・E9）成功。7 セクタの Blender ビルドと export、統合マニフェストの `resoloop validate` が成功（issues 0 件。メッシュ 120、照明 11 灯）。統合マニフェストで設備が持ち主のスロットの子になり、照明が持ち主の下に入ることを確かめた。Cycles で V1・V3 を描き、庇の LED ライン、通りの上の提灯の列、雷門の軒の LED を確かめた（実機の確認ではない）。

## 決めたこと

- 段階 3 の最終レビューの M-1（縦樋が上の階の窓・室外機・店先を横切る）と M-2（床下の汚れが床の縁の 13cm 下から始まる）を最初に直す。縦樋は窓の列の境目に立て（境目が無ければ付けない）、乱数の引き方は変えない（ほかの部品は段階 3 とすべて同じ。縦樋は 25 本から 20 本）。汚れの帯は敷地の地面の高さ（`layout.GROUND_TOP`）から 1 階分ずつにそろえ、床の縁の中で始まるようにする。M-7（閉じた殻のテストの `blockout`）も外す
- 段階 4 を 4a（この計画。文字を使わない物）と 4b（看板の文字、LED 画面、電光掲示板、ホロ、のぼり旗）に分ける。文字のアトラスとアニメーションの仕組みが大きいため（段階 3 の報告の申し送り）
- 設備は持ち主の子（Spec 6.2）。持ち主と同じセクタで作り、`meta["parent"]` に持ち主の名前を書く。ほかの物と同じく原点は世界の原点、部品は世界座標（建物と同じ扱いにそろえる）
- 軒の LED（`<owner>-leds`）: 雷門はマゼンタ、宝蔵門と五重塔はシアン、本堂はアンバー、仲見世の庇はマゼンタとシアンを棟ごとに交互。軒の下 6cm に半径 5cm の管
- 監視カメラ: 雷門と宝蔵門の前後の頭貫に 2 台ずつ（`<owner>-camera-s`・`-n`）、堤防の川側の胸壁に柱付きのカメラ 2 本（`levee-camera-w`・`-e`、riverside）
- 雷門の前列の外側の柱 2 本に、ケーブルを 2 本ずつ巻く（`kaminarimon-cables`）。通り口の柱に巻くと通り口に 7cm はみ出すため、外側の柱にした
- 五重塔の相輪の伏鉢の上にアンテナ（皿 3 枚と、露盤の四隅のロッド。`gojunoto-antenna`）
- `overhead` セクタ: 提灯の列 12 本（店の棟の上に 3 本ずつ、通りをまたいで赤と白の提灯 5 個）、通りをまたぐケーブルの束 8 本（裏の雑居ビルどうし、高さ約 10〜12m）、裏路地のケーブルの束 16 本（店の裏壁から裏の雑居ビルへ）。線は壁の 3cm 手前の金具の中で止める（壁に食い込ませない）
- 照明 11 灯（Spec 6.5 の 12 灯以下）: 雷門と宝蔵門の大提灯の下、本堂の向拝の前、仲見世の 8 棟の店の奥。点光源、影なし。持ち主のスロットの子
- のぼり旗とホロの吊り飾りは文字や図案と一緒に 4b で作る。河渡連合の詰所は屋台と同じ小さな建物として段階 5 で作る
- 歩行の確認はしない（当たり判定は変わらない。通りの上の物が地面から 2.6m より上にあることはテストで確かめる）。ワールドの保存は最後にまとめて依頼する

## Global Constraints

- プロジェクト: `/workspaces/reso-world/worlds/asakusa01/`（Git の追跡対象外。ブランチ・コミット・PR は不要）。コマンドは特記が無ければこのディレクトリを cwd にして実行する
- 所有キー `asakusa01`、所有ルートスロット `Asakusa01_Asakusa`、state `.resoloop/asakusa01/state/asakusa01.json`
- 座標: 東 = +X、上 = +Y、北 = +Z、単位 m（Resonite は左手系: 北を向いたとき +X が右）。方位は北から時計回りの度
- 固定シード `261010`。`overhead` の乱数は `random.Random(f"{SEED}:overhead:{name}")`
- 1 つの物は 1 メッシュ。設備は持ち主ごと・種類ごとに 1 オブジェクト
- 三角形: Spec 6.7 の全体 60〜80 万（細分の後の値）
- `Light` は 12 灯以下、影なし（Spec 6.5）
- Python は `uv` 経由
- Root・空・太陽光・既定の地面・所有範囲外の内容は変更しない
- シェル変数を使う削除は `rm -rf -- "${VAR:?}/..."` の形にする
- 時間の記録: `artifacts/asakusa01/timing.md` に「段階 4a」の表を作る

## Review Focus

1. **親子付け**: 設備が持ち主のスロットの子になり、位置がずれないこと（持ち主の原点は世界の原点なので、子の位置も 0）— Task 3 のマニフェストと Task 5 の撮影
2. **昼の発光**: LED ラインが昼の光でも見えること — Task 5 の撮影。暗ければ `materials` の `emission_strength` を上げる
3. **通りの頭上と壁**: 提灯とケーブルが歩ける高さに下りず、建物に食い込まないこと — テスト
4. **照明の数と置き場所**: 12 灯以下、持ち主が実在し、店の照明が店の中にあること — テスト
5. **削除の候補**: この段階は追加だけなので、diff の削除の候補が 0 件であること — Task 4

## ファイル構成

| パス | 役割 | Task |
|---|---|---|
| `modeling/asakusa01/surfaces.py` | 床下の汚れの帯を地面の高さにそろえる | 1 |
| `modeling/asakusa01/nakamise.py` | 縦樋を窓の列の境目に（Task 1）、庇の LED の子（Task 3） | 1, 3 |
| `modeling/asakusa01/fittings.py`（新規） | 軒の LED、カメラ、柱に巻くケーブル、アンテナ | 2 |
| `modeling/asakusa01/lights.py`（新規） | 照明の仕様（持ち主・位置・色・強さ） | 2 |
| `modeling/asakusa01/materials.py` | `led_magenta`・`led_amber`・`cable`・`cam_body`・`wa_paper` | 2 |
| `modeling/asakusa01/build.py` | `meta["parent"]` の親子付け | 2 |
| `modeling/asakusa01/pipeline.py` | `attach_lights`（照明を持ち主のスロットの下に） | 2 |
| `modeling/asakusa01/{gate,hozomon,hondo,precinct,riverside}.py` | 設備の子と堤防のカメラ | 3 |
| `modeling/asakusa01/overhead.py`（新規） | 提灯の列とケーブル | 3 |
| `modeling/asakusa01/sectors.py` | `overhead` を加える | 3 |
| `tests/*` | 下の各 Task | 1〜3 |

## 実行の分担

- Task 1〜3 はオフラインで、実装サブエージェントに任せる。Task 4（計画のコマンドの実行だけ）と Task 5〜7（実機）は controller が行う
- プロジェクトは Git 管理外なので、レビューに渡す差分は作業前後の写しから作る
- 差分のブロックは、ファイルに保存して `patch -p1 --dry-run < FILE` で当たることを確かめてから `patch -p1 < FILE` で当てる。新規ファイルは本文をそのまま書く

---

### Task 1: 段階 3 の最終レビューの残り（縦樋と床下の汚れ）

**Files:**
- Modify: `modeling/asakusa01/surfaces.py`、`modeling/asakusa01/nakamise.py`、`tests/test_nakamise.py`、`tests/test_sectors.py`

**Interfaces:**
- Consumes: `layout.GROUND_TOP`（敷地の地面の上面 0.1m）
- Produces: 縦樋は窓の列の境目（`a + width * k / n`、k = 1..n-1）のうち、1 階の空きの内側に 0.3m 以上入る位置だけに立つ。乱数の引き方は変えない

テストの要否: 縦樋は要（自分の棟の窓・室外機・店先・扉と重ならないことを、生成した部品で確かめる。今のコードで失敗する）。汚れの帯はテクスチャの見え方なので、テストは書かず Task 6 の撮影で確かめる（継ぎ目・決定性は既存の `test_surfaces.py` が確かめる）。

- [ ] **Step 1: 失敗するテストを書く**

@@DIFF a-test-nakamise@@

@@DIFF a-test-sectors@@

Run: `uv run pytest -q`
Expected: `test_downspouts_keep_clear_of_windows_and_shop_fronts` だけが失敗する（78 passed, 1 failed）。

- [ ] **Step 2: 実装する**

@@DIFF a-surfaces@@

@@DIFF a-nakamise@@

- [ ] **Step 3: テストが通ることを確かめる**

Run: `uv run pytest -q`
Expected: 79 passed

- [ ] **Step 4: lint と記録**

Run: `uvx ruff check --select F,E9 --line-length 120 modeling tests`
Expected: `All checks passed!`

`artifacts/asakusa01/timing.md` の末尾に「# asakusa01 段階 4a の時間の記録」の表（段階 3 と同じ列）を作り、Task 1 の行を足す。

---

### Task 2: 設備と照明の仕組み

**Files:**
- Create: `modeling/asakusa01/fittings.py`、`modeling/asakusa01/lights.py`、`tests/test_fittings.py`
- Modify: `modeling/asakusa01/materials.py`、`build.py`、`pipeline.py`、`tests/test_pipeline.py`

**Interfaces:**
- Produces:
  - `fittings.eave_line(panel) -> list[Vec3]`、`fittings.eave_leds(parts, material, prefixes=("roof-",), drop=0.06) -> list[MeshData]`、`fittings.camera(yaw_deg, pitch_deg=20.0, arm=0.35) -> list[MeshData]`（板を原点にした局所座標）、`fittings.placed(parts, at)`、`fittings.cable_wrap(name, x, z, y0, y1, radius, turns, phase, material="cable")`、`fittings.antenna(cx, y, cz)`
  - `lights.MAX_LIGHTS = 12`、`lights.lights(layout) -> list[dict]`（`id`・`owner`・`position`・`type`・`color`・`intensity`・`range`・`shadow`）
  - `pipeline.attach_lights(children, specs)`（`build_world_manifest` が `layout_lights(layout)` で呼ぶ。持ち主が無ければ `ValueError`）
  - `build`: `Assembly.meta["parent"]` の持ち主に Blender で親子付けする
  - 素材 `led_magenta`・`led_amber`・`cable`・`cam_body`・`wa_paper`

テストの要否: 要。軒の LED が斜面の軒の線に沿うこと（長さと高さ）、照明が実在する持ち主に付き 12 灯以下で影なしであること、店の照明が店の中にあること、照明が持ち主のスロットの下に入り持ち主が無ければ止まることを、コードを実行して確かめる。Blender の親子付けは Task 3 のビルドとマニフェストで確かめる。

- [ ] **Step 1: 失敗するテストを書く**

`tests/test_fittings.py` を作る。

@@PYA tests/test_fittings.py@@

`tests/test_pipeline.py` に次の差分を当てる。

@@DIFF b-test-pipeline@@

- [ ] **Step 2: テストが失敗することを確かめる**

Run: `uv run pytest -q`
Expected: `tests/test_fittings.py` の収集エラーで止まる（`fittings`・`lights` のモジュールが無い）。`test_pipeline.py` の失敗（`layout_lights`・`attach_lights` が無い）は、モジュールを作った後でないと見えない。

- [ ] **Step 3: 実装する**

`modeling/asakusa01/fittings.py` を作る。

@@PY modeling/asakusa01/fittings.py@@

`modeling/asakusa01/lights.py` を作る。

@@PY modeling/asakusa01/lights.py@@

`modeling/asakusa01/materials.py`・`build.py`・`pipeline.py` に次の差分を当てる。

@@DIFF b-materials@@

@@DIFF b-build@@

@@DIFF b-pipeline@@

- [ ] **Step 4: テストが通ることを確かめる**

Run: `uv run pytest -q`
Expected: 84 passed

- [ ] **Step 5: lint と記録**

Run: `uvx ruff check --select F,E9 --line-length 120 modeling tests`
Expected: `All checks passed!`。`timing.md` に Task 2 の行を足す。

---

### Task 3: 建物の設備と頭上の物

**Files:**
- Create: `modeling/asakusa01/overhead.py`
- Modify: `modeling/asakusa01/gate.py`、`hozomon.py`、`hondo.py`、`precinct.py`、`nakamise.py`、`riverside.py`、`sectors.py`、`tests/test_fittings.py`、`tests/test_sectors.py`

**Interfaces:**
- Consumes: Task 2 の `fittings.*` と素材
- Produces: 子の assembly `kaminarimon-leds`・`kaminarimon-camera-s`・`-n`・`kaminarimon-cables`、`hozomon-leds`・`hozomon-camera-s`・`-n`、`hondo-hall-leds`、`gojunoto-leds`・`gojunoto-antenna`、`nakamise-<w|e><n>-leds`（いずれも `meta["parent"]` に持ち主）。riverside の `levee-camera-w`・`-e`。セクタ `overhead`（`lanterns-NN`・`cables-street-NN`・`cables-alley-NN`）、`overhead.CLEARANCE = 2.6`。`sectors.SECTORS` の末尾に `overhead`

テストの要否: 要。設備の持ち主が同じセクタの前の assembly にあること、通りの上の物が地面から 2.6m より下に来ないこと、線と金具が建物の塊に入り込まないこと、`overhead` の部品が外向きの閉じた殻であることを、コードを実行して確かめる。門の通り口に何も出ないことは既存の `test_gate_passages_are_clear` が子の部品も含めて確かめる。

- [ ] **Step 1: 失敗するテストを書く**

`tests/test_fittings.py`・`tests/test_sectors.py` に次の差分を当てる。

@@DIFF c-test-fittings@@

@@DIFF c-test-sectors@@

- [ ] **Step 2: テストが失敗することを確かめる**

Run: `uv run pytest -q`
Expected: `tests/test_fittings.py` の収集エラーで止まる（`overhead` のモジュールが無い）。

- [ ] **Step 3: 実装する**

`modeling/asakusa01/overhead.py` を作る。

@@PY modeling/asakusa01/overhead.py@@

@@DIFF c-gate@@

@@DIFF c-hozomon@@

@@DIFF c-hondo@@

@@DIFF c-precinct@@

@@DIFF c-nakamise@@

@@DIFF c-riverside@@

@@DIFF c-sectors@@

- [ ] **Step 4: テストが通ることを確かめる**

Run: `uv run pytest -q`
Expected: 87 passed。三角形（細分の前）の目安: gate 8,594、hozomon 18,670、hondo 15,014、precinct 23,892、nakamise 47,600、overhead 39,016、riverside 1,064。

- [ ] **Step 5: lint と記録**

Run: `uvx ruff check --select F,E9 --line-length 120 modeling tests`
Expected: `All checks passed!`。`timing.md` に Task 3 の行を足す。

---

### Task 4: テクスチャの焼き込み、ビルド、export、統合マニフェスト（controller）

テストの要否: 不要（ツールの実行で確かめる）。

- [ ] **Step 1: 段階 3 のマニフェストを写す**

```bash
test -e artifacts/asakusa01/stage3-manifest.json || cp content/asakusa01/asakusa01.json artifacts/asakusa01/stage3-manifest.json
```

- [ ] **Step 2: テクスチャを焼き直し、ビルドする**

外装のテクスチャ 3 種の汚れの帯が変わったので焼き直す（ほかの 6 種は同じ内容で書き直される）。`backdrop` は作り直さない。

```bash
uv run python -m modeling.asakusa01.surfaces > /dev/null && ls artifacts/asakusa01/textures | wc -l
for s in riverside gate hozomon hondo precinct nakamise overhead; do
  resoloop blender run modeling/asakusa01/build.py --arg=--sector --arg=$s --arg=--output --arg=artifacts/asakusa01/$s.blend \
    --json > artifacts/asakusa01/$s-run.json
  echo "$s $(jq -c .ok artifacts/asakusa01/$s-run.json) $(jq -c '[.objects,.triangles,.triangles_blender,.coloured,.ao.baked]' artifacts/asakusa01/$s-report.json)"
  jq -e '.coloured == .ao.baked' artifacts/asakusa01/$s-report.json >/dev/null || { echo "AO failed in $s: $(jq -c .ao artifacts/asakusa01/$s-report.json)"; break; }
done
```

Expected（試作の値。細分の後の全体は backdrop の 12,260 を含めて 261,254 三角形）:

```text
@@BUILDS@@
```

- [ ] **Step 3: export する**

```bash
for s in riverside gate hozomon hondo precinct nakamise overhead; do test -d "content/asakusa01/${s:?}-v1" && rm -rf -- "content/asakusa01/${s:?}-v1"; done
for s in riverside gate hozomon hondo precinct nakamise overhead; do
  t=$(uv run --no-project python -c "print(''.join(p.capitalize() for p in '$s'.split('-')))")
  resoloop blender export artifacts/asakusa01/$s.blend --output content/asakusa01/$s-v1 --parent Root \
    --name "$t" --collection "Asakusa01${t}Export" --preserve-hierarchy --pack-pbr --json \
    > artifacts/asakusa01/$s-export.json
  echo "$s $(jq -c '[.ok, .data.triangles]' artifacts/asakusa01/$s-export.json)"
done
```

Expected: 7 行とも `true`。三角形は Step 2 の `triangles_blender` と一致。警告は頂点色の注意、「More than 8 materials」「More than 16 submeshes」、nakamise の「More than 50,000 triangles」だけ。

- [ ] **Step 4: マニフェストを作り、オフラインで検証する**

```bash
uv run python -m modeling.asakusa01.layout
uv run python -m modeling.asakusa01.pipeline world
resoloop validate content/asakusa01/asakusa01.json --json | jq -c '{ok, issues: .data.issues}'
jq -c '[.assets[] | .kind] | group_by(.) | map({(.[0]): length}) | add' content/asakusa01/asakusa01.json
jq -c '[.. | objects | select(.type? and (.type|test("PBS|Texture|Light")))] | group_by(.type) | map({(.[0].type): length}) | add' content/asakusa01/asakusa01.json
jq -c '.children[] | select(.slot.key=="sector-gate") | .children[] | select(.slot.name=="kaminarimon") | [.children[] | .slot.name]' content/asakusa01/asakusa01.json
```

Expected:

```text
@@MANIFEST@@
```

- [ ] **Step 5: 構図を描画する（自己確認用）**

```bash
for v in v1 v3 v5 alley; do
  resoloop blender run modeling/asakusa01/preview.py --arg=$v --arg=artifacts/asakusa01/preview/stage4a-$v.png --json | jq -r .ok
done
```

Expected: すべて `true`。V3 で庇の LED ラインと通りの上の提灯の列、V1 で雷門の軒の LED が見える。

- [ ] **Step 6: 記録**

`timing.md` に Task 4 の行を足す。

---

### Task 5: 実機への反映（controller）

テストの要否: 不要（実機の操作）。

- [ ] **Step 1: 接続先を決める**

`resoloop discover --json` で探す（見つからなければ利用者に Resonite の起動とワールドを開くことを依頼し、ResoniteLink のポートを尋ねる）。`RESONITE_LINK_URL` に設定し、`resoloop doctor --json` が `ok: true`、`Asakusa01_Asakusa` がちょうど 1 つあること。ワールドを開き直した場合は、段階 3 の内容に対して diff が変更 0 件であることを先に確かめる（`artifacts/asakusa01/stage3-manifest.json` で）。

- [ ] **Step 2: diff を確認する**

```bash
resoloop diff content/asakusa01/asakusa01.json --state .resoloop/asakusa01/state/asakusa01.json \
  --brief --report artifacts/asakusa01/diff-stage4a.json --json > artifacts/asakusa01/diff-stage4a.out.json
jq -c '{ok: .ok, err: .error.code, creates: .data.creates, updates: .data.updates, deletes: .data.deletes, warnings: .data.warnings}' artifacts/asakusa01/diff-stage4a.out.json
jq -r '.data.operations[] | [.action, .kind, (.path // "")] | @tsv' artifacts/asakusa01/diff-stage4a.out.json | awk -F'\t' '{split($3,a,"/"); print $1, $2, a[1]"/"a[2]"/"a[3]}' | sort | uniq -c | sort -rn | head -20
```

Expected: エラーが無い。削除 0 件。テクスチャ 3 枚と nakamise の縦樋の変わった棟のメッシュは取り込み直しになる。作成は `sector-overhead` とその 36 オブジェクト、持ち主の下の設備の子と照明 11 灯、堤防のカメラ 2 本、それらのメッシュと素材。

- [ ] **Step 3: apply し、もう一度 apply して収束を確かめる**

```bash
resoloop apply content/asakusa01/asakusa01.json --state .resoloop/asakusa01/state/asakusa01.json --json > artifacts/asakusa01/apply-stage4a.json
jq -c '{ok, summary: (.data | del(.operations) | del(.recovery))}' artifacts/asakusa01/apply-stage4a.json | head -c 1500
resoloop apply content/asakusa01/asakusa01.json --state .resoloop/asakusa01/state/asakusa01.json --json > artifacts/asakusa01/apply-stage4a-again.json
jq -c '.data | {slotsCreated, slotsUpdated, componentsAdded, componentsUpdated, componentsDeleted, assetsImported}' artifacts/asakusa01/apply-stage4a-again.json
resoloop diff content/asakusa01/asakusa01.json --state .resoloop/asakusa01/state/asakusa01.json --deletes-only --json | jq -c '[.data.operations[]?] | length'
resoloop test content/asakusa01/asakusa01.json --state .resoloop/asakusa01/state/asakusa01.json --json | jq -c '{ok, passed: .data.passed}'
```

Expected: 1 回目が `ok: true`。2 回目は書き込み 0 件。削除の候補 0 件。test 成功。アセットの差し替え（メッシュの取り込み直し）に伴う更新は diff の件数に出ないので、apply の `componentsUpdated` と取り込みの件数で確かめる（段階 3 の報告）。`Light` の型やメンバーで diff の検証が止まったら、`resoloop type describe FrooxEngine.Light` で実機のメンバーを確かめて `pipeline.attach_lights` を直す。

- [ ] **Step 4: 記録**

`timing.md` に Task 5 の行を足す。

---

### Task 6: 撮影（controller）

- [ ] **Step 1: 撮影する**

撮影の前に、利用者に asakusa01 のワールドを前面に出してもらう（背面だと画像が真っ黒になる）。

```bash
for v in v1 v2 v3 v4 v5 v6 v7 overview alley cross; do
  resoloop capture content/asakusa01/asakusa01.json --camera $v --output artifacts/asakusa01/qa/stage4a-$v.jpg --json | jq -c "{v: \"$v\", ok, error: .error.code}"
done
```

Expected: すべて成功。画像を開いて Review Focus 1・2 と、雑居ビルの床下の汚れが床の縁のすぐ下から始まることを確かめる。LED が昼の光で見えなければ、`led`・`led_magenta`・`led_amber` の `emission_strength` を上げて Task 3 Step 2 以降をやり直す。

- [ ] **Step 2: 記録**

`timing.md` に Task 6 の行を足す。

---

### Task 7: 段階 4a の報告（controller）

- [ ] **Step 1: 最終の検証**: `uv run pytest -q`（87 件）、ruff、apply の書き込み 0 件
- [ ] **Step 2: 報告**: `artifacts/asakusa01/stage4a-report.md` に、反映した内容（設備の種類と持ち主、`overhead` の物の数、照明、三角形の集計）、apply の結果、撮影と所見、計画から変えた点、段階 4b への申し送り（文字のアトラスのフォントと Pillow、看板を持ち主の子にする方法は 4a と同じ、シャッターの LED 画面、電光掲示板の Panner2D、ホロの FresnelMaterial、大提灯の電子ペーパーの帯）、所要時間を書く
- [ ] **Step 3: 計画の状態**: この計画を completed にし、文書用の worktree でコミットする（push・PR は利用者の指示があるときだけ）
- [ ] **Step 4: Issue #69**: 段階 4 のうち 4a のチェックを入れ、「次の作業」を段階 4b の計画づくりに書き換える
