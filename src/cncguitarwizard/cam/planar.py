"""Planar helpers shared by the 2.5D toolpath generators.

Everything here works on closed polygons given as ordered ``Point2D``
loops. The key primitive is the *clearance* question — where can the
centre of a disc of a given radius go while the disc stays entirely
inside (or entirely outside) a polygon? It is answered exactly for
horizontal scanlines (``clear_intervals``) and approximately, but
conservatively, for whole contours (``offset_polygon``, one of the
geometry primitives, as the fret markers are drawn with it too).
"""

from __future__ import annotations

import bisect
import math
from collections.abc import Sequence
from dataclasses import dataclass

from ..geometry.primitives import EdgeGrid as EdgeGrid
from ..geometry.primitives import Point2D, point_in_polygon
from ..geometry.primitives import offset_polygon as offset_polygon
from ..geometry.primitives import oriented as oriented
from ..geometry.primitives import segment_distance as segment_distance
from ..geometry.primitives import signed_area as signed_area

Interval = tuple[float, float]

_EPSILON = 1e-9


def polygon_bounds(polygon: Sequence[Point2D]) -> tuple[float, float, float, float]:
    """Return ``(min_x, min_y, max_x, max_y)`` of the polygon."""
    xs = [point.x for point in polygon]
    ys = [point.y for point in polygon]
    return min(xs), min(ys), max(xs), max(ys)


def distance_to_boundary(point: Point2D, polygon: Sequence[Point2D]) -> float:
    """Return the distance from a point to the nearest polygon edge."""
    count = len(polygon)
    return min(
        segment_distance(point, polygon[index], polygon[(index + 1) % count])
        for index in range(count)
    )


def disc_fits(
    point: Point2D,
    polygon: Sequence[Point2D],
    radius: float,
    *,
    inside: bool = True,
) -> bool:
    """Return whether a disc centred at ``point`` lies wholly inside/outside.

    ``inside=True`` asks whether the disc fits inside the polygon;
    ``inside=False`` whether it lies entirely outside it. A disc that
    merely touches the boundary counts as fitting.
    """
    if point_in_polygon(point, polygon) != inside:
        return False
    return distance_to_boundary(point, polygon) >= radius - _EPSILON


def segment_fits(
    start: Point2D,
    end: Point2D,
    polygon: Sequence[Point2D],
    radius: float,
    *,
    inside: bool = True,
    spacing: float = 1.0,
) -> bool:
    """Return whether the disc fits at every sample along a segment."""
    length = math.hypot(end.x - start.x, end.y - start.y)
    steps = max(1, math.ceil(length / spacing))
    for step in range(steps + 1):
        fraction = step / steps
        sample = Point2D(
            start.x + (end.x - start.x) * fraction,
            start.y + (end.y - start.y) * fraction,
        )
        if not disc_fits(sample, polygon, radius, inside=inside):
            return False
    return True


def clear_intervals(
    polygon: Sequence[Point2D],
    y: float,
    radius: float,
    islands: Sequence[Sequence[Point2D]] = (),
) -> list[Interval]:
    """Return the x-intervals on a horizontal line where a disc fits inside.

    The line ``Y = y`` crosses the polygon in a set of inside intervals
    (ray casting). A disc of ``radius`` centred on the line is blocked
    wherever the line passes within ``radius`` of an edge — the
    intersection of the line with that edge's stadium (segment ⊕ disc),
    which is a single interval because a stadium is convex — and inside
    any of the ``islands`` (the walls a pocket leaves standing). The
    result is the inside intervals minus the union of every blocked one.
    """
    blocked: list[Interval] = []

    def crossed(outline: Sequence[Point2D]) -> list[Interval]:
        crossings: list[float] = []
        count = len(outline)
        for index in range(count):
            first = outline[index]
            second = outline[(index + 1) % count]
            if (first.y > y) != (second.y > y):
                crossings.append(
                    first.x
                    + (y - first.y) * (second.x - first.x) / (second.y - first.y)
                )
            stadium = _stadium_interval(first, second, y, radius)
            if stadium is not None:
                blocked.append(stadium)
        crossings.sort()
        return [
            (crossings[index], crossings[index + 1])
            for index in range(0, len(crossings) - 1, 2)
        ]

    inside = crossed(polygon)
    for island in islands:
        blocked.extend(crossed(island))
    return _subtract_intervals(inside, _merge_intervals(blocked))


@dataclass(frozen=True, slots=True)
class PolygonIndex:
    """A polygon as its edge crossings on rows ``step`` apart, for quick
    inside tests however many points it has.

    A point is tested on the row nearest it (to within half a row), by
    counting the crossings left of it.
    """

    bottom: float
    step: float
    left: float
    right: float
    crossings: tuple[tuple[float, ...], ...]

    @classmethod
    def of(cls, polygon: Sequence[Point2D], step: float = 0.25) -> PolygonIndex:
        ys = [p.y for p in polygon]
        bottom = min(ys)
        rows = math.ceil((max(ys) - bottom) / step) + 1
        crossings: list[list[float]] = [[] for _ in range(rows)]
        for a, b in zip(polygon, (*polygon[1:], polygon[0]), strict=True):
            low, high = (a, b) if a.y <= b.y else (b, a)
            first = math.ceil((low.y - bottom) / step)
            last = math.floor((high.y - bottom) / step)
            for row in range(max(first, 0), min(last, rows - 1) + 1):
                y = bottom + row * step
                if low.y <= y < high.y:
                    t = (y - low.y) / (high.y - low.y)
                    crossings[row].append(low.x + (high.x - low.x) * t)
        xs = [p.x for p in polygon]
        return cls(
            bottom,
            step,
            min(xs),
            max(xs),
            tuple(tuple(sorted(row)) for row in crossings),
        )

    def holds(self, point: Point2D) -> bool:
        """Return whether ``point`` lies inside the polygon."""
        if not self.left <= point.x <= self.right:
            return False
        row = round((point.y - self.bottom) / self.step)
        if not 0 <= row < len(self.crossings):
            return False
        return bisect.bisect(self.crossings[row], point.x) % 2 == 1


def simplified(polygon: Sequence[Point2D], tolerance: float) -> tuple[Point2D, ...]:
    """Return a closed polygon with the points it can do without left out.

    Douglas-Peucker on the loop, split at its two furthest-apart points:
    no point left out lies further than ``tolerance`` from the result.
    """
    points = list(polygon)
    if len(points) < 4:
        return tuple(points)
    far = max(
        range(1, len(points)),
        key=lambda index: (
            (points[index].x - points[0].x) ** 2 + (points[index].y - points[0].y) ** 2
        ),
    )

    def keep(run: list[Point2D]) -> list[Point2D]:
        # The run's own ends stay; a point further than the tolerance
        # from the chord between them splits it.
        if len(run) < 3:
            return run
        first, last = run[0], run[-1]
        index, distance = max(
            (
                (index, segment_distance(point, first, last))
                for index, point in enumerate(run[1:-1], start=1)
            ),
            key=lambda item: item[1],
        )
        if distance <= tolerance:
            return [first, last]
        return keep(run[: index + 1])[:-1] + keep(run[index:])

    return tuple(keep(points[: far + 1])[:-1] + keep([*points[far:], points[0]])[:-1])


def _stadium_interval(
    start: Point2D,
    end: Point2D,
    y: float,
    radius: float,
) -> Interval | None:
    """Return where the line ``Y = y`` passes *strictly* within ``radius``.

    A disc that only touches the segment is not blocked, so the line
    exactly one radius away from an edge yields nothing — consistent
    with ``disc_fits``.
    """
    parts: list[Interval] = []
    for centre in (start, end):
        offset = y - centre.y
        if abs(offset) < radius:
            half = math.sqrt(max(0.0, radius * radius - offset * offset))
            parts.append((centre.x - half, centre.x + half))
    dx, dy = end.x - start.x, end.y - start.y
    length = math.hypot(dx, dy)
    if length > 0.0:
        ux, uy = dx / length, dy / length
        nx, ny = -uy, ux
        along = _linear_interval(start.x, (y - start.y) * uy, ux, 0.0, length)
        across = _linear_interval(start.x, (y - start.y) * ny, nx, -radius, radius)
        if along is not None and across is not None:
            low = max(along[0], across[0])
            high = min(along[1], across[1])
            if low <= high:
                parts.append((low, high))
    if not parts:
        return None
    return min(part[0] for part in parts), max(part[1] for part in parts)


def _linear_interval(
    origin_x: float,
    constant: float,
    coefficient: float,
    low: float,
    high: float,
) -> Interval | None:
    """Solve ``low <= constant + coefficient * (x - origin_x) <= high`` for x.

    Returns ``None`` when no x satisfies it and an unbounded interval
    when every x does (the coefficient vanishes and the constant lies
    strictly inside the bounds — sitting exactly on a bound is a touch,
    not a block).
    """
    if abs(coefficient) < 1e-12:
        if low < constant < high:
            return (-math.inf, math.inf)
        return None
    first = origin_x + (low - constant) / coefficient
    second = origin_x + (high - constant) / coefficient
    return (min(first, second), max(first, second))


def _merge_intervals(intervals: list[Interval]) -> list[Interval]:
    """Return the union of intervals as sorted, disjoint intervals."""
    merged: list[Interval] = []
    for low, high in sorted(intervals):
        if merged and low <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], high))
        else:
            merged.append((low, high))
    return merged


def _subtract_intervals(
    keep: list[Interval],
    remove: list[Interval],
) -> list[Interval]:
    """Return the parts of ``keep`` not covered by the disjoint ``remove``."""
    result: list[Interval] = []
    for low, high in keep:
        cursor = low
        for cut_low, cut_high in remove:
            if cut_high <= cursor or cut_low >= high:
                continue
            if cut_low > cursor:
                result.append((cursor, cut_low))
            cursor = max(cursor, cut_high)
            if cursor >= high:
                break
        if cursor < high - _EPSILON:
            result.append((cursor, high))
    return [(low, high) for low, high in result if high - low > _EPSILON]
