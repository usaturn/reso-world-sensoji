"""Deterministic layout for asakusa01 (Spec 4). Resonite XYZ: +X east, +Y up, +Z north, metres.

Stage 1 lays out the walkable site as blockout masses, the levee and the river, and placeholder
backdrop volumes. Later stages replace the blockout geometry but keep these footprints, so the
layout is the single place where positions and sizes are decided.

Bearings are measured clockwise from north (+Z) towards east (+X): ``x = d sin(b)``, ``z = d cos(b)``.
"""
from __future__ import annotations

import bisect
import json
import math
import random
from collections.abc import Callable, Sequence
from functools import partial
from pathlib import Path
from typing import Any

from modeling.asakusa01 import PROJECT_ROOT, SEED, cards, mayoiga

EYE = 1.6
SITE_HALF_X = 25.0
SITE_Z0, SITE_Z1 = -15.0, 145.0
MASS_Z1 = 160.0                     # the Hondo runs on past the walkable range (stage 2); nothing else does
GROUND_TOP = 0.10

# Levee (Spec 4.1, -15 <= Z <= -8): promenade, five treads up from the street, parapet on the river side.
PROMENADE_TOP = 1.30
LEVEE_X = (-1480.0, 1480.0)        # r11: the levee runs with the riverside road to the river's ends (r13: the vistas)
PROMENADE_Z = (-15.0, -9.5)
STEPS_X = (-12.0, 12.0)
STEP_RISE, STEP_RUN, STEP_TREADS = 0.20, 0.30, 5
STREET_EDGE_Z = -8.0
PARAPET_THICK, PARAPET_HEIGHT = 0.3, 1.1
PROMENADE_END_X = 438.0            # r13a (決めたこと 3): walkable out to the lookouts, 2 m short of the west bridge (X -440)
FENCE_HEIGHT = 1.1                 # waist high so the view stays open (Tokyo Tower corridor); lookout rails match
FENCE_THICK = 0.1                  # the north fence stands in the promenade's last 10 cm (Z -9.6 .. -9.5)
FENCE_COLLIDER_THICK = 0.5         # final review M-4: its collider reaches from its south face this far north (off the walk)
FENCE_START_X = 40.0               # the fence runs from the site's edge out to the lookouts, both sides
LOOKOUT_RAIL_THICK = 0.3           # the rail closing each end, just outside the walkable X range, from the parapet's
                                   # inner face (final review M-2: nothing of it lies in the parapet's faces) to the fence
BARRIER_COLLIDER_HEIGHT = 2.5      # the collider is taller than the visible rail or fence so it cannot be climbed
LEVEE_TOP_THICK = 0.04             # the paved top (``levee-top``) is a slab this thick over the body
PROMENADE_VIEW_X = (100.0, 250.0, 436.0)   # r13a: sightline checks from the promenade (not in ``_viewpoints``)

# River and ground ring (Spec 4.3). The ring rises far out so it does not z-fight the default floor.
RIVER_Z = (-150.0, -15.0)
RIVER_HALF_X = 2400.0
GROUND_RADIUS = 2500.0
RING_BASE, RING_FLAT, RING_SLOPE = 0.05, 150.0, 0.0006
WATER_LIFT = 0.10
SITE_GROUND = {"min": [-40.0, 0.0, -9.5], "max": [40.0, GROUND_TOP, 150.0]}

# Site plan (Spec 4.1).
STREET_HALF = 3.5                   # Nakamise street is 7 m wide
ROW_X = (3.5, 8.5)                  # |X| of the shop rows
BACK_X = (11.0, 25.0)               # |X| of the buildings behind the back alleys
OUTER_X = (25.0, 40.0)              # |X| of the buildings that close the site
ROW_SPANS = ((14.0, 31.5), (35.5, 53.0), (55.0, 72.5), (76.5, 94.0))
ROW_GAPS = (4.0, 2.0, 4.0)          # cross street, narrow alley, cross street
BACK_SPANS = ((9.0, 31.5), (35.5, 53.0), (55.0, 72.5), (76.5, 91.5))   # the last stops short of the Hozomon eaves
BACK_ALLEY_MIN = 2.5
KAWATO_POST = ((-23.9, -15.9), (0.6, 6.6), 7.0)      # Kawato Rengo's post (x, z, height), front to the street
KAWATO_PARKING = ((-22.9, -16.9), (-4.5, -2.1), 90.0)  # kerb kept for its black car (x, z, heading: east); r11: drawn
                                                       # in to the plaza kerb (Z -2.0), its room 0.13 m off it
PLAZA_GUIDE = ((-9.28, -8.72), (2.72, 3.28), 1.2)    # stand of the multilingual guide hologram (x, z, height)

# Far landmarks (Spec 4.2, F-2/F-3/F-8).
SKYTREE = {"bearing": 8.0, "distance": 1400.0, "height": 1268.0}
TOKYO_TOWER = {"bearing": 303.7, "distance": 1947.0, "height": 333.0}
CENTRAL = {"distance": 1900.0, "assumed_distance": 8000.0,
           "towers": (("iwayato", 250.0, 3000.0, 160.0), ("arco-1", 241.0, 1700.0, 260.0),
                      ("arco-2", 246.0, 1500.0, 220.0), ("arco-3", 255.0, 1900.0, 280.0),
                      ("arco-4", 259.0, 1600.0, 240.0))}
# r13 決めたこと 16 (Task 14): the corporate arcologies of the central district as image cards (``cards``, atlas
# ``arcology-a``) far to the north-west behind Tokyo Tower, Iwayato Building in the middle; (card, bearing, distance).
# Heights are the cards' catalogue sizes. None stands within ARCOLOGY_GAP_DEG of the tower's bearing; they overlap.
# Final fix (Task 14 review): Heiron, the widest beside the tower, stands at 297.5 so its picture's edge keeps 1 degree
# off the tower from every viewpoint of the site and the promenade (at 300 it reached the tower's bearing).
# Ruling 21: the 1.8 times taller (and wider) cards open the gap round Tokyo Tower (bearings 285.5-328 instead of
# 290-325) so no picture comes within a degree of the tower from any viewpoint (1.5 degrees at the closest).
ARCOLOGIES = (("terraware", 285.5, 2430.0), ("chihaya", 290.0, 2340.0), ("heiron", 294.0, 2400.0),
              ("iwayato", 311.0, 2350.0), ("iwasaki", 317.0, 2290.0), ("shin-tokyo-denryoku", 323.0, 2420.0),
              ("cfc", 328.0, 2330.0))
ARCOLOGY_SINK = 5.0                # the foot stands this far under the ground ring
ARCOLOGY_GAP_DEG = 2.0
FAR_CLIP: float | None = None      # set after the stage-1 range check (Spec 7.3)
FAR_FRACTION = 0.8

# View corridor to Tokyo Tower from the west end of the promenade (Spec 4.2): low buildings only,
# no far towers inside it, and a far skyline behind the tower so the corridor stays closed.
TOWER_VIEW = (-38.0, -12.0)
CORRIDOR_HALF_DEG = 3.0
CORRIDOR_CLEAR_DEG = 4.0           # buildings in the corridor stay below this elevation from the viewpoint
CORRIDOR_MIN_H = 4.0
CORRIDOR_FAR = 2300.0

# Stage 6: the Sky Tree over the Hozomon from V2 (Spec 8.2). Far buildings inside the wedge towards its trunk
# stay below the Hozomon's ridge seen from V2; the wedge is the trunk's base plus a margin on each side.
SKYTREE_VIEW_CAMERA = "v2"
SKYTREE_BASE = 130.0
SKYTREE_VIEW_MARGIN_DEG = 0.5
# Stage 6: no two far boxes overlap in plan (stage-1 hand-over). A box that runs into one placed before it is
# cut back to that box's face, or left out when less than FAR_KEEP of it (or FAR_MIN_SIDE metres) would remain.
FAR_KEEP = 0.5
FAR_MIN_SIDE = 8.0
FAR_PRIORITY = ("named", "river-ends", "corridor-far", "ring-a", "ring-b", "northbank", "riverfront-w", "riverfront-e",
                "north-road", "slum", "park-rim", "west-infill")

RANGE_MARKERS = ((500.0, 40.0), (1000.0, 50.0), (1400.0, 60.0), (2000.0, 70.0))   # (distance, bearing)

# Fair stalls in the precinct (Spec 4.1, 5.2; stage 5). Each row runs north along Z with its fronts on one line,
# facing east (90) or west (270) onto the walk it serves. A stall's mass is its body (posts, counter, back walls),
# which is also its collider; the awning overhangs the body above head height. The rows start clear of the
# Hozomon's eaves and leave the approach to the Hondo steps and the spots of the Meshy props (stage 5) open.
STALL_HEIGHT = 3.1                 # top of the awning's ridge above the ground
STALL_GAP = 0.5                    # between neighbouring stalls of a row
STALL_ROWS = (   # (row, x of the fronts, facing, z of the first stall, ((trade, width, depth), ...))
    ("west", -6.2, 90.0, 107.2, (("shooting", 3.6, 2.8), ("goldfish", 3.4, 2.4), ("lottery", 3.0, 2.2))),
    ("east", 6.2, 270.0, 107.2, (("takoyaki", 3.2, 2.2), ("cotton-candy", 3.0, 2.2), ("yakisoba", 3.2, 2.2),
                                 ("choco-banana", 3.0, 2.2))),
    ("side", 21.4, 270.0, 107.2, (("masks", 3.2, 2.2), ("drinks", 3.0, 2.2), ("ikayaki", 3.2, 2.2))),
)
APPROACH = {"min": [-5.5, GROUND_TOP, 103.7], "max": [5.5, GROUND_TOP, 125.5]}   # Hozomon's north face to the Hondo steps
SPOTS = (("incense-burner", 0.0, 114.0, 2.5), ("fortune-machine", 12.5, 126.5, 0.8))   # (id, x, z, radius)

# Stage 5 (B4): the Meshy props that stand on the ground where visitors walk get a collider (sector ``props``).
# Each is a room: centre (x, z), facing (bearing of the prop's front) and (width across its front, depth, height);
# ``props`` scales its Meshy model to fit the room, and the mass is the room turned to the facing. The black car
# takes the kerb kept for it, the rickshaws and a tout wait on the east of the plaza (clear of the way from the
# levee steps to the gate), the incense burner and the fortune machine stand on the precinct's spots, and two
# kadomatsu flank the post's door under its lanterns (``plaza.LANTERN_X``).
KERB_CAR = "prop-black-car"
_KX, _KZ = (KAWATO_POST[0][0] + KAWATO_POST[0][1]) / 2, KAWATO_POST[1][0] - 0.4
# #87: the hondo's offering box (Spec 4.1, 5.2; sector ``props``) on the porch between the central pillars (x +-2.5,
# radius 0.5) and in front of them (z 131.5), behind the porch viewpoint (z 130.5): x, z, height with its screen.
OFFERING_BOX = ((-1.8, 1.8), (130.6, 131.4), 1.55)
# #94: the remade black car is held by its width (mirrors and hover pods; 0.95 x makes it 2.34 x 4.96 x 1.43 m), so its
# room is 5.0 m deep: at 5.6 m the collider would stand 0.3 m out past each bumper.
PROP_ROOMS = (   # (id, Meshy asset, (x, z), facing, (width, depth, height))
    (KERB_CAR, "black-car", ((KAWATO_PARKING[0][0] + KAWATO_PARKING[0][1]) / 2,
                             (KAWATO_PARKING[1][0] + KAWATO_PARKING[1][1]) / 2), KAWATO_PARKING[2], (2.34, 5.0, 1.5)),
    ("prop-rickshaw-1", "rickshaw-droid", (13.5, 3.0), 180.0, (1.56, 2.62, 1.95)),
    ("prop-rickshaw-2", "rickshaw-droid", (16.0, 3.0), 180.0, (1.56, 2.62, 1.95)),
    ("prop-tout", "tout-droid", (11.0, 6.0), 225.0, (0.8, 0.5, 1.85)),
    ("prop-jokoro", "jokoro", (SPOTS[0][1], SPOTS[0][2]), 180.0, (2.4, 1.92, 2.9)),
    ("prop-omikuji", "omikuji-kiosk", (SPOTS[1][1], SPOTS[1][2]), 270.0, (0.62, 0.67, 1.75)),
    ("prop-kadomatsu-w", "kadomatsu", (_KX - 1.75, _KZ), 180.0, (0.74, 0.6, 1.6)),
    ("prop-kadomatsu-e", "kadomatsu", (_KX + 1.75, _KZ), 180.0, (0.74, 0.6, 1.6)),
)

# r11 (Spec 12.3; plan 決めたこと 1-10). Kaminarimon-dori is a two-lane road (left-hand traffic: the north lane runs
# east) on the site ground, under the outer buildings and on along the levee to the river-end towers; the west bridge
# carries the N◎VA army checkpoint south to the slum road; Mayoigamori, image cards in four layers, stands across the
# river east of that road. The far parts are views only (R-2): no collider is added.
ROAD_Z = (-8.0, -2.0)              # the carriageway between the kerbs, 3 m a lane
ROAD_CENTRE_Z = -5.0
ROAD_TOP, KERB_TOP = 0.11, 0.15    # asphalt 1 cm over the site ground (top 0.10), kerbs 4 cm over the asphalt
EDGE_LINE_IN = 0.25                # the edge lines (and the ends of the stop lines) stand this far in from the kerbs
STOP_LINE_X = 5.0                  # eastbound stops at X -5, westbound at X +5, each across its own lane
CROSSWALK_X, CROSSWALK_Z = (-3.0, 3.0), (-7.6, -2.4)   # in front of the Kaminarimon's opening (half width 2.5)
CROSSWALK_BARS, CROSSWALK_BAR = 6, 0.45
BOLLARD_Z, BOLLARD_STEP = -1.5, 2.5                    # inside the plaza kerb
BOLLARD_X = (CROSSWALK_X[1] + 0.5, OUTER_X[0] - 1.0)   # |X|: clear of the crosswalk, clear of the outer buildings
STUD_X = (7.0, 37.0, 6.0)          # |X| of the studs on the centre line (from, to, step); the crosswalk's side
STUD_CROSSWALK_OUT = 0.3           # edges get one a metre, this far outside them
TUNNEL_PASSAGE = {"z": list(ROAD_Z), "height": 4.5}    # the road passes under outer-w01 and outer-e01 (R-2: no way in)
FAR_ROAD_X = 1480.0                # the riverside road runs on to |X| 1,480, to the river's ends (r13: the vistas)
NORTH_WALK, SOUTH_WALK = (-2.0, 1.0), (-9.5, -8.0)
ROAD_VERGE = 2.0                   # far boxes keep this far off the sides of the far roads (their pavements)
BRIDGE_X = (-460.0, -440.0)        # the north and the south road and the bridge between them (centre line X -450)
NORTH_ROAD_Z = (NORTH_WALK[1], 330.0)
SOUTH_ROAD_Z = (-760.0, -170.0)
# r13a Ruling 20 (final fix): the ground west of the north road and of the park's west edge, out to the line of ring-b's
# inner faces (X -620) and from ring-a's last box (Z 240) to the park's rim (Z 1,030), was bare from the air once the
# r12 park went. Low blocks on a stream of their own fill it (``_west_infill``): a grid of WEST_INFILL_CELL cells, each
# block WEST_INFILL_SIZE across and WEST_INFILL_H high (under the Tokyo Tower corridor's limit where it crosses them),
# none on the north road or its verge. They settle last, so every other box stays as it was.
WEST_INFILL = ((-620.0, -438.0), (240.0, 1030.0))
WEST_INFILL_CELL, WEST_INFILL_SIZE, WEST_INFILL_H = 30.0, (18.0, 26.0), (15.0, 32.0)

# The west bridge and its checkpoint (Spec 12.3 西の橋と検問所; 決めたこと 9). The deck's top runs from the riverside
# road (Z -8) up over the levee to 6 m above the water (Z -38 to -128) and down to the south road (Z -170).
BRIDGE_Z = (-8.0, -170.0)
BRIDGE_FLAT_Z = (-38.0, -128.0)
BRIDGE_CLEAR = 6.0
BRIDGE_DECK_DEPTH = 1.5            # the piers stop under the deck, this far below its top
BRIDGE_PIERS = ((-45.0, 4.0, 22.0), (-120.0, 4.0, 22.0))          # (z, along the bridge, across it)
CHECKPOINT_PIER = ((-466.0, -434.0), (-92.0, -72.0))
CHECKPOINT_TOWER = ((-464.0, -436.0), (-90.0, -74.0), 30.0)       # x, z, height over the deck
CHECKPOINT_GATE = ((-457.0, -443.0), 8.0)
# The glass inspection corridor along the deck's east edge, from the tower's north face. 決めたこと 9 runs it to Z -34;
# it stops at -38, where the deck starts down to the riverside road, so the box stands on the flat deck all along.
CHECKPOINT_CORRIDOR = ((-442.5, -440.0), (-74.0, -38.0), 3.0)
BRIDGE_QUEUE = (-453.5, -95.5, 7.0, 5)          # northbound cars waiting south of the gate (x, first z, spacing, count)
BRIDGE_ARMOUR = ((-446.5, -64.0, 180.0), (-446.5, -52.0, 180.0), (-446.5, -98.0, 0.0))   # 2 north of the gate, 1 south

# The towers across the river band at each end of the riverside road (Spec 12.3 東西の見通し; 決めたこと 7): the river
# turns out of sight there. They start 2 m past the road's end so the road keeps its verge. r13 決めたこと 14: they are
# still generated and settled first, so every other far box stays where it was cut back and every stream keeps its
# draws, and then left out (``_backdrop``); the river vistas below close the river's ends instead.
RIVER_ENDS_X = (FAR_ROAD_X + ROAD_VERGE, 1640.0)
RIVER_ENDS_Z = (-175.0, 30.0)
# r13 決めたこと 14 (Task 12): across each end of the river stands a card of the user's picture of the river running on
# into haze between its banks (``cards.CARDS``, atlas ``river-a``; ``_river_vistas``, sector ``riverside``).
RIVER_VISTA_X = 1478.0             # |X| of each picture's middle, just inside the levee's and the riverside road's ends
RIVER_VISTAS = (("e", "river-east", 1.0), ("w", "river-west", -1.0))      # (side, card, sign of X)
# Where each picture's bank lines (its water's edge) cross its foot, as shares of its width from its left end as seen
# from the front, measured on the user's images at the crop's foot (row 568 of 1024, ``assets/river/crop.json``): east,
# the north quay (left) and the south bank (right); west, the south bank (left) and the north quay (right). The crop is
# set so the picture's north bank reaches past the riverside road's north pavement: the levee and the road end on it.
RIVER_VISTA_BANKS = {"river-east": (180 / 1536, 1280 / 1536), "river-west": (250 / 1536, 1345 / 1536)}
RIVER_VISTA_SINK = 0.5             # the picture's foot this far under the water
RIVER_VISTA_SOLID = 0.2            # share of the picture's height opaque from end to end (0.218 measured): its occluder
# The mist over each picture's foot (``signs.river_haze``): HAZE_OFF in front of the card and parallel to it, from the
# picture's foot to HAZE_TOP over the water, HAZE_REACH past each end of the picture (past the texture's faded ends).
HAZE_OFF, HAZE_TOP, HAZE_REACH = 3.0, 8.0, 12.0
RIVERFRONT_X = (330.0, FAR_ROAD_X)              # |X| of the riverside blocks east and west of the north bank (決めたこと 6)

# Mayoigamori (Spec 12.3, 12.6; 決めたこと 10). Every card stands upright facing SITE_CENTRE.
FOREST_X, FOREST_Z = (-435.0, 650.0), (-760.0, -150.0)
FOREST_BANK_Z = (-170.0, -150.0)
FOREST_BANK_CELL = (10.0, 2.0)     # the bank's mud cells along X and Z (sector ``forest``)
FOREST_BANK_RISE = 1.2             # the mud's highest point over the water (sector ``forest``)
SITE_CENTRE = (0.0, -5.0)
FOREST_GROUND_LIFT = 0.4           # the forest floor over the ground ring
CARD_SINK = 0.3                    # a card's foot is sunk this far into the floor
# r12 (決めたこと 5): the rows of layers 1-3, each laid west to east inside its own Z band: name -> (layer, band, the
# kinds it may draw or None for every kind of its layer). Ruling 8 (r11), r12 Ruling 8: the ground flowers stand only
# on the bank, a row of their own between the front rows and the water; the front rows draw the other plants.
FOREST_GROUND_FLOWERS = ("rafflesia", "hydnora", "stapelia")
# r13 決めたこと 7: the bank row draws the ground flowers and five more plants (BANK_WEIGHTS: the others weigh 1); the
# front rows never draw them. FOREST_ROWS' "bank" is the r12 row: it still runs (its draws on the stream ``forest`` keep
# layers 1-4 where they were) but its cards are dropped; the cards of the bank are those of BANK_ROW, drawn from the
# stream ``forest-bank-row`` once layer 1 is laid (the parachute plants hang from its plants).
BANK_PLANTS = FOREST_GROUND_FLOWERS + ("dragon-arum", "dead-horse-arum", "fanged-pitcher-plant", "medusas-head",
                                       "parachute-plant")
BANK_WEIGHTS = {"rafflesia": 0.25}
FOREST_FRONT_PLANTS = tuple(k for k, v in mayoiga.KINDS.items() if 1 in v.layers and k not in BANK_PLANTS)
FOREST_ROWS: dict[str, tuple[int, tuple[float, float], tuple[str, ...] | None]] = {
    "bank": (1, (-170.0, -152.0), FOREST_GROUND_FLOWERS),
    "l1a": (1, (-188.0, -160.0), FOREST_FRONT_PLANTS), "l1b": (1, (-202.0, -188.0), FOREST_FRONT_PLANTS),
    "l1c": (1, (-216.0, -202.0), FOREST_FRONT_PLANTS),
    "l2a": (2, (-255.0, -222.0), None), "l2b": (2, (-288.0, -255.0), None), "l2c": (2, (-320.0, -288.0), None),
    "l3a": (3, (-440.0, -350.0), None), "l3b": (3, (-520.0, -440.0), None),
}
BANK_ROW = (1, (-170.0, -152.0), BANK_PLANTS)
# r13 決めたこと 7 (Yarol's lot, Task 6): no card of the forest reaches into it, seen in plan (the slot's whole quad).
YAROL_LOT = ((-440.0, -400.0), (-200.0, -150.0))
# r13 決めたこと 8 (Task 6): the bar Yarol east of the west bridge's south end. The building's box, its storefront card
# (the image's aspect 1448 x 1086) and the roof neon (14 x 3.5 m), built facing north (+Z) and then turned to YAROL_YAW.
# Final review M-11: the turned bar stands wholly south of the bank's mud band (FOREST_BANK_Z), which rises over the
# forest floor; its north-west corner reaches Z -171.4.
YAROL_BUILDING = ((-432.0, -408.0), (-191.0, -177.0), 14.0)       # X range, Z range, height: the box before the turn
YAROL_YAW = 35.0                      # Ruling 7: the storefront faces this far clockwise from north (the building turns about its centre)
YAROL_LOT_PLOT = ((-438.0, -402.0), (-197.0, -170.0))             # holds the turned building, card and neon; inside YAROL_LOT
YAROL_FACADE = (16.0, 16.0 * 1086 / 1448, 0.2, 0.15)               # card width, height, bottom over the ground, off the wall
YAROL_ROOF_EDGE = (0.4, 0.5)                                         # the roof edge's thickness, height over the roof
YAROL_NEON = (14.0, 3.5, 0.5, 0.2)    # width, height, bottom over the roof edge's top (final review M-12), off the card
# r13 決めたこと 13 (Task 11): the slum across the river (sector ``southbank``), the user's eight pictures (``cards.CARDS``,
# atlas ``slum-a``) as upright cards facing SITE_CENTRE; no tower stands there any more (``_backdrop`` leaves the boxes
# of ``slum``, ``ring-a`` and ``ring-b`` across the river out once they are generated). Three districts (x range, z
# range): Hiruko west of the west bridge, east of the forest and behind (south of) it. Ruling 16: a card's centre
# stands in its district and its quad stays there, but for Hiruko's and the behind district's cards, which may reach
# into SLUM_STRIP between them south of the south road's end; so none stands on the forest, Yarol's lot or the road.
SLUM_DISTRICTS: dict[str, tuple[tuple[float, float], tuple[float, float]]] = {
    "hiruko": ((-1480.0, -470.0), (-1200.0, -160.0)),
    "east": ((660.0, 1480.0), (-1200.0, -160.0)),
    "behind": ((-435.0, 650.0), (-1200.0, -780.0)),
}
SLUM_STRIP = ((-470.0, -435.0), (-1200.0, -780.0))
SLUM_STRIP_OF = ("hiruko", "behind")
# Task 11: the strip is 35 m wide and a card's end reaches at most 14 m (behind) or 13 m (Hiruko) into it from a centre
# in its district, so a 7 m slit or more stays open down it (the west lookout's horizon at bearings 181-184). The behind
# district's rows therefore run on across the strip to Hiruko's edge: their centres may stand in it too (reported).
SLUM_ROWS = {**SLUM_DISTRICTS, "behind": ((SLUM_STRIP[0][0], 650.0), SLUM_STRIP[1])}
SLUM_WEIGHTS = {"low-apartment": 2.0, "low-shops": 2.0, "ruin-frame": 1.0, "ruin-collapsed": 1.0, "shacks": 2.5,
                "barracks": 2.0, "container-homes": 2.0, "shack-tower": 0.6}
# Rows are arcs about SITE_CENTRE, from each district's nearest point outwards; the gap to the next row is drawn from the
# first range at the district's near side and from the second at its far side (linearly between). In a row each card's
# centre stands on the arc so far on from its neighbour's that the two cross in plan SLUM_REACH (near side, far side) of
# the narrower picture's half width from their centres: no slit between neighbours from anywhere, and rows close up and
# overlap more with distance, so the horizon has no gap.
SLUM_ROW_GAP = ((30.0, 42.0), (16.0, 24.0))
SLUM_REACH = (0.8, 0.55)
SLUM_SINK = 0.3                    # a card's picture stands this far into the ground ring at its lower end
# Ruling 16: each card backs an ``open_sky`` occluder, the part of it its neighbours leave in front (from crossing to
# crossing) up to this share of its picture's height (the shack tower narrows above its foot).
SLUM_BLOCK = {"shack-tower": 0.4}
SLUM_BLOCK_SHARE = 0.6
# r13 決めたこと 9 (Task 7): Oka Dojo (sector ``dojo``), a walled compound north-west of the temple, seen over its walls
# and from the air (not walkable). Ruling 8: a far box reaching into its lot is cut back to the lot's edge after it is
# generated (``_clear_dojo_lot``). The wall's centre lines stand 0.8 m in from the lot's west, east and north edges and
# 3 m in from its south edge, so the gate's front eave and the banners in front of the wall stay in the lot; the gate
# stands in the middle of the south wall and the wall's runs end DOJO_GATE_HALF either side of its axis, in its main
# pillars. Plans are (x0, x1), (z0, z1) in metres.
DOJO_LOT = ((-100.0, -45.0), (155.0, 212.0))
DOJO_WALL = ((-99.2, -45.8), (158.0, 211.2))
DOJO_GATE_HALF = 3.0
DOJO_COURT = 0.12                                   # the gravel courtyard's top over the ground
DOJO_HALL = ((-87.5, -57.5), (188.5, 206.5))        # the main hall's body (間口 30 m, 奥行き 18 m), facing the gate
DOJO_ANNEX = ((-97.0, -87.0), (160.0, 168.0))       # the annex's body (間口 10 m, 奥行き 8 m), facing north over the pond
DOJO_POND = ((-87.0, 177.75), (8.5, 4.6), 0.7, 24)  # centre, half axes of the shore's ellipse, stone rim's width, sides
DOJO_BRIDGE = (-88.0, 0.6)                          # the arched bridge's axis (along Z), its landings beyond the rim
DOJO_LANTERNS = ((-77.5, 164.5), (-67.5, 164.5), (-77.5, 182.0), (-67.5, 182.0))
DOJO_ROCKS = ((-64.0, 171.5, 0.9), (-57.0, 174.5, 0.7), (-60.0, 167.0, 0.8))   # garden rocks: x, z, radius
DOJO_BANNERS = ((-14.0, -7.0, 7.0, 14.0), 1.2)      # X from the gate's axis, Z in from the lot's south edge
# Ruling 8: the dojo's wall and main hall stand with the far scenery as occluders, inside the geometry of ``dojo.py``
# (test_dojo checks it): the wall's plaster (half thickness, top), the hall's body up to its head beams, and a core
# under the roof DOJO_HALL_ROOF[0] either side of the ridge, as long as the ridge, up to DOJO_HALL_ROOF[1].
DOJO_WALL_CORE = (0.2, 3.0)
DOJO_HALL_BODY, DOJO_HALL_ROOF = 5.4, (3.0, 11.5, 10.4)   # body top; roof core's half depth, half length, top
# 決めたこと 12 (Task 10; Ruling 15: about 14) the garden's trees are crossed image cards (``cards``), smaller than the
# park's: cherries of DOJO_SAKURA_H along the east and west walls and south of the pond, black pines of DOJO_PINE_H in
# the garden east of the path, south of the annex and north-west of the pond (the picture's height). Kind, x, z,
# height, yaw (near 45 degrees, so the two quads' plan bounds stay small); the foot is sunk DOJO_TREE_SINK under the
# courtyard's top.
DOJO_SAKURA_H, DOJO_PINE_H, DOJO_TREE_SINK = (8.0, 11.0), (7.0, 10.0), 0.25
DOJO_TREES = (("sakura", -50.0, 162.5, 10.0, 40.0), ("sakura", -50.0, 172.0, 9.5, 50.0),
              ("sakura", -50.0, 181.5, 10.0, 45.0), ("sakura", -50.0, 191.0, 9.0, 35.0),
              ("sakura", -50.0, 201.0, 10.0, 55.0), ("sakura", -94.8, 194.0, 9.5, 42.0),
              ("sakura", -94.8, 204.0, 10.0, 48.0), ("sakura", -82.5, 167.5, 9.0, 38.0),
              ("black-pine", -62.5, 178.0, 8.0, 44.0), ("black-pine", -58.5, 163.0, 7.5, 52.0),
              ("black-pine", -67.5, 173.0, 7.0, 36.0), ("black-pine", -57.5, 181.5, 7.0, 47.0),
              ("black-pine", -81.0, 161.0, 7.5, 41.0), ("black-pine", -94.5, 185.0, 7.0, 53.0))
# r13 決めたこと 10 (Task 8): Hanayashiki (sector ``hanayashiki``), the old amusement park east of the temple rebuilt
# as a neon amusement deck on a concrete podium in place of stage 1's wheel and coaster; backdrop (not walkable), seen
# from the air and over the precinct's east buildings. Its lot stays the far scenery's reserve (no far box is generated
# in it). The podium's three storeys step back HANA_SETBACK on the west and the south (the sides towards the site and
# the river), each step a terrace; the third storey's roof is the deck. Plans are (x0, x1), (z0, z1); heights are over
# ``ground``.
HANA_LOT = ((110.0, 210.0), (85.0, 165.0))
HANA_PODIUM = ((112.0, 209.0), (87.0, 164.0))      # the first storey; the lot's 2 m west and south of it hold the stair
HANA_STOREYS = (5.0, 9.5, 14.0)                    # tops of the three storeys (the last is the deck)
HANA_SETBACK = 3.0
# The neon tower 「花やしき」 on the deck's south-west, outside the coaster's loop: its axis, the column (over the deck,
# its radius) and the neon drum on top (radius, height). Ruling 12/14: the column is 78 m so the drum's top stands 98 m
# over the ground, where its upper half shows over the precinct's east buildings from six of the site's viewpoints
# (from the north-west of the deck a 95 m drum showed to one). HANA_FACES is the site's middle: the drum's first sign
# faces it.
HANA_TOWER = ((123.0, 104.0), 78.0, 2.0, (6.0, 6.0))
HANA_FACES = (0.0, (SITE_Z0 + SITE_Z1) / 2)
# The roller coaster: one closed loop over the deck (Ruling 14: no longer through stage 1's two coaster points), clear
# of the tower, its rails HANA_RISE over the deck; a centripetal Catmull-Rom curve through HANA_LOOP (turning on radii
# of 9.8 m and more), sampled about every HANA_STEP metres (every point of HANA_LOOP is a sample).
HANA_LOOP = ((140.0, 97.0), (170.0, 96.0), (196.0, 98.0), (204.0, 116.0), (203.0, 137.0), (195.0, 151.0),
             (178.0, 158.5), (156.0, 158.0), (139.0, 155.0), (131.0, 142.0), (130.5, 123.0), (132.5, 106.0))
HANA_RISE = (6.0, 18.0)
HANA_STEP = 2.0
# The rides inside the loop: (x, z) of the centre and the radius of the carousel, the teacups and the DISKO; the haunted
# house and the panda cars' track as plans. The coaster's supports keep clear of them (sector ``hanayashiki``).
HANA_RIDES = {"carousel": ((162.0, 126.0), 7.5), "cups": ((186.0, 118.0), 7.5), "disko": ((142.0, 110.0), 5.5)}
HANA_HAUNTED = ((139.0, 152.0), (132.0, 144.0), 7.0)      # plan and wall height; its front faces west
HANA_PANDAS = ((166.0, 186.0), (140.0, 150.0))
# r13 決めたこと 15 (Task 13): the decorations from the user's images (``cards``, atlas ``hanayashiki-deco``), all facing
# the site: the haunted house's storefront on its west wall (its picture 12 m wide, HANA_HAUNTED_OUT in front of the
# wall, past the roof's eave), a neon panda 8 m tall on the deck's west edge, and a small one on a gate over the deck's
# entrance (where the last flight's landing meets the deck), its feet HANA_GATE_UP over the deck. The pandas turn to
# the site's middle; ``hanayashiki.deco_posts`` braces them.
HANA_HAUNTED_OUT = 0.7
HANA_PANDA_BIG = ((119.8, 122.0), 8.0)             # (x, z) of the picture's middle, its height
HANA_PANDA_GATE = ((118.9, 149.65), 3.6)
HANA_GATE_UP = 3.25
# The external stairs on the west: (x0, x1) of each flight, the Z of its foot, its direction along Z (+1 north) and its
# treads. Flight k climbs from the ground (k = 0) or the terrace of storey k to the next level; a landing HANA_LANDING
# long at its top meets that level (the first storey's terrace from outside it, then the next terrace, then the deck).
HANA_FLIGHTS = (((110.3, 111.9), 141.0, 1.0, 10), ((113.3, 114.9), 152.0, -1.0, 9), ((116.2, 117.8), 141.0, 1.0, 9))
HANA_RUN, HANA_LANDING = 0.85, 2.0
# r12 (決めたこと 5): a row's next card stands this share (drawn evenly) of the two cards' half widths from the one
# before it in plan, east of it, so neighbours overlap by 35-55 %. Its depth is drawn in its band no farther from the
# one before than FOREST_ROW_DEPTH of that step (final review: small ground flowers in the bank's 18 m band).
FOREST_ROW_STEP = (0.45, 0.65)
FOREST_ROW_DEPTH = 0.9
FOREST_L4_Z = (-720.0, -680.0)
FOREST_L4_OVERLAP = 0.15           # share of a layer-4 card's angular width (from SITE_CENTRE) over the one before it
CARD_WEIGHTS = {2: {"tree": 2.0, "banyan": 2.0}}   # Ruling 2: otherwise every kind of a layer is as likely
PELICAN_HANG = (40.0, 70.0)        # Ruling 2: the pelican flower's vine hangs, its foot this high over the floor (r12)
# r12 Ruling 6: seen from SITE_CENTRE, a hanging pelican-flower's quad tops out under the layer-2 trees that cover it,
# PELICAN_UNDER (at its own distance) under the lowest of their content top edges, so no cut top of a vine shows
# against the sky (final review #1: by elevation, not by height). It is lowered first (its foot no lower than
# PELICAN_MIN_HANG over the floor), then shrunk.
PELICAN_UNDER = 10.0
PELICAN_MIN_HANG = 20.0
# r13 決めたこと 7: a hanging parachute plant of the bank row hangs from the layer-1 plants behind the bank by the same
# rule (by elevation from SITE_CENTRE's eye), its foot 8-20 m over the floor and its quad's top PARACHUTE_UNDER under
# the lowest top edge of the standing layer-1 plants that cover it (none covers it: it is left out).
PARACHUTE_HANG = (8.0, 20.0)
PARACHUTE_UNDER = 5.0
PARACHUTE_MIN_HANG = 8.0
# kind -> (foot height over the floor drawn from, the top's distance under the plants behind, the lowest foot, the layer
# of the plants it hangs from)
HANG_RULES = {"pelican-flower": (PELICAN_HANG, PELICAN_UNDER, PELICAN_MIN_HANG, 2),
              "parachute-plant": (PARACHUTE_HANG, PARACHUTE_UNDER, PARACHUTE_MIN_HANG, 1)}
# Spec 12.7: from every viewpoint a card is seen within 20 degrees of face on. Near cards well east or west of the
# site (the bank and layer 1 at |X| 105-325) would turn further than that towards the precinct's viewpoints, so a row
# card steps back (south, inside its band) until it keeps this limit, or its slot stays empty.
CARD_FACE_ON_DEG = 19.5
CARD_STEP_BACK = 0.5

# Sky traffic (Spec 5.1-2, 6.5; sector ``traffic`` flies it). r12: here so that the forest keeps clear of it.
AIR_RING_CENTRE = (0.0, -10.0)     # (x, z) of the ring round the site: its north arc runs over Z +250
AIR_CAR = "aircar"                 # B3's Meshy asset (assets/meshy/aircar/); its nose points -Z
# name, centre ("skytree" or "site"), radius, height above the centre's ground, cars, their scale and triangles,
# speed in degrees per second about +Y (positive turns +Z towards +X, so the bearing grows)
AIR_LANES = (
    ("airlane-tree-low", "skytree", 110.0, 520.0, 16, 2.0, 400, 16.0),
    ("airlane-tree-high", "skytree", 80.0, 800.0, 12, 2.0, 400, -20.0),
    ("airlane-ring-in", "site", 260.0, 100.0, 20, 1.0, 500, 5.5),
    ("airlane-ring-out", "site", 272.0, 106.0, 20, 1.0, 500, -5.3),
)
AIR_LANE_SWAY = 0.6                # a car's base sits up to this far over or under its lane's height
# r12 Rulings 3 and 5: the air lanes keep flying where they are. A card whose quad (upright: a segment in plan) would
# reach into a lane's clearance (the ring its cars sweep, AIR_LANE_MARGIN wider on every side: test_traffic's MARGIN)
# is shortened so that its quad's top stops AIR_LANE_GAP under the clearance.
AIR_LANE_MARGIN = 3.0
AIR_LANE_GAP = 0.05

# r13a (Spec 13.3 北の道路; 決めたこと 5): the avenue north of the temple, from the north road's east edge (Z 77) north-east
# to X 1,450 (the user's map), its centre line Z = AVENUE_Z0 + AVENUE_SLOPE X: an 18 m carriageway between 3 m walks whose
# kerbs stand AVENUE_KERB over it (sector ``roadway``). Far boxes on its band (AVENUE_CLEAR either side) are left out.
AVENUE_Z0, AVENUE_SLOPE = 275.0, 0.45
AVENUE_X = (BRIDGE_X[1], 1450.0)
AVENUE_HALF, AVENUE_WALK, AVENUE_KERB = 12.0, 3.0, 0.15
AVENUE_CLEAR = 14.0
AVENUE_ACROSS = math.hypot(1.0, AVENUE_SLOPE)      # Z per metre across the avenue, at a fixed X
# r13a (Spec 13.3 新宿インペリアルパーク; 決めたこと 6): the park north of the avenue, from its north walk to PARK_Z1 between
# the north road's east verge and PARK_X[1]. Far boxes inside it are left out (Ruling 3: one across its west, east or
# north edge is cut back to it). Lawn on a PARK_CELL grid, PARK_LAWN_LIFT over the ground ring and rising up to
# 2 PARK_RISE (PARK_RISE either side of its mean) in gentle waves that ease out over PARK_EASE towards the park's edges.
PARK_X = (BRIDGE_X[1] + ROAD_VERGE, 520.0)
PARK_Z1 = 1250.0
PARK_CELL = 20.0
PARK_LAWN_LIFT, PARK_RISE, PARK_EASE, PARK_WAVES = 0.15, 0.6, 40.0, 3
# The pond: its shore stands POND_SHORE_IN inside POND_X x POND_Z (so the stones on it stay inside), its radius from the
# middle of that range waving with the angle. Round it a level terrace (the lawn, then the loop path, PARK_LOOP_OFF off
# the shore) fills the apron, a rectangle on the lawn's grid lines; the terrace ramps to the lawn at the apron's edge.
# The water stands POND_DROP under the terrace; a stone bank slopes from the shore into it over POND_BANK.
POND_X, POND_Z = (-330.0, 20.0), (420.0, 760.0)
POND_SHORE_IN, POND_DROP, POND_BANK = 3.0, 0.4, 1.2
PARK_APRON = ((-378.0, 62.0), (380.0, 800.0))
PARK_PATH_W, PARK_PATH_LIFT, PARK_PATH_STEP, PARK_LOOP_OFF = 6.0, 0.1, 20.0, 10.0
PARK_PATHS = ((-408.0, 15.0), (120.0, 25.0))   # the two paths north: where they leave the avenue, their sway east-west
PARK_STONE_GAP = (18.0, 30.0)
# r13 決めたこと 12 (Task 10; Ruling 15: a lush park) the park's trees are crossed image cards (``cards``), drawn from the
# stream ``park-cards`` (Task 4's interim trees and their stream ``park-trees`` are gone). First PARK_WILLOWS willows on
# the lawn between the pond's shore and its loop path, PARK_WILLOW_IN beyond the shore along the pond's spokes, spread
# round the shore. Then the woods: discs (radius PARK_GROVE_R, each of one kind mix of PARK_GROVE_MIX, centres at least
# PARK_GROVE_APART of their two radii apart, none across the loop path) until they cover PARK_WOOD_SHARE of the lawn's
# sample points (a PARK_CELL grid off the paths and the pond); trees stand in them in clumps of PARK_CLUMP trees spread
# PARK_CLUMP_SPREAD (sigma, metres) round a point of a disc, until PARK_WOOD_TREES stand in the woods. Then lone trees
# (PARK_LONE_MIX) on the open lawn, PARK_LONE_OFF beyond every disc, PARK_CARD_TREES in all. Two trunks stand at least
# PARK_CROWN_GAP (in the woods: the crowns overlap) or PARK_LONE_GAP (a lone tree) of the sum of their pictures' half
# widths apart. A trunk keeps PARK_TRUNK_CLEAR off the paths' gravel and (but for a willow) off the loop path's outer
# edge; a card's quads end PARK_CARD_EDGE inside the park and clear of the treeline; its foot is sunk PARK_CARD_SINK.
PARK_CARD_TREES, PARK_WOOD_TREES, PARK_WILLOWS = 1200, 1100, 40
PARK_WILLOW_IN = (3.5, 6.0)
PARK_WOOD_SHARE, PARK_GROVE_R, PARK_GROVE_APART = 0.6, (45.0, 100.0), 0.8
PARK_CLUMP, PARK_CLUMP_SPREAD, PARK_LONE_OFF = (4, 9), 9.0, 15.0
PARK_GROVE_MIX: tuple[tuple[float, dict[str, float]], ...] = (     # (weight of the grove's mix, kind weights)
    (5.0, {"zelkova": 4.0, "camphor": 3.0, "ginkgo": 2.0, "momiji": 0.5}),     # the broadleaved woods
    (1.5, {"ginkgo": 5.0, "zelkova": 1.0}),
    (2.0, {"sakura": 5.0, "momiji": 1.0, "zelkova": 1.0}),                    # the cherry groves
    (1.0, {"black-pine": 5.0, "sakura": 1.0}),
    (1.0, {"momiji": 4.0, "sakura": 1.0, "camphor": 1.0}),
)
PARK_LONE_MIX = {"zelkova": 3.0, "camphor": 3.0, "ginkgo": 2.0, "sakura": 2.0, "black-pine": 1.0, "momiji": 1.0}
PARK_CROWN_GAP, PARK_LONE_GAP = 0.55, 1.1
PARK_TRUNK_CLEAR, PARK_CARD_EDGE, PARK_CARD_SINK = 3.0, 2.0, 0.3
# The treeline (決めたこと 12): ``park-treeline`` strips along the park's south edge (the avenue's north walk) and its
# north edge, drawn from the stream ``park-treeline``. Each faces SITE_CENTRE, but turns at most PARK_LINE_TURN off
# square to its edge (Ruling 15: near the south edge's ends the site lies almost along the edge), set in from the edge
# so both its ends stand PARK_LINE_IN inside the park; the next one stands PARK_LINE_STEP of its picture's width further
# along the edge. A strip that would come within PARK_TRUNK_CLEAR of a path's gravel moves on PARK_LINE_RETRY at a time
# until it is past the path (the path runs through the gap).
PARK_LINE_STEP, PARK_LINE_IN, PARK_LINE_RETRY, PARK_LINE_TURN = (0.55, 0.8), 3.0, 4.0, 30.0
# The park's rim (決めたこと 6): high-rises in PARK_RIM_COUNT slots across PARK_RIM_X close the view north over the park.
# Ruling 2: a slot whose tower would come within SKYTREE_KEEP of the Sky Tree's axis stands behind the tree instead,
# in PARK_RIM_BEHIND_Z, tall enough to top PARK_RIM_CLOSE_DEG seen from the promenade.
SKYTREE_KEEP = 160.0
PARK_RIM_X, PARK_RIM_Z, PARK_RIM_H, PARK_RIM_COUNT = (-600.0, 700.0), (1300.0, 1450.0), (60.0, 180.0), 18
PARK_RIM_BEHIND_Z = (1550.0, 1650.0)
PARK_RIM_CLOSE_DEG = 3.5
# Ruling 9 (Task 7): west of the park, between ring-b (cut back at the park's west edge by Ruling 3) and the rim's row, the
# rim goes on south as a column of PARK_RIM_WEST[2] towers over PARK_RIM_WEST's Z, their east faces on the park's side of
# PARK_RIM_WEST's X, unbroken along Z and at least as high as the line PARK_RIM_CLOSE_DEG over the promenade.
PARK_RIM_WEST = ((-600.0, -440.0), (1030.0, 1300.0), 4)


def stream(name: str) -> random.Random:
    """An independent random stream per placement group, so changing one group never reshuffles another."""
    return random.Random(f"{SEED}:{name}")


def ring_height(r: float) -> float:
    """Top of the ground ring at distance ``r`` from the origin; the water sits WATER_LIFT above it."""
    return RING_BASE + max(0.0, r - RING_FLAT) * RING_SLOPE


def polar(bearing_deg: float, distance: float) -> tuple[float, float]:
    b = math.radians(bearing_deg)
    return distance * math.sin(b), distance * math.cos(b)


def place_far(bearing_deg: float, distance: float, height: float, far_clip: float | None) -> dict[str, Any]:
    """Spec 4.2: keep the bearing; when the view distance is short, move in to 80 % of it and scale the height."""
    d = distance if far_clip is None or distance <= FAR_FRACTION * far_clip else FAR_FRACTION * far_clip
    x, z = polar(bearing_deg, d)
    return {"position": [round(x, 2), round(ring_height(d) - 0.5, 3), round(z, 2)], "bearing": bearing_deg,
            "distance": round(d, 2), "height": round(height * d / distance, 2)}


def bearing_from(origin: tuple[float, float], x: float, z: float) -> float:
    return math.degrees(math.atan2(x - origin[0], z - origin[1])) % 360.0


def view_limit(eye: tuple[float, float, float], bearing: float, half_deg: float, clear_deg: float, floor: float):
    """Height limit for a footprint (centre x, z, half size) inside the wedge of ``half_deg`` either side of
    ``bearing`` from ``eye``: it stays below ``clear_deg`` of elevation from the eye (never below ``floor``).
    None outside the wedge."""
    ux, uz = polar(bearing, 1.0)
    spread, clear = math.tan(math.radians(half_deg)), math.tan(math.radians(clear_deg))

    def limit(x: float, z: float, half: float) -> float | None:
        dx, dz = x - eye[0], z - eye[2]
        along, perp = dx * ux + dz * uz, abs(dx * uz - dz * ux)
        if along + half <= 0 or perp > max(along, 0.0) * spread + half * math.sqrt(2):
            return None
        return max(floor, eye[1] + max(along - half, 0.0) * clear)
    return limit


def corridor_limit(bearing: float):
    """Height limit for a footprint (centre x, z, half size) inside the Tokyo Tower corridor, else None."""
    return view_limit((TOWER_VIEW[0], PROMENADE_TOP + EYE, TOWER_VIEW[1]), bearing, CORRIDOR_HALF_DEG,
                      CORRIDOR_CLEAR_DEG, CORRIDOR_MIN_H)


def skytree_limit(sky: dict[str, Any], masses: list[dict[str, Any]]):
    """Height limit that keeps far buildings out of the Sky Tree's trunk above the Hozomon from V2."""
    eye = _cameras()[SKYTREE_VIEW_CAMERA]["position"]
    sx, _, sz = sky["position"]
    dist = math.hypot(sx - eye[0], sz - eye[2])
    gate = next(m for m in masses if m["id"] == "gate-hozomon")
    # The ridge runs along the middle of the mass box (16.92 deg from V2; its front edge, 17.72 deg, has no roof).
    # Measured against the hozomon sector (final review C-1): in front of the trunk the real ridge is at 16.39-16.41
    # deg and the far tops under this limit at 16.15-16.17 deg; east of the trunk's centre the hips drop to 14.1 deg,
    # where ring-a-002 already stands lower (13.8 deg). test_backdrop checks the real outline.
    roof = math.degrees(math.atan2(gate["max"][1] - eye[1], (gate["min"][2] + gate["max"][2]) / 2 - eye[2]))
    half = math.degrees(math.atan2(SKYTREE_BASE / 2 * sky["height"] / SKYTREE["height"], dist))
    return view_limit(tuple(eye), bearing_from((eye[0], eye[2]), sx, sz), half + SKYTREE_VIEW_MARGIN_DEG,
                      roof - SKYTREE_VIEW_MARGIN_DEG, 0.0)


def _box(mid: str, kind: str, x0: float, x1: float, z0: float, z1: float, y0: float, y1: float,
         **extra: Any) -> dict[str, Any]:
    return {"id": mid, "kind": kind, "min": [x0, y0, z0], "max": [x1, y1, z1], **extra}


# --------------------------------------------------------------------------- site masses


def centre_x(m: dict[str, Any]) -> float:
    return (m["min"][0] + m["max"][0]) / 2


def _site_masses() -> list[dict[str, Any]]:
    """Footprints of the walkable site. ``sector`` names the sector that builds the real mass (stage 2 on);
    until that sector exists the mass stays in ``blockout``. A ``core`` box, when given, is the occluder:
    it lies inside the real building, which is narrower than its footprint higher up."""
    g0 = GROUND_TOP
    masses = [
        _box("gate-kaminarimon", "gate", -7.5, 7.5, 8.0, 13.0, g0, g0 + 15.0, occluder=False, sector="gate",
             opening={"half_width": 2.5, "height": 8.4}, material="blockout_vermilion"),
        _box("gate-hozomon", "gate", -12.5, 12.5, 95.0, 103.0, g0, g0 + 27.0, occluder=False, sector="hozomon",
             opening={"half_width": 3.0, "height": 9.0}, material="blockout_vermilion"),
        _box("pagoda", "pagoda", -23.5, -11.5, 109.0, 121.0, g0, g0 + 53.3, occluder=False, sector="precinct"),
        _box("hondo", "hondo", -18.0, 18.0, 132.0, MASS_Z1, g0, g0 + 30.0, occluder=True, group="hondo",
             sector="hondo", core={"min": [-18.0, g0, 132.0], "max": [18.0, g0 + 10.5, MASS_Z1]}),
        _box("hondo-porch", "porch", -16.0, 16.0, 129.0, 132.0, g0, g0 + 1.5, occluder=False, group="hondo",
             sector="hondo"),
    ]
    rise = 1.5 / 6
    treads = [_box(f"hondo-step-{i}", "tread", -8.0, 8.0, 125.5 + i * (3.5 / 6), 129.0, g0, g0 + rise * (i + 1))
              for i in range(5)]
    masses.append(_box("hondo-steps", "flight", -8.0, 8.0, 125.5, 129.0, g0, g0 + rise * 5, occluder=False,
                       group="hondo", sector="hondo", treads=treads))
    porch_top = g0 + 1.5
    for side, sign in (("w", -1), ("e", 1)):           # posts of the step canopy and the porch railings
        masses.append(_box(f"hondo-post-{side}", "post", *sorted((sign * 8.3, sign * 8.9)), 125.3, 125.9, g0,
                           g0 + 9.0, occluder=False, group="hondo", sector="hondo"))
        masses.append(_box(f"hondo-rail-{side}", "rail", *sorted((sign * 8.0, sign * 16.0)), 129.0, 129.2,
                           porch_top, porch_top + 1.0, occluder=False, group="hondo", sector="hondo"))
        masses.append(_box(f"hondo-rail-{side}-end", "rail", *sorted((sign * 15.8, sign * 16.0)), 129.2, 132.0,
                           porch_top, porch_top + 1.0, occluder=False, group="hondo", sector="hondo"))
    (ox0, ox1), (oz0, oz1), oh = OFFERING_BOX       # stands on the porch, so it is in the hall's group (#87)
    masses.append(_box("offering-box", "offering", ox0, ox1, oz0, oz1, porch_top, porch_top + oh, occluder=False,
                       group="hondo", sector="props", facing=180.0))
    for side, sign in (("w", -1), ("e", 1)):
        def xs(lo: float, hi: float) -> tuple[float, float]:
            return (-hi, -lo) if sign < 0 else (lo, hi)
        for k, (z0, z1) in enumerate(ROW_SPANS, 1):
            masses.append(_box(f"shops-{side}{k}", "shop-row", *xs(*ROW_X), z0, z1, g0, g0 + 7.0, occluder=True,
                               sector="nakamise", material="blockout_vermilion"))
        back, outer = stream(f"back-{side}"), stream(f"outer-{side}")
        for k, (z0, z1) in enumerate(BACK_SPANS, 1):
            masses.append(_box(f"back-{side}{k}", "building", *xs(*BACK_X), z0, z1, g0,
                               g0 + round(back.uniform(10.0, 20.0), 1), occluder=True, sector="nakamise"))
        z = -8.0
        k = 1
        while z < 150.0 - 1e-6:
            z1 = min(150.0, z + round(outer.uniform(12.0, 22.0), 1))
            if 150.0 - z1 < 8.0:
                z1 = 150.0
            masses.append(_box(f"outer-{side}{k:02d}", "building", *xs(*OUTER_X), z, z1, g0,
                               g0 + round(outer.uniform(14.0, 30.0), 1), occluder=True, sector="nakamise"))
            z, k = z1, k + 1
        first_outer = next(m for m in masses if m["id"] == f"outer-{side}01")
        first_outer["min"][2] = PROMENADE_Z[1]      # close the strip between the street edge and the levee
        first_outer["passage"] = {"z": list(TUNNEL_PASSAGE["z"]), "height": TUNNEL_PASSAGE["height"]}   # r11 tunnel
        masses.append(_box(f"wall-{side}", "wall", *xs(18.0, 25.0), 145.0, 150.0, g0, g0 + 5.0, occluder=True,
                           sector="hondo"))
    # Stage 5: the post on the west of the plaza, clear of the levee steps, the spawn and the west back alley.
    (px0, px1), (pz0, pz1), height = KAWATO_POST
    masses.append(_box("kawato-post", "office", px0, px1, pz0, pz1, g0, g0 + height, occluder=False, sector="plaza"))
    # Stage 4b: the stand of the multilingual guide hologram on the plaza, west of the way to the gate.
    (gx0, gx1), (gz0, gz1), height = PLAZA_GUIDE
    masses.append(_box("plaza-guide-stand", "stand", gx0, gx1, gz0, gz1, g0, g0 + height, occluder=False, sector="gate"))
    return masses


def _fair_stalls() -> list[dict[str, Any]]:
    """The fair stalls of ``STALL_ROWS`` (sector ``fair``): one mass per stall, its body from the front line back."""
    out = []
    for row, front, facing, z, stalls in STALL_ROWS:
        back = -math.sin(math.radians(facing))          # x direction from a stall's front to its back
        for k, (trade, width, depth) in enumerate(stalls, 1):
            x0, x1 = sorted((front, front + back * depth))
            out.append(_box(f"stall-{row}-{k}", "stall", x0, x1, z, z + width, GROUND_TOP, GROUND_TOP + STALL_HEIGHT,
                            occluder=False, sector="fair", trade=trade, facing=facing))
            z += width + STALL_GAP
    return out


def _prop_rooms() -> list[dict[str, Any]]:
    """The rooms of ``PROP_ROOMS`` (sector ``props``): one mass per prop, its room turned to the facing."""
    out = []
    for pid, asset, (x, z), facing, (w, d, h) in PROP_ROOMS:
        b = math.radians(facing)
        hx = abs(math.cos(b)) * w / 2 + abs(math.sin(b)) * d / 2
        hz = abs(math.sin(b)) * w / 2 + abs(math.cos(b)) * d / 2
        out.append(_box(pid, "prop", round(x - hx, 3), round(x + hx, 3), round(z - hz, 3), round(z + hz, 3), GROUND_TOP,
                        round(GROUND_TOP + h, 3), occluder=False, sector="props", asset=asset, facing=facing, room=[w, d, h]))
    return out


def _precinct() -> dict[str, Any]:
    """Places in the precinct kept open for walking and for the Meshy props of stage 5."""
    return {"approach": {"min": list(APPROACH["min"]), "max": list(APPROACH["max"])},
            "spots": [{"id": sid, "center": [x, GROUND_TOP, z], "radius": r} for sid, x, z, r in SPOTS]}


def _levee() -> dict[str, Any]:
    top, (z0, z1) = PROMENADE_TOP, PROMENADE_Z
    back = STREET_EDGE_Z - STEP_TREADS * STEP_RUN       # where the flight meets the promenade
    treads = [_box(f"levee-step-{i}", "tread", *STEPS_X, back, STREET_EDGE_Z - i * STEP_RUN,
                   0.0, GROUND_TOP + (i + 1) * STEP_RISE) for i in range(STEP_TREADS)]
    end, edge = PROMENADE_END_X, LOOKOUT_RAIL_THICK
    return {
        "body": _box("levee-body", "levee", *LEVEE_X, z0, z1, 0.0, top - LEVEE_TOP_THICK),
        "top": _box("levee-top", "promenade", *LEVEE_X, z0, z1, top - LEVEE_TOP_THICK, top),
        "parapet": _box("levee-parapet", "parapet", *LEVEE_X, z0, z0 + PARAPET_THICK, top, top + PARAPET_HEIGHT),
        "treads": treads,
        # r13a (決めたこと 3): a rail closes each end of the promenade; a fence runs along its north edge outside the site.
        "lookouts": [_box(f"lookout-{s}", "lookout", *x, z0 + PARAPET_THICK, z1, top, top + FENCE_HEIGHT)
                     for s, x in (("w", (-end - edge, -end)), ("e", (end, end + edge)))],
        "fences": [_box(f"fence-n-{s}", "fence", *x, z1 - FENCE_THICK, z1, top, top + FENCE_HEIGHT)
                   for s, x in (("w", (-end, -FENCE_START_X)), ("e", (FENCE_START_X, end)))],
    }


# --------------------------------------------------------------------------- r11: roads, bridge, forest


def road_top(x: float, z: float) -> float:
    """Top of a far road's carriageway (決めたこと 4): the asphalt over the ground ring."""
    return ring_height(math.hypot(x, z)) + ROAD_TOP


def _roadway() -> dict[str, Any]:
    """Kaminarimon-dori on the site and the far roads (Spec 12.3 雷門通り, 川沿いの道路; 決めたこと 1-4)."""
    (z0, z1), cx1 = ROAD_Z, CROSSWALK_X[1]
    # r12 (decision 1): zebra stripes run parallel to the traffic (X); each is [z0, z1], spread evenly over CROSSWALK_Z.
    pitch = (CROSSWALK_Z[1] - CROSSWALK_Z[0] - CROSSWALK_BAR) / (CROSSWALK_BARS - 1)
    bars = [[round(CROSSWALK_Z[0] + i * pitch, 3), round(CROSSWALK_Z[0] + i * pitch + CROSSWALK_BAR, 3)]
            for i in range(CROSSWALK_BARS)]
    near, far = BOLLARD_X
    n = int((far - near) // BOLLARD_STEP) + 1
    bollards = sorted([s * round(near + i * BOLLARD_STEP, 3), BOLLARD_Z] for i in range(n) for s in (-1.0, 1.0))
    s0, s1, ds = STUD_X
    studs = [[s * (s0 + i * ds), ROAD_CENTRE_Z] for i in range(int((s1 - s0) // ds) + 1) for s in (-1.0, 1.0)]
    studs += [[s * (cx1 + STUD_CROSSWALK_OUT), float(z)] for s in (-1.0, 1.0)
              for z in range(math.ceil(CROSSWALK_Z[0]), math.floor(CROSSWALK_Z[1]) + 1)]
    return {
        "street": {"z": list(ROAD_Z), "x": [-OUTER_X[1], OUTER_X[1]], "top": ROAD_TOP, "kerb_top": KERB_TOP},
        "bollards": bollards,
        "crosswalk": {"x": list(CROSSWALK_X), "z": list(CROSSWALK_Z), "bars": bars},
        "stop_lines": [{"x": -STOP_LINE_X, "z": [ROAD_CENTRE_Z, z1 - EDGE_LINE_IN]},      # eastbound, the north lane
                       {"x": STOP_LINE_X, "z": [z0 + EDGE_LINE_IN, ROAD_CENTRE_Z]}],      # westbound, the south lane
        "edge_lines_z": [z1 - EDGE_LINE_IN, z0 + EDGE_LINE_IN],
        "studs": sorted(studs),
        "far": {"x": [[-FAR_ROAD_X, -OUTER_X[1]], [OUTER_X[1], FAR_ROAD_X]], "z": list(ROAD_Z),
                "north_walk": list(NORTH_WALK), "south_walk": list(SOUTH_WALK)},
        "north_road": {"x": list(BRIDGE_X), "z": list(NORTH_ROAD_Z)},
        "avenue": {"x": list(AVENUE_X), "z0": AVENUE_Z0, "slope": AVENUE_SLOPE, "half": AVENUE_HALF,
                   "walk": AVENUE_WALK, "kerb": AVENUE_KERB},
        "south_road": {"x": list(BRIDGE_X), "z": list(SOUTH_ROAD_Z)},
        "tunnels": [{"x": [-OUTER_X[1], -OUTER_X[0]], "mouth": -OUTER_X[0]},
                    {"x": [OUTER_X[0], OUTER_X[1]], "mouth": OUTER_X[0]}],
    }


def deck_top(deck: list[list[float]], z: float) -> float:
    """Top of the bridge deck at ``z`` on its polyline ``deck`` ([z, top] from north to south)."""
    for (za, ya), (zb, yb) in zip(deck, deck[1:]):
        if zb <= z <= za:
            return ya + (yb - ya) * (za - z) / (za - zb)
    raise ValueError(f"z {z} off the bridge")


def _bridge() -> dict[str, Any]:
    """The west bridge and the N◎VA army checkpoint on it (Spec 12.3 西の橋と検問所; 決めたこと 9)."""
    cx = sum(BRIDGE_X) / 2
    water = [ring_height(math.hypot(cx, z)) + WATER_LIFT for z in BRIDGE_FLAT_Z]
    deck = [[BRIDGE_Z[0], round(road_top(cx, BRIDGE_Z[0]), 3)], [BRIDGE_FLAT_Z[0], round(water[0] + BRIDGE_CLEAR, 3)],
            [BRIDGE_FLAT_Z[1], round(water[1] + BRIDGE_CLEAR, 3)], [BRIDGE_Z[1], round(road_top(cx, BRIDGE_Z[1]), 3)]]

    def pier(x0: float, x1: float, z0: float, z1: float) -> dict[str, Any]:
        foot = ring_height(math.hypot(cx, (z0 + z1) / 2)) - 0.5
        top = min(deck_top(deck, z0), deck_top(deck, z1)) - BRIDGE_DECK_DEPTH
        return {"min": [x0, round(foot, 3), z0], "max": [x1, round(top, 3), z1]}

    piers = [pier(cx - across / 2, cx + across / 2, z - along / 2, z + along / 2) for z, along, across in BRIDGE_PIERS]
    piers.append(pier(*CHECKPOINT_PIER[0], *CHECKPOINT_PIER[1]))
    (tx0, tx1), (tz0, tz1), th = CHECKPOINT_TOWER
    t0 = deck_top(deck, (tz0 + tz1) / 2)
    (kx0, kx1), (kz0, kz1), kh = CHECKPOINT_CORRIDOR
    k0 = deck_top(deck, (kz0 + kz1) / 2)
    qx, qz, gap, count = BRIDGE_QUEUE
    return {
        "x": list(BRIDGE_X), "z": list(BRIDGE_Z), "deck": deck, "piers": piers,
        "tower": {"min": [tx0, round(t0, 3), tz0], "max": [tx1, round(t0 + th, 3), tz1],
                  "gate": {"x": list(CHECKPOINT_GATE[0]), "height": CHECKPOINT_GATE[1]}},
        "corridor": {"min": [kx0, round(k0, 3), kz0], "max": [kx1, round(k0 + kh, 3), kz1]},
        "cars": [[qx, qz - i * gap, 0.0] for i in range(count)],
        "armour": [list(a) for a in BRIDGE_ARMOUR],
    }


def _card_kinds(layer: int, only: tuple[str, ...] | None = None) -> tuple[list[str], list[float]]:
    names = [k for k, v in mayoiga.KINDS.items() if layer in v.layers and (only is None or k in only)]
    return names, [CARD_WEIGHTS.get(layer, {}).get(k, 1.0) for k in names]


def _aspect(kind: str) -> float:
    """Width over height of the plant's content box in its slot (``mayoiga.content``, slot pixels)."""
    x0, y0, x1, y1 = mayoiga.content(kind)
    sw, sh = mayoiga.HERO_SLOT if mayoiga.KINDS[kind].slot == "hero" else (mayoiga.ATLAS_SIZE, mayoiga.STRIP_HEIGHT)
    return (x1 - x0) * sw / ((y1 - y0) * sh)


def _card_size(rng: random.Random, kind: str) -> tuple[float, float]:
    """Width and height (m) of the plant's content box: one side drawn from the catalogue (Spec 12.6), the other from
    the content's aspect in its slot."""
    side, lo, hi = mayoiga.KINDS[kind].size
    s, aspect = rng.uniform(lo, hi), _aspect(kind)
    return (round(s, 3), round(s / aspect, 3)) if side == "width" else (round(s * aspect, 3), round(s, 3))


def _ends(x: float, z: float, half: float) -> tuple[tuple[float, float], tuple[float, float]]:
    """A card's west and east ends in plan: it stands across the line from its centre to SITE_CENTRE."""
    yaw = math.radians(bearing_from((x, z), *SITE_CENTRE))
    ux, uz = math.cos(yaw), -math.sin(yaw)                  # along the card, eastwards for a card facing north-ish
    return (x - half * ux, z - half * uz), (x + half * ux, z + half * uz)


def _inside(x: float, z: float, half: float) -> tuple[float, float]:
    """Move a card's centre the least way that keeps both its ends inside the forest's footprint (1 cm in)."""
    for _ in range(20):
        (wx, wz), (ex, ez) = _ends(x, z, half)
        dx = max(FOREST_X[0] + 0.01 - min(wx, ex), 0.0) - max(max(wx, ex) - (FOREST_X[1] - 0.01), 0.0)
        dz = max(FOREST_Z[0] + 0.01 - min(wz, ez), 0.0) - max(max(wz, ez) - (FOREST_Z[1] - 0.01), 0.0)
        if abs(dx) < 1e-9 and abs(dz) < 1e-9:
            break
        x, z = x + dx, z + dz
    return round(x, 2), round(z, 2)


def _fit_strip(x: float, z: float, half: float) -> tuple[float, float]:
    """r12 Ruling 4: a treeline strip keeps its depth ``z`` (its band). It moves along X and its half width ``half``
    shrinks until both its ends are inside the footprint (1 cm in); returns the centre's X and the half width."""
    for _ in range(50):
        yaw = math.radians(bearing_from((x, z), *SITE_CENTRE))
        ux, uz = abs(math.cos(yaw)), abs(math.sin(yaw))
        if uz > 1e-9:
            half = min(half, (min(z - FOREST_Z[0], FOREST_Z[1] - z) - 0.01) / uz)
        if ux > 1e-9:
            half = min(half, ((FOREST_X[1] - FOREST_X[0]) / 2 - 0.01) / ux)
        dx = max(FOREST_X[0] + 0.01 - (x - half * ux), 0.0) - max(x + half * ux - (FOREST_X[1] - 0.01), 0.0)
        if abs(dx) < 1e-9:
            break
        x += dx
    return x, half


def air_lane_centre(backdrop: list[dict[str, Any]], centre: str) -> tuple[float, float, float]:
    """An air lane's axis on the ground: the Sky Tree's position, or AIR_RING_CENTRE on the site ground."""
    if centre == "skytree":
        sky = next(b for b in backdrop if b["kind"] == "skytree")
        return (sky["position"][0], sky["position"][1], sky["position"][2])
    return (AIR_RING_CENTRE[0], SITE_GROUND["max"][1], AIR_RING_CENTRE[1])


def air_car_bounds() -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """The air car's bounds at scale 1 in Resonite coordinates, from B3's ``meta.json`` (Blender's x across, y depth,
    z up; ``props.model`` reads the same file)."""
    meta = json.loads((PROJECT_ROOT / "assets" / "meshy" / AIR_CAR / "meta.json").read_text(encoding="utf-8"))
    (x0, y0, z0), (x1, y1, z1) = meta["bounds_m"]["min"], meta["bounds_m"]["max"]
    return (x0, z0, y0), (x1, z1, y1)


def _air_lanes(backdrop: list[dict[str, Any]]) -> list[tuple[float, float, float, float, float, float]]:
    """r12 Ruling 3: each air lane's clearance as (axis x, axis z, inner radius, outer radius, bottom, top): the ring
    its cars can sweep, AIR_LANE_MARGIN wider on every side. A car (``traffic.lane``) stands on the lane's radius with
    its length along the ring (nose first) and its base within AIR_LANE_SWAY of the lane's height, so its outline's
    corners stay within its half width of the radius across the ring and its half length along it."""
    lo, hi = air_car_bounds()
    out = []
    for _, centre, radius, height, _, scale, _, _ in AIR_LANES:
        cx, cy, cz = air_lane_centre(backdrop, centre)
        across, along = max(-lo[0], hi[0]) * scale, max(-lo[2], hi[2]) * scale
        m = AIR_LANE_MARGIN
        out.append((cx, cz, radius - across - m, math.hypot(radius + across, along) + m,
                    cy + height - AIR_LANE_SWAY + lo[1] * scale - m, cy + height + AIR_LANE_SWAY + hi[1] * scale + m))
    return out


def _segment_distance(p: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> float:
    """Distance in plan from the point ``p`` to the segment ``a``-``b``."""
    dx, dz = b[0] - a[0], b[1] - a[1]
    t = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / (dx * dx + dz * dz) if dx or dz else 0.0
    t = min(max(t, 0.0), 1.0)
    return math.hypot(a[0] + t * dx - p[0], a[1] + t * dz - p[1])


def _in_lane(ends: tuple[tuple[float, float], tuple[float, float]], y0: float, y1: float,
             lane: tuple[float, ...]) -> bool:
    """r12 Ruling 5: whether an upright quad (its ends in plan, its bottom and top) reaches into the clearance ``lane``
    (``_air_lanes``): its distances from the lane's axis run from the nearest point of its segment to its farther end
    (test_traffic tests a flat upright part the same way)."""
    ax, az, r1, r2, ly1, ly2 = lane
    if y1 < ly1 or y0 > ly2:
        return False
    far = max(math.hypot(x - ax, z - az) for x, z in ends)
    return _segment_distance((ax, az), *ends) <= r2 and far >= r1


def _card_foot(card: dict[str, Any]) -> float:
    """The highest the foot of a card's content may stand once the sector builds it: on the bank it stands in the mud
    (Ruling 19, ``forest.card_bottom``), whose top is at most FOREST_BANK_RISE over the water at a mud vertex one cell
    away at most; a hanging card keeps its bottom."""
    (x0, x1), (z0, z1) = FOREST_X, FOREST_BANK_Z
    x, z = card["x"], card["z"]
    if card["kind"] in mayoiga.HANGING or not (x0 <= x <= x1 and z0 <= z <= z1):
        return card["bottom"]
    water = ring_height(math.hypot(x, z) + math.hypot(*FOREST_BANK_CELL)) + WATER_LIFT
    return max(card["bottom"], water + FOREST_BANK_RISE - CARD_SINK)


def _in_yarol_lot(ends: tuple[tuple[float, float], tuple[float, float]]) -> bool:
    """Whether a card's segment in plan (its quad's ends) touches YAROL_LOT (``_clip``)."""
    return _clip(ends, YAROL_LOT) is not None


def _turn(x: float, z: float, views: list[list[float]]) -> float:
    """The widest angle (degrees) between a card's facing (towards SITE_CENTRE) and a viewpoint, seen from the card."""
    yaw = bearing_from((x, z), *SITE_CENTRE)
    return max(abs((bearing_from((x, z), vx, vz) - yaw + 180.0) % 360.0 - 180.0) for vx, _, vz in views)


def _angle(x: float, z: float) -> float:
    """Angle (radians) of a point seen from SITE_CENTRE, from due south, positive to the east."""
    return math.atan2(x - SITE_CENTRE[0], SITE_CENTRE[1] - z)


FOREST_L4_BLOCK = 0.6              # Ruling 3: a layer-4 card blocks the sight over this share of its content height


def _forest_occluders(cards: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Ruling 3: one box ``forest-l4-<n>`` per layer-4 card, the lower FOREST_L4_BLOCK of its content turned to its
    yaw (the box is the axis-aligned hull of that slab, so its depth along X/Z is what the card's yaw leaves). r13
    Ruling 16: the forest stands under open sky (``open_sky``, see ``sightline_failures``)."""
    out = []
    for c in cards:
        if c["layer"] != 4:
            continue
        a = math.radians(c["yaw"])
        ex, ez = abs(math.cos(a)) * c["width"] / 2, abs(math.sin(a)) * c["width"] / 2
        out.append({"id": c["id"], "min": [round(c["x"] - ex, 3), c["bottom"], round(c["z"] - ez, 3)],
                    "max": [round(c["x"] + ex, 3), round(c["bottom"] + FOREST_L4_BLOCK * c["height"], 3),
                            round(c["z"] + ez, 3)], "open_sky": True})
    return out


def _forest(backdrop: list[dict[str, Any]]) -> dict[str, Any]:
    """The Mayoigamori cards (Spec 12.3 マヨイガモリ, 12.6; 決めたこと 10, Rulings 2 and 8; r12 決めたこと 5, Rulings 3 to 7), all
    drawn from the stream ``forest``. Layers 1 to 3 are the rows of FOREST_ROWS (``row`` is the row's name), each
    laid west to east: its first card's west end on the footprint's west edge, each next card FOREST_ROW_STEP of the
    two half widths from the one before in plan, east of it (so they overlap; FOREST_ROW_DEPTH keeps their depths
    close enough), its last card the one whose east end reaches the east edge. A card is left out unless every
    viewpoint sees it face on, at the back of its band at the latest (its slot keeps its place in the row). No card
    has the kind of its neighbour in its row (r12 Ruling 1). Layer 4 (``row`` "l4") lays treeline cards side by
    side, each over the one before it as seen from SITE_CENTRE, from the footprint's west edge to its east edge. A
    treeline strip keeps its depth in its band and shrinks to fit the footprint (Ruling 4); a card whose quad would
    reach into an air lane's clearance is shortened under it (Rulings 3 and 5); a hanging pelican-flower is lowered,
    then shrunk, under the layer-2 trees behind it (Ruling 6: the trees' rows are laid first). A card that shrinks
    is placed again at its new size, so it still overlaps the card before it."""
    rng, cards, views = stream("forest"), [], _viewpoints()
    lanes = _air_lanes(backdrop)
    caps_of: dict[int, list[tuple[float, float, float, float]]] = {1: [], 2: []}   # the layer's plants a vine hangs from:
    # (west angle, east angle, top, distance); layer 2 holds all its trees, layer 1 the standing plants that were kept
    sx, sz = SITE_CENTRE
    eye = GROUND_TOP + EYE                           # the eye at SITE_CENTRE

    def pick(layer: int, avoid: set[str | None], only: tuple[str, ...] | None = None, r: random.Random = rng,
             weights: dict[str, float] | None = None) -> str:
        names, ws = _card_kinds(layer, only)
        if weights is not None:
            ws = [weights.get(k, 1.0) for k in names]
        keep = [i for i, k in enumerate(names) if k not in avoid]
        return r.choices([names[i] for i in keep], [ws[i] for i in keep])[0]

    def face_on(centre: Callable[[float, float], float], z: float, half: float,
                band: tuple[float, float]) -> tuple[float, float] | None:
        """The card, its centre where ``centre(half, z)`` puts it, kept inside the footprint and stepped back (south,
        inside its band) until every viewpoint sees it within CARD_FACE_ON_DEG of face on (Spec 12.7); None if not
        even the back of its band does."""
        while True:
            cx, cz = _inside(centre(half, z), z, half)
            if _turn(cx, cz, views) <= CARD_FACE_ON_DEG:
                return cx, cz
            if z <= band[0]:
                return None
            z = max(z - CARD_STEP_BACK, band[0])

    def west_edge(half: float, z: float) -> float:
        """The centre's X that puts the west end of a card at depth ``z`` on the footprint's west edge."""
        x = FOREST_X[0]
        for _ in range(8):
            x = FOREST_X[0] + 0.01 + half * math.cos(math.radians(bearing_from((x, z), *SITE_CENTRE)))
        return x

    def after(x: float, z: float, half: float, g: float, hw: float, zz: float) -> float:
        """The centre's X of a row's card ``hw`` half wide at depth ``zz`` that stands ``g`` of the two half widths
        from the slot before it (at ``x``, ``z``, ``half`` wide) in plan, east of it."""
        return x + math.sqrt(max((g * (half + hw)) ** 2 - (zz - z) ** 2, 0.0))

    def over(edge: float, hw: float, z: float) -> float:
        """Layer 4: the centre's X at depth ``z`` that puts the west end of a card ``hw`` half wide FOREST_L4_OVERLAP
        of its own angular width over the angle ``edge`` (from SITE_CENTRE) of the east end of the card before it."""
        phi = edge
        for _ in range(6):
            phi = edge + math.atan2(hw, (sz - z) / math.cos(phi)) * (1.0 - 2.0 * FOREST_L4_OVERLAP)
        return sx + (sz - z) * math.tan(phi)

    def make(layer: int, row: str, kind: str, x: float, z: float, w: float, h: float, hang: float | None,
             mirror: bool) -> dict[str, Any]:
        x, z = round(x, 2), round(z, 2)
        ground = ring_height(math.hypot(x, z)) + FOREST_GROUND_LIFT
        bottom = ground + hang if hang is not None else ground - CARD_SINK
        return {"id": "", "kind": kind, "layer": layer, "row": row, "x": x, "z": z,
                "yaw": round(bearing_from((x, z), *SITE_CENTRE), 4), "width": round(w, 3), "height": round(h, 3),
                "bottom": round(bottom, 3), "mirror": mirror}

    def span(card: dict[str, Any]) -> tuple[float, float]:
        """The card's content seen from SITE_CENTRE: the angles of its west and east ends."""
        (wx, wz), (ex, ez) = _ends(card["x"], card["z"], card["width"] / 2)
        return _angle(wx, wz), _angle(ex, ez)

    def lane_scale(card: dict[str, Any]) -> float:
        """Rulings 3 and 5: 1, or the scale about the card's foot that brings the top of its quad (standing on the
        bank's mud at the highest there) AIR_LANE_GAP under the clearance of every lane the quad reaches into."""
        foot = _card_foot(card)
        *ends, y0, y1 = mayoiga.quad(card, foot)
        scale = 1.0
        for lane in lanes:
            if _in_lane(ends, y0, y1, lane):
                if lane[4] - AIR_LANE_GAP <= foot:
                    raise RuntimeError(f"forest card {card['kind']} at {card['x']}, {card['z']} hangs in an air lane")
                scale = min(scale, (lane[4] - AIR_LANE_GAP - foot) / (y1 - foot))
        return scale

    def under_trees(card: dict[str, Any]) -> float | None:
        """Ruling 6: the highest a hanging card's quad may top out, HANG_RULES' distance under the lowest top edge of
        the plants it hangs from (a pelican flower: the layer-2 trees, a parachute plant: the standing layer-1 plants,
        r13) that cover it as seen from SITE_CENTRE; None if none does. A plant's top edge at the height T and (its far
        end's) distance D hides up to eye + (T - eye) d / D at the card's distance d."""
        _, under, _, layer = HANG_RULES[card["kind"]]
        west, east = span(card)
        d = math.hypot(card["x"] - sx, card["z"] - sz)
        caps = [eye + (top - eye) * d / far for a, b, top, far in caps_of[layer] if a < east and b > west]
        return min(caps) - under if caps else None

    def place(layer: int, row: str, kind: str, size: tuple[float, float], z: float, band: tuple[float, float],
              hang: float | None, mirror: bool, centre: Callable[[float, float], float]) -> dict[str, Any] | None:
        """The card of the drawn ``size`` at depth ``z``, its centre where ``centre(half width, z)`` puts it. A strip
        keeps its depth and shrinks to fit the footprint (Ruling 4), any other card steps back for the face-on rule;
        then a card that reaches into an air lane shrinks (Rulings 3, 5), a hanging card over the trees behind it is
        lowered and then shrinks (Ruling 6), and a card that shrank is placed again. None unless every viewpoint sees
        it face on."""
        def fits(s: float) -> bool:
            """Whether the strip at ``s`` times its size, placed where ``centre`` puts it, fits the footprint."""
            return _fit_strip(centre(s * w / 2, z), z, s * w / 2)[1] >= s * w / 2 - 1e-3

        w, h = size
        for _ in range(32):
            shrunk = False
            if layer >= 3:
                if not fits(1.0):               # the largest scale whose strip, placed again, fits (to 1 mm)
                    lo, hi = 0.0, 1.0
                    for _ in range(40):
                        lo, hi = ((lo + hi) / 2, hi) if fits((lo + hi) / 2) else (lo, (lo + hi) / 2)
                    w, h, shrunk = w * lo, h * lo, True
                x, half = _fit_strip(centre(w / 2, z), z, w / 2)
                w, h = 2 * half, h * 2 * half / w
                spot = (x, z) if _turn(x, z, views) <= CARD_FACE_ON_DEG else None
            else:
                spot = face_on(centre, z, w / 2, band)
            if spot is None:
                return None
            card = make(layer, row, kind, *spot, w, h, hang, mirror)
            scale = lane_scale(card)
            limit = under_trees(card) if hang is not None and scale >= 1.0 else None
            if limit is None and kind == "parachute-plant":
                return None                     # r13: nothing to hang from behind it
            if limit is not None:
                top = mayoiga.quad(card, card["bottom"])[3]
                if top > limit - AIR_LANE_GAP / 2:
                    lower = min(top - (limit - AIR_LANE_GAP), hang - HANG_RULES[kind][2])
                    if lower > 1e-3:
                        hang -= lower
                        continue
                    if limit - AIR_LANE_GAP <= card["bottom"]:
                        raise RuntimeError(f"forest card {kind} at {card['x']}, {card['z']} hangs over the trees")
                    scale = (limit - AIR_LANE_GAP - card["bottom"]) / (top - card["bottom"])
            if scale >= 1.0 and not shrunk:
                return card
            w, h = w * scale, h * scale
        raise RuntimeError(f"forest card {kind} in row {row} does not settle")

    def add(card: dict[str, Any]) -> None:
        layer = card["layer"]
        cards.append(dict(card, id=f"forest-l{layer}-{sum(c['layer'] == layer for c in cards):03d}"))

    def note(card: dict[str, Any]) -> None:
        """Remember a placed card of layer 2, or a standing one of layer 1, as something a vine may hang from."""
        layer = card["layer"]
        if layer in caps_of and card["kind"] not in mayoiga.HANGING:
            far = max(math.hypot(x - sx, z - sz) for x, z in _ends(card["x"], card["z"], card["width"] / 2))
            caps_of[layer].append((*span(card), card["bottom"] + card["height"], far))

    def lay(name: str, layer: int, band: tuple[float, float], r: random.Random, choose: Callable[[set[str | None]], str],
            keep: bool) -> None:
        """One row, west to east, drawn from ``r``; ``keep`` False runs its draws and drops its cards (the r12 bank
        row, see BANK_PLANTS). A kept card whose quad reaches into YAROL_LOT is dropped too, after the row has taken it
        as placed (so the cards after it do not move)."""
        x, z0, half, last, placed = None, 0.0, 0.0, None, None   # the slot before (x, z, half width), the card before
        for _ in range(256):
            kind = choose({last})
            size = _card_size(r, kind)
            if x is None:
                centre, z = west_edge, r.uniform(*band)
            else:
                g = r.uniform(*FOREST_ROW_STEP)
                reach = FOREST_ROW_DEPTH * g * (half + size[0] / 2)
                lo, hi = max(band[0], z0 - reach), min(band[1], z0 + reach)
                u = r.random()
                z = lo + u * (hi - lo) if lo < hi else min(max(z0, band[0]), band[1])
                centre = partial(after, x, z0, half, g)
            hang = r.uniform(*HANG_RULES[kind][0]) if kind in HANG_RULES else None
            card = place(layer, name, kind, size, z, band, hang, r.random() < 0.5, centre)
            if card is not None and placed is not None and card["x"] <= placed:
                break                          # pulled back off the east edge west of the card before: that one ends
            if card is not None:
                if layer == 2:
                    note(card)
                if keep and not _in_yarol_lot(mayoiga.quad(card, card["bottom"])[:2]):
                    add(card)
                    if layer == 1 and name != "bank":       # the bank's own cards are low; vines hang from the plants behind
                        note(card)
                last, placed, x, z0, half = kind, card["x"], card["x"], card["z"], card["width"] / 2
                end = _ends(card["x"], card["z"], half)[1][0]
            else:
                x, z0, half = centre(size[0] / 2, z), z, size[0] / 2
                end = _ends(x, z, half)[1][0]
            if end >= FOREST_X[1] - 0.02:
                break
        else:
            raise RuntimeError(f"forest row {name} never reached the footprint's east edge")

    # Ruling 6: the trees' rows first, so a hanging pelican-flower in layer 1 can be fitted under them.
    for name in sorted(FOREST_ROWS, key=lambda n: FOREST_ROWS[n][0] != 2):
        layer, band, only = FOREST_ROWS[name]
        lay(name, layer, band, rng, lambda avoid, layer=layer, only=only: pick(layer, avoid, only), name != "bank")

    # r13: the bank's own row, from its own stream, once layer 1 stands (the parachute plants hang from it).
    bank_rng = stream("forest-bank-row")
    lay("bank", BANK_ROW[0], BANK_ROW[1], bank_rng,
        lambda avoid: pick(1, avoid, BANK_ROW[2], bank_rng, BANK_WEIGHTS), True)

    # Layer 4: the first card's west end stands on the footprint's west edge; each next card stands across the line
    # from SITE_CENTRE at the angle that puts its west end FOREST_L4_OVERLAP of its own angular width over the east
    # end of the card before it; the card that reaches the east edge is the last.
    edge, last = None, None
    for _ in range(64):
        last = pick(4, {last})
        size = _card_size(rng, last)
        z = rng.uniform(*FOREST_L4_Z)
        centre = west_edge if edge is None else partial(over, edge)
        card = place(4, "l4", last, size, z, FOREST_L4_Z, None, rng.random() < 0.5, centre)
        if card is None:
            raise RuntimeError(f"layer-4 card at {centre(size[0] / 2, z)}, {z} is not seen face on")
        add(card)
        _, (ex, ez) = _ends(card["x"], card["z"], card["width"] / 2)
        if ex >= FOREST_X[1] - 0.02:
            break
        edge = _angle(ex, ez)
    else:
        raise RuntimeError("layer-4 cards never reached the footprint's east edge")

    return {"footprint": {"x": list(FOREST_X), "z": list(FOREST_Z)}, "centre": list(SITE_CENTRE), "cards": cards,
            "bank": {"x": list(FOREST_X), "z": list(FOREST_BANK_Z)}}


# --------------------------------------------------------------------------- backdrop


def _in_river(z0: float, z1: float) -> bool:
    return z1 > RIVER_Z[0] - 10.0 and z0 < RIVER_Z[1] + 10.0


def _clear_of(x: float, z: float, keepouts: list[tuple[float, float, float]]) -> bool:
    return all(math.hypot(x - kx, z - kz) > r for kx, kz, r in keepouts)


def _ring(name: str, radius: float, count: int, width: float, heights: tuple[float, float],
          keepouts: list[tuple[float, float, float]], limit) -> list[dict[str, Any]]:
    rng, boxes = stream(name), []
    for i in range(count):
        b = 360.0 * i / count + rng.uniform(-0.6, 0.6)
        r = radius + rng.uniform(-40.0, 40.0)
        x, z = polar(b, r)
        w = width * rng.uniform(0.9, 1.2)
        d = width * rng.uniform(0.6, 1.0)
        if _in_river(z - d / 2, z + d / 2) or not _clear_of(x, z, keepouts):
            continue
        if limit(x, z, max(w, d) / 2) is not None:
            continue
        y0 = ring_height(r) - 0.5
        boxes.append(_box(f"{name}-{i:03d}", "building", x - w / 2, x + w / 2, z - d / 2, z + d / 2,
                          y0, y0 + round(rng.uniform(*heights), 1), occluder=True))
    return boxes


def _grid(name: str, x_range: tuple[float, float], z_range: tuple[float, float], cell: float,
          size: tuple[float, float], heights: tuple[float, float], skip, limit=None) -> list[dict[str, Any]]:
    rng, boxes = stream(name), []
    nx = int((x_range[1] - x_range[0]) // cell)
    nz = int((z_range[1] - z_range[0]) // cell)
    for i in range(nx):
        for j in range(nz):
            cx = x_range[0] + (i + 0.5) * cell + rng.uniform(-2.0, 2.0)
            cz = z_range[0] + (j + 0.5) * cell + rng.uniform(-2.0, 2.0)
            w, d, h = rng.uniform(*size), rng.uniform(*size), rng.uniform(*heights)
            if skip(cx, cz, max(w, d) / 2):
                continue
            cap = limit(cx, cz, max(w, d) / 2) if limit else None
            if cap is not None:
                h = min(h, cap)
            y0 = ring_height(math.hypot(cx, cz)) - 0.5
            boxes.append(_box(f"{name}-{i:02d}-{j:02d}", "building", cx - w / 2, cx + w / 2, cz - d / 2, cz + d / 2,
                              y0, y0 + round(h, 1), occluder=True))
    return boxes


def _plan_overlap(a: dict[str, Any], b: dict[str, Any]) -> tuple[float, float] | None:
    """How far two boxes overlap along X and Z in plan, or None when they do not."""
    px = min(a["max"][0], b["max"][0]) - max(a["min"][0], b["min"][0])
    pz = min(a["max"][2], b["max"][2]) - max(a["min"][2], b["min"][2])
    return (px, pz) if px > 1e-6 and pz > 1e-6 else None


def _on_disc(b: dict[str, Any], disc: tuple[float, float, float]) -> bool:
    cx, cz, r = disc
    nx = min(max(cx, b["min"][0]), b["max"][0])
    nz = min(max(cz, b["min"][2]), b["max"][2])
    return math.hypot(nx - cx, nz - cz) < r


def _settle(groups: dict[str, list[dict[str, Any]]]) -> None:
    """Resolve plan overlaps between far boxes group by group in ``FAR_PRIORITY`` (in place): a box is cut back
    to the face of each box placed before it, along the axis of the smaller overlap, or left out. No random number is
    drawn, so every group keeps its stream. (r13a final review M-6: the r12 interim park's disc no longer clears boxes;
    the new park clears its own ground after settling, ``_clear_avenue_and_park``.)"""
    placed: list[dict[str, Any]] = []
    for name in FAR_PRIORITY:
        kept = []
        for b in groups[name]:
            size = [b["max"][k] - b["min"][k] for k in range(3)]
            keep = True
            for a in placed:
                hit = _plan_overlap(a, b)
                if hit is None:
                    continue
                k = 0 if hit[0] <= hit[1] else 2
                if b["min"][k] + b["max"][k] < a["min"][k] + a["max"][k]:
                    lo, hi = b["min"][k], a["min"][k]
                else:
                    lo, hi = a["max"][k], b["max"][k]
                if hi - lo < max(FAR_KEEP * size[k], FAR_MIN_SIDE):
                    keep = False
                    break
                b["min"][k], b["max"][k] = lo, hi
            if keep:
                kept.append(b)
                placed.append(b)
        groups[name][:] = kept


def _cap(groups: dict[str, list[dict[str, Any]]], limits) -> None:
    """Lower far boxes into the view limits; ``headroom`` records how high roof fittings may rise above a box
    that stands in a view wedge (none elsewhere)."""
    for boxes in groups.values():
        for b in boxes:
            x, z = (b["min"][0] + b["max"][0]) / 2, (b["min"][2] + b["max"][2]) / 2
            half = max(b["max"][0] - b["min"][0], b["max"][2] - b["min"][2]) / 2
            caps = [c for f in limits if (c := f(x, z, half)) is not None]
            if caps:
                b["max"][1] = min(b["max"][1], math.floor(min(caps) * 10) / 10)
                b["headroom"] = round(max(min(caps) - b["max"][1], 0.0), 2)


def _drop_inside(boxes: list[dict[str, Any]], x: tuple[float, float], z: tuple[float, float]) -> list[dict[str, Any]]:
    """The boxes that keep off the rectangle ``x`` by ``z`` in plan (touching it is keeping off)."""
    return [b for b in boxes
            if b["max"][0] <= x[0] or b["min"][0] >= x[1] or b["max"][2] <= z[0] or b["min"][2] >= z[1]]


def _trim(b: dict[str, Any], k: int, lo: float, hi: float) -> bool:
    """Cut ``b`` to ``lo``..``hi`` along axis ``k`` (in place), unless less than FAR_KEEP of it or FAR_MIN_SIDE metres
    would remain (as ``_settle`` does); False when it is to be left out."""
    if hi - lo < max(FAR_KEEP * (b["max"][k] - b["min"][k]), FAR_MIN_SIDE):
        return False
    b["min"][k], b["max"][k] = lo, hi
    return True


def _clear_x_strip(boxes: list[dict[str, Any]], x0: float, x1: float, z0: float, z1: float) -> list[dict[str, Any]]:
    """Keep the strip ``x0``..``x1`` by ``z0``..``z1`` clear: a box on it is cut back to the strip's side nearer its
    centre, or left out."""
    out = []
    for b in boxes:
        if b["max"][0] <= x0 or b["min"][0] >= x1 or b["max"][2] <= z0 or b["min"][2] >= z1:
            out.append(b)
        elif _trim(b, 0, *((b["min"][0], x0) if b["min"][0] + b["max"][0] < x0 + x1 else (x1, b["max"][0]))):
            out.append(b)
    return out


def _cut_front(boxes: list[dict[str, Any]], z_min: float) -> list[dict[str, Any]]:
    """Cut the front (south end) of every box back to ``z_min``, or leave it out."""
    return [b for b in boxes if b["min"][2] >= z_min or _trim(b, 2, z_min, b["max"][2])]


def _far_box(bid: str, x0: float, x1: float, z0: float, z1: float, height: float) -> dict[str, Any]:
    y0 = ring_height(math.hypot((x0 + x1) / 2, (z0 + z1) / 2)) - 0.5
    return _box(bid, "building", x0, x1, z0, z1, y0, y0 + round(height, 1), occluder=True)


def _frontage(name: str, rng: random.Random, axis: int, span: tuple[float, float], front: float, out: float,
              gaps: tuple[tuple[float, float], ...] = ()) -> list[dict[str, Any]]:
    """r11 (決めたこと 6): mid-rise blocks in a row along ``axis`` (0 X, 2 Z) over ``span``, their fronts on the line
    ``front`` of the other axis and their depth running ``out`` (+1 or -1) from it; none across a span of ``gaps``."""
    boxes, a = [], span[0]
    while True:
        a += rng.uniform(2.0, 6.0)
        width, depth, height = rng.uniform(18.0, 30.0), rng.uniform(16.0, 26.0), rng.uniform(12.0, 40.0)
        if a + width > span[1]:
            return boxes
        lo, hi, a = a, a + width, a + width
        if any(lo < g1 and g0 < hi for g0, g1 in gaps):
            continue
        f0, f1 = sorted((front, front + out * depth))
        x0, x1, z0, z1 = (lo, hi, f0, f1) if axis == 0 else (f0, f1, lo, hi)
        boxes.append(_far_box(f"{name}-{len(boxes):03d}", x0, x1, z0, z1, height))


def _river_ends() -> list[dict[str, Any]]:
    """r11 (Spec 12.3 東西の見通し; 決めたこと 7): two columns of high-rises across the river band at each end of the
    riverside road. The front column runs unbroken along Z, so no view slips past them along the river."""
    rng, boxes = stream("river-ends"), []
    (x0, x1), (z0, z1) = RIVER_ENDS_X, RIVER_ENDS_Z
    for side, sign in (("w", -1.0), ("e", 1.0)):
        z, k = z0, 0
        while z < z1 - 1e-6:
            end = min(z1, z + rng.uniform(28.0, 48.0))
            if z1 - end < 15.0:
                end = z1
            split = x0 + rng.uniform(50.0, 75.0)
            back = split + rng.uniform(4.0, 10.0)
            for a, b, heights in ((x0, split, (100.0, 220.0)), (back, x1, (120.0, 260.0))):
                lo, hi = sorted((sign * a, sign * b))
                boxes.append(_far_box(f"river-end-{side}{k:02d}", lo, hi, z, end, rng.uniform(*heights)))
                k += 1
            z = end
    return boxes


# --------------------------------------------------------------------------- r13a: the avenue and the park


def avenue_z(x: float) -> float:
    """Z of the avenue's centre line at ``x`` (決めたこと 5)."""
    return AVENUE_Z0 + AVENUE_SLOPE * x


def avenue_band(half: float) -> list[tuple[float, float]]:
    """The avenue's band ``half`` metres either side of its centre line in plan, its ends square to X (the west end
    meets the north road's east edge)."""
    (x0, x1), dz = AVENUE_X, half * AVENUE_ACROSS
    return [(x0, avenue_z(x0) - dz), (x1, avenue_z(x1) - dz), (x1, avenue_z(x1) + dz), (x0, avenue_z(x0) + dz)]


def park_edge_z(x: float) -> float:
    """Z of the park's south edge at ``x``: the outer edge of the avenue's north walk."""
    return avenue_z(x) + AVENUE_HALF * AVENUE_ACROSS


def park_polygon() -> list[tuple[float, float]]:
    """The park in plan, counter-clockwise seen from above."""
    x0, x1 = PARK_X
    return [(x0, park_edge_z(x0)), (x1, park_edge_z(x1)), (x1, PARK_Z1), (x0, PARK_Z1)]


def park_grid() -> tuple[list[float], list[float]]:
    """The lawn's grid lines along X and Z, PARK_CELL apart; the last cell of each runs short to the park's edge."""
    x0, x1 = PARK_X
    xs = [x0 + PARK_CELL * i for i in range(int((x1 - x0) // PARK_CELL) + 1)]
    z0 = math.floor(park_edge_z(x0) / PARK_CELL) * PARK_CELL
    zs = [z0 + PARK_CELL * j for j in range(int((PARK_Z1 - z0) // PARK_CELL) + 1)]
    return xs + [x1] * (xs[-1] < x1 - 1e-6), zs + [PARK_Z1] * (zs[-1] < PARK_Z1 - 1e-6)


def _in_plan(b: dict[str, Any], poly: list[tuple[float, float]]) -> bool:
    """Does box ``b`` overlap the convex polygon ``poly`` in plan (separating axes; touching is not overlapping)?"""
    rect = [(b["min"][0], b["min"][2]), (b["max"][0], b["min"][2]), (b["max"][0], b["max"][2]),
            (b["min"][0], b["max"][2])]
    for p in (poly, rect):
        for (x0, z0), (x1, z1) in zip(p, p[1:] + p[:1]):
            n = (z1 - z0, x0 - x1)
            a, c = [n[0] * x + n[1] * z for x, z in poly], [n[0] * x + n[1] * z for x, z in rect]
            if max(a) <= min(c) + 1e-6 or max(c) <= min(a) + 1e-6:
                return False
    return True


def _clear_dojo_lot(boxes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Ruling 8 (決めたこと 9): a far box reaching into Oka Dojo's lot is cut back to the lot's edge on its centre's side
    (as Ruling 3 at the park's edges: ``_trim`` keeps it or leaves it out), or left out when its centre stands in the lot.
    Applied after the boxes are generated, so every stream keeps its draws."""
    (x0, x1), (z0, z1) = DOJO_LOT
    out = []
    for b in boxes:
        if b["max"][0] <= x0 or b["min"][0] >= x1 or b["max"][2] <= z0 or b["min"][2] >= z1:
            out.append(b)
            continue
        cx, cz = (b["min"][0] + b["max"][0]) / 2, (b["min"][2] + b["max"][2]) / 2
        if cx < x0:
            cut = _trim(b, 0, b["min"][0], x0)
        elif cx > x1:
            cut = _trim(b, 0, x1, b["max"][0])
        elif cz < z0:
            cut = _trim(b, 2, b["min"][2], z0)
        elif cz > z1:
            cut = _trim(b, 2, z1, b["max"][2])
        else:
            cut = False
        if cut:
            out.append(b)
    return out


def _clear_avenue_and_park(boxes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """決めたこと 5, 6: leave out the far boxes on the avenue's band and those in the park; Ruling 3: a box whose
    centre stands beyond the park's west, east or north edge is cut back to that edge instead (or left out, as _trim
    decides)."""
    band, park = avenue_band(AVENUE_CLEAR), park_polygon()
    out = []
    for b in boxes:
        if _in_plan(b, band):
            continue
        if _in_plan(b, park):
            cx, cz = (b["min"][0] + b["max"][0]) / 2, (b["min"][2] + b["max"][2]) / 2
            if cx < PARK_X[0]:
                cut = _trim(b, 0, b["min"][0], PARK_X[0])
            elif cx > PARK_X[1]:
                cut = _trim(b, 0, PARK_X[1], b["max"][0])
            elif cz > PARK_Z1:
                cut = _trim(b, 2, PARK_Z1, b["max"][2])
            else:
                cut = False
            if not cut or _in_plan(b, park):
                continue
        out.append(b)
    return out


def _west_infill(limit) -> list[dict[str, Any]]:
    """Ruling 20: the low blocks of WEST_INFILL (stream ``west-infill``), off the north road and its verge; ``limit``
    (the Tokyo Tower corridor's) lowers those in its wedge. The park, the avenue and the boxes placed before them cut
    them back afterwards (``_settle``, ``_clear_avenue_and_park``)."""
    road_x, road_z = BRIDGE_X[0] - ROAD_VERGE, NORTH_ROAD_Z[1] + ROAD_VERGE

    def skip(x: float, z: float, half: float) -> bool:
        return x + half > road_x and z - half < road_z

    return _grid("west-infill", *WEST_INFILL, WEST_INFILL_CELL, WEST_INFILL_SIZE, WEST_INFILL_H, skip, limit)


def _park_rim(sky: dict[str, Any], keepouts: list[tuple[float, float, float]]) -> list[dict[str, Any]]:
    """決めたこと 6: high-rises along the park's north edge, one in each of PARK_RIM_COUNT slots across PARK_RIM_X and
    wider than its slot, on a stream of their own. Ruling 2: a tower that would come within SKYTREE_KEEP of the Sky
    Tree's axis stands behind the tree, in PARK_RIM_BEHIND_Z, at least as high as the line PARK_RIM_CLOSE_DEG over the
    eye on the promenade's river edge. Where two neighbours meet in plan, the eastern one steps back to the western
    one's east face. Ruling 9: then the column west of the park (``_park_rim_west``), drawn after the row."""
    rng, boxes = stream("park-rim"), []
    (x0, x1), (z0, z1), (b0, b1) = PARK_RIM_X, PARK_RIM_Z, PARK_RIM_BEHIND_Z
    keep = (sky["position"][0], sky["position"][2], SKYTREE_KEEP)
    slot, rise = (x1 - x0) / PARK_RIM_COUNT, math.tan(math.radians(PARK_RIM_CLOSE_DEG))
    for i in range(PARK_RIM_COUNT):
        w, d, h = slot * rng.uniform(1.2, 1.4), rng.uniform(30.0, 60.0), rng.uniform(*PARK_RIM_H)
        cx = min(max(x0 + (i + 0.5) * slot + rng.uniform(-6.0, 6.0), x0 + w / 2), x1 - w / 2)
        cz, back = rng.uniform(z0 + d / 2, z1 - d / 2), rng.uniform(b0 + d / 2, b1 - d / 2)
        box = _far_box(f"park-rim-{i:02d}", cx - w / 2, cx + w / 2, cz - d / 2, cz + d / 2, h)
        if _on_disc(box, keep):
            y0 = ring_height(math.hypot(cx, back)) - 0.5
            top = PROMENADE_TOP + EYE + (back - d / 2 - PROMENADE_Z[0]) * rise
            box = _far_box(box["id"], cx - w / 2, cx + w / 2, back - d / 2, back + d / 2, max(h, top - y0))
        boxes.append(box)
    for a, b in zip(boxes, boxes[1:]):    # neighbours in plan: the later steps back to the earlier's east face, so the
        if _plan_overlap(a, b):           # row stays unbroken (_settle would cut along Z and might leave one out)
            b["min"][0] = a["max"][0]
    return boxes + _park_rim_west(rng, keepouts)


def _park_rim_west(rng: random.Random, keepouts: list[tuple[float, float, float]]) -> list[dict[str, Any]]:
    """Ruling 9: the rim's column west of the park, one tower per slot along PARK_RIM_WEST's Z and deeper than its slot
    (the later steps back to the earlier's north face, so the column stays unbroken from the first slot's south end to
    the last one's north end), its east face up to 8 m west of PARK_RIM_WEST's east edge. A tower stands at least as
    high as the line PARK_RIM_CLOSE_DEG over the promenade's river edge, seen at its nearest corner; none stands on a
    keepout (Tokyo Tower, the central towers)."""
    (x0, x1), (z0, z1), count = PARK_RIM_WEST
    slot, rise = (z1 - z0) / count, math.tan(math.radians(PARK_RIM_CLOSE_DEG))
    boxes: list[dict[str, Any]] = []
    for i in range(count):
        d, w, h = slot * rng.uniform(1.2, 1.4), rng.uniform(40.0, 70.0), rng.uniform(*PARK_RIM_H)
        cz = min(max(z0 + (i + 0.5) * slot + rng.uniform(-6.0, 6.0), z0 + d / 2), z1 - d / 2)
        east = x1 - rng.uniform(0.0, 8.0)
        west = max(east - w, x0)
        if not _clear_of((west + east) / 2, cz, keepouts):
            continue
        near = math.hypot(east, cz - d / 2 - PROMENADE_Z[0])
        top = PROMENADE_TOP + EYE + near * rise
        y0 = ring_height(math.hypot((west + east) / 2, cz)) - 0.5
        box = _far_box(f"park-rim-w{i}", west, east, cz - d / 2, cz + d / 2, max(h, top - y0))
        if boxes and _plan_overlap(boxes[-1], box):
            box["min"][2] = boxes[-1]["max"][2]
        boxes.append(box)
    return boxes


def lawn_y(park: dict[str, Any], x: float, z: float) -> float:
    """Top of the park's lawn at (x, z) off the pond's apron: PARK_LAWN_LIFT over the ground ring, rising in the park's
    waves (the mean of their sines, so up to 2 PARK_RISE) that ease out over PARK_EASE towards the park's edges."""
    waves = park["waves"]
    n = sum(math.sin((x * math.sin(math.radians(a)) + z * math.cos(math.radians(a))) * math.tau / length + phase)
            for a, length, phase in waves) / len(waves)
    edge = min(x - PARK_X[0], PARK_X[1] - x, PARK_Z1 - z, (z - park_edge_z(x)) / AVENUE_ACROSS)
    t = min(max(edge / PARK_EASE, 0.0), 1.0)
    return ring_height(math.hypot(x, z)) + PARK_LAWN_LIFT + PARK_RISE * (1.0 + n) * t * t * (3.0 - 2.0 * t)


def _spoke_hit(p: tuple[float, float], a: Sequence[float], b: Sequence[float], c: Sequence[float]) -> float:
    """Where the ray from ``c`` through ``p`` meets the segment ``a``-``b``: its parameter along the segment."""
    px, pz = p[0] - c[0], p[1] - c[1]
    ax, az, bx, bz = a[0] - c[0], a[1] - c[1], b[0] - a[0], b[1] - a[1]
    return min(max(-(px * az - pz * ax) / (px * bz - pz * bx), 0.0), 1.0)


def park_ground_y(park: dict[str, Any], x: float, z: float) -> float:
    """Top of the park's ground at (x, z): on the pond's apron the terrace out to the loop path's outer edge, then a
    ramp along each spoke from the pond's middle out to the apron's edge (as the apron's mesh); the lawn elsewhere."""
    (ax0, ax1), (az0, az1) = PARK_APRON
    if not (ax0 <= x <= ax1 and az0 <= z <= az1):
        return lawn_y(park, x, z)
    pond = park["pond"]
    c, edge, out = pond["centre"], pond["edge"], pond["loop"][1]
    px, pz = x - c[0], z - c[1]
    n = len(edge)
    for k in range(n):
        (e0x, e0z), (e1x, e1z) = edge[k], edge[(k + 1) % n]
        a0, a1 = (e0x - c[0], e0z - c[1]), (e1x - c[0], e1z - c[1])
        turn = a0[0] * a1[1] - a0[1] * a1[0]
        if (a0[0] * pz - a0[1] * px) * turn >= 0 and (px * a1[1] - pz * a1[0]) * turn >= 0:
            break
    k1 = (k + 1) % n
    t = _spoke_hit((x, z), edge[k], edge[k1], c)
    hx, hz = edge[k][0] + (edge[k1][0] - edge[k][0]) * t, edge[k][1] + (edge[k1][1] - edge[k][1]) * t
    s = _spoke_hit((x, z), out[k], out[k1], c)
    ox, oz = out[k][0] + (out[k1][0] - out[k][0]) * s, out[k][1] + (out[k1][1] - out[k][1]) * s
    r, r_out, r_edge = math.hypot(px, pz), math.hypot(ox - c[0], oz - c[1]), math.hypot(hx - c[0], hz - c[1])
    if r <= r_out:
        return pond["terrace"]
    y_edge = lawn_y(park, *edge[k]) + (lawn_y(park, *edge[k1]) - lawn_y(park, *edge[k])) * t
    return pond["terrace"] + (y_edge - pond["terrace"]) * (r - r_out) / (r_edge - r_out)


def _pond(rng: random.Random) -> dict[str, Any]:
    """The pond and its apron (決めたこと 6): the apron's edge runs round PARK_APRON on the lawn's own grid vertices; one
    spoke from the pond's middle to each of them carries the shore (its radius waving with the angle, scaled so the
    whole shore stays POND_SHORE_IN inside POND_X x POND_Z), the bank's foot, and the loop path's two edges. The water
    stands a little over the ground ring's highest point under the shore (no hole in the ring), the terrace POND_DROP
    over the water."""
    (ax0, ax1), (az0, az1) = PARK_APRON
    xs, zs = park_grid()
    ex = [x for x in xs if ax0 - 1e-6 <= x <= ax1 + 1e-6]
    ez = [z for z in zs if az0 - 1e-6 <= z <= az1 + 1e-6]
    edge = ([(x, ez[0]) for x in ex[:-1]] + [(ex[-1], z) for z in ez[:-1]] + [(x, ez[-1]) for x in ex[:0:-1]]
            + [(ex[0], z) for z in ez[:0:-1]])
    cx, cz = (POND_X[0] + POND_X[1]) / 2, (POND_Z[0] + POND_Z[1]) / 2
    hx, hz = (POND_X[1] - POND_X[0]) / 2 - POND_SHORE_IN, (POND_Z[1] - POND_Z[0]) / 2 - POND_SHORE_IN
    waves = [(rng.uniform(0.04, 0.11), rng.uniform(0.0, math.tau)) for _ in range(4)]
    spokes = []
    for x, z in edge:
        d = math.hypot(x - cx, z - cz)
        ux, uz = (x - cx) / d, (z - cz) / d
        th = math.atan2(ux, uz)
        raw = 1.0 + sum(a * math.cos(k * th + p) for k, (a, p) in enumerate(waves, start=2))
        room = min(hx / abs(ux) if abs(ux) > 1e-9 else math.inf, hz / abs(uz) if abs(uz) > 1e-9 else math.inf)
        spokes.append((ux, uz, d, raw, room))
    scale = min(room / raw for _, _, _, raw, room in spokes)
    if any(scale * raw + PARK_LOOP_OFF + PARK_PATH_W > d - PARK_CELL for _, _, d, raw, _ in spokes):
        raise ValueError("the pond's loop path leaves too little lawn on its apron")

    def ring(off: float) -> list[list[float]]:
        return [[round(cx + (scale * raw + off) * ux, 4), round(cz + (scale * raw + off) * uz, 4)]
                for ux, uz, _, raw, _ in spokes]
    shore = ring(0.0)
    water = round(max(ring_height(math.hypot(x, z)) for x, z in shore) + 0.1, 3)
    return {"centre": [cx, cz], "edge": [list(e) for e in edge], "shore": shore, "bank": ring(-POND_BANK),
            "loop": [ring(PARK_LOOP_OFF), ring(PARK_LOOP_OFF + PARK_PATH_W)], "water": water,
            "terrace": round(water + POND_DROP, 3)}


def _park_paths(rng: random.Random) -> list[list[list[float]]]:
    """決めたこと 6: the two gravel paths from the avenue's north walk to the park's north edge (centre lines), each
    swaying east and west between bends about 150 m apart; points PARK_PATH_STEP apart or less."""
    out = []
    for x, sway in PARK_PATHS:
        z = park_edge_z(x)
        n = max(1, round((PARK_Z1 - z) / 150.0))
        bends = [(x, z)] + [(x + rng.uniform(-sway, sway), z + (PARK_Z1 - z) * k / n) for k in range(1, n + 1)]
        pts = [bends[0]]
        for (ax, az), (bx, bz) in zip(bends, bends[1:]):
            m = math.ceil(math.hypot(bx - ax, bz - az) / PARK_PATH_STEP)
            pts += [(ax + (bx - ax) * j / m, az + (bz - az) * j / m) for j in range(1, m + 1)]
        out.append([[round(px, 3), round(pz, 3)] for px, pz in pts])
    return out


def _pond_stones(pond: dict[str, Any]) -> list[list[float]]:
    """Stones along the shore (決めたこと 6), PARK_STONE_GAP apart: centre x, y, z, radius in plan, half height."""
    rng, shore, out = stream("park-stones"), pond["shore"], []
    segs = list(zip(shore, shore[1:] + shore[:1]))
    lengths = [math.dist(a, b) for a, b in segs]
    s, total = rng.uniform(0.0, PARK_STONE_GAP[0]), sum(lengths)
    k, start = 0, 0.0
    while s < total - PARK_STONE_GAP[0] / 2:
        while start + lengths[k] < s:
            start += lengths[k]
            k += 1
        (ax, az), (bx, bz) = segs[k]
        t = (s - start) / lengths[k]
        r = rng.uniform(1.0, 2.2)
        out.append([round(ax + (bx - ax) * t, 3), round(pond["terrace"] - 0.1, 3), round(az + (bz - az) * t, 3),
                    round(r, 3), round(r * rng.uniform(0.45, 0.6), 3)])
        s += rng.uniform(*PARK_STONE_GAP)
    return out


def _park_inside(x: float, z: float) -> float:
    """How far (x, z) stands inside the park in plan (negative outside): its least distance to the park's edges."""
    return min(x - PARK_X[0], PARK_X[1] - x, PARK_Z1 - z, (z - park_edge_z(x)) / AVENUE_ACROSS)


def _boxed(segs: Sequence[tuple[Sequence[float], Sequence[float]]]) -> list[tuple[Any, ...]]:
    """Segments in plan with their bounds (x0, x1, z0, z1), for ``_close``."""
    return [(a, b, min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1])) for a, b in segs]


def _close(boxed: list[tuple[Any, ...]], a: Sequence[float], b: Sequence[float], r: float) -> bool:
    """Does the segment ``a``-``b`` (a point when ``a`` is ``b``) come nearer than ``r`` to one of the ``_boxed``
    segments?"""
    x0, x1, z0, z1 = min(a[0], b[0]) - r, max(a[0], b[0]) + r, min(a[1], b[1]) - r, max(a[1], b[1]) + r
    return any(x0 < sx1 and sx0 < x1 and z0 < sz1 and sz0 < z1 and _segments_apart(a, b, p, q) < r
               for p, q, sx0, sx1, sz0, sz1 in boxed)


def _segments_apart(a: Sequence[float], b: Sequence[float], c: Sequence[float], d: Sequence[float]) -> float:
    """Least distance in plan between the segments ``a``-``b`` and ``c``-``d`` (0 where they cross)."""
    def side(p: Sequence[float], q: Sequence[float], r: Sequence[float]) -> float:
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    if side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0:
        return 0.0
    pts = [tuple(p) for p in (a, b, c, d)]
    return min(_segment_distance(pts[0], pts[2], pts[3]), _segment_distance(pts[1], pts[2], pts[3]),
               _segment_distance(pts[2], pts[0], pts[1]), _segment_distance(pts[3], pts[0], pts[1]))


def _turned(bearing: float, face: float, most: float) -> float:
    """``bearing`` (degrees) turned back to within ``most`` degrees of ``face``."""
    off = (bearing - face + 180.0) % 360.0 - 180.0
    return (face + max(-most, min(most, off))) % 360.0


def line_face(edge: str) -> float:
    """The bearing square to the park's ``edge`` ("south" or "north") towards the site: a treeline strip there faces
    within PARK_LINE_TURN of it."""
    return math.degrees(math.atan2(AVENUE_SLOPE, -1.0)) % 360.0 if edge == "south" else 180.0


def _line_strip(size: float, mirror: bool, edge: str, x: float) -> tuple[float, float, float] | None:
    """決めたこと 12: a treeline strip of picture height ``size`` whose foot stands on the park's ``edge`` ("south" or
    "north") near ``x``, facing SITE_CENTRE as far as PARK_LINE_TURN off ``line_face`` allows: moved along the edge
    until both its ends are PARK_LINE_IN inside the park's west and east edges, and in from ``edge`` until they are
    PARK_LINE_IN inside it. Its centre and yaw."""
    face = line_face(edge)
    if edge == "south":
        inward = (-AVENUE_SLOPE / AVENUE_ACROSS, 1.0 / AVENUE_ACROSS)

        def on_edge(px: float) -> tuple[float, float]:
            return px, park_edge_z(px)

        def depth(p: tuple[float, float]) -> float:
            return (p[1] - park_edge_z(p[0])) / AVENUE_ACROSS
    else:
        inward = (0.0, -1.0)

        def on_edge(px: float) -> tuple[float, float]:
            return px, PARK_Z1

        def depth(p: tuple[float, float]) -> float:
            return PARK_Z1 - p[1]
    inset = PARK_LINE_IN
    for _ in range(40):
        ex, ez = on_edge(x)
        cx, cz = ex + inward[0] * inset, ez + inward[1] * inset
        yaw = _turned(bearing_from((cx, cz), *SITE_CENTRE), face, PARK_LINE_TURN)
        ends = cards.ends("park-treeline", cx, cz, size, yaw, mirror)
        xs = [e[0] for e in ends]
        dx = max(PARK_X[0] + PARK_LINE_IN - min(xs), 0.0) - max(max(xs) - (PARK_X[1] - PARK_LINE_IN), 0.0)
        deeper = max(PARK_LINE_IN - min(depth(e) for e in ends), 0.0)
        if abs(dx) < 1e-6 and deeper < 1e-6:
            return cx, cz, yaw
        x, inset = x + dx, inset + deeper + 1e-3
    return None


def _under_limits(kind: str, quads: Sequence[tuple[tuple[float, float], tuple[float, float]]], bottom: float,
                  size: float, limits: Sequence[Callable[[float, float, float], float | None]]) -> float:
    """The largest picture size (at most ``size``) that keeps a card's quad top under the view ``limits`` (V2, V7),
    the quads standing on the plan segments ``quads``: each limit is taken at eight pieces along every segment (none
    when the limit leaves out the circle twice as wide as the card's reach, which holds all those pieces)."""
    ends = [e for q in quads for e in q]
    cx, cz = sum(x for x, _ in ends) / len(ends), sum(z for _, z in ends) / len(ends)
    reach = max(math.dist((cx, cz), e) for e in ends)
    limits = [f for f in limits if f(cx, cz, 2.0 * reach + 1.0) is not None]
    caps = [c for a, b in quads for k in range(8) for f in limits
            if (c := f(a[0] + (b[0] - a[0]) * (k + 0.5) / 8, a[1] + (b[1] - a[1]) * (k + 0.5) / 8,
                       math.dist(a, b) / 16 + 0.5)) is not None]
    if not caps:
        return size
    _, h = cards.quad_size(kind, size)
    rise = (1.0 - cards.content(kind)[1]) * h / size        # the quad's top over the picture's foot, per metre of size
    return min(size, (min(caps) - bottom) / rise)


def _park_treeline(park: dict[str, Any], limits: Sequence[Callable[[float, float, float], float | None]] = ()
                   ) -> list[dict[str, Any]]:
    """決めたこと 12: the ``park-treeline`` strips along the park's south and north edges (see PARK_LINE_STEP), each a card
    (``cards.placed``) whose foot is sunk PARK_CARD_SINK under the lowest ground along it. A strip under a view limit
    is lowered into it (``_under_limits``), or left out if it would fall short of the catalogue's least size."""
    rng, out, kind = stream("park-treeline"), [], "park-treeline"
    paths = _boxed([(a, b) for path in park["paths"] for a, b in zip(path, path[1:])])
    _, lo, hi = cards.CARDS[kind].size
    for edge, per_x in (("south", AVENUE_ACROSS), ("north", 1.0)):
        x, size = PARK_X[0] + PARK_LINE_IN, None
        while x < PARK_X[1] - PARK_LINE_IN:
            if size is None:
                size, mirror = rng.uniform(lo, hi), rng.random() < 0.5
                step = cards.extent(kind, size)[0] * rng.uniform(*PARK_LINE_STEP) / per_x
            placed = _line_strip(size, mirror, edge, x)
            if placed is None:
                x, size = x + step, None
                continue
            cx, cz, yaw = placed
            a, b = cards.ends(kind, cx, cz, size, yaw, mirror)
            if _close(paths, a, b, PARK_PATH_W / 2 + PARK_TRUNK_CLEAR):
                x += PARK_LINE_RETRY                   # the same strip a little further on, past the path
                continue
            x += step
            ground = min(park_ground_y(park, a[0] + (b[0] - a[0]) * k / 8, a[1] + (b[1] - a[1]) * k / 8)
                         for k in range(9))
            shrunk = _under_limits(kind, [(a, b)], ground - PARK_CARD_SINK, size, limits)
            size = None
            if shrunk < lo:
                continue
            out.append({"id": f"park-line-{len(out):02d}", "kind": kind, "x": round(cx, 3), "z": round(cz, 3),
                        "bottom": round(ground - PARK_CARD_SINK, 3), "size": round(shrunk, 3), "yaw": round(yaw, 3),
                        "mirror": mirror})
    return out


class _Grid:
    """Points or segments in plan bucketed on a square grid of ``cell`` metres, for nearness tests within ``reach``."""

    def __init__(self, cell: float, reach: float) -> None:
        self.cell, self.reach, self.items = cell, reach, {}

    def _keys(self, x0: float, x1: float, z0: float, z1: float):
        c = self.cell
        return ((i, j) for i in range(math.floor(x0 / c), math.floor(x1 / c) + 1)
                for j in range(math.floor(z0 / c), math.floor(z1 / c) + 1))

    def add(self, a: Sequence[float], b: Sequence[float], value: Any) -> None:
        """Keep ``value`` for the segment ``a``-``b`` (a point when ``a`` is ``b``) in every cell within ``reach``."""
        r = self.reach
        for k in self._keys(min(a[0], b[0]) - r, max(a[0], b[0]) + r, min(a[1], b[1]) - r, max(a[1], b[1]) + r):
            self.items.setdefault(k, []).append((a, b, value))

    def near(self, x: float, z: float) -> list[tuple[Any, Any, Any]]:
        """The items kept within ``reach`` of the cell of (x, z) (a superset of those within ``reach`` of it)."""
        return self.items.get((math.floor(x / self.cell), math.floor(z / self.cell)), [])


def _park_lawn(clear: Callable[[float, float], bool]) -> list[tuple[float, float]]:
    """The lawn's sample points: a PARK_CELL grid PARK_CELL inside the park where ``clear`` holds (off the paths'
    gravel and outside the pond's loop path)."""
    return [(x, z) for x in range(int(PARK_X[0]) + 10, int(PARK_X[1]), int(PARK_CELL))
            for z in range(int(park_edge_z(PARK_X[0])) + 10, int(PARK_Z1), int(PARK_CELL))
            if _park_inside(x, z) >= PARK_CELL and clear(x, z)]


def _park_cards(park: dict[str, Any], treeline: list[dict[str, Any]],
                limits: Sequence[Callable[[float, float, float], float | None]] = ()) -> list[dict[str, Any]]:
    """決めたこと 12, Ruling 15: the park's PARK_CARD_TREES trees as crossed cards (``cards.placed``): willows by the pond,
    clumps in the woods covering PARK_WOOD_SHARE of the lawn, lone trees on the open lawn (see PARK_CARD_TREES), all
    from the stream ``park-cards``. A tree that would rise into a view limit (``_under_limits``) does not stand
    there."""
    rng, trees = stream("park-cards"), []
    pond = park["pond"]
    shore, inner, outer = pond["shore"], pond["loop"][0], pond["loop"][1]
    path_segs = [(a, b) for path in park["paths"] for a, b in zip(path, path[1:])]
    paths, strips, placed = _Grid(50.0, PARK_PATH_W / 2 + PARK_TRUNK_CLEAR), _Grid(50.0, 13.0), _Grid(25.0, 0.0)
    for a, b in path_segs:
        paths.add(a, b, None)
    for c in treeline:
        strips.add(*cards.ends(c["kind"], c["x"], c["z"], c["size"], c["yaw"], c["mirror"]), None)
    stones = [(x, z, r) for x, _, z, r, _ in park["stones"]]
    ox0, ox1 = min(x for x, _ in outer) - PARK_TRUNK_CLEAR, max(x for x, _ in outer) + PARK_TRUNK_CLEAR
    oz0, oz1 = min(z for _, z in outer) - PARK_TRUNK_CLEAR, max(z for _, z in outer) + PARK_TRUNK_CLEAR

    def draw(kind: str) -> tuple[float, float, bool]:
        _, lo, hi = cards.CARDS[kind].size
        return rng.uniform(lo, hi), rng.uniform(0.0, 360.0), rng.random() < 0.5

    def spaced(x: float, z: float, half: float, gap: float) -> bool:
        return all(math.dist((x, z), p) >= gap * (half + ph)
                   for i in (-1, 0, 1) for j in (-1, 0, 1)
                   for p, _, ph in placed.near(x + 25.0 * i, z + 25.0 * j))

    def clear(x: float, z: float, willow: bool = False) -> bool:
        """Off the paths' gravel and (but for a willow) outside the loop path, PARK_TRUNK_CLEAR off both."""
        if any(_segment_distance((x, z), a, b) < PARK_PATH_W / 2 + PARK_TRUNK_CLEAR for a, b, _ in paths.near(x, z)):
            return False
        return willow or not (ox0 < x < ox1 and oz0 < z < oz1 and _inside_ring(outer, (x, z), PARK_TRUNK_CLEAR))

    def fits(kind: str, x: float, z: float, size: float, yaw: float, mirror: bool, willow: bool = False) -> bool:
        ends = [*cards.ends(kind, x, z, size, yaw, mirror), *cards.ends(kind, x, z, size, yaw + 90.0, not mirror)]
        if min(_park_inside(*e) for e in ends) < PARK_CARD_EDGE or not clear(x, z, willow):
            return False
        near_pond = ox0 < x < ox1 and oz0 < z < oz1
        reach = max(math.dist((x, z), e) for e in ends) + 1.0
        if any(_segment_distance((x, z), a, b) < reach for a, b, _ in strips.near(x, z)):
            return False
        if _under_limits(kind, [ends[:2], ends[2:]], park_ground_y(park, x, z) - PARK_CARD_SINK, size, limits) < size:
            return False
        return not near_pond or all(math.dist((x, z), (sx, sz)) >= r + 1.0 for sx, sz, r in stones)

    def plant(kind: str, x: float, z: float, gap: float, willow: bool = False) -> bool:
        size, yaw, mirror = draw(kind)
        half = cards.extent(kind, size)[0] / 2
        if not spaced(x, z, half, gap) or not fits(kind, x, z, size, yaw, mirror, willow):
            return False
        x, z = round(x, 2), round(z, 2)
        trees.append({"id": f"park-tree-{len(trees):04d}", "kind": kind, "x": x, "z": z,
                      "bottom": round(park_ground_y(park, x, z) - PARK_CARD_SINK, 3), "size": round(size, 3),
                      "yaw": round(yaw, 2), "mirror": mirror})
        placed.add((x, z), (x, z), half)
        return True

    # willows on the lawn between the shore and the loop path, spread round the shore
    segs = list(zip(range(len(shore)), [*range(1, len(shore)), 0]))
    lengths = [math.dist(shore[i], shore[j]) for i, j in segs]
    total = sum(lengths)
    for k in range(PARK_WILLOWS):
        for _ in range(40):
            s = (k + rng.uniform(-0.4, 0.4)) / PARK_WILLOWS * total % total
            i = 0
            while s > lengths[i] and i < len(lengths) - 1:
                s, i = s - lengths[i], i + 1
            a, b = segs[i]
            f = s / lengths[i]
            sx, sz = shore[a][0] + (shore[b][0] - shore[a][0]) * f, shore[a][1] + (shore[b][1] - shore[a][1]) * f
            ix, iz = inner[a][0] + (inner[b][0] - inner[a][0]) * f, inner[a][1] + (inner[b][1] - inner[a][1]) * f
            t = rng.uniform(*PARK_WILLOW_IN) / PARK_LOOP_OFF
            if plant("willow", sx + (ix - sx) * t, sz + (iz - sz) * t, PARK_CROWN_GAP, willow=True):
                break
    # the woods: discs until they cover PARK_WOOD_SHARE of the lawn, then clumps of trees in them
    lawn = _park_lawn(clear)
    covered: set[tuple[float, float]] = set()
    woods: list[tuple[float, float, float, list[str], list[float]]] = []
    z_lo = park_edge_z(PARK_X[0])
    for _ in range(20_000):
        if len(covered) >= PARK_WOOD_SHARE * len(lawn):
            break
        r = rng.uniform(*PARK_GROVE_R)
        gx, gz = rng.uniform(*PARK_X), rng.uniform(z_lo, PARK_Z1)
        if _park_inside(gx, gz) < 0.0 or _inside_ring(outer, (gx, gz), r):
            continue
        if any(math.dist((gx, gz), (ox, oz)) < PARK_GROVE_APART * (r + orad) for ox, oz, orad, _, _ in woods):
            continue
        mix = rng.choices(PARK_GROVE_MIX, weights=[w for w, _ in PARK_GROVE_MIX])[0][1]
        woods.append((gx, gz, r, list(mix), list(mix.values())))
        covered |= {p for p in lawn if math.dist(p, (gx, gz)) <= r}
    else:
        raise ValueError(f"the woods cover only {len(covered)} of {len(lawn)} lawn points")
    in_woods, area = 0, [r * r for _, _, r, _, _ in woods]
    for _ in range(20_000):
        if in_woods >= PARK_WOOD_TREES:
            break
        gx, gz, r, kinds, kw = rng.choices(woods, weights=area)[0]
        a, d = rng.uniform(0.0, math.tau), r * math.sqrt(rng.random())
        cx, cz = gx + d * math.sin(a), gz + d * math.cos(a)
        want = rng.randint(*PARK_CLUMP)
        got = 0
        for _ in range(want * 4):
            if got == want or in_woods + got >= PARK_WOOD_TREES:
                break
            x, z = cx + rng.gauss(0.0, PARK_CLUMP_SPREAD), cz + rng.gauss(0.0, PARK_CLUMP_SPREAD)
            if math.dist((x, z), (gx, gz)) <= r and plant(rng.choices(kinds, weights=kw)[0], x, z, PARK_CROWN_GAP):
                got += 1
        in_woods += got
    else:
        raise ValueError(f"only {in_woods} of {PARK_WOOD_TREES} trees found room in the woods")
    # lone trees on the open lawn
    kinds, kw = list(PARK_LONE_MIX), list(PARK_LONE_MIX.values())
    for _ in range(50_000):
        if len(trees) >= PARK_CARD_TREES:
            return trees
        x, z = rng.uniform(*PARK_X), rng.uniform(z_lo, PARK_Z1)
        if any(math.dist((x, z), (gx, gz)) < gr + PARK_LONE_OFF for gx, gz, gr, _, _ in woods):
            continue
        plant(rng.choices(kinds, weights=kw)[0], x, z, PARK_LONE_GAP)
    raise ValueError(f"only {len(trees)} of {PARK_CARD_TREES} park trees found room")


def _inside_ring(ring: list[list[float]], p: tuple[float, float], margin: float) -> bool:
    """Is ``p`` inside the closed polygon ``ring`` or within ``margin`` of it?"""
    inside = False
    for (ax, az), (bx, bz) in zip(ring, ring[1:] + ring[:1]):
        if (az > p[1]) != (bz > p[1]) and p[0] < ax + (bx - ax) * (p[1] - az) / (bz - az):
            inside = not inside
    return inside or any(_segment_distance(p, a, b) < margin for a, b in zip(ring, ring[1:] + ring[:1]))


def _park(limits: Sequence[Callable[[float, float, float], float | None]] = ()) -> dict[str, Any]:
    """Shinjuku Imperial Park (Spec 13.3; 決めたこと 6, 12): its bounds, the lawn's grid and waves, the pond and its
    apron, the paths, the stones, the treeline and the trees (image cards, kept under the view ``limits``: V7's Tokyo
    Tower corridor and V2's Sky Tree over the Hozomon). Built by sector ``backdrop``."""
    rng = stream("park")
    park = {"polygon": [list(p) for p in park_polygon()], "grid": [list(v) for v in park_grid()],
            "apron": [list(v) for v in PARK_APRON], "path_width": PARK_PATH_W,
            "waves": [[round(rng.uniform(0.0, 180.0), 3), round(rng.uniform(140.0, 260.0), 3),
                       round(rng.uniform(0.0, math.tau), 4)] for _ in range(PARK_WAVES)]}
    park["pond"] = _pond(rng)
    park["paths"] = _park_paths(rng)
    park["stones"] = _pond_stones(park["pond"])
    park["treeline"] = _park_treeline(park, limits)
    park["trees"] = _park_cards(park, park["treeline"], limits)
    return park


def _arcologies() -> list[dict[str, Any]]:
    """決めたこと 16: each arcology's card, upright facing SITE_CENTRE, its picture's middle on its bearing and distance,
    its foot ARCOLOGY_SINK under the ground ring there (``cards.placed`` keys)."""
    out = []
    for kind, bearing, distance in ARCOLOGIES:
        x, z = polar(bearing, distance)
        out.append({"id": f"arcology-{kind}", "kind": kind, "x": round(x, 2), "z": round(z, 2),
                    "bottom": round(ring_height(distance) - ARCOLOGY_SINK, 3), "size": cards.CARDS[kind].size[1],
                    "yaw": round(bearing_from((x, z), *SITE_CENTRE), 4), "mirror": False})
    return out


def _backdrop(far_clip: float | None, masses: list[dict[str, Any]]) -> list[dict[str, Any]]:
    sky = place_far(SKYTREE["bearing"], SKYTREE["distance"], SKYTREE["height"], far_clip)
    tower = place_far(TOKYO_TOWER["bearing"], TOKYO_TOWER["distance"], TOKYO_TOWER["height"], far_clip)
    central = []
    for cid, bearing, real_h, width in CENTRAL["towers"]:
        p = place_far(bearing, CENTRAL["distance"], real_h * CENTRAL["distance"] / CENTRAL["assumed_distance"], far_clip)
        p.update({"id": f"central-{cid}", "width": round(width * p["distance"] / CENTRAL["distance"], 1)})
        central.append(p)
    keepouts = [(sky["position"][0], sky["position"][2], SKYTREE_KEEP),
                (tower["position"][0], tower["position"][2], 120.0)]
    keepouts += [(c["position"][0], c["position"][2], c["width"]) for c in central]     # still drawn on: 決めたこと 16 only
                                                                                       # leaves the towers out at the end

    named = [
        _box("rokku-1", "led-building", 60.0, 95.0, 20.0, 45.0, 0.0, 34.0, occluder=True, led="w"),
        _box("rokku-2", "led-building", 100.0, 130.0, 15.0, 50.0, 0.0, 48.0, occluder=True, led="w"),
        _box("rokku-3", "led-building", 60.0, 90.0, 55.0, 85.0, 0.0, 26.0, occluder=True, led="w"),
        _box("rokku-4", "led-building", 140.0, 175.0, 30.0, 70.0, 0.0, 60.0, occluder=True, led="w"),
    ]
    special = {        # r13a (決めたこと 10): Hanayashiki left for its own sector (``_hanayashiki``)
        "church": {"base": [14.0, 0.0, 205.0], "size": [14.0, 22.0], "spire": 52.0},
        "mosque": {"base": [-28.0, 0.0, 235.0], "radius": 11.0, "drum": 14.0, "dome": 12.0, "minaret": 46.0},
    }
    reserved = [(b["min"][0] - 6, b["max"][0] + 6, b["min"][2] - 6, b["max"][2] + 6) for b in named]
    reserved += [(*HANA_LOT[0], *HANA_LOT[1])]          # Hanayashiki's lot (sector ``hanayashiki``)
    reserved += [(-10.0, 40.0, 185.0, 235.0), (-50.0, -5.0, 215.0, 255.0)]   # church, mosque

    def north_skip(x: float, z: float, half: float) -> bool:
        if abs(x) - half < OUTER_X[1] + 4.0 and z - half < MASS_Z1:
            return True                                                       # the site and its outer band
        if z - half < RIVER_Z[1] + 6.0:
            return True                                                       # keep off the levee and river
        return any(x0 < x + half and x - half < x1 and z0 < z + half and z - half < z1 for x0, x1, z0, z1 in reserved)

    def slum_skip(x: float, z: float, half: float) -> bool:
        return z + half > RIVER_Z[0] - 6.0

    corridor = bearing_from(TOWER_VIEW, tower["position"][0], tower["position"][2])
    limit = corridor_limit(corridor)
    northbank = _grid("northbank", (-330.0, 330.0), (-6.0, 330.0), 30.0, (16.0, 24.0), (12.0, 40.0), north_skip,
                      limit)
    slum = _grid("slum", (-700.0, 700.0), (-490.0, -156.0), 32.0, (20.0, 28.0), (15.0, 60.0), slum_skip)
    ring_a = _ring("ring-a", 560.0, 80, 55.0, (80.0, 180.0), keepouts, limit)
    ring_b = _ring("ring-b", 1100.0, 100, 80.0, (120.0, 300.0), keepouts, limit)
    far, rng = [], stream("corridor-far")
    for i, off in enumerate((-2.5, -1.5, -0.5, 0.5, 1.5, 2.5)):
        x, z = polar(corridor + off, CORRIDOR_FAR)
        x, z = x + TOWER_VIEW[0], z + TOWER_VIEW[1]
        y0 = ring_height(math.hypot(x, z)) - 0.5
        far.append(_box(f"corridor-far-{i}", "building", x - 24.0, x + 24.0, z - 24.0, z + 24.0, y0,
                        y0 + round(rng.uniform(30.0, 60.0), 1), occluder=True))
    t = tower["position"]
    tower_legs = _box("tokyo-tower-legs", "tower-legs", t[0] - 40.0, t[0] + 40.0, t[2] - 40.0, t[2] + 40.0, t[1],
                      t[1] + 120.0 * tower["height"] / TOKYO_TOWER["height"], occluder=True)
    # r11 (決めたこと 6-8). The stage-1 bridge boxes are gone; the boxes generated above keep their streams and are
    # cleared off afterwards: Mayoigamori takes the south bank east of the south road, that road and the bridge's
    # landing keep a verge either side, and the north bank steps back behind the riverside road's north pavement.
    south = (BRIDGE_X[0] - ROAD_VERGE, BRIDGE_X[1] + ROAD_VERGE, SOUTH_ROAD_Z[0], RIVER_Z[0])
    slum = _clear_x_strip(_drop_inside(slum, FOREST_X, FOREST_Z), *south)
    slum = [b for b in slum if (b["min"][0] + b["max"][0]) / 2 <= south[0]]     # none strays east of the south road
    ring_a = _clear_x_strip(_drop_inside(ring_a, FOREST_X, FOREST_Z), *south)
    northbank = _cut_front(northbank, NORTH_WALK[1])
    road_side = (BRIDGE_X[0] - ROAD_VERGE, BRIDGE_X[1] + ROAD_VERGE)
    corner = 28.0                                     # the north road's blocks (up to 26 m deep) turn the corner
    r11 = {
        "river-ends": _river_ends(),
        "riverfront-w": _frontage("riverfront-w", stream("riverfront-w"), 0, (-RIVERFRONT_X[1], -RIVERFRONT_X[0]),
                                  NORTH_WALK[1], 1.0, ((road_side[0] - corner, road_side[1] + corner),)),
        "riverfront-e": _frontage("riverfront-e", stream("riverfront-e"), 0, RIVERFRONT_X, NORTH_WALK[1], 1.0),
    }
    rng = stream("north-road")
    r11["north-road"] = [{**b, "id": f"north-road-{side}{b['id'][-3:]}"}
                         for side, front, out in (("w", road_side[0], -1.0), ("e", road_side[1], 1.0))
                         for b in _frontage("north-road", rng, 2, NORTH_ROAD_Z, front, out)]
    groups = {"named": named, "corridor-far": far, "ring-a": ring_a, "ring-b": ring_b, "northbank": northbank,
              "slum": slum, **r11, "park-rim": _park_rim(sky, keepouts), "west-infill": _west_infill(limit)}
    _settle(groups)
    for boxes in groups.values():           # r13a (決めたこと 5, 6, 9): cleared after they are generated and settled
        boxes[:] = _clear_dojo_lot(_clear_avenue_and_park(boxes))
    _cap(groups, (limit, skytree_limit(sky, masses)))
    # r13 決めたこと 13: no tower across the river, only the low slum (``_slum``). The boxes across it are left out last,
    # so every other box stays as it was settled and every stream keeps its draws.
    for name in ("slum", "ring-a", "ring-b"):
        groups[name][:] = [b for b in groups[name] if b["max"][2] >= RIVER_Z[0]]
    # r13 決めたこと 14: the towers at the river's ends leave last too, for the same reason; the river vistas
    # (``_river_vistas``) close the river's ends instead.
    del r11["river-ends"]
    return [
        {"id": "skytree", "kind": "skytree", **sky},
        {"id": "tokyo-tower", "kind": "tokyo-tower", **tower, "occluder_box": tower_legs},
        {"id": "arcology", "kind": "arcology", "cards": _arcologies()},   # 決めたこと 16: replaces the central skyline
        {"id": "named", "kind": "boxes", "boxes": named},
        {"id": "northbank", "kind": "boxes", "boxes": northbank},
        {"id": "slum", "kind": "boxes", "boxes": slum},
        {"id": "ring-a", "kind": "boxes", "boxes": ring_a},
        {"id": "ring-b", "kind": "boxes", "boxes": ring_b},
        {"id": "corridor-far", "kind": "boxes", "boxes": far},
        {"id": "park-rim", "kind": "boxes", "boxes": groups["park-rim"]},
        {"id": "west-infill", "kind": "boxes", "boxes": groups["west-infill"]},
        *({"id": k, "kind": "boxes", "boxes": v, "r11": True} for k, v in r11.items()),
        *({"id": k, "kind": k, **v} for k, v in special.items()),
        {"id": "park", "kind": "park", **_park((limit, skytree_limit(sky, masses)))},
    ]


# --------------------------------------------------------------------------- colliders, views, cameras


def _colliders(masses: list[dict[str, Any]], levee: dict[str, Any]) -> list[dict[str, Any]]:
    out = []

    def add(cid: str, lo: list[float], hi: list[float]) -> None:
        out.append({"id": cid, "center": [round((lo[i] + hi[i]) / 2, 3) for i in range(3)],
                    "size": [round(hi[i] - lo[i], 3) for i in range(3)]})

    walk = (-PROMENADE_END_X, PROMENADE_END_X)
    add("col-promenade", [walk[0], 0.0, PROMENADE_Z[0]], [walk[1], PROMENADE_TOP, PROMENADE_Z[1]])
    add("col-site-ground", list(SITE_GROUND["min"]), list(SITE_GROUND["max"]))
    # Final review M-3: the parapet's collider is as high as the rails' (the parapet is seen PARAPET_HEIGHT high), so
    # nobody climbs over into the river; M-4: a fence's collider is FENCE_COLLIDER_THICK deep, grown north off the walk.
    p = levee["parapet"]
    add("col-parapet", [walk[0], p["min"][1], p["min"][2]], [walk[1], p["min"][1] + BARRIER_COLLIDER_HEIGHT, p["max"][2]])
    for t in levee["treads"]:
        add(f"col-{t['id']}", t["min"], t["max"])
    for b in levee["lookouts"] + levee["fences"]:
        z1 = b["min"][2] + FENCE_COLLIDER_THICK if b["kind"] == "fence" else b["max"][2]
        add(f"col-{b['id']}", b["min"], [b["max"][0], b["min"][1] + BARRIER_COLLIDER_HEIGHT, z1])
    for m in masses:
        if m["kind"] == "gate":
            cx, hw = centre_x(m), m["opening"]["half_width"]
            add(f"col-{m['id']}-w", m["min"], [cx - hw, m["max"][1], m["max"][2]])
            add(f"col-{m['id']}-e", [cx + hw, m["min"][1], m["min"][2]], m["max"])
        elif m["kind"] == "flight":
            for t in m["treads"]:
                add(f"col-{t['id']}", t["min"], t["max"])
        else:
            add(f"col-{m['id']}", m["min"], m["max"])
    return out


def _viewpoints() -> list[list[float]]:
    # (-13, eye, -5) stood at -20 until stage 5, inside the kerb now taken by the black car (wave-1 review m-1).
    eye, prom = GROUND_TOP + EYE, PROMENADE_TOP + EYE
    pts = [(-20.0, prom, -12.0), (0.0, prom, -12.0), (20.0, prom, -12.0), (-35.0, prom, -12.0), (35.0, prom, -12.0),
           (-13.0, eye, -5.0), (20.0, eye, -5.0), (-13.0, eye, 3.0), (0.0, eye, 3.0), (20.0, eye, 3.0),
           (0.0, eye, 20.0), (0.0, eye, 54.0), (0.0, eye, 88.0),
           (-20.0, eye, 33.5), (20.0, eye, 33.5), (-20.0, eye, 74.5), (20.0, eye, 74.5), (-15.0, eye, 54.0),
           (15.0, eye, 54.0), (-9.75, eye, 40.0), (9.75, eye, 60.0),
           (0.0, eye, 110.0), (-8.0, eye, 120.0), (20.0, eye, 110.0), (-22.0, eye, 123.5), (22.0, eye, 140.0),
           (0.0, eye, 99.0), (0.0, GROUND_TOP + 1.5 + EYE, 130.5), (TOWER_VIEW[0], prom, TOWER_VIEW[1])]
    return [list(p) for p in pts]


def promenade_viewpoints() -> list[list[float]]:
    """Eye points along the promenade, west and east (r13a); the sightline check runs from them as well."""
    prom = PROMENADE_TOP + EYE
    return [[sign * x, prom, -12.0] for x in PROMENADE_VIEW_X for sign in (-1.0, 1.0)]


def _parking() -> list[dict[str, Any]]:
    """Kerbside spots kept free for the vehicles placed in stage 5 (Spec 4.1: the black car of Kawato Rengo)."""
    (x0, x1), (z0, z1), heading = KAWATO_PARKING
    return [_box("parking-kawato", "parking", x0, x1, z0, z1, GROUND_TOP, GROUND_TOP + 2.0, heading=heading)]


def _target(pos: list[float], bearing: float, elevation: float, dist: float = 100.0) -> list[float]:
    x, z = polar(bearing, dist * math.cos(math.radians(elevation)))
    return [round(pos[0] + x, 2), round(pos[1] + dist * math.sin(math.radians(elevation)), 2), round(pos[2] + z, 2)]


def _cameras() -> dict[str, dict[str, Any]]:
    eye, prom = GROUND_TOP + EYE, PROMENADE_TOP + EYE
    views = {   # Spec 8.2: id -> (position, bearing, elevation, field of view)
        "v1": ([0.0, eye, -6.0], 0.0, 15.0, 75),         # stage 2: back on the street so the whole gate fits
        "v2": ([0.0, eye, 15.5], 4.0, 22.0, 75),
        "v3": ([0.0, eye, 54.0], 0.0, 3.0, 70),
        "v4": ([0.0, eye, 66.0], 0.0, 18.0, 70),
        "v5": ([20.0, eye, 118.0], 265.0, 20.0, 75),      # clear of the Hozomon eaves; the pagoda top fits
        "v6": ([0.0, prom, -13.0], 180.0, 2.0, 70),
        "v7": ([TOWER_VIEW[0], prom, TOWER_VIEW[1]], 304.6, 5.0, 50),
        # r11 (Spec 12.7): the bridge and the west end of the river view, the east end, the tunnel mouth.
        "v8": ([TOWER_VIEW[0], prom, TOWER_VIEW[1]], 260.0, 1.0, 25),
        "v9": ([38.0, prom, -12.0], 90.0, 1.0, 40),
        "v10": ([0.0, eye, -5.0], 270.0, 0.0, 60),
        # Not in Spec 8.2: checks of the Nakamise side streets (stage 3).
        "alley": ([-9.75, eye, 16.0], 0.0, 8.0, 70),       # the west back alley, to the north
        "cross": ([0.0, eye, 33.5], 90.0, 8.0, 70),        # the first cross street, to the east
        # r13a (決めたこと 3): the lookouts at the promenade's two ends, looking out over the river's far ends.
        "lookout-w": ([-436.0, prom, -12.0], 260.0, 2.0, 60),
        "lookout-e": ([436.0, prom, -12.0], 100.0, 2.0, 60),
        # r13a (決めたこと 6, Ruling 5): over the Hondo north across the park to its rim and the Sky Tree; north-west
        # over the park towards Tokyo Tower and the arcologies (Ruling 21: from the promenade the riverfront blocks
        # filled the frame, so it looks from 70 m above the precinct's north end).
        "north": ([0.0, 70.0, 150.0], 0.0, -8.0, 70),
        "northwest": ([-30.0, 70.0, 120.0], 305.0, 3.0, 50),
        # r13a (決めたこと 9, Ruling 10): Oka Dojo, from above the precinct's west buildings.
        "dojo": ([-22.0, 35.0, 140.0], 310.0, -20.0, 60),
        # r13a (決めたこと 10): Hanayashiki over the precinct's east buildings. From the decision's spot ([20, eye,
        # 110], 75, 15, 60) the camera sees only outer-e08's wall 5 m in front of it, so it looks across from 30 m over
        # outer-e10's roof (Ruling 13), framed for the 98 m tower on the deck's south-west (Ruling 14).
        "east": ([35.0, 55.0, 150.0], 108.0, -2.0, 62),
    }
    cams = {k: {"position": p, "target": _target(p, b, e), "fieldOfView": fov, "width": 1280, "height": 720}
            for k, (p, b, e, fov) in views.items()}
    cams["overview"] = {"position": [90.0, 70.0, -70.0], "target": [0.0, 5.0, 60.0], "fieldOfView": 60,
                        "width": 1280, "height": 720, "representative": True}
    return cams


def _range_markers() -> list[dict[str, Any]]:
    out = []
    for d, b in RANGE_MARKERS:
        x, z = polar(b, d)
        out.append({"id": f"range-{int(d)}", "distance": d, "bearing": b, "position": [round(x, 2), 0.0, round(z, 2)],
                    "height": round(d * math.tan(math.radians(10.0)), 1), "width": round(d * math.tan(math.radians(1.0)), 1)})
    return out


# --------------------------------------------------------------------------- build / validate


def _yarol() -> dict[str, Any]:
    """Task 6: the lot, the ground height and the placements of the bar Yarol (sector ``southbank``)."""
    (x0, x1), (z0, z1), height = YAROL_BUILDING
    xc = (x0 + x1) / 2
    ground = round(ring_height(math.hypot(xc, (z0 + z1) / 2)) + FOREST_GROUND_LIFT, 3)
    fw, fh, fbottom, foff = YAROL_FACADE
    nw, nh, nbottom, noff = YAROL_NEON
    return {
        "lot": {"x": list(YAROL_LOT_PLOT[0]), "z": list(YAROL_LOT_PLOT[1])}, "ground": ground,
        "yaw": YAROL_YAW, "centre": [xc, (z0 + z1) / 2],
        "building": {"min": [x0, ground, z0], "max": [x1, ground + height, z1]},       # before the turn
        "facade": {"x": xc, "z": z1 + foff, "width": fw, "height": round(fh, 3), "bottom": round(ground + fbottom, 3)},
        "neon": {"x": xc, "z": z1 + foff + noff, "width": nw, "height": nh,
                 "bottom": round(ground + height + YAROL_ROOF_EDGE[1] + nbottom, 3)},
    }


def _arc_in(rect: tuple[tuple[float, float], tuple[float, float]], r: float) -> list[tuple[float, float]]:
    """The bearings (degrees, increasing) from SITE_CENTRE at which the circle of radius ``r`` about it runs inside
    ``rect`` ((x0, x1), (z0, z1)), as intervals."""
    sx, sz = SITE_CENTRE
    (x0, x1), (z0, z1) = rect
    cuts = {0.0, 360.0}
    for x in (x0, x1):
        if abs(v := (x - sx) / r) <= 1.0:
            a = math.degrees(math.asin(v))
            cuts.update({a % 360.0, (180.0 - a) % 360.0})
    for z in (z0, z1):
        if abs(v := (z - sz) / r) <= 1.0:
            a = math.degrees(math.acos(v))
            cuts.update({a % 360.0, -a % 360.0})
    marks, out = sorted(cuts), []
    for a, b in zip(marks, marks[1:]):
        m = math.radians((a + b) / 2)
        if b - a > 1e-9 and x0 <= sx + r * math.sin(m) <= x1 and z0 <= sz + r * math.cos(m) <= z1:
            if out and abs(out[-1][1] - a) < 1e-9:
                out[-1] = (out[-1][0], b)
            else:
                out.append((a, b))
    return out


def _clip(ends: tuple[tuple[float, float], tuple[float, float]],
          rect: tuple[tuple[float, float], tuple[float, float]]) -> tuple[float, float] | None:
    """The part (t0, t1 of 0..1) of the segment ``ends`` inside ``rect`` (Liang-Barsky), or None."""
    (ax, az), (bx, bz) = ends
    (x0, x1), (z0, z1) = rect
    t0, t1 = 0.0, 1.0
    for p, q in ((-(bx - ax), ax - x0), (bx - ax, x1 - ax), (-(bz - az), az - z0), (bz - az, z1 - az)):
        if abs(p) < 1e-12:
            if q < 0.0:
                return None
            continue
        t = q / p
        if p < 0.0:
            t0 = max(t0, t)
        else:
            t1 = min(t1, t)
    return (t0, t1) if t0 <= t1 else None


def _slum_fits(district: str, ends: tuple[tuple[float, float], tuple[float, float]]) -> bool:
    """Whether a card's quad (its ends in plan) lies wholly in its district or, for SLUM_STRIP_OF, in the district and
    SLUM_STRIP together (Ruling 16)."""
    rects = [SLUM_DISTRICTS[district]] + ([SLUM_STRIP] if district in SLUM_STRIP_OF else [])
    reach = 0.0
    for t0, t1 in sorted(c for r in rects if (c := _clip(ends, r)) is not None):
        if t0 > reach + 1e-9:
            return False
        reach = max(reach, t1)
    return reach >= 1.0 - 1e-9


def _slum() -> dict[str, Any]:
    """決めたこと 13 (Task 11): the slum's cards, district by district, each from its own stream ``slum-<district>``.

    Rows run from the district's nearest point to SITE_CENTRE outwards, each an arc about SITE_CENTRE (SLUM_ROW_GAP).
    Along each stretch of a row's arc inside the district, cards stand facing SITE_CENTRE, each of a kind drawn by
    SLUM_WEIGHTS (never its neighbour's), its picture's height from the catalogue and mirrored or not: the first where
    its quad first fits (``_slum_fits``), each next one on the arc so far on from the card before that the two cross in
    plan SLUM_REACH of the narrower picture's half width from their centres, or nearer when its quad would not fit
    there; a stretch ends with the first card that fits nowhere. Each card's picture foot is SLUM_SINK under the ground
    ring at its quad's lower end. Its occluder (``open_sky``, Ruling 16) is the box round the stretch of the card from
    crossing to crossing (to its own end at a row's ends), SLUM_BLOCK of its picture's height high."""
    sx, sz = SITE_CENTRE
    names = cards.ATLASES["slum-a"]
    out, occluders = [], []
    for district, rect in SLUM_ROWS.items():
        rng, n = stream(f"slum-{district}"), 0
        (x0, x1), (z0, z1) = rect
        near = math.hypot(min(max(sx, x0), x1) - sx, min(max(sz, z0), z1) - sz)
        far = max(math.hypot(x - sx, z - sz) for x in (x0, x1) for z in (z0, z1))
        r, row, last = near + rng.uniform(*SLUM_ROW_GAP[0]) / 2, 0, None
        while r < far:
            f = (r - near) / (far - near)
            share = SLUM_REACH[0] + (SLUM_REACH[1] - SLUM_REACH[0]) * f
            stretch: list[tuple[dict[str, Any], float]] = []           # (card, picture half width) along the arc
            for part, (a, b) in enumerate(_arc_in(rect, r)):
                prev = None
                while True:
                    kinds = [k for k in names if k != last]
                    kind = rng.choices(kinds, [SLUM_WEIGHTS[k] for k in kinds])[0]
                    _, lo, hi = cards.CARDS[kind].size
                    size, mirror = round(rng.uniform(lo, hi), 2), rng.random() < 0.5
                    half = cards.extent(kind, size)[0] / 2
                    if prev is None:
                        step = math.degrees(0.25 * half / r)
                        tries = [a + k * step for k in range(int((b - a) / step) + 1)]
                    else:
                        step = 2.0 * math.degrees(math.atan(share * min(prev[1], half) / r))
                        tries = [prev[0]["bearing"] + step * (1.0 - k / 8) for k in range(8)]
                    card = None
                    for t in tries:
                        x, z = round(sx + r * math.sin(math.radians(t)), 3), round(sz + r * math.cos(math.radians(t)), 3)
                        yaw = round(bearing_from((x, z), sx, sz), 5)
                        if t <= b and _slum_fits(district, cards.ends(kind, x, z, size, yaw, mirror)):
                            card = {"kind": kind, "district": district, "row": row, "stretch": part,
                                    "bearing": round(t, 5), "x": x, "z": z, "size": size, "yaw": yaw, "mirror": mirror}
                            break
                    if card is None:
                        break
                    prev, last = (card, half), kind
                    stretch.append(prev)
                stretch.append((None, 0.0))                             # a stretch ends: no crossing past it
            for i, (c, half) in enumerate(stretch):
                if c is None:
                    continue
                before, after = stretch[i - 1] if i else (None, 0.0), stretch[i + 1]
                back = r * math.tan(math.radians(c["bearing"] - before[0]["bearing"]) / 2) if before[0] else half
                on = r * math.tan(math.radians(after[0]["bearing"] - c["bearing"]) / 2) if after[0] else half
                ends = cards.ends(c["kind"], c["x"], c["z"], c["size"], c["yaw"], c["mirror"])
                ground = min(ring_height(math.hypot(x, z)) for x, z in ends)
                c.update(id=f"slum-{district}-{n:04d}", bottom=round(ground - SLUM_SINK, 3))
                n += 1
                out.append(c)
                t = math.radians(c["bearing"])
                ux, uz = math.cos(t), -math.sin(t)                     # along the arc, towards growing bearings
                pa, pb = (c["x"] - back * ux, c["z"] - back * uz), (c["x"] + on * ux, c["z"] + on * uz)
                top = c["bottom"] + SLUM_BLOCK.get(c["kind"], SLUM_BLOCK_SHARE) * c["size"]
                occluders.append({"id": c["id"], "open_sky": True,
                                  "min": [round(min(pa[0], pb[0]), 3), c["bottom"], round(min(pa[1], pb[1]), 3)],
                                  "max": [round(max(pa[0], pb[0]), 3), round(top, 3), round(max(pa[1], pb[1]), 3)]})
            row += 1
            gap = [g0 + (g1 - g0) * f for g0, g1 in zip(*SLUM_ROW_GAP)]
            r += rng.uniform(*gap)
    return {"districts": {k: [list(x), list(z)] for k, (x, z) in SLUM_DISTRICTS.items()},
            "strip": [list(SLUM_STRIP[0]), list(SLUM_STRIP[1])], "cards": out, "occluders": occluders}


def _river_vistas() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """決めたこと 14 (Task 12): the card across each end of the river and its occluder.

    The picture's middle stands on X +-RIVER_VISTA_X facing SITE_CENTRE (``cards.ends``: ``yaw`` is the bearing its
    front faces). Its width (``size``) makes the picture's bank lines (RIVER_VISTA_BANKS) as far apart along the river's
    width as the river's banks (RIVER_Z), and its middle's Z puts them on those banks; the facing turns with that Z, so
    the two are solved together. The foot is RIVER_VISTA_SINK under the water at the banks (``banks``: where they cross
    it, left then right as seen from the front). ``haze`` is the mist over the foot, HAZE_OFF in front of the card: its
    middle in plan, width, foot and top. The occluder (``open_sky``, Ruling 16: the sky shows over the picture) is the
    box round the picture's foot from end to end in plan, RIVER_VISTA_SOLID of its height high."""
    out, occluders = [], []
    for side, kind, sign in RIVER_VISTAS:
        left, right = RIVER_VISTA_BANKS[kind]
        x, z = sign * RIVER_VISTA_X, (RIVER_Z[0] + RIVER_Z[1]) / 2
        for _ in range(8):
            yaw = bearing_from((x, z), *SITE_CENTRE)
            rx, rz = -math.cos(math.radians(yaw)), math.sin(math.radians(yaw))      # to the viewer's right
            width = (RIVER_Z[1] - RIVER_Z[0]) / ((right - left) * abs(rz))
            north = left if rz < 0.0 else right                                      # the bank further north
            z = RIVER_Z[1] - rz * (north - 0.5) * width
        banks = [(x + rx * (f - 0.5) * width, z + rz * (f - 0.5) * width) for f in (left, right)]
        water = min(ring_height(math.hypot(bx, bz)) + WATER_LIFT for bx, bz in banks)
        bottom = water - RIVER_VISTA_SINK
        vid = f"river-vista-{side}"
        fx, fz = math.sin(math.radians(yaw)), math.cos(math.radians(yaw))
        out.append({"id": vid, "kind": kind, "x": round(x, 3), "z": round(z, 3), "bottom": round(bottom, 3),
                    "size": round(width, 3), "yaw": round(yaw, 5), "mirror": False, "water": round(water, 3),
                    "banks": [[round(bx, 3), round(bz, 3)] for bx, bz in banks],
                    "haze": {"centre": [round(x + fx * HAZE_OFF, 3), round(z + fz * HAZE_OFF, 3)],
                             "width": round(width + 2 * HAZE_REACH, 3), "bottom": round(bottom, 3),
                             "top": round(water + HAZE_TOP, 3)}})
        c = out[-1]
        (x0, z0), (x1, z1) = ((c["x"] + k * rx * c["size"] / 2, c["z"] + k * rz * c["size"] / 2) for k in (-1.0, 1.0))
        top = c["bottom"] + RIVER_VISTA_SOLID * cards.extent(kind, c["size"])[1]
        occluders.append({"id": vid, "open_sky": True, "min": [round(min(x0, x1), 3), c["bottom"], round(min(z0, z1), 3)],
                          "max": [round(max(x0, x1), 3), round(top, 3), round(max(z0, z1), 3)]})
    return out, occluders


def _dojo() -> dict[str, Any]:
    """Task 7 (決めたこと 9): the plan of Oka Dojo for the sector ``dojo``. ``ground`` is the ground ring's height at the
    lot's highest corner (it rises 4 cm across the lot); the walls' footings and the courtyard reach below the ring. The
    pond's shore is an ellipse with two gentle waves, its stone rim the shore pushed out by the rim's width; the bridge
    runs along Z over the pond and lands DOJO_BRIDGE[1] beyond the rim on both sides."""
    (x0, x1), (z0, z1) = DOJO_LOT
    ground = round(max(ring_height(math.hypot(x, z)) for x in (x0, x1) for z in (z0, z1)), 3)
    (cx, cz), (a, b), rim_w, sides = DOJO_POND
    shore, rim = [], []
    for k in range(sides):
        t = math.tau * k / sides
        s = 1.0 + 0.07 * math.sin(3 * t + 0.6) + 0.05 * math.sin(5 * t + 2.1)
        shore.append([round(cx + a * s * math.cos(t), 3), round(cz + b * s * math.sin(t), 3)])
        rim.append([round(cx + (a * s + rim_w) * math.cos(t), 3), round(cz + (b * s + rim_w) * math.sin(t), 3)])
    bx, landing = DOJO_BRIDGE
    cross = [p[1] + (bx - p[0]) * (q[1] - p[1]) / (q[0] - p[0]) for p, q in zip(rim, rim[1:] + rim[:1])
             if (p[0] - bx) * (q[0] - bx) < 0]
    gate_x = (x0 + x1) / 2
    dxs, banner_in = DOJO_BANNERS
    (xw, xe), (zs, zn) = DOJO_WALL
    t, wall_top = DOJO_WALL_CORE
    (hx0, hx1), (hz0, hz1) = DOJO_HALL
    hx, hz = (hx0 + hx1) / 2, (hz0 + hz1) / 2
    depth, length, roof_top = DOJO_HALL_ROOF
    cores = [("wall-s-w", (xw - t, zs - t), (gate_x - DOJO_GATE_HALF, zs + t), wall_top),
             ("wall-s-e", (gate_x + DOJO_GATE_HALF, zs - t), (xe + t, zs + t), wall_top),
             ("wall-n", (xw - t, zn - t), (xe + t, zn + t), wall_top),
             ("wall-w", (xw - t, zs + t), (xw + t, zn - t), wall_top),
             ("wall-e", (xe - t, zs + t), (xe + t, zn - t), wall_top),
             ("hall-body", (hx0 + 0.2, hz0 + 0.2), (hx1 - 0.2, hz1 - 0.2), DOJO_HALL_BODY),
             ("hall-roof", (hx - length, hz - depth), (hx + length, hz + depth), roof_top)]

    return {
        "lot": {"x": list(DOJO_LOT[0]), "z": list(DOJO_LOT[1])}, "ground": ground,
        "court_y": round(ground + DOJO_COURT, 3),
        "wall": {"x": list(DOJO_WALL[0]), "z": list(DOJO_WALL[1])},
        "gate": {"x": gate_x, "z": DOJO_WALL[1][0], "half": DOJO_GATE_HALF},
        "hall": {"x": list(DOJO_HALL[0]), "z": list(DOJO_HALL[1])},
        "annex": {"x": list(DOJO_ANNEX[0]), "z": list(DOJO_ANNEX[1])},
        "pond": {"centre": [cx, cz], "shore": shore, "rim": rim},
        "bridge": {"x": bx, "z": [round(min(cross) - landing, 3), round(max(cross) + landing, 3)]},
        "lanterns": [list(p) for p in DOJO_LANTERNS],
        "rocks": [list(p) for p in DOJO_ROCKS],
        "banners": [[gate_x + dx, z0 + banner_in] for dx in dxs],
        "trees": [{"id": f"tree-{i}", "kind": k, "x": x, "z": z, "size": h, "yaw": yaw, "mirror": i % 2 == 1,
                   "bottom": round(ground + DOJO_COURT - DOJO_TREE_SINK, 3)}
                  for i, (k, x, z, h, yaw) in enumerate(DOJO_TREES)],
        "occluders": [{"id": f"dojo-{name}", "min": [lo[0], round(ground - 0.2, 3), lo[1]],
                       "max": [hi[0], round(ground + top, 3), hi[1]]} for name, lo, hi, top in cores],
    }


def _loop_curve(points: Sequence[tuple[float, float]], step: float) -> list[tuple[float, float]]:
    """A closed centripetal Catmull-Rom curve through ``points`` in plan (in order; the last runs back to the first),
    sampled about every ``step`` metres along each span from its first point, so every point is itself a sample."""
    n, out = len(points), []

    def mix(a: tuple[float, float], b: tuple[float, float], ta: float, tb: float, t: float) -> tuple[float, float]:
        w = (t - ta) / (tb - ta)
        return a[0] + (b[0] - a[0]) * w, a[1] + (b[1] - a[1]) * w

    for i in range(n):
        p0, p1, p2, p3 = (points[(i + k) % n] for k in (-1, 0, 1, 2))
        t1 = math.dist(p0, p1) ** 0.5
        t2 = t1 + math.dist(p1, p2) ** 0.5
        t3 = t2 + math.dist(p2, p3) ** 0.5
        samples = max(2, round(math.dist(p1, p2) / step))
        for j in range(samples):
            t = t1 + (t2 - t1) * j / samples
            a1, a2, a3 = mix(p0, p1, 0.0, t1, t), mix(p1, p2, t1, t2, t), mix(p2, p3, t2, t3, t)
            out.append(mix(mix(a1, a2, 0.0, t2, t), mix(a2, a3, t1, t3, t), t1, t2, t))
    return out


def _hana_deco(deck: float, last_flight: dict[str, Any]) -> list[dict[str, Any]]:
    """Task 13 (決めたこと 15): the decorations of Hanayashiki as placed cards (``cards.placed``), the storefront first.
    The gate panda stands in the middle of the last flight's landing."""
    (hx0, _), (hz0, hz1) = HANA_HAUNTED[0], HANA_HAUNTED[1]
    f = last_flight
    top = f["foot"] + f["dir"] * HANA_RUN * f["treads"]
    land = top + f["dir"] * HANA_LANDING / 2
    out = [{"id": "deco-haunted", "kind": "haunted-house", "x": hx0 - HANA_HAUNTED_OUT, "z": (hz0 + hz1) / 2,
            "bottom": deck, "size": 12.0, "yaw": 270.0, "mirror": False}]
    for pid, ((x, z), size), up in (("deco-panda-big", (HANA_PANDA_BIG[0], HANA_PANDA_BIG[1]), 0.0),
                                    ("deco-panda-gate", ((HANA_PANDA_GATE[0][0], land), HANA_PANDA_GATE[1]),
                                     HANA_GATE_UP)):
        out.append({"id": pid, "kind": "panda-neon", "x": x, "z": z, "bottom": round(deck + up, 3), "size": size,
                    "yaw": round(bearing_from((x, z), *HANA_FACES), 3), "mirror": False})
    return out


def _hanayashiki() -> dict[str, Any]:
    """Task 8 (決めたこと 10): the plan of Hanayashiki for the sector ``hanayashiki``. ``ground`` is the ground ring at the
    lot's highest corner, ``footing`` 0.3 m under it at the lowest (the podium reaches down to it). Storey k's plan is
    the podium's set back k HANA_SETBACK on the west and the south. The coaster's ``path`` runs round its loop (closed:
    the last point runs back to the first), its rails between HANA_RISE over the deck: a lift to the top over the deck's
    south-east, then hills and dips (the rise is 12 m plus 6 m of two waves whose weights add up to one)."""
    (x0, x1), (z0, z1) = HANA_LOT
    corners = [ring_height(math.hypot(x, z)) for x in (x0, x1) for z in (z0, z1)]
    ground = round(max(corners), 3)
    (px0, px1), (pz0, pz1) = HANA_PODIUM
    storeys = [{"x": [px0 + k * HANA_SETBACK, px1], "z": [pz0 + k * HANA_SETBACK, pz1], "top": round(ground + top, 3)}
               for k, top in enumerate(HANA_STOREYS)]
    deck = storeys[-1]["top"]
    plan = _loop_curve(HANA_LOOP, HANA_STEP)
    lengths = [0.0]
    for a, b in zip(plan, plan[1:] + plan[:1]):
        lengths.append(lengths[-1] + math.dist(a, b))
    low, high = HANA_RISE
    path = []
    for (x, z), s in zip(plan, lengths):
        f = s / lengths[-1]
        wave = 0.62 * math.sin(math.tau * (f - 0.12)) + 0.38 * math.sin(3 * math.tau * f + 0.5)
        path.append([round(x, 3), round(deck + (low + high) / 2 + (high - low) / 2 * wave, 3), round(z, 3)])
    (tx, tz), column, radius, (drum_r, drum_h) = HANA_TOWER
    flights = [{"x": list(xs), "foot": zf, "dir": d, "treads": n, "run": HANA_RUN, "landing": HANA_LANDING}
               for xs, zf, d, n in HANA_FLIGHTS]
    return {
        "lot": {"x": list(HANA_LOT[0]), "z": list(HANA_LOT[1])}, "ground": ground,
        "footing": round(min(corners) - 0.3, 3), "storeys": storeys, "deck": deck,
        "tower": {"x": tx, "z": tz, "column": column, "radius": radius, "drum": {"radius": drum_r, "height": drum_h},
                  "faces": list(HANA_FACES)},
        "coaster": {"rise": list(HANA_RISE), "path": path},
        "rides": {k: {"x": c[0], "z": c[1], "radius": r} for k, (c, r) in HANA_RIDES.items()},
        "haunted": {"x": list(HANA_HAUNTED[0]), "z": list(HANA_HAUNTED[1]), "height": HANA_HAUNTED[2]},
        "pandas": {"x": list(HANA_PANDAS[0]), "z": list(HANA_PANDAS[1])},
        "flights": flights, "deco": _hana_deco(deck, flights[-1]),
    }


def build_layout(far_clip: float | None = FAR_CLIP) -> dict[str, Any]:
    masses = _site_masses() + _fair_stalls() + _prop_rooms()
    levee = _levee()
    backdrop = _backdrop(far_clip, masses)
    occluders = [{"id": m["id"], **m.get("core", {"min": m["min"], "max": m["max"]})} for m in masses
                 if m.get("occluder")]
    for item in backdrop:
        occluders += [b for b in item.get("boxes", []) if b.get("occluder")]
        if "occluder_box" in item:
            occluders.append(item["occluder_box"])
    forest = _forest(backdrop)
    occluders += _forest_occluders(forest["cards"])
    dojo = _dojo()
    occluders += dojo["occluders"]                    # Ruling 8: Oka Dojo's wall and main hall
    slum = _slum()
    occluders += slum["occluders"]                    # 決めたこと 13, Ruling 16: the slum's cards (open sky over them)
    vistas, vista_occluders = _river_vistas()
    occluders += vista_occluders                      # 決めたこと 14: the river's ends (open sky over them)
    return {
        "seed": SEED, "far_clip": far_clip, "ground_radius": GROUND_RADIUS, "site_ground": SITE_GROUND,
        "masses": masses, "levee": levee, "backdrop": backdrop,
        "occluders": [{"id": o["id"], "min": o["min"], "max": o["max"], **({"open_sky": True} if o.get("open_sky") else {})}
                      for o in occluders],                                    # Ruling 16: open_sky kept
        "colliders": _colliders(masses, levee), "viewpoints": _viewpoints(), "cameras": _cameras(),
        "range_markers": _range_markers(), "precinct": _precinct(), "parking": _parking(),
        "roadway": _roadway(), "bridge": _bridge(), "forest": forest,
        "yarol": _yarol(), "slum": slum, "dojo": dojo, "hanayashiki": _hanayashiki(), "river_vistas": vistas,
    }


def _overlap(a: dict[str, Any], b: dict[str, Any]) -> bool:
    return all(a["min"][i] < b["max"][i] - 1e-6 and b["min"][i] < a["max"][i] - 1e-6 for i in (0, 2))


def validate_layout(data: dict[str, Any]) -> list[str]:
    issues: list[str] = []
    masses = data["masses"]
    for m in masses:
        lo, hi = m["min"], m["max"]
        limit = OUTER_X[1] if m["id"].startswith("outer-") else SITE_HALF_X
        if lo[0] < -limit - 1e-6 or hi[0] > limit + 1e-6 or lo[2] < SITE_Z0 - 1e-6 or hi[2] > MASS_Z1 + 1e-6:
            issues.append(f"{m['id']} outside the site")
    for i, a in enumerate(masses):
        for b in masses[i + 1:]:
            if a.get("group") and a.get("group") == b.get("group"):
                continue                        # parts of one building (the Hondo's railings stand on its porch)
            if _overlap(a, b):
                issues.append(f"{a['id']} overlaps {b['id']}")
    rows = {s: sorted((m for m in masses if m["id"].startswith(f"shops-{s}")), key=lambda m: m["min"][2]) for s in "we"}
    for s, side in rows.items():
        gaps = [round(b["min"][2] - a["max"][2], 3) for a, b in zip(side, side[1:])]
        if any(g < need - 1e-6 for g, need in zip(gaps, ROW_GAPS)) or len(gaps) != len(ROW_GAPS):
            issues.append(f"shops-{s} gaps {gaps}")
    for w, e in zip(rows["w"], rows["e"]):
        if e["min"][0] - w["max"][0] < 2 * STREET_HALF - 1e-6:
            issues.append(f"street narrower than {2 * STREET_HALF} m at {w['id']}")
    backs = [m for m in masses if m["id"].startswith("back-")]
    for r in rows["w"] + rows["e"]:
        for b in backs:
            if r["min"][2] < b["max"][2] and b["min"][2] < r["max"][2] and (r["min"][0] < 0) == (b["min"][0] < 0):
                gap = r["min"][0] - b["max"][0] if r["min"][0] < 0 else b["min"][0] - r["max"][0]
                if gap < BACK_ALLEY_MIN - 1e-6:
                    issues.append(f"back alley narrower than {BACK_ALLEY_MIN} m between {r['id']} and {b['id']}")
    far = sorted((b for item in data["backdrop"] for b in item.get("boxes", [])), key=lambda b: b["min"][0])
    for i, a in enumerate(far):                  # stage 6: far boxes never overlap in plan (sweep along X)
        for b in far[i + 1:]:
            if b["min"][0] >= a["max"][0] - 1e-6:
                break
            if _overlap(a, b):
                issues.append(f"backdrop {a['id']} overlaps {b['id']}")
    band, park = avenue_band(AVENUE_CLEAR), park_polygon()          # r13a (決めたこと 5, 6)
    issues += [f"{b['id']} stands on the avenue" for b in far if _in_plan(b, band)]
    issues += [f"{b['id']} stands on the park" for b in far if _in_plan(b, park)]
    site = {"min": [-OUTER_X[1], 0.0, SITE_Z0], "max": [OUTER_X[1], 0.0, MASS_Z1]}
    river = {"min": [-RIVER_HALF_X, 0.0, RIVER_Z[0]], "max": [RIVER_HALF_X, 0.0, RIVER_Z[1]]}
    for item in data["backdrop"]:
        for b in item.get("boxes", []):
            if _overlap(b, site):
                issues.append(f"{b['id']} inside the site")
            if _overlap(b, river):
                issues.append(f"{b['id']} stands in the river")
            if max(math.hypot(x, z) for x in (b["min"][0], b["max"][0]) for z in (b["min"][2], b["max"][2])) > GROUND_RADIUS:
                issues.append(f"{b['id']} beyond the ground ring")
    for v in data["viewpoints"]:
        for m in masses:
            inside = m["min"][0] < v[0] < m["max"][0] and m["min"][2] < v[2] < m["max"][2]
            passage = m["kind"] == "gate" and abs(v[0] - centre_x(m)) < m["opening"]["half_width"]
            if inside and not passage and m["kind"] != "porch":
                issues.append(f"viewpoint {v} inside {m['id']}")
    return issues


# --------------------------------------------------------------------------- sightlines (Spec 8.1)


def ray_hit_distance(origin, direction, box_min, box_max) -> float | None:
    t0, t1 = -math.inf, math.inf
    for i in range(3):
        if abs(direction[i]) < 1e-12:
            if not box_min[i] <= origin[i] <= box_max[i]:
                return None
            continue
        a = (box_min[i] - origin[i]) / direction[i]
        b = (box_max[i] - origin[i]) / direction[i]
        t0, t1 = max(t0, min(a, b)), min(t1, max(a, b))
    if t1 < max(t0, 0.0):
        return None
    return max(t0, 0.0)


def _by_bearing(v: Sequence[float], occluders: list[dict[str, Any]], bearings: list[int]) -> list[list[dict[str, Any]]]:
    """For each of ``bearings`` (sorted, in 0..360) the occluders whose plan a ray from ``v`` on that bearing can
    cross, whatever its elevation: those whose corners' bearings from ``v`` span it (all of them when ``v`` stands on
    the plan). Only narrows down which boxes a ray is tested against (``sightline_failures``)."""
    out: list[list[dict[str, Any]]] = [[] for _ in bearings]
    for o in occluders:
        (x0, _, z0), (x1, _, z1) = o["min"], o["max"]
        if x0 - 1e-6 <= v[0] <= x1 + 1e-6 and z0 - 1e-6 <= v[2] <= z1 + 1e-6:
            for hits in out:
                hits.append(o)
            continue
        mid = bearing_from((v[0], v[2]), (x0 + x1) / 2, (z0 + z1) / 2)
        offs = [(bearing_from((v[0], v[2]), x, z) - mid + 180.0) % 360.0 - 180.0 for x in (x0, x1) for z in (z0, z1)]
        lo, span = (mid + min(offs) - 1e-6) % 360.0, max(offs) - min(offs) + 2e-6
        for start, stop in ((lo, min(lo + span, 360.0)), (0.0, lo + span - 360.0)):
            for i in range(bisect.bisect_left(bearings, start), bisect.bisect_right(bearings, stop)):
                out[i].append(o)
    return out


def sightline_failures(data: dict[str, Any], *, step_deg: int = 5, elevations: tuple[float, ...] = (0.0, 3.0)) -> list[dict]:
    """Every ray from every viewpoint must hit an occluder inside the ground ring (Spec 8.1), so the ground disc's edge
    never shows. r13 Ruling 16: across the river the user asked for a low slum under open sky. A ray over the horizon
    may pass over it: it counts as closed when the horizon ray (elevation 0) from the same viewpoint on the same bearing
    first meets, inside the ring, an occluder marked ``open_sky`` (the slum's cards, the forest)."""
    bearings = list(range(0, 360, step_deg))
    failures = []
    for v in data["viewpoints"]:
        for az, near in zip(bearings, _by_bearing(v, data["occluders"], bearings)):
            a = math.radians(az)

            def first(el: float) -> tuple[float, dict[str, Any]] | None:
                e = math.radians(el)
                d = (math.cos(e) * math.sin(a), math.sin(e), math.cos(e) * math.cos(a))
                hits = [(t, o) for o in near if (t := ray_hit_distance(v, d, o["min"], o["max"])) is not None]
                hit = min(hits, key=lambda h: h[0], default=None)
                return hit if hit is not None and hit[0] <= data["ground_radius"] else None

            horizon = first(0.0)
            for el in elevations:
                if (horizon if el == 0.0 else first(el)) is not None:
                    continue
                if el > 0.0 and horizon is not None and horizon[1].get("open_sky"):
                    continue
                failures.append({"view": v, "az": az, "el": el})
    return failures


def write_layout(path: Path, far_clip: float | None = FAR_CLIP) -> dict[str, Any]:
    data = build_layout(far_clip)
    if issues := validate_layout(data):
        raise ValueError(f"layout invalid: {issues[:5]}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return data


if __name__ == "__main__":
    write_layout(PROJECT_ROOT / "content" / "asakusa01" / "layout.json")
