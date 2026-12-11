"""The ``yin_yang`` fret marker: yin and yang, the light half inlaid.

The board's wood is the dark half. The light half is one piece, its round
head holding a dot of the wood; a light dot is a second piece, set in the
dark half's head. A ring round the circle closes the dark half in, so the
whole circle shows: it is part of the light piece, the dark half (bar its
dot) wood left standing inside it.

Every part is at least the ``least`` width the marker is drawn with, for
the inlay cutter: the dots, the wood and inlay between them and the
heads' edges, and the ring. Each half's tail narrows to nothing; it ends
in a round tip that wide instead. Where a small marker leaves no room for
the ring, it is left out and the light half is a piece of its own.

The points are ``(along, across)`` about the centre, for a circle one
unit across; the halves meet along the across axis, the dark half's head
toward +across.
"""

from __future__ import annotations

import math

from ..primitives import Point2D

YIN_YANG_RING = 0.06
"""The ring's width round the circle, at the least."""

YIN_YANG_DOT = 1.0 / 6.0
"""A dot's radius, as a share of the radius inside the ring."""

YIN_YANG_LEAST = 1.0 / 6.0
"""The most a part's least width may be: the dots and the wood round them
still fit without the ring."""

YIN_YANG_TIP = 0.01
"""A tail's round tip's radius, drawn as designed (``least`` 0)."""

YIN_YANG_SEGMENTS = 96
"""Points round a whole circle."""

Piece = tuple[tuple[Point2D, ...], tuple[tuple[Point2D, ...], ...]]
"""An inlay piece's outline and the wood left standing inside it."""


def yin_yang(least: float) -> tuple[Piece, ...]:
    """Return a yin and yang's pieces, in its unit.

    Args:
        least: The thinnest any part may be drawn, in the unit (0 for as
            designed), at most ``YIN_YANG_LEAST``.

    Returns:
        The light half with the wood it leaves standing (the dark half
        with the ring, the dot in its head), then the light dot.

    Raises:
        ValueError: For a ``least`` outside 0 to ``YIN_YANG_LEAST``.
    """
    if not 0.0 <= least <= YIN_YANG_LEAST + 1e-9:
        raise ValueError(f"least must lie in 0 to {YIN_YANG_LEAST:g}.")
    ring = max(YIN_YANG_RING, least)
    inner = 0.5 - ring
    dot = max(inner * YIN_YANG_DOT, least / 2.0)
    if inner / 2.0 - dot < least:
        # No room for the ring: the circle is the light half's edge.
        inner, ring = 0.5, 0.0
        dot = max(inner * YIN_YANG_DOT, least / 2.0)
    tip = max(YIN_YANG_TIP, least / 2.0)
    dark = _dark_half(inner, tip)
    light_dot = _circle(0.0, inner / 2.0, dot)
    dark_dot = _circle(0.0, -inner / 2.0, dot)
    light: Piece
    if ring > 0.0:
        light = (_circle(0.0, 0.0, 0.5), (dark, dark_dot))
    else:
        # The light half is the dark one turned half round.
        light = (tuple(Point2D(-p.x, -p.y) for p in dark), (dark_dot,))
    return light, (light_dot, ())


def _dark_half(radius: float, tip: float) -> tuple[Point2D, ...]:
    """Return the dark half of a circle ``radius`` across, counter-clockwise.

    Its head the circle half ``radius`` across at ``(0, radius / 2)``; it
    runs down the +along side to its tail beside the light head (at
    ``(0, -radius / 2)``), ending in a round tip ``tip`` in radius.
    """
    head, light_head = Point2D(0.0, radius / 2.0), Point2D(0.0, -radius / 2.0)
    half = radius / 2.0
    # The tip's centre: ``tip`` inside the circle and ``tip`` off the light
    # head, so its round end meets both.
    y = -(radius - 3.0 * tip)
    centre = Point2D(math.sqrt((radius - tip) ** 2 - y * y), y)
    on_circle = math.atan2(centre.y, centre.x)
    on_head = math.atan2(centre.y - light_head.y, centre.x - light_head.x)
    points = [
        # Up the circle from the tip to the top.
        *_arc(Point2D(0.0, 0.0), radius, on_circle, math.pi / 2.0),
        # Round the dark head, down to the middle.
        *_arc(head, half, math.pi / 2.0, 1.5 * math.pi)[1:],
        # Down the light head's side to the tip.
        *_arc(light_head, half, math.pi / 2.0, on_head)[1:],
    ]
    # The round tip, from the light head round to the circle.
    start = math.atan2(points[-1].y - centre.y, points[-1].x - centre.x)
    end = math.atan2(points[0].y - centre.y, points[0].x - centre.x)
    while end <= start:
        end += 2.0 * math.pi
    points += _arc(centre, tip, start, end)[1:-1]
    return tuple(points)


def _arc(centre: Point2D, radius: float, start: float, end: float) -> list[Point2D]:
    """Return points along an arc from angle ``start`` to ``end``, both in."""
    count = max(2, math.ceil(abs(end - start) / (2.0 * math.pi) * YIN_YANG_SEGMENTS))
    return [
        Point2D(
            centre.x + radius * math.cos(start + (end - start) * i / count),
            centre.y + radius * math.sin(start + (end - start) * i / count),
        )
        for i in range(count + 1)
    ]


def _circle(x: float, y: float, radius: float) -> tuple[Point2D, ...]:
    """Return a circle as points, counter-clockwise."""
    return tuple(_arc(Point2D(x, y), radius, 0.0, 2.0 * math.pi)[:-1])
