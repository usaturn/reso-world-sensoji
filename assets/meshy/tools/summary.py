"""Markdown table of the finished Meshy assets: triangles against the target, size, textures, export and validate.

Run (project directory): uv run --no-project python assets/meshy/tools/summary.py [/workspaces/reso-world/worlds/asakusa01-meshy]

Export and validate results come from the workspace logs that process.sh writes (logs/export-<name>.json,
logs/validate-<name>.json). Exit status 1 when an asset is missing, over its target, or failed export/validate.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ASSETS = Path("assets/meshy")


def main() -> int:
    ws = Path(sys.argv[1] if len(sys.argv) > 1 else "/workspaces/reso-world/worlds/asakusa01-meshy")
    rows = [line.split("\t") for line in (ASSETS / "tools" / "assets.tsv").read_text(encoding="utf-8").splitlines()
            if line and not line.startswith("#")]
    print("| 名前 | 区分 | 三角形（元 → 削減後 / 目安） | 寸法 X×Y×Z (m) | テクスチャ | export | validate | 大きさ |")
    print("|---|---|---|---|---|---|---|---|")
    bad, total = [], 0
    for name, category, *_ in rows:
        meta_path = ASSETS / name / "meta.json"
        if not meta_path.exists():
            bad.append(f"{name}: missing")
            print(f"| {name} | {category} | なし | | | | | |")
            continue
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        export = json.loads((ws / "logs" / f"export-{name}.json").read_text(encoding="utf-8"))
        validate = json.loads((ws / "logs" / f"validate-{name}.json").read_text(encoding="utf-8"))
        ok_export = export.get("ok") and export["data"]["triangles"] == meta["triangles"] and not export["data"]["warnings"]
        ok_validate = validate.get("ok") and not validate["data"]["issues"]
        if meta["triangles"] > meta["triangle_target"] or not ok_export or not ok_validate:
            bad.append(name)
        total += meta["triangles"]
        size = sum(f.stat().st_size for f in (ASSETS / name).rglob("*") if f.is_file()) / 2**20
        dims = "×".join(f"{v:.2f}" for v in meta["dimensions_m"])
        px = meta["textures"]["albedo"]["size"][0]
        roles = ",".join(sorted(meta["textures"]))
        print(f"| {name} | {category} | {meta['triangles_source']:,} → {meta['triangles']:,} / {meta['triangle_target']:,} "
              f"| {dims} | {px}px（{roles}） | {'成功' if ok_export else '失敗'} | {'成功' if ok_validate else '失敗'} | {size:.1f} MB |")
    print(f"\n{len(rows)} 種、三角形の合計 {total:,}" + (f"。問題: {', '.join(bad)}" if bad else "。すべて目安以下で export・validate とも成功"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
