"""Sector ``blockout``: grey/vermilion placeholder masses for the walkable site.

Stages 2 and 3 replace these with the real gates, Nakamise rows and buildings on the same footprints:
a mass whose ``sector`` is built (listed in ``sectors.SECTORS``) is left out here, so its placeholder
becomes a ``--prune`` candidate once the real sector is applied. One assembly (= one mesh) per layout
``group`` (a mass without a group is its own group); ``meta["masses"]`` lists the masses it stands for.
"""
from __future__ import annotations

from typing import Any

from modeling.asakusa01 import geometry as g
from modeling.asakusa01 import sectors, shapes
from modeling.asakusa01.layout import centre_x
from modeling.asakusa01.sectors import register

ROOF = "blockout_roof"


def _box(name: str, lo: list[float], hi: list[float], material: str) -> g.MeshData:
    return g.box(name, [(lo[i] + hi[i]) / 2 for i in range(3)], [hi[i] - lo[i] for i in range(3)], material)


def gate_parts(m: dict[str, Any]) -> list[g.MeshData]:
    lo, hi, mat = m["min"], m["max"], m.get("material", "blockout")
    cx, hw, oh = centre_x(m), m["opening"]["half_width"], m["opening"]["height"]
    roof_y = hi[1] - 3.0
    body = [
        _box(f"{m['id']}-w", lo, [cx - hw, roof_y, hi[2]], mat),
        _box(f"{m['id']}-e", [cx + hw, lo[1], lo[2]], [hi[0], roof_y, hi[2]], mat),
        _box(f"{m['id']}-lintel", [cx - hw, lo[1] + oh, lo[2]], [cx + hw, roof_y, hi[2]], mat),
    ]
    roof = g.prism(f"{m['id']}-roof", [(lo[0] + hi[0]) / 2, roof_y + 1.5, (lo[2] + hi[2]) / 2],
                   [hi[2] - lo[2] + 2.0, 3.0, hi[0] - lo[0] + 2.0], ROOF)
    return body + [_ridge_x(roof, (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2)]


def _ridge_x(prism: g.MeshData, cx: float, cz: float) -> g.MeshData:
    """Turn a Z-ridged prism (geometry.prism) into an X-ridged one about its own centre."""
    local = g.MeshData(prism.name, tuple((v[0] - cx, v[1], v[2] - cz) for v in prism.vertices), prism.faces,
                       prism.material)
    return g.transformed(local, 1.5707963267948966, (cx, 0.0, cz))


def row_parts(m: dict[str, Any]) -> list[g.MeshData]:
    lo, hi = m["min"], m["max"]
    eave = hi[1] - 2.0
    body = _box(m["id"], lo, [hi[0], eave, hi[2]], m.get("material", "blockout"))
    roof = g.prism(f"{m['id']}-roof", [(lo[0] + hi[0]) / 2, eave + 1.0, (lo[2] + hi[2]) / 2],
                   [hi[0] - lo[0] + 1.0, 2.0, hi[2] - lo[2]], ROOF)
    return [body, roof]


def pagoda_parts(m: dict[str, Any]) -> list[g.MeshData]:
    lo, hi = m["min"], m["max"]
    cx, cz = (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2
    base_w = hi[0] - lo[0]
    parts = []
    for i in range(5):
        w = base_w - i * 0.6
        y = lo[1] + i * 6.0
        parts.append(g.box(f"pagoda-tier-{i}", (cx, y + 2.5, cz), (w, 5.0, w), "blockout_vermilion"))
        parts.append(g.box(f"pagoda-roof-{i}", (cx, y + 5.5, cz), (w + 3.0, 1.0, w + 3.0), ROOF))
    parts.append(g.cylinder("pagoda-spire", (cx, lo[1] + 30.0 + 11.5, cz), 0.4, 23.0, 8, "rail"))
    return parts


def hondo_parts(group: list[dict[str, Any]]) -> list[g.MeshData]:
    parts = []
    for m in group:
        lo, hi = m["min"], m["max"]
        if m["kind"] == "hondo":
            eave = hi[1] - 12.0
            parts.append(_box("hondo-body", lo, [hi[0], eave, hi[2]], "blockout_vermilion"))
            roof = g.prism("hondo-roof", [(lo[0] + hi[0]) / 2, eave + 6.0, (lo[2] + hi[2]) / 2],
                           [hi[2] - lo[2] + 4.0, 12.0, hi[0] - lo[0] + 4.0], ROOF)
            parts.append(_ridge_x(roof, (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2))
        elif m["kind"] == "flight":
            parts += shapes.flight("hondo-steps", m["treads"], "blockout")
        else:
            parts.append(_box(m["id"], lo, hi, "blockout"))
    return parts


@register("blockout")
def blockout_assemblies(data: dict[str, Any]) -> list[g.Assembly]:
    groups: dict[str, list[dict[str, Any]]] = {}
    for m in data["masses"]:
        if m["sector"] not in sectors.SECTORS:
            groups.setdefault(m.get("group", m["id"]), []).append(m)
    out = []
    for name, group in groups.items():
        m = group[0]
        if name == "hondo":
            parts = hondo_parts(group)
        elif m["kind"] == "gate":
            parts = gate_parts(m)
        elif m["kind"] == "shop-row":
            parts = row_parts(m)
        elif m["kind"] == "pagoda":
            parts = pagoda_parts(m)
        else:
            parts = [_box(m["id"], m["min"], m["max"], m.get("material", "blockout"))]
        occludes = [x["id"] for x in group if x.get("occluder")]
        out.append(g.Assembly(m["kind"], name, "blockout", (0.0, 0.0, 0.0), parts,
                              {"occludes": occludes, "masses": [x["id"] for x in group]}))
    return out
