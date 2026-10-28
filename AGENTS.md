# ResoLoop project guide

Use `resoloop` as the only mutation interface for Resonite content in this project. Use the project skills under `.agents/skills/` for the requested workflow. If no connection URL is configured, follow resonite-build's automatic discovery workflow: discover first, connect if there is one candidate, or ask the user to choose if there are multiple. Run `resoloop doctor --json` with the selected URL before world work.

## Required workflow

- Inspect unfamiliar Component types, members, methods, and Flux nodes through Reflection or Flux-SDK metadata. Never guess runtime names.
- Before mutation, review `diff --brief` targets and reasons. Diff already includes offline and runtime Reflection validation; standalone validate is for offline authoring or diagnosis. Apply repeats preflight. Re-run the same apply and confirm it converges without writes.
- Keep declarative content in `content/`, ProtoGraph source in `flux/`, and session state under `.resoloop/`.
- Prefer stable selectors such as `$slot:key`, `$component:key`, and `$member:key.Member`; pass `--state` after reconnecting.

## Resonite safety

- Never delete or mutate `Root`, an unverified ID, or existing user content outside the requested ownership boundary.
- Put experiments below an unmistakable `ResoLoop_Test_*` Slot and clean only its exact verified ID.
- Review delete candidates before `--prune --yes`. Slot delete and Component remove always require explicit `--yes`.
- Treat ResoniteLink IDs as session-scoped and re-observe after a session restart.

## このプロジェクト固有

- テスト: このディレクトリで `uv run pytest` を実行する
- ワールド: asakusa01（トーキョーN◎VA のアサクサ、雷門〜仲見世〜宝蔵門）。所有キーは `asakusa01`、所有ルートスロットは `Asakusa01_Asakusa`（root slot key `root`）。slum02〜04 を含む所有範囲外のコンテンツは変更しない
- `modeling/asakusa01/ar_displays.json` の mode を書き換えたら `uv run python -m modeling.asakusa01.pipeline world` を実行する（`flux/ARAds*.pg` と `flux/ar-ads.flux.json` も同時に再生成される。apply 後は flux の再デプロイも必要）
- state ファイル: `.resoloop/asakusa01/state/asakusa01.json`。描画距離の確認用の目印は所有キー `asakusa01-range-test`、state `.resoloop/asakusa01/state/range-test.json` で、確認後に削除する
- 設計: `docs/superpowers/specs/2026-10-10-asakusa01-nova-asakusa-design.md`（create-reso-world）
- 進捗と次の作業: create-reso-world の Issue #69（https://github.com/usaturn/create-reso-world/issues/69）。作業を始める前に読み、終えたらチェックと「次の作業」を更新する
- Blender は `.resoloop.json` の `blenderExecutable`（`.resoloop/blender-system-python`）で起動する

## 並列作業（Issue #69 の子 Issue）

- このプロジェクトは Git リポジトリ `usaturn/reso-world-sensoji`（非公開、remote は `origin`）。`main` が統合の基準で、統合したら `main` を push する。`si/<ID>` は push しない。実機の state（`.resoloop/`）と統合マニフェスト（`content/`）は Git に入れず、この checkout にだけある
- 2026-10-16 に履歴を 1 コミット（旧 `main` の `407ff5d` と同じ tree）にまとめた（create-reso-world #92）。Issue・Plan・報告にある旧 SHA は、`/workspaces/reso-world/worlds/asakusa01-history-407ff5d.bundle` を別の場所に `git clone --bare` して引く。このリポジトリには fetch しない
- Meshy の原本 `worlds/asakusa01-meshy/` と旧履歴のバンドルは、まとめて 1 つのアーカイブにして Google Drive に保存してある（https://drive.google.com/file/d/1jWPPHT_7RGh6cB2PpTFD7pADLYCWFAo0/view?usp=drive_link）。ローカルの原本も消さない
- 子 Issue の担当は、ブランチ `si/<ID>`（例 `si/A1`）と兄弟の worktree `worlds/asakusa01-<ID>/` で作業する: `git -C /workspaces/reso-world/worlds/asakusa01 worktree add ../asakusa01-<ID> -b si/<ID> main`。worktree では `uv sync` し、テクスチャを `uv run python -m modeling.asakusa01.surfaces`、看板のテクスチャを `uv run python -m modeling.asakusa01.signs` で焼いてからビルドする（看板のテクスチャが無いと、看板を置かないセクタも含めてどのセクタのビルドも `FileNotFoundError` で止まる）
- 実機（Resonite、`resoloop diff`・`apply`・`capture`）に触るのは統合役（Issue #69 を受け持つセッション）だけ。子 Issue の担当は、オフラインのテスト・ruff・自分のセクタの Blender ビルドと export・統合マニフェストの `resoloop validate` まで
- 持ち主のファイルは子 Issue に書いてある。共有のファイル（`sectors.py` の一覧、`materials.py` の `MATERIALS`、`pipeline.py`、`layout.py`、`build.py`）を変えるときは最小にし、コミットを分け、子 Issue の完了報告に書く
- 看板のカタログとアトラス（`signage.py` の `ATLASES`・`SHOP_NAMES`・`BLADE_TEXTS`・`HOLO_TEXTS`、`signs.py` の `SQUARE_ADS`・`WIDE_ADS`）も、波 2 からは共有のファイルとして扱う。既存の項目の順と中身を変えない（区画を `(first + k) % len(...)` で選ぶと、途中に足しただけで全部の店の看板の文字が入れ替わる）。足すときは末尾に足すか、自分の文を別のリスト・別のアトラスに持つ。袖看板の区画は 16/16 で満杯（波 1 の統合時点）
- 時間の記録と報告は子 Issue ごとのファイル（`artifacts/asakusa01/timing-<ID>.md`・`<ID>-report.md`）に書く。`timing.md` と `stage*-report.md` は統合役だけが書く
- `git clean` を使わない（`.resoloop/` の state やビルドの成果物を消す）。`.resoloop/` を変更しない
