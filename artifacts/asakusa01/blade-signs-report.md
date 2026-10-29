# ビルの袖看板の差し替え

2026-10-29。ResoniteLink `ws://localhost:22270`、Resonite 2026.10.27.1325、ResoniteLink 0.13.1.0、ResoLoop 0.2.0。

## 変更

- 既存の袖看板10基に、指定された `docs_draft/images/nova/tatekan/` の00〜09番を1枚ずつ割り当てた。10〜20番は使用しない。同じシートの左右2コマだけを往復し、別の店のシートには切り替えない。両面に同じ内容を表示する。
- 順番は既存の配置生成順（西側w1〜w4、東側e1〜e4。同じビルでは南から北）。export後のスロットの辞書順では割り当てない。
- 各コマは4秒静止＋1秒クロスフェード。切り替えは5秒間隔、左右1往復は10秒。
- 原画像は全て793×1983・不透明。左右半分の比率をそのまま使い、高さ3.6m、幅0.7198184569m。リサイズ・色変換・透過画像への加工はせず、使用する10枚の原本を `assets/nova_tatekan/` にバイト単位で同一のまま保存した。
- UnlitMaterialのAdditive、ZWrite Offで黒背景を透過させる。元の不透明な裏板と文字のメッシュを除き、3cm幅の中空の金属枠と既存の支持金具を残した。
- 専用の `flux/BladeCrossfade.pg` は35ノード、1モジュール。各利用者がWorldTimeDoubleから2色をローカルに計算し、2つのValueMultiDriverで各10素材へ配る。毎フレームの同期書き込み、保存済み期限、店ごとの大型グラフは使わない。
- 既存のAR広告34台のソース・モード・Fluxには変更がない。

## 割り当て

| 既存の袖看板 | シート |
| --- | --- |
| back-w1-0 | 00_kawato_consultation_redone.png |
| back-w1-1 | 01_tsugihagi_repair_redone.png |
| back-w2-0 | 02_chokketsudo_neuro_redone.png |
| back-w3-0 | 03_cultured_sushi_redone.png |
| back-w4-0 | 04_natural_meat_redone.png |
| back-e1-0 | 05_nezu_detective_redone.png |
| back-e1-1 | 06_tetsu_no_eri_redone.png |
| back-e2-0 | 07_gozouroppu_izakaya_redone.png |
| back-e3-0 | 08_mirage_holo_salon_redone.png |
| back-e4-0 | 09_bar_2_seconds_redone.png |

## 再生成と実機反映

1. `resoloop blender run modeling/asakusa01/build.py --arg=--sector --arg=nakamise --arg=--output --arg=artifacts/asakusa01/nakamise-blades.blend --json`
2. `resoloop blender export artifacts/asakusa01/nakamise-blades.blend --output <新しい出力先> --parent Root --name Nakamise --preserve-hierarchy --pack-pbr --json`。既存のbundleを控えてから `content/asakusa01/nakamise-v1/` として採用する。
3. `uv run python -m modeling.asakusa01.pipeline world`。統合マニフェストと袖看板の `flux/blade-signs.flux.json` を再生成する。
4. diffの変更対象を確認し、同じworld stateでapplyする。画像は `--texture-transfer data` で転送した。
5. `RESONITE_MANAGED_DATA_PATH=/home/vscode/.local/share/create-reso-world/resonite-managed-data/2026.9.18.82 resoloop flux deploy-manifest flux/blade-signs.flux.json --url ws://localhost:22270 --json`
6. 同じapplyで書き込み0件を確認する。ワールド保存は利用者に依頼する。

再ビルドはnakamiseのみ。8つの袖看板のメッシュを変更し、隣接する8棟のメッシュはAOの頂点色だけが変化した。後者の形・UV・法線・接線・面構成は同一であることを比較した。他セクタのbundleは変更していない。nakamiseのexport後の三角形は131,808→131,768。

共有されていた旧sign_bladeの画像・素材はhanayashikiでも使用中のため削除されず、共有プロバイダ2スロットの親がnakamiseからhanayashikiへ移った。8つの袖看板のMeshRendererは素材リストが2→1へ縮むため、diffに従って置き換わった。`--prune`は使用していない。

## 検証

- 作業前にdoctor成功、スキル同期済み、元のpipelineで再生成後のdiffが変更0件。
- `uv run pytest -q`: **370 passed**。最初の全件実行は、袖看板の親を持たない既存の簡易bundle用fixtureで失敗した。AR装置と同様に袖看板の拡張をfixtureで無効化してから、全件を再実行した。
- 新しい2ファイルのruff、および変更したPython全ファイルのE9/F検査は成功。全ルールの既存ファイルの指摘は変更前後とも137件で、新しい種類の指摘はない。
- Flux check/build、validate-manifest、実機deploy成功。4つのbindingのIDが実機のメンバーと一致し、専用モジュールが意図した所有下の親にあることを確認。
- 実機でt=0、3、4、4.5、5、8.999、9、9.5、10、1000004.5を指定。全10基・20素材のアルファが各時刻で一致。往路・復路と10秒の折り返し、長時間後を確認。
- 実機で10シートの参照、20素材のコマのUVオフセット、面のサイズ、8つのObjectRoot、取り込み直した16メッシュのURLをstateと照合した。
- 撮影で00番の左コマ・右コマ・半分ずつのクロスフェード・裏側・斜めからの表示を確認。黒背景から奥の建物や景色が見え、両面で文字が正方向に読める。中空の枠は画像の外周に沿う。
- 撮影用の最初の低いカメラは周辺の建物に隠れた。カメラだけを上げ、`capture-oblique.jpg`で見直した。看板の配置を見え方に合わせて動かしてはいない。
- テスト時計は `UseTestClock=false`、`TestSeconds=0` に戻し、実時間再生を確認。
- deploy後のdiff: **変更0件、no-op 3,203**。同じapply: **全書き込み0、アセット再取り込み0**。
- `resoloop test`: **20/20**。これはスロットの存在を調べる構造の検査であり、上記の時刻指定・参照・画像の確認とは区別する。
- 最初の再apply検証は呼び出しの60秒制限で中断した。残存プロセスがなく実機が応答すること、diffが0件であることを確認し、制限を付けずに同じapplyをやり直して書き込み0件を得た。
- 2026-10-29 11:29 JST、利用者から「保存済みです」と連絡。保存後の同じマニフェスト・stateによるdiffも**変更0件、no-op 3,203、警告なし**。保存後にワールドへの書き込みは行っていない。

## 確認結果と保存先

利用者からワールドの保存済みの連絡を受けた。2026-10-29には、保存したワールドを開き直し、途中参加・複数ユーザーでの表示確認にも問題がないとの報告を受けた。これらは利用者の実機確認の結果として記録する。

`main` の834ac09から変更したソース・使用画像10枚・Flux・テスト・本報告をGitで管理し、利用者の指示により `usaturn/reso-world-sensoji` の `origin/main` へpushする。コミットSHAとpushの結果はcreate-reso-worldのIssue #69に記録する。再生成したbundle・統合マニフェスト・実機stateはGitに含めず、このcheckoutだけに保持する。個人設定 `.claude/settings.local.json` とローカルの `tmp/` もコミットしない。

控え、割り当てのハッシュ、diff/apply、Flux、runtimeの標本、撮影画像は、検証の追跡用として次に保持する。

`/workspaces/reso-world/tmp/agents/blade-signs.x327so70/`

## 所要時間

2026-10-29 03:55〜04:29 JST、約34分。目安の内訳: 調査・Reflection・方針確認6分、実装・fixtureの調整8分、Blenderと全件検証8分、実機反映・時刻照合・撮影9分、報告3分。11:29 JSTの保存後確認・記録更新は別途約1分（利用者の連絡待ちは含めない）。コミット前の再検証では、pytest全370件・新規ファイルのruff・変更したPythonのE9/F・Fluxマニフェストの検査・原本10枚の一致を改めて確認した。
