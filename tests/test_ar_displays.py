"""S: renumbering or overwriting a recorded DisplayID/mode does not raise but changes live adverts."""
from __future__ import annotations

import pytest

from modeling.asakusa01.ar_displays import update_registry
from modeling.asakusa01.ar_schedule import default_mode


def test_registry_appends_without_renumbering():
    table = update_registry(None, ["a", "b", "c"])
    table["displays"][1]["mode"] = "neon-wipe"  # user edit
    before = [dict(row) for row in table["displays"]]
    updated = update_registry(table, ["c", "d", "a", "b"])
    assert updated["displays"][:3] == before
    assert updated["displays"][3] == {"device": "d", "displayID": 3, "mode": default_mode(3)}
    assert len(updated["displays"]) == 4
    with pytest.raises(ValueError):
        update_registry(None, ["a", "a"])
