"""The ``bullet_hole`` fret marker: a bullet hole, cracks round a hole.

As a bullet leaves glass: a round hole (the wood left standing in the
middle of the marker), a shattered ring round it and nine cracks running
out from the ring — three straight, four that zigzag like lightning (out,
a sharp step aside, out again), two of those forking. The cracks taper
from their foot to their round tip.

The outline is the cracks and the ring drawn with a round pen of their
width, merged into one piece (marching squares, as a rune's strokes are),
the hole cut out of the middle; an area the cracks close in is filled. No
crack, nor the ring round the hole, is drawn thinner than the ``least``
the marker is drawn with: the inlay cutter must get into every one, so a
small marker's cracks are thicker for their length.

The points are ``(along, across)`` about the hole's centre, for a marker
one unit across: no crack reaches more than half a unit out, its round
tip included.
"""

from __future__ import annotations

import functools
import math

from ..primitives import Point2D, level_loops, point_in_polygon

BULLET_HOLE_CRACKS: tuple[tuple[tuple[float, float], ...], ...] = (
    ((0.163, 0.019), (0.25, 0.019), (0.288, 0.096), (0.394, 0.067)),
    ((0.25, 0.019), (0.374, -0.058)),
    ((0.106, 0.125), (0.245, 0.312)),
    ((0.0, 0.163), (0.019, 0.259), (-0.058, 0.298), (-0.029, 0.398)),
    ((-0.154, 0.067), (-0.365, 0.163)),
    ((-0.115, -0.115), (-0.182, -0.192), (-0.259, -0.144), (-0.326, -0.23)),
    ((-0.182, -0.192), (-0.211, -0.336)),
    ((-0.067, -0.154), (-0.173, -0.355)),
    ((0.125, -0.106), (0.192, -0.182), (0.288, -0.134), (0.336, -0.211)),
)
"""Each crack's centre line, from its foot at the ring to its tip; a fork
starts where the crack it leaves turns."""

BULLET_HOLE_HOLE = 0.11
"""The hole's radius: the wood left standing in the middle."""

BULLET_HOLE_RING = 0.19
"""The shattered ring's outer radius, round the hole."""

BULLET_HOLE_FOOT = 0.107
"""A crack's width at its foot."""

BULLET_HOLE_TIP = 0.075
"""A crack's width at its tip (round, half that across)."""

BULLET_HOLE_LEAST = 0.2
"""The most a crack's least width may be: its tips still within half a
unit of the centre."""

BULLET_HOLE_STEP = 0.02
"""A ``least`` over the tip's own width is rounded up to a step of this,
so a few outlines serve every marker."""

BULLET_HOLE_CELL = 0.008
"""The grid the outline is traced on."""

BULLET_HOLE_TOLERANCE = 0.003
"""How far the outline may stray from its traced one."""


def bullet_hole(least: float) -> tuple[tuple[Point2D, ...], tuple[Point2D, ...]]:
    """Return a bullet hole's outline and its hole, in its unit.

    Args:
        least: The thinnest any crack, or the ring round the hole, may be
            drawn, in the unit (0 for as designed), at most
            ``BULLET_HOLE_LEAST``: over the tip's own width, rounded up to
            a ``BULLET_HOLE_STEP``.

    Returns:
        The outline, counter-clockwise, and the hole in its middle.

    Raises:
        ValueError: For a ``least`` outside 0 to ``BULLET_HOLE_LEAST``.
    """
    if not 0.0 <= least <= BULLET_HOLE_LEAST + 1e-9:
        raise ValueError(f"least must lie in 0 to {BULLET_HOLE_LEAST:g}.")
    if least <= BULLET_HOLE_TIP:
        return _traced(0.0)
    steps = math.ceil(least / BULLET_HOLE_STEP - 1e-9)
    return _traced(min(BULLET_HOLE_LEAST, steps * BULLET_HOLE_STEP))


@functools.cache
def _traced(least: float) -> tuple[tuple[Point2D, ...], tuple[Point2D, ...]]:
    """Return the outline and hole drawn with cracks at least ``least``."""
    tip = max(BULLET_HOLE_TIP, least)
    foot = max(BULLET_HOLE_FOOT, tip)
    ring = max(BULLET_HOLE_RING, BULLET_HOLE_HOLE + least)
    # Each segment with its half-widths at either end, tapering along the
    # crack from its foot to its tip.
    segments = []
    for crack in BULLET_HOLE_CRACKS:
        length = sum(math.dist(a, b) for a, b in zip(crack, crack[1:], strict=False))
        run = 0.0
        for a, b in zip(crack, crack[1:], strict=False):
            start = foot + (tip - foot) * run / length
            run += math.dist(a, b)
            end = foot + (tip - foot) * run / length
            segments.append((a, b, start / 2.0, end / 2.0))

    def level(x: float, y: float) -> float:
        # Negative inside: in the ring or a crack, and out of the hole.
        inside = math.hypot(x, y) - ring
        for (ax, ay), (bx, by), start, end in segments:
            dx, dy = bx - ax, by - ay
            t = ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)
            t = min(1.0, max(0.0, t))
            gap = math.hypot(x - ax - t * dx, y - ay - t * dy) - (
                start + (end - start) * t
            )
            inside = min(inside, gap)
        return max(inside, BULLET_HOLE_HOLE - math.hypot(x, y))

    # The grid shifted off round numbers, its edge clear of the shape.
    cell = BULLET_HOLE_CELL
    corner = -0.5 - 3.382 * cell
    count = math.ceil(1.0 / cell) + 8
    grid = [
        [level(corner + i * cell, corner + j * cell) for j in range(count)]
        for i in range(count)
    ]
    loops = level_loops(grid, corner, corner, cell, BULLET_HOLE_TOLERANCE)
    centre = Point2D(0.0, 0.0)
    outline = max(loops, key=lambda loop: abs(_area(loop)))
    # The hole is the loop round the centre; a closed-in area is filled.
    hole = next(
        loop
        for loop in loops
        if loop is not outline and point_in_polygon(centre, list(loop))
    )
    if _area(outline) < 0.0:
        outline = outline[::-1]
    return tuple(outline), tuple(hole)


def _area(points: tuple[Point2D, ...]) -> float:
    """Return a polygon's signed area (positive counter-clockwise)."""
    return 0.5 * sum(
        a.x * b.y - b.x * a.y
        for a, b in zip(points, (*points[1:], points[0]), strict=True)
    )
