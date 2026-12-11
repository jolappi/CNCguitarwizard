"""The ``x_mark`` fret marker: X marks the spot.

A treasure map's X: two strokes crossing, drawn with a round pen
(``stroke_outlines``) as a rune's are, in one piece.

The points are ``(along, across)`` about its centre, for an X one unit
across: each stroke corner to corner, its round ends within the unit.
"""

from __future__ import annotations

import functools

from ..primitives import Point2D, stroke_outlines

X_MARK_STROKE = 0.16
"""A stroke's width, as a share of the X's size."""

X_MARK_CELL = 0.01
"""The grid the outline is traced on."""

X_MARK_TOLERANCE = 0.002
"""How far the outline may stray from its traced one."""


@functools.cache
def x_mark() -> tuple[Point2D, ...]:
    """Return the X's outline, counter-clockwise, in its unit."""
    reach = 0.5 - X_MARK_STROKE / 2.0
    strokes = (
        (Point2D(-reach, -reach), Point2D(reach, reach)),
        (Point2D(-reach, reach), Point2D(reach, -reach)),
    )
    (outline,) = stroke_outlines(
        strokes, X_MARK_STROKE / 2.0, X_MARK_CELL, X_MARK_TOLERANCE
    )
    return outline
