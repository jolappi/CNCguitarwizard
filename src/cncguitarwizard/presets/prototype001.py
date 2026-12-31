"""Locked but configurable parameters for the first complete neck."""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from typing import Any, Literal, cast

from ..cam.planar import (
    EdgeGrid,
    PolygonIndex,
    distance_to_boundary,
    offset_polygon,
    segment_distance,
    simplified,
)
from ..geometry.body import (
    BRIDGE_MAX_STRINGS,
    BRIDGE_MIN_STRINGS,
    BodySolid,
    BridgeHardware,
    BridgeMounting,
    BridgeSpec,
    CarvedTop,
    Cavity,
    Contour,
    ContourCut,
    CoverPlate,
    DrilledHole,
    EdgeProfile,
    Engraving,
    EpoxyTray,
    FlameStrapGuide,
    FloydRoseSpec,
    HardtailSpec,
    HeadlessBridgeSpec,
    HeelRelief,
    JackHole,
    KahlerBridgeSpec,
    LoProEdgeSpec,
    RearCavity,
    SideHole,
    SingleStringBridgeSpec,
    SteppedTop,
    TracedCavity,
    TracedOutline,
    TuneOMaticSpec,
    VintageTremoloSpec,
    les_paul_jack_plate,
    mirrored_hardware,
    neck_through,
    outlines_overlap,
    plateau_round,
    turned_hardware,
)
from ..geometry.body.body_solid import (
    COVER_EDGE_WALL,
    EDGE_RIM_TOLERANCE,
    NECK_PLATE_EDGE_WALL,
)
from ..geometry.body.chambers import CHAMBER_WALL, plan_chambers
from ..geometry.body.edges import AROUND_GAP, eased_roundovers
from ..geometry.body.neck_through import NeckThrough
from ..geometry.body.wiring import WireSpace, Wiring, plan_wiring
from ..geometry.exceptions import (
    BodyGeometryError,
    FretboardGeometryError,
    GeometryException,
    HeadstockGeometryError,
    NeckGeometryError,
)
from ..geometry.fret import FretCalculator
from ..geometry.fretboard import (
    Fretboard,
    FretboardScallops,
    FretboardSurface,
    FretLayout,
    FretSkew,
    ImportedMarker,
    InlayLayout,
    InlayStyle,
)
from ..geometry.fretboard.inlay_layout import DEFAULT_MIXED
from ..geometry.fretboard.runes import DEFAULT_RUNES
from ..geometry.fretboard.viking import DEFAULT_VIKINGS
from ..geometry.lettering import FontName, text_lines
from ..geometry.neck import (
    DEFAULT_HEEL_LINES,
    DEFAULT_ROOT_LINES,
    LOCKING_NUT_SPECS,
    BackTransition,
    Centerline,
    HeadstockAngleReference,
    HeadstockPlan,
    HeadstockSolid,
    LockingNut,
    NeckBackSurface,
    NeckOutline,
    Side,
    TrussRodChannel,
    TunerHole,
    TunerLayout,
    VintageTrussRod,
    Volute,
    default_transition_lines,
    default_volute_lines,
    drawn_back_line,
    mirrored_line,
    straight_span,
)
from ..geometry.neck.locking_nut import (
    MIN_ZERO_FRET_WOOD,
    MIN_ZERO_FRET_WOOD_LOCKING,
)
from ..geometry.neck.nut_jig import (
    NutSlotJig,
    default_gauges,
    nut_slot_jig,
    resolved_gauges,
)
from ..geometry.neck.outline import HEEL_FLARE_SAMPLES, clip_to_heel_end
from ..geometry.neck.reinforcement import CLEARANCE as CARBON_ROD_CLEARANCE
from ..geometry.neck.reinforcement import CarbonRods
from ..geometry.neck.side_profile import MIN_PROFILE_EXPONENT
from ..geometry.neck.truss_rod import LEAST_WHEEL_GAP, WHEEL_GAP, wheel_room
from ..geometry.primitives import (
    ROUND,
    DrawnPoint,
    Point2D,
    Point3D,
    drawn_points,
    drawn_polygon,
    moved,
    open_catmull_rom,
    point_in_polygon,
    rounded_polygon_points,
)
from .body_shapes import (
    BASS_BODY,
    BODY_WIDENING_PER_STRING,
    GUITAR_BODY,
    SG_PICKGUARDS,
    BodyShapeSpec,
    mirrored_shape,
    widened_shape,
)
from .controls import (
    GENERATED_REAR_LAYOUTS,
    SCREW_CLEARANCE,
    SCREW_SPOT_DEPTH,
    SCREW_SPOT_DIAMETER,
    ControlFeatures,
    ControlLayout,
    battery_features,
    control_features,
    rear_cover,
)
from .engraving import (
    EngravingArea,
    EngravingPattern,
    pattern_lines,
    pattern_pockets,
)
from .pickguard import (
    PICKGUARD_STYLES,
    SADDLE_REACH,
    Pickguard,
    PickguardStyleName,
    check_on_body,
    clear_of_bridge,
    clear_of_truss_rod,
    guard_outline,
    pickguard,
)
from .pickguard import automatic_points as automatic_pickguard_points
from .pickup_frames import (
    FRAME_CLEARANCE,
    FRAME_EDGE_MARGIN,
    FRAME_MIN_BORDER,
    FRAME_POINTS,
    PICKUP_FRAME_STYLES,
    FrameDirection,
    FramePlacing,
    KeptRegion,
    PickupFrame,
    PickupFrameStyle,
    fitted_frame,
    frame_outline,
    frame_placing,
    frame_problem,
    frame_zones,
    nearest_the_neck,
    outline_area,
    pickup_frame,
)
from .pickups import (
    PICKUP_CONFIGURATIONS,
    PickupConfiguration,
    PickupType,
    pickup_half_length,
    pickup_openings,
    pickup_route,
    pickup_screws,
    pickup_stretch,
)
from .truss_rod_covers import (
    TRUSS_ROD_COVER_SIZES,
    TrussRodCoverStyle,
    check_custom_cover,
    truss_rod_cover_shape,
)

HEADSTOCK_ENGRAVING_SETBACK = 20.0
"""How far behind the nut's seat the headstock lettering sits by default."""

HEADSTOCK_ENGRAVING_CLEARANCE = 2.0
"""Least gap between the headstock lettering and the face's edge, the
nut's seat, a tuner hole or the truss rod adjuster's trough, in mm."""

MIN_HEADLESS_LENGTH = 25.0
"""The shortest headless headpiece: the neck's nut-end blend needs it."""

MAX_FRETBOARD_BINDING = 3.0
"""The thickest fretboard binding accepted, in mm."""

MAX_FRET_SLOT_END_INSET = 4.0
"""The furthest blind fret slots may stop short of the board's edges, in
mm: the outer strings run 3 to 4 mm in from them, and each fret's tang
must still hold it down under its string."""

ENGRAVING_WALL = 3.0
"""Least wood the engraving leaves over a cavity routed from the back, in
mm; a cavity reaching nearer the top is engraved round."""

CONTOUR_LINE_SAMPLES = 8
"""Samples per span of a drawn arm contour's line (``arm_contour_points``)."""

Instrument = Literal[
    "electric_guitar",
    "seven_string_guitar",
    "eight_string_guitar",
    "bass_guitar",
    "five_string_bass",
    "headless_guitar",
    "headless_bass",
]
"""Which instrument's defaults a parameter set starts from."""

MAX_FRET_SLANT_ANGLE = 10.0
"""The largest fret slant accepted, in degrees."""

BOARD_HEEL_OVERRUN = 2.0
"""How far past the heel's end, in mm, a board running on to it is made
before it is cut back to it (``fretboard_end`` "heel")."""

RUNS_THROUGH_HEEL_FLARE = 54.0
"""How far ahead of the heel end, in mm, a neck run through the body flares
out to a heel wider than its taper: it has no mounting block to flare along
(``heel_mounting_length``), so as far as the default one."""

MIN_FRETS_PER_OCTAVE = 5
"""The fewest equal steps an octave may be divided into (``frets_per_octave``)."""

MAX_FRETS_PER_OCTAVE = 72
"""The most equal steps an octave may be divided into: 72, a twelfth-tone
neck's (its frets still some 1.5 mm apart two octaves up a 25 in scale)."""

NECK_FERRULE_BODY_WALL = 1.0
"""Least wood, in mm, between a neck-bolt ferrule and the body's edge, and
between two ferrules."""

NECK_BOLT_MIN_WOOD = 5.0
"""Least wood, in mm, a neck-bolt ferrule's counterbore (sunk into a heel
relief's surface) leaves over the neck pocket for the bolt to pull on."""

FENDER_HEEL_END_RADIUS = 127.0
"""A round (Fender Stratocaster) heel end's arc across it, in mm (5 in)."""

FENDER_HEEL_CORNER_RADIUS = 6.35
"""A round heel end's corners, blending its arc into the sides, in mm
(1/4 in)."""

NECK_PLATE_RELIEF_GAP = 2.0
"""Flat back, in mm, an automatic heel relief leaves round a neck plate."""

ROUNDOVER_PLATE_CLEARANCE = 6.0
"""How much further than its wall from a neck plate the back's roundover
stops short of it, where the plate sits too near the edge for it, in mm:
the ball nose's room (a 6 mm one, the cut ending in its round)."""

BEVEL_NECK_CLEARANCE = 5.0
"""How far, in mm, a bevel all round the edge keeps from the neck: the
edge within that of the neck's sides ahead of the heel end is left square."""

HEEL_BEVEL_SIDE_RUN = 15.0
"""How far in from its line a heel bevel with no plate on it reaches its
slope, in mm: its sides rise to the face at the line, not a wall
(``HeelRelief.side_run``)."""

NECK_BOLT_MARK_DEPTH = 1.0
"""How deep, in mm, the CNC marks a tilted neck plate's bolt into its bevel
for the hand drill to start in."""

SWITCH_SHAFT_HOLE_DIAMETERS: dict[str, float] = {
    "toggle": 12.7,
    "micro": 6.35,
}
"""The pickup selector's bushing hole, in mm: a 3-way toggle's 1/2 in, a
micro (mini) toggle's 1/4 in."""

SCALLOP_INLAY_KEEP = 1.0
"""How much of an inlay, in mm, a scallop over it must leave."""

DRAWN_JOINT_TIP_CLEARANCE = 10.0
"""How far short of the headstock's tip, in mm, its drawn root's lines
must stay: the headstock's own rows run on from there to the tip."""

DRAWN_JOINT_SWING = 0.5
"""How far inside its limits, in mm, a drawn joint's line is kept where
the smooth curve through its points swings past them."""

FLAT_HEADSTOCK_FACE_DROP = 4.0
"""How far a flat headstock's face is set below the glue face, in mm: its
16 mm in the bottom of a 20 mm blank below the fretboard, so the strings
break over the nut toward the tuners."""

BATTERY_SHIFT = 90.0
"""How far, in mm, a battery box may slide from where its shape puts it to
clear the controls (see ``Prototype001Parameters._moved_battery``)."""

BATTERY_SHIFT_STEP = 3.0
"""The battery box's search steps, in mm."""

BATTERY_TURNS: tuple[float, ...] = (0.0, -15.0, 15.0, -30.0, 30.0, 90.0)
"""How far, in degrees, a battery box may also turn as it slides."""

BATTERY_TURN_COST = 0.5
"""A turn's cost against sliding, in mm per degree: 15 degrees weighs as
much as 7.5 mm."""

BATTERY_GRID = 10.0
"""The whole-body search's grid, in mm, where nothing near clears."""

STRAP_GUIDE_STRAP_ANGLES = (60.0, 50.0, 70.0, 40.0, 80.0, 30.0)
"""How the strap runs from the tail's strap button over the back to an
unplaced strap guide, in degrees from the neck's axis toward the bass
side (toward the neck and the bass edge): tried in turn, 60 first, as on
the Design by Jone guitar."""

STRAP_GUIDE_EXIT_ANGLES = (80.0, 70.0, 90.0, 60.0)
"""How the strap leaves a strap guide toward the player's back, in
degrees from the neck's axis toward the bass side: the guide's channel
turns it nearly straight up over the bass edge, its bar square to it;
tried in turn, 80 first."""

STRAP_GUIDE_EDGE_STEP = 6.0
"""How far apart, in mm along the strap, an unplaced strap guide's spots
are tried: from where the strap leaves the bass edge back toward its
button."""

STRAP_GUIDE_BUTTON_CLEAR = 30.0
"""The least distance, in mm, from the tail's strap button to an unplaced
strap guide's centre."""

CONTROL_CLEARANCE_SHIFT = 20.0
"""How far, in mm, a generated control cavity may move out from the
centreline to clear a deep top route (see ``_placed_controls``)."""

POCKET_MOUTH = 2.0
"""How far ahead of the body's front edge the neck pocket starts, in mm,
where the body reaches further forward than ``body_neck_pocket_length``:
the pocket always opens through the front."""

JACK_DEFAULT_DEPTH = 55.0
"""The jack bore's length, in mm, when it aims at no control cavity."""

JACK_CAVITY_OVERRUN = 3.0
"""How far the jack bore runs on past the control cavity's wall, in mm."""

JACK_CUP_DIAMETER, JACK_CUP_DEPTH = 22.2, 25.0
"""A cup jack's or an Electrosocket's 7/8 in counterbore, 1 in deep, in mm."""

JACK_STRAT_DIAMETER, JACK_STRAT_DEPTH, JACK_STRAT_WALL = 25.4, 32.0, 4.0
"""A Stratocaster style jack's cavity under its top plate: a 1 in round
pocket this deep, this much wood from the body's edge, in mm."""

JACK_OVAL_RADIUS, JACK_OVAL_WIDTH, JACK_OVAL_TIPS = 76.2, 24.0, (6.76, 9.53)
"""A Stratocaster's jack route under its oval plate (about 80.5 x 31.3 mm,
its screws 71 mm apart), as the user's Stratocaster drawing has it
(stratbody.dxf): a football of two 3 in arcs this wide apart at the
middle, its tips rounded 6.76 mm toward the edge and 3/8 in inward,
60.7 mm long, in mm; ``JACK_STRAT_DEPTH`` deep."""

PICKUP_RING_REACH = 12.0
"""How far a pickup's mounting ring reaches past its route, in mm (a
humbucker's ring is about 92 x 45 mm over its 70 x 40 mm route, the ears
included): a carved top's plateau reaches that far round every pickup."""

PICKUP_RING_KEEP = 7.0
"""How far past its route a pickup's ring is held flat however near the
edge it comes, in mm: the ring itself, about 2.5 mm past a humbucker's
route at the sides and 3 to 5 at the ends, and a grid cell (2 mm) so it
reads flat right to its edge. (``PICKUP_RING_REACH``
is the plateau's generous margin; held that wide by a cutaway it left the
top a few mm to fall its whole height, a wall by the binding.)"""

ROUTE_LAP = 6.5
"""How far the neck pocket runs into the neck pickup's route, in mm
(``body_neck_pickup_against_neck``): past the corners a 12.7 mm end mill
leaves in its end."""

FRAME_STOP_TOLERANCE = 0.25
"""How far from the neck's end a frame that stops the neck may lie, in mm."""

CARVE_KEEP_MARGIN = 3.0
"""How far a carved top's plateau reaches round the neck pocket and the
truss-rod access, in mm."""

CARVE_MIN_FALL = 25.0
"""The shortest fall a carved top aims for from its plateau to its rim, in
mm: where the plateau comes nearer the edge, the rim narrows (down to its
``edge_rim``) to leave the fall that room."""

CARBON_ROD_SIZES: dict[str, tuple[float, float]] = {
    "3.2x6.35": (3.2, 6.35),
    "4x4": (4.0, 4.0),
    "3.2x9.5": (3.2, 9.5),
}
"""Carbon fibre bar sections by name: (width, height), in mm."""

CARBON_ROD_GAP = 3.0
"""Wood between a carbon rod's channel and the truss rod's route when the
rods' offset is automatic, in mm."""

CARBON_ROD_WALL = 2.0
"""The least wood between a carbon rod's channel and the truss rod's route
or the neck's side, in mm."""

CARBON_ROD_FLOOR = 2.0
"""The least wood under a carbon rod's channel, to the neck's back, in mm."""

NECK_THROUGH_MARGIN = 3.0
"""Wood a neck-through block keeps beside the pickup and bridge routes and
holes it carries, in mm (its automatic width)."""

NECK_THROUGH_BLOCK_FEATURES: tuple[str, ...] = (
    "Bridge",
    "Tailpiece",
    "String",
    "Floyd",
    "Kahler",
)
"""What a neck-through block carries besides the pickups: the bridge's
routes and holes, by name."""

NECK_THROUGH_EDGE_REACH = 12.0
"""How far past a neck-through glue line a part's edge finish (a
roundover, a binding) runs on into its waste, in mm."""

NECK_ANGLE_TUNE_O_MATIC = 2.0
"""A Tune-o-matic's neck angle on the flat top, in degrees (2-2.5 is usual;
a carved Les Paul top takes 3-5)."""

MAX_NECK_ANGLE = 6.0
"""The steepest neck angle accepted, in degrees."""

MIN_WHEEL_FRET_WOOD = 3.0
"""The least fretboard left between the last fret's slot and a spoke wheel's
recess in the board's end, in mm: wood for the fret to be pressed into."""

MIN_WHEEL_SPACE_WOOD = 0.7
"""The least fretboard left between a spoke wheel's recess between the last
two frets and either one's slot, in mm: a 6 mm wheel's recess just fits the
last space of 24 frets on a 609.6 mm scale."""

TRUSS_ROD_MIN_FLOOR = 1.0
"""Wood left under a truss rod's channel, and under a headstock-adjusted
standard rod's deepest pocket, in mm: the neck is made thick enough for it."""

VINTAGE_ROD_DIAMETER = 4.76
"""A vintage (back-routed) truss rod's diameter, in mm (3/16 in)."""

VINTAGE_ROD_END_DEPTH = 4.0
"""A vintage rod's axis below the neck's top at its ends, in mm: its side
nearest the fretboard 1.6 mm under the glue face."""

VINTAGE_ROD_BOW = 2.5
"""How much deeper a vintage rod lies in the middle than at its ends, in
mm: its channel's curve."""

VINTAGE_PLUG_WIDTH = 11.0
"""A vintage rod's teardrop plug's width at its round end, in mm."""

VINTAGE_PLUG_LENGTH = 30.0
"""A vintage rod's teardrop plug's length, from its round end to the
channel's width, in mm."""

VINTAGE_ROD_WALL = 1.5
"""Least wood, in mm, between a vintage rod and the neck's top over its
anchor end, where the top starts down onto the headstock's face."""

VINTAGE_STRIP_MIN = 3.0
"""Least walnut, in mm, between a vintage rod and the neck's back: the
strip's thinnest, once the back is carved."""

BULLET_NUT_DIAMETER = 7.9
"""A 1970s bullet truss rod's nut's diameter, in mm (5/16 in): it sits on
the rod's axis in a trough behind the nut."""

BULLET_NUT_LENGTH = 12.7
"""The bullet nut's length along the rod, in mm (1/2 in), ahead of the
rod's channel."""

BULLET_KEY_ROOM = 6.0
"""How far the bullet's trough runs on ahead of it, in mm: room for the
adjusting key (a 3/16 in hex) to go into its end."""

BULLET_SEAT = 1.0
"""How far the bullet's trough reaches on over the rod's channel, in mm:
the rod's end goes through into it, the walnut under it there."""

BULLET_BORE_DIAMETER = 5.0
"""The bore a bullet rod's threaded end goes through from its trough to
its channel, in mm: drilled from the headstock along the rod, a hair
wider than the 3/16 in rod."""

BULLET_HOLE_DIAMETER = 8.5
"""The hole a bullet nut lies in under the nut when it is drilled by hand
(``truss_rod_bullet_drilled``), in mm: a hair wider than the 5/16 in nut,
so it turns."""

BULLET_HOLE_WALL = 0.25
"""Wood left over a drilled bullet's hole, under the glue face, in mm: the
rod's axis is set down to keep it, a skin the fretboard (or the nut)
covers should it break (a deeper rod would thin a slim neck's walnut)."""

STEP_EDGE_SLACK = 3.0
"""How near the body's edge drawn step lines may cross, in mm: where they
converge on the edge (the sliver between them is cut with the outer
band)."""

STEP_ROUND_SAMPLES = 8
"""Points along each side of a drawn step line that meets a round point."""

STEP_OUTLINE_TOLERANCE = 0.05
"""How far a stepped top's boundaries may stray from the outline's own
offset, in mm (the outline is simplified that much first)."""

PICKGUARD_CONTROL_LAP = 6.0
"""How far a pickguard reaches past the control cavity under it, at least,
in mm (pickguard-mounted controls are moved to leave it room)."""

PICKGUARD_CONTROL_GAP = 3.0
"""Wood kept between a pickguard control cavity and the other top routes."""

PICKGUARD_CONTROL_SHIFT = 40.0
"""How far pickguard-mounted controls may move to fit under a guard, in mm."""

PICKGUARD_CONTROL_TURNS = (0.0, 10.0, -10.0, 20.0, -20.0, 30.0, -30.0)
"""The turns (degrees) tried, in order, for controls that do not fit
under a guard square."""

SQUARE_JACK_REACH = 60.0
"""The longest bore, in mm, a jack in the edge is bored square into a rear
control cavity (``_jack_square_into``)."""

REAR_STRAT_TURNS = (-10.0, 10.0, -20.0, 20.0, -30.0, 30.0)
"""The turns (degrees) tried for a Stratocaster's controls from the back
(``body_controls`` "strat_rear") that moving alone does not clear."""

MAX_PICKUP_ANGLE = 45.0
"""How far a pickup may be turned about its centre, either way, in degrees."""

MAX_MULTISCALE_RATIO = 1.15
"""The longest bass scale accepted, as a multiple of the treble scale."""

FLOYD_ROSE_NUTS: dict[int, Literal["r2", "r7", "r8"]] = {6: "r2", 7: "r7", 8: "r8"}
"""The locking nut ``locking_nut`` "auto" fits a Floyd Rose (or a six-string
Lo-Pro Edge) with, per string count."""

HeadstockStyle = Literal[
    "3+3",
    "6_inline",
    "6_inline_reverse",
    "4+2",
    "2+4",
    "2+2",
    "4_inline",
    "4_inline_reverse",
    "4+1",
    "1+4",
    "3+2",
    "2+3",
    "5_inline",
    "5_inline_reverse",
    "4+3",
    "3+4",
    "7_inline",
    "7_inline_reverse",
    "4+4",
    "8_inline",
    "8_inline_reverse",
]
"""Tuner arrangements: bass+treble counts; "reverse" puts the row on the treble side."""

HEADSTOCK_STYLES: dict[str, tuple[int, int]] = {
    "3+3": (3, 3),
    "6_inline": (6, 0),
    "6_inline_reverse": (0, 6),
    "4+2": (4, 2),
    "2+4": (2, 4),
    "2+2": (2, 2),
    "4_inline": (4, 0),
    "4_inline_reverse": (0, 4),
    "4+1": (4, 1),
    "1+4": (1, 4),
    "3+2": (3, 2),
    "2+3": (2, 3),
    "5_inline": (5, 0),
    "5_inline_reverse": (0, 5),
    "4+3": (4, 3),
    "3+4": (3, 4),
    "7_inline": (7, 0),
    "7_inline_reverse": (0, 7),
    "4+4": (4, 4),
    "8_inline": (8, 0),
    "8_inline_reverse": (0, 8),
}
"""Tuner counts on the (bass, treble) side for every headstock style."""

HEADSTOCK_RESERVES: dict[
    str, tuple[tuple[float | None, float | None], tuple[float | None, float | None]]
] = {
    "6_inline": ((36.0, None), (35.0, 60.0)),
    "6_inline_reverse": ((36.0, None), (35.0, 60.0)),
    "4+2": ((36.0, 15.0), (40.0, 30.0)),
    "2+4": ((36.0, 15.0), (40.0, 30.0)),
    "4_inline": ((40.0, None), (45.0, 60.0)),
    "4_inline_reverse": ((40.0, None), (45.0, 60.0)),
    "4+1": ((40.0, 15.0), (45.0, 30.0)),
    "1+4": ((40.0, 15.0), (45.0, 30.0)),
    "3+2": ((40.0, 15.0), (45.0, 30.0)),
    "2+3": ((40.0, 15.0), (45.0, 30.0)),
    "5_inline": ((40.0, None), (45.0, 60.0)),
    "5_inline_reverse": ((40.0, None), (45.0, 60.0)),
    "4+3": ((36.0, 15.0), (40.0, 30.0)),
    "3+4": ((36.0, 15.0), (40.0, 30.0)),
    "7_inline": ((36.0, None), (35.0, 60.0)),
    "7_inline_reverse": ((36.0, None), (35.0, 60.0)),
    "8_inline": ((36.0, None), (35.0, 60.0)),
    "8_inline_reverse": ((36.0, None), (35.0, 60.0)),
}
"""Least (shoulder, tip) half-widths kept on the row side and the other side.

``None`` leaves that end to the edge fitted through the holes.

Wood left in the blank so a traditional outline can still be carved from
it: a Strat headstock's treble lobe beside a six-in-line row (the row's
own edge follows its posts, which sit on the strings' lines and so run
diagonally across the centreline), a Music Man's root lobe and narrow tip
around 4+2. A 3+3 has no reserve; its edges follow the holes exactly.
"""


HEEL_LINE_SETTINGS = {"flat": "heel_root_flat_points", "neck": "heel_root_neck_points"}
"""The setting each of the heel's drawn lines is kept in."""

ROOT_LINE_SETTINGS = {
    "flat": "headstock_root_flat_points",
    "neck": "headstock_root_neck_points",
}
"""The setting each of the headstock's drawn root lines is kept in."""


@dataclass(frozen=True, slots=True)
class Prototype001Geometry:
    """Contain every backend-independent component of Prototype001."""

    neck_outline: NeckOutline
    neck_surface: NeckBackSurface
    fretboard_surface: FretboardSurface
    fret_layout: FretLayout
    truss_rod_channel: TrussRodChannel
    headstock: HeadstockSolid
    tuner_layout: TunerLayout
    inlay_layout: InlayLayout
    body: BodySolid
    fret_slot_width: float
    fret_slot_depth: float
    tuner_chamfer_depth: float
    joint_fillet_radius: float
    headstock_root_swell: float
    nut_end_u_trim_depth: float
    nut_end_u_side_fillet_radius: float
    headstock_outer_d_profile_guide_extension: float
    heel_nose_radius: float
    heel_block_start_offset: float
    covers: tuple[CoverPlate, ...] = ()
    """Cavity covers and control plates, each cut from sheet."""
    locking_nut: LockingNut | None = None
    """The top-mounted locking nut, or ``None`` for a plain nut."""
    fretboard_binding_width: float = 0.0
    """The binding strips' thickness along the board's long edges (0: none)."""
    headstock_engraving: Engraving | None = None
    """Lettering engraved into the headstock face, or ``None``."""
    neck_tilt: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)
    """The neck's back-tilt in degrees, the ``(x, z)`` it turns about, and
    how far it then stands proud of the top (``neck_lift``)."""
    neck_through: NeckThrough | None = None
    """A neck-through body's block and wings, or ``None`` for a bolt-on neck."""
    carbon_rods: CarbonRods | None = None
    """The carbon fibre bars beside the truss rod, or ``None``."""
    set_neck: bool = False
    """Whether the neck is glued into its pocket (no bolts)."""
    nut_jig: NutSlotJig | None = None
    """The nut-slot filing jig, cut from sheet, or ``None``."""
    vintage_truss_rod: VintageTrussRod | None = None
    """A vintage truss rod laid in from the neck's back, its walnut strip
    and plug, or ``None`` for one routed from the top."""
    fretboard_scallops: FretboardScallops | None = None
    """The playing surface hollowed between the frets, or ``None``."""
    volute: Volute | None = None
    """The volute carved into the headstock's back behind the nut, or
    ``None``."""
    fretboard_one_piece: bool = False
    """Whether the fretboard is cut from the neck's own wood (a one-piece
    neck): no board glued on."""


@dataclass(frozen=True, slots=True)
class BodyLayout:
    """A body's outline and every feature cut into it, not yet validated.

    Args:
        heel_end: X of the neck pocket's end; shape placements are
            measured from here.
        outline: The body silhouette.
        neck_pocket: The pocket the neck heel sits in.
        bridge_pickup: The bridge pickup route, or ``None``.
        neck_pickup: The neck pickup route, or ``None``.
        bridge_mounting: Bridge reference line and pivot studs.
        jack_hole: The output jack bore, or ``None`` with the jack on a
            control plate.
        control_cavity: The rear control cavity with its cover recess.
        switch_cavity: The rear switch cavity with its cover recess.
        extra_cavities: The bridge's top routes, and a Stratocaster style
            jack's cavity.
        holes: Drilled holes (switch, pots, pickup screws, bridge).
        through_cavities: Routes that open into a rear cavity.
        extra_rear_cavities: The bridge's rear cavities.
        middle_pickup: The middle pickup route, or ``None``.
        rear_holes: Holes drilled from the back (the neck-bolt ferrules
            and bolt holes).
        controls: The electronics layout's cavities, screw spots and
            cover plates (see ``controls.control_features``).
        top_edge: The top edge's roundover or binding channel.
        back_edge: The back edge's roundover or binding channel.
        contours: The arm contour, belly cut and leg contour that are
            switched on.
        truss_rod_access: The notch past the neck pocket for a
            heel-adjusted truss rod's spoke wheel, or ``None``.
        pickguard: The pickguard, or ``None`` (its plate is also one of
            the ``controls``' covers).
        bridge_footprint: What the bridge itself covers on the top past
            its routes (a Kahler's plate), or empty.
        engraving: The decorative pattern engraved into the top, or
            ``None`` (see ``body_engraving``).
        carved_top: The arched top, or ``None`` (see ``body_carved_top``).
        stepped_top: The top in levels along the edge, or ``None`` (see
            ``body_stepped_top``).
        pickup_centres: Each fitted pickup's position (``"neck"``,
            ``"middle"``, ``"bridge"``) and the X of its centre on the
            centreline, the point it turns about.
        side_holes: The holes drilled by hand at an angle, modelled: the
            bridge's sideways (a tremolo claw's screws) and a tilted neck
            plate's bolts.
        pickup_frames: A frame round every humbucker, or none (see
            ``body_pickup_frame``; their plates are also among the
            ``controls``' covers).
        neck_plate: The neck plate's outline on the back, or empty with
            ferrules (see ``body_neck_plate``).
        joint_notes: How to drill a tilted neck plate's bolts by hand, for
            the programs' notes, or none.
        epoxy_tray: The tray routed over the top for an epoxy pour, or
            ``None`` (see ``body_epoxy_tray_depth``).
        strap_guide: The flame strap guide on the back, or ``None`` (see
            ``body_strap_guide``); its parts are among the ``controls``'
            covers and its pilots among their back marks.
        chambers: The chambers routed into the core under a separate top,
            or none (see ``body_chambers``).
        problems: What the build refuses that the body editor draws anyway
            (a heel relief's corner line that falls outside the body, drawn
            as the U; neck bolts with no room, drawn where they are asked
            to go), each saying why.
    """

    heel_end: float
    outline: TracedOutline
    neck_pocket: TracedCavity
    bridge_pickup: TracedCavity | None
    neck_pickup: TracedCavity | None
    bridge_mounting: BridgeMounting
    jack_hole: JackHole | None
    control_cavity: RearCavity | None
    switch_cavity: RearCavity | None
    extra_cavities: tuple[Cavity, ...]
    holes: tuple[DrilledHole, ...]
    through_cavities: tuple[Cavity, ...]
    extra_rear_cavities: tuple[RearCavity, ...]
    middle_pickup: TracedCavity | None = None
    rear_holes: tuple[DrilledHole, ...] = ()
    controls: ControlFeatures = field(default_factory=ControlFeatures)
    top_edge: EdgeProfile = field(default_factory=EdgeProfile)
    back_edge: EdgeProfile = field(default_factory=EdgeProfile)
    contours: tuple[Contour, ...] = ()
    truss_rod_access: TracedCavity | None = None
    pickguard: Pickguard | None = None
    bridge_footprint: tuple[Point2D, ...] = ()
    engraving: Engraving | None = None
    carved_top: CarvedTop | None = None
    stepped_top: SteppedTop | None = None
    wiring: Wiring = field(default_factory=Wiring)
    bridge_notes: tuple[str, ...] = ()
    pickup_centres: tuple[tuple[str, float], ...] = ()
    side_holes: tuple[SideHole, ...] = ()
    pickup_frames: tuple[PickupFrame, ...] = ()
    neck_plate: tuple[Point2D, ...] = ()
    joint_notes: tuple[str, ...] = ()
    problems: tuple[str, ...] = ()
    epoxy_tray: EpoxyTray | None = None
    strap_guide: FlameStrapGuide | None = None
    chambers: tuple[TracedCavity, ...] = ()


@dataclass(frozen=True, slots=True)
class _BodySpaces:
    """The body's cavities and holes as the wiring and the chambers see them.

    Args:
        control: The cavity the pots are in, or ``None``.
        pickups: The pickup routes.
        switch: A switch cavity of its own, or ``None``.
        battery: A battery box, or ``None``.
        targets: The bridge's cavities and holes.
        obstacles: Every other cavity and hole.
        top_at: The top's height at a point.
        back_at: The back's height at a point, or ``None`` for a flat back.
    """

    control: WireSpace | None
    pickups: tuple[WireSpace, ...]
    switch: WireSpace | None
    battery: WireSpace | None
    targets: tuple[WireSpace, ...]
    obstacles: tuple[WireSpace, ...]
    top_at: Callable[[Point2D], float]
    back_at: Callable[[Point2D], float] | None

    @property
    def every(self) -> tuple[WireSpace, ...]:
        """Return every space."""
        return tuple(
            space
            for space in (
                self.control,
                *self.pickups,
                self.switch,
                self.battery,
                *self.targets,
                *self.obstacles,
            )
            if space is not None
        )


TRUSS_ROD_STOCK_LENGTHS: tuple[float, ...] = tuple(
    float(length) for length in range(300, 601, 20)
)
"""Truss rods as sold: 300 to 600 mm overall in 20 mm steps."""


@dataclass(frozen=True, slots=True)
class TrussRodFit:
    """How a truss rod fits the neck (see ``Prototype001Parameters.truss_rod_fit``).

    Args:
        longest: The longest rod, overall, the neck takes: its route from
            ``truss_rod_start`` (or the nut shelf) to the adjusting end.
        recommended: The longest stock length (``truss_rod_stock_lengths``)
            that fits, or ``None`` when none does.
        rod_length: The rod the neck is routed for: ``truss_rod_rod_length``,
            else ``recommended``; ``None`` when ``truss_rod_length`` sets
            the route directly.
        route_length: The routed channel, step and pocket together.
        outside: How much of the rod lies outside the route: a spoke
            wheel's head, and at the heel its sleeve in the bore; nothing
            without a wheel, the whole rod in the route.
    """

    longest: float
    recommended: float | None
    rod_length: float | None
    route_length: float
    outside: float


@dataclass(frozen=True, slots=True)
class _BatteryObstacles:
    """What a battery box must keep clear of besides the controls.

    Args:
        outline: The body outline its cover must lie in.
        top_cavities: The top routes its pockets must keep wood under.
        covers: Other rear covers (the bridge's) its cover must not meet.
        holes: Holes from the top that must not open into it.
        rear_holes: Holes from the back that must not meet it at all.
    """

    outline: tuple[Point2D, ...]
    top_cavities: tuple[Cavity, ...]
    covers: tuple[tuple[Point2D, ...], ...]
    holes: tuple[DrilledHole, ...]
    rear_holes: tuple[DrilledHole, ...]


@dataclass(frozen=True, slots=True)
class _HeadstockLayout:
    """The resolved headstock plan settings and tuner stations of a style."""

    length: float
    shoulder_width: float
    shoulder_shift: float
    tip_width: float
    tip_shift: float
    bass_sign: float
    stations: tuple[float, ...]
    sides: tuple[Side, ...] | None
    offsets: tuple[float, ...]


@dataclass(frozen=True, slots=True)
class Prototype001Parameters:
    """Define the complete first CNCguitarwizard neck in millimetres.

    First- and twelfth-fret thicknesses are total centerline dimensions from
    the playing surface to the neck back. Heel thickness describes neck wood
    below the separate fretboard, matching the specified 20 mm + fretboard.
    """

    # instrument names the defaults this set was made from (see
    # Prototype001Parameters.for_instrument); string_count is what the
    # tuner layout, bridge and pickups actually follow.
    instrument: Instrument = "electric_guitar"
    # handedness: "right" builds the instrument as drawn (every body
    # template and the default neck are right-handed: seen from the front
    # with the headstock to the left, the bass side, the long horn and the
    # switch at -Y, the controls and jack at +Y); "left" builds its mirror
    # image: the body shape, its electronics and contours, the bass side
    # (pickups, bridge, frets, inlays, tuners), a Floyd Rose's arm side and
    # a drawn headstock tip all flip to the other side of the centerline.
    # Designs stay stored as drawn; text is set again, never mirrored.
    handedness: Literal["right", "left"] = "right"
    string_count: int = 6
    scale_length: float = 609.6
    fret_count: int = 24
    # frets_per_octave divides each octave into that many equal steps:
    # 12, semitones, for an ordinary neck; more for a microtonal one (24
    # quarter tones; 19, 22 or 31 for other tunings), each fret 2^(1/N)
    # up the string, the octave always at half the scale. fret_count counts
    # its frets (48 for two octaves of quarter tones), perpendicular_fret
    # one of them; the markers (inlay_single_marker_frets and _double_)
    # are still counted in semitones, each on the fret nearest that pitch
    # (marker_frets), and the neck's carving stays set at its 1st and 12th
    # frets' places (a semitone and the octave up), whatever the fretting.
    frets_per_octave: int = 12
    # fret_slant_angle tilts every fret, and the fretboard's nut and far
    # ends with them, about the centerline (degrees; positive moves each
    # fret's treble end toward the bridge). Fret spacing stays exact on
    # the centerline; the bridge and pickups are unchanged.
    fret_slant_angle: float = 0.0
    # Multiscale (fanned frets): with bass_scale_length set, scale_length
    # is the treble (outermost string's) scale and bass_scale_length the
    # bass one; perpendicular_fret is square to the neck (0 = the nut).
    # Each fret runs straight through its exact positions on the two
    # outer strings, the centerline gets the mean scale, and the pickups
    # turn with the frets. The bridge stays square on the centerline
    # scale, each saddle set to its string's scale — except a
    # Tune-o-matic's posts, as its saddles have too little travel, which
    # always turn to the fanned bridge line (its stop-bar studs stay),
    # a hardtail's holes when body_bridge_follows_fan is on, and
    # single-string bridges, each standing at its own string's scale.
    # body_pickups_follow_fan turns the pickups to the frets: "auto" turns
    # them except with a Tune-o-matic, "yes" and "no" always and never.
    bass_scale_length: float | None = None
    perpendicular_fret: float = 7.0
    nut_width: float = 42.0
    final_fret_width: float = 56.0
    # heel_width: the neck's width at the heel's end; wider than the taper
    # reaches there, the neck and its fretboard flare out to it together
    # along the heel's mounting block (heel_mounting_length).
    heel_width: float = 56.0
    heel_mounting_length: float = 54.0
    # neck_joint: "bolt_on" screws the neck's heel into a pocket in the
    # body; "neck_through" runs the neck blank on through the body as a
    # centre block neck_through_width wide (empty: wide enough for the
    # pickup and bridge routes and holes, NECK_THROUGH_MARGIN each side),
    # the body's two wings cut from their own blanks and glued to its
    # sides. The neck's back then falls to the body's thickness over
    # neck_through_heel_ramp, reaching it where the body begins.
    # "one_piece" cuts the neck and the whole body from one blank, no
    # wings and no glue joints at all (as a neck-through whose block is the
    # whole body). "set" glues the heel into the pocket instead of bolting
    # it (Gibson style): no bolts, the pocket set_neck_glue_gap a side
    # round the heel for a tight glue joint; a neck angle is as for a
    # bolt-on neck.
    neck_joint: Literal["bolt_on", "set", "neck_through", "one_piece"] = "bolt_on"
    set_neck_glue_gap: float = 0.05
    neck_through_width: float | None = None
    neck_through_heel_ramp: float = 40.0
    heel_length: float = 4.0
    # neck_heel_end: the heel's end, square across the neck (a Telecaster's)
    # or "round" as a Stratocaster's: a FENDER_HEEL_END_RADIUS arc across
    # it blended into each side by FENDER_HEEL_CORNER_RADIUS corners. The
    # pocket's end follows it (its clearance round it, its end touching the
    # heel's on the centre), and so does a fretboard reaching the heel's
    # end. Not for a neck run through the body.
    neck_heel_end: Literal["square", "round"] = "square"
    # heel_corner_radius: how round a square heel end's two corners are. The
    # cutter leaves its own radius in the neck pocket's corners (3 mm under
    # a 6 mm end mill), where a sharp-cornered heel does not go down: the
    # default clears a 6 mm and a 1/4 in one. The pocket's corners follow it
    # its clearance out; the fretboard stays square and covers them. 0:
    # sharp, for a pocket whose corners are cut out (corner_cleanup).
    heel_corner_radius: float = 3.5
    fretboard_end_extension: float = 4.0
    # fretboard_end: where the board ends toward the body. "fret": leaning
    # with the last fret, fretboard_end_extension past it (a fanned or
    # slanted board's end then lies past the neck pocket on one side and
    # leaves the heel's end bare in front on the other); "heel": square at
    # the neck's own end (its heel's, square or round), covering the heel
    # and as far as the neck pocket goes, no further, a fret leaning past
    # it cut short there; "auto" (the default): "heel" while the frets
    # lean (bass_scale_length or fret_slant_angle), else "fret".
    fretboard_end: Literal["auto", "fret", "heel"] = "auto"
    # Square nut-end corners: the board meets the nut with no rounding.
    fretboard_nut_corner_radius: float = 0.0
    first_fret_thickness: float = 17.0
    twelfth_fret_thickness: float = 19.0
    heel_thickness: float = 20.0
    fretboard_radius: float = 430.0
    fretboard_thickness: float = 6.0
    # fretboard_one_piece: the fretboard cut from the neck's own wood, a
    # one-piece (maple) neck: no board glued on. Its playing surface, fret
    # slots and markers are cut into the neck's top, the headstock face
    # and the heel round it milled down to where a board would be glued,
    # so it stands as a glued one would. Its truss rod can only go in from
    # the back (truss_rod_install is then "back", whatever it is set to),
    # and no binding is glued along it.
    fretboard_one_piece: bool = False
    # Binding along the fretboard's long edges (0 = none): the board is
    # cut fretboard_binding_width narrower each side and strips that thick
    # are glued on, so board and binding together keep nut_width and
    # final_fret_width (and the neck under them its own). The fret slots
    # run out through the board's edges as usual; the frets' tangs are
    # nipped back over the binding.
    fretboard_binding_width: float = 0.0
    fret_slot_width: float = 0.6
    fret_slot_depth: float = 2.7
    # Blind fret slots: fret_slot_end_inset stops each slot that far short
    # of the board's edges (0 = cut out through them, as usual), so no
    # slot shows from the side, bound or not; each fret's tang is nipped
    # back as far at both ends, its crown running on to the edge. At most
    # MAX_FRET_SLOT_END_INSET.
    fret_slot_end_inset: float = 0.0
    # Scallops (fretboard_scalloped): every fret space from
    # fretboard_scallop_from_fret on to the last fret (0: from the nut)
    # hollowed fretboard_scallop_depth deep at its middle, a circular arc
    # along the neck between fretboard_scallop_land left flat either side
    # of each fret (its foot sits on it), as deep right across the board,
    # following its radius. They are cut after the inlays, through them: an
    # inlay under one is cut deeper, every pocket SCALLOP_INLAY_KEEP deeper
    # than the deepest scallop over a marker if inlay_depth is not (one
    # depth, so the pieces still come from one sheet).
    fretboard_scalloped: bool = False
    fretboard_scallop_from_fret: int = 15
    fretboard_scallop_depth: float = 2.0
    fretboard_scallop_land: float = 1.5
    # Position markers, cut as flat-bottomed pockets into the playing
    # surface: barbed wire (default) or round dots, two at 12 and 24 and
    # one at every other listed fret; or one shape per fret spanning the
    # board with its taper (inlay_block_length_fraction of the fret
    # spacing long, inlay_block_edge_margin from each edge): Gibson
    # blocks, Les Paul trapezoids, Jackson sharktooth, parallelograms,
    # diamonds or Gibson split blocks (see geometry.fretboard.inlay_layout);
    # or "custom", inlay_points' own shape: its corners as (along, across)
    # (or (along, across, "round") for one the outline curves through),
    # along 0 at the fret toward the nut and 1 at the marker's fret, across
    # the share of the board's half-width toward the bass edge (-1 the
    # treble edge, +1 the bass edge), drawn on the first marker in the web
    # app's inlay editor and fitted to every marker's fret space and the
    # board's taper (a block until drawn). Or a symbol in every marker's
    # fret space, as large as it fits (SYMBOL_SPAN of the board's width at
    # most): "runes", a rune of the Elder Futhark each, inlay_runes' names
    # one per marker fret from the nut (starting over; empty for the
    # default set, DEFAULT_RUNES: fehu, uruz, thurisaz, ansuz, algiz,
    # sowilo, tiwaz, ehwaz, mannaz, othala; what each stands for in
    # geometry.fretboard.runes), upright with its top toward the bass edge;
    # "cross", a Latin cross, upright too: its long arm across the board,
    # its head toward the bass edge; "iron_cross", the cross pattée;
    # "ankh", an Egyptian ankh traced from a photograph, upright as the
    # cross, one piece with the wood inside its loop left standing;
    # "bullet_hole", a bullet hole, lightning cracks round a hole of wood,
    # turned on at every marker; "yin_yang", yin and yang, the board's
    # wood the dark half, a ring round it where there is room; "x_mark", a
    # treasure map's X; "scythe", the reaper's scythe, its blade toward the
    # bass edge (up to SCYTHE_SPAN of the board's width), "scythe_pair" the
    # same with two at the double-marker frets; "fist", a raised fist in a
    # spiked wristband, its knuckles toward the bass edge (up to FIST_SPAN of
    # the board's width); "card_suits", the playing cards' spade, heart,
    # diamond and club in turn, or "card_spade", "card_heart",
    # "card_diamond" or "card_club", that suit at every marker fret, upright;
    # "viking", a Viking symbol each
    # (geometry.fretboard.viking), inlay_vikings' names one per marker fret
    # as inlay_runes' (empty for all eight in order: "lightning",
    # "mjolnir" Thor's hammer, "valknut" Odin's knot, "yggdrasil" the
    # world tree, "jormungandr" the world serpent, "viking_ship",
    # "viking_axe", "horn_triskelion" Odin's three horns), upright with its
    # top toward the bass edge and drawn plainer where small; or "mixed",
    # inlay_mixed's markers one per marker fret as inlay_runes' (any
    # style's, a Viking symbol or a rune, each as its style makes it
    # there; empty for a dot at every fret), or one imported from a
    # drawing, "imported_1" for inlay_imported's first: its pieces, each
    # an outline and the wood left inside it as (x, y) points in mm about
    # its fret space's middle, as on a right-handed board (the web app's
    # inlay editor imports them fret by fret), kept at the size drawn,
    # shrunk evenly where a fret space is too small for it and thickened
    # where the inlay cutter would not get into it.
    inlay_depth: float = 2.0
    inlay_single_marker_frets: tuple[int, ...] = (3, 5, 7, 9, 15, 17, 19, 21)
    inlay_double_marker_frets: tuple[int, ...] = (12, 24)
    # One marker at the 1st fret too; the lists above and each fret's
    # choice (inlay_mixed, say) stay as they are (marker_choice_frets).
    inlay_first_fret: bool = False
    inlay_style: InlayStyle = "barbed_wire"
    inlay_dot_diameter: float = 6.0
    inlay_block_length_fraction: float = 0.6
    inlay_block_edge_margin: float = 5.0
    inlay_points: tuple[DrawnPoint, ...] = ()
    inlay_runes: tuple[str, ...] = ()
    inlay_vikings: tuple[str, ...] = ()
    inlay_mixed: tuple[str, ...] = ()
    inlay_imported: tuple[ImportedMarker, ...] = ()
    # Solid body (right-handed, as drawn): outline, pickup routes, bridge baseplate
    # cutout, and the rear control and switch cavities (each with its
    # cover recess) are all digitised directly from the user's own
    # assets/reference/omarunko.dxf (see _omarunko_outline.py) — the actual
    # shapes, not an approximation. The baseplate cutout depth remains a placeholder
    # (no Kahler 7300 manufacturer template was available).
    body_thickness: float = 44.0
    # The neck pocket is the neck's own tapered outline over the last
    # body_neck_pocket_length millimetres before the heel end, widened
    # by body_neck_pocket_clearance per side. It ends exactly where the
    # heel ends, opens onto the horn gap at its nut-ward end as in the
    # drawing, and follows any change of scale, fret count or neck
    # width by construction.
    body_neck_pocket_length: float = 79.48
    body_neck_pocket_clearance: float = 0.15
    # body_neck_pocket_depth: how deep the neck pocket is cut at the heel
    # end. Empty: heel_thickness, the neck's fretboard lying on the top.
    # Shallower, the neck stands proud of the top by the difference, with
    # everything on it (a Fender's 5/8 in pocket under a deeper heel); it
    # is never deeper than the heel.
    body_neck_pocket_depth: float | None = None
    # neck_angle tilts the neck back (its headstock toward the player) by
    # this many degrees: the neck pocket's floor sinks toward its mouth,
    # body_neck_pocket_length x tan(angle) deeper there than at the heel
    # end, where it stays heel_thickness deep, and is cut in thin
    # terraces. The neck turns about the heel end of the pocket floor, so
    # the bridge moves to keep the strings' scale (and the 12th fret
    # halfway) along their tilted line. Empty: NECK_ANGLE_TUNE_O_MATIC
    # with a Tune-o-matic (it stands too tall for a flat neck on a flat
    # top), 0 otherwise.
    neck_angle: float | None = None
    # Longitudinal placements are offsets, not absolute positions. The
    # traced body — outline, neck pickup, control and switch cavities,
    # pots, jack — rides with the neck's heel end; the bridge features
    # — baseplate cutout, bridge pickup — ride with the scale length.
    # A different scale or fret count therefore keeps the neck in its
    # pocket and the bridge on the scale, and only the bridge's place
    # on the body changes. The defaults are the DXF's own distances.
    # Pickup routes use the drawing's own route shape
    # (OMARUNKO_PICKUP_ROUTE_LOCAL_POINTS, a humbucker with mounting-ear
    # tabs).
    body_neck_pickup_offset: float = 30.5  # route centre past the heel end
    # body_neck_pickup_against_neck: a neck humbucker's frame stops the neck
    # in place of the pocket's end wall, and so sets the scale length: the
    # frame lies against the fretboard's end, the pocket runs on into the
    # pickup's route under it (its corners cut out with it) and
    # body_neck_pickup_offset and body_neck_pickup_angle are left alone.
    # body_neck_pickup_ring_width is a bought ring's width along the
    # strings; a frame cut here (body_pickup_frame) brings its own.
    body_neck_pickup_against_neck: bool = False
    body_neck_pickup_ring_width: float = 45.0
    # The bridge pickup sits body_bridge_pickup_offset ahead of the scale
    # line, but moves further forward on its own when the chosen bridge
    # reaches closer (a recessed Floyd Rose, a hardtail's baseplate screws,
    # a Tune-o-matic's posts), keeping body_bridge_pickup_clearance of wood
    # between the route and the bridge's routes, plate and holes; its
    # centre never passes the saddle line, though its route may reach on
    # past it toward a bridge set further back (a Kahler's plate).
    body_bridge_pickup_offset: float = 21.73  # route centre before the bridge
    body_bridge_pickup_clearance: float = 3.0
    body_pickup_route_depth: float = 22.0
    # body_pickups picks a named layout (see PICKUP_CONFIGURATIONS): HH,
    # HSH, HSS, H, SSS, SS for a guitar, PJ, JJ, P, MM, RR for a bass. With
    # "custom" each position takes its own type from body_neck_pickup /
    # body_middle_pickup / body_bridge_pickup: the guitar humbucker or
    # single coil, a Jazz Bass single coil, a Precision Bass split coil,
    # a bass soapbar humbucker, a Rickenbacker style bass humbucker, or
    # none. The middle pickup sits
    # body_middle_pickup_offset past the heel end, or, left empty, in the
    # middle of the gap between the neck and bridge routes. A bridge
    # single coil slants body_bridge_single_coil_angle degrees, its treble
    # end toward the bridge, as on a Strat.
    body_pickups: PickupConfiguration = "HH"
    body_neck_pickup: PickupType = "humbucker"
    body_middle_pickup: PickupType = "none"
    body_bridge_pickup: PickupType = "humbucker"
    body_middle_pickup_offset: float | None = None
    body_bridge_single_coil_angle: float = 10.0
    # Each pickup can be turned about its own centre (Shift-drag in the
    # body editor): body_neck_pickup_angle / body_middle_pickup_angle /
    # body_bridge_pickup_angle degrees, a positive angle swinging its
    # treble end toward the tail as the bridge single coil's slant does,
    # on top of that slant and a multiscale's fan. The pickup's centre
    # stays put; a turned bridge pickup still keeps its clearance to the
    # bridge.
    body_neck_pickup_angle: float = 0.0
    body_middle_pickup_angle: float = 0.0
    body_bridge_pickup_angle: float = 0.0
    # Clearance recesses for the pickup height-adjustment screw tips,
    # drilled on down from the route floor at the centre of each of the
    # route's two mounting-ear tabs (the DXF ears are centred 39.95 mm
    # either side of the string line).
    body_pickup_screw_spacing: float = 79.9
    body_pickup_screw_recess_diameter: float = 6.0
    body_pickup_screw_recess_extra_depth: float = 8.0
    # The bridge is an interchangeable spec (see geometry.body.bridges):
    # KahlerBridgeSpec (default, the DXF's flat-mount 7300 cutout; six to
    # eight strings), FloydRoseSpec (six to eight strings), LoProEdgeSpec
    # (the six-string Ibanez Lo-Pro Edge, a JEM777's Lion's Claw routed
    # behind it), TuneOMaticSpec, HardtailSpec (string-through or
    # top-loaded), HeadlessBridgeSpec or SingleStringBridgeSpec (a unit per
    # string, each at its own scale on a multiscale). Each places its own
    # routes, rear cavities and holes relative to the scale line; one with
    # a string_count must match the instrument's. In the web form it is
    # edited as JSON with a "kind" entry.
    body_bridge: BridgeSpec = field(default_factory=KahlerBridgeSpec)
    # The body shape is a spec (see body_shapes): a drawn body
    # (YourDesignShape) — by default the Design by Jone template, the
    # user's own DXF outline resampled to control points (the bass gets
    # the Jazz Bass style one) — or the traced DXF itself
    # (DesignByJoneShape). Each carries its own outline and the placements
    # that belong to the silhouette - switch cavity, pot holes, jack -
    # measured from the heel end. The web form always edits a drawn body,
    # in the body editor.
    body_shape: BodyShapeSpec = field(default_factory=lambda: GUITAR_BODY)
    body_bridge_follows_fan: bool = False
    body_pickups_follow_fan: Literal["auto", "yes", "no"] = "auto"
    # body_widening opens the body along its centreline for a wider neck:
    # each half, with its cavities, pots, switch and jack, moves out by
    # half of it. Left empty it is BODY_WIDENING_PER_STRING (12 mm) for
    # every string past six, so a seven- or eight-string heel and its
    # longer pickups fit a shape drawn for six strings.
    body_widening: float | None = None
    # Edge finishes, all optional (0 = off). body_top_edge_radius /
    # body_back_edge_radius round the edges over; instead of a roundover
    # an edge can take a binding channel body_*_binding_width wide and
    # body_*_binding_depth deep. body_arm_contour_depth bevels the top
    # over the bass-side rear bout (a Strat-style arm contour),
    # reaching body_arm_contour_width in from the edge and fading out
    # along body_arm_contour_length of it; body_belly_cut_* does the same
    # on the back of the bass-side upper bout (a belly cut), and
    # body_leg_contour_* on the back of the treble-side waist, where the
    # body sits on the thigh (a leg contour). Each is deepest at the bout's
    # outermost point (the waist's innermost), or at body_*_position (X
    # from the heel end) when that is set. body_top_bevel_width /
    # body_back_bevel_width bevel the edge all round instead, as on an SG
    # or a Mockingbird: body_bevel_angle steep from the face, that wide in
    # from the edge, narrower across a narrow part (a horn's tip) and
    # beside a route or cover too near the edge (easing in and out), and
    # left square where the neck joins (ContourCut.around): on the top
    # beside its pocket; on the back beside a bolt-on neck's plate or a
    # neck run through, but with a set neck only where it leaves the
    # body, so the back bevel runs on round the heel. The body shape's
    # top_round_points / back_round_points mark, in pairs, stretches of
    # the edge a bevel leaves to the edges' roundover (an SG's tail, a
    # Mockingbird's neck end and tail). A drawn pickguard (the SG's) is
    # kept in off the top bevel, on the flat top.
    body_top_edge_radius: float = 0.0
    body_back_edge_radius: float = 0.0
    body_top_binding_width: float = 0.0
    body_top_binding_depth: float = 6.0
    body_back_binding_width: float = 0.0
    body_back_binding_depth: float = 6.0
    body_arm_contour_depth: float = 0.0
    body_arm_contour_width: float = 60.0
    body_arm_contour_length: float = 240.0
    body_arm_contour_position: float | None = None
    body_belly_cut_depth: float = 0.0
    body_belly_cut_width: float = 70.0
    body_belly_cut_length: float = 260.0
    body_belly_cut_position: float | None = None
    body_leg_contour_depth: float = 0.0
    body_leg_contour_width: float = 45.0
    body_leg_contour_length: float = 180.0
    body_leg_contour_position: float | None = None
    body_top_bevel_width: float = 0.0
    body_back_bevel_width: float = 0.0
    body_bevel_angle: float = 25.0
    # An epoxy tray (body_epoxy_tray_depth, 0 = none): the top routed that
    # deep over the whole body but a rim body_epoxy_tray_rim of wood at
    # its edge, and a wall as thick left round every opening in the top
    # (the neck pocket, the pickup routes, the other routes and the
    # holes), for epoxy to be poured in up to the face and sanded flush.
    # It needs the flat top (no carved or stepped top, no
    # arm contour, not on a neck-through), a rim wider than the top edge's
    # roundover or binding, and CARVE_WALL of wood over the rear cavities
    # under it.
    body_epoxy_tray_depth: float = 0.0
    body_epoxy_tray_rim: float = 4.0
    # A heel relief (body_heel_relief) cuts the back away where the neck's
    # heel meets the body, so the hand reaches the top frets: "contour" a
    # smooth bevel from the body's edge at the neck end, where it is
    # body_heel_relief_depth deep, up to the face where it starts; "notch"
    # a flat step that deep, a wall where it starts; "bevel" a flat slope
    # along the neck for a neck plate to sit on (Ibanez's Tilt Joint),
    # that deep at the body's edge on the centreline and up to the face
    # at its line's furthest point behind the heel, a wall elsewhere along
    # its line. It reaches out past the heel on the treble side only:
    # round the heel, by the pocket or drawn it takes in the whole heel
    # and stops at the pocket's bass wall; across the treble corner it
    # stops at the centreline; a plate tilted on a bevel takes it just
    # past the plate's bass edge. Where it starts is the body shape's
    # heel_relief_points,
    # drawn in the body editor, or else body_heel_relief_line: "around" a
    # U round the heel, body_heel_relief_reach behind the heel end on the
    # centreline and curving forward to the edge beside the pocket either
    # side; "pocket" by the neck pocket, its outline body_heel_relief_reach
    # out all round (its corners rounded), along its sides and round its
    # tail end; "corner" the heel's treble
    # corner, cut off by a line slanting at 45 degrees toward the heel end
    # on the treble side, crossing the centreline body_heel_relief_reach
    # behind the body's edge at the neck end, or further out beside a neck
    # plate (body_neck_plate), NECK_PLATE_RELIEF_GAP clear of its treble
    # corner toward the nut (the clipped one of an asymmetric plate), so
    # the plate keeps the flat back it needs (Fender's contoured heel); a
    # bevel there slopes across the corner. The neck bolts are
    # drilled from it: their ferrules sink body_neck_ferrule_depth into
    # its surface. A plate on a bevel tilts with it — along the neck, or
    # with "corner" toward the treble corner, the bevel then laid out
    # round the heel so it takes the plate, the plate set toward the
    # treble side as far as its bolts lean toward the bass side — placed
    # so its tail bolts come out in the pocket
    # body_neck_bolt_end_wall from its end, and its bolts go in square to
    # the bevel: the CNC marks each one's centre NECK_BOLT_MARK_DEPTH into
    # the bevel and the builder drills it by hand (Body_back_small_holes'
    # notes give the angle). A neck-through or one-piece body has no heel
    # to relieve.
    body_heel_relief: Literal["none", "contour", "notch", "bevel"] = "none"
    body_heel_relief_depth: float = 6.0
    body_heel_relief_reach: float = 15.0
    body_heel_relief_line: Literal["around", "pocket", "corner"] = "around"
    # Rear-routed electronics cavities are cut up from the back face to
    # within body_rear_cavity_top_wall of the top so the pot and switch
    # bushings can pass through, and closed by a cover plate seated in a
    # body_cover_recess_depth ledge (the drawing's own outer ring/circle
    # around each cavity).
    # body_controls picks the electronics layout (see controls.py): the
    # Design by Jone almond with 2 pots, a Gibson-style cavity with 4, a
    # rear cavity with 3 in a row, a superstrat rear cavity with 2 pots
    # and the 5-way blade switch in it, a single volume pot, an active
    # bass's 4 pots in a row, a Telecaster-style plate in the top, a Jazz
    # Bass style plate (3 pots, and the jack with body_jack "plate"), the
    # Stratocaster's controls in the pickguard, or none. Each cover plate
    # is cut from sheet in its own program.
    body_controls: ControlLayout = "almond_2"
    body_rear_cavity_top_wall: float = 8.0
    body_cover_recess_depth: float = 2.0
    # An optional 9 V battery box (for active pickups or a preamp) routed
    # from the back: body_battery_cavity_length x _width (a 9 V battery is
    # 48.5 x 26.5 x 17.5 mm; the room left is for its snap and wires),
    # body_battery_cavity_depth up from the back face, closed by a plate in
    # a recess body_battery_cover_margin wider all round and
    # body_cover_recess_depth deep, held by two screws at the box's ends.
    # The body shape's battery_offset, battery_y and battery_angle_degrees
    # place it. The wire to the control cavity is drilled by hand.
    # body_battery_count 2 makes the box hold two batteries side by side
    # (18 V for some preamps), BATTERY_PITCH (28 mm) wider.
    # A pickguard (see presets.pickguard): body_pickguard puts one on, cut
    # from body_pickguard_thickness sheet in its own cover program. It
    # follows the outline body_pickguard_margin in, from the neck pocket to
    # the bridge (or the shape's pickguard_points), with openings over the
    # pickups and holes for the pots and selector under it, screwed round
    # its edge. body_controls "pickguard" mounts the controls in it,
    # Stratocaster style, over a cavity routed from the top: that layout
    # brings the guard with it, the automatic one if a drawn guard (a
    # template's) does not cover the controls.
    # body_pickguard_style draws the automatic guard as a Stratocaster's
    # ("stratocaster") or close round the pickups ("superstrat"); see
    # presets.pickguard.PICKGUARD_STYLES.
    body_pickguard: bool = False
    body_pickguard_thickness: float = 2.5
    body_pickguard_margin: float = 6.0
    body_pickguard_style: PickguardStyleName = "stratocaster"
    # Humbucker frames (see presets.pickup_frames): body_pickup_frame puts
    # a decorative frame round every humbucker, "horns" or "hook" (traced
    # from the builder's drawing), cut from body_pickup_frame_thickness
    # sheet in its own cover program, its opening the pickup's own. It is
    # held by four screws, two past each of the pickup's ears, with holes
    # to reach the pickup's height screws through it.
    # body_pickup_frame_direction points its horns toward the neck
    # ("neck"), the bridge ("bridge"), or toward the neck where they fit
    # and else the bridge ("auto"). body_neck_frame_points,
    # body_middle_frame_points and body_bridge_frame_points are a frame
    # drawn in the body editor, each pickup's own: its handles as (along
    # the neck toward the bridge, across toward the treble side) from its
    # opening's centre, as the style draws it (horns toward the neck), a
    # point (a, c, "corner") a sharp corner; empty, the style's own.
    body_pickup_frame: PickupFrameStyle = "none"
    body_pickup_frame_direction: FrameDirection = "auto"
    body_pickup_frame_thickness: float = 2.5
    body_neck_frame_points: tuple[DrawnPoint, ...] = ()
    body_middle_frame_points: tuple[DrawnPoint, ...] = ()
    body_bridge_frame_points: tuple[DrawnPoint, ...] = ()
    # A decorative pattern engraved into the top (see presets.engraving):
    # body_engraving puts it on, body_engraving_pattern picks it (Design by
    # Jone's scrolls, EVH stripes, flame, ripples, crackle, woodland camo, a
    # pinstripe round the edge, or lines drawn in another program, "drawn"),
    # laid out at
    # random from body_engraving_seed (the same seed, the same pattern),
    # body_engraving_spacing setting its scale (the scroll copies about that
    # far apart, as in the drawing), cut
    # body_engraving_depth deep with a V-bit, body_engraving_margin in
    # from the edge and body_engraving_clearance clear of every top
    # cavity, hole, the bridge, the pickguard and the contours (the back's
    # cavities only when they leave less than ENGRAVING_WALL under it).
    # body_carved_top arches the top Les Paul style (geometry.body.carve)
    # on any body: it keeps its full body_thickness over a flat plateau
    # body_carve_margin round the pickups, the bridge and the neck pocket
    # (they always sit on the flat; its corners rounded, its ends round),
    # falls body_carve_depth toward the edge and lands on a flat rim
    # body_carve_rim wide. A Les Paul's 5/8
    # in maple cap over 1/4 in binding leaves a 3/8 in (9.5 mm) arch, its
    # body 2 1/4 in in the middle and 2 in at the edge. An arm contour
    # does not go with it.
    body_carved_top: bool = False
    body_carve_depth: float = 9.5
    body_carve_rim: float = 8.0
    body_carve_margin: float = 15.0
    # body_cap_thickness glues the body up from a core and a separate top
    # (a cap, as a Les Paul's maple on its mahogany), that thick at the
    # top's full height; 0 makes it one piece. The core's top is routed
    # before the cap goes on (Body_core_top): the wire channels into it,
    # hidden under the cap (geometry.body.wiring), and with body_chambers
    # chambers wherever there is room (geometry.body.chambers), lightening
    # it as a chambered Les Paul is. Every other feature is cut through the
    # glued-up body as through one piece. Neither on a neck-through body,
    # the chambers only with a cap (cap_thickness, chambered).
    body_cap_thickness: float = 0.0
    body_chambers: bool = False
    # body_stepped_top lowers the top in bands that follow the edge, the
    # ESP LTD Alexi Hexed's graphic made into levels (geometry.body.steps):
    # inside the innermost of body_top_step_insets the top keeps its full
    # height, and each band nearer the edge lies body_top_step_height lower
    # than the one inside it — 12 and 40 mm in with 1.5 mm steps, the
    # middle band 1.5 mm down and the edge band 3 mm. The pickups and the
    # bridge stay on the top level; the back's cavities keep their top wall
    # under the bands. Not with a carved top, an arm contour or a pickguard.
    body_stepped_top: bool = False
    body_top_step_insets: tuple[float, ...] = (12.0, 40.0)
    body_top_step_height: float = 1.5
    body_engraving: bool = False
    body_engraving_pattern: EngravingPattern = "scroll"
    body_engraving_seed: int = 1
    body_engraving_depth: float = 2.0
    body_engraving_spacing: float = 50.0
    body_engraving_margin: float = 10.0
    body_engraving_clearance: float = 4.0
    # body_engraving_lines: the "drawn" pattern's lines, drawn in another
    # program in the body editor's SVG template (its Pattern layer) and read
    # back with Import SVG: each (X from the heel end, Y) points, as drawn
    # (right-handed), cut back like any pattern to where the top may be
    # engraved.
    body_engraving_lines: tuple[tuple[tuple[float, float], ...], ...] = ()
    body_battery_box: bool = False
    body_battery_count: int = 1
    body_battery_cavity_length: float = 56.0
    body_battery_cavity_width: float = 30.0
    body_battery_cavity_depth: float = 22.0
    body_battery_cover_margin: float = 7.0
    # A flame strap guide on the back (see geometry.body.strap_guide):
    # body_strap_guide screws a slim plate, a bar tapering to a flame's
    # tongue at either end, to the back over two spacers, each a flame
    # reaching out past the bar's end, the strap running under the bar
    # between them — so the strap pulls from further in and the guitar
    # leans toward the player — as on the Design by Jone guitar. The plate
    # is cut from body_strap_guide_thickness sheet, the spacers from
    # body_strap_guide_gap sheet (the room the strap has: its thickness
    # and some play), plastic or wood, each in its own program; the
    # channel between the spacers is body_strap_width + 4 mm wide. Two
    # screws hold it, through the spacers, into
    # body_strap_guide_screw_diameter pilots body_strap_guide_screw_depth
    # deep drilled up into the back. The strap hangs from its usual button
    # in the middle of the tail and runs over the back toward the bass
    # edge: the guide sits on that way near the edge and turns the strap
    # nearly straight up over it, on to the player's back (its bar square
    # to that), so the strap runs as it always does but through the
    # guide. The body shape's strap_guide_offset, strap_guide_y and
    # strap_guide_angle_degrees place it (Design by Jone's where the
    # guitar has it); empty, as near where the strap leaves the bass edge
    # as there is room (see _strap_guide_spot).
    body_strap_guide: bool = False
    body_strap_width: float = 25.0
    body_strap_guide_gap: float = 3.0
    body_strap_guide_thickness: float = 3.0
    body_strap_guide_screw_diameter: float = 3.0
    body_strap_guide_screw_depth: float = 12.0
    # Shaft holes through the top wall: the pickup selector's bushing at
    # the switch cavity's centre, and 3/8" pot bushings at the shape's pot
    # positions. body_switch picks the selector: a "toggle" (a 3-way
    # Switchcraft-style toggle, 1/2" bushing) or a "micro" (mini) toggle,
    # 1/4" bushing (SWITCH_SHAFT_HOLE_DIAMETERS); a
    # body_switch_shaft_hole_diameter overrides the hole.
    body_switch: Literal["toggle", "micro"] = "toggle"
    body_switch_shaft_hole_diameter: float | None = None
    body_pot_shaft_hole_diameter: float = 10.0
    # The output jack (body_jack): "side", a bore in from the body's edge
    # (a Les Paul style side plate or a barrel jack); "cup", that bore with
    # a 7/8 in counterbore at the edge for a Telecaster cup jack or an
    # Electrosocket (JACK_CUP_DIAMETER x JACK_CUP_DEPTH); "strat", a
    # Stratocaster style plate on the top: a round jack cavity routed from
    # the top just in from the edge (JACK_STRAT_DIAMETER x
    # JACK_STRAT_DEPTH), the bore running on from it; "oval", a
    # Stratocaster's own oval plate on the top: its football shaped route
    # (JACK_OVAL_*) the same depth, along the jack's line, the bore
    # running on from its middle. The bore starts where
    # the shape's jack line (jack_offset / jack_y along
    # jack_direction_degrees) meets the outline, whatever the body, and
    # runs on into the control cavity, JACK_CAVITY_OVERRUN past its wall;
    # body_jack_depth fixes its length instead (JACK_DEFAULT_DEPTH when it
    # aims at no control cavity). A shape's jack_inset sets the Strat
    # style or oval cavity that far in along the line, as on a
    # Stratocaster, its bore then turned to the control cavity if the line
    # misses it.
    # "plate" puts the jack on the Jazz Bass style control plate
    # (body_controls "jazz_bass"), behind its pots: no bore from the edge.
    # "top" mounts it through the top at the shape's jack_offset / jack_y,
    # as on an SG or an Explorer: a JACK_PLATE_HOLE drilled through into
    # the rear control cavity (a shape's rear_pots route the cavity round
    # it), no bore from the edge.
    body_jack: Literal["side", "cup", "strat", "oval", "plate", "top"] = "side"
    body_jack_diameter: float = 12.5
    body_jack_depth: float | None = None
    # body_jack_plate puts a Les Paul style jack plate over a side jack's
    # bore (geometry.body.jack_plate): 1-11/32 in square, its four screws
    # on a 1 in square, the jack through its 3/8 in hole, cut from
    # body_jack_plate_thickness sheet in its own cover program
    # (Cover_jack_plate) and bent onto the side as it is screwed on, its
    # screws' pilots drilled by hand through it.
    body_jack_plate: bool = False
    body_jack_plate_thickness: float = 2.0
    # The wire channels (see geometry.body.wiring): every pickup route and
    # a separate switch cavity wired to the controls, nearest first (a row
    # of pickups chains to them), a battery box's lead straight to them,
    # and the bridge's ground wire from the controls to its nearest cavity
    # or hole. Under a pickguard a channel is routed from the top
    # (WIRE_CHANNEL_WIDTH wide, at most WIRE_CHANNEL_DEPTH deep); every
    # other way is a straight hole drilled by hand (WIRE_HOLE_DIAMETER,
    # the ground GROUND_HOLE_DIAMETER), modelled and given in Body_top's
    # notes with its angle; a way no straight hole fits is left to the
    # builder in a note. False leaves the wiring to the builder.
    body_wire_channels: bool = True
    # Bolt-on neck: the body shape's own neck_bolts, or else four bolts
    # in a rectangle centred across the neck, body_neck_bolt_spacing_x
    # along it and _y across it, the tail pair as close to the pocket's end
    # as the bolt hole allows (body_neck_bolt_end_wall of wood between the
    # hole and the neck's heel end; no bolt may come closer: the further
    # apart the bolts along the neck, the better they hold it) unless
    # body_neck_bolt_center_offset puts the pattern's centre that far
    # ahead of the heel end. With body_neck_bolts_outward (the default)
    # every bolt then moves out across the neck, as far from the truss rod
    # as it can go (3 mm of wood to the rod is the least): until
    # body_neck_bolt_edge_wall of wood is left beside its hole to the
    # neck's edge, or its ferrule keeps 1 mm of wood to the body's edge.
    # Each bolt gets a ferrule counterbore in the back of the body (it may
    # run past the neck pocket, never out of the body) and a bolt hole on
    # from its floor to the neck pocket.
    body_neck_bolt_spacing_x: float = 32.0
    body_neck_bolt_spacing_y: float = 40.0
    body_neck_bolt_center_offset: float | None = None
    body_neck_bolt_end_wall: float = 3.0
    body_neck_ferrule_diameter: float = 14.0
    body_neck_ferrule_depth: float = 5.0
    body_neck_bolt_hole_diameter: float = 5.0
    body_neck_bolt_edge_wall: float = 5.0
    body_neck_bolts_outward: bool = True
    # What the bolts pull against on the back: "ferrules" (a ferrule each,
    # as above), "plate" (a four-bolt neck plate, Fender style: no
    # ferrules, the bolts through the plate's holes) or "asymmetric" (the
    # same plate with its treble corner toward the nut clipped
    # body_neck_plate_clip along each edge, as on Fender's contoured heel;
    # that corner's bolt moves in to keep its inset from the clip). The
    # plate is body_neck_plate_length along the neck by
    # body_neck_plate_width across, its holes body_neck_plate_hole_inset in
    # from its edges and its corners rounded about them (Fender's: 63.5 x
    # 50.8 mm, the holes 6.35 in, so 50.8 x 38.1 apart). It is centred
    # across the neck, its holes as near the heel end as
    # body_neck_bolt_end_wall allows (or centred
    # body_neck_bolt_center_offset ahead of it); the body shape's own
    # neck_bolts and body_neck_bolts_outward do not move a plate's bolts.
    # It must sit wholly on the flat back: in from the back edge's
    # roundover or binding, off a heel relief or belly cut and clear of
    # the rear cavities' covers.
    body_neck_plate: Literal["ferrules", "plate", "asymmetric"] = "ferrules"
    body_neck_plate_length: float = 63.5
    body_neck_plate_width: float = 50.8
    body_neck_plate_hole_inset: float = 6.35
    body_neck_plate_clip: float = 19.0
    # A string-through bridge's ferrules (the hardtail, single-string
    # bridges): every hole the strings pass through the body by gets a
    # counterbore from the back body_string_ferrule_diameter wide and
    # body_string_ferrule_depth deep, drilled in Body_back (the ferrule
    # hides it); 5/16 in by default on a guitar, 3/8 in on a bass. A depth
    # of 0 leaves them to the builder.
    body_string_ferrule_diameter: float = 8.0
    body_string_ferrule_depth: float = 6.0
    # Truss rod: a plain channel truss_rod_width x truss_rod_depth, then,
    # at the adjusting end, a step (truss_rod_step_*) and a wider, deeper
    # pocket (truss_rod_pocket_*) for the rod's anchor and adjuster. The
    # rod's axis lies truss_rod_axis_depth below the neck's top (the
    # fretboard's glue face): the adjuster's sleeve bore and head centre
    # on it.
    # truss_rod_adjustment picks the adjusting end. "heel": the route ends
    # truss_rod_sleeve_length before the heel end, the adjuster's sleeve
    # runs on through a bore of truss_rod_sleeve_diameter (drilled by hand;
    # a router cannot cut it) and its round head, truss_rod_nut_diameter x
    # truss_rod_nut_length, sits past the heel end on the body side, in a
    # notch the body's neck pocket gets truss_rod_access_length past its
    # end. "headstock": the route starts under the nut, pockets first,
    # and the adjuster sits in a trough truss_rod_access_length long in
    # the headstock face, under a truss-rod cover cut from sheet
    # (truss_rod_cover). Empty access length: the head's length + 2 mm at
    # the heel, up to 32 mm (clear of the tuners) at the headstock. An
    # Rods are sold by overall length (adjuster head included) in steps of
    # 20 mm, only the thin part growing: truss_rod_rod_length is the rod
    # in hand, the route cut for it (the adjusting end stays put, the
    # anchor end moves). Empty, it is the longest of
    # truss_rod_stock_lengths that fits between truss_rod_start (at the
    # headstock, the nut shelf) and the adjusting end: at the heel the
    # route ends where the sleeve's bore starts, from the headstock 12 mm
    # before the heel end. Only a spoke wheel (and its sleeve) lies outside
    # the route: without one the whole rod lies in it. truss_rod_length
    # sets the route itself instead.
    truss_rod_start: float = 12.0
    truss_rod_rod_length: float | None = None
    truss_rod_stock_lengths: tuple[float, ...] = TRUSS_ROD_STOCK_LENGTHS
    truss_rod_length: float | None = None
    truss_rod_width: float = 6.0
    truss_rod_depth: float = 7.5
    truss_rod_step_length: float = 14.0
    truss_rod_step_width: float = 7.5
    truss_rod_step_depth: float = 10.5
    truss_rod_pocket_length: float = 32.0
    truss_rod_pocket_width: float = 9.0
    truss_rod_pocket_depth: float = 11.0
    truss_rod_sleeve_length: float = 12.0
    truss_rod_sleeve_diameter: float = 9.0
    truss_rod_axis_depth: float = 7.5
    truss_rod_adjustment: Literal["heel", "headstock"] = "heel"
    # truss_rod_install: "top", the rod routed from the neck's top under
    # the fretboard as above; or "back", vintage Fender: a plain
    # VINTAGE_ROD_DIAMETER rod laid into a channel truss_rod_width wide
    # routed from the neck's back, curved (its axis VINTAGE_ROD_END_DEPTH
    # below the top at its ends, VINTAGE_ROD_BOW deeper in the middle), from
    # the nut seat's end, where the headstock begins, to the heel end; a
    # walnut strip glued in over it (the "skunk stripe"), carved with the
    # back. Adjusted at the heel (truss_rod_adjustment), as Fender's
    # first: anchored at the headstock under a walnut teardrop plug
    # (VINTAGE_PLUG_WIDTH x VINTAGE_PLUG_LENGTH), its nut turned at the
    # heel's end face. At the headstock, a 1970s "bullet" rod: its channel
    # only along the neck's straight back, routed once the back is roughed,
    # closed short of the headstock's root and the heel's rounding, the rod
    # anchored in its heel end; its BULLET_NUT_DIAMETER x BULLET_NUT_LENGTH
    # bullet nut behind the nut in a trough in the headstock's face, open
    # to the top, BULLET_KEY_ROOM on ahead of it for the key, the rod's
    # threaded end reaching it through a BULLET_BORE_DIAMETER bore drilled
    # from the trough; no plug, the strip the channel's whole length. It is
    # made to the neck's length, not a stock rod. It needs no spoke wheel, a
    # flat headstock and a bolt-on or set neck.
    truss_rod_install: Literal["top", "back"] = "top"
    # truss_rod_bullet_drilled: the bullet nut lies under the nut instead,
    # in a BULLET_HOLE_DIAMETER hole drilled by hand along the rod under the
    # fretboard (the rod set down to keep BULLET_HOLE_WALL of wood over it),
    # on from the hole's start routed behind the nut, the bullet's length
    # and 1 mm long, open to the top and its floor the hole's round: the
    # bullet goes in through it, the key after.
    truss_rod_bullet_drilled: bool = False
    truss_rod_nut_diameter: float = 15.0
    truss_rod_nut_length: float = 6.0
    truss_rod_access_length: float | None = None
    truss_rod_cover: bool = True
    # truss_rod_cover_style: the cover's shape (mockups of the familiar
    # ones): "bell" (Gibson's, three screws), "ibanez" (a rounded triangle,
    # two screws, Ibanez / ESP style), "prs" (a teardrop, two screws, PRS
    # style), "rectangle" (rounded, three screws, sized round the trough)
    # or "custom" (drawn in the headstock editor). Its nut end stops
    # 0.5 mm short of the nut shelf, over the trough's own nut end;
    # truss_rod_cover_length and truss_rod_cover_width size it (empty: the
    # style's own size). It must cover the trough with 1 mm to spare, keep
    # its screws in 1 mm of wood clear of the trough and of its own edge,
    # and keep 1 mm from the headstock's edges and the tuner holes.
    truss_rod_cover_style: TrussRodCoverStyle = "bell"
    truss_rod_cover_length: float | None = None
    truss_rod_cover_width: float | None = None
    # truss_rod_cover_points and truss_rod_cover_screws: a custom cover's
    # corners (straight lines between them, rounded 1.5 mm, but curving
    # through a corner (along, across, "round")) and screw centres, as
    # (along, across): along 0 at its nut end and 1 at its far end, across
    # the share of its half-width (-1 to 1, toward the treble side of a
    # right-handed neck), so truss_rod_cover_length and _width still size
    # it. The headstock editor writes both when a corner of any style's
    # cover is moved.
    truss_rod_cover_points: tuple[DrawnPoint, ...] = ()
    truss_rod_cover_screws: tuple[tuple[float, float], ...] = ()
    # truss_rod_spoke_wheel: an adjuster with a spoke wheel ("auto": at the
    # heel yes, at the headstock no). At the heel the wheel turns past the
    # heel end (above); without it the route runs right to the heel end,
    # the adjuster nut at its end face (no bore, no notch in the body:
    # adjust with the neck off). "fretboard_end": at the heel too, but the
    # wheel in the neck itself, in a recess at its end through the
    # fretboard and down into the neck, truss_rod_access_length long (empty:
    # the wheel's length and 1 mm either side of it), the body left whole.
    # The neck then runs on past the last fret as far as the recess and
    # MIN_WHEEL_FRET_WOOD of board ahead of it need (neck_end_length), its
    # board to the heel's end. "between_frets": in a recess in the middle of
    # the last fret space instead, closed all round, the neck's end as it is
    # without one; the wheel has 0.5 mm of room ahead of it and behind it
    # there, and a marker at the last fret is left out. At the headstock
    # the wheel sits in an open trough behind the nut
    # (truss_rod_nut_length + 4 mm, no cover); without it, behind a
    # slotted (Fender) nut the key reaches the adjuster through a notch
    # truss_rod_key_hole_diameter wide (truss_rod_nut_length + 2 mm long:
    # the open start of its hole, all a router can cut), and behind a
    # shelf nut the covered trough is cut.
    truss_rod_spoke_wheel: Literal[
        "auto", "yes", "fretboard_end", "between_frets", "no"
    ] = "auto"
    # truss_rod_trough: rout that trough (or the key's notch) in the
    # headstock face and cut its cover; off, leave it to be made by hand,
    # or not at all.
    truss_rod_trough: bool = True
    truss_rod_key_hole_diameter: float = 8.0
    # truss_rod_profile: "standard" is the rod above, its adjusting end
    # stepping down to an 11 mm pocket; adjusted at the headstock that end
    # lies in the thin neck by the nut, so the neck is made thick enough at
    # the first fret to leave TRUSS_ROD_MIN_FLOOR under it (1 mm more than
    # the default 17 mm). "low_profile" is a low-profile two-way rod (as
    # StewMac's / Hosco's Hot Rod Low-profile: a straight 1/4 x 3/8 in
    # channel, 4 mm hex key): one straight channel
    # truss_rod_low_profile_width x truss_rod_low_profile_depth, no step
    # or pocket, which fits the thin neck as it is. "auto" spoke wheels
    # are for the standard rod only.
    truss_rod_profile: Literal["standard", "low_profile"] = "standard"
    truss_rod_low_profile_width: float = 6.35
    truss_rod_low_profile_depth: float = 9.5
    # truss_rod_sleeve_bore: model the adjuster sleeve's bore at the heel;
    # with truss_rod_sleeve_routed (the default) Neck_top cuts it from the
    # top as a slot the bore's width down to its floor, which the
    # fretboard closes over (a router cannot drill along the neck),
    # otherwise the neck's G-code notes it to be drilled by hand. Turn
    # truss_rod_sleeve_bore off to leave it to be made by hand, or not at
    # all.
    truss_rod_sleeve_bore: bool = True
    truss_rod_sleeve_routed: bool = True
    # Carbon fibre reinforcement (neck_carbon_rods): two bars glued into
    # channels in the neck's top, one each side of the truss rod, flush
    # under the fretboard, stiffening the neck against bending and twist.
    # neck_carbon_rod_size picks the bars' section from CARBON_ROD_SIZES
    # (width x height): 3.2 x 6.35 mm (1/8 x 1/4 in, the default), 4 x 4 mm,
    # or StewMac's 3.2 x 9.5 mm (1/8 x 3/8 in, which needs a thicker neck);
    # "custom" takes neck_carbon_rod_width wide and neck_carbon_rod_depth
    # tall. Each channel is CLEARANCE (0.1 mm) wider for the epoxy. They run
    # from neck_carbon_rod_start past the nut for neck_carbon_rod_length
    # (empty: to where the heel flattens, clear of the neck screws),
    # neck_carbon_rod_offset from the centerline (empty: beside the truss
    # rod's widest part along them, CARBON_ROD_GAP of wood between). Each
    # channel must leave CARBON_ROD_FLOOR of wood under it, out to its
    # edge, and CARBON_ROD_WALL to the truss rod's route and the neck's
    # sides.
    neck_carbon_rods: bool = False
    neck_carbon_rod_size: Literal["3.2x6.35", "4x4", "3.2x9.5", "custom"] = "3.2x6.35"
    neck_carbon_rod_width: float = 3.2
    neck_carbon_rod_depth: float = 6.35
    neck_carbon_rod_start: float = 20.0
    neck_carbon_rod_length: float | None = None
    neck_carbon_rod_offset: float | None = None
    # Headstock style: "3+3" mirrors tuner_station_distances /
    # tuner_side_offsets onto both sides. The row styles (six in line on
    # the bass or, for "reverse", the treble edge; 4+2 with the pair at
    # the root) space tuner_inline_* stations along the row and put every
    # post on its own string's straight line past the nut
    # (nut_string_spacing / bridge_string_spacing, the post
    # tuner_post_diameter/2 outboard of the string), so no string bends
    # at the nut. Every edge with tuners follows them tuner_edge_offset
    # further out (a line fitted through the holes), but never inside
    # the style's wood reserve (HEADSTOCK_RESERVES): a six-in-line blank
    # keeps room for a Strat outline, a 4+2 blank for a Music Man one.
    # The headstock grows past headstock_length when the last tuner
    # needs it. headstock_bass_side says which of the headstock's sides as
    # drawn takes the bass strings' tuners: -Y, the side the bass strings
    # are on on the right-handed Prototype001 (the body's long-horn side;
    # handedness "left" mirrors it). "+y" turns the headstock round, and
    # only the headstock: the strings, fretboard and body stay as they
    # are (headstock_sign). The shoulder
    # and tip widths and shifts, when set, override the resolved ends
    # (shifts toward the bass side positive).
    headstock_style: HeadstockStyle = "3+3"
    headstock_bass_side: Literal["-y", "+y"] = "-y"
    headstock_length: float = 150.0
    headstock_root_length: float = 45.0
    # A headless neck (headless): no headstock and no tuners, the neck
    # ending headless_length behind the nut in a flat headpiece the
    # string anchor screws onto, as wide as the nut; the strings are tuned
    # at the bridge (a HeadlessBridgeSpec). headstock_style and the tuner
    # values are then not used.
    headless: bool = False
    headless_length: float = 35.0
    headstock_shoulder_width: float | None = None
    headstock_tip_width: float | None = None
    headstock_shoulder_shift: float | None = None
    headstock_tip_shift: float | None = None
    # "drawn" replaces the fitted outline with the edges drawn in the web
    # app's headstock editor: (distance from the nut, half-width) points
    # per side, each ending at the tip. The tuner holes still come from
    # headstock_style (or tuner_hole_points), and every hole must stay at
    # least tuner_edge_offset from the drawn edge. Empty edges fall back to
    # the fitted outline, so the default "drawn" with no edges drawn yet
    # is the fitted outline (and the web app's headstock editor is open).
    headstock_outline: Literal["fitted", "drawn"] = "drawn"
    headstock_bass_edge: tuple[DrawnPoint, ...] = ()
    headstock_treble_edge: tuple[DrawnPoint, ...] = ()
    # Points shaping a drawn headstock's tip, (how far past the tip line,
    # y), across the tip from -Y to +Y; empty, the tip is a straight cut.
    headstock_tip_points: tuple[DrawnPoint, ...] = ()
    # headstock_angle tilts the face back from the nut (0 for a flat,
    # Fender-style headstock). headstock_face_drop sets the face that far
    # below the glue face at the nut; empty, a flat headstock is set down
    # FLAT_HEADSTOCK_FACE_DROP (4 mm: its 16 mm in the bottom of a 20 mm
    # blank below the fretboard) so the strings still break over the nut,
    # and an angled one is not.
    headstock_angle: float = 8.0
    headstock_thickness: float = 16.0
    headstock_face_drop: float | None = None
    # Behind the nut's seat the top eases onto the headstock face over
    # headstock_face_transition, Stratocaster style (a smooth curve, level
    # at the seat and meeting the face at its slope); 0 for a sharp break.
    headstock_face_transition: float = 12.0
    tuner_hole_diameter: float = 10.0
    # Lettering engraved into the headstock face (a name or a logo's
    # words): headstock_engraving_text ("" for none) in
    # headstock_engraving_font (geometry.lettering's single-stroke "sans",
    # Hershey "script" or Hershey "gothic"), its capitals
    # headstock_engraving_height tall,
    # centred on headstock_engraving_x (from the nut, negative along the
    # headstock; None: HEADSTOCK_ENGRAVING_SETBACK behind the nut's seat)
    # and headstock_engraving_y, running along headstock_engraving_angle
    # degrees from +X (90: across the headstock, read with it pointing up),
    # cut headstock_engraving_depth deep with the engraving V-bit,
    # following the face. It must keep HEADSTOCK_ENGRAVING_CLEARANCE from
    # the face's edge, the nut's seat, the tuner holes and a truss rod
    # adjuster's trough.
    headstock_engraving_text: str = ""
    headstock_engraving_font: FontName = "sans"
    headstock_engraving_height: float = 6.0
    headstock_engraving_x: float | None = None
    headstock_engraving_y: float = 0.0
    headstock_engraving_angle: float = 90.0
    headstock_engraving_depth: float = 1.0
    # headstock_engraving_lines: lines drawn on the headstock face in
    # another program, read back from the headstock editor's SVG template
    # (its Pattern layer, shapes drawn beside the outline, pictures pasted
    # in and traced): each (X from the nut, Y) points in the drawn,
    # right-handed frame (mirrored with a left-handed build), engraved
    # headstock_engraving_depth deep with the V-bit as the lettering is and
    # kept clear of the same.
    headstock_engraving_lines: tuple[tuple[tuple[float, float], ...], ...] = ()
    tuner_station_distances: tuple[float, ...] = (55.0, 85.0, 110.0)
    tuner_side_offsets: tuple[float, ...] = (15.0, 12.0, 10.0)
    tuner_inline_first_distance: float = 50.0
    tuner_inline_spacing: float = 25.4
    # tuner_inline_offsets puts a row's posts where they are given instead
    # of on the strings' lines: one offset from the centreline per row
    # tuner, from the nut outward, toward the row's own side (negative
    # past the centreline), so a row can run along a steep drawn edge (an Explorer
    # or Jackson head, whose strings bend at the nut toward their posts).
    # Empty: every post on its own string's line.
    tuner_inline_offsets: tuple[float, ...] = ()
    # tuner_hole_points puts every tuner hole where it is given instead of
    # where headstock_style lays it out: (distance from the nut, offset
    # from the centreline toward the hole's own side) per hole, in the
    # style's order (a 3+3's bass and treble hole at each station in turn;
    # a row's holes from the nut outward, then the other side's), each
    # side's from the nut to the tip. The web app's headstock editor writes
    # them when a hole is dragged, or when a dragged edge takes its holes
    # along; a fitted outline is fitted round them as round the style's.
    # Empty: every hole where the style puts it.
    tuner_hole_points: tuple[tuple[float, float], ...] = ()
    # tuner_key_angles turns each tuner's key in its hole: degrees from
    # straight out across the neck toward the hole's own edge, positive
    # toward the tip, one per hole in tuner_hole_points' order (at most 90
    # either way). The headstock editor writes them when a key is dragged
    # round its post; the 3D preview shows them. Empty: every key straight
    # out.
    tuner_key_angles: tuple[float, ...] = ()
    tuner_edge_offset: float = 15.0
    tuner_tip_margin: float = 5.0
    tuner_post_diameter: float = 6.0
    nut_string_spacing: float = 7.0
    bridge_string_spacing: float = 10.5
    tuner_edge_clearance: float = 8.0
    tuner_hole_clearance: float = 10.0
    tuner_chamfer_depth: float = 0.2
    joint_fillet_radius: float = 3.0
    heel_nose_radius: float = 0.0
    heel_block_overlap: float = 0.0
    nut_shelf_length: float = 5.0
    # nut_style "shelf" stands the nut on the neck's flat seat
    # (nut_shelf_length) in front of the fretboard's end; "slot" is the
    # Fender (Telecaster) way: the fretboard runs on past the nut line, a
    # slot nut_thickness wide milled nut_slot_depth below its crown there,
    # and the nut is glued into that slot. Behind it the board carries on
    # at full height for nut_slot_lip, then slopes down to the glue face
    # over nut_slot_taper, where it ends. With "slot" a headstock-adjusted
    # truss rod is reached Fender style too, uncovered (see
    # truss_rod_spoke_wheel). "zero_fret" puts a fret on the nut line (the
    # scale starts there) and the nut, only a string guide now, behind it in
    # a slot like "slot"'s: the board runs on past the nut line to hold
    # both. zero_fret_gap is the wood between the fret's slot and the nut,
    # for the fret to be pressed in: at least 3 mm, 5 mm before a locking
    # nut (None: that much). A locking nut takes the nut's place whichever
    # style is set.
    nut_style: Literal["shelf", "slot", "zero_fret"] = "shelf"
    zero_fret_gap: float | None = None
    nut_thickness: float = 3.5
    nut_slot_depth: float = 3.0
    nut_slot_lip: float = 3.0
    nut_slot_taper: float = 3.0
    # nut_jig adds a jig for filing the nut's string slots (see
    # geometry.neck.nut_jig), its own program Jig_nut_slots: a comb cut
    # from nut_jig_thickness sheet (its length along the neck) with the
    # machining form's nut_jig_tool_diameter cutter. It stands on the
    # fretboard against the nut's face, its underside on the radius, its
    # legs hugging the board's edges, its top nut_jig_height above the
    # board. From the top a slot comes down at every string's place on
    # the nut to the frets' height, each as wide as its string
    # (nut_jig_gauges: one per string, in inches or thousandths, in any
    # order, the thickest to the bass; empty takes a usual set,
    # .010-.046 on a six-string guitar, .045-.105 on a four-string bass)
    # plus nut_jig_slot_play, so the file for it slides through and
    # starts the nut's slot where its string goes. For a nut on the nut
    # line ("shelf" or "slot"), not a zero fret's or a locking nut.
    nut_jig: bool = False
    nut_jig_thickness: float = 3.0
    nut_jig_height: float = 5.0
    nut_jig_gauges: tuple[float, ...] = ()
    nut_jig_slot_play: float = 0.05
    # A Floyd Rose locking nut screwed down from the top (see
    # geometry.neck.locking_nut): "auto" takes the Floyd Rose Original R2
    # with a Floyd Rose or Lo-Pro Edge bridge (the 7- or 8-string nut on a
    # seven- or eight-string) and a plain nut otherwise; "none" is always a plain
    # nut; "r2" (41.3 mm), "r3" (42.85 mm), "r7" (47.6 mm, seven strings)
    # or "r8" (53.8 mm, eight strings; each needs nut_width at least that)
    # always a locking nut. Its seat on the neck runs the
    # nut's depth + 1 mm behind the nut line before the headstock face
    # starts. Its shelf sits from the frets' tops (fret_height above the
    # fretboard): the R2's on the fretboard, which runs on under the nut,
    # the R3's on the neck's seat on a shim. The two mounting screws get
    # locking_nut_screw_diameter pilot holes locking_nut_screw_depth below
    # the glue face, drilled by hand through the nut.
    locking_nut: Literal["auto", "none", "r2", "r3", "r7", "r8"] = "auto"
    fret_height: float = 1.2
    locking_nut_screw_diameter: float = 2.5
    locking_nut_screw_depth: float = 8.0
    # A real volute is compact and sits right behind the nut, not a long
    # gradual ramp that keeps the neck close to the raw headstock thickness
    # nearly out to fret 1 (which the previous 30 mm length did: fret 1
    # falls around X=34 mm). 12 mm keeps the whole taper well clear of the
    # fretted area while still being a smooth, tangent-continuous blend.
    headstock_volute_length: float = 12.0
    # Zero: any added swell here is, by definition, a local maximum that
    # must fall back down again to reconnect with its neighbours on both
    # sides — the depth rises toward the headstock, dips back down toward
    # the nut, rises a second time, then falls again into the neck. A
    # smooth monotonic taper (no added bump, using only the existing
    # smoothstep/smootherstep easing) still reads as a single round,
    # continuous curve from neck to headstock, it just never reverses.
    headstock_volute_depth: float = 0.0
    headstock_volute_peak_fraction: float = 0.25
    headstock_root_swell: float = 0.0
    # headstock_pointed_volute carves a volute into the back of the
    # headstock, behind the nut, where an angled headstock's short grain
    # is weakest (geometry.neck.Volute): drawn by default (below), or
    # (headstock_volute_style "arrow") seen from behind a rounded arrow
    # whose nose reaches a third of headstock_pointed_volute_length onto
    # the neck, widening to the neck's whole width and
    # headstock_pointed_volute_depth more wood than the plain back at its
    # fullest, 0.3 of its length behind the nut, then fading into the
    # headstock's back headstock_pointed_volute_length behind the nut. The
    # FreeCAD model and the neck's back programs both carry it (the blank
    # thick enough for it). No headless neck has one.
    headstock_pointed_volute: bool = False
    headstock_pointed_volute_depth: float = 4.0
    headstock_pointed_volute_length: float = 30.0
    # headstock_volute_style "drawn" (the default; "arrow" the rounded
    # arrow above) draws it as three lines across the back (in the
    # headstock editor; geometry.neck.Volute): its crest,
    # headstock_pointed_volute_depth proud of the plain back along it
    # (headstock_volute_points), and where it ends in the headstock's back
    # (headstock_volute_headstock_points) and in the neck's
    # (headstock_volute_neck_points): sharp on the crest, falling away from
    # it on a logarithmic curve to each, level there. Each holds half its
    # line seen from behind, (behind the nut, across) from the centre line
    # out to one side, mirrored, a smooth curve through them (a point
    # marked "corner" a sharp bend); or, its sides differing, the whole
    # line from the -Y side across to the +Y side (a point across below 0,
    # mirrored with the rest on a left-handed neck); empty, where drawing
    # one starts
    # (default_volute_lines: the crest bulging 7 mm onto the neck down the
    # middle, the ends 30 mm into the headstock and 13 to 22 mm onto the
    # neck).
    headstock_volute_style: Literal["arrow", "drawn"] = "drawn"
    headstock_volute_points: tuple[DrawnPoint, ...] = ()
    headstock_volute_headstock_points: tuple[DrawnPoint, ...] = ()
    headstock_volute_neck_points: tuple[DrawnPoint, ...] = ()
    # headstock_root_style "drawn" draws where the neck's rounded back runs
    # into the headstock's back (in the headstock editor while the volute is
    # off; geometry.neck.BackTransition): two lines across the back, where
    # the headstock's back begins (headstock_root_flat_points: its
    # rounding's shape) and where the neck's own profile does
    # (headstock_root_neck_points: how far the rounding runs out onto the
    # neck), the back turning evenly from the one into the other between
    # them, never proud of either (a volute is: its own three lines shape
    # the back while it is on). The headstock's back is its back plane,
    # level on a flat headstock, falling away behind the nut on an angled
    # one. Each holds half its line seen from behind, (behind the nut,
    # across) from the centre line out to one side, mirrored, or the whole
    # line, its sides differing, as a drawn volute's; empty, where drawing
    # starts (DEFAULT_ROOT_LINES: where the
    # smooth root runs, 20 mm behind the nut to 14 mm onto the neck,
    # straight across). "smooth" (the default) is the root the nut shelf
    # and headstock_volute_length shape; drawing a line in the editor
    # makes it "drawn".
    headstock_root_style: Literal["smooth", "drawn"] = "smooth"
    headstock_root_flat_points: tuple[DrawnPoint, ...] = ()
    headstock_root_neck_points: tuple[DrawnPoint, ...] = ()
    # A real reference Stratocaster neck (measured from an actual STEP
    # model) has an instant depth step and a separately, gradually
    # tapering plan-view width. The depth step in our own model is now a
    # genuine boolean seam (see headstock_transition_sections), not a
    # blend, so this length only controls how much room the width taper
    # gets — it no longer has to also fit a depth blend into the same
    # span. 15 mm keeps that narrowing visibly gradual rather than
    # cramming the headstock's whole plan width down to the nut width in
    # just a few mm.
    headstock_root_side_extension: float = 15.0
    nut_end_u_trim_depth: float = 12.0
    nut_end_u_side_fillet_radius: float = 2.0
    headstock_outer_d_profile_guide_extension: float = 0.0
    heel_root_length: float = 45.0
    heel_scoop_depth: float = 1.5
    heel_root_center_extension: float = 15.0
    # heel_root_style "drawn" draws where the neck's back runs into the
    # heel's block likewise (on Design › Neck; geometry.neck.BackTransition):
    # where the block's flat begins (heel_root_flat_points: the heel's
    # rounding) and where the neck's own profile does
    # (heel_root_neck_points), each half its line seen from behind, (ahead
    # of the heel's block, across) from the centre line out, mirrored, or
    # the whole line, its sides differing (as a drawn volute's: the heel
    # carved further back on the treble side for the top frets, say);
    # empty, where drawing starts (DEFAULT_HEEL_LINES, much as the smooth
    # heel: the block flat from its start straight across, the neck's
    # profile 45 mm ahead of it at the sides and 60 mm down the middle).
    # They lie between the 12th fret and the block. "smooth" (the default)
    # is the lead-in heel_root_length, heel_scoop_depth and
    # heel_root_center_extension shape.
    heel_root_style: Literal["smooth", "drawn"] = "smooth"
    heel_root_flat_points: tuple[DrawnPoint, ...] = ()
    heel_root_neck_points: tuple[DrawnPoint, ...] = ()
    neck_profile_exponent: float = 2.0
    profile_sample_count: int = 33
    segments_per_region: int = 12

    @classmethod
    def for_instrument(cls, instrument: Instrument) -> Prototype001Parameters:
        """Return the default parameters for an instrument.

        ``"electric_guitar"`` is the plain default; ``"bass_guitar"``
        applies ``INSTRUMENT_OVERRIDES["bass_guitar"]`` — a four-string,
        34-inch-scale bass with a wider, deeper neck, four in-line 19 mm
        tuner holes, a Precision Bass neck pickup and a Jazz Bass bridge
        pickup, a four-string hardtail and the Jazz Bass style body.

        Raises:
            NeckGeometryError: For an unknown instrument.
        """
        if instrument not in INSTRUMENT_OVERRIDES:
            raise NeckGeometryError(
                f"Unknown instrument {instrument!r}; choose one of "
                f"{', '.join(INSTRUMENT_OVERRIDES)}."
            )
        return cls(instrument=instrument, **INSTRUMENT_OVERRIDES[instrument])

    @property
    def fitted_stepped_top(self) -> bool:
        """Return whether the top is stepped as built: a carved top takes the
        whole top, its steps left out (setting_conditions)."""
        return self.body_stepped_top and not self.body_carved_top

    @property
    def flat_top(self) -> bool:
        """Return whether the top is flat, neither carved nor stepped: only a
        flat top takes an arm contour, a top bevel or an epoxy tray (left out
        otherwise, setting_conditions)."""
        return not self.body_carved_top and not self.body_stepped_top

    @property
    def fitted_neck_plate(self) -> str:
        """Return ``body_neck_plate`` as fitted: a plate holds a bolt-on
        neck's bolts only, any other neck taking none (setting_conditions)."""
        return self.body_neck_plate if self.neck_joint == "bolt_on" else "ferrules"

    @property
    def fitted_heel_relief(self) -> str:
        """Return ``body_heel_relief`` as cut: a neck run through the body
        has no heel to relieve (setting_conditions)."""
        return "none" if self.neck_runs_through else self.body_heel_relief

    @property
    def neck_runs_through(self) -> bool:
        """Whether the neck runs on into the body (neck-through or one piece)."""
        return self.neck_joint in ("neck_through", "one_piece")

    @property
    def cap_thickness(self) -> float:
        """Return the separate top's thickness as built (``body_cap_thickness``):
        none on a neck-through body, whose top the neck runs on through."""
        return 0.0 if self.neck_runs_through else self.body_cap_thickness

    @property
    def chambered(self) -> bool:
        """Return whether the core is chambered under a separate top as built
        (``body_chambers``): only with one, so not on a neck-through body."""
        return self.body_chambers and self.cap_thickness > 0.0

    @property
    def left_handed(self) -> bool:
        """Return whether the instrument is built as its left-handed mirror."""
        return self.handedness == "left"

    @property
    def bass_sign(self) -> float:
        """Return +1.0 when the bass strings are on +Y, -1.0 on -Y.

        -Y as drawn right-handed, +Y left-handed (mirrored with the rest).
        The strings, the fretboard, the pickups, the bridge and the body
        follow it; ``headstock_bass_side`` turns only the headstock
        (``headstock_sign``).
        """
        return 1.0 if self.left_handed else -1.0

    @property
    def headstock_sign(self) -> float:
        """Return the side the headstock's bass edge is on: +1.0 for +Y.

        ``headstock_bass_side`` as drawn, the other side when left-handed.
        On the strings' bass side (``bass_sign``) it is the headstock as
        drawn; on the treble side it is turned round, its mirror image,
        the strings wound on its tuners the other way round (a six in line
        turned round is a reverse one). Nothing else turns with it.
        """
        drawn = -1.0 if self.headstock_bass_side == "-y" else 1.0
        return -drawn if self.left_handed else drawn

    @property
    def built_body_shape(self) -> BodyShapeSpec:
        """Return the body shape as built: ``body_shape``, mirrored when left-handed."""
        return mirrored_shape(self.body_shape) if self.left_handed else self.body_shape

    @property
    def heel_flat_start_offset(self) -> float:
        """Return the derived distance from fret 24 to the flat heel start.

        ``heel_mounting_length`` is the user-facing, total length of the
        bolt-on mounting block.  The small ``neck_end_length`` extension
        after fret 24 is part of that total, so the flat block begins this
        far before fret 24.
        """
        return self.heel_mounting_length - self.neck_end_length

    @property
    def neck_end_length(self) -> float:
        """Return how far the neck runs on past the last fret, in mm.

        ``heel_length``; or, where a spoke wheel's recess in the fretboard's
        end (``truss_rod_wheel_in_end``) needs more, the recess and
        ``MIN_WHEEL_FRET_WOOD`` of board between it and the last fret's
        slot, however that fret leans.
        """
        if not self.truss_rod_wheel_in_end:
            return self.heel_length
        _, (_, slot_reach) = self._slots_by_the_wheel()
        wood = slot_reach + MIN_WHEEL_FRET_WOOD
        return max(self.heel_length, wood + self._wheel_recess_length())

    def _wheel_recess_length(self) -> float:
        """Return how long a spoke wheel's recess in the neck is."""
        if self.truss_rod_access_length is not None:
            return self.truss_rod_access_length
        gap = WHEEL_GAP if self.truss_rod_wheel_in_end else LEAST_WHEEL_GAP
        return self.truss_rod_nut_length + 2.0 * gap

    def _slots_by_the_wheel(self) -> tuple[tuple[float, float], tuple[float, float]]:
        """Return where the last two frets cross the centre line, each with
        how far its slot reaches from there along the neck over the width
        of a spoke wheel's recess, however the fret leans."""
        _, beside = wheel_room(self._wheel_recess_length(), self.truss_rod_nut_length)
        half = self.truss_rod_nut_diameter / 2.0 + beside
        before, last = (
            (
                fret.distance_from_nut,
                abs(self.fret_skew.at(fret.distance_from_nut)) * half
                + self.fret_slot_width / 2.0,
            )
            for fret in FretCalculator.calculate(
                self.centre_scale, self.fret_count, self.checked_frets_per_octave
            )[-2:]
        )
        return before, last

    def _wheel_recess(self, outline: NeckOutline) -> tuple[float, float] | None:
        """Return where a spoke wheel's recess in the neck starts and ends
        along it, or ``None`` for a wheel elsewhere, or none.

        Raises:
            NeckGeometryError: When the last fret space is too short for it.
        """
        if not self.truss_rod_wheel_in_neck:
            return None
        length = self._wheel_recess_length()
        if self.truss_rod_wheel_in_end:
            end = outline.heel_end_position
            return end - length, end
        (before, reach), (last, last_reach) = self._slots_by_the_wheel()
        front, back = before + reach, last - last_reach
        spare = back - front - 2.0 * MIN_WHEEL_SPACE_WOOD
        if length > spare + 1e-9:
            longest = max(0.0, spare - 2.0 * LEAST_WHEEL_GAP)
            raise NeckGeometryError(
                f"The spoke wheel's recess, {length:g} mm long, does not fit between "
                f"frets {self.fret_count - 1} and {self.fret_count}: their slots leave "
                f"{back - front:.1f} mm, and {MIN_WHEEL_SPACE_WOOD:g} mm of wood must "
                "stand beside each. Take a wheel at most "
                f"{math.floor(longest * 10.0) / 10.0:g} mm long "
                "(truss_rod_nut_length), or put it in the fretboard's end "
                "(truss_rod_spoke_wheel fretboard_end)."
            )
        middle = (front + back) / 2.0
        return middle - length / 2.0, middle + length / 2.0

    @property
    def headstock_shoulder_distance(self) -> float:
        """Return the plan-view distance used to form the headstock root.

        ``HeadstockPlan`` calls this a shoulder distance.  At the preset level
        it is deliberately named a root length: it controls how far the two
        sides run smoothly from the 42 mm neck into the full headstock width.
        It does not add a bulky volute below the player's thumb.
        """
        return self.headstock_root_length

    @property
    def heel_transition_length(self) -> float:
        """Return the longitudinal runout from playing neck into heel block.

        The separately configured ``heel_mounting_length`` remains fully flat
        for the bolt-on pocket.  This root length affects only the smooth
        lead-in immediately before that fixed mounting area.
        """
        return self.heel_root_length

    def _neck_pocket_outline(
        self,
        outline: NeckOutline,
        heel_end: float,
        body_outline: tuple[Point2D, ...] = (),
        end: float | None = None,
    ) -> tuple[Point2D, ...]:
        """Return the pocket polygon: the neck's own outline plus clearance.

        The pocket runs from ``heel_end - body_neck_pocket_length`` to
        ``heel_end`` — or, where ``body_outline`` reaches further forward
        in the neck's way, from ``POCKET_MOUTH`` ahead of it, so the pocket
        always opens through the body's front; between those the neck is
        ``nut_width`` wide at
        the nut tapering to ``last_fret_width`` at the last fret, then
        ``heel_width`` to the heel end. Every side wall sits
        ``body_neck_pocket_clearance`` outside the neck; a round heel's end
        (``neck_heel_end``) or a square one's rounded corners
        (``heel_corner_radius``) are followed that far out too, the
        pocket's end touching the heel's on the centre. Given an ``end``
        past the heel's, the pocket runs on to it as wide, its end square.
        """
        start = heel_end - self.body_neck_pocket_length
        lane = max(outline.heel_width, outline.last_fret_width) / 2.0
        front = min(
            (p.x for p in body_outline if abs(p.y) <= lane and p.x < heel_end),
            default=start,
        )
        start = min(start, front - POCKET_MOUTH)
        if start < 0.0:
            raise NeckGeometryError("Neck pocket must not reach past the nut.")
        # A set neck's pocket is a tight glue joint.
        clearance = (
            self.set_neck_glue_gap
            if self.neck_joint == "set"
            else self.body_neck_pocket_clearance
        )
        if not math.isfinite(clearance) or clearance < 0.0:
            raise NeckGeometryError("The neck pocket's clearance must not be negative.")
        last_fret = outline.last_fret_position

        def taper_half_width(x: float) -> float:
            fraction = x / last_fret
            return (
                outline.nut_width
                + (outline.last_fret_width - outline.nut_width) * fraction
            ) / 2.0

        stations: list[tuple[float, float]] = []
        flare = outline.heel_flare
        if flare is not None:
            # Along the neck's flare out to its wider heel.
            along = (
                flare.start + flare.length * k / HEEL_FLARE_SAMPLES
                for k in range(HEEL_FLARE_SAMPLES + 1)
            )
            xs = [start, *(x for x in along if start < x < heel_end), heel_end]
            stations = [(x, outline.half_width_at(x)) for x in xs]
        else:
            if start < last_fret:
                stations.append((start, taper_half_width(start)))
                stations.append((last_fret, outline.last_fret_width / 2.0))
                if outline.heel_width != outline.last_fret_width:
                    stations.append((last_fret, outline.heel_width / 2.0))
            else:
                stations.append((start, outline.heel_width / 2.0))
            stations.append((heel_end, outline.heel_width / 2.0))
        if end is not None:
            stations.append((end, outline.heel_width / 2.0))
        lower = [Point2D(x, -(half + clearance)) for x, half in stations]
        upper = [Point2D(x, half + clearance) for x, half in reversed(stations)]
        if end is not None:
            return tuple(lower + upper)
        # Round, or its corners, the heel's offset by the clearance, held at
        # the heel end.
        radius = outline.heel_end_radius
        corner = outline.heel_corner_radius
        return clip_to_heel_end(
            lower + upper,
            heel_end,
            outline.heel_width / 2.0 + clearance,
            radius + clearance if radius else 0.0,
            corner + clearance if corner else 0.0,
        )

    def _headstock_layout(self) -> _HeadstockLayout:
        """Resolve the headstock plan and tuner stations for the style.

        Stations: "3+3" mirrors ``tuner_station_distances`` onto both
        sides with ``tuner_side_offsets``. A row of tuners runs
        ``max(bass, treble)`` stations ``tuner_inline_spacing`` apart along
        the fuller side from ``tuner_inline_first_distance``; a 4+2 pair
        sits at the root on the other side, staggered half a station
        opposite the row's first two.

        Posts: in the row styles every post sits on its own string's
        straight continuation past the nut (the bridge-to-nut line from
        ``bridge_string_spacing`` and ``nut_string_spacing``), the post
        radius outboard of the string, so no string bends at the nut —
        or, with ``tuner_inline_offsets``, the row's posts sit at the
        offsets given (toward the row's side), the strings bending at the
        nut toward them. The
        row takes its side's strings nearest first (low E to the first
        bass post) and the pair the other side's outermost strings, so a
        six-in-line row runs diagonally across the centreline and a 4+2
        row converges toward it. A 3+3 keeps its given offsets: with both
        rows at the same stations, straight strings would put the D and G
        posts too close together.

        Holes where they are given: ``tuner_hole_points`` replaces every
        station with its own (distance, offset), the hole keeping the
        style's side, and the headstock grows past ``headstock_length``
        when the last hole needs it, as a row's does.

        Sides: the bass side is the headstock's own (``headstock_sign``).
        Turned round, all of it is the mirror image of the headstock as
        drawn; the string spacing is the same either way round, so every
        post still sits on a string's line, the strings taking them the
        other way round.

        Outline: each edge with tuners on it is the straight line fitted
        through those holes ``tuner_edge_offset`` further out, from the
        shoulder to the tip, so every hole sits the same distance from
        its edge — but never inside the style's ``HEADSTOCK_RESERVES``,
        the wood kept for carving a Strat or Music Man outline. An edge
        with no tuners is the reserve alone. Explicit
        ``headstock_shoulder_width`` / ``headstock_shoulder_shift`` /
        ``headstock_tip_width`` / ``headstock_tip_shift`` override the
        resolved ends. The headstock grows past ``headstock_length`` when
        the last tuner needs it.
        """
        bass_sign = self.headstock_sign
        bass_count, treble_count = HEADSTOCK_STYLES[self.headstock_style]
        self._check_inline_offsets()
        hole_edge = self.tuner_hole_diameter / 2.0 + self.tuner_edge_clearance

        # Bass-positive lateral position of string n (1 = low E) at a
        # distance past the nut, continuing its bridge-to-nut line.
        def string_u(string: int, distance: float) -> float:
            spacing = (
                self.nut_string_spacing
                + (self.nut_string_spacing - self.bridge_string_spacing)
                * distance
                / self.centre_scale
            )
            return ((self.string_count + 1) / 2.0 - string) * spacing

        stations: list[tuple[float, Side, float]] = []  # distance, side, u
        sides: tuple[Side, ...] | None
        distances: tuple[float, ...]
        offsets: tuple[float, ...]
        if bass_count == treble_count:
            for distance, offset in zip(
                self.tuner_station_distances, self.tuner_side_offsets, strict=True
            ):
                stations.append((distance, "bass", offset))
                stations.append((distance, "treble", -offset))
            length = self.headstock_length
            sides = None
            distances = self.tuner_station_distances
            offsets = self.tuner_side_offsets
        else:
            row_side: Side
            pair_side: Side
            row_side, pair_side = (
                ("bass", "treble") if bass_count >= treble_count else ("treble", "bass")
            )
            row_count = max(bass_count, treble_count)
            pair_count = min(bass_count, treble_count)
            first, spacing = self.tuner_inline_first_distance, self.tuner_inline_spacing
            row_strings = (
                list(range(1, row_count + 1))
                if row_side == "bass"
                else list(range(self.string_count, self.string_count - row_count, -1))
            )
            pair_strings = (
                list(range(self.string_count, self.string_count - pair_count, -1))
                if pair_side == "treble"
                else list(range(1, pair_count + 1))
            )
            post_radius = self.tuner_post_diameter / 2.0
            row_sign = 1.0 if row_side == "bass" else -1.0
            pair_sign = -row_sign
            # Posts on both sides follow the strings, so the middle strings'
            # posts meet near the centreline; when they would crowd each
            # other (a 4+3), stretch the station spacing just enough.
            gap = self.tuner_hole_diameter + self.tuner_hole_clearance
            for _ in range(60):
                row_distances = [first + index * spacing for index in range(row_count)]
                stations = [
                    (
                        distance,
                        row_side,
                        row_sign * self.tuner_inline_offsets[index]
                        if self.tuner_inline_offsets
                        else string_u(string, distance) + row_sign * post_radius,
                    )
                    for index, (distance, string) in enumerate(
                        zip(row_distances, row_strings, strict=True)
                    )
                ]
                # The opposite side's tuners sit between the row's stations.
                stations += [
                    (
                        first + (step + 0.5) * spacing,
                        pair_side,
                        string_u(string, first + (step + 0.5) * spacing)
                        + pair_sign * post_radius,
                    )
                    for step, string in enumerate(pair_strings)
                ]
                crowded = any(
                    math.hypot(a[0] - b[0], a[2] - b[2]) < gap
                    for index, a in enumerate(stations)
                    for b in stations[index + 1 :]
                )
                if not crowded:
                    break
                spacing += 0.5
            length = max(
                self.headstock_length,
                max(row_distances) + hole_edge + self.tuner_tip_margin,
            )
            sides = tuple(side for _, side, _ in stations)
            distances = tuple(distance for distance, _, _ in stations)
            # Offsets are measured toward the hole's own side; a row post
            # past the centreline gets a negative one.
            offsets = tuple(u if side == "bass" else -u for _, side, u in stations)
        if self.tuner_hole_points:
            stations = self._placed_tuner_stations(stations)
            sides = tuple(side for _, side, _ in stations)
            distances = tuple(distance for distance, _, _ in stations)
            offsets = tuple(u if side == "bass" else -u for _, side, u in stations)
            length = max(length, max(distances) + hole_edge + self.tuner_tip_margin)

        # Edges: fit each side's line through its holes, edge_offset out,
        # never inside the style's reserve; then, keeping the shoulder
        # end, push the tip end out until the line clears every hole (a
        # row that has crossed the centreline needs room on the far side
        # too) by tuner_edge_clearance.
        root = self.headstock_root_length
        reserve = HEADSTOCK_RESERVES.get(self.headstock_style)
        row_side_of_style: Side = "bass" if bass_count >= treble_count else "treble"
        halves: dict[Side, tuple[float, float]] = {}
        for side in ("bass", "treble"):
            sign = 1.0 if side == "bass" else -1.0
            reserve_shoulder, reserve_tip = (
                (None, None)
                if reserve is None
                else reserve[0 if side == row_side_of_style else 1]
            )
            points = [
                (distance, sign * u + self.tuner_edge_offset)
                for distance, hole_side, u in stations
                if hole_side == side
            ]
            if len(points) >= 2:
                mean_d = sum(d for d, _ in points) / len(points)
                mean_e = sum(e for _, e in points) / len(points)
                slope = sum((d - mean_d) * (e - mean_e) for d, e in points) / sum(
                    (d - mean_d) ** 2 for d, _ in points
                )
                shoulder_half = mean_e + slope * (root - mean_d)
                tip_half = mean_e + slope * (length - mean_d)
                if reserve_shoulder is not None:
                    shoulder_half = max(shoulder_half, reserve_shoulder)
                if reserve_tip is not None:
                    tip_half = max(tip_half, reserve_tip)
            elif points:
                # A lone tuner on this side (a 4+1's): the edge runs
                # straight past it, tuner_edge_offset out.
                ((_, edge),) = points
                shoulder_half = max(reserve_shoulder or 0.0, edge)
                tip_half = max(reserve_tip or 0.0, edge)
            else:
                shoulder_half = reserve_shoulder or 0.0
                tip_half = reserve_tip or 0.0

            # The posts follow converging strings, so a row's holes are not
            # quite in line and the fitted edge passes nearer the end ones;
            # past the 0.5 mm the clearance check allows, move it out.
            def edge_at(distance: float, shoulder: float, tip: float) -> float:
                fraction = (distance - root) / (length - root)
                return shoulder + (tip - shoulder) * fraction

            short = max(
                (
                    edge - edge_at(d, shoulder_half, tip_half)
                    for d, edge in points
                    if d > root
                ),
                default=0.0,
            )
            if short > 0.5:
                shoulder_half += short
                tip_half += short
            for distance, _, u in stations:
                fraction = (distance - root) / (length - root)
                if fraction <= 0.0:
                    continue
                required = sign * u + hole_edge + 0.01
                tip_half = max(
                    tip_half, (required - shoulder_half * (1.0 - fraction)) / fraction
                )
            halves[side] = (shoulder_half, tip_half)
        shoulder_bass, tip_bass = halves["bass"]
        shoulder_treble, tip_treble = halves["treble"]
        shoulder_width = shoulder_bass + shoulder_treble
        shoulder_shift = (shoulder_bass - shoulder_treble) / 2.0
        tip_width_final = tip_bass + tip_treble
        tip_shift = (tip_bass - tip_treble) / 2.0
        if self.headstock_shoulder_width is not None:
            shoulder_width = self.headstock_shoulder_width
        if self.headstock_shoulder_shift is not None:
            shoulder_shift = self.headstock_shoulder_shift
        if self.headstock_tip_width is not None:
            tip_width_final = self.headstock_tip_width
        if self.headstock_tip_shift is not None:
            tip_shift = self.headstock_tip_shift
        return _HeadstockLayout(
            length,
            shoulder_width,
            shoulder_shift,
            tip_width_final,
            tip_shift,
            bass_sign,
            distances,
            sides,
            offsets,
        )

    def body_layout(self) -> BodyLayout:
        """Return the body's outline and every feature, without validating it.

        Cheap: only the neck's plan outline is built, not its surfaces.
        The web app's body editor draws these features over an outline the
        user is still drawing, so nothing here checks that they fit; the
        full ``build`` does that when it makes the ``BodySolid``.
        """
        self._check_bridge_strings()
        # The steps are drawn wherever they fall; the build checks them.
        return self._body_layout(self.neck_outline(), check_steps=False)

    def _placed_tuner_stations(
        self, stations: list[tuple[float, Side, float]]
    ) -> list[tuple[float, Side, float]]:
        """Return the style's stations moved to ``tuner_hole_points``.

        Args:
            stations: The style's holes as (distance, side, bass-positive
                lateral position), in the style's order.

        Returns:
            The same holes, each at its given (distance, offset), the
            offset turned bass-positive.

        Raises:
            NeckGeometryError: If the points are not one finite
                (distance, offset) per hole, or a side's do not run from
                the nut to the tip.
        """
        points = self.tuner_hole_points
        if len(points) != len(stations):
            raise NeckGeometryError(
                f"A {self.headstock_style} headstock has {len(stations)} tuner "
                f"holes; tuner_hole_points gives {len(points)}: one (distance, "
                "offset) per hole, or none to lay them out by the style."
            )
        if not all(
            len(point) == 2 and all(math.isfinite(value) for value in point)
            for point in points
        ):
            raise NeckGeometryError(
                "tuner_hole_points must be finite (distance, offset) pairs."
            )
        placed: list[tuple[float, Side, float]] = [
            (distance, side, offset if side == "bass" else -offset)
            for (distance, offset), (_, side, _) in zip(points, stations, strict=True)
        ]
        for side in ("bass", "treble"):
            distances = [
                distance for distance, hole_side, _ in placed if hole_side == side
            ]
            if distances != sorted(distances):
                raise NeckGeometryError(
                    f"tuner_hole_points: the {side} side's holes must run from "
                    "the nut to the tip."
                )
        return placed

    def _check_inline_offsets(self) -> None:
        """Check that ``tuner_inline_offsets``, if given, fit the style's row.

        Raises:
            NeckGeometryError: If the style has no row, or the offsets are
                not one finite value per tuner in it.
        """
        if not self.tuner_inline_offsets:
            return
        bass_count, treble_count = HEADSTOCK_STYLES[self.headstock_style]
        if bass_count == treble_count:
            raise NeckGeometryError(
                "tuner_inline_offsets places a row of tuners; a "
                f"{self.headstock_style} headstock has none (use "
                "tuner_side_offsets)."
            )
        row_count = max(bass_count, treble_count)
        if len(self.tuner_inline_offsets) != row_count:
            raise NeckGeometryError(
                f"A {self.headstock_style} headstock's row needs "
                f"{row_count} tuner_inline_offsets, one per tuner from the "
                "nut outward."
            )
        if not all(math.isfinite(value) for value in self.tuner_inline_offsets):
            raise NeckGeometryError("tuner_inline_offsets must be finite.")

    def _check_headstock_plan(
        self, layout: _HeadstockLayout, length: float, drawn: bool
    ) -> None:
        """Name the setting behind a headstock plan that cannot be drawn.

        ``HeadstockPlan`` can only say that one of its dimensions is not
        positive; this says which setting made it so, and how to mend it.
        A drawn outline is its edges, so the fitted widths are not checked
        for it: a fitted outline that would narrow to nothing (a
        ``headstock_length`` far past the tuners) does not stop a drawing.

        Args:
            layout: The resolved (fitted) headstock layout.
            length: The plan's length: the drawn edges' or the fitted one.
            drawn: Whether the plan is the drawn edges.

        Raises:
            HeadstockGeometryError: If the nut, the root or a fitted or
                given width is not positive, or the root is not shorter
                than the headstock.
        """
        if not (math.isfinite(self.nut_width) and self.nut_width > 0.0):
            raise HeadstockGeometryError(
                f"nut_width must be positive (it is {self.nut_width:g} mm)."
            )
        root = self.headstock_root_length
        if not (math.isfinite(root) and 0.0 < root < length):
            raise HeadstockGeometryError(
                f"headstock_root_length ({root:g} mm) must be positive and "
                f"shorter than the headstock ({length:g} mm)."
            )
        if drawn:
            return
        for name, given, width, where, at in (
            (
                "headstock_shoulder_width",
                self.headstock_shoulder_width,
                layout.shoulder_width,
                "shoulder",
                root,
            ),
            (
                "headstock_tip_width",
                self.headstock_tip_width,
                layout.tip_width,
                "tip",
                layout.length,
            ),
        ):
            if math.isfinite(width) and width > 0.0:
                continue
            if given is not None:
                raise HeadstockGeometryError(
                    f"{name} must be positive (it is {given:g} mm)."
                )
            raise HeadstockGeometryError(
                f"The fitted headstock narrows to {width:.1f} mm at its "
                f"{where}, {at:g} mm from the nut: shorten headstock_length "
                f"(or bring the last tuner nearer the nut), or set {name}."
            )

    def headstock_plan(self) -> HeadstockPlan:
        """Return the headstock's plan outline, its tuner holes unchecked.

        The headstock editor draws a drawing its tuners no longer fit (a
        changed scale moves an in-line row's posts), so that it can be
        mended; ``headstock_design`` checks the holes.

        Raises:
            HeadstockGeometryError: If the plan is invalid.
        """
        if self.headless:
            return self._headless_design()[0]
        return self._plan(self._headstock_layout())

    def _plan(self, layout: _HeadstockLayout) -> HeadstockPlan:
        """Return the plan from the fitted layout, or the drawn edges."""
        drawn = (
            self.headstock_outline == "drawn"
            and bool(self.headstock_bass_edge)
            and bool(self.headstock_treble_edge)
        )
        length = self.headstock_bass_edge[-1][0] if drawn else layout.length
        self._check_headstock_plan(layout, length, drawn)
        return HeadstockPlan(
            length,
            self.nut_width,
            self.headstock_root_length,
            layout.shoulder_width,
            layout.tip_width,
            shoulder_shift=layout.shoulder_shift,
            tip_shift=layout.tip_shift,
            bass_sign=layout.bass_sign,
            bass_edge=self.headstock_bass_edge if drawn else None,
            treble_edge=self.headstock_treble_edge if drawn else None,
            tip_points=self.built_tip_points() if drawn else (),
        )

    def headstock_design(self) -> tuple[HeadstockPlan, TunerLayout]:
        """Return the headstock plan and its tuner holes, validated.

        Cheap: no solids are built. With ``headstock_outline == "drawn"``
        and both edges given, the plan uses the drawn edges and its length
        is theirs; every tuner hole must then sit at least
        ``tuner_edge_offset`` (less 0.5 mm) from the drawn outline.

        Raises:
            NeckGeometryError: If a hole comes too close to a drawn edge.
            HeadstockGeometryError: If the plan or holes are invalid.
        """
        if self.headless:
            return self._headless_design()
        layout = self._headstock_layout()
        plan = self._plan(layout)
        drawn = plan.is_drawn
        tuners = TunerLayout(
            plan,
            hole_diameter=self.tuner_hole_diameter,
            station_distances=layout.stations,
            side_offsets=layout.offsets,
            minimum_edge_clearance=self.tuner_edge_clearance,
            minimum_hole_clearance=self.tuner_hole_clearance,
            sides=layout.sides,
        )
        if drawn:
            for hole in tuners.holes:
                gap = distance_to_headstock_edge(plan, hole.center)
                if gap < self.tuner_edge_offset - 0.5:
                    raise NeckGeometryError(
                        f"Tuner {hole.side} {hole.index} is {gap:.1f} mm from the "
                        f"drawn headstock edge; keep it at least "
                        f"{self.tuner_edge_offset:g} mm away."
                    )
        return plan, tuners

    def _headless_design(self) -> tuple[HeadstockPlan, TunerLayout]:
        """Return a headless neck's headpiece and its (empty) tuner layout.

        The headpiece runs ``headless_length`` behind the nut, as wide as
        the nut all along; it has no tuner holes.
        """
        plan = HeadstockPlan(
            self.headless_length,
            self.nut_width,
            min(self.headstock_root_length, self.headless_length / 2.0),
            self.nut_width,
            self.nut_width,
            bass_sign=self.bass_sign,
        )
        tuners = TunerLayout(
            plan,
            hole_diameter=self.tuner_hole_diameter,
            station_distances=(),
            side_offsets=(),
        )
        return plan, tuners

    def tuner_centres(self) -> tuple[tuple[str, float, float], ...]:
        """Return ``(side, x, y)`` of every tuner hole, without validating.

        The web app's headstock editor draws these fixed holes under the
        edges being drawn; a headless neck has none.
        """
        if self.headless:
            return ()
        layout = self._headstock_layout()
        centres: list[tuple[str, float, float]] = []
        for index, (distance, offset) in enumerate(
            zip(layout.stations, layout.offsets, strict=True)
        ):
            sides: tuple[Side, ...] = (
                ("bass", "treble") if layout.sides is None else (layout.sides[index],)
            )
            for side in sides:
                sign = layout.bass_sign * (1.0 if side == "bass" else -1.0)
                centres.append((side, -distance, sign * offset))
        return tuple(centres)

    def key_angles(self) -> tuple[float, ...]:
        """Return how far each tuner's key is turned, in ``tuner_centres``' order.

        Degrees from straight out across the neck, positive toward the
        tip: ``tuner_key_angles``, or every key straight out (0) when none
        is given. A headless neck has no tuners.

        Returns:
            One angle per tuner hole.

        Raises:
            NeckGeometryError: If the angles are not one per tuner hole,
                each finite and at most 90 degrees from straight out.
        """
        if self.headless:
            return ()
        holes = sum(HEADSTOCK_STYLES[self.headstock_style])
        angles = self.tuner_key_angles or (0.0,) * holes
        if len(angles) != holes:
            raise NeckGeometryError(
                f"A {self.headstock_style} headstock has {holes} tuners; "
                f"tuner_key_angles gives {len(angles)}: one angle per tuner, "
                "or none for every key straight out."
            )
        if not all(math.isfinite(angle) and abs(angle) <= 90.0 for angle in angles):
            raise NeckGeometryError(
                "tuner_key_angles must be finite, each at most 90 degrees "
                "from straight out."
            )
        return angles

    def string_tuners(self) -> tuple[int | None, ...]:
        """Return which tuner each string, bass first, is wound on.

        Indices into ``tuner_centres``: the bass side's tuners from the nut
        out take the bass strings from the outside in, the treble side's
        the treble strings from the outside in (as a Gibson's or a
        Fender's). A headstock turned round (``headstock_bass_side``) is
        the mirror image, so the strings take its tuners the other way
        round, the high E the one its bass side's would as drawn. ``None``
        for a string with no tuner.
        """
        sides = [side for side, _, _ in self.tuner_centres()]
        bass = [index for index, side in enumerate(sides) if side == "bass"]
        treble = [index for index, side in enumerate(sides) if side == "treble"]
        count = self.string_count
        wound = [*bass, *reversed(treble)][:count]
        tuners: list[int | None] = [*wound, *[None] * (count - len(wound))]
        if self.headstock_sign != self.bass_sign:
            tuners.reverse()
        return tuple(tuners)

    def _roundover_square(
        self,
        outline: Sequence[Point2D],
        neck_plate: tuple[tuple[Point2D, ...], tuple[tuple[float, float], ...]] | None,
    ) -> tuple[tuple[Point2D, ...], ...]:
        """Return where the back's roundover stops short of the neck plate.

        Where the plate sits nearer the edge than the roundover and its
        wall (``NECK_PLATE_EDGE_WALL``), as a Stratocaster's does (3 mm
        in), the edge round it is left square, to blend by hand, as
        builders stop the router short of the plate: the plate grown by
        the roundover, the wall and ``ROUNDOVER_PLATE_CLEARANCE``. Else
        none: the roundover runs all round.
        """
        radius = self.body_back_edge_radius
        if neck_plate is None or radius <= 0.0:
            return ()
        plate = neck_plate[0]
        reach = radius + NECK_PLATE_EDGE_WALL
        if all(distance_to_boundary(point, outline) >= reach for point in plate):
            return ()
        grown = reach + ROUNDOVER_PLATE_CLEARANCE
        return (
            offset_polygon(
                plate, grown, inward=False, arc_spacing=2.0, sample_spacing=5.0
            ),
        )

    def _neck_plate(
        self,
        heel_end: float,
        bevel: HeelRelief | None = None,
        pocket: TracedCavity | None = None,
    ) -> tuple[tuple[Point2D, ...], tuple[tuple[float, float], ...]] | None:
        """Return the neck plate's outline and its bolts' centres, or ``None``.

        ``None`` with ferrules (``body_neck_plate``). The plate is centred
        across the neck, its holes in a rectangle
        ``body_neck_plate_hole_inset`` in from its edges, the pair nearer
        the heel end as near it as ``body_neck_bolt_end_wall`` allows (or
        the rectangle centred ``body_neck_bolt_center_offset`` ahead of it),
        and its corners rounded about the holes. On a ``bevel`` its bolts
        lean as they go in (``_bolt_exit``), so the tail pair is placed
        where they come out in the ``pocket``. An
        ``"asymmetric"`` plate has its treble corner toward the nut clipped
        ``body_neck_plate_clip`` along each edge, and that corner's bolt
        moved in along the diagonal to keep the inset from the clip. The
        bolts come in the default rectangle's order.

        Raises:
            BodyGeometryError: For sizes that are not finite and positive,
                holes that do not fit in the plate, or a clip of half its
                narrower side or more.
        """
        if self.fitted_neck_plate == "ferrules":
            return None
        length = self.body_neck_plate_length
        width = self.body_neck_plate_width
        inset = self.body_neck_plate_hole_inset
        clip = self.body_neck_plate_clip
        if not all(
            math.isfinite(value) and value > 0.0
            for value in (length, width, inset, clip)
        ):
            raise BodyGeometryError("Neck plate sizes must be finite and positive.")
        radius = self.body_neck_bolt_hole_diameter / 2.0
        if not radius < inset < min(length, width) / 2.0 - radius:
            raise BodyGeometryError(
                "The neck plate's holes must fit in it: body_neck_plate_hole_inset "
                "must be more than the bolt hole's radius and leave the holes "
                "apart."
            )
        clipped = self.fitted_neck_plate == "asymmetric"
        if clipped and clip >= min(length, width) / 2.0:
            raise BodyGeometryError(
                "body_neck_plate_clip must be under half the neck plate's "
                "narrower side."
            )
        spacing = length - 2.0 * inset
        half_x, half_y = length / 2.0, width / 2.0
        # The tail pair come out in the pocket the end wall short of the
        # heel's end beside them (or the rectangle is centred the offset
        # ahead of the heel end), the plate centred across the neck.
        neck = self.neck_outline()

        def out(y: float) -> float:
            return (
                heel_end
                - neck.heel_end_inset(y)
                - radius
                - self.body_neck_bolt_end_wall
            )

        tails = (half_y - inset, inset - half_y)
        centre_y = 0.0
        if self.body_neck_bolt_center_offset is None:
            centre = min(out(y) for y in tails) - spacing / 2.0
        else:
            centre = heel_end - self.body_neck_bolt_center_offset
        if bevel is not None and bevel.profile == "plane":
            # On a bevel the bolts lean as they go in (_bolt_exit): the tail
            # pair are placed where they come out (the one nearer the heel
            # end deciding), and on one sloping toward the treble corner the
            # plate sits toward the treble side as far as they lean toward
            # the bass side, so they come out either side of the centreline.
            # Each depends a little on the other: a few rounds settle them.
            deep, face = bevel.plane
            rate = bevel.depth / (deep - face)
            ax, ay = bevel.plane_axis
            bolt_depth = self.body_thickness - pocket.depth if pocket else 0.0
            for _ in range(4):
                if self.body_neck_bolt_center_offset is None:
                    tail = min(
                        (
                            out(centre_y + y)
                            + rate * ax * bolt_depth
                            - rate * rate * ax * (ay * (centre_y + y) - face)
                        )
                        / (1.0 + (rate * ax) ** 2)
                        for y in tails
                    )
                    centre = tail - spacing / 2.0
                centre_y = (
                    rate * ay * bolt_depth - rate * rate * ay * (ax * centre - face)
                ) / (1.0 + (rate * ay) ** 2)
        treble = -self.bass_sign
        # The corners counter-clockwise, the clipped one (toward the nut on
        # the treble side) cut by a chord ``clip`` along each edge.
        corners = [
            Point2D(centre - half_x, centre_y - half_y),
            Point2D(centre + half_x, centre_y - half_y),
            Point2D(centre + half_x, centre_y + half_y),
            Point2D(centre - half_x, centre_y + half_y),
        ]
        vertices: list[Point2D] = []
        for index, corner in enumerate(corners):
            nut_treble = Point2D(centre - half_x, centre_y + treble * half_y)
            if not clipped or corner != nut_treble:
                vertices.append(corner)
                continue
            for neighbour in (corners[index - 1], corners[(index + 1) % 4]):
                edge = math.hypot(neighbour.x - corner.x, neighbour.y - corner.y)
                vertices.append(
                    Point2D(
                        corner.x + (neighbour.x - corner.x) / edge * clip,
                        corner.y + (neighbour.y - corner.y) / edge * clip,
                    )
                )
        outline = rounded_polygon_points(vertices, [inset] * len(vertices))
        bolts = []
        for sx, sy in ((-1.0, -1.0), (1.0, -1.0), (-1.0, 1.0), (1.0, 1.0)):
            x = centre + sx * (half_x - inset)
            y = centre_y + sy * (half_y - inset)
            if clipped and sx < 0.0 and sy == treble:
                # In along the diagonal until the clip is ``inset`` away.
                shift = max(
                    0.0, (clip / math.sqrt(2.0) + inset - inset * math.sqrt(2.0))
                ) / math.sqrt(2.0)
                x += shift
                y -= sy * shift
            bolts.append((x, y))
        return outline, tuple(bolts)

    def _neck_bolt_holes(
        self,
        outline: NeckOutline,
        heel_end: float,
        pocket: TracedCavity,
        heel_relief: HeelRelief | None = None,
        plate_bolts: tuple[tuple[float, float], ...] | None = None,
    ) -> tuple[DrilledHole, ...]:
        """Return the neck bolts' ferrule counterbores and bolt holes.

        Their depths are from the back face: a ferrule under a heel relief
        sinks ``body_neck_ferrule_depth`` into the relief's surface, so its
        counterbore is that much deeper from the face. With a neck plate
        the bolts are at its holes (``plate_bolts``, see ``_neck_plate``),
        where they stay, and have no ferrules; on a bevel, only a centre
        mark ``NECK_BOLT_MARK_DEPTH`` into it each, the holes drilled by
        hand (``_tilted_neck_bolts``), and their end wall measured where
        they come out in the pocket.

        Each bolt keeps its place along the neck (the body shape's
        ``neck_bolts`` or the default rectangle) and, with
        ``body_neck_bolts_outward``, moves out across the neck, on its own
        side, as far from the truss rod as it can: until
        ``body_neck_bolt_edge_wall`` of wood is left between its hole and
        the neck's edge, or — nearer the body's edge — until its ferrule
        keeps ``NECK_FERRULE_BODY_WALL`` of wood to it. A ferrule may run
        past the neck pocket, but must stay in the body.

        Raises:
            BodyGeometryError: If the sizes are not positive, the bolt hole
                is not narrower than its ferrule, the neck pocket is at least
                as deep as the body, a bolt leaves less than
                the edge wall to the neck's edge or less than 3 mm of wood to
                the truss-rod channel or its nut pocket, a ferrule leaves the
                body, two ferrules overlap, or a ferrule under the heel
                relief leaves less than ``NECK_BOLT_MIN_WOOD`` over the
                pocket.
        """
        sizes = (
            self.body_neck_bolt_spacing_x,
            self.body_neck_bolt_spacing_y,
            self.body_neck_ferrule_diameter,
            self.body_neck_ferrule_depth,
            self.body_neck_bolt_hole_diameter,
            self.body_neck_bolt_edge_wall,
            self.body_neck_bolt_end_wall,
        )
        if not all(math.isfinite(value) and value > 0.0 for value in sizes):
            raise BodyGeometryError("Neck-bolt sizes must be finite and positive.")
        if self.body_neck_bolt_hole_diameter >= self.body_neck_ferrule_diameter:
            raise BodyGeometryError(
                "The neck-bolt hole must be narrower than its ferrule."
            )
        # The bolts run from the back up to the pocket's floor, so a pocket
        # as deep as the body leaves them no wood.
        if pocket.depth >= self.body_thickness:
            raise BodyGeometryError(
                f"Neck pocket depth ({pocket.depth:g} mm, the heel thickness) "
                "must leave material beneath its floor in the "
                f"{self.body_thickness:g} mm thick body."
            )
        centres = self._neck_bolt_centres(heel_end, plate_bolts)
        radius = self.body_neck_bolt_hole_diameter / 2.0
        wall = self.body_neck_bolt_edge_wall
        ferrule_reach = self.body_neck_ferrule_diameter / 2.0 + NECK_FERRULE_BODY_WALL

        neck_half_width = outline.half_width_at

        keep_clear = self.truss_rod(outline).keep_clear()

        def rod_gap(x: float, y: float) -> float:
            gaps = [
                abs(y) - radius - half
                for front, back, half in keep_clear
                if front - radius < x < back + radius
            ]
            return min(gaps, default=math.inf)

        body_outline = self.built_body_shape.outline_points(
            heel_end, self.body_widening_amount()
        )

        def ferrule_in_body(x: float, y: float) -> bool:
            return point_in_polygon(Point2D(x, y), body_outline) and all(
                point_in_polygon(
                    Point2D(
                        x + ferrule_reach * math.cos(math.pi * step / 18.0),
                        y + ferrule_reach * math.sin(math.pi * step / 18.0),
                    ),
                    body_outline,
                )
                for step in range(36)
            )

        bolt_depth = self.body_thickness - pocket.depth
        tilted = plate_bolts is not None and self._bevel_lean(heel_relief) != (
            0.0,
            0.0,
        )

        def exit_at(x: float, y: float) -> tuple[float, float]:
            # On a bevel, where the bolt comes out in the pocket.
            if tilted and heel_relief is not None:
                return self._bolt_exit(x, y, heel_relief, bolt_depth)
            return x, y

        def outward(x: float, side: float) -> float | None:
            # From the neck's edge in toward the rod, the first spot whose
            # ferrule keeps its wood to the body's edge.
            limit = neck_half_width(x) - wall - radius
            for step in range(int(max(0.0, limit) / 0.25) + 1):
                candidate = side * (limit - 0.25 * step)
                if rod_gap(x, candidate) < 3.0:
                    return None
                if ferrule_in_body(x, candidate):
                    return candidate
            return None

        def clear_of_end(x: float, y: float) -> float:
            # A round heel ends short of its end beside the bolt: moved
            # toward the neck as far as that, if need be, to keep its end
            # wall.
            short = outline.heel_end_inset(y)
            fits = heel_end - short - radius - self.body_neck_bolt_end_wall
            return max(x - short, min(x, fits))

        placed: list[tuple[float, float]] = []
        for index, (x, y) in enumerate(centres, start=1):
            limit = neck_half_width(x) - wall - radius
            side = 1.0 if y > 0.0 else -1.0 if y < 0.0 else 1.0
            if self.body_neck_bolts_outward and plate_bolts is None:
                found = outward(x, side)
                if found is not None and clear_of_end(x, found) != x:
                    # Sought out again where it is moved to.
                    x = clear_of_end(x, found)
                    limit = neck_half_width(x) - wall - radius
                    found = outward(x, side)
                if found is None:
                    raise BodyGeometryError(
                        f"Neck bolt {index} at {x - heel_end:.1f} mm from the heel "
                        "end has no room: nowhere between the truss rod (3 mm of "
                        f"wood) and the neck's edge ({wall:g} mm) does its ferrule "
                        f"keep {NECK_FERRULE_BODY_WALL:g} mm of wood to the body's "
                        "edge; move it along the neck (drag it in the body editor)."
                    )
                y = found
            elif plate_bolts is None:
                x = clear_of_end(x, y)
            where = f"({x - heel_end:.1f}, {y:.1f}) from the heel end"
            end_x, end_y = exit_at(x, y)
            # To the heel's end beside it (short of the end on the centre
            # where it is round).
            end_wall = heel_end - outline.heel_end_inset(end_y) - (end_x + radius)
            if end_wall < self.body_neck_bolt_end_wall - 1e-6:
                raise BodyGeometryError(
                    f"Neck bolt {index} at {where} leaves {end_wall:.1f} mm of wood "
                    f"to the neck's heel end, under {self.body_neck_bolt_end_wall:g} "
                    "mm; move it toward the neck."
                )
            # In the neck, where it comes out in the pocket (where it went in,
            # but for a plate tilted toward the treble corner).
            if abs(end_y) > limit + 1e-6:
                raise BodyGeometryError(
                    f"Neck bolt {index} at {where} leaves under {wall:g} mm of "
                    "wood to the neck's edge; "
                    + (
                        "use a narrower neck plate (body_neck_plate_width)."
                        if plate_bolts is not None
                        else "move it in."
                    )
                )
            if rod_gap(x, y) < 3.0:
                raise BodyGeometryError(
                    f"Neck bolt {index} at {where} is within 3 mm of the truss rod"
                    + (
                        "; use a wider neck plate or a smaller clip "
                        "(body_neck_plate_width, body_neck_plate_clip)."
                        if plate_bolts is not None
                        else ", and its ferrule has no room further out; move it "
                        "along the neck (drag it in the body editor)."
                    )
                )
            if plate_bolts is not None:
                # The plate itself is checked with the body (BodySolid).
                placed.append((x, y))
                continue
            if not ferrule_in_body(x, y):
                raise BodyGeometryError(
                    f"Neck bolt {index} ferrule at {where} leaves under "
                    f"{NECK_FERRULE_BODY_WALL:g} mm of wood to the body's edge; move "
                    "it along the neck (drag it in the body editor)."
                )
            for other, (ox, oy) in enumerate(placed, start=1):
                if math.hypot(x - ox, y - oy) < (
                    self.body_neck_ferrule_diameter + NECK_FERRULE_BODY_WALL
                ):
                    raise BodyGeometryError(
                        f"Neck bolts {other} and {index} ferrules overlap; move "
                        "them further apart along the neck."
                    )
            placed.append((x, y))

        holes: list[DrilledHole] = []
        for index, (x, y) in enumerate(placed, start=1):
            if tilted and heel_relief is not None:
                # Drilled by hand square to the bevel (_tilted_neck_bolts),
                # from a mark the CNC drills into it.
                holes.append(
                    DrilledHole(
                        f"Neck bolt {index} centre mark",
                        x,
                        y,
                        self.body_neck_bolt_hole_diameter,
                        heel_relief.depth_at(Point2D(x, y)) + NECK_BOLT_MARK_DEPTH,
                    )
                )
                continue
            if plate_bolts is not None:
                holes.append(
                    DrilledHole(
                        f"Neck bolt {index} hole",
                        x,
                        y,
                        self.body_neck_bolt_hole_diameter,
                        bolt_depth,
                    )
                )
                continue
            relief = heel_relief.depth_at(Point2D(x, y)) if heel_relief else 0.0
            ferrule_depth = relief + self.body_neck_ferrule_depth
            wood = bolt_depth - ferrule_depth
            if wood < NECK_BOLT_MIN_WOOD:
                raise BodyGeometryError(
                    f"Under the {relief:.1f} mm heel relief neck bolt {index}'s "
                    f"ferrule leaves {wood:.1f} mm of wood over the neck pocket; "
                    f"keep at least {NECK_BOLT_MIN_WOOD:g} mm (a shallower "
                    "body_heel_relief_depth or body_neck_ferrule_depth)."
                )
            holes.append(
                DrilledHole(
                    f"Neck bolt {index} ferrule",
                    x,
                    y,
                    self.body_neck_ferrule_diameter,
                    ferrule_depth,
                )
            )
            holes.append(
                DrilledHole(
                    f"Neck bolt {index} hole",
                    x,
                    y,
                    self.body_neck_bolt_hole_diameter,
                    bolt_depth,
                )
            )
        return tuple(holes)

    def _neck_bolt_centres(
        self,
        heel_end: float,
        plate_bolts: tuple[tuple[float, float], ...] | None,
    ) -> list[tuple[float, float]]:
        """Return where the neck bolts are asked to go, before they are moved.

        A neck plate's holes (``plate_bolts``), else the body shape's own
        ``neck_bolts``, else the default rectangle (see
        ``_neck_bolt_holes``), its tail pair the end wall short of the
        heel's end beside them — of a round heel's, as far out as they may
        be moved.
        """
        if plate_bolts is not None:
            return list(plate_bolts)
        if self.built_body_shape.neck_bolts:
            return [(heel_end + x, y) for x, y in self.built_body_shape.neck_bolts]
        furthest_out = (
            self.heel_width / 2.0
            - self.body_neck_bolt_edge_wall
            - self.body_neck_bolt_hole_diameter / 2.0
        )
        offset = (
            self.body_neck_bolt_hole_diameter / 2.0
            + self.body_neck_bolt_end_wall
            + self.body_neck_bolt_spacing_x / 2.0
            + self.neck_outline().heel_end_inset(furthest_out)
            if self.body_neck_bolt_center_offset is None
            else self.body_neck_bolt_center_offset
        )
        centre_x = heel_end - offset
        return [
            (
                centre_x + sx * self.body_neck_bolt_spacing_x / 2.0,
                sy * self.body_neck_bolt_spacing_y / 2.0,
            )
            for sx, sy in ((-1.0, -1.0), (1.0, -1.0), (-1.0, 1.0), (1.0, 1.0))
        ]

    def _unplaced_neck_bolts(
        self,
        heel_end: float,
        pocket: TracedCavity,
        plate_bolts: tuple[tuple[float, float], ...] | None,
    ) -> tuple[DrilledHole, ...]:
        """Return the neck bolts where they are asked to go, unchecked.

        For the body editor when they do not fit (``_neck_bolt_holes``
        refuses them): each where it is placed, not moved out, with its
        ferrule (but on a plate) and hole, so it can be seen and dragged.
        None if their sizes cannot make a hole at all.
        """
        holes: list[DrilledHole] = []
        depth = max(self.body_thickness - pocket.depth, 1.0)
        try:
            for index, (x, y) in enumerate(
                self._neck_bolt_centres(heel_end, plate_bolts), start=1
            ):
                if plate_bolts is None:
                    holes.append(
                        DrilledHole(
                            f"Neck bolt {index} ferrule",
                            x,
                            y,
                            self.body_neck_ferrule_diameter,
                            self.body_neck_ferrule_depth,
                        )
                    )
                holes.append(
                    DrilledHole(
                        f"Neck bolt {index} hole",
                        x,
                        y,
                        self.body_neck_bolt_hole_diameter,
                        depth,
                    )
                )
        except BodyGeometryError:
            return ()
        return tuple(holes)

    @staticmethod
    def _bevel_lean(bevel: HeelRelief | None) -> tuple[float, float]:
        """Return how far a bolt square to a bevel leans per mm it rises.

        A ``"plane"`` heel relief (``body_heel_relief="bevel"``) is one: a
        neck plate on it tilts with it, its bolts going in square to it,
        leaning away from where it is deepest — toward the heel end round
        the heel (it slopes along the neck), toward the heel end and the
        bass side across the treble corner (Ibanez's Tilt Joint, the plate
        tilted toward the corner). ``(0, 0)`` for anything else.
        """
        if bevel is None or bevel.profile != "plane":
            return (0.0, 0.0)
        deep, face = bevel.plane
        # Its depth grows this much a mm along its axis.
        rate = bevel.depth / (deep - face)
        return (-rate * bevel.plane_axis[0], -rate * bevel.plane_axis[1])

    def _bolt_exit(
        self, x: float, y: float, bevel: HeelRelief, bolt_depth: float
    ) -> tuple[float, float]:
        """Return where a bolt square to ``bevel`` comes out in the pocket.

        It goes in at (``x``, ``y``) on the bevel and leans by
        ``_bevel_lean`` per mm it rises, to the pocket's floor
        ``bolt_depth`` above the back face.
        """
        rise = bolt_depth - bevel.depth_at(Point2D(x, y))
        lean_x, lean_y = self._bevel_lean(bevel)
        return x + lean_x * rise, y + lean_y * rise

    def _tilted_neck_bolts(
        self,
        bolts: tuple[DrilledHole, ...],
        bevel: HeelRelief | None,
        pocket: TracedCavity,
    ) -> tuple[tuple[SideHole, ...], tuple[str, ...]]:
        """Return a tilted neck plate's bolt holes and how to drill them.

        A plate on a bevel (``body_heel_relief="bevel"``) tilts with it, and
        its bolts go in square to it: each from its centre mark on the
        bevel, leaning as ``_bevel_lean`` says, through to the pocket's
        floor.
        A router cannot drill them, so they are modelled (``SideHole``,
        opening into the neck pocket) and drilled by hand; the notes say
        how. None on a flat back.
        """
        lean_x, lean_y = self._bevel_lean(bevel)
        if bevel is None or (lean_x, lean_y) == (0.0, 0.0):
            return (), ()
        bolt_depth = self.body_thickness - pocket.depth
        holes = []
        for mark in bolts:
            start = bevel.depth_at(mark.center)
            end_x, end_y = self._bolt_exit(
                mark.center_x, mark.center_y, bevel, bolt_depth
            )
            holes.append(
                SideHole(
                    mark.name.replace("centre mark", "hole"),
                    Point3D(mark.center_x, mark.center_y, start),
                    Point3D(end_x, end_y, bolt_depth),
                    self.body_neck_bolt_hole_diameter,
                    bevel.name,
                    opens_into=pocket.name,
                )
            )
        angle = math.degrees(math.atan(math.hypot(lean_x, lean_y)))
        toward = (
            "toward the heel end and the bass side"
            if lean_y * self.bass_sign > 1e-9
            else "toward the heel end"
        )
        where = (
            "toward the treble corner" if lean_y * self.bass_sign > 1e-9 else "along"
        )
        longest = max(hole.length for hole in holes)
        notes = (
            f"Neck bolts: the neck plate sits on the heel bevel, tilted "
            f"{angle:.1f} degrees {where} the neck. Once the bevel is cut "
            "(Body_back_edges), drill each bolt hole by hand from its centre "
            f"mark, {self.body_neck_bolt_hole_diameter:g} mm, square to the "
            f"bevel: {angle:.1f} degrees from square, leaning {toward} as it "
            f"goes in, through into the neck pocket (up to {longest:.0f} mm). "
            f"On the drill press, a {angle:.1f} degree wedge under the body, "
            "along the bevel's fall, sets the bevel level.",
        )
        return tuple(holes), notes

    @property
    def switch_shaft_hole_diameter(self) -> float:
        """Return the selector's hole: ``body_switch_shaft_hole_diameter``,
        else the chosen ``body_switch``'s own (``SWITCH_SHAFT_HOLE_DIAMETERS``).
        """
        if self.body_switch_shaft_hole_diameter is not None:
            return self.body_switch_shaft_hole_diameter
        return SWITCH_SHAFT_HOLE_DIAMETERS[self.body_switch]

    @property
    def face_drop(self) -> float:
        """Return how far the headstock face lies below the glue face.

        ``headstock_face_drop``, or when empty ``FLAT_HEADSTOCK_FACE_DROP``
        for a flat (0 degree) headstock and nothing for an angled one.
        """
        if self.headstock_face_drop is not None:
            return self.headstock_face_drop
        return FLAT_HEADSTOCK_FACE_DROP if self.headstock_angle == 0.0 else 0.0

    @property
    def neck_angle_degrees(self) -> float:
        """Return the neck's back-tilt: ``neck_angle``, or the bridge's own.

        Raises:
            NeckGeometryError: For an angle outside 0..``MAX_NECK_ANGLE``.
        """
        angle = self.neck_angle
        if self.neck_runs_through:
            # The neck blank is the body's own centre: nothing to tilt
            # (setting_conditions: neck_angle does not apply).
            return 0.0
        if angle is None:
            return (
                NECK_ANGLE_TUNE_O_MATIC
                if isinstance(self.body_bridge, TuneOMaticSpec)
                else 0.0
            )
        if not math.isfinite(angle) or not 0.0 <= angle <= MAX_NECK_ANGLE:
            raise NeckGeometryError(
                f"neck_angle must lie between 0 and {MAX_NECK_ANGLE:g} degrees."
            )
        return angle

    @property
    def neck_pocket_depth(self) -> float:
        """Return how deep the neck pocket is cut at the heel end:
        ``body_neck_pocket_depth``, else ``heel_thickness`` (always so for
        a neck-through, which has no pocket).

        Raises:
            BodyGeometryError: For a depth of 0 or less, or one deeper than
                the heel (the neck would sink below the top).
        """
        depth = self.body_neck_pocket_depth
        if depth is None or self.neck_runs_through:
            return self.heel_thickness
        if not math.isfinite(depth) or depth <= 0.0:
            raise BodyGeometryError(
                "body_neck_pocket_depth must be finite and positive."
            )
        if depth > self.heel_thickness + 1e-9:
            raise BodyGeometryError(
                f"The neck pocket cannot be deeper ({depth:g} mm, "
                "body_neck_pocket_depth) than the heel "
                f"({self.heel_thickness:g} mm, heel_thickness): the neck would "
                "sink below the top. Leave it empty for a pocket as deep as "
                "the heel."
            )
        return depth

    @property
    def neck_lift(self) -> float:
        """Return how far the neck stands proud of the top: the heel's
        wood the neck pocket leaves above it."""
        return self.heel_thickness - self.neck_pocket_depth

    def neck_pivot(self) -> tuple[float, float]:
        """Return where the tilted neck turns, in its own frame: the heel's
        underside at its end.

        ``(x, z)``: the heel end along the neck, ``heel_thickness`` below
        its glue face (z = 0). On the body it lies on the pocket floor's
        heel end (``neck_to_body``).
        """
        outline = self.neck_outline()
        return outline.last_fret_position + outline.heel_length, -self.heel_thickness

    def neck_to_body(self, x: float, z: float) -> tuple[float, float]:
        """Return a point of the neck (x along it, z up from its glue face)
        where it lies on the body: the neck tilted by ``neck_angle``, then
        raised ``neck_lift`` above the top."""
        angle = math.radians(self.neck_angle_degrees)
        pivot_x, pivot_z = self.neck_pivot()
        dx, dz = x - pivot_x, z - pivot_z
        return (
            pivot_x + dx * math.cos(angle) - dz * math.sin(angle),
            pivot_z + dx * math.sin(angle) + dz * math.cos(angle) + self.neck_lift,
        )

    def bridge_scale_line(self) -> float:
        """Return the X on the body where the saddles go.

        The scale line, moved for a tilted neck so the strings' scale (and
        the 12th fret halfway) is kept along their tilted line: the point
        a scale from the nut along the fret tops, carried with the neck.
        """
        scale = self.centre_scale
        if self.neck_angle_degrees == 0.0:
            return scale
        return self.neck_to_body(scale, self.fretboard_thickness + self.fret_height)[0]

    @property
    def centre_scale(self) -> float:
        """Return the scale on the centerline: the mean of a multiscale's two."""
        if self.bass_scale_length is None:
            return self.scale_length
        return (self.scale_length + self.bass_scale_length) / 2.0

    @property
    def board_to_heel_end(self) -> bool:
        """Return whether the fretboard ends at the heel's end
        (``fretboard_end``), cut back to it: always with a spoke wheel's
        recess in the board's end.

        Raises:
            FretboardGeometryError: For an unknown ``fretboard_end``.
        """
        if self.fretboard_end not in ("auto", "fret", "heel"):
            raise FretboardGeometryError(
                f"Unknown fretboard end {self.fretboard_end!r}: choose auto, "
                "fret or heel."
            )
        if self.truss_rod_wheel_in_end:
            return True
        if self.fretboard_end == "auto":
            return self.bass_scale_length is not None or self.fret_slant_angle != 0.0
        return self.fretboard_end == "heel"

    def board_end_extension(self) -> float:
        """Return how far past the last fret the board's surface runs.

        ``fretboard_end_extension``; or, running on to the heel's end
        (``board_to_heel_end``), past it on both sides however the last
        fret leans, ``BOARD_HEEL_OVERRUN`` more, the board then cut back
        to it (``NeckOutline.trimmed``).
        """
        if not self.board_to_heel_end:
            return self.fretboard_end_extension
        outline = self.neck_outline()
        lean = abs(self.fret_skew.at(outline.heel_end_position))
        return (
            outline.heel_length + lean * outline.heel_width / 2.0 + BOARD_HEEL_OVERRUN
        )

    @property
    def checked_frets_per_octave(self) -> int:
        """Return ``frets_per_octave``, checked.

        Raises:
            NeckGeometryError: Outside ``MIN_FRETS_PER_OCTAVE`` to
                ``MAX_FRETS_PER_OCTAVE``.
        """
        if not MIN_FRETS_PER_OCTAVE <= self.frets_per_octave <= MAX_FRETS_PER_OCTAVE:
            raise NeckGeometryError(
                f"frets_per_octave must lie between {MIN_FRETS_PER_OCTAVE} and "
                f"{MAX_FRETS_PER_OCTAVE} (12 for an ordinary neck)."
            )
        return self.frets_per_octave

    @property
    def fret_skew(self) -> FretSkew:
        """Return how the frets lean: slant and multiscale fan together."""
        bass_sign = self.bass_sign
        outer = (self.string_count - 1) / 2.0
        fan = (
            0.0
            if self.bass_scale_length is None
            else self.bass_scale_length - self.scale_length
        )
        return FretSkew(
            self.fret_slant,
            fan,
            1.0 - 2.0 ** (-self.perpendicular_fret / self.checked_frets_per_octave),
            self.centre_scale,
            outer * self.nut_string_spacing,
            outer * self.bridge_string_spacing,
            bass_sign,
        )

    @property
    def bridge_follows_fan(self) -> bool:
        """Return whether the bridge turns to a multiscale's bridge line.

        Always for a Tune-o-matic (its saddles cannot travel far enough),
        for a hardtail when ``body_bridge_follows_fan`` is set, else never.
        """
        return isinstance(self.body_bridge, TuneOMaticSpec) or (
            self.body_bridge_follows_fan and isinstance(self.body_bridge, HardtailSpec)
        )

    @property
    def pickups_follow_fan(self) -> bool:
        """Return whether a multiscale's pickups turn to the frets.

        ``body_pickups_follow_fan`` decides: ``"auto"`` turns them unless
        the bridge is a Tune-o-matic.
        """
        if self.body_pickups_follow_fan == "auto":
            return not isinstance(self.body_bridge, TuneOMaticSpec)
        return self.body_pickups_follow_fan == "yes"

    @property
    def truss_rod_spoke_wheel_fitted(self) -> bool:
        """Return whether the truss rod's adjuster has a spoke wheel.

        ``truss_rod_spoke_wheel``; ``"auto"`` fits one at the heel only,
        on a standard rod laid in from the top (a vintage rod's nut is
        plain).
        """
        if self.truss_rod_spoke_wheel == "auto":
            return (
                self.truss_rod_adjustment == "heel"
                and self.truss_rod_profile == "standard"
                and not self.truss_rod_from_back
            )
        return self.truss_rod_spoke_wheel != "no"

    @property
    def truss_rod_wheel_in_neck(self) -> bool:
        """Return whether the spoke wheel turns in a recess in the neck and
        the fretboard (``truss_rod_spoke_wheel`` "fretboard_end" or
        "between_frets")."""
        return self.truss_rod_spoke_wheel in ("fretboard_end", "between_frets")

    @property
    def truss_rod_wheel_in_end(self) -> bool:
        """Return whether that recess is in the neck's end (``"fretboard_end"``)."""
        return self.truss_rod_spoke_wheel == "fretboard_end"

    @property
    def truss_rod_from_back(self) -> bool:
        """Return whether the truss rod is laid in from the neck's back:
        ``truss_rod_install`` "back", or always on a one-piece neck, whose
        top is its playing surface (``fretboard_one_piece``)."""
        return self.truss_rod_install == "back" or self.fretboard_one_piece

    def _truss_rod_key_notch(self) -> bool:
        """Whether a headstock adjuster is reached through a key notch.

        Without a spoke wheel: only the open start of the key's hole is
        routed (a full trough for the adjuster's head would break through
        the headstock's root by the nut); behind a shelf nut it is covered.
        """
        return (
            self.truss_rod_adjustment == "headstock"
            and not self.truss_rod_spoke_wheel_fitted
        )

    def truss_rod(self, outline: NeckOutline) -> TrussRodChannel:
        """Return the truss-rod channel with its adjusting nut's pocket.

        A vintage rod laid in from the back (``truss_rod_from_back``)
        gives its plan alone, routed from the back (see
        ``vintage_truss_rod``).
        """
        if self.truss_rod_from_back:
            rod = self.vintage_truss_rod(outline)
            assert rod is not None
            bullet = rod.adjusted_at == "headstock"
            drilled = bullet and self.truss_rod_bullet_drilled
            # A bullet rod's trough, or its hole, reaches on over the
            # channel's start, where the rod goes into the bullet: the
            # channel's plan starts there, the trough ahead of it.
            seat = BULLET_SEAT if bullet else 0.0
            # A bullet rod's nut in its trough behind the nut, open to the
            # top for the key; or drilled in, the hole's start routed
            # behind it, room to put the bullet in and then the key.
            trough = 0.0
            if drilled:
                trough = BULLET_NUT_LENGTH + 1.0
            elif bullet:
                trough = BULLET_NUT_LENGTH + BULLET_KEY_ROOM
            back = TrussRodChannel(
                outline,
                rod.start + seat,
                rod.end - rod.start - seat,
                rod.width,
                rod.strip_depth(rod.start),
                adjustment_side="nut" if bullet else "heel",
                sleeve_length=BULLET_NUT_LENGTH if drilled else 0.0,
                sleeve_diameter=BULLET_HOLE_DIAMETER if drilled else 0.0,
                nut_diameter=BULLET_NUT_DIAMETER if bullet else 0.0,
                nut_length=BULLET_NUT_LENGTH if bullet else 0.0,
                access_length=trough,
                access_diameter=BULLET_HOLE_DIAMETER if drilled else 0.0,
                rod_axis_depth=rod.end_depth,
                routed_from="back",
            )
            self._check_trough_clear_of_tuners(back)
            return back
        heel = self.truss_rod_adjustment == "heel"
        wheel = self.truss_rod_spoke_wheel_fitted
        recess = self._wheel_recess(outline)
        if recess is not None and not heel:
            raise NeckGeometryError(
                "A spoke wheel in the neck is turned at the heel: set "
                "truss_rod_adjustment to heel, or truss_rod_spoke_wheel to auto, "
                "yes or no."
            )
        key_notch = self._truss_rod_key_notch()
        shelf = self.nut_seat_length() + self.nut_shelf_reach()
        access = self.truss_rod_access_length
        if access is None:
            access = self.truss_rod_nut_length + 2.0
            if not heel and wheel:
                # The wheel in an open trough behind the nut, room to
                # turn it.
                access = self.truss_rod_nut_length + 4.0
            elif key_notch:
                # Only the open start of the key's hole.
                access = self.truss_rod_nut_length + 2.0
        if heel and not wheel:
            # The adjuster nut at the heel's end face: no notch past it.
            access = 0.0
        fit = self.truss_rod_fit(outline)
        start = self._truss_rod_start(heel, shelf)
        length = fit.route_length
        if heel and self.truss_rod_length is None:
            # The adjuster stays at the heel: a shorter rod starts later.
            start += fit.longest - fit.outside - length
        low = self.truss_rod_profile == "low_profile"
        channel = TrussRodChannel(
            outline,
            start,
            length,
            self.truss_rod_low_profile_width if low else self.truss_rod_width,
            self.truss_rod_low_profile_depth if low else self.truss_rod_depth,
            adjustment_side="heel" if heel else "nut",
            step_length=0.0 if low else self.truss_rod_step_length,
            step_width=self.truss_rod_step_width,
            step_depth=self.truss_rod_step_depth,
            pocket_length=0.0 if low else self.truss_rod_pocket_length,
            pocket_width=self.truss_rod_pocket_width,
            pocket_depth=self.truss_rod_pocket_depth,
            sleeve_length=self.truss_rod_sleeve_length if heel and wheel else 0.0,
            sleeve_diameter=(
                self.truss_rod_sleeve_diameter
                if self.truss_rod_sleeve_bore and wheel
                else 0.0
            ),
            sleeve_routed=self.truss_rod_sleeve_routed,
            nut_diameter=self.truss_rod_nut_diameter,
            nut_length=self.truss_rod_nut_length,
            access_length=access if heel or self.truss_rod_trough else 0.0,
            access_diameter=self.truss_rod_key_hole_diameter if key_notch else 0.0,
            shelf_length=shelf,
            # A low-profile rod's adjuster is centred in its channel.
            rod_axis_depth=(
                self.truss_rod_low_profile_depth / 2.0
                if low
                else self.truss_rod_axis_depth
            ),
            wheel_recess=recess,
        )
        if (
            recess is not None
            and not self.neck_runs_through
            and channel.adjuster_depth + TRUSS_ROD_MIN_FLOOR
            > self.heel_thickness + 1e-9
        ):
            raise NeckGeometryError(
                f"The spoke wheel's recess is {channel.adjuster_depth:g} mm deep, "
                f"which would break through the {self.heel_thickness:g} mm heel "
                "(heel_thickness): make the heel thicker, or let the wheel turn "
                "past it in the body (truss_rod_spoke_wheel yes)."
            )
        if not heel and wheel and channel.adjuster_boundary:
            # The wheel's trough by the nut: an angled headstock's root is
            # only its thickness deep there, a flat one's set down too.
            wood = self.headstock_thickness + (
                self.face_drop if self.headstock_angle == 0.0 else 0.0
            )
            if channel.adjuster_depth + TRUSS_ROD_MIN_FLOOR > wood + 1e-9:
                raise NeckGeometryError(
                    f"A spoke wheel at the headstock needs a trough "
                    f"{channel.adjuster_depth:g} mm deep, which would break "
                    f"through the {wood:g} mm headstock root by the nut; use a "
                    "flat headstock, a thicker headstock_thickness, or no "
                    "spoke wheel (a key's notch)."
                )
        if not heel:
            self._check_trough_clear_of_tuners(channel)
        return channel

    def _check_trough_clear_of_tuners(self, channel: TrussRodChannel) -> None:
        """Refuse a headstock adjuster's trough within 3 mm of a tuner hole.

        Raises:
            NeckGeometryError: Where it comes nearer.
        """
        trough = channel.adjuster_boundary
        if not trough:
            return
        trough_end = min(p.x for p in trough)
        front = max(p.x for p in trough)
        half = max(p.y for p in trough)
        _, tuners = self.headstock_design()
        for hole in tuners.holes:
            if _rectangle_gap(trough_end, front, half, hole) < 3.0:
                raise NeckGeometryError(
                    f"The truss-rod trough reaches {-trough_end:.0f} mm into the "
                    f"headstock, too close to tuner {hole.side} {hole.index}; "
                    + (
                        "move the tuners."
                        if channel.routed_from == "back"
                        else "shorten truss_rod_access_length or move the tuners"
                        + (
                            " (or leave the spoke wheel out: a key's notch is "
                            "narrower)."
                            if self.truss_rod_spoke_wheel_fitted
                            else "."
                        )
                    )
                )

    def vintage_truss_rod(self, outline: NeckOutline) -> VintageTrussRod | None:
        """Return the vintage truss rod laid in from the neck's back, or
        ``None`` for one routed from the top (``truss_rod_from_back``).

        From the nut seat's end, where the top starts down onto the
        headstock's face, to the heel end, ``truss_rod_width`` wide:
        anchored there under a teardrop plug and adjusted at the heel, or
        with ``truss_rod_adjustment`` "headstock" a 1970s bullet rod: its
        channel on the neck's straight back alone, closed short of the
        headstock's root and the heel's rounding, the rod anchored in its
        heel end and its threaded end in a ``BULLET_BORE_DIAMETER`` bore
        on to the bullet nut ahead of the rod's start (``truss_rod``'s
        trough). With ``truss_rod_bullet_drilled`` the bullet's hole lies
        under the nut seat, the rod's start the bullet's length on and its
        axis set down to keep ``BULLET_HOLE_WALL`` over the hole.

        Raises:
            NeckGeometryError: For an unknown ``truss_rod_install``, or a
                vintage rod with a spoke wheel, a low-profile rod, an angled
                headstock, no headstock or a neck run through the body.
        """
        if self.truss_rod_install not in ("top", "back"):
            raise NeckGeometryError('truss_rod_install must be "top" or "back".')
        if not self.truss_rod_from_back:
            return None
        problem = next(
            (
                text
                for wrong, text in (
                    (
                        self.truss_rod_spoke_wheel not in ("auto", "no"),
                        "has a plain nut: set truss_rod_spoke_wheel to auto or no",
                    ),
                    (
                        self.truss_rod_profile != "standard",
                        "is its own: set truss_rod_profile to standard",
                    ),
                    (
                        self.headless,
                        "is anchored in the headstock: a headless neck has none",
                    ),
                    (
                        self.headstock_angle != 0.0,
                        "is a Fender's, behind a flat headstock: set "
                        "headstock_angle to 0",
                    ),
                    (
                        self.neck_runs_through,
                        "is laid in from the neck's back: a neck run through "
                        "the body has its back in the body",
                    ),
                )
                if wrong
            ),
            None,
        )
        if problem is not None:
            rod = (
                "A one-piece neck's truss rod (laid in from the back)"
                if self.fretboard_one_piece
                else "A vintage truss rod (truss_rod_install back)"
            )
            raise NeckGeometryError(f"{rod} {problem}.")
        start = -self.nut_seat_length()
        end = outline.last_fret_position + outline.heel_length
        channel_start = start
        end_depth = VINTAGE_ROD_END_DEPTH
        bullet = self.truss_rod_adjustment == "headstock"
        if bullet:
            # The channel along the neck's straight back, as the built back
            # has it (a vintage rod's neck is bolted on or set).
            channel_start, end = straight_span(
                self.headstock_volute_length,
                max(self.headstock_volute_depth, self.headstock_root_swell),
                self.root_drawn(outline, self.headstock_plan()),
                outline.last_fret_position - self.heel_flat_start_offset,
                self.heel_root_length,
                self.heel_root_center_extension,
                self.heel_drawn(
                    outline, self.heel_flat_start_offset, self.heel_thickness
                ),
            )
            if self.truss_rod_bullet_drilled:
                # The bullet's hole from the nut seat's end on under it, the
                # rod going into the bullet as into its trough, set down to
                # keep the wall over the hole.
                start += BULLET_NUT_LENGTH - BULLET_SEAT
                end_depth = BULLET_HOLE_DIAMETER / 2.0 + BULLET_HOLE_WALL
                channel_start = max(channel_start, start)
        return VintageTrussRod(
            start,
            end,
            self.truss_rod_width,
            VINTAGE_ROD_DIAMETER,
            end_depth,
            VINTAGE_ROD_BOW,
            VINTAGE_PLUG_WIDTH,
            VINTAGE_PLUG_LENGTH,
            "headstock" if bullet else "heel",
            channel_start - start,
            BULLET_BORE_DIAMETER if bullet else 0.0,
        )

    def _checked_vintage_rod(
        self,
        outline: NeckOutline,
        neck_surface: NeckBackSurface,
        headstock: HeadstockSolid,
    ) -> VintageTrussRod | None:
        """Return ``vintage_truss_rod``, checked against the neck: at least
        ``VINTAGE_ROD_WALL`` of wood over its headstock end (a bullet rod's
        bore), under a top starting down onto the headstock's face, and
        ``VINTAGE_STRIP_MIN`` of walnut over it everywhere once the back is
        carved.

        Raises:
            NeckGeometryError: Where the top or the back comes nearer.
        """
        rod = self.vintage_truss_rod(outline)
        if rod is None:
            return None
        half = rod.width / 2.0
        reach = max(rod.rod_diameter, rod.bore_diameter) / 2.0
        if any(
            rod.axis_depth(rod.start) - reach + headstock.top_z(rod.start, y)
            < VINTAGE_ROD_WALL - 1e-9
            for y in (-half, 0.0, half)
        ):
            raise NeckGeometryError(
                "A vintage truss rod's headstock end would come within "
                f"{VINTAGE_ROD_WALL:g} mm of the neck's top."
            )
        rows = neck_surface.mesh.rows
        steps = max(2, math.ceil((rod.end - rod.start) / 5.0))
        for step in range(steps + 1):
            x = rod.start + (rod.end - rod.start) * step / steps
            walnut = -_back_z(rows, x, half) - rod.strip_depth(x)
            if walnut < VINTAGE_STRIP_MIN - 1e-9:
                raise NeckGeometryError(
                    f"A vintage truss rod leaves {walnut:.1f} mm of walnut over "
                    f"it {x:.0f} mm from the nut, under {VINTAGE_STRIP_MIN:g} mm: "
                    "make the neck thicker there (first_fret_thickness, "
                    "twelfth_fret_thickness)."
                )
        return rod

    def _truss_rod_start(self, heel: bool, shelf: float) -> float:
        """Return where the truss rod's route starts, from the nut.

        At the heel ``truss_rod_start``; at the headstock the back of the
        nut's seat, the adjusting end's pocket under it.
        """
        return self.truss_rod_start if heel else -shelf

    def first_fret_thickness_needed(self) -> float:
        """Return the neck's thickness at the first fret, board included.

        ``first_fret_thickness``, made thick enough for the truss rod's
        channel to keep ``TRUSS_ROD_MIN_FLOOR`` of wood under it; so too a
        standard rod's pocket and step where it is adjusted at the
        headstock, which lie in the neck by the nut. (One laid in from the
        back and adjusted at the heel has only its own check,
        ``vintage_truss_rod``.)
        """
        headstock = self.truss_rod_adjustment == "headstock"
        if self.truss_rod_from_back and not headstock:
            return self.first_fret_thickness
        if self.truss_rod_profile == "low_profile":
            parts = [
                (self.truss_rod_low_profile_width, self.truss_rod_low_profile_depth)
            ]
        else:
            parts = [(self.truss_rod_width, self.truss_rod_depth)]
            if headstock and self.truss_rod_pocket_length > 0.0:
                parts.append((self.truss_rod_pocket_width, self.truss_rod_pocket_depth))
            if headstock and self.truss_rod_step_length > 0.0:
                parts.append((self.truss_rod_step_width, self.truss_rod_step_depth))
        # The neck's back curves up toward its sides, the sooner the more of
        # a V it is, so each part needs its floor at its edges, where the
        # neck is thinnest under it; the narrow neck by the nut is the worst.
        # (A lesser exponent or a width of 0 is refused as the neck is built.)
        exponent = max(MIN_PROFILE_EXPONENT, self.neck_profile_exponent)
        needed = 0.0
        for width, depth in parts:
            edge = max(0.0, min(width / self.nut_width, 0.99))
            share = (1.0 - edge**exponent) ** (1.0 / exponent)
            needed = max(needed, (depth + TRUSS_ROD_MIN_FLOOR) / share)
        return max(
            self.first_fret_thickness,
            math.ceil((self.fretboard_thickness + needed) * 10.0) / 10.0,
        )

    def truss_rod_fit(self, outline: NeckOutline) -> TrussRodFit:
        """Return the longest rod the neck takes and the one it is routed for.

        Raises:
            NeckGeometryError: When ``truss_rod_rod_length`` is longer than
                the neck takes, or no stock length fits.
        """
        vintage = self.vintage_truss_rod(outline)
        if vintage is not None:
            # Made to its length: to the heel's end face, its nut there, or
            # a bullet rod's from its bore on to the channel's closed end.
            length = vintage.end - vintage.start
            return TrussRodFit(length, None, length, length, 0.0)
        heel = self.truss_rod_adjustment == "heel"
        wheel = self.truss_rod_spoke_wheel_fitted
        shelf = self.nut_seat_length() + self.nut_shelf_reach()
        heel_end = outline.last_fret_position + outline.heel_length
        start = self._truss_rod_start(heel, shelf)
        if heel and not wheel:
            # The adjuster nut ends at the heel's end face: the whole rod
            # lies in the route.
            end, outside = heel_end, 0.0
        elif not wheel:
            # The key reaches the adjuster through its notch behind the
            # nut, which has no room for a head: the whole rod lies in the
            # route.
            end, outside = heel_end - 12.0, 0.0
        else:
            end = heel_end - (self.truss_rod_sleeve_length if heel else 12.0)
            recess = self._wheel_recess(outline)
            if recess is not None:
                # The wheel in its recess, clear of the recess's front.
                ahead, _ = wheel_room(recess[1] - recess[0], self.truss_rod_nut_length)
                end += recess[0] + ahead - heel_end
            outside = self.truss_rod_nut_length + (
                self.truss_rod_sleeve_length if heel else 0.0
            )
        longest = end - start + outside
        fitting = [
            length
            for length in self.truss_rod_stock_lengths
            if length <= longest + 1e-6
        ]
        recommended = max(fitting) if fitting else None
        if self.truss_rod_length is not None:
            return TrussRodFit(
                longest, recommended, None, self.truss_rod_length, outside
            )
        rod = self.truss_rod_rod_length
        if rod is None:
            if recommended is None:
                raise NeckGeometryError(
                    f"No stock truss rod fits this neck: it takes at most "
                    f"{longest:.0f} mm; set truss_rod_rod_length."
                )
            rod = recommended
        elif rod > longest + 1e-6:
            advice = (
                f"; the longest stock rod that fits is {recommended:g} mm"
                if recommended is not None
                else ""
            )
            raise NeckGeometryError(
                f"A {rod:g} mm truss rod is {rod - longest:.1f} mm too long for "
                f"this neck, which takes at most {longest:.1f} mm{advice}."
            )
        return TrussRodFit(longest, recommended, rod, rod - outside, outside)

    def truss_rod_cover_size(self, channel: TrussRodChannel) -> tuple[float, float]:
        """Return the truss-rod cover's length and width, in mm.

        As given (``truss_rod_cover_length`` / ``_width``), else the
        style's own; a ``rectangle`` reaches 8.5 mm past the trough's far
        end (its far screw in 3 mm of wood beyond it) and 6 mm past its
        sides.
        """
        if self.truss_rod_cover_style == "rectangle":
            trough = channel.adjuster_boundary
            length = max(p.x for p in trough) - min(p.x for p in trough) + 8.0
            width = 2.0 * (max(p.y for p in trough) + 6.0)
        else:
            length, width = TRUSS_ROD_COVER_SIZES[self.truss_rod_cover_style]
        return (
            self.truss_rod_cover_length or length,
            self.truss_rod_cover_width or width,
        )

    def truss_rod_cover_outline(
        self, channel: TrussRodChannel
    ) -> tuple[tuple[Point2D, ...], tuple[Point2D, ...]] | None:
        """Return the truss-rod cover's outline and screw centres, unchecked.

        In the model frame (the headstock toward -X), or ``None`` where
        there is no cover: a heel adjuster, ``truss_rod_cover`` off, no
        trough, a spoke wheel's trough or a slotted (Fender style) nut's
        key notch, which are left open.
        """
        nut = self.locking_nut_placed()
        if (
            not self.truss_rod_cover
            or (nut is not None and not nut.is_locking)
            or self.truss_rod_spoke_wheel_fitted
            or channel.adjustment_side != "nut"
            or not channel.adjuster_boundary
        ):
            return None
        length, width = self.truss_rod_cover_size(channel)
        shape = truss_rod_cover_shape(
            self.truss_rod_cover_style,
            length,
            width,
            self.truss_rod_cover_points,
            self.truss_rod_cover_screws,
        )
        back = max(p.x for p in channel.adjuster_boundary) - 0.5
        # Across: toward the treble side of a right-handed neck, mirrored
        # for a left-handed one.
        side = -self.bass_sign

        def placed(u: float, v: float) -> Point2D:
            return Point2D(back - u, side * v)

        corners = [placed(u, v) for u, v in shape.corners]
        rounded = rounded_polygon_points(
            corners, list(shape.radii), samples_per_corner=8
        )
        # Two roundings meeting halfway along a side give it one point twice.
        outline = tuple(
            point
            for index, point in enumerate(rounded)
            if math.hypot(
                point.x - rounded[index - 1].x, point.y - rounded[index - 1].y
            )
            > 1e-9
        )
        return outline, tuple(placed(u, v) for u, v in shape.screws)

    def truss_rod_cover_problem(
        self,
        channel: TrussRodChannel,
        plan: HeadstockPlan,
        tuners: TunerLayout,
    ) -> str | None:
        """Return why the truss-rod cover does not fit, or ``None``.

        It must cover the trough with 1 mm to spare (but at the nut end,
        which runs on under the nut shelf), keep each screw in 1 mm of
        wood clear of the trough and of its own edge, and keep 1 mm from
        the headstock's edges and the tuner holes.
        """
        if self.truss_rod_cover_style == "custom":
            problem = check_custom_cover(
                self.truss_rod_cover_points, self.truss_rod_cover_screws
            )
            if problem:
                return problem
        for name, value in (
            ("truss_rod_cover_length", self.truss_rod_cover_length),
            ("truss_rod_cover_width", self.truss_rod_cover_width),
        ):
            if value is not None and not (math.isfinite(value) and value > 0.0):
                return f"{name} must be positive"
        placed = self.truss_rod_cover_outline(channel)
        if placed is None:
            return None
        outline, screws = placed
        if _sides_cross(outline):
            return "the truss-rod cover's sides cross"
        margin = 1.0
        back = max(p.x for p in outline)
        trough = channel.adjuster_boundary
        covered = [p for p in trough if p.x <= back]
        if not all(
            point_in_polygon(p, outline) and distance_to_boundary(p, outline) >= margin
            for p in covered
        ):
            return (
                "the truss-rod cover does not cover the trough with 1 mm to spare: "
                "make it longer or wider (truss_rod_cover_length / _width)"
            )
        screw_radius = SCREW_CLEARANCE / 2.0
        for index, screw in enumerate(screws, start=1):
            if not point_in_polygon(screw, outline) or (
                distance_to_boundary(screw, outline) < screw_radius + margin
            ):
                return f"the truss-rod cover's screw {index} is too near its edge"
            if point_in_polygon(screw, trough) or (
                distance_to_boundary(screw, trough) < screw_radius + margin
            ):
                return f"the truss-rod cover's screw {index} is in the trough"
        if min(distance_to_headstock_edge(plan, p) for p in outline) < margin:
            return "the truss-rod cover runs over the headstock's edge"
        for hole in tuners.holes:
            radius = hole.diameter / 2.0 + margin
            if point_in_polygon(hole.center, outline) or (
                distance_to_boundary(hole.center, outline) < radius
            ):
                return (
                    f"the truss-rod cover runs into tuner {hole.side} {hole.index}'s "
                    "hole"
                )
        return None

    def truss_rod_cover_plate(self, channel: TrussRodChannel) -> CoverPlate | None:
        """Return the cover over a headstock trough, or ``None``.

        Of ``truss_rod_cover_style``, its nut end 0.5 mm short of the nut
        shelf, screwed to the headstock face (no recess). A spoke wheel's
        trough, or a slotted (Fender style) nut's key notch, is left open.

        Raises:
            NeckGeometryError: If it does not fit (see
                ``truss_rod_cover_problem``).
        """
        placed = self.truss_rod_cover_outline(channel)
        if placed is None:
            return None
        plan, tuners = self.headstock_design()
        problem = self.truss_rod_cover_problem(channel, plan, tuners)
        if problem:
            raise NeckGeometryError(problem[0].upper() + problem[1:] + ".")
        outline, screws = placed
        return CoverPlate(
            "Truss rod cover",
            "top",
            outline,
            self.body_cover_recess_depth,
            holes=tuple(
                DrilledHole(
                    f"Screw {index}",
                    screw.x,
                    screw.y,
                    SCREW_CLEARANCE,
                    self.body_cover_recess_depth,
                )
                for index, screw in enumerate(screws, start=1)
            ),
            recessed=False,
        )

    @property
    def locking_nut_kind(self) -> str:
        """Return the locking nut fitted, ``"auto"`` resolved: "none" for a
        plain nut, else its kind ("r2" with a Floyd Rose or Lo-Pro Edge
        bridge)."""
        if self.locking_nut != "auto":
            return self.locking_nut
        if isinstance(self.body_bridge, FloydRoseSpec | LoProEdgeSpec):
            return FLOYD_ROSE_NUTS.get(self.string_count, "r2")
        return "none"

    def locking_nut_placed(self) -> LockingNut | None:
        """Return the nut placed on the fretboard, or ``None`` for a plain nut.

        A locking nut, or with ``nut_style`` "slot" a slotted Fender style
        nut (``LockingNut.slotted``), "zero_fret" one set back behind a zero
        fret; ``None`` for a nut on the neck's shelf.

        Raises:
            NeckGeometryError: When the nut does not fit the neck (see
                ``LockingNut``).
        """
        kind = self.locking_nut_kind
        if kind == "none":
            if self.nut_style not in ("shelf", "slot", "zero_fret"):
                raise NeckGeometryError(
                    'nut_style must be "shelf", "slot" or "zero_fret".'
                )
            if self.nut_style in ("slot", "zero_fret"):
                if not math.isfinite(self.nut_slot_depth) or self.nut_slot_depth <= 0:
                    raise NeckGeometryError(
                        "nut_slot_depth must be finite and positive."
                    )
                return LockingNut.slotted(
                    thickness=self.nut_thickness,
                    slot_depth=self.nut_slot_depth,
                    lean=self.fret_skew.at(0.0),
                    neck_width=self.nut_width,
                    fretboard_thickness=self.fretboard_thickness,
                    lip=self.nut_slot_lip,
                    taper=self.nut_slot_taper,
                    set_back=self._zero_fret_set_back(),
                )
            return None
        if not math.isfinite(self.fret_height) or self.fret_height < 0.0:
            raise NeckGeometryError("fret_height must be finite and non-negative.")
        # With nut_style "zero_fret" the locking nut goes behind the zero
        # fret, zero_fret_gap of wood between them.
        return LockingNut.placed(
            LOCKING_NUT_SPECS[kind],
            lean=self.fret_skew.at(0.0),
            neck_width=self.nut_width,
            fretboard_thickness=self.fretboard_thickness,
            fret_height=self.fret_height,
            screw_diameter=self.locking_nut_screw_diameter,
            screw_depth=self.locking_nut_screw_depth,
            set_back=self._zero_fret_set_back(),
        )

    def _zero_fret_set_back(self) -> float:
        """Return how far behind the nut line, along X, a zero fret puts the nut.

        Half the fret's slot and ``zero_fret_gap`` of wood, both square to
        the nut line (slanted or fanned, that is further along X); 0
        without a zero fret.

        Raises:
            NeckGeometryError: For less wood than ``MIN_ZERO_FRET_WOOD``
                (before a locking nut ``MIN_ZERO_FRET_WOOD_LOCKING``).
        """
        if self.nut_style != "zero_fret":
            return 0.0
        plain = self.locking_nut_kind == "none"
        least = MIN_ZERO_FRET_WOOD if plain else MIN_ZERO_FRET_WOOD_LOCKING
        gap = least if self.zero_fret_gap is None else self.zero_fret_gap
        if not math.isfinite(gap) or gap < least:
            raise NeckGeometryError(
                f"zero_fret_gap must be at least {least:g} mm with a "
                f"{'plain' if plain else 'locking'} nut: the wood behind the "
                "zero fret's slot that the fret is pressed in against."
            )
        square = self.fret_slot_width / 2.0 + gap
        return round(square * math.hypot(1.0, self.fret_skew.at(0.0)), 2)

    def nut_slot_jig(self) -> NutSlotJig | None:
        """Return the nut-slot filing jig, or ``None`` without ``nut_jig``.

        Laid out along the nut's face, which leans with a slanted or fanned
        nut: each string at its place on the nut, the legs outside the
        board's edges across the jig's thickness (where a shelf nut's board
        ends in rounded corners, round them).

        Raises:
            NeckGeometryError: With a locking nut or a zero fret, or when the
                jig cannot be made (see ``nut_slot_jig``).
        """
        if not self.nut_jig:
            return None
        if self.locking_nut_kind != "none":
            raise NeckGeometryError(
                "A locking nut has no string slots to file: turn nut_jig off."
            )
        if self.nut_style == "zero_fret":
            raise NeckGeometryError(
                "The nut-slot jig stands against the nut's face, where the zero "
                "fret is: turn nut_jig off with a zero fret."
            )
        gauges = (
            resolved_gauges(self.nut_jig_gauges, self.string_count)
            if self.nut_jig_gauges
            else default_gauges(self.string_count, self.centre_scale)
        )
        # In a bass-positive frame u, the nut's face is x = lean * u; a point
        # s along it and t toward the bridge lies at u = (s - t * lean) / k.
        lean = self.fret_skew.at(0.0) * self.bass_sign
        k = math.hypot(1.0, lean)
        final = self.centre_scale * (
            1.0 - math.pow(2.0, -self.fret_count / self.checked_frets_per_octave)
        )
        taper = (self.final_fret_width - self.nut_width) / 2.0 / final
        corner = self.fretboard_nut_corner_radius if self.nut_style == "shelf" else 0.0

        def half_width(t: float) -> float:
            inset = corner - math.sqrt(t * (2.0 * corner - t)) if t < corner else 0.0
            return self.nut_width / 2.0 + taper * t - inset

        thickness = self.nut_jig_thickness
        bass = max(k * half_width(t) + t * lean for t in (0.0, thickness))
        treble = min(-k * half_width(t) + t * lean for t in (0.0, thickness))
        middle = (self.string_count + 1) / 2.0
        return nut_slot_jig(
            radius=self.fretboard_radius,
            edges=(treble, bass),
            strings=[
                (middle - string) * self.nut_string_spacing * k
                for string in range(1, self.string_count + 1)
            ],
            gauges=gauges,
            play=self.nut_jig_slot_play,
            thickness=thickness,
            height=self.nut_jig_height,
            floor=self.fret_height,
            lean=lean,
            bass_sign=self.bass_sign,
            crown=self.fretboard_thickness,
        )

    def nut_seat_length(self) -> float:
        """Return the flat seat behind the nut line: longer for a locking nut."""
        nut = self.locking_nut_placed()
        return self.nut_shelf_length if nut is None else nut.seat_length

    def nut_shelf_reach(self) -> float:
        """Return how far a leaning nut end reaches back into the nut shelf.

        The neck's shelf is lengthened by this much, so the nut keeps its
        full ``nut_shelf_length`` where the nut end leans furthest back.
        """
        return abs(self.fret_skew.at(0.0)) * self.nut_width / 2.0

    @property
    def fret_slant(self) -> float:
        """Return the shear of slanted frets: X gained per mm of Y.

        Positive ``fret_slant_angle`` moves each fret's treble end, on the
        side away from ``headstock_bass_side``, toward the bridge.
        """
        bass_sign = self.bass_sign
        return -bass_sign * math.tan(math.radians(self.fret_slant_angle))

    def body_widening_amount(self) -> float:
        """Return how much the body is opened along its centreline, in mm."""
        if self.body_widening is not None:
            return self.body_widening
        return max(0, self.string_count - 6) * BODY_WIDENING_PER_STRING

    def pickup_types(self) -> tuple[PickupType, PickupType, PickupType]:
        """Return the (neck, middle, bridge) pickup types in use.

        A named ``body_pickups`` layout decides; ``"custom"`` takes each
        position's own ``body_*_pickup`` parameter.

        Raises:
            BodyGeometryError: For an unknown layout name.
        """
        if self.body_pickups == "custom":
            return (
                self.body_neck_pickup,
                self.body_middle_pickup,
                self.body_bridge_pickup,
            )
        if self.body_pickups not in PICKUP_CONFIGURATIONS:
            raise BodyGeometryError(
                f"Unknown pickup layout {self.body_pickups!r}; choose one of "
                f"{', '.join(PICKUP_CONFIGURATIONS)} or custom."
            )
        return PICKUP_CONFIGURATIONS[self.body_pickups]

    def neck_outline(self) -> NeckOutline:
        """Return the neck's plan outline (cheap: no surfaces are built).

        A neck run through the body has no heel end to round: its end is
        square and sharp whatever ``neck_heel_end`` and
        ``heel_corner_radius`` say (setting_conditions).

        Raises:
            NeckGeometryError: For an unknown ``neck_heel_end``, or corners
                rounder than the heel is wide.
        """
        if self.neck_heel_end not in ("square", "round"):
            raise NeckGeometryError('neck_heel_end must be "square" or "round".')
        round_end = self.neck_heel_end == "round" and not self.neck_runs_through
        corner = FENDER_HEEL_CORNER_RADIUS if round_end else self.heel_corner_radius
        return NeckOutline(
            self.centre_scale,
            self.fret_count,
            self.nut_width,
            self.final_fret_width,
            self.heel_width,
            self.neck_end_length,
            FENDER_HEEL_END_RADIUS if round_end else 0.0,
            0.0 if self.neck_runs_through else corner,
            self.frets_per_octave,
            fretboard_to_heel_end=self.board_to_heel_end,
            # A heel wider than the taper: the neck and its board flare
            # out to it along the heel's mounting block.
            heel_flare_length=(
                RUNS_THROUGH_HEEL_FLARE
                if self.neck_runs_through
                else self.heel_mounting_length
            ),
        )

    def _body_layout(
        self, outline: NeckOutline, *, check_steps: bool = True, wired: bool = True
    ) -> BodyLayout:
        # Checked first: the neck-bolt and string-through holes take their
        # depths from the thickness, and would otherwise be blamed for it.
        if not math.isfinite(self.body_thickness):
            raise BodyGeometryError("Body thickness must be finite.")
        if self.body_thickness <= 0.0:
            raise BodyGeometryError("Body thickness must be greater than zero.")
        self._check_cap()
        heel_end = outline.heel_end_position
        # Body features ride with the heel end, bridge features with the
        # scale length (see the body_* parameter comments).
        widening = self.body_widening_amount()
        shape = widened_shape(self.built_body_shape, widening)
        body_outline = TracedOutline(shape.outline_points(heel_end, widening))
        neck_pocket = TracedCavity(
            "Neck pocket",
            self._neck_pocket_outline(outline, heel_end, body_outline.points),
            self.neck_pocket_depth,
            floor_slope=math.tan(math.radians(self.neck_angle_degrees)),
        )
        # The neck plate first, which a corner heel relief runs past, then
        # the heel relief: the neck bolts are drilled from it. But a bevel
        # round the heel, or one a plate sits on, comes first, and the plate
        # is placed on it. A corner line that cannot be laid out is refused
        # by the build; the editor draws the U meanwhile.
        if self.fitted_heel_relief == "bevel" and (
            self.body_heel_relief_line != "corner"
            or self.fitted_neck_plate != "ferrules"
        ):
            heel_relief, relief_problem = self._heel_relief(
                shape, body_outline.points, heel_end, neck_pocket, check=check_steps
            )
            neck_plate = self._neck_plate(heel_end, heel_relief, neck_pocket)
        else:
            neck_plate = self._neck_plate(heel_end)
            heel_relief, relief_problem = self._heel_relief(
                shape,
                body_outline.points,
                heel_end,
                neck_pocket,
                neck_plate[0] if neck_plate is not None else (),
                check=check_steps,
            )
        # Only a bolt-on neck has bolts: a set neck is glued, and a
        # neck-through body has no pocket (its outline stays as where the
        # neck passes, for the keep-outs).
        problems = [relief_problem] if relief_problem else []
        neck_bolts: tuple[DrilledHole, ...] = ()
        if self.neck_joint == "bolt_on":
            plate_bolts = neck_plate[1] if neck_plate is not None else None
            try:
                neck_bolts = self._neck_bolt_holes(
                    outline, heel_end, neck_pocket, heel_relief, plate_bolts
                )
            except BodyGeometryError as error:
                if check_steps:
                    raise
                # The body editor draws them where they are asked to go, to
                # be dragged where they fit, and says why they do not.
                neck_bolts = self._unplaced_neck_bolts(
                    heel_end, neck_pocket, plate_bolts
                )
                problems.append(str(error))
        if heel_relief is not None:
            heel_relief = replace(
                heel_relief, carries=tuple(hole.name for hole in neck_bolts)
            )
        tilted_bolts, joint_notes = (
            self._tilted_neck_bolts(neck_bolts, heel_relief, neck_pocket)
            if neck_plate is not None
            else ((), ())
        )
        truss_rod = self.truss_rod(outline)
        # Down to the adjuster's underside, raised with a neck standing
        # proud of the top; none where that is above the top.
        access_depth = truss_rod.adjuster_depth - self.neck_lift
        truss_rod_access = (
            TracedCavity(
                "Truss rod access",
                # From 3 mm inside the pocket, so no wall is left between.
                tuple(
                    Point2D(heel_end - 3.0, p.y) if math.isclose(p.x, heel_end) else p
                    for p in truss_rod.access_boundary
                ),
                access_depth,
            )
            if truss_rod.access_boundary
            and access_depth > 0.0
            # A pocket run on into the pickup's route needs no notch.
            and not self.pickup_stops_neck
            else None
        )

        bass_sign = self.bass_sign

        scale = self.centre_scale
        # A multiscale's pickups turn with the fanned frets (a slant alone
        # leaves them square). The bridge stays square with its saddles
        # set per string, but a Tune-o-matic's saddles have too little
        # travel, so it always turns with the fan (a hardtail on request).
        fan = self.fret_skew.fan_only()

        def fan_angle(x: float) -> float:
            if not fan.fan or not self.pickups_follow_fan:
                return 0.0
            return math.degrees(math.atan(-bass_sign * fan.at(x)))

        # The saddles' line, moved with a tilted neck.
        saddles = self.bridge_scale_line()
        bridge_spec = self.body_bridge
        tremolos = FloydRoseSpec | LoProEdgeSpec | VintageTremoloSpec
        if isinstance(bridge_spec, tremolos) and self.left_handed:
            # The tremolo arm (and the recess's or the block route's wider
            # side) go with the treble strings.
            bridge_spec = replace(
                bridge_spec,
                treble_side="-y" if bridge_spec.treble_side == "+y" else "+y",
            )
        if isinstance(bridge_spec, SingleStringBridgeSpec):
            # Each unit stands at its own string's scale, square to it.
            bridge = bridge_spec.hardware(
                saddles, self.body_thickness, lean=fan.at(scale)
            )
        else:
            hardware = bridge_spec.hardware(saddles, self.body_thickness)
            if isinstance(self.body_bridge, TuneOMaticSpec) and bass_sign > 0.0:
                # Its bass post, set back, goes to the bass side.
                hardware = mirrored_hardware(hardware)
            bridge = turned_hardware(
                hardware,
                Point2D(saddles, 0.0),
                fan.at(scale) if self.bridge_follows_fan else 0.0,
                # A Tune-o-matic turns only where the strings rest; its
                # stop-bar studs stay square.
                (lambda name: name.startswith("Bridge post"))
                if isinstance(self.body_bridge, TuneOMaticSpec)
                else None,
            )
        bridge_mounting = bridge.mounting
        if bridge.footprint and not all(
            point_in_polygon(p, body_outline.points) for p in bridge.footprint
        ):
            raise BodyGeometryError(
                "The bridge's plate lies outside the body outline: lengthen the "
                "body behind the bridge or choose another bridge."
            )
        strings = self.string_count
        neck_type, middle_type, bridge_type = self.pickup_types()
        single_slant = (
            self.body_bridge_single_coil_angle if bridge_type == "single_coil" else 0.0
        )
        bridge_turn = self.body_bridge_pickup_angle
        bridge_angle = (
            single_slant
            + fan_angle(scale - self.body_bridge_pickup_offset)
            + bridge_turn
        )

        # A pickup turned with fanned frets reaches further along the neck;
        # it moves back by that much, so its near edge keeps the same gap
        # to the neck pocket (or the bridge).
        def turned_reach(kind: PickupType, angle: float) -> float:
            return pickup_half_length(
                kind, angle, bass_sign, strings
            ) - pickup_half_length(kind, 0.0, bass_sign, strings)

        if self.pickup_stops_neck:
            # Square against the neck, whatever the frets' fan.
            neck_pickup_x = self._neck_end_on_top(outline) + self._neck_frame_reach()
            neck_angle = 0.0
        else:
            neck_pickup_x = heel_end + self.body_neck_pickup_offset
            neck_pickup_x += turned_reach(neck_type, fan_angle(neck_pickup_x))
            neck_angle = fan_angle(neck_pickup_x) + self.body_neck_pickup_angle
        own_offset = self.body_bridge_pickup_offset + turned_reach(
            bridge_type, bridge_angle - single_slant - bridge_turn
        )
        needed_offset = self._bridge_pickup_clearance_offset(
            bridge, bridge_type, bridge_angle, bass_sign
        )
        bridge_pickup_x = scale - max(own_offset, needed_offset)
        bridge_angle = single_slant + fan_angle(bridge_pickup_x) + bridge_turn
        # Left empty, the middle pickup goes in the middle of the gap
        # between the neck and bridge routes' facing edges, so a single
        # coil between a single coil and a wide humbucker looks centred.
        middle_pickup_x = (
            (
                neck_pickup_x
                + pickup_half_length(neck_type, neck_angle, bass_sign, strings)
                + bridge_pickup_x
                - pickup_half_length(bridge_type, bridge_angle, bass_sign, strings)
            )
            / 2.0
            if self.body_middle_pickup_offset is None
            else heel_end + self.body_middle_pickup_offset
        )
        middle_angle = fan_angle(middle_pickup_x) + self.body_middle_pickup_angle
        neck_pickup = pickup_route(
            neck_type,
            "Neck pickup route",
            neck_pickup_x,
            self.body_pickup_route_depth,
            bass_sign,
            neck_angle,
            string_count=strings,
        )
        middle_pickup = pickup_route(
            middle_type,
            "Middle pickup route",
            middle_pickup_x,
            self.body_pickup_route_depth,
            bass_sign,
            middle_angle,
            string_count=strings,
        )
        bridge_pickup = pickup_route(
            bridge_type,
            "Bridge pickup route",
            bridge_pickup_x,
            self.body_pickup_route_depth,
            bass_sign,
            bridge_angle,
            string_count=strings,
        )
        # The heel's own pocket, which a pickguard and the frames go round.
        heel_pocket = neck_pocket.outline
        if self.pickup_stops_neck and neck_pickup is not None:
            neck_pocket = self._run_on_pocket(
                outline, neck_pocket, neck_pickup, body_outline.points
            )
        # Moved forward to clear the bridge, the bridge pickup must still
        # leave the next pickup's route alone; if it cannot, say so here
        # rather than as a bare overlap when the body is built.
        neighbour = middle_pickup or neck_pickup
        if (
            bridge_pickup is not None
            and neighbour is not None
            and needed_offset > own_offset
            and outlines_overlap(bridge_pickup.outline, neighbour.outline)
        ):
            raise BodyGeometryError(
                f"The bridge pickup cannot clear the {self.body_bridge.kind} "
                f"bridge: moved to {scale - bridge_pickup_x:.1f} mm ahead of the "
                f"scale line, its route overlaps the {neighbour.name.lower()}. "
                "Choose another bridge or pickup layout, or move that pickup "
                "toward the neck."
            )
        battery: ControlFeatures | None = None
        if self.body_battery_box:
            room = self.body_thickness - self.body_rear_cavity_top_wall
            if not 0.0 < self.body_battery_cavity_depth <= room:
                raise BodyGeometryError(
                    f"Battery cavity depth must be positive and leave "
                    f"{self.body_rear_cavity_top_wall:g} mm of the top: at most "
                    f"{room:g} mm in this body."
                )
            battery = self._battery_box(shape, heel_end)
        top_routes: tuple[Cavity, ...] = (
            neck_pocket,
            *bridge.top_cavities,
            *(
                route
                for route in (neck_pickup, middle_pickup, bridge_pickup)
                if route is not None
            ),
        )
        bridge_covers = tuple(
            rear.cover_recess.outline for rear in bridge.rear_cavities
        )
        battery_cover = (
            (battery.battery_cavity.cover_recess.outline,)
            if battery is not None and battery.battery_cavity is not None
            else ()
        )
        controls = self._placed_controls(
            shape,
            heel_end,
            body_outline.points,
            top_routes,
            (*bridge_covers, *battery_cover),
        )
        if battery is not None:
            # The battery box and the controls are placed together: where
            # the box as drawn keeps the controls from their place or sits
            # in their way, the controls take the place they would have
            # without it and the box moves the least that clears them and
            # everything else (see _moved_battery).
            top_holes = (
                *bridge.holes,
                *self._pickup_screw_spots(
                    (neck_type, neck_pickup_x, neck_angle),
                    (middle_type, middle_pickup_x, middle_angle),
                    (bridge_type, bridge_pickup_x, bridge_angle),
                ),
            )
            obstacles = _BatteryObstacles(
                body_outline.points, top_routes, bridge_covers, top_holes, neck_bolts
            )
            # A box drawn off the body is the drawing's to fix, not moved.
            drawn_in_body = point_in_polygon(
                Point2D(heel_end + shape.battery_offset, shape.battery_y),
                body_outline.points,
            )
            if drawn_in_body and not (
                self._controls_clear(controls, top_routes, battery_cover)
                and self._battery_fits(battery, controls, obstacles)
            ):
                free = self._placed_controls(
                    shape, heel_end, body_outline.points, top_routes, bridge_covers
                )
                moved = self._moved_battery(shape, heel_end, free, obstacles)
                if moved is not None:
                    controls, battery = free, moved
            controls = controls.with_battery(battery)
        # The bridge's own rear cavities (a Floyd Rose's spring cavity)
        # close with a six-screw sheet cover too.
        for rear in bridge.rear_cavities:
            controls = controls.with_covers(rear_cover(rear, 6))
        # A flame strap guide on the back: its plate and spacers cut from
        # sheet as the covers are, its screws' pilots drilled up into the
        # back.
        shape_contours = self._contours(shape, body_outline.points, heel_end, bass_sign)
        if not self.flat_top:
            # A carved or stepped top is shaped all over: no arm contour.
            shape_contours = tuple(c for c in shape_contours if c.face != "top")
        strap_guide: FlameStrapGuide | None = None
        if self.body_strap_guide:
            # Where it may go: on the flat back, clear of the back's
            # routes and cover recesses, the neck plate, the bolts and
            # screws drilled there, and the back's contours.
            on_back = self._strap_guide_room(
                body_outline.points,
                [
                    *(
                        route.outline
                        for rear in (
                            controls.control_cavity,
                            controls.switch_cavity,
                            controls.battery_cavity,
                            *bridge.rear_cavities,
                        )
                        if rear is not None
                        for route in (rear.cavity, rear.cover_recess)
                    ),
                    *((neck_plate[0],) if neck_plate is not None else ()),
                    *(
                        _circle_points(hole.center, hole.diameter / 2.0)
                        for hole in (*neck_bolts, *controls.back_marks)
                    ),
                    *(
                        contour.region()
                        for contour in (
                            *shape_contours,
                            *((heel_relief,) if heel_relief is not None else ()),
                        )
                        if contour.face == "back"
                    ),
                ],
            )
            strap_guide = self._strap_guide(
                shape, heel_end, body_outline.points, on_back
            )
            # The body editor draws one placed where it does not fit, to
            # be dragged where it does (the build refuses it, BodySolid).
            if not check_steps and not on_back(strap_guide.outline):
                problems.append(
                    "The strap guide must lie on the flat back, clear of the "
                    "edge's roundover, the back's covers and contours and the "
                    "neck plate: move it."
                )
        if strap_guide is not None:
            controls = controls.with_covers(
                ControlFeatures(
                    back_marks=strap_guide.pilot_holes(),
                    covers=strap_guide.covers(),
                )
            )
        jack_aim = Point2D(heel_end + shape.jack_offset, shape.jack_y)
        jack_direction = shape.jack_direction_degrees
        controls_cavity = controls.control_cavity
        if (
            self.body_controls == "strat_rear"
            and self.body_jack in ("side", "cup")
            and controls_cavity is not None
        ):
            # A Stratocaster's controls from the back: its jack in the edge
            # as near the shape's own jack (its oval plate's, on the top) as
            # a bore square to the edge still reaches the cavity.
            square = _jack_square_into(
                body_outline.points, controls_cavity.cavity.outline, jack_aim
            )
            if square is not None:
                jack_aim, jack_direction = square
        jack_hole, jack_cavity = self._jack(
            body_outline.points,
            jack_aim,
            jack_direction,
            controls,
            shape.jack_inset,
        )
        # A Les Paul style plate over a side jack, cut from sheet.
        if self.body_jack_plate and self.body_jack == "side":
            controls = controls.with_covers(
                ControlFeatures(
                    covers=(
                        les_paul_jack_plate(
                            self.body_jack_plate_thickness, self.body_thickness
                        ),
                    )
                )
            )
        holes: list[DrilledHole] = [*bridge.holes, *controls.holes]
        # A pickguard's square openings, one per pickup cover.
        pickup_holes: list[tuple[str, tuple[Point2D, ...]]] = []
        for label, kind, pickup_x, angle in (
            ("Neck", neck_type, neck_pickup_x, neck_angle),
            ("Middle", middle_type, middle_pickup_x, middle_angle),
            ("Bridge", bridge_type, bridge_pickup_x, bridge_angle),
        ):
            for index, opening in enumerate(
                pickup_openings(kind, pickup_x, bass_sign, angle, strings), start=1
            ):
                suffix = f" {index}" if kind == "precision_bass" else ""
                pickup_holes.append((f"{label} pickup opening{suffix}", opening))
            for side, screw_x, screw_y in pickup_screws(
                kind,
                pickup_x,
                bass_sign,
                self.body_pickup_screw_spacing,
                angle,
                string_count=strings,
            ):
                holes.append(
                    DrilledHole(
                        f"{label} pickup {side} screw recess",
                        screw_x,
                        screw_y,
                        self.body_pickup_screw_recess_diameter,
                        self.body_pickup_route_depth
                        + self.body_pickup_screw_recess_extra_depth,
                    )
                )
        bridge_areas: list[tuple[Point2D, ...]] = [
            *(route.outline for route in bridge.top_cavities),
            # The bridge's own plate, where it reaches past its routes.
            *((bridge.footprint,) if bridge.footprint else ()),
            *(route.outline for route in bridge.through_cavities),
            # A bridge with no route of its own (a string-through
            # hardtail, a Tune-o-matic) has its holes, and its saddles
            # reaching ahead of the scale line.
            *(
                ((Point2D(scale - SADDLE_REACH, 0.0),),)
                if not bridge.top_cavities
                else ()
            ),
            *(
                tuple(
                    Point2D(
                        hole.center_x + dx * hole.diameter / 2.0,
                        hole.center_y + dy * hole.diameter / 2.0,
                    )
                    for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))
                )
                for hole in bridge.holes
            ),
        ]
        frames = self._pickup_frames(
            [
                ("neck", neck_type, neck_pickup_x, neck_angle, neck_pickup),
                ("middle", middle_type, middle_pickup_x, middle_angle, middle_pickup),
                ("bridge", bridge_type, bridge_pickup_x, bridge_angle, bridge_pickup),
            ],
            body_outline.points,
            [
                # Over the body the neck is its pocket's; a neck run through
                # is flush with the top but under its fretboard.
                (
                    "the neck",
                    tuple(
                        p
                        for p in outline.boundary
                        if p.x
                        <= (
                            outline.heel_end_position
                            if self.board_to_heel_end
                            else outline.last_fret_position
                            + self.fretboard_end_extension
                        )
                    )
                    if self.neck_runs_through
                    else (
                        _cut_short(
                            heel_pocket,
                            self._neck_end_on_top(outline) - 2.0 * FRAME_CLEARANCE,
                        )
                        if self.pickup_stops_neck
                        else heel_pocket
                    ),
                ),
                *(("the bridge", area) for area in bridge_areas),
                *(
                    (f"the {cavity.name.lower()}", cavity.outline)
                    for cavity in controls.top_cavities
                ),
                *(
                    (
                        f"the {hole.name.lower()}",
                        _circle_points(hole.center, hole.diameter / 2.0),
                    )
                    for hole in controls.holes
                ),
                *(
                    (f"the {access.name.lower()}", access.outline)
                    for access in (truss_rod_access,)
                    if access is not None
                ),
            ],
        )
        if self.pickup_stops_neck:
            frames = self._stopping_the_neck(outline, frames)
        lane = max(outline.heel_width, outline.last_fret_width) / 2.0
        # What a top bevel all round keeps clear of (the guard and the
        # pickup frames, laid out clear of it, are added below).
        top_clear = [
            neck_pocket.outline,
            *((truss_rod_access.outline,) if truss_rod_access else ()),
            *(p.outline for p in (neck_pickup, middle_pickup, bridge_pickup) if p),
            *(c.outline for c in (*bridge.top_cavities, *bridge.through_cavities)),
            *((bridge.footprint,) if bridge.footprint else ()),
            *((jack_cavity.outline,) if jack_cavity else ()),
            *(c.outline for c in controls.top_cavities),
            *(c.outline for c in controls.through_cavities),
            *(c.outline for c in controls.covers if c.face == "top"),
            *(
                _circle_points(hole.center, hole.diameter / 2.0)
                for hole in (*holes, *controls.holes, *controls.top_marks)
            ),
        ]
        guard = self._pickguard(
            shape,
            heel_end,
            body_outline.points,
            [route for route in (neck_pickup, middle_pickup, bridge_pickup) if route],
            bridge_areas,
            controls,
            heel_pocket,
            pickup_holes,
            truss_rod_access.outline if truss_rod_access else (),
            bridge.holes,
            # The top bevel without the guard, for a drawn one to keep off.
            self._bevel(
                "top",
                body_outline.points,
                heel_end,
                lane,
                top_clear,
                shape.top_round_points,
            ),
            [frame.plate.outline for frame in frames],
        )
        if guard is not None:
            controls = controls.with_covers(
                ControlFeatures(top_marks=guard.screw_spots, covers=(guard.plate,))
            )
        if frames:
            controls = controls.with_covers(
                ControlFeatures(
                    top_marks=tuple(s for frame in frames for s in frame.screw_spots),
                    covers=tuple(frame.plate for frame in frames),
                )
            )
        top_clear += [
            *(plate.plate.outline for plate in (guard, *frames) if plate is not None),
            *(
                _circle_points(spot.center, spot.diameter / 2.0)
                for plate in (guard, *frames)
                if plate is not None
                for spot in plate.screw_spots
            ),
        ]
        back_clear = [
            *(
                route.outline
                for rear in (
                    controls.control_cavity,
                    controls.switch_cavity,
                    controls.battery_cavity,
                    *bridge.rear_cavities,
                )
                if rear is not None
                for route in (rear.cavity, rear.cover_recess, *rear.steps)
            ),
            *(
                _circle_points(hole.center, hole.diameter / 2.0)
                for hole in (*neck_bolts, *controls.back_marks)
            ),
            *((strap_guide.outline,) if strap_guide is not None else ()),
        ]
        bevels = (
            # A carved or stepped top takes no bevel round its edge.
            self._bevel(
                "top",
                body_outline.points,
                heel_end,
                lane,
                top_clear,
                shape.top_round_points,
            )
            if self.flat_top
            else None,
            self._bevel(
                "back",
                body_outline.points,
                heel_end,
                lane,
                back_clear,
                shape.back_round_points,
            ),
        )
        contours = (
            *shape_contours,
            *(bevel for bevel in bevels if bevel is not None),
            *((heel_relief,) if heel_relief is not None else ()),
        )
        carve_pickups = [
            p.outline for p in (neck_pickup, middle_pickup, bridge_pickup) if p
        ]
        carve_bridge = [
            *(c.outline for c in (*bridge.top_cavities, *bridge.through_cavities)),
            *((bridge.footprint,) if bridge.footprint else ()),
            *(
                tuple(
                    Point2D(
                        hole.center_x + dx * hole.diameter / 2.0,
                        hole.center_y + dy * hole.diameter / 2.0,
                    )
                    for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))
                )
                for hole in bridge.holes
            ),
        ]
        carved_top = self._carved_top(
            body_outline.points,
            [
                neck_pocket.outline,
                *((truss_rod_access.outline,) if truss_rod_access else ()),
                *carve_pickups,
                *carve_bridge,
            ],
            carve_pickups,
            carve_bridge,
        )

        stepped_top = self._stepped_top(
            shape,
            heel_end,
            body_outline.points,
            neck_pocket.outline,
            [*carve_pickups, *carve_bridge] if check_steps else [],
            guard,
        )
        lowered = carved_top or stepped_top

        def carve_drop(route: Cavity) -> float:
            if lowered is None:
                return 0.0
            return max(lowered.drop_at(p.x, p.y) for p in route.outline)

        if lowered is not None:
            # The back's cavities keep their top wall under the arched or
            # stepped top.
            controls = replace(
                controls,
                control_cavity=self._under_carve(controls.control_cavity, carve_drop),
                switch_cavity=self._under_carve(controls.switch_cavity, carve_drop),
                battery_cavity=self._under_carve(controls.battery_cavity, carve_drop),
            )
            # A blade switch's slot still reaches its risen pocket.
            controls = _opened_into_controls(controls, self.body_thickness)
            bridge = replace(
                bridge,
                rear_cavities=tuple(
                    rear
                    for rear in (
                        self._under_carve(rear, carve_drop)
                        for rear in bridge.rear_cavities
                    )
                    if rear is not None
                ),
            )

        engraving = self._engraving(
            body_outline.points,
            [
                neck_pocket.outline,
                *((truss_rod_access.outline,) if truss_rod_access else ()),
                *(p.outline for p in (neck_pickup, middle_pickup, bridge_pickup) if p),
                *(c.outline for c in (*bridge.top_cavities, *bridge.through_cavities)),
                *((bridge.footprint,) if bridge.footprint else ()),
                *((jack_cavity.outline,) if jack_cavity else ()),
                *(c.outline for c in controls.top_cavities),
                *(c.outline for c in controls.through_cavities),
                # The back's cavities need not be dodged: only a route left
                # under too thin a top for the engraving.
                *(
                    route.outline
                    for rear in (
                        controls.control_cavity,
                        controls.switch_cavity,
                        controls.battery_cavity,
                        *bridge.rear_cavities,
                    )
                    if rear is not None
                    for route in (rear.cavity, *rear.steps)
                    if self.body_thickness - carve_drop(route) - route.depth
                    < self.body_engraving_depth + ENGRAVING_WALL
                ),
                *(c.outline for c in controls.covers if c.face == "top"),
                *(contour.region() for contour in contours),
            ],
            [
                *(
                    (hole.center, hole.diameter / 2.0)
                    for hole in (*holes, *controls.holes, *controls.top_marks)
                ),
                *(
                    (pivot, bridge_mounting.pivot_hole_diameter / 2.0)
                    for pivot in bridge_mounting.pivot_holes
                ),
            ],
            # A relief keeps to where the face is level.
            (lambda point: lowered.drop_at(point.x, point.y))
            if lowered is not None
            else None,
            heel_end,
        )
        # Every cavity and hole as the wiring and the chambers keep clear of.
        spaces = self._wire_spaces(
            (
                neck_pocket,
                *((truss_rod_access,) if truss_rod_access else ()),
                *((jack_cavity,) if jack_cavity else ()),
            ),
            [p for p in (neck_pickup, middle_pickup, bridge_pickup) if p],
            bridge,
            bridge_mounting,
            controls,
            (*holes, *controls.holes, *controls.top_marks),
            (*neck_bolts, *controls.back_marks),
            jack_hole,
            contours,
            lowered,
        )
        layout = BodyLayout(
            heel_end,
            body_outline,
            neck_pocket,
            bridge_pickup,
            neck_pickup,
            bridge_mounting,
            jack_hole,
            controls.control_cavity,
            controls.switch_cavity,
            (*bridge.top_cavities, *((jack_cavity,) if jack_cavity else ())),
            tuple(holes),
            (*bridge.through_cavities, *controls.through_cavities),
            bridge.rear_cavities,
            middle_pickup,
            (*neck_bolts, *self._string_ferrules(bridge.holes)),
            controls,
            EdgeProfile(
                self.body_top_edge_radius,
                self.body_top_binding_width,
                self.body_top_binding_depth if self.body_top_binding_width else 0.0,
            ),
            EdgeProfile(
                self.body_back_edge_radius,
                self.body_back_binding_width,
                self.body_back_binding_depth if self.body_back_binding_width else 0.0,
                self._roundover_square(body_outline.points, neck_plate),
                # Eased round every rear cavity's cover too near the edge
                # for it, so the cover keeps to the flat back.
                eased_roundovers(
                    body_outline.points,
                    self.body_back_edge_radius,
                    [
                        rear.cover_recess.outline
                        for rear in (
                            controls.control_cavity,
                            controls.switch_cavity,
                            controls.battery_cavity,
                            *bridge.rear_cavities,
                        )
                        if rear is not None
                    ],
                    COVER_EDGE_WALL,
                ),
            ),
            contours,
            truss_rod_access,
            guard,
            bridge.footprint,
            engraving,
            carved_top,
            stepped_top,
            # Built only, and wired (the body editor, the neck's and the
            # back's drawings draw no wiring).
            self._wiring(body_outline.points, spaces, guard)
            if self.body_wire_channels and check_steps and wired
            else Wiring(),
            bridge.notes,
            tuple(
                (position, x)
                for position, kind, x in (
                    ("neck", neck_type, neck_pickup_x),
                    ("middle", middle_type, middle_pickup_x),
                    ("bridge", bridge_type, bridge_pickup_x),
                )
                if kind != "none"
            ),
            (*bridge.side_holes, *tilted_bolts),
            frames,
            neck_plate=neck_plate[0] if neck_plate is not None else (),
            joint_notes=joint_notes,
            problems=tuple(problems),
            strap_guide=strap_guide,
            chambers=(
                self._chambers(body_outline.points, spaces) if self.chambered else ()
            ),
        )
        # The epoxy tray last: it walls in every opening in the top. Only a
        # flat top of a body of its own takes one (setting_conditions).
        if (
            self.body_epoxy_tray_depth == 0.0
            or not self.flat_top
            or self.neck_runs_through
        ):
            return layout
        return replace(layout, epoxy_tray=self._epoxy_tray(layout))

    def _epoxy_tray(self, layout: BodyLayout) -> EpoxyTray:
        """Return the epoxy tray (``body_epoxy_tray_depth``) for a laid-out body.

        Its outline is the body's outline ``body_epoxy_tray_rim`` in, and a
        wall as thick stands round every opening in the top, so the wood
        round the epoxy is as wide everywhere: round every route cut down
        from it (the neck pocket, the pickup routes, the bridge's, the
        controls' and a jack's routes, the wire channels) and every hole
        drilled from it, as its outline that far out (a hole's a circle).

        Raises:
            BodyGeometryError: For sizes that are not finite and positive, a
                rim no wider than the top edge's roundover or binding, or a
                rim that leaves no tray.
        """
        depth = self.body_epoxy_tray_depth
        rim = self.body_epoxy_tray_rim
        if not all(math.isfinite(value) and value > 0.0 for value in (depth, rim)):
            raise BodyGeometryError("Epoxy tray sizes must be finite and positive.")
        edge = max(self.body_top_edge_radius, self.body_top_binding_width)
        if rim <= edge:
            raise BodyGeometryError(
                "body_epoxy_tray_rim must be wider than the top edge's roundover "
                f"or binding ({edge:g} mm), or the epoxy runs out over it."
            )
        # (Offsets are sampled every mm: thinned to 0.05 mm, as cut.)
        outline = simplified(
            offset_polygon(layout.outline.points, rim, inward=True), 0.05
        )
        if len(outline) < 3:
            raise BodyGeometryError("The epoxy tray's rim leaves no tray.")
        routes = [
            layout.neck_pocket,
            *(
                pickup
                for pickup in (
                    layout.neck_pickup,
                    layout.middle_pickup,
                    layout.bridge_pickup,
                )
                if pickup is not None
            ),
            *((layout.truss_rod_access,) if layout.truss_rod_access else ()),
            *layout.extra_cavities,
            *layout.through_cavities,
            *layout.controls.top_cavities,
            *layout.wiring.channels,
        ]
        holes = [
            (hole.center, hole.diameter / 2.0)
            for hole in (
                *layout.holes,
                *layout.controls.holes,
                *layout.controls.top_marks,
            )
        ]
        holes += [
            (pivot, layout.bridge_mounting.pivot_hole_diameter / 2.0)
            for pivot in layout.bridge_mounting.pivot_holes
        ]
        walls = [
            simplified(offset_polygon(route.outline, rim, inward=False), 0.05)
            for route in routes
        ]
        walls += [
            tuple(
                Point2D(
                    centre.x + (radius + rim) * math.cos(math.pi * step / 12.0),
                    centre.y + (radius + rim) * math.sin(math.pi * step / 12.0),
                )
                for step in range(24)
            )
            for centre, radius in holes
        ]
        return EpoxyTray(outline, tuple(w for w in walls if w), depth)

    def _string_ferrules(self, holes: tuple[DrilledHole, ...]) -> list[DrilledHole]:
        """Return the counterbores from the back for the strings' ferrules.

        One under every hole a string passes through the body by
        (``body_string_ferrule_diameter`` x ``_depth``); none with a depth
        of 0.

        Raises:
            BodyGeometryError: For a ferrule not wider than its string's
                hole, or a depth not leaving half the body.
        """
        depth = self.body_string_ferrule_depth
        diameter = self.body_string_ferrule_diameter
        through = [hole for hole in holes if "through hole" in hole.name]
        if not through or depth == 0.0:
            return []
        if not math.isfinite(depth) or not 0.0 < depth < self.body_thickness / 2.0:
            raise BodyGeometryError(
                "body_string_ferrule_depth must be 0 or positive and under half "
                "the body's thickness."
            )
        if not math.isfinite(diameter) or diameter <= max(h.diameter for h in through):
            raise BodyGeometryError(
                "body_string_ferrule_diameter must be wider than the string holes."
            )
        return [
            DrilledHole(
                hole.name.replace("through hole", "ferrule"),
                hole.center_x,
                hole.center_y,
                diameter,
                depth,
            )
            for hole in through
        ]

    def _wire_spaces(
        self,
        others: tuple[Cavity, ...],
        pickups: list[TracedCavity],
        bridge: BridgeHardware,
        mounting: BridgeMounting,
        controls: ControlFeatures,
        top_holes: tuple[DrilledHole, ...],
        back_holes: tuple[DrilledHole, ...],
        jack: JackHole | None,
        contours: tuple[Contour, ...],
        lowered: CarvedTop | SteppedTop | None,
    ) -> _BodySpaces:
        """Return the body's cavities and holes as the wiring and the
        chambers see them (see ``body_wire_channels``, ``body_chambers``).
        """
        thickness = self.body_thickness

        def from_top(cavity: Cavity, face: bool = True) -> WireSpace:
            deepest = getattr(cavity, "deepest", cavity.depth)
            return WireSpace(
                cavity.name,
                cavity.outline,
                max(0.0, thickness - deepest),
                thickness,
                "top" if face else None,
            )

        def from_back(rear: RearCavity) -> WireSpace:
            return WireSpace(
                rear.name,
                rear.cavity.outline,
                0.0,
                rear.cavity.depth,
                "back",
                (rear.cover_recess.outline, *(step.outline for step in rear.steps)),
            )

        def drilled(hole: DrilledHole, back: bool = False) -> WireSpace:
            return WireSpace(
                hole.name,
                _circle_points(hole.center, hole.diameter / 2.0),
                0.0 if back else max(0.0, thickness - hole.depth),
                min(hole.depth, thickness) if back else thickness,
            )

        plate = [c for c in controls.top_cavities if c.name == "Control cavity"]
        control: WireSpace | None = None
        if controls.control_cavity is not None:
            control = from_back(controls.control_cavity)
        elif plate:
            control = replace(
                from_top(plate[0]),
                parts=tuple(
                    c.outline for c in controls.top_cavities if c is not plate[0]
                ),
            )
        targets = [
            *(from_back(rear) for rear in bridge.rear_cavities),
            *(
                from_top(cavity)
                for cavity in (
                    *bridge.top_cavities,
                    *bridge.through_cavities,
                    *(
                        (mounting.sustain_block_cavity,)
                        if mounting.sustain_block_cavity is not None
                        else ()
                    ),
                )
            ),
            *(drilled(hole) for hole in bridge.holes),
            *(
                drilled(
                    DrilledHole(
                        "Pivot stud hole",
                        pivot.x,
                        pivot.y,
                        mounting.pivot_hole_diameter,
                        mounting.pivot_hole_depth,
                    )
                )
                for pivot in mounting.pivot_holes
            ),
        ]
        obstacles = [
            *(from_top(cavity, face=False) for cavity in others),
            *(from_top(cavity, face=False) for cavity in controls.top_cavities),
            *(from_top(cavity, face=False) for cavity in controls.through_cavities),
            *(drilled(hole) for hole in top_holes),
            *(drilled(hole, back=True) for hole in back_holes),
        ]
        if jack is not None:
            obstacles.append(_jack_space(jack, thickness))
        top_contours = [c for c in contours if c.face == "top"]
        back_contours = [c for c in contours if c.face == "back"]

        def top_at(point: Point2D) -> float:
            return (
                thickness
                - (lowered.drop_at(point.x, point.y) if lowered is not None else 0.0)
                - max((c.depth_at(point) for c in top_contours), default=0.0)
            )

        def back_at(point: Point2D) -> float:
            return max((c.depth_at(point) for c in back_contours), default=0.0)

        return _BodySpaces(
            control,
            tuple(from_top(pickup) for pickup in pickups),
            (
                from_back(controls.switch_cavity)
                if controls.switch_cavity is not None
                else None
            ),
            (
                from_back(controls.battery_cavity)
                if controls.battery_cavity is not None
                else None
            ),
            tuple(targets),
            tuple(obstacles),
            top_at,
            back_at if back_contours else None,
        )

    def _wiring(
        self,
        outline: tuple[Point2D, ...],
        spaces: _BodySpaces,
        guard: Pickguard | None,
    ) -> Wiring:
        """Return the wire channels and holes (see ``body_wire_channels``).

        No controls, no wiring.
        """
        if spaces.control is None:
            return Wiring()
        return plan_wiring(
            self.body_thickness,
            outline,
            spaces.control,
            spaces.pickups,
            spaces.targets,
            spaces.obstacles,
            switch=spaces.switch,
            battery=spaces.battery,
            covers=(guard.plate.outline,) if guard is not None else (),
            openings=(
                (
                    *(slot.outline for slot in guard.plate.slots),
                    *(
                        _circle_points(hole.center, hole.diameter / 2.0)
                        for hole in guard.plate.holes
                    ),
                )
                if guard is not None
                else ()
            ),
            top_at=spaces.top_at,
            back_at=spaces.back_at,
            cap=self.cap_thickness,
        )

    def _chambers(
        self, outline: tuple[Point2D, ...], spaces: _BodySpaces
    ) -> tuple[TracedCavity, ...]:
        """Return the chambers under a separate top (see ``body_chambers``).

        Their centre block reaches ``CHAMBER_WALL`` past the pickups and
        the bridge's cavities and holes, either side of the centreline.
        """
        middle = (*spaces.pickups, *spaces.targets)
        block = max(
            (abs(point.y) for space in middle for point in space.outline),
            default=-CHAMBER_WALL,
        )
        return plan_chambers(
            outline,
            self.body_thickness,
            self.cap_thickness,
            spaces.every,
            block + CHAMBER_WALL,
            spaces.top_at,
            spaces.back_at,
        )

    def _check_cap(self) -> None:
        """Refuse a separate top that cannot be made (``body_cap_thickness``).

        A neck-through body takes none (``cap_thickness``): there the
        setting is left alone, as are the chambers without a cap.
        """
        cap = self.cap_thickness
        if not math.isfinite(cap) or not 0.0 <= cap < self.body_thickness:
            raise BodyGeometryError(
                "body_cap_thickness must lie between 0 (a body of one piece) and "
                "the body's thickness."
            )

    def carbon_rods(
        self,
        outline: NeckOutline,
        surface: NeckBackSurface,
        channel: TrussRodChannel,
    ) -> CarbonRods | None:
        """Return the carbon fibre bars beside the truss rod, or ``None``.

        Raises:
            NeckGeometryError: For bars that would leave less than
                ``CARBON_ROD_FLOOR`` of wood under them, or come within
                ``CARBON_ROD_WALL`` of the truss rod's route or the neck's
                sides, or bars in a one-piece neck, which has no glue face
                to lay them in under its board.
        """
        if not self.neck_carbon_rods:
            return None
        if self.fretboard_one_piece:
            raise NeckGeometryError(
                "Carbon rods are laid in under a glued-on fretboard: a one-piece "
                "neck has none (turn neck_carbon_rods off)."
            )
        start = self.neck_carbon_rod_start
        if not math.isfinite(start) or start < 0.0:
            raise NeckGeometryError("neck_carbon_rod_start must not be negative.")
        # Empty: to where the heel flattens, clear of the neck screws.
        end = (
            start + self.neck_carbon_rod_length
            if self.neck_carbon_rod_length is not None
            else outline.last_fret_position - surface.heel_flat_start_offset
        )
        if self.neck_carbon_rod_size == "custom":
            bar = (self.neck_carbon_rod_width, self.neck_carbon_rod_depth)
        elif self.neck_carbon_rod_size in CARBON_ROD_SIZES:
            bar = CARBON_ROD_SIZES[self.neck_carbon_rod_size]
        else:
            raise NeckGeometryError(
                "neck_carbon_rod_size must be one of "
                f"{', '.join([*CARBON_ROD_SIZES, 'custom'])}."
            )
        width = bar[0] + CARBON_ROD_CLEARANCE
        beside = [
            half
            for front, back, half in channel.keep_clear()
            if front < end and back > start
        ]
        offset = self.neck_carbon_rod_offset
        if offset is None:
            offset = max(beside, default=0.0) + CARBON_ROD_GAP + width / 2.0
        rods = CarbonRods(start, end, offset, *bar)
        inner = offset - width / 2.0
        if beside and inner - max(beside) < CARBON_ROD_WALL - 1e-9:
            raise NeckGeometryError(
                f"The carbon rods' channels come within {inner - max(beside):.1f} "
                f"mm of the truss rod's route; keep {CARBON_ROD_WALL:g} mm "
                "between (a larger neck_carbon_rod_offset)."
            )
        outer = offset + width / 2.0
        rows = surface.mesh.rows
        steps = max(2, math.ceil((end - start) / 5.0))
        for index in range(steps + 1):
            x = start + (end - start) * index / steps
            half = self._neck_half_width_at(outline, x)
            if outer + CARBON_ROD_WALL > half + 1e-9:
                raise NeckGeometryError(
                    f"The carbon rods' channels come within "
                    f"{half - outer:.1f} mm of the neck's side {x:.0f} mm from "
                    f"the nut; keep {CARBON_ROD_WALL:g} mm (a smaller "
                    "neck_carbon_rod_offset or a later neck_carbon_rod_start)."
                )
            floor = -_back_z(rows, x, outer) - rods.depth
            if floor < CARBON_ROD_FLOOR - 1e-9:
                raise NeckGeometryError(
                    f"The carbon rods' channels leave {floor:.1f} mm of wood "
                    f"under them {x:.0f} mm from the nut; keep "
                    f"{CARBON_ROD_FLOOR:g} mm (shallower rods, a later "
                    "neck_carbon_rod_start or a thicker neck)."
                )
        return rods

    @staticmethod
    def _neck_half_width_at(outline: NeckOutline, x: float) -> float:
        """Return the neck's half width ``x`` from the nut."""
        return outline.half_width_at(x)

    def neck_through_block_width(self, layout: BodyLayout) -> float:
        """Return a neck-through block's width.

        ``neck_through_width``, or wide enough for the pickup and bridge
        routes and holes (and the neck's heel) with ``NECK_THROUGH_MARGIN``
        of wood beside them.

        Raises:
            BodyGeometryError: For a width that is not positive.
        """
        if self.neck_through_width is not None:
            width = self.neck_through_width
            if not math.isfinite(width) or width <= 0.0:
                raise BodyGeometryError("neck_through_width must be positive.")
            return width
        outlines = [
            pickup.outline
            for pickup in (
                layout.neck_pickup,
                layout.middle_pickup,
                layout.bridge_pickup,
            )
            if pickup is not None
        ] + [
            cavity.outline
            for cavity in (*layout.extra_cavities, *layout.through_cavities)
            if cavity.name.startswith(NECK_THROUGH_BLOCK_FEATURES)
        ]
        reach = max(
            (abs(point.y) for points in outlines for point in points),
            default=0.0,
        )
        for hole in layout.holes:
            if hole.name.startswith(NECK_THROUGH_BLOCK_FEATURES) or (
                "pickup" in hole.name
            ):
                reach = max(reach, abs(hole.center_y) + hole.diameter / 2.0)
        reach = max(reach, self.heel_width / 2.0)
        return 2.0 * (reach + NECK_THROUGH_MARGIN)

    def neck_through_parts(
        self, outline: NeckOutline, plan: HeadstockPlan, layout: BodyLayout
    ) -> NeckThrough | None:
        """Return a neck-through body's block and wings, or ``None`` (bolt-on).

        A one-piece instrument's block is the whole body, with no wings.
        """
        if not self.neck_runs_through:
            return None
        neck = outline.boundary
        # The neck's plan from its +Y corner at the nut round the headstock
        # to its -Y corner, and its two sides from the nut on.
        head = (neck[0], *reversed(plan.boundary[2:]), neck[1])
        sides = (
            (neck[0], neck[7], neck[6], neck[5]),
            (neck[1], neck[2], neck[3], neck[4]),
        )
        return neck_through(
            layout.outline.points,
            (
                None
                if self.neck_joint == "one_piece"
                else self.neck_through_block_width(layout)
            ),
            head,
            sides,
            self.bass_sign,
            NECK_THROUGH_EDGE_REACH,
        )

    def headstock_solid(self, plan: HeadstockPlan) -> HeadstockSolid:
        """Return the headstock built on ``plan`` (see ``headstock_design``)."""
        return HeadstockSolid(
            plan,
            HeadstockAngleReference(plan.length, self.headstock_angle),
            self.headstock_thickness,
            self.face_drop,
            self.fret_skew.at(0.0),
            self.nut_seat_length(),
            self.headstock_face_transition,
        )

    def headstock_engraving_centre(self, headstock: HeadstockSolid) -> Point2D:
        """Return where the headstock lettering is centred (model frame).

        Not given (``headstock_engraving_x``), ``HEADSTOCK_ENGRAVING_SETBACK``
        behind the nut's seat — or, with a truss-rod cover there, past its
        far end (as a Gibson's logo sits beyond its bell) and on toward the
        tip, a millimetre at a time, to the first place it fits, clear of
        the tuner holes and the face's edges.
        """
        # Left-handed, it sits on the mirrored side.
        y = (
            -self.headstock_engraving_y
            if self.left_handed
            else self.headstock_engraving_y
        )
        if self.headstock_engraving_x is not None:
            return Point2D(self.headstock_engraving_x, y)
        seat_end = headstock.nut_seat_length + headstock.nut_reach
        centre = Point2D(-(seat_end + HEADSTOCK_ENGRAVING_SETBACK), y)
        text = self.headstock_engraving_text.strip()
        if not text:
            return centre
        try:
            channel = self.truss_rod(self.neck_outline())
            placed = self.truss_rod_cover_outline(channel)
            if placed is None:
                return centre
            _, tuners = self.headstock_design()

            def lines_at(x: float) -> tuple[tuple[Point2D, ...], ...]:
                return text_lines(
                    text,
                    self.headstock_engraving_height,
                    Point2D(x, y),
                    self.headstock_engraving_direction(),
                    self.headstock_engraving_font,
                )

            nearest = max(p.x for line in lines_at(centre.x) for p in line)
        except GeometryException:
            return centre
        limit = min(p.x for p in placed[0]) - HEADSTOCK_ENGRAVING_CLEARANCE - 1.0
        past = Point2D(centre.x - max(0.0, nearest - limit), y)
        x = past.x
        while x > -headstock.plan.length:
            problem = self._lettering_problem(lines_at(x), headstock, tuners, channel)
            if problem is None:
                return Point2D(x, y)
            x -= 1.0
        return past

    def headstock_engraving_direction(self) -> float:
        """Return the direction the headstock lettering runs, in degrees.

        Left-handed, the mirror of ``headstock_engraving_angle`` read the
        other way (180 degrees less it): the text lies where the mirror
        image of the right-handed text would, its tops on the same side,
        but reads the right way round (set again, not mirrored).
        """
        if self.left_handed:
            return 180.0 - self.headstock_engraving_angle
        return self.headstock_engraving_angle

    def built_tip_points(self) -> tuple[DrawnPoint, ...]:
        """Return ``headstock_tip_points`` as built, mirrored when left-handed.

        Still ordered from -Y to +Y, as ``HeadstockPlan`` wants them, their
        corners kept.
        """
        if not self.left_handed:
            return self.headstock_tip_points
        return tuple(
            moved(point, point[0], -point[1])
            for point in reversed(self.headstock_tip_points)
        )

    def _lettering_problem(
        self,
        lines: Sequence[Sequence[Point2D]],
        headstock: HeadstockSolid,
        tuner_layout: TunerLayout,
        truss_rod_channel: TrussRodChannel,
    ) -> str | None:
        """Return where lettering's strokes run that they must not, or ``None``.

        Off the face, onto the nut's seat, into a tuner hole, the truss rod
        adjuster's trough or under its cover, each within
        ``HEADSTOCK_ENGRAVING_CLEARANCE``.
        """
        clearance = HEADSTOCK_ENGRAVING_CLEARANCE
        face = offset_polygon(headstock.plan.boundary, clearance, inward=True)
        seat_end = -(headstock.nut_seat_length + headstock.nut_reach + clearance)
        trough = (
            offset_polygon(truss_rod_channel.adjuster_boundary, clearance, inward=False)
            if truss_rod_channel.adjuster_boundary
            and max(p.x for p in truss_rod_channel.adjuster_boundary) <= 0.0
            else ()
        )
        placed_cover = self.truss_rod_cover_outline(truss_rod_channel)
        cover = (
            offset_polygon(placed_cover[0], clearance, inward=False)
            if placed_cover is not None
            else ()
        )
        points = [p for line in lines for p in line]
        return (
            "runs off the face"
            if not all(point_in_polygon(p, face) for p in points)
            else "runs onto the nut's seat"
            if any(p.x > seat_end for p in points)
            else "runs into a tuner hole"
            if any(
                math.hypot(p.x - hole.center.x, p.y - hole.center.y)
                < hole.diameter / 2.0 + clearance
                for hole in tuner_layout.holes
                for p in points
            )
            else "runs into the truss rod adjuster's trough"
            if trough and any(point_in_polygon(p, trough) for p in points)
            else "runs under the truss-rod cover"
            if cover and any(point_in_polygon(p, cover) for p in points)
            else None
        )

    def headstock_lettering(
        self,
        headstock: HeadstockSolid,
        tuner_layout: TunerLayout,
        truss_rod_channel: TrussRodChannel,
    ) -> Engraving | None:
        """Return the headstock face's lettering, or ``None`` without any.

        Raises:
            NeckGeometryError: For lettering the font cannot set, too deep,
                or running off the face, onto the nut's seat, into a
                tuner hole, the truss rod adjuster's trough or under its
                cover.
        """
        text = self.headstock_engraving_text.strip()
        drawn = self.headstock_drawn_lines()
        if not text and not drawn:
            return None
        depth = self.headstock_engraving_depth
        if not math.isfinite(depth) or not 0.0 < depth < headstock.thickness / 2.0:
            raise NeckGeometryError(
                "headstock_engraving_depth must be positive and under half the "
                "headstock's thickness."
            )
        lines: Sequence[tuple[Point2D, ...]] = ()
        if text:
            try:
                lines = text_lines(
                    text,
                    self.headstock_engraving_height,
                    self.headstock_engraving_centre(headstock),
                    self.headstock_engraving_direction(),
                    self.headstock_engraving_font,
                )
            except GeometryException as error:
                raise NeckGeometryError(str(error)) from error
            problem = self._lettering_problem(
                lines, headstock, tuner_layout, truss_rod_channel
            )
            if problem is not None:
                raise NeckGeometryError(
                    f"The headstock lettering {problem}: move it "
                    "(headstock_engraving_x / _y), turn it or make it smaller."
                )
        problem = self.headstock_drawn_engraving_problem(
            headstock, tuner_layout, truss_rod_channel
        )
        if problem is not None:
            raise NeckGeometryError(problem)
        return Engraving((*lines, *drawn), depth)

    def headstock_drawn_lines(self) -> tuple[tuple[Point2D, ...], ...]:
        """Return the lines drawn on the headstock face as built: mirrored
        with a left-handed build (``headstock_engraving_lines``).

        Raises:
            NeckGeometryError: For a point that is not two finite numbers.
        """
        flip = -1.0 if self.left_handed else 1.0
        lines = []
        for line in self.headstock_engraving_lines:
            if not all(
                len(point) == 2 and all(math.isfinite(value) for value in point)
                for point in line
            ):
                raise NeckGeometryError(
                    "headstock_engraving_lines must be lines of (X, Y) points."
                )
            if len(line) >= 2:
                lines.append(tuple(Point2D(x, flip * y) for x, y in line))
        return tuple(lines)

    def headstock_drawn_engraving_problem(
        self,
        headstock: HeadstockSolid,
        tuner_layout: TunerLayout,
        truss_rod_channel: TrussRodChannel,
    ) -> str | None:
        """Return why the lines drawn on the headstock face cannot be cut,
        or ``None``: they keep clear of what the lettering keeps clear of
        (see ``_lettering_problem``), checked every half millimetre along
        them (a long straight line may cross a hole between its ends)."""
        drawn = self.headstock_drawn_lines()
        if not drawn:
            return None
        dense = []
        for line in drawn:
            points = [line[0]]
            for a, b in zip(line, line[1:]):
                steps = max(1, math.ceil(math.hypot(b.x - a.x, b.y - a.y) / 0.5))
                points += [
                    Point2D(
                        a.x + (b.x - a.x) * step / steps,
                        a.y + (b.y - a.y) * step / steps,
                    )
                    for step in range(1, steps + 1)
                ]
            dense.append(tuple(points))
        problem = self._lettering_problem(
            dense, headstock, tuner_layout, truss_rod_channel
        )
        if problem is None:
            return None
        return (
            f"The headstock's drawn engraving {problem}: draw it clear of it in "
            "the headstock editor's SVG template (Export SVG, then Import SVG)."
        )

    def _under_carve(
        self, rear: RearCavity | None, drop: Callable[[Cavity], float]
    ) -> RearCavity | None:
        """Return ``rear`` made shallower to keep its top wall under a carve.

        It keeps ``body_rear_cavity_top_wall`` below the arched top
        wherever it lies (``drop`` gives how far the top falls over a
        route); its steps rise with it.
        """
        if rear is None:
            return None
        lowest = max(drop(part) for part in (rear.cavity, *rear.steps))
        limit = self.body_thickness - lowest - self.body_rear_cavity_top_wall
        shift = rear.cavity.depth - limit
        if shift <= 0.0:
            return rear
        return replace(
            rear,
            cavity=replace(rear.cavity, depth=rear.cavity.depth - shift),
            steps=tuple(replace(step, depth=step.depth - shift) for step in rear.steps),
        )

    def _stepped_top(
        self,
        shape: BodyShapeSpec,
        heel_end: float,
        outline: tuple[Point2D, ...],
        pocket: tuple[Point2D, ...],
        level: list[tuple[Point2D, ...]],
        guard: Pickguard | None,
    ) -> SteppedTop | None:
        """Return the top in levels, or ``None`` (see ``body_stepped_top``).

        The steps are the shape's drawn ``step_points``, or the outline
        taken in by ``body_top_step_insets``. ``level`` is what must sit on
        the top level: the pickups and the bridge's routes, plate and holes.

        Under a carved top there is none (``fitted_stepped_top``), and the
        top's contours are left out (``flat_top``).

        Raises:
            BodyGeometryError: With a pickguard, or steps that reach the
                pickups or the bridge.
        """
        if not self.fitted_stepped_top:
            return None
        if guard is not None:
            raise BodyGeometryError(
                "A pickguard does not lie flat on a stepped top: turn off "
                "body_pickguard or body_stepped_top."
            )
        if shape.step_points:
            lines: list[tuple[tuple[Point2D, ...], tuple[bool, ...]]] = []
            for index, polygon in enumerate(shape.step_points, start=1):
                problem = (
                    f"The stepped top's step {index} has a point that is not two "
                    'numbers (or two and "round"): redraw it, or use Auto steps.'
                )
                try:
                    points, rounds = drawn_points(polygon, ROUND)
                except GeometryException as error:
                    raise BodyGeometryError(problem) from error
                if not all(math.isfinite(p.x) and math.isfinite(p.y) for p in points):
                    raise BodyGeometryError(problem)
                lines.append((points, rounds))
            # Drawn: straight lines between the shape's points, rounded
            # through those marked round.
            boundaries = tuple(
                drawn_polygon(
                    [Point2D(heel_end + p.x, p.y) for p in points],
                    rounds,
                    STEP_ROUND_SAMPLES,
                )
                for points, rounds in lines
            )
            where = "drawn"
        else:
            insets = tuple(float(inset) for inset in self.body_top_step_insets)
            if not all(math.isfinite(d) and d > 0.0 for d in insets) or any(
                inner <= outer for outer, inner in zip(insets, insets[1:], strict=False)
            ):
                raise BodyGeometryError(
                    "body_top_step_insets must be positive, the outermost first "
                    "and each further in than the last."
                )
            # The outline with the points it can do without left out
            # (within STEP_OUTLINE_TOLERANCE): the boundaries come out as
            # true and far quicker.
            edge = simplified(outline, STEP_OUTLINE_TOLERANCE)
            boundaries = tuple(
                tuple(offset_polygon(edge, inset, inward=True)) for inset in insets
            )
            where = f"{insets[-1]:g} mm in from the edge" if insets else ""
        steps = SteppedTop(boundaries, self.body_top_step_height)
        if shape.step_points:
            # Drawn lines may meet off the body, in the neck pocket or
            # within STEP_EDGE_SLACK of the edge (converging on it).
            steps.check_nested(
                lambda point: (
                    not point_in_polygon(point, outline)
                    or point_in_polygon(point, pocket)
                    or distance_to_boundary(point, outline) <= STEP_EDGE_SLACK
                )
            )
        innermost = steps.boundaries[-1]
        if any(
            not point_in_polygon(point, innermost)
            for feature in level
            for point in feature
        ):
            raise BodyGeometryError(
                f"The stepped top's innermost step ({where}) reaches the pickups "
                "or the bridge: make the last of body_top_step_insets smaller, "
                "or draw that step round them."
            )
        return steps

    def _carved_top(
        self,
        outline: tuple[Point2D, ...],
        flat: list[tuple[Point2D, ...]],
        pickups: list[tuple[Point2D, ...]],
        bridge: list[tuple[Point2D, ...]],
    ) -> CarvedTop | None:
        """Return the arched top, or ``None`` for a flat one.

        The plateau holds everything in ``flat`` (the neck pocket and the
        truss-rod access ``CARVE_KEEP_MARGIN`` round, the ``pickups``
        ``PICKUP_RING_REACH`` round, where their mounting rings rest, the
        ``bridge`` ``body_carve_margin`` round).

        The top's contours (an arm contour, a top bevel) are left out
        under it (``flat_top``).
        """
        if not self.body_carved_top:
            return None
        if not math.isfinite(self.body_carve_margin) or self.body_carve_margin < 0.0:
            raise BodyGeometryError("body_carve_margin must not be negative.")
        # The plateau, in straight lines and arcs: the neck pocket a little
        # round, each pickup its mounting ring round, the bridge the margin.
        margins = [
            (
                feature,
                PICKUP_RING_REACH
                if feature in pickups
                else self.body_carve_margin
                if feature in bridge
                else CARVE_KEEP_MARGIN,
            )
            for feature in flat
            if feature
        ]
        # The plateau keeps clear of the edge so the top has room to fall
        # (beside the neck pocket, along a cutaway); a pickup's ring and the
        # bridge stay flat however near it comes.
        keep = tuple(
            tuple(offset_polygon(pickup, PICKUP_RING_KEEP, inward=False))
            for pickup in pickups
            if pickup
        ) + tuple(tuple(feature) for feature in bridge if len(feature) >= 3)
        return CarvedTop(
            outline,
            plateau_round(margins),
            self.body_carve_depth,
            self.body_carve_rim,
            keep=keep,
            fall=CARVE_MIN_FALL,
            # Some rim is kept all round, a top binding's or roundover's
            # width and 1 mm more.
            edge_rim=max(self.body_top_binding_width, self.body_top_edge_radius) + 1.0,
        )

    def _engraving(
        self,
        outline: tuple[Point2D, ...],
        keep_out: list[tuple[Point2D, ...]],
        holes: list[tuple[Point2D, float]],
        level: Callable[[Point2D], float] | None = None,
        heel_end: float = 0.0,
    ) -> Engraving | None:
        """Return the top's decorative engraving, or ``None`` without one.

        The pattern (``presets.engraving``) is laid out from
        ``body_engraving_seed`` over the top ``body_engraving_margin`` in
        from the edge, clear of ``keep_out`` and ``holes``; a relief
        (camo) only where ``level``, the top's drop, is level. A drawn
        pattern is ``body_engraving_lines``, placed from ``heel_end`` and
        mirrored for a left-handed build.

        Raises:
            BodyGeometryError: For a drawn pattern with no lines.
        """
        if not self.body_engraving:
            return None
        drawn: tuple[tuple[Point2D, ...], ...] = ()
        if self.body_engraving_pattern == "drawn":
            if not self.body_engraving_lines:
                raise BodyGeometryError(
                    "The drawn engraving has no lines: draw them in the body "
                    "editor's SVG template (Export SVG, its Pattern layer) and "
                    "read it back with Import SVG."
                )
            mirror = -1.0 if self.left_handed else 1.0
            drawn = tuple(
                tuple(Point2D(heel_end + x, mirror * y) for x, y in line)
                for line in self.body_engraving_lines
            )
        if not self.body_engraving_spacing > 0.0:
            # The scroll's copies would be tried for without end.
            raise BodyGeometryError("body_engraving_spacing must be more than 0 mm.")
        area = EngravingArea(
            outline,
            self.body_engraving_margin,
            tuple(tuple(polygon) for polygon in keep_out),
            tuple(holes),
            self.body_engraving_clearance,
            level,
        )
        layout = (
            self.body_engraving_pattern,
            area,
            self.body_engraving_seed,
            self.body_engraving_spacing,
        )
        return Engraving(
            pattern_lines(*layout, drawn=drawn),
            self.body_engraving_depth,
            pattern_pockets(*layout, self.body_engraving_depth),
        )

    @property
    def pickup_stops_neck(self) -> bool:
        """Return whether the neck pickup's frame stops the neck
        (``body_neck_pickup_against_neck``): a humbucker's, a square heel's
        end in its pocket."""
        return (
            self.body_neck_pickup_against_neck
            and not self.neck_runs_through
            and self.neck_heel_end == "square"
            and self.pickup_types()[0] == "humbucker"
        )

    def _neck_end_on_top(self, outline: NeckOutline) -> float:
        """Return where the part of the neck above the body's top ends, along
        the neck: the fretboard's end, or the heel's where it stands proud
        of the top (``neck_lift``) and reaches further.

        Raises:
            BodyGeometryError: For a board ending aslant with its frets: a
                frame would meet its one corner.
        """
        if not self.board_to_heel_end and (
            self.bass_scale_length is not None or self.fret_slant_angle != 0.0
        ):
            raise BodyGeometryError(
                "The neck pickup's frame needs a fretboard with a square end to "
                "lie against: end it at the heel (fretboard_end)."
            )
        board = outline.fretboard_end(
            outline.last_fret_position + self.board_end_extension()
        )
        return max(board, outline.heel_end_position) if self.neck_lift > 0.0 else board

    def _neck_frame_reach(self) -> float:
        """Return how far the neck pickup's frame reaches from the pickup's
        centre toward the neck, across the neck's width: a frame cut here
        its own, else half a bought ring (``body_neck_pickup_ring_width``).

        Raises:
            BodyGeometryError: For a ring no wider than the pickup's route.
        """
        style = FRAME_POINTS.get(self.body_pickup_frame)
        if style is None:
            reach = self.body_neck_pickup_ring_width / 2.0
            route = pickup_half_length("humbucker")
            if not math.isfinite(reach) or reach <= route:
                raise BodyGeometryError(
                    "body_neck_pickup_ring_width must be more than the pickup "
                    f"route's {2.0 * route:g} mm: measure the ring along the "
                    "strings."
                )
            return reach
        outline = frame_outline(
            self.body_neck_frame_points or style,
            frame_placing(
                0.0,
                self.bass_sign,
                0.0,
                pickup_stretch("humbucker", self.string_count),
                self.body_pickup_frame_direction == "bridge",
            ),
        )
        return -nearest_the_neck(outline, self.heel_width / 2.0)

    def _run_on_pocket(
        self,
        outline: NeckOutline,
        pocket: TracedCavity,
        pickup: TracedCavity,
        body_outline: tuple[Point2D, ...],
    ) -> TracedCavity:
        """Return the neck pocket run on ``ROUTE_LAP`` into the neck pickup's
        route: one pocket, its floor in the same plane.

        Raises:
            BodyGeometryError: For a heel that reaches into the route.
        """
        heel_end = outline.heel_end_position
        if pickup.min_x < heel_end:
            raise BodyGeometryError(
                f"The heel runs on {heel_end - pickup.min_x:.1f} mm into the neck "
                "pickup's route, its frame against the fretboard's end: end the "
                "fretboard at the heel (fretboard_end)."
            )
        end = pickup.min_x + ROUTE_LAP
        return replace(
            pocket,
            outline=self._neck_pocket_outline(outline, heel_end, body_outline, end),
            depth=pocket.depth - pocket.floor_slope * (end - heel_end),
        )

    def _stopping_the_neck(
        self, outline: NeckOutline, frames: tuple[PickupFrame, ...]
    ) -> tuple[PickupFrame, ...]:
        """Return the frames, the neck pickup's with a problem if it does not
        meet the neck's end (cut back round something there)."""
        end = self._neck_end_on_top(outline)

        def checked(frame: PickupFrame) -> PickupFrame:
            if frame.position != "neck" or frame.problem:
                return frame
            gap = nearest_the_neck(frame.plate.outline, self.heel_width / 2.0) - end
            if abs(gap) <= FRAME_STOP_TOLERANCE:
                return frame
            return replace(
                frame,
                problem=(
                    f"The neck pickup's frame ends {abs(gap):.1f} mm from the "
                    "fretboard's end, which it is to stop: it does not fit there "
                    "whole."
                ),
            )

        return tuple(checked(frame) for frame in frames)

    def _pickup_frames(
        self,
        pickups: Sequence[tuple[str, PickupType, float, float, TracedCavity | None]],
        body_outline: Sequence[Point2D],
        obstacles: Sequence[tuple[str, Sequence[Point2D]]],
    ) -> tuple[PickupFrame, ...]:
        """Return a frame round every humbucker (``body_pickup_frame``).

        ``pickups`` are (position, kind, centre X, angle, route). Each frame
        is its own drawing (``body_<position>_frame_points``) or the style's,
        laid out with its horns toward the neck or turned round
        (``body_pickup_frame_direction``; "auto" turns one round only where
        it does not fit and turned it does). It must lie on the body's flat
        top (``FRAME_EDGE_MARGIN`` in, or past the top edge's roundover),
        reach ``FRAME_MIN_BORDER`` past its opening and keep clear of
        ``obstacles``, the other pickups' routes and the frames before it.
        A style's frame that fits neither way is cut back where it must be
        (``fitted_frame``), the way that keeps the most of it; one that
        still does not fit, or a drawn one that does not, carries its
        ``problem`` (the body editor draws it to be mended; the build
        refuses it).

        Raises:
            BodyGeometryError: For an unknown style or a drawn frame of
                fewer than four points, or one not drawn points.
        """
        if self.body_pickup_frame == "none":
            return ()
        if self.body_pickup_frame not in FRAME_POINTS:
            raise BodyGeometryError(
                f"body_pickup_frame must be one of {', '.join(PICKUP_FRAME_STYLES)}."
            )
        drawn = {
            "neck": self.body_neck_frame_points,
            "middle": self.body_middle_frame_points,
            "bridge": self.body_bridge_frame_points,
        }
        strings = self.string_count
        bass_sign = self.bass_sign
        stretch = pickup_stretch("humbucker", strings)
        body = KeptRegion(
            body_outline,
            max(FRAME_EDGE_MARGIN, self.body_top_edge_radius + 1.0),
            inside=True,
        )
        # Every frame keeps out of these; each also out of the other
        # pickups' routes and the frames before it.
        common = frame_zones(obstacles)
        directions = {"neck": (False,), "bridge": (True,), "auto": (False, True)}[
            self.body_pickup_frame_direction
        ]
        frames: list[PickupFrame] = []
        for position, kind, centre_x, angle, route in pickups:
            if kind != "humbucker" or route is None:
                continue
            # One that stops the neck keeps the way its reach was measured.
            held = position == "neck" and self.pickup_stops_neck
            ways = directions[:1] if held else directions
            style = FRAME_POINTS[self.body_pickup_frame]
            points = drawn[position] or style
            if len(points) < 4:
                raise BodyGeometryError(
                    f"The {position} pickup's frame needs at least four points."
                )
            try:
                drawn_points(points)
            except GeometryException as error:
                raise BodyGeometryError(
                    f"The {position} pickup's frame: {error}"
                ) from error
            others = [
                *obstacles,
                *(
                    (f"the {other} pickup", other_route.outline)
                    for other, _, _, _, other_route in pickups
                    if other != position and other_route is not None
                ),
                *(
                    (f"the {frame.position} pickup's frame", frame.plate.outline)
                    for frame in frames
                ),
            ]
            (opening,) = pickup_openings(
                "humbucker", centre_x, bass_sign, angle, strings
            )
            cover = offset_polygon(opening, FRAME_MIN_BORDER, inward=False)
            screws = pickup_screws(
                "humbucker",
                centre_x,
                bass_sign,
                self.body_pickup_screw_spacing,
                angle,
                string_count=strings,
            )

            def placing(turned: bool, centre_x: float = centre_x) -> FramePlacing:
                return frame_placing(centre_x, bass_sign, angle, stretch, turned)

            def made(
                shape: Sequence[DrawnPoint],
                turned: bool,
                adjusted: bool = False,
                position: str = position,
            ) -> PickupFrame:
                frame = pickup_frame(
                    position,
                    shape,
                    placing(turned),
                    turned,
                    thickness=self.body_pickup_frame_thickness,
                    opening=opening,
                    height_screws=screws,
                )
                return replace(
                    frame,
                    problem=frame_problem(frame, body, others, cover),
                    adjusted=adjusted,
                )

            tried = [made(points, turned) for turned in ways[:1]]
            if tried[0].problem and len(ways) > 1:
                tried.append(made(points, True))
            frame = next((f for f in tried if f.problem is None), tried[0])
            if frame.problem and not drawn[position]:
                near = placing(False).origin
                zones = [
                    zone
                    for zone in (
                        *common,
                        *frame_zones(others[len(obstacles) :]),
                    )
                    if _near(zone.polygon, near, FRAME_REACH)
                ]
                fitted = [
                    made(
                        fitted_frame(style, placing(turned), body, zones),
                        turned,
                        adjusted=True,
                    )
                    for turned in ways
                ]
                fitting = [f for f in fitted if f.problem is None]
                # The way that keeps the most of it; else shown as cut back.
                frame = (
                    max(
                        fitting,
                        key=lambda f: (
                            round(outline_area(f.plate.outline)),
                            not f.turned,
                        ),
                    )
                    if fitting
                    else fitted[0]
                )
            frames.append(frame)
        return tuple(frames)

    def _pickguard(
        self,
        shape: BodyShapeSpec,
        heel_end: float,
        outline: tuple[Point2D, ...],
        pickups: list[TracedCavity],
        bridge_areas: list[tuple[Point2D, ...]],
        controls: ControlFeatures,
        neck_pocket: tuple[Point2D, ...],
        openings: list[tuple[str, tuple[Point2D, ...]]],
        truss_rod_access: tuple[Point2D, ...] = (),
        bridge_holes: Sequence[DrilledHole] = (),
        top_bevel: ContourCut | None = None,
        frames: Sequence[Sequence[Point2D]] = (),
    ) -> Pickguard | None:
        """Return the pickguard, or ``None`` without one (see ``body_pickguard``).

        Controls mounted in the guard (``body_controls`` "pickguard") bring
        it with them, ``body_pickguard`` or not, and must be under it: a
        drawn guard that does not cover them — a template's, drawn for its
        own rear cavities — gives way to the automatic guard, which is made
        round them. ``body_pickguard_style`` "sg_small" / "sg_batwing" draw
        the SG's own guards (``SG_PICKGUARDS``) where the shape has none
        drawn (once one is moved in the editor, the shape's is it); over a
        Tune-o-matic they take its posts (``bridge_holes``) through them
        rather than stepping round it. A drawn guard sits on the flat top:
        its points closer to the edge than a ``top_bevel`` reaches in are
        moved in off it, ``AROUND_GAP`` clear. Its edge meets the pickup
        ``frames`` on it or beside it, no wood showing between them
        (``pickguard.meeting_frames``).

        Raises:
            BodyGeometryError: For a guard that does not fit the body.
        """
        in_guard = self.body_controls == "pickguard"
        # Controls mounted in the guard bring it with them.
        if not self.body_pickguard and not in_guard:
            return None
        cavities = [c for c in controls.top_cavities if c.name == "Control cavity"]
        # The SG's own guards, drawn right-handed (the treble side at +Y),
        # unless the shape has a guard drawn (one moved in the editor).
        sg_guard = SG_PICKGUARDS.get(self.body_pickguard_style)
        drawn_guard = shape.pickguard_points or (
            tuple(
                (p[0], p[1] * -self.bass_sign)
                if len(p) == 2
                else (p[0], p[1] * -self.bass_sign, p[2])
                for p in sg_guard
            )
            if sg_guard is not None
            else ()
        )
        # Drawn over a Tune-o-matic (the batwing), its posts go through.
        over_bridge = sg_guard is not None and isinstance(
            self.body_bridge, TuneOMaticSpec
        )

        def guard_from(
            points: Sequence[Point2D],
            automatic: bool,
            corners: Sequence[bool] = (),
        ) -> Pickguard:
            return pickguard(
                points,
                automatic=automatic,
                corners=corners,
                thickness=self.body_pickguard_thickness,
                pickup_openings=openings,
                holes=[
                    *controls.holes,
                    *controls.guard_holes,
                    *(bridge_holes if over_bridge else ()),
                ],
                # A rear-mounted blade switch's slot, should the guard cover it.
                slots=(*controls.guard_slots, *controls.through_cavities),
                screw_clearance=SCREW_CLEARANCE,
                screw_spot_diameter=SCREW_SPOT_DIAMETER,
                screw_spot_depth=self.body_pickguard_thickness + SCREW_SPOT_DEPTH,
                frames=frames,
            )

        # Either way the truss rod's spoke wheel stays uncovered.
        if drawn_guard:
            # Drawn for one bridge; stepped round whichever is fitted. A
            # point kept where it was keeps its corner; the steps round
            # are rounded.
            points, marks = drawn_points(drawn_guard)
            placed = [Point2D(heel_end + p.x, p.y) for p in points]
            if top_bevel is not None:
                placed = [top_bevel.clear_of(p, AROUND_GAP) for p in placed]
            sharp = {p for p, mark in zip(placed, marks, strict=True) if mark}
            drawn = clear_of_truss_rod(
                tuple(placed)
                if over_bridge
                else clear_of_bridge(
                    placed,
                    bridge_areas,
                    [route.outline for route in pickups],
                ),
                truss_rod_access,
            )
            corners = [p in sharp for p in drawn] if sharp else []
            # Controls mounted in it must be under it; a guard drawn for
            # other controls (a template's) gives way to the automatic one,
            # made round them.
            if not in_guard:
                return guard_from(drawn, automatic=False, corners=corners)
            covering = guard_outline(drawn, corners)
            if all(
                point_in_polygon(p, covering)
                for cavity in cavities
                for p in cavity.outline
            ):
                return guard_from(drawn, automatic=False, corners=corners)
        automatic = automatic_pickguard_points(
            outline,
            heel_end,
            self.body_pickguard_margin,
            bridge_areas,
            cavities[0].outline if in_guard and cavities else None,
            [route.outline for route in pickups],
            neck_pocket,
            self.bass_sign,
            PICKGUARD_STYLES.get(
                self.body_pickguard_style, PICKGUARD_STYLES["stratocaster"]
            ),
        )
        return guard_from(
            clear_of_truss_rod(automatic, truss_rod_access), automatic=True
        )

    def fretboard_surface(self) -> FretboardSurface:
        """Return the fretboard's playing surface, a bound board's narrower.

        Raises:
            NeckGeometryError: For a binding outside 0 to
                ``MAX_FRETBOARD_BINDING``.
        """
        # A bound board is cut narrower by its binding each side.
        binding = self.fretboard_binding_width
        if not math.isfinite(binding) or not 0.0 <= binding <= MAX_FRETBOARD_BINDING:
            raise NeckGeometryError(
                "fretboard_binding_width must lie between 0 and "
                f"{MAX_FRETBOARD_BINDING:g} mm."
            )
        if binding > 0.0 and self.fretboard_one_piece:
            raise NeckGeometryError(
                "A one-piece neck has no fretboard of its own to bind: set "
                "fretboard_binding_width to 0."
            )
        return FretboardSurface(
            self.centre_scale,
            self.fret_count,
            self.nut_width - 2.0 * binding,
            self.final_fret_width - 2.0 * binding,
            self.fretboard_radius,
            self.fretboard_thickness,
            end_extension=self.board_end_extension(),
            profile_sample_count=self.profile_sample_count,
            skew=self.fret_skew,
            frets_per_octave=self.frets_per_octave,
            heel_flare=self.neck_outline().heel_flare,
        )

    def marker_frets(self) -> tuple[tuple[int, ...], tuple[int, ...]]:
        """Return the frets with one marker and with two, as cut.

        ``inlay_single_marker_frets`` (and the 1st with
        ``inlay_first_fret``) and ``_double_``, counted in semitones, each
        on the fret nearest that pitch (``FretCalculator.nearest_fret``:
        the fret itself on an ordinary neck); those past the last fret left
        out (the 24th-fret pair on a 22-fret neck, say), and one in a last
        space a spoke wheel's recess takes. A fret both lists
        reach takes the pair.
        """
        first = (1,) if self.inlay_first_fret else ()
        double = self._frets_at(self.inlay_double_marker_frets)
        single = tuple(
            fret
            for fret in self._frets_at((*self.inlay_single_marker_frets, *first))
            if fret not in double
        )
        return single, double

    def _frets_at(self, semitones: tuple[int, ...]) -> tuple[int, ...]:
        """Return the frets nearest these pitches, those on the neck, each
        once; not the last, whose space a spoke wheel's recess takes
        (``truss_rod_spoke_wheel`` "between_frets")."""
        taken = self.truss_rod_wheel_in_neck and not self.truss_rod_wheel_in_end
        last = self.fret_count - 1 if taken else self.fret_count
        frets = (
            FretCalculator.nearest_fret(step, self.frets_per_octave)
            for step in semitones
        )
        return tuple(dict.fromkeys(fret for fret in frets if 1 <= fret <= last))

    def marker_choice_frets(self) -> tuple[int, ...]:
        """Return the marker frets in the order ``inlay_runes``,
        ``inlay_vikings`` and ``inlay_mixed`` name their markers.

        Nut first, but the one ``inlay_first_fret`` adds last: turning it
        on or off moves no other fret's marker.
        """
        single, double = self.marker_frets()
        listed = self._frets_at(
            (*self.inlay_single_marker_frets, *self.inlay_double_marker_frets)
        )
        return tuple(
            sorted((*single, *double), key=lambda fret: (fret not in listed, fret))
        )

    def _nut_first(
        self, names: tuple[str, ...], default: tuple[str, ...]
    ) -> tuple[str, ...]:
        """Return marker names, given in ``marker_choice_frets``' order, nut
        first as ``InlayLayout`` takes them."""
        frets = self.marker_choice_frets()
        if list(frets) == sorted(frets):
            return names
        names = names or default
        chosen = {fret: names[i % len(names)] for i, fret in enumerate(frets)}
        # The names as given follow, past the last fret: checked, not cut.
        return (*(chosen[fret] for fret in sorted(frets)), *names)

    def inlay_design(self, surface: FretboardSurface | None = None) -> InlayLayout:
        """Return the fret markers (cheap: the web app's inlay editor uses it).

        Markers listed beyond the last fret (the 24th-fret pair on a
        22-fret neck, say) are simply not cut (``marker_frets``).
        """
        single, double = self.marker_frets()
        return InlayLayout(
            surface or self.fretboard_surface(),
            self.inlay_depth,
            single_marker_frets=single,
            double_marker_frets=double,
            style=self.inlay_style,
            dot_diameter=self.inlay_dot_diameter,
            block_length_fraction=self.inlay_block_length_fraction,
            block_edge_margin=self.inlay_block_edge_margin,
            bass_sign=self.bass_sign,
            # (Checked by the layout: a pair of numbers each.)
            custom_points=tuple(
                cast(DrawnPoint, tuple(point)) for point in self.inlay_points
            ),
            runes=self._nut_first(tuple(self.inlay_runes), DEFAULT_RUNES),
            vikings=self._nut_first(tuple(self.inlay_vikings), DEFAULT_VIKINGS),
            mixed=self._nut_first(tuple(self.inlay_mixed), DEFAULT_MIXED),
            imported=tuple(self.inlay_imported),
        )

    def _check_bridge_strings(self) -> None:
        """Reject a bridge made for another number of strings.

        A bridge kind takes only the string counts it is made for
        (``BRIDGE_MIN_STRINGS`` / ``BRIDGE_MAX_STRINGS``), and a bridge
        with a string count of its own must carry the instrument's.

        Raises:
            BodyGeometryError: When the bridge does not fit the strings.
        """
        bridge = self.body_bridge
        kind, strings = bridge.kind, self.string_count
        most = BRIDGE_MAX_STRINGS.get(kind)
        least = BRIDGE_MIN_STRINGS.get(kind)
        if (most is not None and strings > most) or (
            least is not None and strings < least
        ):
            made = (
                f"{least} to {most}"
                if least is not None and most is not None and least != most
                else f"{most if most is not None else least}"
            )
            raise BodyGeometryError(
                f"The {kind} bridge is made for {made} strings; use the "
                f"hardtail or single-string bridges for {strings}."
            )
        own = getattr(bridge, "string_count", strings)
        if own != strings:
            what = {
                "hardtail": f"hardtail has {own} string holes",
                "headless": f"headless bridge has {own} strings",
                "single_string": f"single-string bridges are {own} units",
            }.get(kind, f"{kind} bridge is set for {own} strings")
            raise BodyGeometryError(
                f"The {what}, but the instrument has {strings} strings."
            )

    def _bridge_pickup_clearance_offset(
        self,
        bridge: BridgeHardware,
        kind: PickupType,
        angle: float,
        bass_sign: float,
    ) -> float:
        """Return the least bridge pickup offset that clears the bridge.

        The offset is the route centre's distance ahead of the scale line.
        The route keeps ``body_bridge_pickup_clearance`` of wood ahead of
        everything the bridge cuts into or sets on the top — its routes, its
        plate (``footprint``) and the edges of its holes (a hardtail's
        baseplate screws, a Tune-o-matic's posts) — and the pickup's centre
        never passes the saddle line, where the strings leave the saddles.
        The route itself may reach on past that line toward a bridge set
        further back (up to a Kahler's plate).

        Args:
            bridge: The bridge's features, placed (and turned) on the body.
            kind: The bridge pickup's type.
            angle: The bridge pickup's slant in degrees.
            bass_sign: +1 when the bass side is +Y, -1 when it is -Y.

        Returns:
            The least offset in mm, or ``-inf`` without a bridge pickup.
        """
        # The route centred on the scale line's X = 0, so its points
        # measure how far it reaches toward the tail.
        route = pickup_route(
            kind,
            "Bridge pickup route",
            0.0,
            self.body_pickup_route_depth,
            bass_sign,
            angle,
            string_count=self.string_count,
        )
        if route is None:
            return -math.inf
        # Measured from the scale line, as the pickup is placed; a tilted
        # neck's bridge, moved off it, is measured where it stands.
        scale = self.centre_scale
        clearance = self.body_bridge_pickup_clearance
        # A route keeps its wood from the bridge's nearest route edge
        # wherever it is, as across the whole width.
        reach = max(point.x for point in route.outline)
        needed = [
            scale - cavity.min_x + reach + clearance
            for cavity in (*bridge.top_cavities, *bridge.through_cavities)
        ]
        # A plate on the top (a Kahler's, a headless unit's) is kept
        # clear of as its routes are.
        if bridge.footprint:
            front = min(point.x for point in bridge.footprint)
            needed.append(scale - front + reach + clearance)
        # A hole only meets the part of the route across from it: a
        # hardtail's screws, or a Tune-o-matic's posts turned with a fan,
        # are measured against the route between their own Ys.
        for hole in bridge.holes:
            keep_out = hole.diameter / 2.0 + clearance
            across = _reach_between(
                route.outline, hole.center_y - keep_out, hole.center_y + keep_out
            )
            needed.append(scale - (hole.center_x - keep_out) + across)
        # The strings end at the saddle line: the pickup's centre (its pole
        # pieces' middle, on the centreline, where a fan's saddle line
        # crosses at the scale) stays ahead of it.
        needed.append(0.0)
        return max(needed)

    def _jack(
        self,
        outline: tuple[Point2D, ...],
        aim: Point2D,
        direction_degrees: float,
        controls: ControlFeatures,
        inset: float | None = None,
    ) -> tuple[JackHole | None, TracedCavity | None]:
        """Return the output jack's bore and a Strat style or oval jack's cavity.

        Neither with the jack on the control plate or in the top
        (``body_jack`` "plate", "top": the controls place it).

        The bore's line runs through ``aim`` along the shape's direction; it
        starts where that line enters the body (the crossing of the outline
        nearest ``aim``), so it sits on the edge of whatever body is drawn,
        and runs on into the control cavity (see ``body_jack``). A Strat
        style or oval cavity sits ``inset`` in along the line (the shape's
        ``jack_inset``), or just in from the edge; where its bore's line
        misses the control cavity, the bore turns to the cavity's nearest
        point.

        Raises:
            BodyGeometryError: For an unknown ``body_jack``.
        """
        if self.body_jack not in ("side", "cup", "strat", "oval", "plate", "top"):
            raise BodyGeometryError(
                f"Unknown jack {self.body_jack!r}: choose side, cup, strat, oval, "
                "plate or top."
            )
        if self.body_jack in ("plate", "top"):
            return None, None
        radians = math.radians(direction_degrees)
        ux, uy = math.cos(radians), math.sin(radians)

        def along(origin: Point2D, distance: float) -> Point2D:
            return Point2D(origin.x + ux * distance, origin.y + uy * distance)

        entries = [
            t
            for t in _line_crossings(aim, ux, uy, outline)
            if point_in_polygon(along(aim, t + 0.5), outline)
            and not point_in_polygon(along(aim, t - 0.5), outline)
        ]
        start = along(aim, min(entries, key=abs)) if entries else aim
        cavity: TracedCavity | None = None
        if self.body_jack == "strat":
            radius = JACK_STRAT_DIAMETER / 2.0
            centre = along(start, radius + JACK_STRAT_WALL if inset is None else inset)
            cavity = TracedCavity(
                "Jack cavity",
                tuple(
                    Point2D(
                        centre.x + radius * math.cos(2.0 * math.pi * k / 32),
                        centre.y + radius * math.sin(2.0 * math.pi * k / 32),
                    )
                    for k in range(32)
                ),
                JACK_STRAT_DEPTH,
            )
            start = centre
        elif self.body_jack == "oval":
            # Its edge tip's end JACK_STRAT_WALL in from the edge: the tips'
            # centres lie either side of its middle, half their distance.
            toward_edge = sum(_jack_oval_tip_reaches()) / 2.0 + JACK_OVAL_TIPS[0]
            centre = along(
                start, toward_edge + JACK_STRAT_WALL if inset is None else inset
            )
            cavity = TracedCavity(
                "Jack cavity", _jack_oval_points(centre, ux, uy), JACK_STRAT_DEPTH
            )
            start = centre
        depth = self.body_jack_depth
        if depth is None:
            depth = JACK_DEFAULT_DEPTH
            # The rear control cavity, or a Tele plate's cavity in the top.
            target = controls.control_cavity
            targets = (
                [target.cavity.outline]
                if target is not None
                else [
                    top.outline
                    for top in controls.top_cavities
                    if top.name == "Control cavity"
                ]
            )
            hits = [
                t
                for polygon in targets
                for t in _line_crossings(start, ux, uy, polygon)
                if t > 0.0
            ]
            if hits:
                depth = min(hits) + JACK_CAVITY_OVERRUN
            elif cavity is not None and targets:
                # A Strat style jack inside the body: wired straight to
                # the cavity's nearest point, the line through the plate
                # being the plug's.
                nearest = min(
                    (point for polygon in targets for point in polygon),
                    key=lambda point: math.hypot(point.x - start.x, point.y - start.y),
                )
                direction_degrees = math.degrees(
                    math.atan2(nearest.y - start.y, nearest.x - start.x)
                )
                depth = (
                    math.hypot(nearest.x - start.x, nearest.y - start.y)
                    + JACK_CAVITY_OVERRUN
                )
        cup = self.body_jack == "cup"
        if cup:
            depth = max(depth, JACK_CUP_DEPTH + 5.0)
        return (
            JackHole(
                start.x,
                start.y,
                direction_degrees,
                diameter=self.body_jack_diameter,
                depth=depth,
                cup_diameter=JACK_CUP_DIAMETER if cup else 0.0,
                cup_depth=JACK_CUP_DEPTH if cup else 0.0,
            ),
            cavity,
        )

    def _strap_guide(
        self,
        shape: BodyShapeSpec,
        heel_end: float,
        outline: Sequence[Point2D],
        room: Callable[[tuple[Point2D, ...]], bool],
    ) -> FlameStrapGuide:
        """Return the flame strap guide where the shape places it.

        Where its ``strap_guide_offset``, ``strap_guide_y`` and
        ``strap_guide_angle_degrees`` say; with any of them empty, at the
        first spot on the strap's way from its button at the tail
        (``_strap_guide_spot``) that ``room`` takes (see
        ``_strap_guide_room``).
        """
        x = shape.strap_guide_offset
        y = shape.strap_guide_y
        angle = shape.strap_guide_angle_degrees
        # The three are one place: with any of them empty, the guide is
        # placed afresh.
        if x is None or y is None or angle is None:
            x, y, angle = self._strap_guide_spot(heel_end, outline, room)
        return self._flame_strap_guide(Point2D(heel_end + x, y), angle)

    def _flame_strap_guide(self, centre: Point2D, angle: float) -> FlameStrapGuide:
        """Return the strap guide of this build's sizes at ``centre``."""
        return FlameStrapGuide(
            centre,
            angle,
            strap_width=self.body_strap_width,
            gap=self.body_strap_guide_gap,
            thickness=self.body_strap_guide_thickness,
            screw_diameter=self.body_strap_guide_screw_diameter,
            screw_depth=self.body_strap_guide_screw_depth,
        )

    def _strap_guide_room(
        self,
        outline: Sequence[Point2D],
        obstacles: Sequence[tuple[Point2D, ...]],
    ) -> Callable[[tuple[Point2D, ...]], bool]:
        """Return whether a strap guide's plate fits on the back.

        It must lie in the body ``outline`` with the flat back
        ``BodySolid`` asks for past the back edge's roundover or binding,
        and meet none of the ``obstacles``. The test is quick, for trying
        spot after spot: inside tests on the outline's rows, and only the
        edges near the plate measured.
        """
        wall = (
            max(self.body_back_edge_radius, self.body_back_binding_width)
            + NECK_PLATE_EDGE_WALL
        )
        inside = PolygonIndex.of(outline)
        edges = list(zip(outline, (*outline[1:], outline[0]), strict=True))

        def fits(points: tuple[Point2D, ...]) -> bool:
            if not all(inside.holds(point) for point in points):
                return False
            if any(outlines_overlap(points, other) for other in obstacles):
                return False
            low_x = min(point.x for point in points) - wall
            high_x = max(point.x for point in points) + wall
            low_y = min(point.y for point in points) - wall
            high_y = max(point.y for point in points) + wall
            near = [
                (a, b)
                for a, b in edges
                if max(a.x, b.x) >= low_x
                and min(a.x, b.x) <= high_x
                and max(a.y, b.y) >= low_y
                and min(a.y, b.y) <= high_y
            ]
            return all(
                segment_distance(point, a, b) >= wall
                for point in points
                for a, b in near
            )

        return fits

    def _strap_guide_spot(
        self,
        heel_end: float,
        outline: Sequence[Point2D],
        room: Callable[[tuple[Point2D, ...]], bool],
    ) -> tuple[float, float, float]:
        """Return where an unplaced strap guide goes: (X from the heel end,
        Y, its bar's angle), on the strap's own way from its button.

        The strap hangs from its usual button, in the middle of the tail
        (the picking hand's side), and runs from it over the back toward
        the bass edge; the guide holds it down there and turns it nearly
        straight up over the edge, on to the player's back. The guide goes
        on the strap's way from the button (at each of
        ``STRAP_GUIDE_STRAP_ANGLES`` in turn), as near where it leaves the
        bass edge as there is room: the spots from that edge back toward
        the button, ``STRAP_GUIDE_EDGE_STEP`` apart and no nearer it than
        ``STRAP_GUIDE_BUTTON_CLEAR``; its bar square to the way the strap
        leaves it (each of ``STRAP_GUIDE_EXIT_ANGLES`` in turn). The first
        that ``room`` takes.

        Raises:
            BodyGeometryError: If no spot fits.
        """
        edges = list(zip(outline, (*outline[1:], outline[0]), strict=True))
        # The button: where the tail crosses the centreline.
        crossings = [
            a.x + (b.x - a.x) * (0.0 - a.y) / (b.y - a.y)
            for a, b in edges
            if (a.y - 0.0) * (b.y - 0.0) <= 0.0 and a.y != b.y
        ]
        if not crossings:
            raise BodyGeometryError(
                "The body has no tail on its centreline for the strap's button: "
                "place the strap guide in the body editor."
            )
        button = Point2D(max(crossings), 0.0)

        def toward_bass(angle: float) -> float:
            # The direction ``angle`` degrees from the neck's axis toward
            # the bass side, toward the neck, in radians.
            return math.radians(180.0 - angle * self.bass_sign)

        def leaves(dx: float, dy: float) -> float | None:
            # How far along (dx, dy) from the button the strap leaves the
            # back: the outline's first crossing past the button's own.
            nearest = None
            for a, b in edges:
                ex, ey = b.x - a.x, b.y - a.y
                den = dx * ey - dy * ex
                if abs(den) < 1e-12:
                    continue
                t = ((a.x - button.x) * ey - (a.y - button.y) * ex) / den
                u = ((a.x - button.x) * dy - (a.y - button.y) * dx) / den
                if t > 1.0 and 0.0 <= u <= 1.0 and (nearest is None or t < nearest):
                    nearest = t
            return nearest

        for exit_angle in STRAP_GUIDE_EXIT_ANGLES:
            # Square to the strap leaving it, between -90 and 90 degrees.
            exit_way = math.degrees(toward_bass(exit_angle))
            bar = round((exit_way - 90.0 + 90.0) % 180.0 - 90.0, 1)
            for strap_angle in STRAP_GUIDE_STRAP_ANGLES:
                way = toward_bass(strap_angle)
                dx, dy = math.cos(way), math.sin(way)
                reach = leaves(dx, dy)
                if reach is None:
                    continue
                distance = reach - STRAP_GUIDE_EDGE_STEP
                while distance >= STRAP_GUIDE_BUTTON_CLEAR:
                    spot = (
                        round(button.x + dx * distance - heel_end, 1),
                        round(button.y + dy * distance, 1),
                        bar,
                    )
                    guide = self._flame_strap_guide(
                        Point2D(heel_end + spot[0], spot[1]), spot[2]
                    )
                    if room(guide.outline):
                        return spot
                    distance -= STRAP_GUIDE_EDGE_STEP
        raise BodyGeometryError(
            "There is no room for the strap guide on the strap's way from its "
            "button: place it in the body editor."
        )

    def _battery_box(self, shape: BodyShapeSpec, heel_end: float) -> ControlFeatures:
        """Return the battery box where ``shape`` places it."""
        return battery_features(
            shape,
            heel_end,
            length=self.body_battery_cavity_length,
            width=self.body_battery_cavity_width,
            depth=self.body_battery_cavity_depth,
            cover_margin=self.body_battery_cover_margin,
            cover_depth=self.body_cover_recess_depth,
            count=self.body_battery_count,
        )

    def _pickup_screw_spots(
        self, *pickups: tuple[PickupType, float, float]
    ) -> tuple[DrilledHole, ...]:
        """Return the pickups' height-screw recesses as holes, for checking."""
        depth = self.body_pickup_route_depth + self.body_pickup_screw_recess_extra_depth
        return tuple(
            DrilledHole(
                "Pickup screw recess",
                x,
                y,
                self.body_pickup_screw_recess_diameter,
                depth,
            )
            for kind, centre_x, angle in pickups
            for _, x, y in pickup_screws(
                kind,
                centre_x,
                self.bass_sign,
                self.body_pickup_screw_spacing,
                angle,
                string_count=self.string_count,
            )
        )

    def _controls_clear(
        self,
        controls: ControlFeatures,
        top_cavities: tuple[Cavity, ...],
        covers: tuple[tuple[Point2D, ...], ...],
    ) -> bool:
        """Whether the controls' rear cavities keep wood under the top routes
        and their covers off ``covers``, as the body checks them."""
        for rear in (controls.control_cavity, controls.switch_cavity):
            if rear is None:
                continue
            for pocket in rear.pockets:
                if any(
                    pocket.depth + top.depth >= self.body_thickness
                    and outlines_overlap(pocket.outline, top.outline)
                    for top in top_cavities
                ):
                    return False
            if any(outlines_overlap(rear.cover_recess.outline, c) for c in covers):
                return False
        return True

    def _battery_fits(
        self,
        battery: ControlFeatures,
        controls: ControlFeatures,
        obstacles: _BatteryObstacles,
    ) -> bool:
        """Whether a battery box sits clear of the controls and everything
        else, as the body checks it: its cover in the body and off every
        other cover, its pockets keeping wood under the top routes (the
        controls' own too), and no hole opening into it."""
        box = battery.battery_cavity
        if box is None:
            return True
        cover = box.cover_recess.outline
        covers = (
            *obstacles.covers,
            *(
                rear.cover_recess.outline
                for rear in (controls.control_cavity, controls.switch_cavity)
                if rear is not None
            ),
        )
        if any(outlines_overlap(cover, other) for other in covers):
            return False
        for pocket in box.pockets:
            for top in (*obstacles.top_cavities, *controls.top_cavities):
                if pocket.depth + top.depth >= self.body_thickness and (
                    outlines_overlap(pocket.outline, top.outline)
                ):
                    return False
        for hole in (*obstacles.holes, *controls.holes, *obstacles.rear_holes):
            from_back = hole in obstacles.rear_holes
            for pocket in (box.cavity, box.cover_recess):
                if not from_back and hole.depth + pocket.depth < self.body_thickness:
                    continue
                if point_in_polygon(hole.center, pocket.outline) or (
                    distance_to_boundary(hole.center, pocket.outline)
                    < hole.diameter / 2.0
                ):
                    return False
        # Last, as the dearest: the cover and its screws in the body.
        return all(
            point_in_polygon(point, obstacles.outline)
            for point in (*cover, *(mark.center for mark in battery.back_marks))
        )

    def _moved_battery(
        self,
        shape: BodyShapeSpec,
        heel_end: float,
        controls: ControlFeatures,
        obstacles: _BatteryObstacles,
    ) -> ControlFeatures | None:
        """Return the battery box moved the least that clears ``controls``
        and the other features, or ``None`` if nowhere in the body does.

        First it slides out from where the shape puts it, nearest places
        first, in ``BATTERY_SHIFT_STEP`` steps every 15 degrees up to
        ``BATTERY_SHIFT``, turned a little too (``BATTERY_TURNS``, each
        degree counted as ``BATTERY_TURN_COST`` mm of sliding). Where
        nothing near clears (a narrow wing full of controls), the whole
        body is searched on a ``BATTERY_GRID`` mm grid, nearest first, the
        box laid at every 45 degrees.
        """
        steps = int(BATTERY_SHIFT / BATTERY_SHIFT_STEP)
        rings = [(0.0, 0.0)] + [
            (
                step * BATTERY_SHIFT_STEP * math.cos(math.radians(bearing)),
                step * BATTERY_SHIFT_STEP * math.sin(math.radians(bearing)),
            )
            for step in range(1, steps + 1)
            for bearing in range(0, 360, 15)
        ]
        near = sorted(
            (
                (math.hypot(dx, dy) + abs(turn) * BATTERY_TURN_COST, dx, dy, turn)
                for dx, dy in rings
                for turn in BATTERY_TURNS
            ),
            key=lambda candidate: candidate[0],
        )

        outline = obstacles.outline
        # The box's narrow side's half-width with its cover: a centre
        # nearer the edge than that never fits, whichever way it lies.
        reach = (
            self.body_battery_cavity_width + 2.0 * self.body_battery_cover_margin
        ) / 2.0
        here = (heel_end + shape.battery_offset, shape.battery_y)
        roomy: dict[tuple[float, float], bool] = {}

        def room(dx: float, dy: float) -> bool:
            if (dx, dy) not in roomy:
                centre = Point2D(here[0] + dx, here[1] + dy)
                roomy[dx, dy] = point_in_polygon(centre, outline) and (
                    distance_to_boundary(centre, outline) >= reach
                )
            return roomy[dx, dy]

        def tried(dx: float, dy: float, angle: float) -> ControlFeatures | None:
            if not room(dx, dy):
                return None
            moved = replace(
                shape,
                battery_offset=shape.battery_offset + dx,
                battery_y=shape.battery_y + dy,
                battery_angle_degrees=angle,
            )
            battery = self._battery_box(moved, heel_end)
            return battery if self._battery_fits(battery, controls, obstacles) else None

        for _, dx, dy, turn in near:
            found = tried(dx, dy, shape.battery_angle_degrees + turn)
            if found is not None:
                return found
        # Nowhere near: anywhere in the body, nearest first.
        xs = [point.x for point in outline]
        ys = [point.y for point in outline]
        grid = [
            (x, y)
            for x in _frange(min(xs), max(xs), BATTERY_GRID)
            for y in _frange(min(ys), max(ys), BATTERY_GRID)
        ]
        grid.sort(key=lambda point: math.dist(point, here))
        for x, y in grid:
            for angle in (0.0, 45.0, 90.0, 135.0):
                found = tried(x - here[0], y - here[1], angle)
                if found is not None:
                    return found
        return None

    def _placed_controls(
        self,
        shape: BodyShapeSpec,
        heel_end: float,
        outline: tuple[Point2D, ...],
        top_cavities: tuple[Cavity, ...],
        other_covers: tuple[tuple[Point2D, ...], ...] = (),
    ) -> ControlFeatures:
        """Return the electronics layout, moved clear of the top routes.

        A generated rear cavity (``GENERATED_REAR_LAYOUTS``) sits where the
        shape's pots put it. Where it would rout into a deep top route over
        it (a Floyd Rose's fine-tuner recess, a pickup), leaving no wood
        between the two floors, the whole layout — cavity, cover and pots —
        moves to the nearest place, out from the centreline and along the
        neck by up to ``CONTROL_CLEARANCE_SHIFT`` in 1 mm steps, that clears
        them with its cover in the body, off ``other_covers`` (the
        bridge's spring-cavity cover, the battery box's) and far enough in
        for the back's roundover not to lower its rim (a Stratocaster's
        controls from the back, off its tremolo's cover). The drawn almond
        keeps its place;
        if nothing clears, the layout stays put and the body's own check
        reports it.
        """
        pots = shape.pot_offsets
        side = 1.0 if sum(y for _, y in pots) >= 0.0 else -1.0

        def build(dx: float, dy: float, turn: float = 0.0) -> ControlFeatures:
            moved = shape
            if dx or dy or turn:
                moved = replace(
                    shape,
                    pot_offsets=tuple((x + dx, y + side * dy) for x, y in pots),
                    pickguard_controls=tuple(
                        (x + dx, y + side * dy) for x, y in shape.pickguard_controls
                    ),
                    pickguard_cavity_points=tuple(
                        (x + dx, y + side * dy)
                        for x, y in shape.pickguard_cavity_points
                    ),
                    rear_pots=tuple(
                        (x + dx, y + side * dy) for x, y in shape.rear_pots
                    ),
                    control_angle_degrees=shape.control_angle_degrees + turn,
                )
            return control_features(
                self.body_controls,
                moved,
                heel_end,
                thickness=self.body_thickness,
                top_wall=self.body_rear_cavity_top_wall,
                cover_depth=self.body_cover_recess_depth,
                pot_hole_diameter=self.body_pot_shaft_hole_diameter,
                switch_hole_diameter=self.switch_shaft_hole_diameter,
                # One pickup needs no selector beside a single volume pot.
                switch=sum(kind != "none" for kind in self.pickup_types()) > 1,
                plate_jack=self.body_jack == "plate",
                top_jack=(
                    Point2D(heel_end + shape.jack_offset, shape.jack_y)
                    if self.body_jack == "top"
                    else None
                ),
            )

        # How far in from the edge the back's roundover lowers a rim no
        # more than the body allows (rim_drop's EDGE_RIM_TOLERANCE): a
        # moved cover keeps that in, the edges near it found on a grid.
        radius, tolerance = self.body_back_edge_radius, EDGE_RIM_TOLERANCE
        keep = (
            radius - math.sqrt(2.0 * radius * tolerance - tolerance**2)
            if radius > tolerance
            else 0.0
        )
        edges = EdgeGrid(outline, max(2.0 * keep, 1.0))

        def clear(controls: ControlFeatures) -> bool:
            rear = controls.control_cavity
            if rear is None:
                return True
            # The other covers first: the quickest to ask, and where most
            # places are refused; the cover on the body, as the body asks.
            return (
                not any(
                    outlines_overlap(rear.cover_recess.outline, cover)
                    for cover in other_covers
                )
                and all(point_in_polygon(p, outline) for p in rear.cover_recess.outline)
                and not any(
                    rear.cavity.depth + top.depth >= self.body_thickness
                    and outlines_overlap(rear.cavity.outline, top.outline)
                    for top in top_cavities
                )
                and not (
                    keep > 0.0
                    and any(edges.within(p, keep) for p in rear.cover_recess.outline)
                )
            )

        controls = build(0.0, 0.0)
        if self.body_controls == "pickguard":
            # Drawn as on the original, they stay where they are drawn.
            if shape.pickguard_controls:
                return controls
            return self._guard_controls_placed(build, outline, top_cavities)
        if self.body_controls not in GENERATED_REAR_LAYOUTS or clear(controls):
            return controls
        reach = int(CONTROL_CLEARANCE_SHIFT)
        shifts = sorted(
            (
                (float(dx), float(dy))
                for dx in range(-reach, reach + 1)
                for dy in range(reach + 1)
                if 0 < math.hypot(dx, dy) <= reach
            ),
            key=lambda shift: (math.hypot(*shift), -shift[1]),
        )
        candidates = [(dx, dy, 0.0) for dx, dy in shifts]
        if self.body_controls == "strat_rear":
            # A Stratocaster's knobs turned too where moving them is not
            # enough: from the back they are off its tremolo's cover, in
            # the band between it and the roundover. The least turn first,
            # then the least move, in 2 mm steps.
            candidates += sorted(
                (
                    (float(dx), float(dy), float(turn))
                    for turn in REAR_STRAT_TURNS
                    for dx in range(-reach, reach + 1, 2)
                    for dy in range(0, reach + 1, 2)
                    if math.hypot(dx, dy) <= reach
                ),
                key=lambda c: (abs(c[2]), math.hypot(c[0], c[1]), -c[1]),
            )
        for dx, dy, turn in candidates:
            moved = build(dx, dy, turn)
            rear = moved.control_cavity
            if (
                clear(moved)
                and rear is not None
                and all(point_in_polygon(p, outline) for p in rear.cover_recess.outline)
            ):
                return moved
        return controls

    def _guard_controls_placed(
        self,
        build: Callable[[float, float, float], ControlFeatures],
        outline: tuple[Point2D, ...],
        top_cavities: tuple[Cavity, ...],
    ) -> ControlFeatures:
        """Return pickguard-mounted controls moved where a guard covers them.

        Their cavity, routed from the top, must lie
        ``body_pickguard_margin`` + ``PICKGUARD_CONTROL_LAP`` in from the
        edge, so the guard (that far in) covers it with a lap, and
        ``PICKGUARD_CONTROL_GAP`` clear of the neck pocket, the pickups and
        the bridge's routes. Where the shape's pots put it does not do, the
        controls move to the nearest place that does, along the neck and
        across it by up to ``PICKGUARD_CONTROL_SHIFT`` in 4 mm steps —
        turned by ``PICKGUARD_CONTROL_TURNS`` too where they do not fit
        square (along a Jackson RR's wing); if nothing does, they stay put
        and the body's own check reports it.
        """
        room = self.body_pickguard_margin + PICKGUARD_CONTROL_LAP
        gap = PICKGUARD_CONTROL_GAP
        # Each route's box, the gap wider all round (quick, and on the
        # safe side).
        routes = []
        for top in top_cavities:
            xs = [p.x for p in top.outline]
            ys = [p.y for p in top.outline]
            routes.append(
                (
                    Point2D(min(xs) - gap, min(ys) - gap),
                    Point2D(max(xs) + gap, min(ys) - gap),
                    Point2D(max(xs) + gap, max(ys) + gap),
                    Point2D(min(xs) - gap, max(ys) + gap),
                )
            )

        def fits(controls: ControlFeatures) -> bool:
            cavity = next(
                c for c in controls.top_cavities if c.name == "Control cavity"
            )
            points = cavity.outline
            cx = sum(p.x for p in points) / len(points)
            cy = sum(p.y for p in points) / len(points)
            # The ends first: they are the likeliest to stick out.
            ordered = sorted(points, key=lambda p: -math.hypot(p.x - cx, p.y - cy))
            return not any(outlines_overlap(points, r) for r in routes) and all(
                point_in_polygon(p, outline)
                and distance_to_boundary(p, outline) >= room
                for p in ordered
            )

        controls = build(0.0, 0.0, 0.0)
        if fits(controls):
            return controls
        reach = int(PICKGUARD_CONTROL_SHIFT)
        shifts = sorted(
            (
                (float(dx), float(dy))
                for dx in range(-reach, reach + 1, 4)
                for dy in range(-reach, reach + 1, 4)
                if math.hypot(dx, dy) <= reach
            ),
            key=lambda shift: math.hypot(*shift),
        )
        for turn in PICKGUARD_CONTROL_TURNS:
            for dx, dy in shifts:
                moved = build(dx, dy, turn)
                if fits(moved):
                    return moved
        return controls

    def _heel_relief(
        self,
        shape: BodyShapeSpec,
        outline: tuple[Point2D, ...],
        heel_end: float,
        pocket: TracedCavity,
        plate: tuple[Point2D, ...] = (),
        *,
        check: bool = True,
    ) -> tuple[HeelRelief | None, str]:
        """Return the heel relief (``body_heel_relief``), or ``None``, and
        why its chosen line could not be laid out ("" when it could).

        It runs in from the body's edge at the neck end to a line, on the
        treble side only (``_treble_side``; a neck plate tilted on a bevel
        round the heel takes it across the neck, ``NECK_PLATE_RELIEF_GAP``
        past the plate's bass edge): the
        shape's ``heel_relief_points`` when drawn, else a U round the heel,
        from the centreline ``body_heel_relief_reach`` behind the heel end
        forward along both sides that far out from the neck pocket, each
        to where it first leaves the body (the cutaway's or the horn's
        edge beside the neck). With ``body_heel_relief_line="corner"`` the
        line is instead straight, slanting at 45 degrees across the heel's
        treble corner (clear of a neck plate, its outline ``plate``), from
        edge to edge: the relief is the corner of the back beyond it. A ``"notch"`` is a
        flat step, a ``"contour"`` a ramp and a ``"bevel"`` a flat slope:
        round the heel (a plate may sit on it, so it is laid out without
        one) its full depth at the body's edge on the centreline and at the
        face at the line's furthest point behind the heel end; across the
        corner its full depth at the corner of the body furthest out and at
        the face along the line. A bevel a plate tilts on is laid out round
        the heel whatever its line, so it takes the plate; with ``"corner"``
        it slopes toward the treble corner all the same (Ibanez's Tilt
        Joint). A corner line that cannot be laid out
        (``_corner_relief_line``) is refused when ``check``ing (the build);
        the body editor gets the U and the reason.

        Raises:
            BodyGeometryError: For a depth or reach that is not finite and
                positive, a corner line that
                cannot be laid out (when checking), a line wholly on the bass
                side, a bevel's line that does not run on behind the body's
                edge, or a line that does not run inside the body.
        """
        if self.fitted_heel_relief == "none":
            return None, ""
        for label, value in (
            ("depth", self.body_heel_relief_depth),
            ("reach", self.body_heel_relief_reach),
        ):
            if not math.isfinite(value) or value <= 0.0:
                raise BodyGeometryError(f"Heel relief {label} must be positive.")
        problem = ""
        drawn: list[Point2D] = []
        corners: tuple[bool, ...] = ()
        # A bevel a neck plate tilts on is laid out round the heel (the U)
        # whatever its line, so it takes the plate; "corner" tilts it toward
        # the treble corner (Ibanez's Tilt Joint).
        carries_plate = (
            self.fitted_heel_relief == "bevel" and self.fitted_neck_plate != "ferrules"
        )
        if shape.heel_relief_points:
            points, corners = drawn_points(shape.heel_relief_points)
            drawn = [Point2D(heel_end + p.x, p.y) for p in points]
        elif self.body_heel_relief_line == "corner" and not carries_plate:
            drawn, problem = self._corner_relief_line(outline, plate, heel_end)
            if problem and check:
                raise BodyGeometryError(problem)
        elif self.body_heel_relief_line == "pocket":
            drawn = self._pocket_relief_line(outline, pocket)
        if not drawn:
            reach = self.body_heel_relief_reach
            side = max(abs(point.y) for point in pocket.outline) + reach

            def leaves(y: float) -> float:
                # Walking toward the nut along y from behind the heel, the
                # first point out of the body.
                x = heel_end + reach * 0.75
                while x > heel_end - 400.0 and point_in_polygon(Point2D(x, y), outline):
                    x -= 1.0
                return x

            ends = {sign: leaves(sign * side) for sign in (1.0, -1.0)}
            drawn = [
                Point2D(ends[1.0], side),
                *((Point2D(heel_end, side),) if ends[1.0] < heel_end else ()),
                Point2D(heel_end + reach * 0.75, side * 0.7),
                Point2D(heel_end + reach, 0.0),
                Point2D(heel_end + reach * 0.75, -side * 0.7),
                *((Point2D(heel_end, -side),) if ends[-1.0] < heel_end else ()),
                Point2D(ends[-1.0], -side),
            ]
        # Out past the heel on the treble side only. Round the heel, by the
        # pocket or drawn, it takes in the whole heel, to the pocket's bass
        # wall; a neck plate tilted on a bevel takes it to
        # NECK_PLATE_RELIEF_GAP past the plate's bass edge, so the plate
        # sits wholly on its slope; across the treble corner it stops at
        # the centreline.
        if carries_plate:
            beyond = self.body_neck_plate_width / 2.0 + NECK_PLATE_RELIEF_GAP
        elif shape.heel_relief_points or self.body_heel_relief_line != "corner":
            beyond = max(point.y * self.bass_sign for point in pocket.outline)
        else:
            beyond = 0.0
        line = self._treble_side(
            open_catmull_rom(drawn, CONTOUR_LINE_SAMPLES, corners),
            outline,
            heel_end,
            beyond,
        )
        if not line:
            raise BodyGeometryError(
                "The heel relief's line lies wholly on the bass side: the "
                "relief is cut on the treble side only; draw its line there "
                "in the body editor."
            )
        if self.fitted_heel_relief != "bevel":
            return (
                HeelRelief.between(
                    "Heel relief",
                    outline,
                    line,
                    self.body_heel_relief_depth,
                    "flat" if self.fitted_heel_relief == "notch" else "ramp",
                ),
                problem,
            )
        if self.body_heel_relief_line == "corner":
            # Across the corner: at the face along the line (its innermost
            # point), its full depth at the corner of the body furthest out.
            axis = self._corner_out()
            relief = HeelRelief.between(
                "Heel relief",
                outline,
                line,
                self.body_heel_relief_depth,
                "plane",
                (1.0, 0.0),
                axis,
            )
            face = min(relief.along_plane(point) for point in relief.line)
            deep = max(relief.along_plane(point) for point in relief.edge)
            return replace(relief, plane=(deep, face)), problem
        # Round the heel: its full depth at the body's edge on the
        # centreline, and up to the face at the line's furthest point
        # behind the heel; with no plate on it, its sides slope up to the
        # face too.
        deep = self._neck_end_edge(outline, heel_end)
        face = max(point.x for point in line)
        if face <= deep + 1.0:
            raise BodyGeometryError(
                "The heel bevel's line must run on behind the body's edge at "
                "the neck end."
            )
        return (
            HeelRelief.between(
                "Heel relief",
                outline,
                line,
                self.body_heel_relief_depth,
                "plane",
                (deep, face),
                side_run=0.0 if carries_plate else HEEL_BEVEL_SIDE_RUN,
            ),
            problem,
        )

    def _pocket_relief_line(
        self, outline: tuple[Point2D, ...], pocket: TracedCavity
    ) -> list[Point2D]:
        """Return a heel relief's line by the neck pocket.

        The pocket's outline offset ``body_heel_relief_reach`` outward, its
        corners rounded about the pocket's: along its sides and round its
        tail end, from where it first leaves the body on one side to where
        it does on the other (each end its first point out of the body).
        """
        reach = self.body_heel_relief_reach
        corners = list(pocket.outline)
        area = sum(
            a.x * b.y - b.x * a.y
            for a, b in zip(corners, (*corners[1:], corners[0]), strict=True)
        )
        if area < 0.0:
            corners.reverse()
        # Counter-clockwise, each edge's outward normal is to its right;
        # round each corner from one edge's normal to the next's.
        ring: list[Point2D] = []
        count = len(corners)
        for index, here in enumerate(corners):
            before, after = corners[index - 1], corners[(index + 1) % count]
            start = math.atan2(-(here.x - before.x), here.y - before.y)
            end = math.atan2(-(after.x - here.x), after.y - here.y)
            sweep = (end - start) % (2.0 * math.pi)
            steps = max(1, math.ceil(sweep / (math.pi / 16.0)))
            for step in range(steps + 1):
                angle = start + sweep * step / steps
                ring.append(
                    Point2D(
                        here.x + reach * math.cos(angle),
                        here.y + reach * math.sin(angle),
                    )
                )
        # Points every 2 mm or closer, so the spline drawn through them
        # keeps to the straight runs.
        dense: list[Point2D] = []
        for a, b in zip(ring, (*ring[1:], ring[0]), strict=True):
            pieces = max(1, math.ceil(math.hypot(b.x - a.x, b.y - a.y) / 2.0))
            dense.extend(
                Point2D(
                    a.x + (b.x - a.x) * piece / pieces,
                    a.y + (b.y - a.y) * piece / pieces,
                )
                for piece in range(pieces)
            )
        # From the middle of the tail end, each way to the body's edge.
        tail = max(range(len(dense)), key=lambda i: (dense[i].x, -abs(dense[i].y)))
        half = len(dense) // 2

        def walk(step: int) -> list[Point2D]:
            points = []
            for offset in range(1, half):
                point = dense[(tail + step * offset) % len(dense)]
                points.append(point)
                if not point_in_polygon(point, outline):
                    break
            return points

        return [*reversed(walk(-1)), dense[tail], *walk(1)]

    def _treble_side(
        self,
        line: Sequence[Point2D],
        outline: tuple[Point2D, ...],
        heel_end: float,
        beyond: float = 0.0,
    ) -> tuple[Point2D, ...]:
        """Return a heel relief's line kept to the treble side.

        Its last run on the treble side of the centreline (or of a line
        ``beyond`` past it on the bass side), out to its end there; where
        that run comes over the boundary, the line goes on from there along
        it to the body's edge at the neck end, so the relief stops there.
        Empty if none of it is on that side.
        """
        treble = -self.bass_sign

        def side(point: Point2D) -> float:
            # Positive on the relief's side of the boundary.
            return point.y * treble + beyond

        points = list(line)
        # From its bass end to its treble end.
        if side(points[0]) > side(points[-1]):
            points.reverse()
        start = None
        for index, (a, b) in enumerate(zip(points, points[1:], strict=False)):
            if side(a) <= 0.0 < side(b):
                start = index
        if start is None:
            return tuple(points) if side(points[0]) > 0.0 else ()
        a, b = points[start], points[start + 1]
        t = side(a) / (side(a) - side(b))
        y = -treble * beyond
        crossing = Point2D(a.x + (b.x - a.x) * t, y)
        # Exactly where the outline crosses that line at the neck end.
        near = self._neck_end_edge(outline, heel_end, y)
        edge = min(
            (
                p.x + (q.x - p.x) * (y - p.y) / (q.y - p.y)
                for p, q in zip(outline, (*outline[1:], outline[0]), strict=True)
                if p.y != q.y and (p.y - y) * (q.y - y) <= 0.0
            ),
            key=lambda x: abs(x - near),
        )
        lead = (Point2D(edge, y),) if crossing.x > edge + 0.5 else ()
        return (*lead, crossing, *points[start + 1 :])

    @staticmethod
    def _neck_end_edge(
        outline: tuple[Point2D, ...], heel_end: float, y: float = 0.0
    ) -> float:
        """Return the X where the centreline (or the line at ``y`` across
        it) leaves the body ahead of the heel."""
        x = heel_end
        while x > heel_end - 400.0 and point_in_polygon(Point2D(x, y), outline):
            x -= 0.5
        return x

    def _corner_out(self) -> tuple[float, float]:
        """Return the unit direction out across the heel's treble corner.

        Toward the nut and the treble side, at 45 degrees: square to a
        corner heel relief's line.
        """
        return (-math.sqrt(0.5), -self.bass_sign * math.sqrt(0.5))

    def _corner_relief_line(
        self,
        outline: tuple[Point2D, ...],
        plate: tuple[Point2D, ...],
        heel_end: float,
    ) -> tuple[list[Point2D], str]:
        """Return a corner heel relief's line, or no points and why not.

        It slants at 45 degrees, toward the heel end on the treble side,
        crossing the centreline ``body_heel_relief_reach`` behind the
        body's edge at the neck end, from edge to edge: the relief is the
        treble corner of the back beyond it. Beside a neck plate (its
        outline ``plate``) it runs further out if need be, to keep
        ``NECK_PLATE_RELIEF_GAP`` clear of the plate's treble corner toward
        the nut (the clipped one of an asymmetric plate). There is none if
        that leaves no body beyond it.
        """
        out_x, out_y = self._corner_out()
        along_x, along_y = out_y, -out_x
        start = Point2D(
            self._neck_end_edge(outline, heel_end) + self.body_heel_relief_reach,
            0.0,
        )
        if plate:
            tip = max(plate, key=lambda p: p.x * out_x + p.y * out_y)
            clear = Point2D(
                tip.x + out_x * NECK_PLATE_RELIEF_GAP,
                tip.y + out_y * NECK_PLATE_RELIEF_GAP,
            )
            if clear.x * out_x + clear.y * out_y > start.x * out_x + start.y * out_y:
                start = clear
        if not point_in_polygon(start, outline):
            return [], (
                "A corner heel relief has no corner of the body to cut: its line "
                "falls outside the body (beside the neck plate's corner, or "
                "body_heel_relief_reach behind the edge); set "
                "body_heel_relief_line to around, or draw the relief's line in "
                "the body editor."
            )

        def edge(step: float) -> Point2D:
            # Along the slant from the start, the first point out of the
            # body.
            x, y = start.x, start.y
            while point_in_polygon(Point2D(x, y), outline):
                x += along_x * step
                y += along_y * step
            return Point2D(x, y)

        return [edge(-1.0), start, edge(1.0)], ""

    def _contours(
        self,
        shape: BodyShapeSpec,
        outline: tuple[Point2D, ...],
        heel_end: float,
        bass_sign: float,
    ) -> tuple[ContourCut, ...]:
        """Return the arm contour, belly cut and leg contour switched on.

        The arm contour and belly cut sit on the bass side: the arm contour
        over the rear bout (from 120 mm behind the heel end), the belly cut
        over the upper bout (40 mm ahead of it to 120 mm behind), each
        deepest at the outline point furthest out on that side. The leg
        contour sits on the treble side's waist (40 to 260 mm behind the
        heel end), where the body rests on the thigh, deepest at its
        innermost point (of those at least half as far out as the side's
        furthest). Any is deepest at the outline point nearest
        ``body_*_position`` behind the heel end instead, when that is set.
        The shape's ``arm_contour_points`` / ``belly_cut_points`` /
        ``leg_contour_points``, when drawn, are where it starts instead
        (``ContourCut.along_line``).
        """
        contours: list[ContourCut] = []
        for name, face, depth, points in (
            (
                "Arm contour",
                "top",
                self.body_arm_contour_depth,
                shape.arm_contour_points,
            ),
            ("Belly cut", "back", self.body_belly_cut_depth, shape.belly_cut_points),
            (
                "Leg contour",
                "back",
                self.body_leg_contour_depth,
                shape.leg_contour_points,
            ),
        ):
            if depth <= 0.0 or not points:
                continue
            drawn, corners = drawn_points(points)
            line = open_catmull_rom(
                [Point2D(heel_end + p.x, p.y) for p in drawn],
                CONTOUR_LINE_SAMPLES,
                corners,
            )
            contours.append(
                ContourCut.along_line(name, face, outline, line, depth)  # type: ignore[arg-type]
            )
        for name, face, depth, width, length, position, span, side in (
            (
                "Arm contour",
                "top",
                self.body_arm_contour_depth,
                self.body_arm_contour_width,
                self.body_arm_contour_length,
                self.body_arm_contour_position,
                (120.0, math.inf),
                bass_sign,
            ),
            (
                "Belly cut",
                "back",
                self.body_belly_cut_depth,
                self.body_belly_cut_width,
                self.body_belly_cut_length,
                self.body_belly_cut_position,
                (-40.0, 120.0),
                bass_sign,
            ),
            (
                "Leg contour",
                "back",
                self.body_leg_contour_depth,
                self.body_leg_contour_width,
                self.body_leg_contour_length,
                self.body_leg_contour_position,
                (40.0, 260.0),
                -bass_sign,
            ),
        ):
            if depth <= 0.0 or any(c.name == name for c in contours):
                continue
            on_side = [
                index for index, point in enumerate(outline) if point.y * side > 0.0
            ]
            where = "bass" if side == bass_sign else "treble"
            if position is not None:
                apex = min(
                    on_side, key=lambda i: abs(outline[i].x - heel_end - position)
                )
            else:
                in_span = [
                    index
                    for index in on_side
                    if span[0] <= outline[index].x - heel_end <= span[1]
                ]
                if not in_span:
                    raise BodyGeometryError(
                        f"The body has no {where}-side edge for the {name.lower()}."
                    )
                if side == bass_sign:
                    # The bout's outermost point.
                    apex = max(in_span, key=lambda i: outline[i].y * side)
                else:
                    waist = _waist(outline, in_span, side)
                    if waist is None:
                        raise BodyGeometryError(
                            f"The body has no treble-side waist for the {name.lower()}."
                        )
                    apex = waist
            apex = _behind_horn(outline, apex, length, side, heel_end)
            contours.append(
                ContourCut.along_edge(
                    name,
                    face,  # type: ignore[arg-type]
                    outline,
                    apex,
                    length,
                    width,
                    depth,
                )
            )
        return tuple(contours)

    def _bevel(
        self,
        face: Literal["top", "back"],
        outline: tuple[Point2D, ...],
        heel_end: float,
        lane: float,
        keep_clear: Sequence[Sequence[Point2D]] = (),
        round_points: Sequence[DrawnPoint] = (),
    ) -> ContourCut | None:
        """Return the bevel all round the edge on one face, or ``None``.

        ``body_top_bevel_width`` / ``body_back_bevel_width`` in from the
        edge, ``body_bevel_angle`` steep from the face, left square where
        the neck joins (``ContourCut.around``): on the top, the outline
        within ``BEVEL_NECK_CLEARANCE`` of the neck's ``lane`` (half its
        widest) ahead of the heel end and the same past it, where the
        neck sits in its pocket; on the back the same beside a bolt-on
        neck's plate or a neck run through (the body beside it is the
        neck's blank, its heel already falling to the back), but beside a
        set neck only where it leaves the body (the body's front edge,
        that close to the lane), so the bevel runs on round the heel, as
        an SG's does, and with a rounded stretch to start and end at not
        even there (on across the front edge under the heel). It keeps
        clear of the
        routes, covers and holes in its face (``keep_clear``: their
        outlines), narrower and shallower beside them.

        ``round_points`` (the shape's ``top_round_points`` /
        ``back_round_points``) mark, in pairs, stretches of the edge it
        leaves square too, for the edge's roundover: between the outline's
        points nearest the two of each pair, the shorter way round. It
        fades out into those over ``AROUND_ROUND_FADE``, so it runs into
        the roundover.

        Raises:
            BodyGeometryError: For a width that is negative, an angle
                outside 5 to 60 degrees, or round points not in pairs.
        """
        name, width = (
            ("Top bevel", self.body_top_bevel_width)
            if face == "top"
            else ("Back bevel", self.body_back_bevel_width)
        )
        if not math.isfinite(width) or width < 0.0:
            raise BodyGeometryError(f"{name} width must not be negative.")
        if width == 0.0:
            return None
        if not 5.0 <= self.body_bevel_angle <= 60.0:
            raise BodyGeometryError(
                "body_bevel_angle must lie between 5 and 60 degrees."
            )
        beside = [abs(point.y) <= lane + BEVEL_NECK_CLEARANCE for point in outline]
        square_to = heel_end
        if face == "back" and self.neck_joint == "set":
            # Only the body's front edge, where the neck leaves it.
            square_to = min(
                point.x for point, near in zip(outline, beside, strict=True) if near
            )
        skip = [
            near and point.x <= square_to + BEVEL_NECK_CLEARANCE
            for point, near in zip(outline, beside, strict=True)
        ]
        rounded = _round_stretches(outline, heel_end, round_points, name)
        if face == "back" and self.neck_joint == "set" and rounded:
            # Starting and ending at a rounded stretch, it runs on across
            # the body's front edge under the heel too.
            skip = [False] * len(outline)
        depth = width * math.tan(math.radians(self.body_bevel_angle))
        return ContourCut.around(
            name,
            face,
            outline,
            skip,
            width,
            depth,
            keep_clear,
            [index in rounded for index in range(len(outline))],
        )

    def build(self, *, wired: bool = True) -> Prototype001Geometry:
        """Build and validate all geometry from this parameter set.

        Args:
            wired: Whether to plan the body's wire channels and holes
                (``body_wire_channels``). ``False`` for a drawing that shows
                none (the neck's, the back's, the heel editor's): the
                wiring is most of a plain body's build, and on a phone
                each drawing waited for it.

        Returns:
            Complete backend-independent Prototype001 geometry.
        """
        heel_flat_start_offset = self.heel_flat_start_offset
        self._check_bridge_strings()
        if self.neck_joint not in ("bolt_on", "set", "neck_through", "one_piece"):
            raise NeckGeometryError(
                'neck_joint must be "bolt_on", "set", "neck_through" or "one_piece".'
            )
        through = self.neck_runs_through
        if through and self.headless:
            raise NeckGeometryError(
                "A neck-through or one-piece neck needs a headstock: the "
                "headless neck is bolt-on only for now."
            )
        if (
            (through or self.neck_joint == "set")
            and self.truss_rod_adjustment == "heel"
            and not self.truss_rod_spoke_wheel_fitted
        ):
            raise NeckGeometryError(
                "A set, neck-through or one-piece neck buries a heel adjuster "
                "in the body (the neck never comes off): adjust the truss rod "
                "at the headstock, or fit a spoke wheel (truss_rod_spoke_wheel)."
            )
        if not through and (
            not math.isfinite(self.heel_mounting_length)
            or self.heel_mounting_length < 40.0
        ):
            raise NeckGeometryError(
                "Heel mounting length must be at least 40 mm for a secure neck joint."
            )
        if heel_flat_start_offset <= 0.0:
            raise NeckGeometryError(
                "Heel mounting length must exceed the heel extension after fret 24."
            )
        if not math.isclose(self.nut_shelf_length, 5.0):
            raise NeckGeometryError(
                "Prototype001 fixes the nut shelf at 5 mm; the scarf-root "
                "runout must not change the nut seat."
            )
        if (
            not math.isfinite(self.headstock_volute_length)
            or not 5.0 <= self.headstock_volute_length <= 30.0
        ):
            raise NeckGeometryError(
                "Headstock volute length must be between 5 and 30 mm."
            )
        if self.headless and (
            not math.isfinite(self.headless_length)
            or not MIN_HEADLESS_LENGTH <= self.headless_length <= 80.0
        ):
            raise NeckGeometryError(
                f"headless_length must lie between {MIN_HEADLESS_LENGTH:g} and 80 mm."
            )
        head_length = self.headless_length if self.headless else self.headstock_length
        if (
            not math.isfinite(self.headstock_root_length)
            or not 5.0 <= self.headstock_root_length < head_length
        ):
            raise NeckGeometryError(
                "Headstock root length must be at least 5 mm and shorter "
                "than the headstock (or a headless neck's headpiece)."
            )
        if self.headstock_style not in HEADSTOCK_STYLES:
            raise NeckGeometryError(
                f"Unknown headstock style {self.headstock_style!r}; choose one "
                f"of {', '.join(HEADSTOCK_STYLES)}."
            )
        if self.string_count < 1:
            raise NeckGeometryError("The instrument needs at least one string.")
        if (
            not math.isfinite(self.fret_slant_angle)
            or abs(self.fret_slant_angle) > MAX_FRET_SLANT_ANGLE
        ):
            raise NeckGeometryError(
                f"Fret slant must be within {MAX_FRET_SLANT_ANGLE:g} degrees."
            )
        if self.bass_scale_length is not None:
            if not math.isfinite(self.bass_scale_length) or not (
                self.scale_length
                < self.bass_scale_length
                <= self.scale_length * MAX_MULTISCALE_RATIO
            ):
                raise NeckGeometryError(
                    "The bass scale must be longer than the treble scale "
                    f"(scale_length) and at most {MAX_MULTISCALE_RATIO:g} times it."
                )
            if (
                not math.isfinite(self.perpendicular_fret)
                or not 0.0 <= self.perpendicular_fret <= self.fret_count
            ):
                raise NeckGeometryError(
                    f"The perpendicular fret must lie between the nut (0) and "
                    f"fret {self.fret_count}."
                )
            if self.body_bridge_follows_fan and not isinstance(
                self.body_bridge, HardtailSpec | TuneOMaticSpec
            ):
                raise NeckGeometryError(
                    "Only the hardtail and the Tune-o-matic turn to the fanned "
                    "bridge line; leave body_bridge_follows_fan off and set the "
                    "saddles instead."
                )
        if self.body_widening is not None and (
            not math.isfinite(self.body_widening) or self.body_widening < 0.0
        ):
            raise NeckGeometryError("Body widening must be zero or more.")
        for name in (
            "body_neck_pickup_angle",
            "body_middle_pickup_angle",
            "body_bridge_pickup_angle",
        ):
            angle = getattr(self, name)
            if not math.isfinite(angle) or abs(angle) > MAX_PICKUP_ANGLE:
                raise BodyGeometryError(
                    f"{name} must be within {MAX_PICKUP_ANGLE:g} degrees."
                )
        if not self.headless and (
            sum(HEADSTOCK_STYLES[self.headstock_style]) != self.string_count
        ):
            raise NeckGeometryError(
                f"Headstock style {self.headstock_style} holds "
                f"{sum(HEADSTOCK_STYLES[self.headstock_style])} tuners, but the "
                f"instrument has {self.string_count} strings."
            )
        bass_count, treble_count = HEADSTOCK_STYLES[self.headstock_style]
        if (
            not self.headless
            and bass_count == treble_count
            and len(self.tuner_station_distances) != bass_count
        ):
            raise NeckGeometryError(
                f"A {self.headstock_style} headstock needs {bass_count} "
                "tuner_station_distances (and tuner_side_offsets)."
            )
        if not self.headless:
            self._check_inline_offsets()
            self.key_angles()
        inline_values = (
            self.tuner_inline_first_distance,
            self.tuner_inline_spacing,
            self.tuner_edge_offset,
        )
        if not all(math.isfinite(value) and value > 0.0 for value in inline_values):
            raise NeckGeometryError(
                "In-line tuner distance, spacing and edge offset must be positive."
            )
        if not math.isfinite(self.tuner_tip_margin) or (self.tuner_tip_margin < 0.0):
            raise NeckGeometryError("Tuner tip margin must not be negative.")
        if self.headstock_bass_side not in ("-y", "+y"):
            raise NeckGeometryError('headstock_bass_side must be "-y" or "+y".')
        if self.handedness not in ("right", "left"):
            raise NeckGeometryError('handedness must be "right" or "left".')
        string_values = (
            self.tuner_post_diameter,
            self.nut_string_spacing,
            self.bridge_string_spacing,
        )
        if not all(math.isfinite(value) and value > 0.0 for value in string_values):
            raise NeckGeometryError(
                "Tuner post diameter and string spacings must be positive."
            )
        if (
            not self.headless
            and self.tuner_inline_first_distance < self.headstock_root_length
        ):
            raise NeckGeometryError(
                "The first in-line tuner must sit beyond the headstock root, "
                "on the straight tapered edge."
            )
        if (
            not math.isfinite(self.headstock_root_swell)
            or not 0.0 <= self.headstock_root_swell <= 3.0
        ):
            raise NeckGeometryError("Headstock root swell must be between 0 and 3 mm.")
        if (
            not math.isfinite(self.nut_end_u_trim_depth)
            or not 0.0 <= self.nut_end_u_trim_depth <= 30.0
        ):
            raise NeckGeometryError("Nut-end U trim depth must be between 0 and 30 mm.")
        if (
            not math.isfinite(self.nut_end_u_side_fillet_radius)
            or not 0.0 <= self.nut_end_u_side_fillet_radius <= 2.0
        ):
            raise NeckGeometryError(
                "Nut-end U side fillet radius must be between 0 and 2 mm."
            )
        if (
            not math.isfinite(self.headstock_outer_d_profile_guide_extension)
            or not 0.0 <= self.headstock_outer_d_profile_guide_extension <= 30.0
        ):
            raise NeckGeometryError(
                "Outer D-profile guide extension must be between 0 and 30 mm."
            )
        if not math.isfinite(self.heel_root_length) or self.heel_root_length <= 0.0:
            raise NeckGeometryError("Heel root length must be finite and positive.")
        if not self.first_fret_thickness > self.fretboard_thickness:
            # (Else made thick enough for the truss rod all the same.)
            raise NeckGeometryError(
                "first_fret_thickness is the whole neck's, fretboard included: it "
                f"must be more than the fretboard's {self.fretboard_thickness:g} mm."
            )
        outline = self.neck_outline()
        first_fret_wood_thickness = (
            self.first_fret_thickness_needed() - self.fretboard_thickness
        )
        twelfth_fret_wood_thickness = (
            self.twelfth_fret_thickness - self.fretboard_thickness
        )
        if self.first_fret_thickness_needed() > self.first_fret_thickness:
            # Made thicker for the truss rod, no thinner further on.
            twelfth_fret_wood_thickness = max(
                twelfth_fret_wood_thickness, first_fret_wood_thickness
            )
        # The body first: a neck-through neck's back falls to the body's
        # thickness where the body begins.
        headstock_plan, tuner_layout = self.headstock_design()
        body_parts = self._body_layout(outline, wired=wired)
        through_parts = self.neck_through_parts(outline, headstock_plan, body_parts)
        heel_depth = self.heel_thickness
        heel_transition = self.heel_root_length
        if through_parts is not None:
            heel_depth = self.body_thickness
            if heel_depth < twelfth_fret_wood_thickness:
                raise BodyGeometryError(
                    f"Body thickness ({heel_depth:g} mm) must be at least the "
                    f"neck wood's {twelfth_fret_wood_thickness:g} mm at the 12th "
                    "fret: a neck-through or one-piece neck's back falls to the "
                    "body's thickness at the heel."
                )
            ramp = self.neck_through_heel_ramp
            if not math.isfinite(ramp) or ramp <= 0.0:
                raise NeckGeometryError("neck_through_heel_ramp must be positive.")
            heel_transition = ramp
            heel_flat_start_offset = max(
                1.0, outline.last_fret_position - through_parts.front_x
            )
        neck_surface = NeckBackSurface(
            outline,
            first_fret_wood_thickness,
            twelfth_fret_wood_thickness,
            heel_depth,
            nut_transition_thickness=self.headstock_thickness,
            nut_shelf_length=self.nut_shelf_length + self.nut_shelf_reach(),
            nut_transition_length=self.headstock_volute_length,
            # Keep the underlying D-profile surface independent from the
            # inspection-only U-shaped end trim emitted by the FreeCAD
            # backend. That trim changes only the neck-end boundary.
            nut_volute_depth=max(
                self.headstock_volute_depth,
                self.headstock_root_swell,
            ),
            nut_volute_peak_fraction=self.headstock_volute_peak_fraction,
            nut_root_side_extension=self.headstock_root_side_extension,
            heel_transition_length=heel_transition,
            heel_flat_start_offset=heel_flat_start_offset,
            heel_scoop_depth=self.heel_scoop_depth,
            heel_root_center_extension=self.heel_root_center_extension,
            preserve_d_profile_at_heel=False,
            heel_drawn=self.heel_drawn(outline, heel_flat_start_offset, heel_depth),
            root_drawn=self.root_drawn(outline, headstock_plan),
            exponent=self.neck_profile_exponent,
            profile_sample_count=self.profile_sample_count,
            segments_per_region=self.segments_per_region,
        )
        fretboard_surface = self.fretboard_surface()
        board_nut_width = fretboard_surface.nut_width
        board_final_width = fretboard_surface.last_fret_width
        final_fret_fraction = 1.0 - 2.0 ** (
            -self.fret_count / self.checked_frets_per_octave
        )
        width_at_scale_end = (
            board_nut_width
            + (board_final_width - board_nut_width) / final_fret_fraction
        )
        locking_nut = self.locking_nut_placed()
        fretboard = Fretboard(
            self.centre_scale,
            board_nut_width,
            width_at_scale_end,
            Centerline(self.centre_scale),
            # A fretboard running on under a locking nut has no nut-end
            # corners to round.
            nut_corner_radius=(
                0.0
                if locking_nut is not None and locking_nut.on_fretboard
                else self.fretboard_nut_corner_radius
            ),
            skew=self.fret_skew,
        )
        if not 0.0 <= self.fret_slot_end_inset <= MAX_FRET_SLOT_END_INSET:
            raise FretboardGeometryError(
                "fret_slot_end_inset must lie between 0 and "
                f"{MAX_FRET_SLOT_END_INSET:g} mm."
            )
        fret_layout = FretLayout(
            fretboard,
            self.fret_count,
            self.fret_skew,
            zero_fret=locking_nut is not None and locking_nut.zero_fret,
            slot_end_inset=self.fret_slot_end_inset,
            frets_per_octave=self.frets_per_octave,
            end_x=outline.heel_end_position if self.board_to_heel_end else None,
            heel_flare=outline.heel_flare,
        )
        inlay_layout = self.inlay_design(fretboard_surface)
        scallops = self.fretboard_scallops(fretboard_surface)
        if scallops is not None:
            inlay_layout = _inlays_under_scallops(scallops, inlay_layout)
        truss_rod_channel = self.truss_rod(outline)
        carbon_rods = self.carbon_rods(outline, neck_surface, truss_rod_channel)
        headstock = self.headstock_solid(headstock_plan)
        if body_parts.pickguard is not None:
            check_on_body(body_parts.pickguard, body_parts.outline.points)
        for frame in body_parts.pickup_frames:
            if frame.problem:
                raise BodyGeometryError(frame.problem)
        body = BodySolid(
            body_parts.outline,
            self.body_thickness,
            # A neck-through body has no pocket: the neck runs on through.
            None if through_parts is not None else body_parts.neck_pocket,
            body_parts.bridge_pickup,
            body_parts.neck_pickup,
            body_parts.bridge_mounting,
            body_parts.jack_hole,
            control_cavity=body_parts.control_cavity,
            switch_cavity=body_parts.switch_cavity,
            battery_cavity=body_parts.controls.battery_cavity,
            extra_cavities=(
                *(
                    (body_parts.middle_pickup,)
                    if body_parts.middle_pickup is not None
                    else ()
                ),
                *body_parts.extra_cavities,
            ),
            holes=body_parts.holes,
            through_cavities=body_parts.through_cavities,
            extra_rear_cavities=body_parts.extra_rear_cavities,
            rear_holes=body_parts.rear_holes,
            control_top_cavities=body_parts.controls.top_cavities,
            control_back_marks=body_parts.controls.back_marks,
            control_top_marks=body_parts.controls.top_marks,
            top_edge=body_parts.top_edge,
            back_edge=body_parts.back_edge,
            contours=body_parts.contours,
            truss_rod_access=body_parts.truss_rod_access,
            pickup_stops_neck=self.pickup_stops_neck,
            engraving=body_parts.engraving,
            carved_top=body_parts.carved_top,
            stepped_top=body_parts.stepped_top,
            wire_channels=body_parts.wiring.channels,
            wire_holes=body_parts.wiring.holes,
            side_holes=body_parts.side_holes,
            wire_notes=body_parts.wiring.by_hand,
            bridge_notes=body_parts.bridge_notes,
            joint_notes=body_parts.joint_notes,
            epoxy_tray=body_parts.epoxy_tray,
            neck_plate=body_parts.neck_plate,
            strap_guide=(
                body_parts.strap_guide.outline
                if body_parts.strap_guide is not None
                else ()
            ),
            cap_thickness=self.cap_thickness,
            core_cavities=(*body_parts.wiring.core_channels, *body_parts.chambers),
            bridge_footprint=body_parts.bridge_footprint,
        )
        return Prototype001Geometry(
            outline,
            neck_surface,
            fretboard_surface,
            fret_layout,
            truss_rod_channel,
            headstock,
            tuner_layout,
            inlay_layout,
            body,
            self.fret_slot_width,
            self.fret_slot_depth,
            self.tuner_chamfer_depth,
            self.joint_fillet_radius,
            self.headstock_root_swell,
            self.nut_end_u_trim_depth,
            self.nut_end_u_side_fillet_radius,
            self.headstock_outer_d_profile_guide_extension,
            self.heel_nose_radius,
            heel_flat_start_offset + self.heel_block_overlap,
            (
                *body_parts.controls.covers,
                *(
                    (cover,)
                    if (cover := self.truss_rod_cover_plate(truss_rod_channel))
                    else ()
                ),
            ),
            locking_nut,
            self.fretboard_binding_width,
            self.headstock_lettering(headstock, tuner_layout, truss_rod_channel),
            (self.neck_angle_degrees, *self.neck_pivot(), self.neck_lift),
            through_parts,
            carbon_rods,
            self.neck_joint == "set",
            self.nut_slot_jig(),
            vintage_truss_rod=self._checked_vintage_rod(
                outline, neck_surface, headstock
            ),
            fretboard_scallops=scallops,
            volute=self.volute(outline),
            fretboard_one_piece=self.fretboard_one_piece,
        )

    def volute(self, outline: NeckOutline) -> Volute | None:
        """Return the volute carved behind the nut, or ``None``.

        Args:
            outline: The neck's outline, whose width at the nut it spans.

        Returns:
            ``headstock_pointed_volute``'s volute, or ``None`` without one
            or on a headless neck.

        Raises:
            NeckGeometryError: For an unknown style, or a depth of 0 or
                less while the volute is on.
        """
        if not self.headstock_pointed_volute or self.headless:
            return None
        if self.headstock_volute_style not in ("arrow", "drawn"):
            raise NeckGeometryError(
                f"Unknown volute {self.headstock_volute_style!r}: choose arrow "
                "or drawn."
            )
        depth = self.headstock_pointed_volute_depth
        if not math.isfinite(depth) or depth <= 0.0:
            raise NeckGeometryError(
                "headstock_pointed_volute_depth must be more than 0 mm while "
                "headstock_pointed_volute is on: turn the volute off for none."
            )
        half_width = outline.nut_width / 2.0
        lines = (
            self.volute_lines(half_width)
            if self.headstock_volute_style == "drawn"
            else {}
        )
        return Volute(
            self.headstock_pointed_volute_depth,
            self.headstock_pointed_volute_length,
            half_width,
            *(
                drawn_back_line(self._built_line(lines[name])) if lines else ()
                for name in ("crest", "headstock", "neck")
            ),
        )

    def _built_line(self, points: Sequence[DrawnPoint]) -> tuple[DrawnPoint, ...]:
        """Return a line drawn across the back as built: its sides
        swapped on a left-handed neck (``mirrored_line``)."""
        return mirrored_line(points) if self.left_handed else tuple(points)

    def heel_drawn(
        self, outline: NeckOutline, flat_start_offset: float, depth: float
    ) -> BackTransition | None:
        """Return the heel's transition as drawn, or ``None`` for the
        smooth one.

        Args:
            outline: The neck's outline.
            flat_start_offset: How far before the last fret its block's
                flat begins, which the lines are measured from.
            depth: The block's depth below the glue face.

        Returns:
            ``heel_root_style`` "drawn"'s transition, or ``None``.

        Raises:
            NeckGeometryError: For an unknown style, or a line's point not
                between the block and the 12th fret (the smooth curve
                through them is kept there, where it swings a hair past).
        """
        if self.heel_root_style not in ("smooth", "drawn"):
            raise NeckGeometryError(
                f"Unknown heel root {self.heel_root_style!r}: choose smooth or drawn."
            )
        if self.heel_root_style == "smooth":
            return None
        block = outline.last_fret_position - flat_start_offset
        reach = block - outline.scale_length / 2.0
        lines = self.heel_lines(outline.heel_width / 2.0)
        for name, field_name in HEEL_LINE_SETTINGS.items():
            if any(not 0.0 <= point[0] < reach for point in lines[name]):
                raise NeckGeometryError(
                    f"{field_name} must lie between the heel's block and the "
                    f"12th fret: 0 to {reach:.0f} mm ahead of the block."
                )
        low, high = block - reach + DRAWN_JOINT_SWING, block
        return BackTransition(
            _kept_within(
                drawn_back_line(self._built_line(lines["flat"]), block), low, high
            ),
            _kept_within(
                drawn_back_line(self._built_line(lines["neck"]), block), low, high
            ),
            depth,
            1.0,
        )

    def heel_lines(self, half_width: float) -> dict[str, tuple[DrawnPoint, ...]]:
        """Return half of each of the heel's lines as drawn, or where
        drawing them starts (``DEFAULT_HEEL_LINES``).

        Returns:
            ``{"flat", "neck"}``: ``heel_root_flat_points`` and
            ``heel_root_neck_points``, each the default when empty.
        """
        start = default_transition_lines(DEFAULT_HEEL_LINES, half_width)
        return {
            "flat": self.heel_root_flat_points or start["flat"],
            "neck": self.heel_root_neck_points or start["neck"],
        }

    def root_drawn(
        self, outline: NeckOutline, plan: HeadstockPlan
    ) -> BackTransition | None:
        """Return the headstock's root as drawn, or ``None``.

        Args:
            outline: The neck's outline, whose width at the nut the lines
                start from.
            plan: The headstock's plan, its solid's (``headstock_solid``)
                back the root turns into.

        Returns:
            ``headstock_root_style`` "drawn"'s transition into the
            headstock's back: its back plane, its thickness below its
            face's own plane (level on a flat headstock, its face's drop
            below the glue face too; falling away behind the nut on an
            angled one). ``None`` for the smooth one, with the volute on
            (its own lines shape the back there) or with no headstock.

        Raises:
            NeckGeometryError: For an unknown style, or a line's point not
                between the first fret and ``DRAWN_JOINT_TIP_CLEARANCE``
                short of the headstock's tip (the smooth curve through them
                is kept there, where it swings a hair past).
        """
        if self.headstock_root_style not in ("smooth", "drawn"):
            raise NeckGeometryError(
                f"Unknown headstock root {self.headstock_root_style!r}: choose "
                "smooth or drawn."
            )
        if (
            self.headstock_root_style == "smooth"
            or self.headstock_pointed_volute
            or self.headless
        ):
            return None
        headstock = self.headstock_solid(plan)
        radians = math.radians(headstock.angle.angle_degrees)
        first = outline.scale_length * (1.0 - 2.0 ** (-1.0 / 12.0))
        reach = plan.length - DRAWN_JOINT_TIP_CLEARANCE
        lines = self.root_lines(outline.nut_width / 2.0)
        for name, field_name in ROOT_LINE_SETTINGS.items():
            if any(not -first < point[0] <= reach for point in lines[name]):
                raise NeckGeometryError(
                    f"{field_name} must lie between the first fret and the "
                    f"headstock's tip: {first:.0f} mm onto the neck to {reach:.0f} "
                    "mm behind the nut."
                )
        low, high = -reach, first - DRAWN_JOINT_SWING
        return BackTransition(
            _kept_within(drawn_back_line(self._built_line(lines["flat"])), low, high),
            _kept_within(drawn_back_line(self._built_line(lines["neck"])), low, high),
            headstock.thickness / math.cos(radians) - headstock.face_z(0.0),
            -1.0,
            -math.tan(radians),
        )

    def root_lines(self, half_width: float) -> dict[str, tuple[DrawnPoint, ...]]:
        """Return half of each of a flat headstock's root lines as drawn,
        or where drawing them starts (``DEFAULT_ROOT_LINES``).

        Returns:
            ``{"flat", "neck"}``: ``headstock_root_flat_points`` and
            ``headstock_root_neck_points``, each the default when empty.
        """
        start = default_transition_lines(DEFAULT_ROOT_LINES, half_width)
        return {
            "flat": self.headstock_root_flat_points or start["flat"],
            "neck": self.headstock_root_neck_points or start["neck"],
        }

    def volute_lines(self, half_width: float) -> dict[str, tuple[DrawnPoint, ...]]:
        """Return half of each of a drawn volute's lines as drawn, or where
        drawing one starts (``default_volute_lines``).

        Returns:
            ``{"crest", "headstock", "neck"}``: ``headstock_volute_points``,
            ``headstock_volute_headstock_points`` and
            ``headstock_volute_neck_points``, each the default when empty.
        """
        start = default_volute_lines(half_width)
        return {
            "crest": self.headstock_volute_points or start["crest"],
            "headstock": self.headstock_volute_headstock_points or start["headstock"],
            "neck": self.headstock_volute_neck_points or start["neck"],
        }

    def fretboard_scallops(self, surface: FretboardSurface) -> FretboardScallops | None:
        """Return the playing surface's scallops, or ``None`` without them.

        Args:
            surface: The fretboard's radiused playing surface.

        Returns:
            ``fretboard_scalloped``'s scallops from
            ``fretboard_scallop_from_fret`` on, or ``None``.

        Raises:
            FretboardGeometryError: For scallops the board cannot take (see
                ``FretboardScallops``).
        """
        if not self.fretboard_scalloped:
            return None
        return FretboardScallops(
            surface,
            self.fretboard_scallop_from_fret,
            self.fretboard_scallop_depth,
            self.fretboard_scallop_land,
        )


def _kept_within(
    line: tuple[Point2D, ...], low: float, high: float
) -> tuple[Point2D, ...]:
    """Return a drawn line kept between ``low`` and ``high`` along the neck.

    Its points lie there already; the smooth curve through them can swing
    a hair past, where it runs along the limit instead.
    """
    return tuple(Point2D(min(high, max(low, point.x)), point.y) for point in line)


def _inlays_under_scallops(
    scallops: FretboardScallops, inlays: InlayLayout
) -> InlayLayout:
    """Return the inlays deep enough to keep under the scallops.

    The scallops are cut after the inlays are set, through them: every
    pocket is cut ``SCALLOP_INLAY_KEEP`` deeper than the deepest scallop
    over a marker, if ``inlay_depth`` is not already, so each piece keeps
    that much. One depth for all of them, so the pieces still come from one
    sheet.

    Raises:
        FretboardGeometryError: For pockets that would then leave no wood
            under them (see ``InlayLayout``).
    """
    deepest = max(
        (
            scallops.depth_at(point.x, point.y)
            for marker in inlays.markers
            for point in marker.outline
        ),
        default=0.0,
    )
    if deepest == 0.0 or inlays.depth >= deepest + SCALLOP_INLAY_KEEP:
        return inlays
    return replace(inlays, depth=round(deepest + SCALLOP_INLAY_KEEP, 2))


def _opened_into_controls(
    controls: ControlFeatures, thickness: float
) -> ControlFeatures:
    """Return ``controls``, each through route reaching into its cavity.

    A route (a blade switch's slot) reaches 1 mm into the deepest pocket
    of the control cavity under it — after the cavity rose under a carved
    top, too.
    """
    rear = controls.control_cavity
    if rear is None or not controls.through_cavities:
        return controls

    def opened(route: Cavity) -> Cavity:
        under = [
            pocket.depth
            for pocket in rear.pockets
            if outlines_overlap(pocket.outline, route.outline)
        ]
        if not under:
            return route
        return replace(route, depth=thickness - max(under) + 1.0)

    return replace(
        controls,
        through_cavities=tuple(opened(route) for route in controls.through_cavities),
    )


_BASS_OVERRIDES: dict[str, Any] = {
    "string_count": 4,
    "scale_length": 863.6,
    "fret_count": 21,
    "nut_width": 38.0,
    "final_fret_width": 62.0,
    "heel_width": 62.0,
    "first_fret_thickness": 21.0,
    "twelfth_fret_thickness": 23.0,
    "heel_thickness": 22.0,
    "fretboard_radius": 305.0,
    "nut_string_spacing": 10.0,
    "bridge_string_spacing": 19.0,
    "headstock_style": "4_inline",
    "headstock_length": 200.0,
    "tuner_hole_diameter": 19.0,
    "tuner_station_distances": (60.0, 110.0),
    "tuner_side_offsets": (20.0, 16.0),
    "tuner_inline_first_distance": 60.0,
    "tuner_inline_spacing": 38.0,
    "tuner_edge_offset": 20.0,
    "tuner_post_diameter": 12.0,
    "body_pickups": "PJ",
    # A bass's string ferrules, 3/8 in.
    "body_string_ferrule_diameter": 9.5,
    "body_string_ferrule_depth": 6.5,
    "body_neck_pickup": "precision_bass",
    "body_bridge_pickup": "jazz_bass",
    "body_neck_pickup_offset": 102.7,
    "body_bridge_pickup_offset": 45.0,
    "body_bridge": HardtailSpec(
        string_count=4,
        string_spacing=19.0,
        string_hole_offset=30.0,
        screw_count=5,
        screw_spacing=15.0,
        screw_offset=-12.0,
    ),
    "body_shape": BASS_BODY,
    # The bass's long neck pocket takes its bolts further apart: the
    # pair at the pocket's mouth moves out near the body's edge, and
    # the rear pair 2 mm in from the pocket's end, so its ferrules lie
    # wholly over the pocket.
    "body_neck_bolt_spacing_x": 56.0,
    "body_neck_bolt_end_wall": 5.0,
}
"""The four-string bass's values (see ``INSTRUMENT_OVERRIDES``)."""

_HEADLESS_OVERRIDES: dict[str, Any] = {
    "headless": True,
    # A flat headpiece level with the glue face, the string anchor on it.
    "headstock_angle": 0.0,
    "headstock_face_drop": 0.0,
    "headstock_root_length": 15.0,
    "headstock_outline": "fitted",
}
"""What a headless guitar or bass changes (see ``headless``)."""

TELECASTER_NECK: dict[str, Any] = {
    "nut_style": "slot",
    "locking_nut": "none",
    "headstock_angle": 0.0,
    "headstock_style": "6_inline",
    "headstock_outline": "drawn",
    # A Telecaster's headstock, 183 mm (7 3/16 in) long, its outline traced
    # from Wikimedia Commons' "Fender headstock telecaster.svg" (GreyCat,
    # CC BY-SA) scaled to that length. As on a Stratocaster, its six posts
    # follow the strings, so the row runs diagonally across toward the
    # tip, 24 mm apart from 45 mm (E to E 120 mm); the bass edge flares
    # out from the nut and runs straight along them, 12 mm out (a 10 mm
    # hole keeps 7 mm of wood); the treble edge swells out, runs in to
    # its waist and out to the round lip, and the end rounds over from the
    # lip to the bass edge.
    "tuner_inline_first_distance": 45.0,
    "tuner_inline_spacing": 24.0,
    "tuner_edge_offset": 11.0,
    "tuner_edge_clearance": 6.0,
    "headstock_bass_edge": (
        (8.0, 24.5),
        (16.0, 32.0),
        (25.0, 37.7),
        (60.0, 28.3),
        (100.0, 17.6),
        (140.0, 6.9),
        (159.3, 1.7),
    ),
    "headstock_treble_edge": (
        (8.0, 21.6),
        (24.0, 22.6),
        (40.0, 27.4),
        (56.0, 33.2),
        (72.0, 38.8),
        (88.0, 42.4),
        (100.0, 42.6),
        (112.0, 39.3),
        (122.0, 35.3),
        (130.0, 33.4),
        (138.0, 36.3),
        (146.0, 42.7),
        (152.0, 44.9),
        (159.3, 45.7),
    ),
    "headstock_tip_points": (
        (14.7, 2.3),
        (21.2, 8.8),
        (23.7, 23.4),
        (21.2, 33.0),
        (13.7, 40.5),
    ),
    "truss_rod_adjustment": "heel",
    # Vintage: a plain nut at the heel's end face, turned with the neck
    # off, so no notch in the body round a spoke wheel, where a
    # Telecaster's neck pickup sits.
    "truss_rod_spoke_wheel": "no",
}
"""A Telecaster neck (see ``NECK_TEMPLATES``): a slotted nut, a flat
six-in-line headstock drawn as a Telecaster's, adjusted at the heel."""

STRATOCASTER_NECK: dict[str, Any] = {
    "neck_heel_end": "round",
    "nut_style": "slot",
    "locking_nut": "none",
    "headstock_angle": 0.0,
    "headstock_style": "6_inline",
    "headstock_outline": "drawn",
    # A modern C neck, 20.8 mm deep at the first fret and 22.1 at the
    # twelfth (the fretboard's 6 mm in them). Its heel and its headstock
    # keep the blank's flat back, as the user's reference Stratocaster
    # neck (StratocasterNeck/Neck.step) does: the heel 18.6 mm deep (the
    # Stratocaster style's heel_thickness), the headstock 14.3 mm thick,
    # its face falling 4.3 mm below the glue face over 14 mm behind the
    # nut's seat, so its back lies 3.9 mm below the neck's. The neck's back
    # runs round into each as the reference's does (drawn transitions,
    # their lines fitted to its back): into the heel's block from 66 mm
    # ahead of it, its flat from 49 mm ahead down the middle and 26 mm at
    # the sides; into the headstock's back from 13 mm ahead of the nut,
    # its flat from just behind the nut down the middle and 14 mm behind
    # it at the sides.
    "first_fret_thickness": 20.8,
    "twelfth_fret_thickness": 22.1,
    "heel_root_style": "drawn",
    "heel_root_flat_points": (
        (48.6, 0.0),
        (48.4, 4.0),
        (45.9, 8.0),
        (42.6, 12.0),
        (38.9, 16.0),
        (34.6, 20.0),
        (32.4, 22.0),
        (29.9, 24.0),
        (25.5, 26.0),
        (19.0, 30.8),
    ),
    "heel_root_neck_points": (
        (65.5, 0.0),
        (65.6, 8.0),
        (66.4, 12.0),
        (67.1, 16.0),
        (68.6, 20.0),
        (69.4, 22.0),
        (71.1, 24.0),
        # Past the heel's side; short of the 12th fret even with the block
        # where a neck-through body begins.
        (71.5, 30.8),
    ),
    "headstock_thickness": 14.3,
    "headstock_face_drop": 4.3,
    "headstock_face_transition": 14.0,
    "headstock_root_style": "drawn",
    "headstock_root_flat_points": (
        (0.4, 0.0),
        (1.4, 4.0),
        (3.6, 8.0),
        (6.6, 12.0),
        (10.4, 16.0),
        (11.9, 18.0),
        (12.9, 20.0),
        (13.7, 21.0),
        (14.8, 23.0),
        (16.8, 26.0),
    ),
    "headstock_root_neck_points": (
        (-13.0, 0.0),
        (-12.6, 8.0),
        (-12.6, 12.0),
        (-11.9, 16.0),
        (-9.4, 18.0),
        (-3.1, 20.0),
        (2.0, 23.0),
    ),
    # The posts 22.5 mm apart from 51 mm, as on the original; they follow
    # the strings, so the tuner edge runs straight along them the edge
    # offset out (a little wider than the original's) and round the last
    # one onto the top of the lobe.
    "tuner_inline_first_distance": 51.0,
    "tuner_inline_spacing": 22.5,
    "headstock_bass_edge": (
        (8.0, 23.0),
        (14.0, 30.0),
        (20.0, 38.0),
        (26.0, 42.5),
        (51.0, 35.4),
        (100.0, 21.5),
        (141.0, 9.8),
        (163.5, 3.4),
        (171.0, 1.0),
        (176.5, -5.0),
        (179.2, -13.0),
        (180.3, -21.0),
        # The edges run on round the end to 1.2 mm apart (a straight cut
        # 6 mm across left a flat there).
        (180.6, -29.4),
    ),
    # Traced: the corner flaring out from the nut, the straight run in to
    # the waist and the round treble lobe.
    "headstock_treble_edge": (
        (11.4, 21.6),
        (19.1, 23.2),
        (26.8, 26.4),
        (34.5, 31.8),
        (40.6, 39.5),
        (45.1, 47.2),
        (49.0, 47.5),
        (62.5, 45.9),
        (80.0, 42.3),
        (97.2, 38.1),
        (114.6, 34.8),
        (122.3, 33.8),
        (127.8, 36.7),
        (132.3, 44.4),
        (139.0, 51.4),
        (146.7, 55.0),
        (154.5, 55.9),
        (162.2, 54.6),
        (169.9, 51.0),
        (175.0, 46.0),
        (178.2, 40.1),
        (180.45, 33.4),
        (180.6, 30.6),
    ),
    "truss_rod_adjustment": "headstock",
}
"""A Stratocaster neck (see ``NECK_TEMPLATES``): a slotted nut and a flat
six-in-line headstock traced from a straight-on product photo (scaled from
its frets), its tuner edge redrawn along the posts — a mockup, not the
original outline."""

_GIBSON_EDGE: tuple[tuple[float, float], ...] = (
    (12.0, 21.6),
    (22.0, 23.0),
    (30.0, 25.8),
    (36.0, 29.1),
    (42.0, 33.0),
    (50.0, 34.0),
    (70.0, 33.2),
    (95.0, 33.1),
    (120.0, 34.2),
    (145.0, 36.2),
    (166.5, 38.4),
)

GIBSON_NECK: dict[str, Any] = {
    "headstock_style": "3+3",
    "headstock_angle": 17.0,
    "headstock_outline": "drawn",
    "headstock_bass_edge": _GIBSON_EDGE,
    "headstock_treble_edge": _GIBSON_EDGE,
    # The open book's top: two humps either side of a notch.
    "headstock_tip_points": (
        (0.5, -27.0),
        (1.5, -21.5),
        (3.0, -16.8),
        (5.3, -13.1),
        (7.2, -9.5),
        (8.0, -5.2),
        (6.3, -2.5),
        (5.0, 0.0),
        (6.3, 2.5),
        (8.0, 5.2),
        (7.2, 9.5),
        (5.3, 13.1),
        (3.0, 16.8),
        (1.5, 21.5),
        (0.5, 27.0),
    ),
    # The original's stations; the posts a little further in than its,
    # tuner_edge_offset from the edge.
    "tuner_station_distances": (66.0, 100.0, 134.0),
    "tuner_side_offsets": (18.5, 18.5, 20.5),
    "truss_rod_adjustment": "headstock",
}
"""A Gibson style neck (see ``NECK_TEMPLATES``): a 17 degree three-a-side
"open book" headstock traced from a straight-on product photo of an SG
(scaled from its frets), adjusted at the headstock — a mockup, not the
original outline."""

_FLYING_V_EDGE: tuple[tuple[float, float], ...] = (
    (12.0, 23.0),
    (20.0, 26.6),
    (26.0, 31.0),
    (31.0, 36.5),
    (35.0, 43.0),
    (38.0, 49.5),
    (41.0, 50.6),
    (46.0, 49.0),
    (80.0, 38.8),
    (130.0, 23.5),
    (165.0, 13.0),
)

FLYING_V_NECK: dict[str, Any] = {
    "headstock_style": "3+3",
    "headstock_angle": 17.0,
    "headstock_outline": "drawn",
    "headstock_bass_edge": _FLYING_V_EDGE,
    "headstock_treble_edge": _FLYING_V_EDGE,
    # The rounded point.
    "headstock_tip_points": (
        (3.1, -10.0),
        (5.5, -6.5),
        (6.5, -3.1),
        (6.8, 0.0),
        (6.5, 3.1),
        (5.5, 6.5),
        (3.1, 10.0),
    ),
    # The posts closing in up the narrowing headstock, as on the original.
    "tuner_station_distances": (55.0, 84.0, 112.0),
    "tuner_side_offsets": (30.0, 22.0, 13.5),
    "truss_rod_adjustment": "headstock",
}
"""A Flying V neck (see ``NECK_TEMPLATES``): a 17 degree three-a-side
headstock with flared wings at its foot, narrowing to a rounded point,
traced from a straight-on product photo (scaled from its frets) — a
mockup, not the original outline."""

EXPLORER_NECK: dict[str, Any] = {
    "headstock_style": "6_inline",
    "headstock_angle": 17.0,
    "headstock_outline": "drawn",
    # The original's row: 18.7 mm apart from 48 mm, in a straight line
    # along the steep tuner edge (tuner_inline_offsets), the strings
    # bending at the nut toward their posts.
    "tuner_inline_first_distance": 48.0,
    "tuner_inline_spacing": 18.7,
    "tuner_inline_offsets": (24.4, 11.0, -2.4, -15.8, -29.2, -42.6),
    # The corner flaring out from the nut, the straight tuner edge running
    # up across the centreline and curving over into the tip.
    "headstock_bass_edge": (
        (12.0, 23.4),
        (20.0, 26.7),
        (26.0, 31.5),
        (31.0, 37.2),
        (34.0, 43.0),
        (37.0, 49.5),
        (45.0, 45.8),
        (80.0, 20.5),
        (120.0, -8.5),
        (152.4, -32.0),
        (160.5, -38.1),
        (166.6, -43.6),
        (171.3, -49.6),
        (175.0, -55.7),
        (179.4, -67.9),
        (180.7, -75.3),
    ),
    # The long concave sweep out to the hooked tip (its end drawn fuller
    # by hand).
    "headstock_treble_edge": (
        (13.4, 21.9),
        (30.7, 25.9),
        (50.9, 31.7),
        (69.8, 38.9),
        (90.0, 46.7),
        (110.2, 56.9),
        (130.5, 68.1),
        (150.1, 79.4),
        (160.4, 86.3),
        (168.9, 90.4),
        (176.8, 92.6),
        (180.7, 81.4),
    ),
    "truss_rod_adjustment": "headstock",
}
"""An Explorer neck (see ``NECK_TEMPLATES``): a 17 degree six-in-line
"hockey stick" headstock, its tuners in a row along the steep tuner edge
and its tip hooked over to the treble side, traced from a straight-on
product photo (scaled from its frets) and its tip then reshaped by hand —
a mockup, not the original outline."""

JACKSON_NECK: dict[str, Any] = {
    "headstock_style": "6_inline",
    "headstock_angle": 13.0,
    "headstock_outline": "drawn",
    # The row along the straight tuner edge, 9.5 mm in from it, 23.6 mm
    # apart (18 mm along the neck), the strings bending at the nut toward
    # their posts.
    "tuner_inline_first_distance": 55.6,
    "tuner_inline_spacing": 18.0,
    "tuner_inline_offsets": (23.2, 7.9, -7.3, -22.6, -37.8, -53.1),
    "tuner_edge_offset": 9.5,
    "tuner_edge_clearance": 4.5,
    # Straight past the locking nut, a concave flare out to the rounded
    # ear, the straight tuner edge sloping 40 degrees across the
    # centreline to a corner, then steeply down to the point.
    "headstock_bass_edge": (
        (15.0, 21.4, "corner"),
        (18.0, 22.1),
        (24.0, 23.2),
        (30.0, 26.2),
        (36.0, 31.8),
        (40.0, 37.2),
        (44.0, 41.2),
        (46.9, 42.4),
        (50.5, 40.2, "corner"),
        (163.1, -55.2, "corner"),
        (171.2, -83.6),
    ),
    # One long concave sweep out to the point on the treble side.
    "headstock_treble_edge": (
        (15.0, 21.4, "corner"),
        (20.0, 22.6),
        (30.0, 25.7),
        (40.0, 28.9),
        (50.0, 32.1),
        (60.0, 35.9),
        (70.0, 39.5),
        (80.0, 43.4),
        (90.0, 47.4),
        (100.0, 51.6),
        (110.0, 56.1),
        (120.0, 61.0),
        (130.0, 65.7),
        (140.0, 71.0),
        (150.0, 76.3),
        (160.0, 82.0),
        (164.0, 84.0),
        (167.0, 84.8),
        (171.2, 85.0),
    ),
    "truss_rod_adjustment": "headstock",
}
"""A Jackson neck (see ``NECK_TEMPLATES``): the "pointed" six-in-line
headstock of a USA Select RR1, 13 degrees, measured off a straight-on
product photo (scaled from its frets) — a mockup, not the original
outline."""

ALEXI_NECK: dict[str, Any] = {
    "headstock_style": "6_inline",
    "headstock_angle": 13.0,
    "headstock_outline": "drawn",
    # The row along the straight tuner edge, 11.7 mm in from it, 22.8 mm
    # apart (20 mm along the neck).
    "tuner_inline_first_distance": 45.0,
    "tuner_inline_spacing": 20.06,
    "tuner_inline_offsets": (26.8, 16.0, 5.2, -5.6, -16.4, -27.2),
    "tuner_edge_offset": 11.0,
    "tuner_edge_clearance": 6.0,
    # A steepening flare out to a sharp ear, then the straight tuner edge
    # sloping 29 degrees all the way to the point.
    "headstock_bass_edge": (
        (12.0, 21.0, "corner"),
        (15.0, 22.6),
        (19.0, 25.3),
        (23.0, 29.4),
        (27.0, 35.6),
        (31.0, 44.4),
        (33.3, 46.0, "corner"),
        (180.5, -33.5),
    ),
    # Nearly straight out to a soft knee, then the end edge rising to the
    # point.
    "headstock_treble_edge": (
        (21.0, 21.2),
        (30.0, 22.7),
        (40.0, 24.7),
        (50.0, 26.7),
        (60.0, 28.7),
        (70.0, 30.8),
        (80.0, 33.2),
        (90.0, 35.5),
        (100.0, 38.0),
        (110.0, 40.5),
        (120.0, 43.3),
        (130.0, 46.1),
        (136.0, 47.3),
        (142.0, 46.6),
        (150.0, 44.1),
        (165.0, 39.6),
        (180.5, 35.0),
    ),
    "truss_rod_adjustment": "headstock",
}
"""An ESP Alexi neck (see ``NECK_TEMPLATES``): the LTD Alexi Hexed's
pointed six-in-line headstock, 13 degrees, measured off a straight-on
product photo (scaled from its frets) — a mockup, not the original
outline."""

_MOCKINGBIRD_EDGE: tuple[tuple[float, float], ...] = (
    (10.0, 22.0),
    (20.0, 27.0),
    (30.0, 36.5),
    (36.0, 38.9),
    (44.0, 37.0),
    (56.0, 35.0),
    (70.0, 34.2),
    (90.0, 34.0),
    (105.0, 35.2),
    (118.0, 37.5),
    (132.0, 40.8),
    (146.0, 42.4),
)

MOCKINGBIRD_NECK: dict[str, Any] = {
    "headstock_style": "3+3",
    "headstock_outline": "drawn",
    "headstock_bass_edge": _MOCKINGBIRD_EDGE,
    "headstock_treble_edge": _MOCKINGBIRD_EDGE,
    # The top rising to a point in the middle (drawn up higher and
    # sharper by hand).
    "headstock_tip_points": (
        (3.3, -37.2),
        (7.0, -27.2),
        (12.5, -21.5),
        (16.2, -14.0),
        (23.4, -7.6),
        (27.4, 0.0),
        (23.4, 7.6),
        (16.2, 14.0),
        (12.5, 21.5),
        (7.0, 27.2),
        (3.3, 37.2),
    ),
    # The original's stations, the middle pair closer in.
    "tuner_station_distances": (53.0, 87.0, 120.0),
    "tuner_side_offsets": (20.0, 18.0, 21.0),
    "truss_rod_adjustment": "headstock",
}
"""A Mockingbird neck (see ``NECK_TEMPLATES``): the B.C. Rich three-a-side
headstock, flared at its foot and widening to a pointed top, traced from
the straight-on product photo the Mockingbird style body came from
(scaled from its frets) and its point then drawn higher by hand — a
mockup, not the original outline."""

MUSIC_MAN_NECK: dict[str, Any] = {
    "headstock_style": "4+2",
    "headstock_angle": 0.0,
    "headstock_outline": "drawn",
    "headstock_thickness": 15.0,
    # The posts where the photographed Axis's are: the four bass ones in a
    # row slanting in toward the tip, the pair across from the middle two,
    # each 12-14 mm in from its edge.
    "tuner_hole_points": (
        (42.4, 20.5),
        (67.8, 14.1),
        (93.2, 6.0),
        (118.0, -1.0),
        (55.4, 22.1),
        (80.2, 15.1),
    ),
    "tuner_edge_offset": 12.0,
    "tuner_edge_clearance": 6.5,
    # Straight up the bass side from the shoulder behind the locking nut
    # to the tip line, 136 mm out.
    "headstock_bass_edge": (
        (16.0, 20.7, "corner"),
        (20.6, 27.4),
        (24.3, 32.2),
        (28.8, 36.1),
        (34.8, 36.3),
        (40.5, 34.5),
        (46.3, 33.0),
        (52.2, 31.4),
        (57.8, 29.6),
        (63.6, 27.8),
        (69.5, 26.3),
        (75.3, 24.8),
        (81.0, 23.1),
        (86.8, 21.2),
        (92.4, 19.4),
        (98.3, 17.8),
        (104.1, 16.3),
        (109.9, 14.6),
        (115.8, 13.2),
        (121.5, 11.3),
        (127.3, 9.8),
        (133.0, 7.7),
        (136.0, 5.9),
    ),
    # The treble shoulder and the scoop in under the top.
    "headstock_treble_edge": (
        (16.0, 20.7, "corner"),
        (21.6, 24.0),
        (26.1, 27.6),
        (30.4, 31.7),
        (34.7, 35.8),
        (40.2, 38.1),
        (46.0, 37.9),
        (51.9, 36.8),
        (57.8, 35.6),
        (63.4, 33.7),
        (69.1, 31.8),
        (74.9, 30.0),
        (80.5, 28.0),
        (86.1, 25.9),
        (92.0, 25.0),
        (97.8, 23.7),
        (103.8, 23.8),
        (109.6, 25.3),
        (114.5, 28.8),
        (118.2, 33.3),
        (123.8, 34.7),
        (129.7, 33.4),
        (135.2, 31.1),
        (136.0, 30.5),
    ),
    # The round top past the tip line, leaning to the treble side.
    "headstock_tip_points": (
        (4.6, -2.6),
        (7.4, 2.0),
        (9.5, 6.9),
        (10.0, 12.2),
        (9.1, 17.5),
        (7.2, 22.5),
        (4.3, 27.0),
    ),
    "truss_rod_adjustment": "heel",
}
"""A Music Man neck (see ``NECK_TEMPLATES``): the four-and-two headstock
of an Axis, flat (0 degrees), traced from a straight-on product photo
(zZounds' Axis listing, "Full Straight Front"; scaled from its frets,
1.543 px/mm, and checked against the body's width), its posts where the
photo's are, and the truss rod turned by a spoke wheel at the heel, as on
the original — a mockup, not the original outline."""

_DEAN_V_EDGE: tuple[DrawnPoint, ...] = (
    (12.0, 28.5),
    (25.2, 34.4),
    (52.7, 42.5),
    (87.1, 53.7),
    (121.5, 59.1),
    (149.1, 63.4),
    (193.0, 72.3, "corner"),
)

DEAN_V_NECK: dict[str, Any] = {
    "headstock_style": "3+3",
    "headstock_angle": 12.0,
    "headstock_outline": "drawn",
    # Each side's edge flaring out from the nut, almost straight up to
    # its point.
    "headstock_bass_edge": _DEAN_V_EDGE,
    "headstock_treble_edge": _DEAN_V_EDGE,
    # The V cut down between the two points, its corners sharp.
    "headstock_tip_points": (
        (-35.2, -34.4, "corner"),
        (-71.3, 0.0, "corner"),
        (-35.2, 34.4, "corner"),
    ),
    # The posts in a line along each edge, as photographed.
    "tuner_station_distances": (43.7, 76.4, 108.4),
    "tuner_side_offsets": (24.7, 32.7, 41.3),
    "truss_rod_adjustment": "headstock",
}
"""A Dean V neck (see ``NECK_TEMPLATES``): a 12 degree three-a-side
headstock, its two points either side of a deep V cut, measured off a
straight-on product photo of a Razorback (scaled from its frets, the
photo's slant evened out side to side) — a mockup, not the original
outline."""

FANTOMEN_NECK: dict[str, Any] = {
    "headstock_style": "3+3",
    "headstock_angle": 14.0,
    "headstock_outline": "drawn",
    # The posts where the photographed ones are: the treble row further
    # out than the bass, each row curving in at its middle post with the
    # edge.
    "tuner_hole_points": (
        (47.0, 22.7),
        (47.1, 26.0),
        (79.7, 18.0),
        (79.7, 22.8),
        (112.4, 19.1),
        (110.1, 26.3),
    ),
    "tuner_edge_offset": 11.0,
    "tuner_edge_clearance": 6.0,
    # The shoulder flaring out from the nut, the edge waisted past it and
    # out again to the sharp top corner.
    "headstock_bass_edge": (
        (12.3, 22.8),
        (17.7, 24.9),
        (22.3, 29.0),
        (26.1, 33.8),
        (29.9, 38.7),
        (32.9, 40.0),
        (38.8, 38.4),
        (46.7, 36.5),
        (54.5, 33.5),
        (64.2, 31.9),
        (81.0, 30.8),
        (93.4, 31.8),
        (103.2, 32.9),
        (115.6, 34.5),
        (128.0, 36.1),
        (140.5, 37.1),
        (155.3, 38.7, "corner"),
    ),
    # The same up the treble side to its lower top corner, then in along
    # the top's concave sweep.
    "headstock_treble_edge": (
        (12.3, 24.5),
        (16.9, 27.2),
        (21.5, 30.8),
        (26.1, 34.8),
        (29.9, 39.7),
        (35.0, 42.7),
        (38.3, 42.2),
        (46.9, 39.5),
        (53.4, 38.4),
        (62.9, 37.1),
        (85.3, 36.8),
        (95.0, 37.9),
        (101.5, 38.5),
        (110.7, 40.7),
        (119.4, 43.4),
        (128.3, 45.9),
        (134.5, 46.1, "corner"),
        (139.7, 42.6),
        (144.0, 38.3),
        (144.5, 31.8),
        (147.2, 22.6),
        (150.7, 17.5),
        (155.3, 13.0),
    ),
    # From the bass corner up over the peak and down into the sweep.
    "headstock_tip_points": (
        (1.9, -34.9),
        (3.8, -29.2),
        (7.1, -24.4),
        (11.9, -20.6),
        (17.3, -17.9),
        (16.3, -11.9),
        (14.1, -6.5),
        (11.4, -1.1),
        (7.9, 4.0),
        (4.1, 8.9),
    ),
    "truss_rod_adjustment": "headstock",
}
"""A Fantomen neck (see ``NECK_TEMPLATES``): a 14 degree three-a-side
headstock, asymmetric, its bass corner reaching past the treble one to a
peak over the bass posts, traced from a straight-on product photo of a
Hagström Fantomen (scaled from its frets) — a mockup, not the original
outline."""

SNAKEBYTE_NECK: dict[str, Any] = {
    "headstock_style": "6_inline",
    "headstock_angle": 13.0,
    "headstock_outline": "drawn",
    # The row along the straight tuner edge, 12.8 mm in from it, 22 mm
    # apart (17.6 mm along the neck), the strings bending at the nut
    # toward their posts.
    # The first post is 44.7 mm out: the root ends short of it.
    "headstock_root_length": 42.0,
    "tuner_inline_first_distance": 44.7,
    "tuner_inline_spacing": 17.6,
    "tuner_inline_offsets": (26.7, 13.4, 0.2, -13.0, -26.2, -39.5),
    "tuner_edge_offset": 12.8,
    # The ear flaring out from the nut, then the straight tuner edge
    # across the centreline to the point.
    "headstock_bass_edge": (
        (7.6, 21.7),
        (14.8, 23.9),
        (22.9, 29.8),
        (29.6, 38.4),
        (33.9, 45.1),
        (37.3, 46.8),
        (40.6, 45.8),
        (45.8, 41.9),
        (55.8, 34.4),
        (86.2, 11.5),
        (177.4, -57.1),
        (178.1, -57.8),
    ),
    # The sweep out to the hook's sharp corner, then along the straight
    # end to the point.
    "headstock_treble_edge": (
        (25.2, 23.6),
        (49.5, 29.8),
        (73.8, 37.6),
        (96.2, 47.6),
        (118.2, 59.4),
        (123.0, 63.0),
        (125.9, 65.8),
        (127.5, 68.3),
        (128.6, 72.5),
        (129.1, 80.2, "corner"),
        (175.9, 65.9),
        (178.1, 64.5),
    ),
    "headstock_tip_points": ((1.3, 60.9),),
    "truss_rod_adjustment": "headstock",
}
"""A Snakebyte neck (see ``NECK_TEMPLATES``): a pointed six-in-line
headstock hooked at its treble corner, fitted to within 0.5 mm of the
user's own drawing of an ESP Snakebyte; the drawing shows no angle, so it
is the LTD Alexi's 13 degrees."""

NECK_TEMPLATES: dict[str, tuple[str, dict[str, Any]]] = {
    "telecaster": ("Telecaster neck", TELECASTER_NECK),
    "stratocaster": (
        "Stratocaster neck (mockup, not the original)",
        STRATOCASTER_NECK,
    ),
    "gibson": ("Gibson style neck (mockup, not the original)", GIBSON_NECK),
    "flying_v": ("Flying V neck (mockup, not the original)", FLYING_V_NECK),
    "explorer": ("Explorer neck (mockup, not the original)", EXPLORER_NECK),
    "mockingbird": (
        "Mockingbird neck (mockup, not the original)",
        MOCKINGBIRD_NECK,
    ),
    "jackson": ("Jackson pointed neck (mockup, not the original)", JACKSON_NECK),
    "alexi": ("ESP Alexi neck (mockup, not the original)", ALEXI_NECK),
    "music_man": ("Music Man neck (mockup, not the original)", MUSIC_MAN_NECK),
    "dean_v": ("Dean V neck (mockup, not the original)", DEAN_V_NECK),
    "fantomen": ("Fantomen neck (mockup, not the original)", FANTOMEN_NECK),
    "snakebyte": ("Snakebyte neck (traced from a drawing)", SNAKEBYTE_NECK),
}
"""Neck and headstock starting points the headstock editor can load: each
a label and the values it sets (for a six-string guitar; the truss rod can
still be moved to the headstock afterwards)."""

NECK_TEMPLATE_RESETS: frozenset[str] = frozenset(
    {
        "neck_heel_end",
        "heel_root_style",
        "heel_root_flat_points",
        "heel_root_neck_points",
        "headstock_face_drop",
        "headstock_face_transition",
        "headstock_root_style",
        "headstock_root_flat_points",
        "headstock_root_neck_points",
        "headstock_tip_points",
        "tuner_inline_offsets",
        "tuner_hole_points",
        "tuner_key_angles",
        "tuner_inline_first_distance",
        "tuner_inline_spacing",
        "tuner_station_distances",
        "tuner_side_offsets",
        "tuner_edge_offset",
        "tuner_edge_clearance",
        "truss_rod_spoke_wheel",
    }
)
"""The tuner and tip settings a neck template's outline is drawn round, the
heel's end and the Stratocaster's own heel, face and drawn transitions:
loading a template puts back the defaults of those it does not set, so
none is left over from another (an Explorer's row of posts under a
Telecaster's outline, a Stratocaster's round heel on a Gibson)."""

BODY_TEMPLATE_VALUES: dict[str, dict[str, Any]] = {
    "alexi_hexed": {
        "body_pickups": "H",
        "body_controls": "volume_1",
        "body_bridge": FloydRoseSpec(),
        "body_stepped_top": True,
        # Undrawn, its steps 12 and 35 mm in: on the RR's own outline, its
        # V notch near the bridge, 40 reaches the pickup and the bridge.
        "body_top_step_insets": (12.0, 35.0),
        "body_top_step_height": 1.5,
    },
}
"""Parameter values a body template (``YOUR_DESIGN_TEMPLATES``) sets
besides its shape when the body editor loads it: the ESP LTD Alexi Hexed
style one its look — a single bridge humbucker (an EMG HZ on the
original) under one volume pot (no selector), a Floyd Rose, and its
graphic as a stepped top (``body_stepped_top``, its two steps drawn in the
template's ``step_points``): the arrow round the pickup and the bridge at
full height, the band round it 1.5 mm lower, the rest out to the edge and
the wing tips 3 mm lower, where the original's pinstripes run. Its purple
fade and pinstripes (on the back and sides too) are the painter's; it is
neck-through (``neck_joint``) with sawtooth inlays (``inlay_style``
"sharktooth"), which the template leaves to choose."""

INSTRUMENT_OVERRIDES: dict[str, dict[str, Any]] = {
    "electric_guitar": {},
    "seven_string_guitar": {
        "string_count": 7,
        "scale_length": 647.7,
        "nut_width": 48.0,
        "final_fret_width": 66.0,
        "heel_width": 66.0,
        "fretboard_radius": 400.0,
        "headstock_style": "7_inline",
        "body_bridge": HardtailSpec(string_count=7),
    },
    "eight_string_guitar": {
        "string_count": 8,
        "scale_length": 685.8,
        "nut_width": 55.0,
        "final_fret_width": 76.0,
        "heel_width": 76.0,
        "fretboard_radius": 400.0,
        "headstock_style": "8_inline",
        "tuner_station_distances": (50.0, 78.0, 106.0, 134.0),
        "tuner_side_offsets": (20.0, 17.0, 14.0, 11.0),
        "body_bridge": HardtailSpec(string_count=8, screw_count=6),
    },
    "bass_guitar": _BASS_OVERRIDES,
    "five_string_bass": {
        **_BASS_OVERRIDES,
        # A Fender Jazz V-like five-string: a 47 mm nut, 18 mm at the
        # bridge (72 mm over the outer strings), a 77 mm heel, tuners 4+1.
        "string_count": 5,
        "nut_width": 47.0,
        "nut_string_spacing": 9.5,
        "bridge_string_spacing": 18.0,
        "final_fret_width": 77.0,
        "heel_width": 77.0,
        "headstock_style": "4+1",
        "headstock_length": 210.0,
        "body_bridge": HardtailSpec(
            string_count=5,
            string_spacing=18.0,
            string_hole_offset=30.0,
            screw_count=5,
            screw_spacing=18.0,
            screw_offset=-12.0,
        ),
    },
    "headless_guitar": {
        **_HEADLESS_OVERRIDES,
        "body_bridge": HeadlessBridgeSpec(),
        # The headless unit's plate reaches 12 mm ahead of the saddles:
        # the bridge humbucker moves up to leave 6 mm before it.
        "body_bridge_pickup_offset": 38.0,
    },
    "headless_bass": {
        **_BASS_OVERRIDES,
        **_HEADLESS_OVERRIDES,
        "body_bridge": HeadlessBridgeSpec(string_count=4, string_spacing=19.0),
    },
}
"""Parameter values that differ from the defaults, per instrument.

The seven- and eight-string values are labelled starting points for
extended-range guitars: 25.5-inch (647.7 mm) and 27-inch (685.8 mm)
scales, 48 / 55 mm nuts and 66 / 76 mm heels (one more 7 mm nut and
10.5 mm bridge string spacing per string), a flatter 400 mm fretboard
radius, tuners in line, stretched humbuckers (see
``pickups.pickup_stretch``) and a string-through hardtail with a hole per
string; an eight-string can also take a 4+4 headstock.

The five-string bass takes the four-string's values with a 47 mm nut
(9.5 mm string spacing), 18 mm at the bridge, a 77 mm heel, a 4+1
headstock (a Fender Jazz V's) and a five-string hardtail; its Jazz Bass
pickup is the 4-1/8 in five-string route (see ``pickups.pickup_stretch``).

The bass values are labelled starting points for a common four-string
bass: 34-inch (863.6 mm) scale, 21 frets, a 38 mm nut and 62 mm heel, a
12-inch fretboard radius, 10 mm string spacing at the nut and 19 mm at
the bridge, Fender-style tuners in line (19 mm holes, 38 mm apart), a
Precision Bass pickup 150 mm and a Jazz Bass pickup 45 mm ahead of the
bridge, a string-through four-string hardtail, and neck bolts 56 mm
apart along the neck, the outer pair near the body's edge and the
rear pair's ferrules wholly over the neck pocket.
"""


def _rectangle_gap(front: float, back: float, half: float, hole: TunerHole) -> float:
    """Return the wood between a plan rectangle and a tuner hole's edge.

    The rectangle runs from ``front`` to ``back`` along the neck (either
    order) and ``half`` either side of the centerline.
    """
    low, high = min(front, back), max(front, back)
    dx = max(low - hole.center.x, 0.0, hole.center.x - high)
    dy = max(abs(hole.center.y) - half, 0.0)
    return math.hypot(dx, dy) - hole.diameter / 2.0


def _reach_between(outline: tuple[Point2D, ...], low: float, high: float) -> float:
    """Return the outline's largest X between two Ys, or ``-inf`` if none.

    Each edge is clipped to the band ``low <= y <= high``, so a long
    straight edge counts even where it has no vertex inside the band.
    """
    reach = -math.inf
    for start, end in zip(outline, (*outline[1:], outline[0]), strict=True):
        if max(start.y, end.y) < low or min(start.y, end.y) > high:
            continue
        if start.y == end.y:
            reach = max(reach, start.x, end.x)
            continue
        for y in (
            max(low, min(start.y, end.y)),
            min(high, max(start.y, end.y)),
        ):
            t = (y - start.y) / (end.y - start.y)
            reach = max(reach, start.x + t * (end.x - start.x))
    return reach


FRAME_REACH = 130.0
"""How far (mm) from its pickup a frame can reach: what lies further is
not looked at when it is fitted."""


def _near(polygon: Sequence[Point2D], centre: Point2D, reach: float) -> bool:
    """Return whether a polygon's bounding box comes within ``reach`` of
    ``centre`` along both axes."""
    xs = [p.x for p in polygon]
    ys = [p.y for p in polygon]
    return (
        min(xs) - reach <= centre.x <= max(xs) + reach
        and min(ys) - reach <= centre.y <= max(ys) + reach
    )


def _round_stretches(
    outline: Sequence[Point2D],
    heel_end: float,
    points: Sequence[DrawnPoint],
    name: str,
) -> set[int]:
    """Return the outline's points a bevel leaves to the roundover.

    ``points`` (X from the heel end, Y) are in pairs: the outline's
    points nearest the two of a pair and those between them, the shorter
    way round, for each pair.

    Raises:
        BodyGeometryError: For points not in pairs.
    """
    drawn, _ = drawn_points(points)
    if len(drawn) % 2:
        raise BodyGeometryError(
            f"{name}'s rounded stretches need their points in pairs."
        )
    count = len(outline)
    lengths = [
        math.dist((a.x, a.y), (b.x, b.y))
        for a, b in zip(outline, (*outline[1:], outline[0]), strict=True)
    ]

    def nearest(point: Point2D) -> int:
        return min(
            range(count),
            key=lambda i: math.dist(
                (outline[i].x, outline[i].y), (heel_end + point.x, point.y)
            ),
        )

    rounded: set[int] = set()
    for a, b in zip(drawn[::2], drawn[1::2], strict=True):
        start, end = nearest(a), nearest(b)
        forward = (end - start) % count
        ahead = sum(lengths[(start + k) % count] for k in range(forward))
        if ahead > sum(lengths) / 2.0:
            start, forward = end, count - forward
        rounded.update((start + k) % count for k in range(forward + 1))
    return rounded


def _behind_horn(
    outline: Sequence[Point2D],
    apex: int,
    length: float,
    side: float,
    heel_end: float,
) -> int:
    """Return ``apex`` moved back along the edge so a contour keeps off a horn.

    A contour ``length`` long centred on the apex must not reach ahead of
    the root of the side's horn: where the edge leaves the neck, the
    furthest back of the side's points ahead of the heel end that are less
    than half as far out as its furthest (the cutaway's bottom, or the
    body's neck end on a side with no horn). A side that only narrows
    from there to the waist (a Stratocaster's bass side, its upper bout
    widest at the horn's root) would otherwise take the contour out along
    the horn to its tip. The apex is moved toward the tail until the
    contour's front end is behind the root.
    """
    count = len(outline)
    furthest = max(point.y * side for point in outline)
    near_neck = [
        point.x
        for point in outline
        if 0.0 < point.y * side < furthest / 2.0 and point.x < heel_end
    ]
    if not near_neck:
        return apex
    root = max(near_neck)
    # The way round the outline that runs back from the apex.
    back = 1 if outline[(apex + 1) % count].x > outline[apex].x else -1

    def front(centre: int) -> float:
        """The furthest forward X of the stretch centred on ``centre``."""
        lowest = outline[centre].x
        for way in (1, -1):
            walked, index = 0.0, centre
            while walked < length / 2.0:
                after = (index + way) % count
                walked += math.dist(
                    (outline[index].x, outline[index].y),
                    (outline[after].x, outline[after].y),
                )
                index = after
                lowest = min(lowest, outline[index].x)
        return lowest

    for _ in range(count):
        if front(apex) >= root:
            break
        apex = (apex + back) % count
    return apex


def _waist(outline: Sequence[Point2D], span: Sequence[int], side: float) -> int | None:
    """Return a side's waist: its innermost point among ``span``, or
    ``None`` for none.

    Only points on the outer edge count, at least half as far out on the
    ``side`` (``1.0`` +Y, ``-1.0`` -Y) as the side's furthest, so a horn's
    inner edge is not taken for it.
    """
    furthest = max(point.y * side for point in outline)
    edge = [index for index in span if outline[index].y * side >= furthest / 2.0]
    if not edge:
        return None
    return min(edge, key=lambda index: outline[index].y * side)


def _cut_short(outline: Sequence[Point2D], end: float) -> tuple[Point2D, ...]:
    """Return an outline with whatever lies past ``end`` along the neck moved
    back to it."""
    return tuple(Point2D(min(point.x, end), point.y) for point in outline)


def _circle_points(centre: Point2D, radius: float) -> tuple[Point2D, ...]:
    """Return a round hole's outline, 16 points."""
    return tuple(
        Point2D(
            centre.x + radius * math.cos(math.pi * k / 8.0),
            centre.y + radius * math.sin(math.pi * k / 8.0),
        )
        for k in range(16)
    )


def _jack_oval_tip_reaches() -> tuple[float, float]:
    """Return how far along an oval jack route's axis its edge and inner
    tips' centres lie from its 3 in arcs' centres (``JACK_OVAL_*``): a
    tip's circle touches both arcs from inside."""
    off = JACK_OVAL_RADIUS - JACK_OVAL_WIDTH / 2.0
    edge_tip, inner_tip = JACK_OVAL_TIPS
    return (
        math.sqrt((JACK_OVAL_RADIUS - edge_tip) ** 2 - off**2),
        math.sqrt((JACK_OVAL_RADIUS - inner_tip) ** 2 - off**2),
    )


def _jack_oval_points(centre: Point2D, ux: float, uy: float) -> tuple[Point2D, ...]:
    """Return an oval jack route's outline (``JACK_OVAL_*``) round ``centre``.

    Its length along ``(ux, uy)``, the edge tip behind the centre, the
    inner tip ahead: the inner tip's arc, one 3 in side, the edge tip's
    arc, the other side, each arc sampled every few degrees.
    """
    radius, edge_tip, inner_tip = JACK_OVAL_RADIUS, *JACK_OVAL_TIPS
    off = radius - JACK_OVAL_WIDTH / 2.0
    edge_reach, inner_reach = _jack_oval_tip_reaches()
    # Along the axis (u) from the midpoint between the tips' centres.
    arcs_u = (edge_reach - inner_reach) / 2.0
    edge_u, inner_u = arcs_u - edge_reach, arcs_u + inner_reach
    inner_turn = math.atan2(off, inner_reach)
    edge_turn = math.atan2(off, edge_reach)
    # (centre u, centre v, radius, from angle, to angle, segments)
    arcs = (
        (inner_u, 0.0, inner_tip, -inner_turn, inner_turn, 8),
        (arcs_u, -off, radius, inner_turn, math.pi - edge_turn, 12),
        (edge_u, 0.0, edge_tip, math.pi - edge_turn, math.pi + edge_turn, 8),
        (arcs_u, off, radius, math.pi + edge_turn, 2.0 * math.pi - inner_turn, 12),
    )
    points = []
    for u0, v0, r, start, end, segments in arcs:
        for k in range(segments):
            angle = start + (end - start) * k / segments
            u, v = u0 + r * math.cos(angle), v0 + r * math.sin(angle)
            points.append(
                Point2D(centre.x + u * ux - v * uy, centre.y + u * uy + v * ux)
            )
    return tuple(points)


def _jack_space(jack: JackHole, thickness: float) -> WireSpace:
    """Return the jack's bore (and counterbore) as the wiring keeps clear of it.

    It runs level through the middle of the body's thickness.
    """
    radians = math.radians(jack.direction_degrees)
    ux, uy = math.cos(radians), math.sin(radians)

    def bar(length: float, width: float) -> tuple[Point2D, ...]:
        half = width / 2.0
        return tuple(
            Point2D(
                jack.start_x + ux * along - uy * across,
                jack.start_y + uy * along + ux * across,
            )
            for along, across in (
                (0.0, -half),
                (length, -half),
                (length, half),
                (0.0, half),
            )
        )

    widest = max(jack.diameter, jack.cup_diameter)
    return WireSpace(
        "Jack bore",
        bar(jack.depth, jack.diameter),
        thickness / 2.0 - widest / 2.0,
        thickness / 2.0 + widest / 2.0,
        parts=((bar(jack.cup_depth, jack.cup_diameter),) if jack.cup_diameter else ()),
    )


def _sides_cross(outline: Sequence[Point2D]) -> bool:
    """Return whether any two sides of a closed outline cross."""

    def turn(a: Point2D, b: Point2D, c: Point2D) -> float:
        return (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x)

    count = len(outline)
    for i in range(count):
        a, b = outline[i], outline[(i + 1) % count]
        for j in range(i + 2, count):
            if i == 0 and j == count - 1:
                continue  # the side that closes the loop meets the first
            c, d = outline[j], outline[(j + 1) % count]
            if (turn(a, b, c) > 0.0) != (turn(a, b, d) > 0.0) and (
                turn(c, d, a) > 0.0
            ) != (turn(c, d, b) > 0.0):
                return True
    return False


def _jack_square_into(
    outline: tuple[Point2D, ...], cavity: tuple[Point2D, ...], near: Point2D
) -> tuple[Point2D, float] | None:
    """Return where a jack in the edge, bored square into it, reaches the
    cavity, nearest ``near``: the edge point and the bore's direction in
    degrees, or ``None`` where no square bore from the edge reaches it
    (within ``SQUARE_JACK_REACH``).

    Every outline vertex is tried, its bore along the edge's inward normal
    there (the outline counter-clockwise, its inside to the left).
    """
    count = len(outline)
    best: tuple[float, Point2D, float] | None = None
    for index, point in enumerate(outline):
        before, after = outline[index - 1], outline[(index + 1) % count]
        tx, ty = after.x - before.x, after.y - before.y
        length = math.hypot(tx, ty)
        if length == 0.0:
            continue
        # Inward: to the left of a counter-clockwise outline.
        ux, uy = -ty / length, tx / length
        if not point_in_polygon(Point2D(point.x + ux, point.y + uy), outline):
            ux, uy = -ux, -uy
        hits = [d for d in _line_crossings(point, ux, uy, cavity) if d > 0.0]
        if not hits or min(hits) > SQUARE_JACK_REACH:
            continue
        distance = math.hypot(point.x - near.x, point.y - near.y)
        if best is None or distance < best[0]:
            best = (distance, point, math.degrees(math.atan2(uy, ux)))
    if best is None:
        return None
    return best[1], best[2]


def _line_crossings(
    origin: Point2D, ux: float, uy: float, polygon: tuple[Point2D, ...]
) -> list[float]:
    """Return where the line ``origin + t (ux, uy)`` crosses ``polygon``'s sides."""
    crossings = []
    for a, b in zip(polygon, (*polygon[1:], polygon[0]), strict=True):
        ex, ey = b.x - a.x, b.y - a.y
        determinant = ex * uy - ux * ey
        if abs(determinant) < 1e-12:
            continue
        dx, dy = a.x - origin.x, a.y - origin.y
        t = (ex * dy - ey * dx) / determinant
        s = (ux * dy - uy * dx) / determinant
        if 0.0 <= s <= 1.0:
            crossings.append(t)
    return crossings


def distance_to_headstock_edge(plan: HeadstockPlan, point: Point2D) -> float:
    """Return how far ``point`` sits from the headstock's edges and tip.

    Measured as the fitted outline is laid out: across the neck to each
    side's edge at the point's own distance from the nut, and along the
    neck to the tip (straight to a shaped tip's outline); the smallest
    of the three. The nut is not an edge.
    """
    distance = -point.x
    return min(
        plan.edge_y(distance, 1.0) - point.y,
        point.y - plan.edge_y(distance, -1.0),
        plan.tip_clearance(point),
    )


def _back_z(rows: tuple[tuple[Point3D, ...], ...], x: float, y: float) -> float:
    """Return the neck back's height at ``(x, y)`` from its mesh rows.

    Linear between the two rows either side of ``x`` and across each row;
    0 (the glue face) beyond a row's sides.
    """

    def across(row: tuple[Point3D, ...]) -> float:
        for a, b in zip(row, row[1:], strict=False):
            if a.y <= y <= b.y:
                t = 0.0 if b.y == a.y else (y - a.y) / (b.y - a.y)
                return a.z + (b.z - a.z) * t
        return 0.0

    stations = [row[0].x for row in rows]
    if x <= stations[0]:
        return across(rows[0])
    for index in range(1, len(rows)):
        if x <= stations[index]:
            x0, x1 = stations[index - 1], stations[index]
            t = 0.0 if x1 == x0 else (x - x0) / (x1 - x0)
            return (
                across(rows[index - 1])
                + (across(rows[index]) - across(rows[index - 1])) * t
            )
    return across(rows[-1])


def _frange(start: float, stop: float, step: float) -> list[float]:
    """Return ``start``, ``start + step``, ... up to ``stop``."""
    count = int((stop - start) / step) + 1
    return [start + index * step for index in range(count)]
