"""The scythe fret markers: the reaper's scythe, traced from a builder's own.

Traced from the scythe a builder drew and imported for a guitar: its bent
handle and its blade, a little wider than drawn, upright as the guitar is
played, the blade toward the bass edge. ``scythe`` sets one at every marker
fret; ``scythe_pair`` two at the double-marker ones, as the builder had
them: side by side, the second turned half round (``SCYTHES``).

A drawn symbol (``drawn_symbol``): its handle and blade are drawn no
thinner than the inlay cutter needs, so a small one is bolder. Points are
``(x, y)``, ``x`` across the picture (along the neck) and ``y`` up it, for
a scythe one unit wide.
"""

from __future__ import annotations

from .drawn_symbol import Coordinates, DrawnSymbol, Fill, Part, Pen

SCYTHE_SPAN = 0.86
"""How much of the board's width a scythe, or a pair, spans at most."""

SCYTHE_APART = 0.56
"""How far each of a pair of scythes stands from the pair's middle."""

_BLADE: Coordinates = (
    # Along its back from the heel to the point, then back along its edge.
    (-0.500, 0.962),
    (-0.488, 0.989),
    (-0.466, 1.012),
    (-0.445, 1.030),
    (-0.419, 1.043),
    (-0.347, 1.060),
    (-0.271, 1.066),
    (-0.120, 1.066),
    (0.005, 1.051),
    (0.129, 1.027),
    (0.249, 0.989),
    (0.362, 0.935),
    (0.401, 0.909),
    (0.433, 0.877),
    (0.459, 0.840),
    (0.478, 0.798),
    (0.285, 0.861),
    (0.186, 0.887),
    (0.085, 0.910),
    (-0.022, 0.926),
    (-0.130, 0.932),
    (-0.238, 0.930),
    (-0.366, 0.917),
)
_BLADE_WIDER = 0.018
"""How far each of the two strokes down the blade's middle lies from it:
where strokes are drawn as thin as the cutter allows, the blade stays that
much wider than the handle, twice over."""

_BLADE_MIDDLE: Coordinates = (
    (-0.440, 0.965),
    (-0.260, 0.997),
    (-0.120, 0.999),
    (0.045, 0.980),
    (0.200, 0.943),
    (0.340, 0.888),
)
_HANDLE: Coordinates = (
    (-0.395, -1.010),
    (-0.271, -0.310),
    (-0.265, -0.240),
    (-0.265, -0.180),
    (-0.273, -0.120),
    (-0.429, 0.900),
    (-0.440, 0.965),
)


def _scythe(shift: float, turn: float) -> tuple[Part, ...]:
    """Return a scythe's parts, ``shift`` up the picture and then turned
    half round about its middle (``turn`` -1) or not (1)."""

    def moved(points: Coordinates) -> Coordinates:
        return tuple((turn * x, turn * (y + shift)) for x, y in points)

    # Along the blade's middle, so it is never under least but at its point,
    # where the two strokes meet.
    middle, end = _BLADE_MIDDLE[:-1], _BLADE_MIDDLE[-1:]
    strokes = (
        (*((x, y + side) for x, y in middle), *end)
        for side in (_BLADE_WIDER, -_BLADE_WIDER)
    )
    return (
        Pen(moved(_HANDLE), 0.07, 0.055),
        Fill(moved(_BLADE)),
        *(Pen(moved(stroke), 0.02) for stroke in strokes),
    )


SCYTHE = DrawnSymbol(layers=(_scythe(0.0, 1.0),))
"""A scythe, upright."""

SCYTHES = DrawnSymbol(
    layers=((*_scythe(SCYTHE_APART, 1.0), *_scythe(SCYTHE_APART, -1.0)),)
)
"""Two scythes side by side, the second turned half round."""
