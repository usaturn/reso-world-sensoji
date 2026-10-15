# 計画づくりの補助スクリプト（段階 3〜4b で使ったもの）

スクラッチパッドで使ったものの写し。パスは作った時のスクラッチパッドを前提にしているので、使うときは置き場所に合わせて直す。

- `extract_plan_blocks.py PLAN.md OUTDIR`: Plan の本文から ```diff を `OUTDIR/NN.diff` に、「`path` を作る。」「…を次の内容に置き換える。」の直後の ```python をそのファイルに書き出す（cwd 基準）。Plan の検証は、土台の写しで実行 → `for d in OUTDIR/*.diff; do patch -p1 < $d; done` → 試作と `diff -rq` で一致を確かめる
- `mkstates-4b.sh`: 4b の試作（`base` = 4a 完成、`work` = 試作の完成）から Task ごとの途中状態（`s1`・`s2`）と差分（`diffs/`）を作り、各状態で pytest を回す。`s1` の `test_signs.py` はフォントを置かないと失敗する
- `build-export-manifest-4a.sh`: 段階 4a の Task 4（テクスチャの焼き込み、7 セクタのビルド、AO の数の確認、export、統合マニフェスト、validate、プレビュー）。プロジェクトのディレクトリで動く
- `build-4b-prototype.sh DIR`: 4b の試作の看板のテクスチャ、ビルド、export、マニフェスト、validate
- `preview_at.py`: `resoloop blender run preview_at.py --arg=px --arg=py --arg=pz --arg=tx --arg=ty --arg=tz --arg=fov --arg=out.png --arg=samples` で、任意の視点から全セクタの .blend を Cycles で描く（頂点色を掛けて見せる。Unlit やコマ送りは再現しない）。プロジェクトのルートに置いて使う
