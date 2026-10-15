"""Bundle merging copied unchanged from slum02's ``pipeline.py`` (key uniquification and reference rewrites).

Stable slot and component keys share one namespace in an apply document. Bundles repeat keys such as
``providers`` and material keys, so a taken key becomes ``<sector>-<key>`` and the ``$component:`` /
``$asset:`` references in that sector follow; identical components are reused, and provider slots
left empty by reuse are pruned.
"""
from __future__ import annotations

from typing import Any


def _claim_key(key: str, sector: str, used: set[str]) -> str:
    """Return a globally unique stable key for ``key``, prefixing on conflict."""
    candidate = key
    while candidate in used:
        candidate = f"{sector}-{candidate}"
    used.add(candidate)
    return candidate


def _rewrite_references(value: Any, asset_renames: dict[str, str], component_renames: dict[str, str]) -> Any:
    """Rewrite ``$asset:``/``$component:``/``$member:`` strings in a JSON value."""
    if isinstance(value, str):
        if value.startswith("$asset:"):
            key = value[len("$asset:"):]
            renamed = asset_renames.get(key)
            return f"$asset:{renamed}" if renamed else value
        for prefix in ("$component:", "$member:"):
            if value.startswith(prefix):
                key = value[len(prefix):].split(".", 1)[0]
                renamed = component_renames.get(key)
                return value.replace(key, renamed, 1) if renamed else value
        return value
    if isinstance(value, list):
        return [_rewrite_references(item, asset_renames, component_renames) for item in value]
    if isinstance(value, dict):
        return {k: _rewrite_references(v, asset_renames, component_renames) for k, v in value.items()}
    return value


def _merge_bundle_slots(
    bundle_children: list[dict[str, Any]],
    sector: str,
    used: set[str],
    components_by_key: dict[str, tuple[str, dict[str, Any]]],
    asset_renames: dict[str, str],
) -> list[dict[str, Any]]:
    """Merge one bundle's child slots into uniquely keyed slots of the sector.

    Pass 1 walks the subtree in source order and fixes every key: slot keys are
    renamed on any conflict; component keys are reused when the existing
    component is identical (type + asset-rewritten fields) and renamed
    otherwise. Slot keys and component keys share one stable-key namespace,
    which the validator enforces, so every claim goes through ``used``. Pass 2
    emits the subtree with the final keys, mutes reused component declarations
    and prunes providers that became empty.
    """
    slot_renames: dict[str, str] = {}
    component_renames: dict[str, str] = {}

    def decide(slots: list[dict[str, Any]]) -> None:
        for node in slots:
            slot = node.get("slot", {})
            orig = str(slot.get("key", ""))
            if not orig:
                raise ValueError(f"{sector} bundle contains a slot without a key")
            slot_renames[orig] = _claim_key(orig, sector, used)
            for component in node.get("components", []):
                orig_component = str(component.get("key", ""))
                if not orig_component:
                    raise ValueError(f"{sector} slot {orig!r} contains a component without a key")
                resolved = dict(component)
                # Identity is compared after rewriting the references whose
                # renames are already decided: a renderer whose Mesh points at a
                # renamed key must never look identical to an earlier sector's
                # renderer, or its declaration would be muted and the mesh stay
                # invisible.
                resolved["fields"] = _rewrite_references(resolved.get("fields", {}), asset_renames, component_renames)
                identity = (resolved.get("type"), resolved.get("fields"))
                if components_by_key.get(orig_component) == identity:
                    component_renames[orig_component] = ""  # reuse: declaration is muted
                elif orig_component in components_by_key or orig_component in used:
                    renamed = _claim_key(orig_component, sector, used)
                    component_renames[orig_component] = renamed
                    components_by_key[renamed] = identity
                else:
                    components_by_key[orig_component] = identity
                    used.add(orig_component)
            for child in node.get("children", []):
                decide([child])

    decide(bundle_children)

    def emit(nodes: list[dict[str, Any]]) -> list[dict[str, Any]]:
        result: list[dict[str, Any]] = []
        for node in nodes:
            orig = str(node.get("slot", {}).get("key", ""))
            slot = dict(node.get("slot", {}))
            slot["key"] = slot_renames[orig]
            entry: dict[str, Any] = {"slot": slot}
            components = []
            for component in node.get("components", []):
                key = str(component.get("key", ""))
                if component_renames.get(key) == "":
                    continue  # reused elsewhere: no duplicate declaration
                copy = dict(component)
                final = component_renames.get(key)
                if final:
                    copy["key"] = final
                copy["fields"] = _rewrite_references(copy.get("fields", {}), asset_renames, component_renames)
                components.append(copy)
            if components or not node.get("components"):
                entry["components"] = components
            children = emit(node.get("children", []))
            if children:
                entry["children"] = children
            # A provider slot whose contents were all reused has no components
            # left and no children, and a group whose children all went that way
            # is left empty: neither contributes anything to the world.
            if (node.get("components") or node.get("children")) and not components and not children:
                continue
            result.append(entry)
        return result

    return emit(bundle_children)


def _count_json_nodes(value: Any) -> int:
    """JSON nodes as the validator counts them: every value, root included."""
    n = 1
    if isinstance(value, dict):
        n += sum(_count_json_nodes(v) for v in value.values())
    elif isinstance(value, list):
        n += sum(_count_json_nodes(v) for v in value)
    return n
