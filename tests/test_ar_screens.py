"""The AR advert devices' faces (#288, Spec 4.1): where the old boards showed their fronts, no longer in the build."""
import itertools
import math

from modeling.asakusa01 import signage
from modeling.asakusa01.ar_screens import Face, Screen, face_corners, single, two_sided
from modeling.asakusa01.layout import build_layout
from modeling.asakusa01.sectors import sector_assemblies

UV_ORDER = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))      # bottom-left, bottom-right, top-right, top-left
ADVERT = ("ad_", "far_ad_", "holo_sponsor")


def _board_front(centre, width, height, yaw):
    """``signage.board``'s front corners in U order (the four vertices of its front grid, by their UVs)."""
    b = signage.board("b", centre, width, height, yaw, (0.0, 0.0, 1.0, 1.0), "sign_board", depth=0.03)
    corners = {tuple(round(c, 9) for c in uv): v for v, uv in zip(b.vertices[:4], b.uv[:4])}
    return [corners[uv] for uv in UV_ORDER]


def test_face_corners_match_board_front():
    # S: a face that came out mirrored, turned to its back or moved shows the advert wrong with no error. Every face
    # of a device (front only, front and back, four sides; yaws on and off the axes) has the QuadMesh's U-ordered
    # corners where a board of the same centre, size and yaw has its front corners.
    def device(key, placed, width, height):
        origin, faces = placed
        return Screen(key, "g", "p", origin, width, height, faces)

    devices = [device("front", single((3.0, 2.0, -1.5), 90.0), 2.4, 1.2),
               device("west", single((-7.0, 12.0, 40.0), 270.0), 6.0, 3.0),
               device("odd", single((60.0, 40.0, 30.0), 33.0), 20.0, 10.0),
               device("both", two_sided((5.4, 13.0, -3.2), 180.0, 0.02), 4.8, 2.4),
               device("drone", two_sided((0.0, -1.6, 0.02), 0.0, 0.04), 1.125, 0.5625),
               device("sky", two_sided((542.0, 198.0, 44.0), 290.5, 0.03), 58.9, 29.4),
               device("four", ((11.0, 1.2, -27.0),
                               tuple(Face((0.62 * math.sin(math.radians(y)), 0.0, 0.62 * math.cos(math.radians(y))), y)
                                     for y in (0.0, 90.0, 180.0, 270.0))), 1.1, 0.55)]
    for s in devices:
        for f in s.faces:
            centre = tuple(s.origin[i] + f.centre[i] for i in range(3))
            want = _board_front(centre, s.width, s.height, f.yaw)
            got = face_corners(s, f)
            for a, b in zip(got, want, strict=True):
                assert math.dist(a, b) < 1e-6, (s.key, f.yaw, got, want)


def test_adverts_leave_the_blender_build():
    # S: an advert board left in the build stands opaque behind the new holo faces with no error. No sector part
    # carries an advert material any more; the goldfish holo and the offering box's screen stay as they were (their
    # materials hold "holo"/"screen" too, and must not be taken for adverts).
    data = build_layout()
    for sector in ("nakamise", "hozomon", "traffic", "riverside", "backdrop"):
        for a in sector_assemblies(data, sector):
            for p in a.parts:
                assert not p.material.startswith(ADVERT), (sector, a.name, p.name, p.material)
    kept = {p.material for a in sector_assemblies(data, "props") for p in a.parts}
    assert {"holo_goldfish", "offering_screen"} <= kept


def _clip(poly, axis, bound, keep_below):
    """The polygon ``poly`` cut to ``p[axis] <= bound`` (``keep_below``) or ``p[axis] >= bound``."""
    inside = (lambda p: p[axis] <= bound) if keep_below else (lambda p: p[axis] >= bound)
    out = []
    for a, b in zip(poly, poly[1:] + poly[:1], strict=True):
        if inside(a):
            out.append(a)
        if inside(a) != inside(b):
            t = (bound - a[axis]) / (b[axis] - a[axis])
            out.append(tuple(a[i] + t * (b[i] - a[i]) for i in range(3)))
    return out


def _enters(tri, lo, hi):
    """Whether the triangle ``tri`` has a piece inside the box (lo, hi) with some area (touching does not count)."""
    poly = list(tri)
    for axis in range(3):
        for bound, below in ((hi[axis], True), (lo[axis], False)):
            poly = _clip(poly, axis, bound, below)
            if len(poly) < 3:
                return False
    area = [0.0, 0.0, 0.0]
    for p, q in itertools.pairwise(poly[1:]):
        u, v = [p[i] - poly[0][i] for i in range(3)], [q[i] - poly[0][i] for i in range(3)]
        for i in range(3):
            area[i] += u[(i + 1) % 3] * v[(i + 2) % 3] - u[(i + 2) % 3] * v[(i + 1) % 3]
    return math.sqrt(sum(a * a for a in area)) > 1e-7


def test_framed_screens_have_nothing_behind():
    # S: the translucent adverts (Spec revision 1) show what is behind them only while their frame leaves the
    # rectangle open. A back board or box that came back behind a rooftop advert, the advert ship's or a buoy's
    # screens would block that with no error. For each face of every device of the four framed groups, the box behind
    # the face's rectangle (2 cm narrower all round) as deep as its frame plus 5 cm holds no triangle of its owner's
    # parts (the frame's border, posts, legs and braces, the buoy's plates and beacon).
    from modeling.asakusa01 import riverside
    from modeling.asakusa01.ar_screens import normal, screens
    from modeling.asakusa01.sectors import SECTORS

    data = build_layout()
    owned, backdrop = {}, []
    for sector in SECTORS:
        for a in sector_assemblies(data, sector):
            owned.setdefault(a.name, []).extend(a.parts)
            if sector == "backdrop":
                backdrop += a.parts
    depth = {"billboard": lambda s: 0.08, "rokku": lambda s: 0.08 * s.width / signage.BILLBOARD[0],
             "adship": lambda s: 0.5, "buoy": lambda s: riverside.BUOY_SCREEN[0] + 0.1}
    seen, hits = set(), []
    for s in screens(data):
        if s.group not in depth:
            continue
        parts = ([p for p in backdrop if p.name.startswith(s.key + "-")] if s.group == "rokku" else owned[s.parent])
        assert parts, s.key
        for face in s.faces:
            c = face_corners(s, face)
            right = [(c[1][i] - c[0][i]) / s.width for i in range(3)]
            up = [(c[3][i] - c[0][i]) / s.height for i in range(3)]
            back = [-v for v in normal(face.yaw)]
            mid = [sum(v[i] for v in c) / 4 for i in range(3)]
            lo = (-s.width / 2 + 0.02, -s.height / 2 + 0.02, 0.0)
            hi = (s.width / 2 - 0.02, s.height / 2 - 0.02, depth[s.group](s) + 0.05)

            def local(p, mid=mid, right=right, up=up, back=back):
                d = [p[i] - mid[i] for i in range(3)]
                return tuple(sum(d[i] * ax[i] for i in range(3)) for ax in (right, up, back))

            for p in parts:
                for f in p.faces:
                    for k in range(1, len(f) - 1):
                        tri = [local(p.vertices[f[j]]) for j in (0, k, k + 1)]
                        if _enters(tri, lo, hi):
                            hits.append((s.group, s.key, face.yaw, p.name))
        seen.add(s.group)
    assert not hits, (sorted({h[0] for h in hits}), sorted({h[0:2] + h[3:] for h in hits}))
    assert seen == set(depth)                        # the rule must not pass by having no device of a group


def test_every_device_shows_the_creative_frame_undistorted():
    # S: a device whose width over height differs from the creative frame stretches its advert with no error.
    from modeling.asakusa01.ar_atlas import CELL_SIZE
    from modeling.asakusa01.ar_screens import screens

    for s in screens(build_layout()):
        assert math.isclose(s.width / s.height, CELL_SIZE[0] / CELL_SIZE[1], rel_tol=1e-6), s.key
