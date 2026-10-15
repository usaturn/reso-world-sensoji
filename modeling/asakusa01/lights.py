"""Lights in the shaded places (Spec 6.5; stage 4a): under the two gates' lanterns, in front of the Hondo and in
the open shop nearest the middle of every Nakamise row (never behind a roll shutter). Each light is a child of its
owner's slot (Spec 6.2); at most ``MAX_LIGHTS`` in all, none casting shadows (daylight scene).
"""
from __future__ import annotations

from typing import Any

from modeling.asakusa01.layout import centre_x
from modeling.asakusa01.nakamise import GROUND, RECESS, shop_row

MAX_LIGHTS = 12
WARM = [1.0, 0.72, 0.42, 1.0]
LANTERN = [1.0, 0.55, 0.32, 1.0]


def _light(lid: str, owner: str, position: list[float], color: list[float], intensity: float,
           reach: float) -> dict[str, Any]:
    return {"id": lid, "owner": owner, "position": [round(c, 3) for c in position], "type": "Point",
            "color": color, "intensity": intensity, "range": reach, "shadow": "None"}


def lights(layout: dict[str, Any]) -> list[dict[str, Any]]:
    masses = {m["id"]: m for m in layout["masses"]}
    out = []
    for mid, owner in (("gate-kaminarimon", "kaminarimon"), ("gate-hozomon", "hozomon")):
        m = masses[mid]
        zc = (m["min"][2] + m["max"][2]) / 2
        out.append(_light(f"light-{owner}", owner, [centre_x(m), m["min"][1] + 2.6, zc], LANTERN, 2.5, 9.0))
    hall = masses["hondo-porch"]
    out.append(_light("light-hondo", "hondo-hall", [centre_x(hall), hall["max"][1] + 3.0, hall["min"][2] - 1.0],
                      WARM, 2.0, 8.0))
    for m in sorted((m for m in layout["masses"] if m["kind"] == "shop-row"), key=lambda m: m["id"]):
        s = 1.0 if m["min"][0] > 0 else -1.0
        street = m["min"][0] if s > 0 else m["max"][0]
        name = m["id"].replace("shops-", "nakamise-")
        bays: list[tuple[float, float, bool]] = []
        shop_row(m, bays)                                   # deterministic: the shops of the built row
        middle = (m["min"][2] + m["max"][2]) / 2
        z = min(((za + zb) / 2 for za, zb, closed in bays if not closed), key=lambda c: (abs(c - middle), c))
        out.append(_light(f"light-{name}", name, [street + s * RECESS * 0.6, m["min"][1] + GROUND - 0.6, z],
                          WARM, 1.4, 5.0))
    return out
