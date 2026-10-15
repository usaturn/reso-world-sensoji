#!/bin/bash
set -u
cd "$1"
t0=$(date +%s)
uv run python -m modeling.asakusa01.signs > /dev/null && ls artifacts/asakusa01/signs | wc -l
for s in gate hozomon hondo nakamise overhead; do
  resoloop blender run modeling/asakusa01/build.py --arg=--sector --arg=$s --arg=--output --arg=artifacts/asakusa01/$s.blend \
    --json > artifacts/asakusa01/$s-run.json
  echo "$s $(jq -c '.ok, .error.message' artifacts/asakusa01/$s-run.json | head -c 300) $(jq -c '[.objects,.triangles,.triangles_blender,.coloured,.ao.baked]' artifacts/asakusa01/$s-report.json)"
done
for s in gate hozomon hondo nakamise overhead; do
  rm -rf -- "content/asakusa01/${s:?}-v1"
  t=$(uv run --no-project python -c "print(''.join(p.capitalize() for p in '$s'.split('-')))")
  resoloop blender export artifacts/asakusa01/$s.blend --output content/asakusa01/$s-v1 --parent Root \
    --name "$t" --collection "Asakusa01${t}Export" --preserve-hierarchy --pack-pbr --json \
    > artifacts/asakusa01/$s-export.json
  echo "$s $(jq -c '[.ok, .data.triangles]' artifacts/asakusa01/$s-export.json)"
done
uv run python -m modeling.asakusa01.layout
uv run python -m modeling.asakusa01.pipeline world
resoloop validate content/asakusa01/asakusa01.json --json | jq -c '{ok, issues: .data.issues}'
jq -c '[.assets[] | .kind] | group_by(.) | map({(.[0]): length}) | add' content/asakusa01/asakusa01.json
jq -c '[.. | objects | select(.type? and (.type|test("Material|Texture|Light|Atlas|Panner|Driver")))] | group_by(.type) | map({(.[0].type): length}) | add' content/asakusa01/asakusa01.json
echo "total $(( $(date +%s) - t0 ))s"
