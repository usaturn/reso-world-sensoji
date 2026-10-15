"""Build target ``range-test``: four bright markers for the view-distance check (Spec 7.3).

Each marker spans about 10 degrees of height and 1 degree of width when seen from the origin, so the
farthest one that is still drawn tells how far the viewer's camera renders.
"""
from __future__ import annotations

from typing import Any

from modeling.asakusa01 import geometry as g
from modeling.asakusa01.layout import ring_height
from modeling.asakusa01.sectors import register


@register("range-test")
def range_assemblies(data: dict[str, Any]) -> list[g.Assembly]:
    out = []
    for m in data["range_markers"]:
        x, _, z = m["position"]
        y0 = ring_height(m["distance"]) - 0.5
        part = g.box(m["id"], (x, y0 + m["height"] / 2, z), (m["width"], m["height"], m["width"]), "marker")
        out.append(g.Assembly("marker", m["id"], "range-test", (0.0, 0.0, 0.0), [part], {}))
    return out
