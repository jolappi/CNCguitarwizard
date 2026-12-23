"""The heavy-metal fret marker: a raised fist in a spiked wristband.

A clenched right hand raised toward whoever looks at the guitar, upright
as it is played, the knuckles toward the bass edge and falling away to the
little finger: the thumb folded high across the index and middle fingers,
a line under the fingertips rising to it, and round the wrist a band with
two long spikes either side.

A drawn symbol (``drawn_symbol``), in one piece: the lines between the
fingers, round the thumb and under the fingertips are the board's wood, as
wide as the inlay cutter needs, and stop short of the hand's edge or of one
another, so no finger comes loose. The smaller the fist, the plainer:
first the lines are shorter, and at the last frets, where four fingers and
the lines between them have no room, three are drawn.

Points are ``(x, y)``, ``x`` across the picture (along the neck) and
``y`` up it, for a hand about one unit wide.
"""

from __future__ import annotations

from .drawn_symbol import (
    Coordinates,
    DrawnSymbol,
    Fill,
    WoodLine,
    arc_points,
    curve_points,
)

FIST_SPAN = 0.82
"""How much of the board's width a fist spans at most."""

_LINE = 0.045
"""How wide the lines of wood are, where the cutter does not need them
wider."""

_DETAILED = 0.08
"""The most ``least`` the lines are drawn in full with."""

_FOUR_FINGERS = 0.14
"""The most ``least`` four fingers have room with."""

_KNUCKLE = 0.10
"""The radius of a finger's round corners at the top."""

_BETWEEN_FINGERS = (-0.28, 0.0, 0.28)
_FINGER_TOPS = (0.73, 0.85, 0.93, 0.91)
"""From the little finger to the index one."""


def _finger(left: float, right: float, top: float) -> Fill:
    """Return a finger, square below, its top's corners round."""
    height = top - _KNUCKLE
    return Fill(
        (
            (left, 0.2),
            (right, 0.2),
            *arc_points(right - _KNUCKLE, height, _KNUCKLE, 0.0, 90.0, 7),
            *arc_points(left + _KNUCKLE, height, _KNUCKLE, 90.0, 180.0, 7),
        )
    )


def _spike(side: float, y: float, tip: float) -> Fill:
    """Return a spike out of the wristband at ``y``, its point at ``tip``,
    to the right (``side`` 1) or the left (-1)."""
    return Fill(
        ((side * 0.27, y + 0.105), (side * 0.56, tip), (side * 0.27, y - 0.105))
    )


def _lines(palm: float, thumb: float, little: float, index: float) -> list[Coordinates]:
    """Return the lines of wood of a fist with four fingers.

    Args:
        palm: How far out toward the little finger's edge the line under
            the fingertips starts.
        thumb: How far out toward the other edge the lines over and under
            the thumb end.
        little: How far down the line beside the little finger comes.
        index: How far down the line beside the index finger comes.
    """
    left, middle, right = _BETWEEN_FINGERS
    # Down beside the middle finger, round the thumb's tip and out under it.
    round_tip = arc_points(0.145, 0.425, 0.145, 180.0, 262.0, 9)
    return [
        ((left - 0.02, 1.0), (left, little)),
        ((middle - 0.02, 1.0), (middle, 0.5), *round_tip, (thumb, 0.29)),
        ((right - 0.02, 1.0), (right, index)),
        # Over the thumb, from its tip.
        (*arc_points(0.145, 0.425, 0.145, 180.0, 100.0, 9), (thumb, 0.59)),
        # Under the fingertips, rising to the thumb.
        curve_points((palm, 0.12), (-0.15, 0.10), (-0.05, 0.15), (0.04, 0.32), 10),
    ]


def _fist() -> DrawnSymbol:
    edges = (-0.52, *_BETWEEN_FINGERS, 0.52)
    # The hand under the fingers, down to the wrist: out over the thumb's
    # joint, then the little finger's side.
    hand: Coordinates = (
        *curve_points((0.52, 0.70), (0.57, 0.50), (0.56, 0.30), (0.52, 0.16), 8),
        *curve_points((0.52, 0.16), (0.46, -0.04), (0.25, -0.14), (0.23, -0.40), 10),
        *curve_points(
            (-0.23, -0.40), (-0.25, -0.12), (-0.52, -0.05), (-0.52, 0.20), 12
        ),
        (-0.52, 0.40),
    )
    band = ((-0.30, -0.36), (0.30, -0.36), (0.30, -0.78), (-0.30, -0.78))
    forearm = ((-0.21, -0.70), (0.21, -0.70), (0.23, -0.93), (-0.23, -0.93))
    return DrawnSymbol(
        layers=(
            (
                *(
                    _finger(left, right, top)
                    for left, right, top in zip(
                        edges, edges[1:], _FINGER_TOPS, strict=False
                    )
                ),
                Fill(hand),
                Fill(band),
                Fill(forearm),
                # Side by side, their points spread apart.
                *(
                    _spike(side, y, tip)
                    for side in (1.0, -1.0)
                    for y, tip in ((-0.465, -0.42), (-0.675, -0.72))
                ),
            ),
        ),
        wood=(
            *(
                WoodLine(line, _LINE, _DETAILED)
                for line in _lines(palm=-0.36, thumb=0.38, little=0.28, index=0.76)
            ),
            # Shorter: a line's width of the hand left at every end.
            *(
                WoodLine(line, _LINE, _FOUR_FINGERS)
                for line in _lines(palm=-0.27, thumb=0.30, little=0.42, index=0.87)
            ),
            # Three fingers, and the thumb by the line over it.
            *(
                WoodLine(((x, foot), (x, 1.0)), _LINE, 1.0, _FOUR_FINGERS)
                for x, foot in ((-0.205, 0.74), (0.20, 0.80))
            ),
            WoodLine(
                ((0.65, 0.38), (-0.06, 0.34), (-0.13, 0.26)), _LINE, 1.0, _FOUR_FINGERS
            ),
        ),
    )


FIST = _fist()
"""A raised fist in a spiked wristband, upright."""
