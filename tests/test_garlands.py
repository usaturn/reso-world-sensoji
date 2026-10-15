from modeling.asakusa01 import geometry as g
from modeling.asakusa01 import signs
from modeling.asakusa01.layout import bearing_from, build_layout
from modeling.asakusa01.sectors import sector_assemblies
from modeling.asakusa01.signage import GARLAND
from tests.test_backdrop import _edges, _elevation, _offset, _outline, _span_at
from tests.test_fittings import _along, _centreline


def _points(p):
    """Wires and cables along their centre lines every 5 cm (a thin part between two of their vertices is caught
    too, test_fittings), other parts by their vertices."""
    if p.name == "wire" or p.name.startswith("cable-"):
        return [q for q, _run in _along(_centreline(p))[0]]
    return list(p.vertices)


def _hits(parts, boxes):
    """Points of ``parts`` inside one of ``boxes`` (1 cm in from each face)."""
    out = []
    for p in parts:
        plo, phi = g.bounds([p])
        near = [(name, lo, hi) for name, lo, hi in boxes if all(lo[k] < phi[k] and plo[k] < hi[k] for k in range(3))]
        for q in _points(p) if near else []:
            out += [(p.name, name) for name, lo, hi in near if all(lo[k] + 0.01 < q[k] < hi[k] - 0.01 for k in range(3))]
    return out


def test_holo_garlands_miss_the_lanterns_and_cables():
    # The garlands hang between the lantern rows and under the street cables: no wire, projector or hologram of a
    # garland passes through a lantern, a lantern wire or a cable bundle, nor theirs through a garland.
    overhead = sector_assemblies(build_layout(), "overhead")
    garlands = [a for a in overhead if a.kind == "garland"]
    others = [a for a in overhead if a.kind != "garland"]
    assert garlands and others
    garland_boxes = [(f"{a.name}/{p.name}", *g.bounds([p])) for a in garlands for p in a.parts]
    other_boxes = [(f"{a.name}/{p.name}", *g.bounds([p])) for a in others for p in a.parts]
    assert not _hits([p for a in others for p in a.parts], garland_boxes)
    assert not _hits([p for a in garlands for p in a.parts], other_boxes)


def test_each_hologram_shows_one_column_of_the_garland_texture():
    # The four patterns lie side by side in one texture: a ball or a ribbon whose U strayed past its column would
    # show a stripe of the next pattern's colour. V runs on freely (the pattern repeats down the texture).
    columns = [GARLAND.cell_uv(k) for k in range(GARLAND.cells)]
    holograms = [p for a in sector_assemblies(build_layout(), "overhead") if a.kind == "garland" for p in a.parts
                 if p.material == "holo_garland"]
    assert holograms
    for p in holograms:
        us = [u for u, _v in p.uv]
        assert any(u0 <= min(us) and max(us) <= u1 for u0, _v0, u1, _v1 in columns), p.name


def test_the_garland_pattern_tiles_down_the_streamers():
    # Each column is one period of a pattern that repeats every texture height, glow included: two periods drawn
    # in one go are the same picture twice, so the pattern scrolling down the streamers never shows a seam.
    left, top, right, bottom = GARLAND.cell_px(0)
    w, h = right - left, bottom - top
    for kind, colour in signs.GARLAND_STYLES:
        one = signs.garland_column(kind, colour, (w, h)).tobytes()
        two = signs.garland_column(kind, colour, (w, h), repeats=2)
        assert two.crop((0, 0, w, h)).tobytes() == one, kind
        assert two.crop((0, h, w, 2 * h)).tobytes() == one, kind


THIN = ("wire", "cable-", "hanger-")     # wires and cables (1-2.5 cm) and hangers (up to 5 cm): a pixel or two in V2


def test_nothing_hung_over_nakamise_stands_in_front_of_the_skytree_in_v2():
    # Spec 8.2 V2 (stage 7): from just inside the Kaminarimon the Sky Tree's trunk rises over the Hozomon. Where the
    # trunk shows above the Hozomon's roof, no lantern, garland or bracket hung over the street may stand in front of
    # it (the thin wires and cables may cross it). Wave 2 saw a lantern of the second row and the east streamer of
    # the second garland on the trunk; their rows move aside (``overhead.ROW_SHIFT``).
    data = build_layout()
    eye = data["cameras"]["v2"]["position"]
    sky = next(item for item in data["backdrop"] if item["id"] == "skytree")
    centre = bearing_from((eye[0], eye[2]), sky["position"][0], sky["position"][2])
    trunk = list(_edges(sector_assemblies(data, "backdrop"),
                        lambda a, p: a.name == "backdrop-skytree" and p.name.startswith("skytree-trunk")))
    step = 0.1
    roof = _outline(eye, centre, _edges(sector_assemblies(data, "hozomon"), lambda a, p: True), -4.0, 4.0, step, 0.1)
    in_front = []
    for a in sector_assemblies(data, "overhead"):
        for p in a.parts:
            if p.name.startswith(THIN) or p.name.endswith("-hanger"):
                continue
            for v in p.vertices:
                off, el = _offset(eye, centre, v[0], v[2]), _elevation(eye, v)
                k = round(off / step)
                if k not in roof or el <= roof[k][0]:
                    continue                          # off to the side, or in front of the Hozomon, not the sky
                span = _span_at(eye, centre, trunk, el)
                if span and span[0] - 0.3 <= off <= span[1] + 0.3:
                    in_front.append((a.name, p.name))
    assert roof and not sorted(set(in_front)), sorted(set(in_front))
