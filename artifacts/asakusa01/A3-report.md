# asakusa01 A3 門と本堂の看板（大提灯の帯・協賛ホロ・案内ホロ）の報告

- 日付: 2026-10-11
- 子 Issue: https://github.com/usaturn/create-reso-world/issues/73（親 #69）
- Spec: `docs/superpowers/specs/2026-10-10-asakusa01-nova-asakusa-design.md`（r4。4.1・5.2・6.2〜6.5・8.2・11）
- Plan: `docs/superpowers/plans/2026-10-11-asakusa01-a3-gate-hondo-signs.md`（create-reso-world のブランチ `docs/asakusa01-A3`。承認 `254ea14`、利用者の継続の指示による。実行は Subagent-driven。push・PR は未実施）
- コード: ワールドのローカル Git のブランチ `si/A3`（worktree `worlds/asakusa01-A3`、基点 `main` の `5e5fbfe`）
- ResoLoop: 0.1.0-preview.17.fork.20261009.g84c7932、Blender 5.0.1。実機には触っていない

## 作った物

| オブジェクト | セクタ | 親 | 中身 | 三角形 |
|---|---|---|---|---|
| `kaminarimon-lantern-band` | gate | `kaminarimon-lantern` | 雷門の大提灯の胴の中ほどに巻いた電子ペーパーの帯（高さ 0.8m、`band_kaminarimon`、文は「雷門 ◆ KAMINARIMON ◆ 欢迎 ◆ 환영 ◆」が流れる） | 392 |
| `plaza-guide-post` | gate | なし | 広場の案内ホロの台座（金属の柱と上端の発光面 `led`）。当たり判定 `col-plaza-guide-stand` | 24 |
| `plaza-guide` | gate | `plaza-guide-post` | 多言語の案内ホロ 2 枚（上 `KAMINARIMON / 雷門 / 雷门 / 가미나리몬`、下 `SENSO-JI ↑ / 浅草寺 / 浅草寺 / 센소지`。`holo_text` の区画 4・3。南向きで「↑」が北の浅草寺を指す）。X -10.2〜-7.8、Z 3.0、高さ 1.55〜2.85m | 24 |
| `nakamise-holo` | gate | なし | 仲見世の入口の「NAKAMISE / 仲見世 / 仲见世 / 나카미세」（`holo_text` の区画 5、幅 4.8m）。X -2.4〜+2.4、高さ 5.9〜7.1m、Z 19.8、南向き | 12 |
| `hozomon-sponsors` | hozomon | `hozomon` | 協賛企業のホロ 3 枚（新しい素材 `holo_sponsor`）。千早・イワサキ・テラウェア（TNX の四大勢力から）、自作の図案（輪のある惑星・六角形の岩山・線の地球）と社名・カタカナ。幅 4.8m、X -5.4・0・+5.4、高さ 12.5〜13.7m（下の屋根の 0.8m 上）、Z 91.8、南向き | 36 |
| `hondo-lantern-band` | hondo | `hondo-lantern` | 本堂の大提灯の帯（高さ 0.6m、`band_hondo`、「浅草寺 ◆ SENSO-JI ◆ 南無観世音菩薩 ◆」） | 392 |

照明は足していない（11/12 灯のまま）。ホロと帯は A1 の変換で UnlitMaterial（ホロは Additive・ZWrite Off、帯は Opaque と Panner2D）になる。

### セクタごとのオブジェクト数と三角形（細分の後、Blender の値）

| セクタ | 波 1（`main`） | A3 | 差 |
|---|---|---|---|
| gate | 6・15,526 | 10・15,978 | +4・+452 |
| hozomon | 6・32,210 | 7・32,246 | +1・+36 |
| hondo | 5・36,674 | 6・37,066 | +1・+392 |

統合マニフェスト: `resoloop validate` 成功（issues 0）。メッシュ 148 → 154、テクスチャ 30 → 34（A1 の `holo`・`band-kaminarimon`・`band-hondo` を初めて使い、`holo-sponsors` が増えた）、UnlitMaterial 4、Panner2D 2、Light 11。ほかの 8 セクタの書き出し物は `main` から写した波 1 の物。

## Plan・試作から変えたこと（Plan の「決めたこと」）

1. **協賛ホロは新しいアトラス `holo-sponsors`**: A1 の `holo` の区画 0〜2（`IWASAKI GROUP`・`YAOYOROZU`・`TERRAWARE`、文字だけ）を使わない。Spec 5.2 の「企業名は TNX に出てくる名前、図案は自作」に対し、ヤオヨロズは `tmp/TNX.txt` に無く、区画に図案も無いため。A1 のカタログは共有のファイルなので変えず、自分の一覧 `SPONSORS` とアトラスを足した（4 行目は空き）
2. **案内ホロ**: 試作の 1 枚から 2 枚（場所の名前と方角）にし、台座を当たり判定付きの別の物 `plaza-guide-post` にした（ホロは台座の子）。台座とホロを 1 つの物にすると、塊の高さを超えない決まり（`test_buildings_stay_under_their_layout_height`）に当たるため
3. **仲見世の入口のホロを動かした**: 試作の位置（Z 14.3）は南から大提灯の真後ろに隠れ、V2 ではカメラの後ろになる。提灯の列の 1 本目（Z 17.0）と 2 本目（Z 22.7）の間の Z 19.8 にし、雷門の通路から大提灯の下に見え、V2 の画面の上部に入るようにした
4. 帯と協賛ホロの位置は試作どおり

## 共有のファイルの変更

すべて追記で、既存の項目の順と中身は変えていない。

| ファイル | 変更 | コミット |
|---|---|---|
| `modeling/asakusa01/signage.py` | `ATLASES` の末尾に `holo-sponsors`、`TICKER_ASPECT` の後に一覧 `SPONSORS` | `44a0df2` |
| `modeling/asakusa01/signs.py` | `signage` の import に `SPONSORS`（import の行を折り返し直した）、`holo()` の後に図案 3 種・`EMBLEMS`・`sponsor_holos()`、`textures()` に 1 行 | `44a0df2` |
| `modeling/asakusa01/materials.py` | `MATERIALS` の `holo_text` の直後に `holo_sponsor` | `48804d5` |
| `modeling/asakusa01/layout.py` | 定数 `PLAZA_GUIDE`（`KAWATO_PARKING` の後）、`_site_masses()` の `kawato-post` の後に塊 `plaza-guide-stand`（kind `stand`、セクタ `gate`、遮蔽物にしない） | `5a02840` |

持ち主のファイル: `gate.py`（`sign_assemblies`）・`hozomon.py`（`sponsor_parts`）・`hondo.py`（帯）・`tests/test_signage.py`（`61e6de1`・`5240bde`）。`sectors.py`・`pipeline.py`・`build.py` は変えていない。

## 検証

- `uv run pytest -q`: 150 件成功（既存 148 件 + 新規 2 件。区画のテストに 1 項目を追加）。`uvx ruff check --select F,E9 --line-length 120 modeling tests` 成功
- 新しいテスト: 浮いたホロ 3 つ（名前で選ぶ）が全セクタのほかの部品（自分の台座と隣の板を含む）から 5cm 以上離れる（段階 3 の M-4）、大提灯の帯が提灯の子で胴の中ほど（±5cm）にあり胴の内側に入らない、協賛企業の数がアトラスの区画に収まる。値をずらして、仲見世のホロを提灯の列へ・帯を胴の内側へ・帯を 1m 上へ・案内ホロを台座へ・協賛ホロを下の屋根へ動かすと失敗することを確かめた
- 豆腐: 既存の `test_sign_textures_are_drawn_the_same_every_time` が新しいテクスチャも描いて `check_glyphs` で確かめる。`holo-sponsors.png` は目でも確かめた
- Blender のビルドと export（`gate`・`hozomon`・`hondo`）、統合マニフェストの `resoloop validate` が成功（上の表）。親子は計画どおり（`kaminarimon-lantern` の子に帯、`plaza-guide-post` の子に `plaza-guide`、`hozomon` の子に `hozomon-sponsors`、`hondo-lantern` の子に帯）
- Cycles のプレビュー（実機ではない。Unlit・Additive・流れる文字は再現しない）: `artifacts/asakusa01/preview/A3-v1.png`（雷門の帯と左手の案内ホロ）、`A3-v2.png`（画面上部の NAKAMISE、スカイツリーの先端の上）、`A3-v4.png`（宝蔵門の上の層の前の協賛ホロ 3 枚）。プレビューの画像は Git の追跡対象外

## レビュー

Subagent-driven の手順で、Task ごとのレビュー 3 回と最終レビュー 1 回を受けた。

1. Task 1〜3 のレビュー（sonnet）: どれも仕様どおり・Approved。Critical 0・Important 0、Minor 計 9（直さない。台帳 `A3-sdd-ledger.md`）
2. 最終レビュー（opus、`git diff main...si/A3`）: **マージしてよい**。Critical 0・Important 0・Minor 7。一時 clone で A3 単体 150 件、A3 に C1・C3・A2・A4 を重ねて 168 件成功（A2・A4 との文字の上のぶつかりは両方を残して解いた）を確かめた。利用者の方針（致命的な指摘だけ直す）により修正はしない。Minor のうち統合と段階 7 に関わるものは下の「統合と実機で確かめてほしいこと」に書いた

## 統合と実機で確かめてほしいこと

### マージ

- **A2（`si/A2`）**: `tests/test_signage.py` の import・定数・末尾のテストがぶつかる。両方を残す（import は `build_layout`・`sector_assemblies` などが重なるので 1 つにまとめる）
- **A4（`si/A4`）**: `signs.py` の `signage` からの import の行（A3 が `SPONSORS` を足して折り返し直した）と `textures()` の追記がぶつかる。両方を残し、import 文は 1 つにまとめる（2 つ並べると ruff F811 で失敗する）。`materials.py`・`signage.py` は自動で結合できる
- C1・C3 とはぶつからない（`git merge-tree` で確認）

### 実機（撮影は V1・V2・V4）

- **V1**: 雷門の大提灯の帯が流れ、継ぎ目で文字が跳ばないこと。左手の案内ホロ（2 枚）が昼に読めること。案内ホロは南向きなので、スポーン地点（原点）からは約 72° 斜めに見える（「↑」を北の浅草寺に向けるため）
- **V2**: 画面上部の NAKAMISE がスカイツリーの先端（仰角約 42°）の約 2° 上に来る構図。背景が空なので、Additive の文字が昼に白っぽく沈まないか。A4 の吊り飾り `holo-garland-01`（Z 19.86）がホロの 0.64m 下に来るので、重なりの見え方
- **V4**: 宝蔵門の上の層の前に協賛ホロ 3 枚。図案と社名が昼に読めるか
- **本堂**: 本堂の大提灯の帯（`hondo-lantern-band`）が流れること（V5 か本堂の前から）
- 波 2 で初めて入る UnlitMaterial・Panner2D は、統合役の最初の反映で inspect し、再 apply が 0 件で収束することを確かめる（#69 の手順）。A3 の素材は `ul_..._holo_text`・`ul_..._holo_sponsor`・`ul_..._band_kaminarimon`・`ul_..._band_hondo`

### 段階 7・ほかの子 Issue への申し送り

- 浮いたホロのテストは地面の円盤 `ground-ring` の外接箱とも比べている。円盤の外縁が上がるため、案内ホロの下端との差は 9cm しかない。段階 7 で円盤の傾き（`RING_SLOPE`）を変えてテストが落ちたら、比較の相手から `ground-ring`・`site-ground` を外す
- 案内ホロの下の板（地面から 1.45〜2.05m）は台座の当たり判定の外にあり、横を歩くと顔がホロを通り抜ける（ホロなので許容。気になれば板を上げるか `GUIDE_W` を狭める）
- `hozomon.py` のモジュールの docstring は「stage 4 adds the sponsor holograms near them」のまま（古い）
- A1 のカタログの `HOLO_TEXTS` の区画 1 と横長の広告 `ad-wide-2` の「ヤオヨロズ」は `tmp/TNX.txt` に無い（A3 のファイルではないので変えていない）。`HOLO_TEXTS` の区画 0〜2 は使われないまま `holo.png` に残る
- B4（#78）に案内ホロが占める範囲を連絡した（layout にあるのは台座の箱だけ）。A4（#74）に仲見世のホロの位置を連絡した。A4 の現在の版（`3c3fd1d`）の吊り飾りと A3 のホロは 5cm 以内で接触しない（読み取りだけの試算）

## 所要時間

着手 16:31、完了報告 17:20 ごろ（約 49 分）。内訳は `timing-A3.md`。
