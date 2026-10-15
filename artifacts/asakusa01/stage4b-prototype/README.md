# 段階 4b（文字・LED 画面・ホロ）の試作

段階 4a の完成状態（このプロジェクトの現在のコード、pytest 90 件）を土台に、スクラッチパッドで動かした試作を退避したもの。Plan はまだ作っていない（次のエージェントが `docs/superpowers/plans/` に作る）。

## 中身

- `stage4b-prototype-full.diff`: 現在のプロジェクト（4a 完成）→ 試作の完成状態の差分（`patch -p1` で当たる。新規ファイルも含む）。当てた後に `uv sync` → `uv run pytest -q` で 99 件成功、ruff（F・E9）成功を確認済み
- `diffs/`: Plan の Task に分けた差分（a- = Task 1 文字の仕組み、b- = Task 2 配置、c- = Task 3 Unlit 変換）。`files/` は新規ファイルの完成版と Task 1 時点の版（`*.task1.py`）
- `fonts/`: Spec 6.4 の OFL フォントとライセンス（Dela Gothic One は `worlds/slum02/assets/fonts` から、Yuji Syuku・Noto Sans SC/KR は https://raw.githubusercontent.com/google/fonts/main/ofl/{yujisyuku,notosanssc,notosanskr}/ から 2026-10-11 に取得）。本実装ではプロジェクトの `assets/fonts/` に置く
- `plan4a_template.md`: 段階 4a の Plan の雛形（Plan の書き方の参考。`@@DIFF name@@` などの印を `diffs/` と新規ファイルの本文で置き換えて Plan にした）
- `tools/`: 計画づくりの補助スクリプト（`tools/README.md`）

## 試作で確かめたこと

- Blender のビルド・export・統合マニフェストの `resoloop validate` が成功（メッシュ 158、テクスチャ 29、UnlitMaterial 11、AtlasInfo/UVAtlasAnimator/TimeIntDriver 各 5、Panner2D 3、Light 11）
- Cycles のプレビューで、店の看板（庇の縁）の文字が東西どちらの列でも左から右に読めること、雷門の大提灯の帯（「雷門」）、宝蔵門の協賛ホロ、袖看板が出ることを確かめた（実機ではない。プレビューは Unlit とコマ送りを再現しない）
- 実機の Reflection で型のメンバーを確認済み: UnlitMaterial（Texture・TintColor・TextureScale・TextureOffset・BlendMode・Sidedness・ZWrite）、AtlasInfo（GridSize・GridFrames）、UVAtlasAnimator（ScaleField・OffsetField・AtlasInfo・Frame）、TimeIntDriver（Scale・Repeat・PingPong・Target）、Panner2D（_target・_speed・_repeat）

## 既知の注意

- Task 1 の途中状態でテスト `test_signs.py` が `OSError: cannot open resource` で失敗するのは、フォントを `assets/fonts/` に置く前だから。Plan の Task 1 の最初の Step でフォントを置くこと
- 試作のシャッターは 3cm 奥へ下げた（LED 画面がシャッターの位置で店の正面になる）。店の棟の乱数は変えていない
- 提灯の針金（y 5.35）と電光掲示板（y 4.92〜5.16）は干渉しない（4a の修正で針金を梁の中心へ上げたため）
