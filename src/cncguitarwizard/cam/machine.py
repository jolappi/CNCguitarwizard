"""A part's programs turned to fit the machine's travel.

Every part is planned lying along the machine's X (sideways), its length
across the operator. A machine whose X travel is shorter than a part is
long (a 750 x 1000 mm one and an 870 mm neck blank, say) cuts it along Y
instead, and ``machine_blank_axis`` can lay every blank along X or Y
whatever fits. A small machine that takes a part neither way may still
take it laid diagonally (a 500 mm fretboard on a 460 x 460 mm one).
``fitted_to_machine`` turns all of a part's programs about the work
zero, so the stock is turned the same way on the table and nothing else
changes.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, replace
from typing import Literal

from ..geometry.primitives import Point2D
from .gcode import Setup
from .parameters import MachiningParameters
from .toolpath import Move, Toolpath


@dataclass(frozen=True, slots=True)
class MachineWays:
    """Which ways a part fits the machine's travel.

    Args:
        needs: How far the tool travels in X and Y with the part lying
            sideways, as planned, in mm.
        sideways: Whether it fits that way; ``None`` when the travel is
            not known (it then fits any way).
        lengthways: Whether it fits turned a quarter, along Y; ``None``
            when the travel is not known.
        diagonal: The angle it fits at laid diagonally, in degrees, when
            it fits neither way; else ``None``.
    """

    needs: tuple[float, float]
    sideways: bool | None
    lengthways: bool | None
    diagonal: float | None

    @property
    def best(self) -> float | None:
        """Return the way the part is best laid, as an angle from X.

        Sideways (0) whenever it fits or the travel is not known, else
        lengthways (90), else diagonally; ``None`` when no way fits.
        """
        if self.sideways is not False:
            return 0.0
        if self.lengthways:
            return 90.0
        return self.diagonal

    def fit(self, axis: Literal["auto", "x", "y"]) -> bool | None:
        """Return whether the part fits lying as ``machine_blank_axis`` lays it.

        Args:
            axis: ``"x"`` sideways, ``"y"`` lengthways, ``"auto"`` the
                best way.

        Returns:
            Whether it fits; ``None`` when the travel is not known.
        """
        if self.sideways is None:
            return None
        if axis == "x":
            return self.sideways
        if axis == "y":
            return self.lengthways
        return self.best is not None


@dataclass(frozen=True, slots=True)
class MachineFit:
    """How a part's programs lie on the machine.

    Args:
        setups: The programs, turned when they had to be.
        outlines: Each program's preview outline, turned with it.
        angle: How far they are turned counter-clockwise from lying
            along X, in degrees: 0, 90 along the machine's Y, or between
            when laid diagonally.
        span: How far the tool travels in X and Y, as they now lie.
        fits: Whether that is within the machine's travel; ``None`` when
            the travel is not known.
        ways: Which ways the part fits, whichever way it lies.
    """

    setups: tuple[Setup, ...]
    outlines: tuple[tuple[Point2D, ...], ...]
    angle: float
    span: tuple[float, float]
    fits: bool | None
    ways: MachineWays

    @property
    def turned(self) -> bool:
        """Return whether the programs are turned at all."""
        return self.angle != 0.0


def program_span(setups: Sequence[Setup]) -> tuple[float, float]:
    """Return how far the tool travels in X and in Y over ``setups``.

    Every position the programs visit counts, the work zero and the
    dowels checked at the start included.

    Args:
        setups: One part's programs.

    Returns:
        The X and Y extent, in mm.
    """
    xs = [0.0]
    ys = [0.0]
    for setup in setups:
        for x, y in setup.reference_points:
            xs.append(x)
            ys.append(y)
        for path in setup.toolpaths:
            for move in path.moves:
                xs.append(move.x)
                ys.append(move.y)
    return max(xs) - min(xs), max(ys) - min(ys)


def turned_point(x: float, y: float, angle: float) -> tuple[float, float]:
    """Return a point turned counter-clockwise about the work zero.

    A quarter turn is exact, and no coordinate comes back as -0.0
    (written as ``-0.000``).

    Args:
        x: The point's X, in mm.
        y: The point's Y, in mm.
        angle: How far to turn it, in degrees.

    Returns:
        The turned point's X and Y.
    """
    if angle == 90.0:
        cos, sin = 0.0, 1.0
    else:
        cos, sin = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return round(x * cos - y * sin, 6) + 0.0, round(x * sin + y * cos, 6) + 0.0


def machine_ways(
    setups: Sequence[Setup], parameters: MachiningParameters
) -> MachineWays:
    """Return which ways a part's programs fit the machine's travel.

    Args:
        setups: One part's programs, lying sideways as planned.
        parameters: The machine's travel (``machine_x_travel``,
            ``machine_y_travel``; an empty one limits nothing).

    Returns:
        What the part needs and how it fits.
    """
    span_x, span_y = program_span(setups)
    if parameters.machine_x_travel is None and parameters.machine_y_travel is None:
        return MachineWays((span_x, span_y), None, None, None)
    sideways = _within(span_x, span_y, parameters)
    lengthways = _within(span_y, span_x, parameters)
    diagonal = None if sideways or lengthways else _diagonal(span_x, span_y, parameters)
    return MachineWays((span_x, span_y), sideways, lengthways, diagonal)


def fitted_to_machine(
    setups: Sequence[Setup],
    outlines: Sequence[tuple[Point2D, ...]],
    parameters: MachiningParameters,
) -> MachineFit:
    """Return a part's programs lying the way the machine is set to take it.

    ``machine_blank_axis`` "x" lays them sideways, along X, as planned;
    "y" turns them a quarter, along Y. "auto" keeps them sideways
    whenever they fit (``machine_x_travel`` and ``machine_y_travel``; an
    empty one limits nothing), turns them a quarter when only that way
    fits, and else lays them diagonally at the whole degree leaving the
    most room, if one fits; when none does they stay sideways. A part
    that does not fit the way it lies has its programs' notes say so.

    Args:
        setups: One part's programs, in running order.
        outlines: Each program's preview outline.
        parameters: The machine's travel and which way its blanks lie.

    Returns:
        The programs and outlines as they lie, and how.
    """
    ways = machine_ways(setups, parameters)
    axis = parameters.machine_blank_axis
    if axis == "x":
        angle = 0.0
    elif axis == "y":
        angle = 90.0
    else:
        angle = ways.best or 0.0
    lying = tuple(_turned(setup, angle) for setup in setups) if angle else setups
    span = program_span(lying)
    fits = ways.fit(axis)
    notes: list[str] = []
    if angle == 90.0:
        why = (
            f"to fit the machine's {_travel(parameters)} travel"
            if axis == "auto"
            else "as the blank is set to lie along the machine's Y"
        )
        notes.append(
            f"Turned a quarter {why}: the part runs along Y "
            f"({ways.needs[0]:.0f} mm), "
            "the stock turned with it on the table (its X along the machine's "
            "Y, its Y along the machine's -X); the work zero stays where it was."
        )
    elif angle:
        notes.append(
            f"Laid diagonally to fit the machine's {_travel(parameters)} "
            f"travel: turned {angle:g} degrees counter-clockwise from the "
            "machine's X, the stock turned with it on the table (set by its "
            "dowels); the work zero stays where it was."
        )
    if fits is False:
        way = "either way" if axis == "auto" else f"lying along {axis.upper()}"
        notes.append(
            f"Too big for the machine's {_travel(parameters)} travel {way}: "
            f"it needs {span[0]:.0f} x {span[1]:.0f} mm."
        )
    return MachineFit(
        tuple(replace(setup, notes=(*notes, *setup.notes)) for setup in lying),
        tuple(
            tuple(Point2D(*turned_point(point.x, point.y, angle)) for point in outline)
            if angle
            else outline
            for outline in outlines
        ),
        angle,
        span,
        fits,
        ways,
    )


def _within(span_x: float, span_y: float, parameters: MachiningParameters) -> bool:
    """Return whether spans of X and Y fit the machine's travel."""
    x_travel = parameters.machine_x_travel
    y_travel = parameters.machine_y_travel
    return (x_travel is None or span_x <= x_travel) and (
        y_travel is None or span_y <= y_travel
    )


def _diagonal(
    span_x: float, span_y: float, parameters: MachiningParameters
) -> float | None:
    """Return the whole degree a part fits the machine at, laid diagonally.

    The part's span is taken as a rectangle: turned, it reaches
    ``span_x * cos + span_y * sin`` along X and ``span_x * sin + span_y *
    cos`` along Y, never less than its programs do. Of the angles 1 to
    89 at which that fits, the one leaving the most room on the tighter
    side; ``None`` when none does.
    """
    x_travel = parameters.machine_x_travel or math.inf
    y_travel = parameters.machine_y_travel or math.inf
    best: tuple[float, float] | None = None
    for angle in range(1, 90):
        cos, sin = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        room = min(
            x_travel - (span_x * cos + span_y * sin),
            y_travel - (span_x * sin + span_y * cos),
        )
        if room >= 0.0 and (best is None or room > best[1]):
            best = (float(angle), room)
    return None if best is None else best[0]


def _travel(parameters: MachiningParameters) -> str:
    """Return the machine's travel as words, e.g. ``"750 x 1000 mm"``."""

    def axis(value: float | None) -> str:
        return "?" if value is None else f"{value:g}"

    return (
        f"{axis(parameters.machine_x_travel)} x {axis(parameters.machine_y_travel)} mm"
    )


def _turned(setup: Setup, angle: float) -> Setup:
    """Return ``setup`` turned ``angle`` degrees counter-clockwise about
    its zero, the dowels with it."""
    return replace(
        setup,
        toolpaths=tuple(
            Toolpath(
                path.name,
                tuple(
                    Move(
                        *turned_point(move.x, move.y, angle),
                        move.z,
                        move.rapid,
                        move.feed,
                    )
                    for move in path.moves
                ),
            )
            for path in setup.toolpaths
        ),
        reference_points=tuple(
            turned_point(x, y, angle) for x, y in setup.reference_points
        ),
    )
