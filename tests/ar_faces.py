"""AR advert device helpers shared by the sector tests (#288): the devices as ``ar_screens.screens`` places them, their
faces as quads in world space, and stand-ins for the checks that used to see the old advert boards as parts."""
from functools import cache

from modeling.asakusa01 import geometry as g
from modeling.asakusa01.ar_screens import face_corners, normal, screens
from modeling.asakusa01.layout import build_layout
from modeling.asakusa01.traffic import DRONES


@cache
def devices():
    return tuple(screens(build_layout()))


def of(*groups):
    return [s for s in devices() if s.group in groups]


def parent_origin(screen):
    """Where the device's parent sits in the world: a drone's panel at its pivot, every other parent at the origin
    (object Slots at identity under their sector, the backdrop's sector Slot)."""
    pivots = {f"{name}-panel": pivot for name, pivot in DRONES}
    return pivots.get(screen.parent, (0.0, 0.0, 0.0))


def world_faces(screen):
    """Each face's corners (bottom-left, bottom-right, top-right, top-left as seen from its front) in world space."""
    o = parent_origin(screen)
    return [[tuple(c[i] + o[i] for i in range(3)) for c in face_corners(screen, f)] for f in screen.faces]


def quads(screens_=None):
    """Every face as a one-sided quad part named ``<key>-face-<k>`` in world space (for bounds and edges)."""
    out = []
    for s in devices() if screens_ is None else screens_:
        for k, corners in enumerate(world_faces(s)):
            out.append(g.MeshData(f"{s.key}-face-{k}", tuple(corners), ((0, 1, 2, 3),), "ar_face"))
    return out


def front_normal(screen, k=0):
    return normal(screen.faces[k].yaw)


def sweep(screen):
    """The box a turning (sky) device sweeps about its vertical axis, as a part in world space."""
    o = parent_origin(screen)
    r = max((max(abs(f.centre[0]), abs(f.centre[2])) for f in screen.faces), default=0.0) + screen.width / 2
    centre = tuple(screen.origin[i] + o[i] for i in range(3))
    return g.box(f"{screen.key}-sweep", centre, (2 * r, screen.height, 2 * r), "ar_face")
