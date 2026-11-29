"""A part's programs turned a quarter to lie along the machine's Y.

Every part is planned lying along the machine's X (sideways), its length
across the operator. A machine whose X travel is shorter than a part is
long (a 750 x 1000 mm one and an 870 mm neck blank, say) cuts it along Y
instead, and ``machine_blank_axis`` can lay every blank along X or Y
whatever fits: ``fitted_to_machine`` turns all of a part's programs a
quarter about the work zero, so the stock is turned the same way on the
table and nothing else changes.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace

from ..geometry.primitives import Point2D
from .gcode import Setup
from .parameters import MachiningParameters
from .toolpath import Move, Toolpath


@dataclass(frozen=True, slots=True)
class MachineFit:
    """How a part's programs lie on the machine.

    Args:
        setups: The programs, turned when they had to be.
        outlines: Each program's preview outline, turned with it.
        turned: Whether they run along the machine's Y.
        span: How far the tool travels in X and Y, as they now lie.
        fits: Whether that is within the machine's travel; ``None`` when
            the travel is not known.
    """

    setups: tuple[Setup, ...]
    outlines: tuple[tuple[Point2D, ...], ...]
    turned: bool
    span: tuple[float, float]
    fits: bool | None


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


def fitted_to_machine(
    setups: Sequence[Setup],
    outlines: Sequence[tuple[Point2D, ...]],
    parameters: MachiningParameters,
) -> MachineFit:
    """Return a part's programs lying the way the machine is set to take it.

    ``machine_blank_axis`` "x" lays them sideways, along X, as planned;
    "y" turns them a quarter, along Y. "auto" keeps them sideways
    whenever they fit (``machine_x_travel`` and ``machine_y_travel``; an
    empty one limits nothing) and turns them when only that way fits;
    when neither does they stay sideways. A part that does not fit the
    way it lies has its programs' notes say so.

    Args:
        setups: One part's programs, in running order.
        outlines: Each program's preview outline.
        parameters: The machine's travel and which way its blanks lie.

    Returns:
        The programs and outlines as they lie, and how.
    """
    span_x, span_y = program_span(setups)
    axis = parameters.machine_blank_axis
    if axis == "auto":
        turned = not _within(span_x, span_y, parameters) and _within(
            span_y, span_x, parameters
        )
    else:
        turned = axis == "y"
    span = (span_y, span_x) if turned else (span_x, span_y)
    fits = (
        None
        if parameters.machine_x_travel is None and parameters.machine_y_travel is None
        else _within(*span, parameters)
    )
    notes: list[str] = []
    if turned:
        why = (
            f"to fit the machine's {_travel(parameters)} travel"
            if axis == "auto"
            else "as the blank is set to lie along the machine's Y"
        )
        notes.append(
            f"Turned a quarter {why}: the part runs along Y ({span_x:.0f} mm), "
            "the stock turned with it on the table (its X along the machine's "
            "Y, its Y along the machine's -X); the work zero stays where it was."
        )
    if fits is False:
        way = "either way" if axis == "auto" else f"lying along {axis.upper()}"
        notes.append(
            f"Too big for the machine's {_travel(parameters)} travel {way}: "
            f"it needs {span[0]:.0f} x {span[1]:.0f} mm."
        )
    if turned:
        return MachineFit(
            tuple(_turned(setup, notes) for setup in setups),
            tuple(
                tuple(Point2D(_negated(point.y), point.x) for point in outline)
                for outline in outlines
            ),
            True,
            span,
            fits,
        )
    return MachineFit(
        tuple(replace(setup, notes=(*notes, *setup.notes)) for setup in setups),
        tuple(outlines),
        False,
        span,
        fits,
    )


def _within(span_x: float, span_y: float, parameters: MachiningParameters) -> bool:
    """Return whether spans of X and Y fit the machine's travel."""
    x_travel = parameters.machine_x_travel
    y_travel = parameters.machine_y_travel
    return (x_travel is None or span_x <= x_travel) and (
        y_travel is None or span_y <= y_travel
    )


def _travel(parameters: MachiningParameters) -> str:
    """Return the machine's travel as words, e.g. ``"750 x 1000 mm"``."""

    def axis(value: float | None) -> str:
        return "?" if value is None else f"{value:g}"

    return (
        f"{axis(parameters.machine_x_travel)} x {axis(parameters.machine_y_travel)} mm"
    )


def _turned(setup: Setup, notes: Sequence[str]) -> Setup:
    """Return ``setup`` turned a quarter counter-clockwise about its zero.

    The part's X runs along the machine's Y and its Y along the
    machine's -X, the dowels with it; ``notes`` head its notes.
    """
    return replace(
        setup,
        toolpaths=tuple(
            Toolpath(
                path.name,
                tuple(
                    Move(_negated(move.y), move.x, move.z, move.rapid, move.feed)
                    for move in path.moves
                ),
            )
            for path in setup.toolpaths
        ),
        notes=(*notes, *setup.notes),
        reference_points=tuple((_negated(y), x) for x, y in setup.reference_points),
    )


def _negated(value: float) -> float:
    """Return ``-value``, but never -0.0 (written as ``-0.000``)."""
    return 0.0 - value
