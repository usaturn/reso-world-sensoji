#!/bin/bash
# Stage 4a Task 4 (plan commands), run in the project directory.
set -u
cd /workspaces/reso-world/worlds/asakusa01
date +%H:%M:%S
test -e artifacts/asakusa01/stage3-manifest.json || cp content/asakusa01/asakusa01.json artifacts/asakusa01/stage3-manifest.json
uv run python -m modeling.asakusa01.surfaces > /dev/null && ls artifacts/asakusa01/textures | wc -l
for s in riverside gate hozomon hondo precinct nakamise overhead; do
  resoloop blender run modeling/asakusa01/build.py --arg=--sector --arg=$s --arg=--output --arg=artifacts/asakusa01/$s.blend \
    --json > artifacts/asakusa01/$s-run.json
  echo "$s $(jq -c .ok artifacts/asakusa01/$s-run.json) $(jq -c '[.objects,.triangles,.triangles_blender,.coloured,.ao.baked]' artifacts/asakusa01/$s-report.json)"
  jq -e '.coloured == .ao.baked' artifacts/asakusa01/$s-report.json >/dev/null || { echo "AO failed in $s: $(jq -c .ao artifacts/asakusa01/$s-report.json)"; exit 2; }
done
date +%H:%M:%S
for s in riverside gate hozomon hondo precinct nakamise overhead; do test -d "content/asakusa01/${s:?}-v1" && rm -rf -- "content/asakusa01/${s:?}-v1"; done
for s in riverside gate hozomon hondo precinct nakamise overhead; do
  t=$(uv run --no-project python -c "print(''.join(p.capitalize() for p in '$s'.split('-')))")
  resoloop blender export artifacts/asakusa01/$s.blend --output content/asakusa01/$s-v1 --parent Root \
    --name "$t" --collection "Asakusa01${t}Export" --preserve-hierarchy --pack-pbr --json \
    > artifacts/asakusa01/$s-export.json
  echo "$s $(jq -c '[.ok, .data.triangles]' artifacts/asakusa01/$s-export.json) $(jq -c '[.data.warnings[]? | .[0:40]] | map(select(test("vertex colors") | not)) | unique' artifacts/asakusa01/$s-export.json)"
done
date +%H:%M:%S
uv run python -m modeling.asakusa01.layout
uv run python -m modeling.asakusa01.pipeline world
resoloop validate content/asakusa01/asakusa01.json --json | jq -c '{ok, issues: .data.issues}'
jq -c '[.assets[] | .kind] | group_by(.) | map({(.[0]): length}) | add' content/asakusa01/asakusa01.json
jq -c '[.. | objects | select(.type? and (.type|test("PBS|Texture|Light")))] | group_by(.type) | map({(.[0].type): length}) | add' content/asakusa01/asakusa01.json
jq -c '.children[] | select(.slot.key=="sector-gate") | .children[] | select(.slot.name=="kaminarimon") | [.children[] | .slot.name]' content/asakusa01/asakusa01.json
for v in v1 v3 v5 alley; do
  resoloop blender run modeling/asakusa01/preview.py --arg=$v --arg=artifacts/asakusa01/preview/stage4a-$v.png --json | jq -r .ok
done
date +%H:%M:%S
