#!/bin/bash
# Finish one Meshy refine into assets/meshy/<name>/ and prove it exports: finish.py, lossless PNG optimisation,
# contact sheet, `resoloop blender export` and `resoloop validate` (export output stays in the Meshy workspace).
#
# Usage (from the project directory): bash assets/meshy/tools/process.sh <name> <category> <height m> <triangles> <texture px> <yaw deg>
# The operations are read from $MESHY_WS/content/generated/meshy/<name>-preview|<name>-refine (optionally the
# preview/refine operation names can be overridden with PREVIEW_OP / REFINE_OP). VOXEL (fraction of the height,
# default 0) adds Blender's voxel remesh before the decimation, for meshes whose holes stop the collapse.
set -euo pipefail
name=${1:?name} category=${2:?category} height=${3:?height} target=${4:?triangles} size=${5:?texture size} yaw=${6:?yaw}
WS=${MESHY_WS:-/workspaces/reso-world/worlds/asakusa01-meshy}
[[ $name =~ ^[a-z0-9-]+$ ]] || { echo "invalid name: $name" >&2; exit 2; }
preview_op=${PREVIEW_OP:-$name-preview} refine_op=${REFINE_OP:-$name-refine} voxel=${VOXEL:-0}
ops="$WS/content/generated/meshy"
out="assets/meshy/$name"
check="$WS/check/$name"
title=$(echo "$name" | awk -F- '{for (i = 1; i <= NF; i++) printf "%s", toupper(substr($i, 1, 1)) substr($i, 2)}')
test ! -e "$out/$name.blend" || { echo "$out/$name.blend exists; use a new name" >&2; exit 2; }
glb=$(jq -er '.downloads.files[] | select(.key == "model.glb") | .path' "$ops/$refine_op/operation.json")
extra=$(mktemp)
trap 'rm -f -- "${extra:?}"' EXIT
jq -n --arg category "$category" --arg preview_op "$preview_op" --arg refine_op "$refine_op" --slurpfile p "$ops/$preview_op/operation.json" --slurpfile r "$ops/$refine_op/operation.json" '{
  category: $category,
  meshy: {
    model: $p[0].request.payload.ai_model,
    prompt: $p[0].request.payload.prompt,
    preview: {operation: $preview_op, task_id: $p[0].task.task_id, credits: 20},
    refine: {operation: $refine_op, task_id: $r[0].task.task_id, credits: 10,
             texture_resolution: $r[0].request.payload.texture_resolution, pbr: $r[0].request.payload.enable_pbr}
  }}' > "$extra"
resoloop blender run assets/meshy/tools/finish.py --arg=--input --arg="$glb" --arg=--name --arg="$name" \
  --arg=--height --arg="$height" --arg=--target --arg="$target" --arg=--texture-size --arg="$size" \
  --arg=--yaw --arg="$yaw" --arg=--voxel --arg="$voxel" --arg=--output-dir --arg="$out" --arg=--meta-extra --arg="$extra" --json \
  | jq -r '.data.standardOutput // .error.context.result.standardError' | grep -E '^finished|Rejected|Error|rror:' || true
test -e "$out/$name.blend" || { echo "finish failed for $name" >&2; exit 3; }
uv run --no-project --with pillow python - "$out/textures" <<'PYTHON'
import sys
from pathlib import Path
from PIL import Image
for p in sorted(Path(sys.argv[1]).glob("*.png")):
    im = Image.open(p)
    if p.stem.endswith(("-metallic", "-roughness")):
        im = im.convert("L")          # scalar maps are grayscale already (adapt_material); one channel is enough
    elif im.mode == "RGBA" and im.getextrema()[3] == (255, 255):
        im = im.convert("RGB")
    im.save(p, optimize=True)
PYTHON
resoloop blender run assets/meshy/tools/render_views.py --arg="$out/$name.blend" --arg="$out/preview.png" --json \
  | jq -r '.data.standardOutput // .error.message' | grep -E '^sheet|rror' || true
test ! -e "$check" || rm -rf -- "${WS:?}/check/${name:?}"
resoloop blender export "$out/$name.blend" --output "$check" --parent Root --name "Meshy$title" \
  --collection "Asakusa01Meshy${title}Export" --preserve-hierarchy --pack-pbr --json > "$WS/logs/export-$name.json"
resoloop validate "$check/model.apply.json" --json > "$WS/logs/validate-$name.json"
echo "$name export=$(jq -c '[.ok, .data.triangles, (.data.warnings | length)]' "$WS/logs/export-$name.json")" \
  "validate=$(jq -c '[.ok, (.data.issues | length)]' "$WS/logs/validate-$name.json")" \
  "triangles=$(jq .triangles "$out/meta.json")/$target size=$(du -sh "$out" | cut -f1)"
