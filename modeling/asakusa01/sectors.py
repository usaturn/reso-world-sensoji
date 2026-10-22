"""Sector registry: sector name -> pure Assembly generator (no bpy).

``SECTORS`` are merged into the owned world root; ``range-test`` is built the same way but
goes into its own ``ResoLoop_Test_*`` manifest (Spec 7.3) and is deleted after the check.
"""
from __future__ import annotations

import importlib
from collections.abc import Callable
from typing import Any

from modeling.asakusa01.geometry import Assembly, merge_assembly

# ``blockout`` left the world in stage 3 (every mass is built by its own sector); it stays a build target so
# the placeholder rules keep their tests.
SECTORS: tuple[str, ...] = ("riverside", "backdrop", "gate", "hozomon", "hondo", "precinct", "nakamise", "overhead",
                            "fair", "plaza", "traffic", "props", "roadway", "bridge", "forest", "southbank", "dojo",
                            "hanayashiki")
BUILD_TARGETS: tuple[str, ...] = (*SECTORS, "blockout", "range-test")
REGISTRY: dict[str, Callable[[dict[str, Any]], list[Assembly]]] = {}
_MODULES = ("riverside", "blockout", "backdrop", "range_test", "gate", "hozomon", "hondo", "precinct", "nakamise", "overhead",
            "stalls", "plaza", "traffic", "props", "roadway", "bridge", "forest", "southbank", "dojo", "hanayashiki")


def register(name: str):
    if name not in BUILD_TARGETS:
        raise ValueError(name)

    def deco(fn):
        REGISTRY[name] = fn
        return fn
    return deco


def sector_assemblies(data: dict[str, Any], sector: str) -> list[Assembly]:
    if sector not in BUILD_TARGETS:
        raise KeyError(sector)
    for module in _MODULES:
        importlib.import_module(f"modeling.asakusa01.{module}")
    return REGISTRY[sector](data)


def resource_report(assemblies: list[Assembly], sector: str) -> dict[str, Any]:
    tris = verts = 0
    mats: set[str] = set()
    per_object: dict[str, int] = {}
    for a in assemblies:
        if "meshy" in a.meta:           # a Meshy model (stage 5): its parts are only a box standing in for it
            n = a.meta["meshy"]["triangles"]
            mats.add(f"meshy_{a.meta['meshy']['asset']}")
        else:
            m = merge_assembly(a)
            n = sum(len(f) - 2 for f in m.faces)
            verts += len(m.vertices)
            mats.update(m.materials)
        per_object[a.name] = n
        tris += n
    return {"sector": sector, "objects": len(assemblies), "triangles": tris, "vertices": verts,
            "materials": sorted(mats), "triangles_per_object": per_object}
