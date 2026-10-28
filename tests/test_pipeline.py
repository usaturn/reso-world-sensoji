import hashlib
import json

import pytest

from modeling.asakusa01 import materials, pipeline
from modeling.asakusa01.layout import build_layout
from modeling.asakusa01.materials import MATERIALS
from modeling.asakusa01.sectors import SECTORS

MAT = {"AlbedoColor": [0.4, 0.4, 0.4, 1.0], "Metallic": 0.0, "Smoothness": 0.2, "EmissiveColor": [0, 0, 0, 1]}
STONE = "mat_material_Asakusa01_wa_stone_9dff097c"          # a material with a wear family (vertex colours)


def _bundle(root, sector):
    """A sector bundle as the exporter writes it: its own mesh, and the same baked stone texture as every
    other sector, used by the textured stone material."""
    d = root / f"{sector}-v1"
    d.mkdir(parents=True)
    d.joinpath("mesh_a.mesh.json").write_text(json.dumps({"sector": sector}), encoding="utf-8")
    d.joinpath("tex_stone.png").write_bytes(b"same baked stone texture")
    d.joinpath("model.apply.json").write_text(json.dumps({
        "schemaVersion": "1", "ownership": {"key": f"blender_{sector}"},
        "slot": {"key": "root", "name": sector, "parent": "Root"},
        "assets": {"mesh_a": {"kind": "mesh", "source": "mesh_a.mesh.json"},
                   "tex_stone": {"kind": "texture", "source": "tex_stone.png"}},
        "components": [],
        "children": [
            {"slot": {"key": "object_a", "name": "a"}, "components": [
                {"key": "mesh_a", "type": "FrooxEngine.StaticMesh", "fields": {"URL": "$asset:mesh_a"}},
                {"key": "renderer_a", "type": "FrooxEngine.MeshRenderer",
                 "fields": {"Mesh": "$component:mesh_a",
                            "Materials": ["$component:mat_shared", f"$component:{STONE}"]}}]},
            {"slot": {"key": "providers", "name": "Blender_Providers"}, "components": [], "children": [
                {"slot": {"key": "provider_mat_shared", "name": "mat_shared"},
                 "components": [{"key": "mat_shared", "type": "FrooxEngine.PBS_Metallic", "fields": MAT}]},
                {"slot": {"key": "provider_tex_stone", "name": "tex_stone"},
                 "components": [{"key": "tex_stone", "type": "FrooxEngine.StaticTexture2D",
                                 "fields": {"URL": "$asset:tex_stone", "IsNormalMap": False}}]},
                {"slot": {"key": f"provider_{STONE}", "name": STONE},
                 "components": [{"key": STONE, "type": "FrooxEngine.PBS_Metallic",
                                 "fields": {**MAT, "AlbedoTexture": "$component:tex_stone"}}]}]},
        ],
    }), encoding="utf-8")


def _components(node):
    yield from node.get("components", [])
    for child in node.get("children", []):
        yield from _components(child)


def _keys(node, out):
    out.append(node["slot"]["key"])
    out += [c["key"] for c in node.get("components", []) if "key" in c]
    for child in node.get("children", []):
        _keys(child, out)
    return out


@pytest.fixture(autouse=True)
def no_lights(monkeypatch):
    # The fixture bundles hold no buildings to hang the layout's lights on; attach_lights has its own tests.
    monkeypatch.setattr(pipeline, "layout_lights", lambda layout: [])
    monkeypatch.setattr(pipeline, "traffic_drivers", lambda: [])   # nor traffic slots (test_traffic.py)


@pytest.fixture
def bundles(tmp_path):
    for s in (*SECTORS, "range-test"):
        _bundle(tmp_path, s)
    return tmp_path


def test_world_manifest_merges_sectors_under_the_owned_root(bundles):
    layout = build_layout()
    doc = pipeline.build_world_manifest(bundles, layout)
    assert doc["ownership"] == {"key": "asakusa01"} and doc["slot"]["name"] == "Asakusa01_Asakusa"
    keys = _keys(doc, [])
    assert len(keys) == len(set(keys))
    sectors = [c["slot"]["key"] for c in doc["children"]]
    assert sectors == [f"sector-{s}" for s in SECTORS] + ["colliders"]
    meshes = [a["source"] for a in doc["assets"].values() if a["kind"] == "mesh"]
    assert meshes == [f"{s}-v1/mesh_a.mesh.json" for s in SECTORS]
    materials = [c for c in _components(doc) if c["type"] == "FrooxEngine.PBS_Metallic"]
    assert len(materials) == 1                                # identical materials are declared once
    colliders = doc["children"][-1]["children"]
    assert len(colliders) == len(layout["colliders"])
    assert set(doc["cameras"]) >= {"v1", "v2", "v3", "v4", "v5", "v6"}
    assert doc["limits"]["expandedNodes"] > 0


def test_range_manifest_is_a_separate_test_root(bundles):
    doc = pipeline.build_range_manifest(bundles, build_layout())
    assert doc["ownership"] == {"key": "asakusa01-range-test"}
    assert doc["slot"]["name"].startswith("ResoLoop_Test_")
    assert "range" in doc["cameras"]


def test_root_offset_moves_cameras_with_the_world(bundles, monkeypatch):
    layout = build_layout()
    plain = pipeline.build_world_manifest(bundles, layout)["cameras"]["v1"]
    monkeypatch.setattr(pipeline, "ROOT_POSITION", [10.0, 0.0, -5.0])
    monkeypatch.setattr(pipeline, "ROOT_YAW_DEG", 90.0)
    moved = pipeline.build_world_manifest(bundles, layout)
    cam = moved["cameras"]["v1"]
    assert moved["slot"]["position"] == [10.0, 0.0, -5.0]
    # Yaw +90 turns local +Z (north) to world +X: (x, z) -> (z, -x), then the offset.
    for key in ("position", "target"):
        x, y, z = plain[key]
        assert cam[key] == pytest.approx([z + 10.0, y, -x - 5.0], abs=1e-3)


def test_range_camera_ignores_the_world_offset(bundles, monkeypatch):
    # The range root and its markers stay at the origin, so the range camera must not move with the world.
    layout = build_layout()
    plain = pipeline.build_range_manifest(bundles, layout)
    monkeypatch.setattr(pipeline, "ROOT_POSITION", [10.0, 0.0, -5.0])
    monkeypatch.setattr(pipeline, "ROOT_YAW_DEG", 90.0)
    moved = pipeline.build_range_manifest(bundles, layout)
    assert moved["slot"]["position"] == [0, 0, 0]
    assert moved["cameras"]["range"]["position"] == plain["cameras"]["range"]["position"]
    assert moved["cameras"]["range"]["target"] == plain["cameras"]["range"]["target"]


def test_range_camera_looks_over_the_site(bundles):
    cam = pipeline.build_range_manifest(bundles, build_layout())["cameras"]["range"]
    assert cam["position"][1] == pipeline.RANGE_EYE_HEIGHT
    assert cam["target"][1] < cam["position"][1]           # looks down towards the markers


def test_missing_bundle_is_an_error(tmp_path):
    with pytest.raises(ValueError, match="missing bundle"):
        pipeline.build_world_manifest(tmp_path, build_layout())


def test_sectors_share_an_identical_texture_and_worn_materials_show_vertex_colours(bundles):
    # Stage 2b: each bundle carries its own copy of the baked textures; the world must import each once.
    doc = pipeline.build_world_manifest(bundles, build_layout())
    textures = {k: a["source"] for k, a in doc["assets"].items() if a["kind"] == "texture"}
    assert textures == {"tex_stone": f"{SECTORS[0]}-v1/tex_stone.png"}
    providers = [c for c in _components(doc) if c["type"] == "FrooxEngine.StaticTexture2D"]
    assert len(providers) == 1
    stone = [c for c in _components(doc) if c["key"] == f"vc_{STONE}"]   # a type change needs a new key
    assert [c["type"] for c in stone] == ["FrooxEngine.PBS_VertexColorMetallic"]
    assert stone[0]["fields"]["AlbedoTexture"] == "$component:tex_stone"
    assert stone[0]["fields"]["VertexColorTarget"] == "Albedo"
    assert [c["key"] for c in _components(doc) if c["type"] == "FrooxEngine.PBS_Metallic"] == ["mat_shared"]
    renderers = [c for c in _components(doc) if c["type"] == "FrooxEngine.MeshRenderer"]
    assert renderers and all(f"$component:vc_{STONE}" in r["fields"]["Materials"] for r in renderers)
    assert not any(f"$component:{STONE}" in r["fields"]["Materials"] for r in renderers)


def test_textures_with_the_same_name_but_other_pixels_stay_apart(bundles):
    (bundles / f"{SECTORS[1]}-v1" / "tex_stone.png").write_bytes(b"another stone texture")
    doc = pipeline.build_world_manifest(bundles, build_layout())
    textures = sorted(a["source"] for a in doc["assets"].values() if a["kind"] == "texture")
    assert textures == sorted({f"{SECTORS[0]}-v1/tex_stone.png", f"{SECTORS[1]}-v1/tex_stone.png"})
    # The second sector's stone material points at its own texture, so the merge renames it
    # (``<sector>-mat_...``); it must still be converted to show vertex colours.
    worn = [c["key"] for c in _components(doc) if "wa_stone" in c["key"]]
    assert len(worn) == 2 and all(k.startswith("vc_") for k in worn)


def test_drivers_of_a_converted_material_follow_its_new_key(bundles):
    # A component that drives a member of a worn material ($member:<key>.Field) must follow the vc_ key.
    path = bundles / f"{SECTORS[0]}-v1" / "model.apply.json"
    bundle = json.loads(path.read_text(encoding="utf-8"))
    bundle["children"][0]["components"].append(
        {"key": "panner_a", "type": "FrooxEngine.Panner2D", "fields": {"Target": f"$member:{STONE}.TextureOffset"}})
    path.write_text(json.dumps(bundle), encoding="utf-8")
    doc = pipeline.build_world_manifest(bundles, build_layout())
    panner = next(c for c in _components(doc) if c["key"] == "panner_a")
    assert panner["fields"]["Target"] == f"$member:vc_{STONE}.TextureOffset"


LIGHT = {"id": "light-a", "owner": "a", "position": [1.0, 2.0, 3.0], "type": "Point", "color": [1.0, 0.7, 0.4, 1.0],
         "intensity": 1.5, "range": 5.0, "shadow": "None"}


def test_lights_hang_under_their_owner(bundles):
    doc = pipeline.build_world_manifest(bundles, build_layout())
    pipeline.attach_lights(doc["children"], [LIGHT])
    owner = next(n for n in pipeline._walk(doc) if n["slot"].get("name") == "a")
    light = next(c for c in owner["children"] if c["slot"]["key"] == "light-a")
    assert light["slot"]["position"] == [1.0, 2.0, 3.0]          # the owner slot sits at the world origin
    assert light["components"][0]["type"] == "FrooxEngine.Light"
    assert light["components"][0]["fields"]["Range"] == 5.0


def test_a_light_without_its_owner_is_an_error(bundles):
    doc = pipeline.build_world_manifest(bundles, build_layout())
    with pytest.raises(ValueError, match="no slot named"):
        pipeline.attach_lights(doc["children"], [{**LIGHT, "owner": "missing"}])


TICKER = "mat_material_Asakusa01_ticker_0a1b2c3d"
AD = "mat_material_Asakusa01_ad_square_1_4e5f6a7b"
HOLO = "mat_material_Asakusa01_holo_text_8c9d0e1f"


def _add_signs(bundles):
    """The first bundle gets a ticker, a sprite advert and a hologram material, as the exporter writes them."""
    path = bundles / f"{SECTORS[0]}-v1" / "model.apply.json"
    bundle = json.loads(path.read_text(encoding="utf-8"))
    renderer = bundle["children"][0]["components"][1]
    renderer["fields"]["Materials"] += [f"$component:{TICKER}", f"$component:{AD}", f"$component:{HOLO}"]
    providers = bundle["children"][1]["children"]
    for key in (TICKER, AD, HOLO):
        providers.append({"slot": {"key": f"provider_{key}", "name": key},
                          "components": [{"key": key, "type": "FrooxEngine.PBS_Metallic",
                                          "fields": {**MAT, "AlbedoTexture": "$component:tex_stone"}}]})
    path.write_text(json.dumps(bundle), encoding="utf-8")


def test_sign_materials_become_unlit_and_get_their_drivers(bundles):
    # Unlit signs keep their texture under a new key; a scrolling one gets a Panner2D on its TextureOffset and a
    # sprite advert an atlas, an animator and a clock. The driven members are not declared on the material.
    # Opaque signs write depth; an additive hologram does not (it would hide what is behind its black).
    _add_signs(bundles)
    doc = pipeline.build_world_manifest(bundles, build_layout())
    comps = {c["key"]: c for c in _components(doc)}
    for key in (TICKER, AD, HOLO):
        mat = comps[f"ul_{key}"]
        assert mat["type"] == "FrooxEngine.UnlitMaterial" and mat["fields"]["Texture"] == "$component:tex_stone"
        assert "TextureOffset" not in mat["fields"] and "TextureScale" not in mat["fields"]
        assert key not in comps
    ticker, holo = comps[f"ul_{TICKER}"]["fields"], comps[f"ul_{HOLO}"]["fields"]
    assert ticker["BlendMode"] == "Opaque" and "ZWrite" not in ticker
    assert holo["BlendMode"] == "Additive" and holo["ZWrite"] == "Off"
    assert not any(k.startswith(f"ul_{HOLO}-") for k in comps)             # a still hologram: no drivers
    panner = comps[f"ul_{TICKER}-panner"]
    assert panner["type"] == "FrooxEngine.Panner2D" and panner["fields"]["_target"] == f"$member:ul_{TICKER}.TextureOffset"
    atlas, animator, clock = (comps[f"ul_{AD}-{s}"] for s in ("atlas", "animator", "clock"))
    cols, rows, frames, _seconds = MATERIALS["ad_square_1"].sprite
    assert atlas["fields"] == {"GridSize": [cols, rows], "GridFrames": frames}
    assert animator["fields"]["OffsetField"] == f"$member:ul_{AD}.TextureOffset"
    assert animator["fields"]["AtlasInfo"] == f"$component:ul_{AD}-atlas"
    assert clock["fields"]["Target"] == f"$member:ul_{AD}-animator.Frame" and clock["fields"]["Repeat"] == frames
    renderers = [c for c in _components(doc) if c["type"] == "FrooxEngine.MeshRenderer"]
    assert all(f"$component:ul_{TICKER}" in r["fields"]["Materials"] for r in renderers[:1])


def _add_material(bundles, name):
    """Append a PBS material provider for ``name`` to the first bundle; returns the exporter-style key."""
    key = f"mat_material_Asakusa01_{name}_1a2b3c4d"
    path = bundles / f"{SECTORS[0]}-v1" / "model.apply.json"
    bundle = json.loads(path.read_text(encoding="utf-8"))
    bundle["children"][0]["components"][1]["fields"]["Materials"].append(f"$component:{key}")
    bundle["children"][1]["children"].append(
        {"slot": {"key": f"provider_{key}", "name": key},
         "components": [{"key": key, "type": "FrooxEngine.PBS_Metallic",
                         "fields": {**MAT, "AlbedoTexture": "$component:tex_stone"}}]})
    path.write_text(json.dumps(bundle), encoding="utf-8")
    return key


def test_cutout_material_becomes_unlit_cutout_with_depth(bundles):
    # r11: forest cards are alpha-tested; unlike Alpha/Additive they keep writing depth.
    key = _add_material(bundles, "forest_a")
    doc = pipeline.build_world_manifest(bundles, build_layout())
    comp = {c["key"]: c for c in _components(doc)}[f"ul_{key}"]
    assert comp["type"] == "FrooxEngine.UnlitMaterial"
    assert comp["fields"]["BlendMode"] == "Cutout"
    assert comp["fields"]["AlphaCutoff"] == 0.5
    assert comp["fields"]["Sidedness"] == "Front"
    assert "ZWrite" not in comp["fields"]


def test_unlit_key_too_long_is_refused(monkeypatch):
    # The exporter cuts keys to 40 characters, so a long unlit key would silently stay PBS.
    monkeypatch.setitem(materials.MATERIALS, "a_very_long_cutout_key", materials.MaterialSpec(
        (1.0, 1.0, 1.0), image="forest-a", tile=1.0, unlit="Cutout"))
    with pytest.raises(ValueError, match="a_very_long_cutout_key"):
        pipeline.unlit_materials({"children": []})


@pytest.mark.parametrize("name", ["water", "pond"])
def test_scrolling_pbs_material_gets_a_panner(bundles, name):
    key = _add_material(bundles, name)
    doc = pipeline.build_world_manifest(bundles, build_layout())
    comps = {c["key"]: c for c in _components(doc)}
    assert comps[key]["type"] == "FrooxEngine.PBS_Metallic"             # stays PBS, no ul_ rename
    panner = comps[f"{key}-panner"]
    assert panner["type"] == "FrooxEngine.Panner2D"
    assert panner["fields"]["_target"] == f"$member:{key}.TextureOffset"


def test_a_world_without_signs_is_left_as_it_was(bundles, monkeypatch):
    # Without sign materials the conversion changes nothing, not even an empty component list on a slot that has
    # none (the stage 4a world must come out the same until signs are placed).
    doc = pipeline.build_world_manifest(bundles, build_layout())
    monkeypatch.setattr(pipeline, "unlit_materials", lambda doc: None)
    assert pipeline.build_world_manifest(bundles, build_layout()) == doc


def test_advert_content_changes_refresh_texture_and_display_mesh_without_rekeying_the_world(bundles):
    # S: reusing either old asset key can silently keep the old image/geometry in Resonite's saved state.
    # Removing content versioning, guessing provider names, or rekeying every asset must fail this regression.
    directory = bundles / f"{SECTORS[0]}-v1"
    path = directory / "model.apply.json"
    bundle = json.loads(path.read_text(encoding="utf-8"))
    sources = {"sheet_data": ("panel.png", "texture"), "panel_data": ("panel.mesh.json", "mesh"),
               "housing_data": ("housing.mesh.json", "mesh")}
    for key, (source, kind) in sources.items():
        bundle["assets"][key] = {"kind": kind, "source": source}
        (directory / source).write_bytes(f"old {key}".encode())
    bundle["children"].append({
        "slot": {"key": "housing", "name": "river-buoy-7"},
        "components": [{"key": "housing_renderer", "type": "FrooxEngine.MeshRenderer",
                        "fields": {"Mesh": "$component:housing_geometry", "Materials": ["$component:mat_shared"]}}],
        "children": [{"slot": {"key": "display", "name": "display"}, "components": [
            {"key": "display_renderer", "type": "FrooxEngine.MeshRenderer",
             "fields": {"Mesh": "$component:display_geometry", "Materials": [f"$component:{AD}"]}}]}],
    })
    bundle["children"][1]["children"].append({
        "slot": {"key": "display_providers", "name": "providers"}, "components": [
            {"key": AD, "type": "FrooxEngine.PBS_Metallic",
             "fields": {**MAT, "AlbedoTexture": "$component:image_provider"}},
            {"key": "image_provider", "type": "FrooxEngine.StaticTexture2D", "fields": {"URL": "$asset:sheet_data"}},
            {"key": "display_geometry", "type": "FrooxEngine.StaticMesh", "fields": {"URL": "$asset:panel_data"}},
            {"key": "housing_geometry", "type": "FrooxEngine.StaticMesh", "fields": {"URL": "$asset:housing_data"}},
        ],
    })
    path.write_text(json.dumps(bundle), encoding="utf-8")
    layout = build_layout()
    before = pipeline.build_world_manifest(bundles, layout)
    for key, (source, _kind) in sources.items():
        (directory / source).write_bytes(f"new {key}".encode())
    after = pipeline.build_world_manifest(bundles, layout)
    old_components = {c["key"]: c for c in _components(before)}
    new_components = {c["key"]: c for c in _components(after)}
    selected_before, selected_after = set(), set()
    providers = {"image_provider", "display_geometry", "housing_geometry"}
    for provider, asset in (("image_provider", "sheet_data"), ("display_geometry", "panel_data"),
                            ("housing_geometry", "housing_data")):
        old_ref = old_components[provider]["fields"]["URL"]
        new_ref = new_components[provider]["fields"]["URL"]
        assert new_ref != old_ref
        for doc, ref, version in ((before, old_ref, "old"), (after, new_ref, "new")):
            expected_key = f"{asset}_sha256_{hashlib.sha256(f'{version} {asset}'.encode()).hexdigest()}"
            assert ref == f"$asset:{expected_key}"
            assert doc["assets"][expected_key] == bundle["assets"][asset] | {
                "source": f"{SECTORS[0]}-v1/{sources[asset][0]}"}
        selected_before.add(old_ref.removeprefix("$asset:"))
        selected_after.add(new_ref.removeprefix("$asset:"))
    assert _keys(before, []) == _keys(after, [])
    assert {k: c for k, c in old_components.items() if k not in providers} == {
        k: c for k, c in new_components.items() if k not in providers}
    unrelated = {k: a for k, a in after["assets"].items() if k not in selected_after}
    assert unrelated == {k: a for k, a in before["assets"].items() if k not in selected_before}
    for key in ("tex_stone", "mesh_a"):
        assert unrelated[key] == bundle["assets"][key] | {
            "source": f"{SECTORS[0]}-v1/{bundle['assets'][key]['source']}"}
    assert pipeline.build_world_manifest(bundles, layout) == after
