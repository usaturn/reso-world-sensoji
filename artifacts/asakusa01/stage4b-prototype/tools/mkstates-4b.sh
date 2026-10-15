#!/bin/bash
# Stage-4b chain: base -> s1 (text machinery) -> s2 (placements) -> work (unlit conversion); diffs per task.
set -eu
cd "$(dirname "$0")"
rm -rf -- s1 s2 diffs && mkdir diffs && cp -r base s1
rm -rf -- s1/.venv
for f in modeling/asakusa01/{materials,blender_io,signs}.py pyproject.toml uv.lock tests/test_signs.py; do cp work/$f s1/$f; done
uv run --no-project python - <<'PY'
from pathlib import Path
s = Path("work/modeling/asakusa01/signage.py").read_text()
i = s.index("# --------------------------------------------------------------------------- Nakamise shop rows")
Path("s1/modeling/asakusa01/signage.py").write_text(s[:i].rstrip() + "\n")
t = Path("work/tests/test_signage.py").read_text()
for name in ("test_blades_and_billboards_miss_their_buildings_fittings", "test_holograms_float_clear_of_everything"):
    i = t.index(f"def {name}")
    j = t.find("\ndef ", i + 1)
    t = t[:i] + (t[j + 1:] if j != -1 else "")
t = t.replace("from modeling.asakusa01.layout import build_layout\nfrom modeling.asakusa01.sectors import SECTORS, sector_assemblies\n", "")
Path("s1/tests/test_signage.py").write_text(t.rstrip() + "\n")
PY
cp -r s1 s2
for f in modeling/asakusa01/{signage,nakamise,gate,hondo,hozomon}.py tests/test_signage.py tests/test_nakamise.py; do cp work/$f s2/$f; done
mk() { diff -u --label "a/$3" --label "b/$3" "$1/$3" "$2/$3" > "diffs/$4.diff" || true; }
mk base s1 modeling/asakusa01/materials.py a-materials
mk base s1 modeling/asakusa01/blender_io.py a-blender-io
mk base s1 pyproject.toml a-pyproject
mk s1 s2 modeling/asakusa01/signage.py b-signage
for f in nakamise gate hondo hozomon; do mk s1 s2 modeling/asakusa01/$f.py b-$f; done
mk s1 s2 tests/test_signage.py b-test-signage
mk s1 s2 tests/test_nakamise.py b-test-nakamise
mk s2 work modeling/asakusa01/pipeline.py c-pipeline
mk s2 work tests/test_pipeline.py c-test-pipeline
for d in s1 s2 work; do (cd $d && uv sync -q 2>/dev/null; echo "$d $(uv run pytest -q 2>&1 | tail -1)"); done
