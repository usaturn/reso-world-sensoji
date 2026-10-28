"""Fail-closed comparison of a frozen runtime sample, not runtime certification."""
from __future__ import annotations

import math
from typing import Any

from .ar_runtime import ATLAS_PROVIDER
from .ar_schedule import MODES, state_at

TOLERANCE = 1e-6
LAYER_KEYS = {"atlasIndex", "frame", "tint", "visible", "reference", "sample", "timeSeconds"}
LINE_KEYS = {"offset", "visible", "sample", "timeSeconds"}
DISPLAY_KEYS = {"displayID", "layers"}


def verify_runtime_sample(observation: dict[str, Any], *, time_seconds: float,
                          registry: dict[str, Any],
                          holo_tint: tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0)) -> dict[str, Any]:
    """Compare normalized *actual* observations against the schedule.

    Schema v2: schemaVersion=2; provenance={kind:'runtime_observation',
    session:nonempty str, sample:nonempty str}; clock={useTestClock:true,
    testSeconds,frozen:true,sample}; playbackEnabled:bool (must be true: there is no
    per-device gate, ar_runtime gates every Visible with PlaybackEnabled); displays
    maps every registry device (ar_displays.json rows: device, displayID a
    nonnegative int, mode) to exactly {displayID:int (the device's observed DisplayID
    field), layers:{a:...,b:...}} plus line only for a neon-wipe device. Each layer has
    exactly atlasIndex:int (observed mux), frame:int (observed animator),
    tint:[r,g,b,a] (actual material TintColor), visible:bool (all faces must
    agree), reference:stable selected texture-provider selector (actual material
    reference, NOT inferred from mux; ``$component:ar-ads-texture-<atlas>``),
    sample, timeSeconds, plus maskOffset:[x,y] (actual material MaskOffset) only on
    a neon-wipe device and alphaCutoff:number (actual material AlphaCutoff) only on
    a dissolve device. line is exactly
    {offset:[x,y] (actual line material TextureOffset), visible:bool (all line
    faces must agree), sample, timeSeconds}. The registry mode is the expected
    effect. holo_tint is the material's HoloTint multiplier: the expected TintColor
    is the schedule colour times holo_tint per component (a hidden layer stays at
    alpha 0). Tint components, alpha cutoff and mask/line x match within 1e-6, y is exactly 0,
    visibility exactly. An upstream collector must resolve actual reference IDs
    through current apply state and attest one frozen snapshot; this comparator
    cannot authenticate provenance supplied by a caller.

    Missing/extra/unknown/corrupted/mixed-time values fail closed. Registry is
    the complete intended population (every row; a row whose device is no longer
    built fails closed), not the observed subset. Pass certifies
    this sample comparison only, NEVER full runtimeVerified=true.
    """
    problems: list[str] = []

    def require(ok: bool, path: str):
        if not ok:
            problems.append(path)

    def number(value):
        return type(value) in (int, float) and math.isfinite(value)

    def offset(value, expected: float) -> bool:
        return (isinstance(value, list) and len(value) == 2 and all(number(v) for v in value)
                and abs(value[0] - expected) <= TOLERANCE and value[1] == 0)

    try:
        require(number(time_seconds) and time_seconds >= 0, "time_seconds")
        require(isinstance(holo_tint, (tuple, list)) and len(holo_tint) == 4 and all(number(v) for v in holo_tint),
                "holo_tint")
        require(type(observation.get("schemaVersion")) is int and observation["schemaVersion"] == 2, "schemaVersion")
        provenance = observation.get("provenance", {})
        sample = provenance.get("sample")
        require(provenance.get("kind") == "runtime_observation", "provenance.kind")
        require(isinstance(provenance.get("session"), str) and bool(provenance["session"]), "provenance.session")
        require(isinstance(sample, str) and bool(sample), "provenance.sample")
        clock = observation.get("clock", {})
        require(clock.get("useTestClock") is True and clock.get("frozen") is True, "clock.frozen")
        require(number(clock.get("testSeconds")) and clock["testSeconds"] == time_seconds, "clock.testSeconds")
        require(clock.get("sample") == sample, "clock.sample")
        playback_enabled = observation.get("playbackEnabled")
        require(type(playback_enabled) is bool, "playbackEnabled")
        displays = observation.get("displays", {})
        expected = list(registry["displays"])
        keys = [d["device"] for d in expected]
        ids = [d["displayID"] for d in expected]
        require(bool(keys) and len(set(keys)) == len(keys) and len(set(ids)) == len(ids), "registry.identities")
        require(set(displays) == set(keys), "displays.population")
        for item in expected:
            key = item["device"]
            actual = displays.get(key, {})
            mode = item.get("mode")
            if mode not in MODES:
                problems.append(f"{key}.mode")
                continue
            neon, dissolve = mode == "neon-wipe", mode == "dissolve"
            require(set(actual) == DISPLAY_KEYS | ({"line"} if neon else set()), f"{key}.keys")
            # A closed playback gate cannot be certified simply because both renderers happen to be dark.
            require(playback_enabled is True, f"{key}.gate")
            display_id = item["displayID"]
            if type(display_id) is not int or display_id < 0:
                problems.append(f"{key}.registryID")
                continue
            require(type(actual.get("displayID")) is int and actual["displayID"] == display_id, f"{key}.displayID")
            expected_state = state_at(display_id, time_seconds, mode)
            layers = actual.get("layers", {})
            require(set(layers) == {"a", "b"}, f"{key}.layers")
            for name, state in zip(("a", "b"), expected_state.layers):
                layer = layers.get(name, {})
                path = f"{key}.{name}"
                require(set(layer) == LAYER_KEYS | ({"maskOffset"} if neon else set())
                        | ({"alphaCutoff"} if dissolve else set()), f"{path}.keys")
                require(layer.get("sample") == sample, f"{path}.sample")
                require(number(layer.get("timeSeconds")) and layer["timeSeconds"] == time_seconds, f"{path}.timeSeconds")
                require(type(layer.get("atlasIndex")) is int and layer["atlasIndex"] == state.atlas_index, f"{path}.atlasIndex")
                require(type(layer.get("frame")) is int and layer["frame"] == state.atlas_frame, f"{path}.frame")
                require(layer.get("reference") == f"$component:{ATLAS_PROVIDER.format(state.atlas_index)}",
                        f"{path}.reference")
                tint = layer.get("tint")
                # A residual alpha at an expected zero still emits light under additive blending.
                require(isinstance(tint, list) and len(tint) == 4 and all(number(v) for v in tint)
                        and all(abs(v - w * h) <= TOLERANCE for v, w, h in zip(tint, state.tint, holo_tint))
                        and (tint[3] > 0) == (state.alpha > 0), f"{path}.tint")
                require(type(layer.get("visible")) is bool and layer["visible"] == state.visible, f"{path}.visible")
                if neon:
                    require(offset(layer.get("maskOffset"), state.mask_offset), f"{path}.maskOffset")
                if dissolve:
                    cutoff = layer.get("alphaCutoff")
                    require(number(cutoff) and abs(cutoff - state.alpha_cutoff) <= TOLERANCE, f"{path}.alphaCutoff")
            if neon:
                line = actual.get("line", {})
                require(isinstance(line, dict) and set(line) == LINE_KEYS, f"{key}.line.keys")
                require(line.get("sample") == sample, f"{key}.line.sample")
                require(number(line.get("timeSeconds")) and line["timeSeconds"] == time_seconds, f"{key}.line.timeSeconds")
                require(offset(line.get("offset"), expected_state.line.offset), f"{key}.line.offset")
                require(type(line.get("visible")) is bool and line["visible"] == expected_state.line.visible,
                        f"{key}.line.visible")
    except (KeyError, TypeError, ValueError, AttributeError, OverflowError) as exc:
        problems.append(f"unknown_or_corrupt:{type(exc).__name__}")
    return {"status": "failure" if problems else "pass", "problems": problems,
            "runtimeVerified": False, "sampleOnly": True}
