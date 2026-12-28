"""Point-in-polygon containment test."""

from __future__ import annotations

from collections.abc import Sequence

from .point2d import Point2D


def row_crossings(polygon: Sequence[Point2D], y: float) -> list[float]:
    """Return the X of every edge a horizontal line at ``y`` crosses.

    A point on that line is inside the polygon when an odd number of them
    lie beyond it, so many points on one line need the edges only once.

    Args:
        polygon: Ordered vertices of one closed polygon loop.
        y: The line's height.

    Returns:
        The crossings' X, in the edges' order.
    """
    crossings = []
    count = len(polygon)
    for index in range(count):
        first = polygon[index]
        second = polygon[(index + 1) % count]
        if (first.y > y) != (second.y > y):
            crossings.append(
                (second.x - first.x) * (y - first.y) / (second.y - first.y) + first.x
            )
    return crossings


def point_in_polygon(point: Point2D, polygon: Sequence[Point2D]) -> bool:
    """Return whether a point lies inside a closed polygon.

    Uses the standard ray-casting algorithm: a point is inside when a
    ray cast from it to infinity crosses the polygon boundary an odd
    number of times. Points exactly on the boundary may resolve either
    way; callers that need a safety margin should shrink the polygon
    (or the test point's offset from it) before calling this.

    Args:
        point: The point to test.
        polygon: Ordered vertices of one closed polygon loop.

    Returns:
        True if the point lies inside the polygon.
    """
    beyond = [x for x in row_crossings(polygon, point.y) if point.x < x]
    return len(beyond) % 2 == 1
