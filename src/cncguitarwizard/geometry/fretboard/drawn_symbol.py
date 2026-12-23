"""Symbols drawn with a round pen, filled shapes and bands, traced whole.

A drawn symbol is a picture: strokes of a round pen (``Pen``), filled
polygons (``Fill``) and triangles drawn as bands with sharp corners
(``TriangleBand``), merged into the inlay's pieces by tracing where they
lie (marching squares, as a rune's strokes are), with round dots and lines
of the board's wood left standing in them (``WoodDot``, ``WoodLine``).

It is drawn for the size it is cut at: no stroke or band is drawn
thinner than the ``least`` it is drawn with, so the inlay cutter gets
into every one; wood left standing only while ``least`` is no more
than its ``until``; and a piece, or wood closed in by the strokes, narrower
than ``least`` across is left out (the piece dropped, the wood filled).

Its parts may lie in layers woven together, as a valknut's triangles
are: each layer passes under the one before it, the first under the
last, with a gap of the board's wood either side of the one on top
(``DrawnSymbol.gap``).

Points are ``(x, y)``: ``x`` across the picture (along the neck), ``y``
up it.
"""

from __future__ import annotations

import functools
import math
from collections.abc import Callable
from dataclasses import dataclass

from ..primitives import Point2D, level_loops, point_in_polygon

DRAWN_LEAST = 0.2
"""The most ``least`` a symbol is drawn with: no stroke under a fifth of
its picture's width (about the width of the box it fits in)."""

DRAWN_STEP = 0.02
"""A ``least`` is rounded up to a step of this."""

DRAWN_CELL = 0.008
"""The grid a symbol is traced on."""

DRAWN_TOLERANCE = 0.003
"""How far an outline may stray from its traced one."""

Coordinates = tuple[tuple[float, float], ...]
Loop = tuple[Point2D, ...]
Piece = tuple[Loop, tuple[Loop, ...]]
"""A piece's outline, counter-clockwise, and the wood left inside it."""


@dataclass(frozen=True, slots=True)
class Pen:
    """A stroke of a round pen along ``points``.

    Attributes:
        points: The stroke's centre line, two points or more.
        width: Its width at the first point.
        end_width: Its width at the last point, tapering evenly along it
            (``None`` for as wide as at the first).
    """

    points: Coordinates
    width: float
    end_width: float | None = None


@dataclass(frozen=True, slots=True)
class Fill:
    """A filled polygon.

    Attributes:
        points: Its corners, either way round.
    """

    points: Coordinates


@dataclass(frozen=True, slots=True)
class TriangleBand:
    """An equilateral triangle, pointing up, drawn as a band.

    Its corners are sharp, inside and out.

    Attributes:
        centre: The triangle's centre.
        radius: How far its band's middle line's corners lie from the
            centre.
        width: The band's width, square to its sides.
    """

    centre: tuple[float, float]
    radius: float
    width: float


@dataclass(frozen=True, slots=True)
class WoodDot:
    """A round dot of the board's wood left standing in the inlay.

    Attributes:
        centre: Its middle.
        diameter: Its diameter.
        until: The most ``least`` it is drawn with: on a smaller symbol it
            is left out, it or the inlay round it too thin to cut.
    """

    centre: tuple[float, float]
    diameter: float
    until: float


@dataclass(frozen=True, slots=True)
class WoodLine:
    """A line of the board's wood left standing in the inlay, round-ended.

    Attributes:
        points: Its middle line, two points or more.
        width: Its width, never under ``least``: the cutter gets into it
            from the edge it starts at.
        until: The most ``least`` it is drawn with, as a ``WoodDot``'s.
        beyond: Drawn only with more ``least`` than this: a plainer line
            in the place of those too fine for a smaller symbol.
    """

    points: Coordinates
    width: float
    until: float
    beyond: float = -1.0


Part = Pen | Fill | TriangleBand


@dataclass(frozen=True, slots=True)
class DrawnSymbol:
    """A picture drawn from parts, in layers.

    Attributes:
        layers: The parts, layer by layer; one layer when nothing is
            woven.
        wood: The dots and lines of the board's wood left standing in it.
        gap: The gap of wood beside a layer where the next passes under
            it (0 for layers merged, not woven). Never under ``least``.
        gap_until: The most ``least`` the layers are woven at: on a
            smaller symbol they are merged.

    Raises:
        ValueError: For no part, or a gap with fewer than three layers.
    """

    layers: tuple[tuple[Part, ...], ...]
    wood: tuple[WoodDot | WoodLine, ...] = ()
    gap: float = 0.0
    gap_until: float = 0.0

    def __post_init__(self) -> None:
        if not any(self.layers):
            raise ValueError("A drawn symbol needs a part.")
        if self.gap > 0.0 and len(self.layers) < 3:
            # Two, each would pass under the other.
            raise ValueError("Only three layers or more are woven.")


def arc_points(
    cx: float,
    cy: float,
    radius: float,
    start: float,
    end: float,
    count: int,
) -> Coordinates:
    """Return ``count`` points along an arc, its angles in degrees."""
    points = []
    for k in range(count):
        angle = math.radians(start + (end - start) * k / (count - 1))
        points.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
    return tuple(points)


def curve_points(
    start: tuple[float, float],
    first: tuple[float, float],
    second: tuple[float, float],
    end: tuple[float, float],
    count: int = 16,
) -> Coordinates:
    """Return ``count`` points along a cubic Bézier curve."""
    points = []
    for k in range(count):
        t = k / (count - 1)
        u = 1.0 - t
        points.append(
            tuple(
                u**3 * a + 3.0 * u * u * t * b + 3.0 * u * t * t * c + t**3 * d
                for a, b, c, d in zip(start, first, second, end, strict=True)
            )
        )
    return tuple((x, y) for x, y in points)


def drawn_pieces(symbol: DrawnSymbol, least: float) -> tuple[Piece, ...]:
    """Return a symbol's pieces, drawn with ``least`` at the least.

    Args:
        symbol: The picture.
        least: The thinnest a stroke may be, in the picture's unit (0 for
            as drawn), at most ``DRAWN_LEAST``; rounded up to a
            ``DRAWN_STEP``.

    Returns:
        Each piece's outline, counter-clockwise, with the wood left inside
        it, about the middle of ``drawn_box``.

    Raises:
        ValueError: For a ``least`` outside 0 to ``DRAWN_LEAST``.
    """
    if not 0.0 <= least <= DRAWN_LEAST + 1e-9:
        raise ValueError(f"least must lie in 0 to {DRAWN_LEAST:g}.")
    steps = math.ceil(least / DRAWN_STEP - 1e-9)
    drawn = _traced(symbol, round(min(DRAWN_LEAST, steps * DRAWN_STEP), 6))
    left, bottom, right, top = _drawn_bounds(symbol)
    cx, cy = (left + right) / 2.0, (bottom + top) / 2.0

    def moved(loop: Loop) -> Loop:
        return tuple(Point2D(p.x - cx, p.y - cy) for p in loop)

    return tuple(
        (moved(outline), tuple(moved(hole) for hole in holes))
        for outline, holes in drawn
    )


def drawn_box(symbol: DrawnSymbol) -> tuple[float, float]:
    """Return the width and height of the box a symbol fits in.

    Every drawing of it (any ``least``) fits in it, about its middle; the
    thickest drawing fills it but for a tracing cell all round.
    """
    left, bottom, right, top = _drawn_bounds(symbol)
    return right - left, top - bottom


@functools.cache
def _traced(symbol: DrawnSymbol, least: float) -> tuple[Piece, ...]:
    """Return a symbol traced with ``least``, in its picture's place."""
    return trace(symbol, least, DRAWN_CELL, DRAWN_TOLERANCE)


@functools.cache
def _drawn_bounds(symbol: DrawnSymbol) -> tuple[float, float, float, float]:
    """Return the box round a symbol's thickest drawing.

    A cell wider all round: a thinner drawing lies within the thickest,
    but its tracing may stray past it by a little less.
    """
    points = [p for outline, _ in _traced(symbol, DRAWN_LEAST) for p in outline]
    return (
        min(p.x for p in points) - DRAWN_CELL,
        min(p.y for p in points) - DRAWN_CELL,
        max(p.x for p in points) + DRAWN_CELL,
        max(p.y for p in points) + DRAWN_CELL,
    )


def trace(
    symbol: DrawnSymbol, least: float, cell: float, tolerance: float
) -> tuple[Piece, ...]:
    """Return a drawn symbol's pieces, drawn with ``least`` at the least.

    Args:
        symbol: The picture.
        least: The thinnest a stroke, a band or a gap may be (0 for as
            drawn).
        cell: The grid the outline is traced on.
        tolerance: How far an outline may stray from the traced one.

    Returns:
        Each piece's outline, counter-clockwise, with the wood left
        inside it; the largest first.
    """
    woven = symbol.gap > 0.0 and least <= symbol.gap_until
    gap = max(symbol.gap, least) if woven else 0.0
    # Far from a part its distance is only needed to a few cells, and to
    # a gap beside it (where it also bounds how deep inside the layer
    # under it a point may be: half of least, for a piece's width, must
    # stay within): beyond, a part is skipped.
    far = gap + least / 2.0 + 3.0 * cell
    # A stroke or band drawn a tolerance thicker than least, which its
    # traced outline may take off.
    drawn = least + tolerance if least > 0.0 else 0.0
    layers = [[_shape(part, drawn, far) for part in layer] for layer in symbol.layers]
    wood = [
        _shape(
            Pen((mark.centre, mark.centre), mark.diameter)
            if isinstance(mark, WoodDot)
            else Pen(mark.points, max(mark.width, drawn)),
            0.0,
            far,
        )
        for mark in symbol.wood
        if least <= mark.until and (isinstance(mark, WoodDot) or least > mark.beyond)
    ]

    def level(x: float, y: float) -> float:
        # Negative inside the inlay.
        own = []
        for layer in layers:
            value = far
            for (left, bottom, right, top), distance in layer:
                if left - far < x < right + far and bottom - far < y < top + far:
                    value = min(value, distance(x, y))
            own.append(value)
        inside = far
        for index, value in enumerate(own):
            if woven:
                # Under the layer before it: a gap of wood beside that one.
                value = max(value, gap - own[index - 1])
            inside = min(inside, value)
        for (left, bottom, right, top), distance in wood:
            if left - far < x < right + far and bottom - far < y < top + far:
                inside = max(inside, -distance(x, y))
        return inside

    bounds = [bound for layer in layers for bound, _ in layer]
    # The grid shifted off round numbers, its edge clear of the shape.
    left = min(bound[0] for bound in bounds) - far - 2.382 * cell
    bottom = min(bound[1] for bound in bounds) - far - 2.382 * cell
    columns = math.ceil((max(bound[2] for bound in bounds) + far - left) / cell) + 3
    rows = math.ceil((max(bound[3] for bound in bounds) + far - bottom) / cell) + 3
    grid = [
        [level(left + i * cell, bottom + j * cell) for j in range(rows)]
        for i in range(columns)
    ]
    loops = level_loops(grid, left, bottom, cell, tolerance)

    def wide(loop: Loop, sign: float) -> bool:
        # Some point in it at least half of least from its edge, less a
        # cell (a stroke least wide has its middle between grid points),
        # and half a cell at the least (no sliver of the grid's own): the
        # grid's level never overstates how far the edge is.
        reach = max(least / 2.0 - cell, cell / 2.0)
        xs = [p.x for p in loop]
        ys = [p.y for p in loop]
        for i in range(int((min(xs) - left) / cell), int((max(xs) - left) / cell) + 2):
            for j in range(
                int((min(ys) - bottom) / cell), int((max(ys) - bottom) / cell) + 2
            ):
                if sign * grid[i][j] >= reach and point_in_polygon(
                    Point2D(left + i * cell, bottom + j * cell), loop
                ):
                    return True
        return False

    # How many loops each lies in: a piece in none (or two), a hole in one.
    depth = {
        id(loop): sum(
            other is not loop and point_in_polygon(loop[0], other) for other in loops
        )
        for loop in loops
    }
    pieces = []
    for loop in loops:
        if depth[id(loop)] % 2 or not wide(loop, -1.0):
            continue
        holes: list[Loop] = []
        for hole in sorted(loops, key=lambda hole: -abs(_area(hole))):
            if (
                depth[id(hole)] == depth[id(loop)] + 1
                and point_in_polygon(hole[0], loop)
                and wide(hole, 1.0)
                and _clear(hole, (loop, *holes), least)
            ):
                holes.append(hole)
        pieces.append((loop if _area(loop) > 0.0 else loop[::-1], tuple(holes)))
    pieces.sort(key=lambda piece: -_area(piece[0]))
    return tuple(pieces)


Bounds = tuple[float, float, float, float]


def _shape(
    part: Part, least: float, far: float
) -> tuple[Bounds, Callable[[float, float], float]]:
    """Return a part's bounds and its distance, drawn with ``least``.

    The distance is negative inside the part, and never more than the
    distance to its edge; ``far`` where that is ``far`` or more.
    """
    if isinstance(part, Pen):
        start = max(part.width, least) / 2.0
        end = max(part.width if part.end_width is None else part.end_width, least)
        end /= 2.0
        points = part.points
        length = sum(math.dist(a, b) for a, b in zip(points, points[1:], strict=False))
        length = length or 1.0  # A dot: a stroke that goes nowhere.
        segments = []
        run = 0.0
        for a, b in zip(points, points[1:], strict=False):
            first = start + (end - start) * run / length
            run += math.dist(a, b)
            last = start + (end - start) * run / length
            reach = max(first, last) + far
            box = (
                min(a[0], b[0]) - reach,
                min(a[1], b[1]) - reach,
                max(a[0], b[0]) + reach,
                max(a[1], b[1]) + reach,
            )
            segments.append((a, b, first, last, box))

        def pen(x: float, y: float) -> float:
            distance = far
            for a, b, first, last, (left, bottom, right, top) in segments:
                if left < x < right and bottom < y < top:
                    t = _along(x, y, a, b)
                    gap = math.hypot(
                        x - a[0] - t * (b[0] - a[0]), y - a[1] - t * (b[1] - a[1])
                    )
                    distance = min(distance, gap - (first + (last - first) * t))
            return distance

        widest = max(start, end)
        return _bounds(points, widest), pen
    if isinstance(part, Fill):
        corners = part.points
        return _bounds(corners, 0.0), lambda x, y: _signed(x, y, corners)
    width = max(part.width, least)
    outer = _triangle(part.centre, part.radius + width)
    inner = _triangle(part.centre, part.radius - width)
    return _bounds(outer, 0.0), lambda x, y: max(
        _signed(x, y, outer), -_signed(x, y, inner)
    )


def _triangle(centre: tuple[float, float], radius: float) -> Coordinates:
    """Return an upward equilateral triangle's corners."""
    cx, cy = centre
    return tuple(
        (
            cx + radius * math.cos(math.radians(90.0 + 120.0 * k)),
            cy + radius * math.sin(math.radians(90.0 + 120.0 * k)),
        )
        for k in range(3)
    )


def _bounds(points: Coordinates, margin: float) -> Bounds:
    """Return the box round ``points``, ``margin`` wider all round."""
    xs = [x for x, _ in points]
    ys = [y for _, y in points]
    return min(xs) - margin, min(ys) - margin, max(xs) + margin, max(ys) + margin


def _along(x: float, y: float, a: tuple[float, float], b: tuple[float, float]) -> float:
    """Return how far along segment ``ab`` (0 to 1) is nearest ``(x, y)``."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = dx * dx + dy * dy
    if length == 0.0:
        return 0.0
    return min(1.0, max(0.0, ((x - a[0]) * dx + (y - a[1]) * dy) / length))


def _segment(
    x: float, y: float, a: tuple[float, float], b: tuple[float, float]
) -> float:
    """Return the distance from ``(x, y)`` to segment ``ab``."""
    t = _along(x, y, a, b)
    return math.hypot(x - a[0] - t * (b[0] - a[0]), y - a[1] - t * (b[1] - a[1]))


def _clear(hole: Loop, others: tuple[Loop, ...], least: float) -> bool:
    """Return whether wood is left in a hole as the inlay's layout keeps it.

    Measured on the traced outlines themselves, as the layout measures
    them: the hole ``least`` wide across, and every corner of it
    ``least`` from the outline round it and the holes kept before it (a
    stroke's thin neck where two strokes only just touch filled in).
    """
    xs = [p.x for p in hole]
    ys = [p.y for p in hole]
    if min(max(xs) - min(xs), max(ys) - min(ys)) < least:
        return False
    return all(
        _segment(p.x, p.y, (a.x, a.y), (b.x, b.y)) >= least
        for other in others
        for a, b in zip(other, (*other[1:], other[0]), strict=True)
        for p in hole
    )


def _signed(x: float, y: float, corners: Coordinates) -> float:
    """Return the distance from ``(x, y)`` to a polygon, negative inside."""
    distance = math.inf
    inside = False
    previous = corners[-1]
    for corner in corners:
        distance = min(distance, _segment(x, y, previous, corner))
        (xa, ya), (xb, yb) = previous, corner
        if (ya > y) != (yb > y) and x < xa + (xb - xa) * (y - ya) / (yb - ya):
            inside = not inside
        previous = corner
    return -distance if inside else distance


def _area(points: Loop) -> float:
    """Return a polygon's signed area (positive counter-clockwise)."""
    return 0.5 * sum(
        a.x * b.y - b.x * a.y
        for a, b in zip(points, (*points[1:], points[0]), strict=True)
    )
