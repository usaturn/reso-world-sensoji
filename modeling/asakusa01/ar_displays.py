"""Append-only DisplayID/mode registry for the AR advert devices.

Run: uv run python -m modeling.asakusa01.ar_displays
Rows already recorded are never renumbered or rewritten; a new stable key is appended with the next
number and ``default_mode(number)`` (written once, so a user's later edit of the mode survives).
"""
from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path

from .ar_schedule import default_mode

REGISTRY_PATH = Path(__file__).with_name("ar_displays.json")
SCHEMA_VERSION = 1


def update_registry(previous: dict | None, keys: Sequence[str]) -> dict:
    if len(set(keys)) != len(keys):
        raise ValueError("duplicate stable key")
    rows = [dict(row) for row in (previous or {}).get("displays", [])]
    known = {row["device"] for row in rows}
    for key in keys:
        if key not in known:
            rows.append({"device": key, "displayID": len(rows), "mode": default_mode(len(rows))})
            known.add(key)
    return {"schemaVersion": SCHEMA_VERSION, "displays": rows}


def load_registry(path: Path = REGISTRY_PATH) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    from .ar_screens import screens

    previous = load_registry() if REGISTRY_PATH.exists() else None
    table = update_registry(previous, [s.key for s in screens()])
    REGISTRY_PATH.write_text(json.dumps(table, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(table['displays'])} displays -> {REGISTRY_PATH}")


if __name__ == "__main__":
    main()
