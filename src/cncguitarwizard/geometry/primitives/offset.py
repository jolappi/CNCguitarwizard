"""A polygon grown or shrunk evenly, and how far a round cutter reaches in it."""

from __future__ import annotations

import math
from collections.abc import Sequence

from .point2d import Point2D
from .point_in_polygon import point_in_polygon

_EPSILON = 1e-9


def signed_area(polygon: Sequence[Point2D]) -> float:
    """Return the polygon's signed area (positive when counter-clockwise)."""
    total = 0.0
    count = len(polygon)
    for index in range(count):
        first = polygon[index]
        second = polygon[(index + 1) % count]
        total += first.x * second.y - second.x * first.y
    return total / 2.0


def oriented(polygon: Sequence[Point2D], *, clockwise: bool) -> tuple[Point2D, ...]:
    """Return the polygon wound in the requested direction."""
    points = tuple(polygon)
    is_clockwise = signed_area(points) < 0.0
    return points if is_clockwise == clockwise else tuple(reversed(points))


def segment_distance(point: Point2D, start: Point2D, end: Point2D) -> float:
    """Return the distance from a point to a line segment."""
    dx, dy = end.x - start.x, end.y - start.y
    length_sq = dx * dx + dy * dy
    if length_sq == 0.0:
        return math.hypot(point.x - start.x, point.y - start.y)
    t = ((point.x - start.x) * dx + (point.y - start.y) * dy) / length_sq
    t = max(0.0, min(1.0, t))
    return math.hypot(point.x - (start.x + t * dx), point.y - (start.y + t * dy))


def offset_polygon(
    polygon: Sequence[Point2D],
    distance: float,
    *,
    inward: bool,
    arc_spacing: float = 0.5,
    sample_spacing: float = 1.0,
) -> tuple[Point2D, ...]:
    """Return the polygon offset by ``distance`` toward the inside or outside.

    Each edge is shifted along its normal; at vertices where the shifted
    edges pull apart a sampled arc about the vertex fills the gap, and
    where they overlap the point where they cross is added. The
    raw result self-intersects where the shifted edges cross, so every
    candidate point is then checked against the original polygon and
    dropped unless a disc of ``distance`` centred there fits on the
    requested side. What remains is the true offset contour, in order,
    with any region too narrow for the disc left out. An empty tuple
    means the whole polygon is too narrow.

    A point within a micrometre of the one before it is passed over: the
    edge between them has no true direction, and shifted along a
    rounding error's it would add a corner far out (a spike in the
    toolpath).
    """
    points: list[Point2D] = []
    for point in oriented(polygon, clockwise=False):
        if (
            not points
            or math.hypot(point.x - points[-1].x, point.y - points[-1].y) >= 1e-6
        ):
            points.append(point)
    if len(points) > 1 and (
        math.hypot(points[0].x - points[-1].x, points[0].y - points[-1].y) < 1e-6
    ):
        points.pop()
    count = len(points)
    sign = 1.0 if inward else -1.0
    raw: list[Point2D] = []
    for index in range(count):
        first = points[index]
        second = points[(index + 1) % count]
        third = points[(index + 2) % count]
        ux, uy = _unit(first, second)
        nx, ny = -uy * sign, ux * sign
        start = Point2D(first.x + nx * distance, first.y + ny * distance)
        end = Point2D(second.x + nx * distance, second.y + ny * distance)
        raw.extend(_densify(start, end, sample_spacing))
        vx, vy = _unit(second, third)
        mx, my = -vy * sign, vx * sign
        cross = ux * vy - uy * vx
        needs_arc = cross < 0.0 if inward else cross > 0.0
        if not needs_arc:
            # The shifted edges overlap: where they cross is the offset's
            # own corner. Without it a run of short edges (a sampled
            # round corner) would lose every sample to the check below
            # and the contour would cut straight across the corner.
            if abs(cross) > 1e-12:
                gap_x = second.x + mx * distance - end.x
                gap_y = second.y + my * distance - end.y
                along = (gap_x * vy - gap_y * vx) / cross
                onto = (gap_x * uy - gap_y * ux) / cross
                # Only where the shifted edges themselves cross: an edge
                # doubling back on the one before it (a sliver's tip a
                # hundredth of a millimetre long) has its shifted lines
                # cross far out, a corner no disc check drops.
                first_length = math.hypot(second.x - first.x, second.y - first.y)
                second_length = math.hypot(third.x - second.x, third.y - second.y)
                if (
                    -first_length - 1e-9 <= along <= 1e-9
                    and -1e-9 <= onto <= second_length + 1e-9
                ):
                    raw.append(Point2D(end.x + ux * along, end.y + uy * along))
            continue
        start_angle = math.atan2(ny, nx)
        sweep = _signed_sweep(start_angle, math.atan2(my, mx))
        steps = max(1, math.ceil(abs(sweep) * distance / arc_spacing))
        # Place the arc samples on the circumscribed polygon — at the
        # half-step angles, slightly outside the true arc — so every
        # chord between them, and the chords joining the straight
        # offsets at either end, lie on tangents of the arc. A tool
        # following the chords then never comes closer than ``distance``
        # to the vertex.
        step_angle = sweep / steps
        chord_radius = distance / math.cos(abs(step_angle) / 2.0)
        for step in range(steps):
            angle = start_angle + step_angle * (step + 0.5)
            raw.append(
                Point2D(
                    second.x + math.cos(angle) * chord_radius,
                    second.y + math.sin(angle) * chord_radius,
                )
            )
    # disc_fits for each candidate, the polygon's edges found near it
    # through a bucket grid (thousands of candidates by hundreds of edges
    # took a Stratocaster's build seconds).
    edges = EdgeGrid(points, max(distance, 1.0))
    kept: list[Point2D] = []
    for candidate in raw:
        if point_in_polygon(candidate, points) != inward or edges.within(
            candidate, distance - _EPSILON
        ):
            continue
        if (
            kept
            and math.hypot(candidate.x - kept[-1].x, candidate.y - kept[-1].y) < 1e-6
        ):
            continue
        kept.append(candidate)
    if (
        len(kept) > 1
        and math.hypot(kept[0].x - kept[-1].x, kept[0].y - kept[-1].y) < 1e-6
    ):
        kept.pop()
    return tuple(kept) if len(kept) >= 3 else ()


class EdgeGrid:
    """A closed polygon's edges bucketed on a square grid, to find those
    near a point without measuring them all."""

    def __init__(self, polygon: Sequence[Point2D], cell: float) -> None:
        self.cell = cell
        self.edges = list(zip(polygon, (*polygon[1:], polygon[0]), strict=True))
        self.buckets: dict[tuple[int, int], list[int]] = {}
        for index, (a, b) in enumerate(self.edges):
            for key in self._keys(
                min(a.x, b.x), min(a.y, b.y), max(a.x, b.x), max(a.y, b.y)
            ):
                self.buckets.setdefault(key, []).append(index)

    def _keys(
        self, low_x: float, low_y: float, high_x: float, high_y: float
    ) -> list[tuple[int, int]]:
        size = self.cell
        return [
            (column, row)
            for column in range(math.floor(low_x / size), math.floor(high_x / size) + 1)
            for row in range(math.floor(low_y / size), math.floor(high_y / size) + 1)
        ]

    def within(self, point: Point2D, radius: float) -> bool:
        """Return whether any edge comes nearer ``point`` than ``radius``:
        exactly, as every edge that near crosses the square round it."""
        seen: set[int] = set()
        for key in self._keys(
            point.x - radius, point.y - radius, point.x + radius, point.y + radius
        ):
            for index in self.buckets.get(key, ()):
                if index in seen:
                    continue
                seen.add(index)
                if segment_distance(point, *self.edges[index]) < radius:
                    return True
        return False


def _unit(start: Point2D, end: Point2D) -> tuple[float, float]:
    """Return the unit direction from ``start`` to ``end``."""
    dx, dy = end.x - start.x, end.y - start.y
    length = math.hypot(dx, dy)
    if length == 0.0:
        return 1.0, 0.0
    return dx / length, dy / length


def _densify(start: Point2D, end: Point2D, spacing: float) -> list[Point2D]:
    """Return ``start``, evenly spaced interior samples, and ``end``."""
    length = math.hypot(end.x - start.x, end.y - start.y)
    steps = max(1, math.ceil(length / spacing))
    return [
        Point2D(
            start.x + (end.x - start.x) * step / steps,
            start.y + (end.y - start.y) * step / steps,
        )
        for step in range(steps + 1)
    ]


def _signed_sweep(start_angle: float, end_angle: float) -> float:
    """Return the shortest signed rotation from one angle to another."""
    return (end_angle - start_angle + math.pi) % (2.0 * math.pi) - math.pi


def cutter_reaches(
    outline: Sequence[Point2D], radius: float, tip: float, slack: float = 0.05
) -> bool:
    """Return whether a round cutter gets into all of an outline.

    All but its pointed tips: a pocket cut along ``offset_polygon`` leaves
    out what is narrower than the cutter, and where that is a thin part
    between two wider ones, joins them straight across, past the outline.

    Args:
        outline: The closed outline to cut inside.
        radius: The cutter's radius.
        tip: How much of a pointed tip the cutter may leave out, at most.
        slack: How far past the outline the cutter may stray.
    """
    points = oriented(outline, clockwise=False)
    path = offset_polygon(
        points, radius, inward=True, arc_spacing=0.1, sample_spacing=0.25
    )
    if not path:
        return False
    edges = EdgeGrid(points, 1.0)
    for start, end in zip(path, (*path[1:], path[0]), strict=True):
        for point in _densify(start, end, 0.5)[1:-1]:
            if not point_in_polygon(point, points) or edges.within(
                point, radius - slack
            ):
                return False
    reached = EdgeGrid(path, radius + tip)
    return all(reached.within(point, radius + tip) for point in points)
