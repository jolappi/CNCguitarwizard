"""Blank sizing and index-pin placement shared by every part."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from ..geometry.primitives import Point2D, point_in_polygon
from .exceptions import ToolpathError
from .parameters import MachiningParameters
from .planar import disc_fits, distance_to_boundary, polygon_bounds

_ROUNDING = 1e-9
"""How far short of its least distance a dowel set by the user may come out:
set exactly at it, a rounding error must not refuse it. The automatic
placing does without, so that no pin moves from where it has been."""


@dataclass(frozen=True, slots=True)
class StockBounds:
    """The rectangular blank: a part outline's bounding box plus a margin."""

    min_x: float
    min_y: float
    max_x: float
    max_y: float

    @classmethod
    def around(cls, outline: Sequence[Point2D], margin: float) -> StockBounds:
        """Return the blank that leaves ``margin`` of waste around ``outline``."""
        min_x, min_y, max_x, max_y = polygon_bounds(outline)
        return cls(min_x - margin, min_y - margin, max_x + margin, max_y + margin)

    @classmethod
    def least(
        cls,
        outline: Sequence[Point2D],
        reach: float,
        pins: Sequence[tuple[float, float]],
        parameters: MachiningParameters,
    ) -> StockBounds:
        """Return the least blank: what the cutters take round ``outline``
        (``reach`` past it) and the dowels, each ``stock_edge_margin``
        inside its edge, with no waste to clamp. Its edges are whole
        millimetres from the first dowel."""
        around = cls.around(outline, reach)
        edge = _pin_edge(parameters)
        xs, ys = zip(*pins, strict=True)
        x, y = pins[0]
        return cls(
            x - math.ceil(x - min(around.min_x, min(xs) - edge)),
            y - math.ceil(y - min(around.min_y, min(ys) - edge)),
            x + math.ceil(max(around.max_x, max(xs) + edge) - x),
            y + math.ceil(max(around.max_y, max(ys) + edge) - y),
        )

    def least_note(self, pin: tuple[float, float], screws: str) -> str:
        """Return what a part's notes say of its least blank (``least``):
        its size, where the first dowel goes on it, and where ``screws``
        may go."""
        x, y = pin
        return (
            f"Held by vacuum, by tape or by screws sunk {screws}, it needs no "
            f"room for clamps: {self.length:.0f} x {self.width:.0f} mm is enough "
            f"for the cuts and the dowels, pin 1 {x - self.min_x:.0f} mm from "
            f"its nut end and the dowels' line {y - self.min_y:.0f} mm from one "
            f"edge and {self.max_y - y:.0f} mm from the other, as the plots show. "
            "No waste is left at the widest point then: a few millimetres more "
            "a side keep it in one piece."
        )

    @property
    def length(self) -> float:
        return self.max_x - self.min_x

    @property
    def width(self) -> float:
        return self.max_y - self.min_y


def _pin_clearance(parameters: MachiningParameters) -> float:
    """Return how far a dowel's centre stays from the part and every cut."""
    return (
        parameters.pin_diameter / 2.0
        + parameters.tool_diameter
        + parameters.index_pin_wall
    )


def _pin_edge(parameters: MachiningParameters) -> float:
    """Return how far a dowel's centre stays inside the blank's edge."""
    return parameters.pin_diameter / 2.0 + parameters.stock_edge_margin


def pin_fits(
    pin: Point2D,
    outline: Sequence[Point2D],
    avoid: Sequence[Sequence[Point2D]],
    parameters: MachiningParameters,
    stock: StockBounds,
    rounding: float = 0.0,
) -> bool:
    """Whether a dowel here stays in the waste, clear of every cut and edge.

    The hole must lie outside the part outline with the tool diameter
    plus ``index_pin_wall`` of wood to the profile cut, equally clear of
    every polygon in ``avoid`` (cavities that reach into the waste, areas
    a surfacing pass sweeps), and ``stock_edge_margin`` inside the blank,
    each less ``rounding``.
    """
    clearance = _pin_clearance(parameters) - rounding
    edge = _pin_edge(parameters) - rounding
    if not (
        stock.min_x + edge <= pin.x <= stock.max_x - edge
        and stock.min_y + edge <= pin.y <= stock.max_y - edge
    ):
        return False
    if not disc_fits(pin, outline, clearance, inside=False):
        return False
    for polygon in avoid:
        if point_in_polygon(pin, polygon):
            return False
        if distance_to_boundary(pin, polygon) < clearance:
            return False
    return True


def automatic_index_pins(
    outline: Sequence[Point2D],
    avoid: Sequence[Sequence[Point2D]],
    parameters: MachiningParameters,
    stock: StockBounds,
    axis_y: float = 0.0,
) -> tuple[tuple[float, float], tuple[float, float]]:
    """Place two dowels on the centerline in the blank's waste.

    The centerline ``Y = 0`` (or the line ``Y = axis_y``, for a part off
    it such as a neck-through body's wing) is scanned across the blank for runs where a
    dowel fits (see ``pin_fits``). Pin 1 is the middle of the first run
    from the nut end, pin 2 the middle of the last run toward the tail.
    Both lie on the centerline, so flipping the blank about it leaves
    them in place, and neither is inside the finished part.

    Raises:
        ToolpathError: If fewer than two separate runs exist.
    """
    step = 0.5
    runs: list[tuple[float, float]] = []
    x = stock.min_x
    current: float | None = None
    while x <= stock.max_x + 1e-9:
        fits = pin_fits(Point2D(x, axis_y), outline, avoid, parameters, stock)
        if fits and current is None:
            current = x
        elif not fits and current is not None:
            runs.append((current, x - step))
            current = None
        x += step
    if current is not None:
        runs.append((current, stock.max_x))
    runs = [run for run in runs if run[1] - run[0] >= parameters.pin_diameter]
    if len(runs) < 2:
        raise ToolpathError(
            "Could not find two waste areas on the centerline for the index "
            "pins; enlarge stock_margin or pass index_pin_positions explicitly."
        )
    first, last = runs[0], runs[-1]
    return (
        ((first[0] + first[1]) / 2.0, axis_y),
        ((last[0] + last[1]) / 2.0, axis_y),
    )


def resolve_index_pins(
    outline: Sequence[Point2D],
    avoid: Sequence[Sequence[Point2D]],
    parameters: MachiningParameters,
    stock: StockBounds,
    axis_y: float = 0.0,
) -> tuple[tuple[tuple[float, float], ...], StockBounds]:
    """Return the pins and the blank they sit in (on ``Y = axis_y``).

    Explicit ``index_pin_positions`` are checked as given. Otherwise the
    pins are placed automatically; when the blank's ``stock_margin`` has
    no room for a dowel beyond an end of the part (a body without a tail
    notch on the centerline, or a neck pocket running out past the body's
    face), the blank is lengthened until a dowel fits past the furthest of
    the part and the cuts in ``avoid`` — at the front end alone, else the
    back end alone, else both — and the search is repeated, so the
    returned blank may be longer than ``StockBounds.around`` gave. With
    ``index_pin_distance`` set, a pin beyond the part's end is then moved
    that far from it (see ``_at_distance``).

    Raises:
        ToolpathError: If the dowels are narrower than the tool that
            drills their holes, or no place for them is found.
    """
    if parameters.pin_diameter < parameters.tool_diameter - 1e-6:
        raise ToolpathError(
            f"The {parameters.pin_diameter:g} mm index pins are narrower than "
            f"the {parameters.tool_diameter:g} mm tool that drills their "
            "holes: set index_pin_diameter to dowels at least as wide, or "
            "leave it empty for dowels as wide as the tool."
        )
    given = stock
    if parameters.index_pin_positions:
        pins: tuple[tuple[float, float], ...] = tuple(
            (x, y) for x, y in parameters.index_pin_positions
        )
    else:
        try:
            pins = automatic_index_pins(outline, avoid, parameters, stock, axis_y)
        except ToolpathError:
            # Room for a whole dowel (and a step of the scan) between the
            # cuts' clearance and the blank's edge margin, at each end.
            reach = (
                _pin_clearance(parameters)
                + _pin_edge(parameters)
                + parameters.pin_diameter
                + 1.0
            )
            ends = [polygon_bounds(outline), *(polygon_bounds(a) for a in avoid)]
            front = min(stock.min_x, min(b[0] for b in ends) - reach)
            back = max(stock.max_x, max(b[2] for b in ends) + reach)
            # The least wood first: the front end alone, the back end
            # alone, then both.
            candidates = (
                StockBounds(front, stock.min_y, stock.max_x, stock.max_y),
                StockBounds(stock.min_x, stock.min_y, back, stock.max_y),
                StockBounds(front, stock.min_y, back, stock.max_y),
            )
            for grown in candidates:
                try:
                    pins = automatic_index_pins(
                        outline, avoid, parameters, grown, axis_y
                    )
                except ToolpathError:
                    if grown is candidates[-1]:
                        raise
                    continue
                stock = grown
                break
        if parameters.index_pin_distance is not None:
            pins, stock = _at_distance(
                pins,
                outline,
                parameters.index_pin_distance,
                _pin_edge(parameters),
                given,
            )
    for x, y in pins:
        if pin_fits(Point2D(x, y), outline, avoid, parameters, stock, _ROUNDING):
            continue
        if parameters.index_pin_distance is not None and not (
            parameters.index_pin_positions
        ):
            # Only a pin moved beyond the part's end can fail here.
            raise ToolpathError(
                f"An index pin {parameters.index_pin_distance:g} mm beyond the "
                "part's end is too close to its cuts: set index_pin_distance "
                "larger, or leave it empty to place the pins automatically."
            )
        raise ToolpathError(
            f"Index pin at ({x}, {y}) would end up inside the finished "
            "part, too close to a cut, or outside the blank."
        )
    return pins, stock


def _at_distance(
    pins: tuple[tuple[float, float], ...],
    outline: Sequence[Point2D],
    distance: float,
    edge: float,
    stock: StockBounds,
) -> tuple[tuple[tuple[float, float], ...], StockBounds]:
    """Return the pins beyond the part's ends ``distance`` from them, and
    ``stock`` lengthened where it must be to hold them ``edge`` inside it.

    A pin within the part's length (the body's horn gap, a tail notch)
    stays where it is.
    """
    min_x, _, max_x, _ = polygon_bounds(outline)
    moved: list[tuple[float, float]] = []
    for x, y in pins:
        if x < min_x:
            x = min_x - distance
        elif x > max_x:
            x = max_x + distance
        moved.append((x, y))
    return tuple(moved), StockBounds(
        min(stock.min_x, min(x for x, _ in moved) - edge),
        stock.min_y,
        max(stock.max_x, max(x for x, _ in moved) + edge),
        stock.max_y,
    )
