"""Geometry models specific to guitar neck construction."""

from .back_surface import NeckBackSurface, straight_span
from .back_transition import (
    DEFAULT_HEEL_LINES,
    DEFAULT_ROOT_LINES,
    BackTransition,
    default_transition_lines,
)
from .centerline import Centerline
from .drawn_lines import drawn_back_line, drawn_whole, mirrored_line
from .headstock import (
    HeadstockAngleReference,
    HeadstockPlan,
    HeadstockSolid,
    Side,
    TunerHole,
    TunerLayout,
)
from .locking_nut import LOCKING_NUT_SPECS, LockingNut, LockingNutSpec
from .loft import neck_loft_rows
from .nut_jig import NutJigSlot, NutSlotJig
from .outline import NeckOutline
from .reinforcement import CarbonRods
from .side_profile import (
    NeckBackCrossSection,
    NeckProfileStation,
    NeckProfileStations,
    NeckSideProfile,
)
from .truss_rod import TrussRodChannel
from .vintage_rod import VintageTrussRod
from .volute import Volute, default_volute_lines, side_share

__all__ = [
    "BackTransition",
    "CarbonRods",
    "Centerline",
    "DEFAULT_HEEL_LINES",
    "DEFAULT_ROOT_LINES",
    "HeadstockAngleReference",
    "HeadstockPlan",
    "HeadstockSolid",
    "LOCKING_NUT_SPECS",
    "LockingNut",
    "LockingNutSpec",
    "NeckOutline",
    "NeckBackCrossSection",
    "NeckBackSurface",
    "NeckProfileStation",
    "NeckProfileStations",
    "NeckSideProfile",
    "NutJigSlot",
    "NutSlotJig",
    "Side",
    "TunerHole",
    "TunerLayout",
    "TrussRodChannel",
    "VintageTrussRod",
    "Volute",
    "default_transition_lines",
    "default_volute_lines",
    "drawn_back_line",
    "drawn_whole",
    "mirrored_line",
    "neck_loft_rows",
    "side_share",
    "straight_span",
]
