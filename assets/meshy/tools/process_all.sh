#!/bin/bash
# Run process.sh for the given names (or every row of assets.tsv whose refine is downloaded and not yet finished).
# Usage (project directory): bash assets/meshy/tools/process_all.sh [name ...]
set -uo pipefail
WS=${MESHY_WS:-/workspaces/reso-world/worlds/asakusa01-meshy}
grep -v '^#' assets/meshy/tools/assets.tsv | while IFS=$'\t' read -r name category height target size yaw preview refine voxel; do
  if [ $# -gt 0 ] && ! printf '%s\n' "$@" | grep -qx "$name"; then continue; fi
  [ -e "assets/meshy/$name/$name.blend" ] && { echo "$name already finished"; continue; }
  state=$(jq -r .downloads.state "$WS/content/generated/meshy/$refine/operation.json" 2>/dev/null)
  [ "$state" = completed ] || { echo "$name refine not downloaded ($state)"; continue; }
  PREVIEW_OP=$preview REFINE_OP=$refine VOXEL=${voxel:-0} bash assets/meshy/tools/process.sh "$name" "$category" "$height" "$target" "$size" "$yaw" < /dev/null \
    2>&1 | grep -E 'export=|failed|Rejected|rror' || echo "$name: process.sh printed no result"
done
