"""The AR advert devices' faces (#288, Spec 4.1): where the old boards showed their fronts, no longer in the build."""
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
