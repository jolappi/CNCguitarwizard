"""The playing card fret markers: a spade, a heart, a diamond and a club.

Each is one piece, symmetric and upright as the guitar is played. The
spade's and the club's stems are drawn for the size they are cut at: a
small one's is thicker, never too thin for the inlay cutter.

Points are ``(x, y)``, ``x`` across the suit (along the neck) and ``y`` up
it, about its middle, for a suit one unit wide (a diamond a little less).
"""

from __future__ import annotations

import functools
import math

from ..primitives import Point2D
from .drawn_symbol import Coordinates, arc_points, curve_points

CARD_SUITS: tuple[str, ...] = ("card_spade", "card_heart", "card_diamond", "card_club")
"""Each suit's marker, in the order the ``card_suits`` style sets them
along the board."""

CARD_STEM = 0.11
"""A spade's or club's stem where it is thinnest, on a large marker."""

CARD_STEM_MOST = 0.2
"""The thickest a small marker's stem is drawn."""

_curve = functools.partial(curve_points, count=24)
"""A curve in steps too small to see on the largest marker."""


def card_suit(name: str, least: float) -> tuple[Point2D, ...]:
    """Return a suit's outline, counter-clockwise.

    Args:
        name: One of ``CARD_SUITS``.
        least: The thinnest its stem may be, at most ``CARD_STEM_MOST``.

    Raises:
        ValueError: For an unknown suit, or a ``least`` outside 0 to
            ``CARD_STEM_MOST``.
    """
    if name not in CARD_SUITS:
        raise ValueError(f"Unknown card suit {name!r}.")
    if not 0.0 <= least <= CARD_STEM_MOST:
        raise ValueError(f"least must lie in 0 to {CARD_STEM_MOST:g}.")
    stem = max(CARD_STEM, least) / 2.0
    # The right half's edge, from the top down.
    right = {
        "card_spade": _spade,
        "card_heart": _heart,
        "card_diamond": _diamond,
        "card_club": _club,
    }[name](stem)
    left = [Point2D(-x, y) for x, y in right]
    # A point on the middle line once only.
    return (*left, *(Point2D(x, y) for x, y in reversed(right) if x > 1e-9))


def _spade(stem: float) -> Coordinates:
    return (
        *_curve((0.0, 0.61), (0.13, 0.29), (0.5, 0.11), (0.5, -0.19)),
        *_curve((0.5, -0.19), (0.5, -0.34), (0.4, -0.42), (0.28, -0.42))[1:],
        *_curve((0.28, -0.42), (0.18, -0.42), (stem + 0.03, -0.37), (stem, -0.28))[1:],
        *_stem(stem, -0.28, -0.61)[1:],
    )


def _heart(_: float) -> Coordinates:
    return (
        *_curve((0.0, 0.345), (0.05, 0.49), (0.14, 0.575), (0.26, 0.575)),
        *_curve((0.26, 0.575), (0.4, 0.575), (0.5, 0.46), (0.5, 0.29))[1:],
        *_curve((0.5, 0.29), (0.5, -0.01), (0.15, -0.19), (0.0, -0.575))[1:],
    )


def _diamond(_: float) -> Coordinates:
    # Its sides curving in a little, as a card's do.
    return (
        *_curve((0.0, 0.62), (0.12, 0.37), (0.27, 0.15), (0.43, 0.0)),
        *_curve((0.43, 0.0), (0.27, -0.15), (0.12, -0.37), (0.0, -0.62))[1:],
    )


def _club(stem: float) -> Coordinates:
    # A round leaf on top and one either side, joined where they all but
    # touch; the side one's edge followed round to the stem.
    radius, side, low = 0.24, 0.26, -0.08
    end = -math.degrees(math.acos((stem - side) / radius))
    # By way of its outermost point, so the club is one unit wide.
    leaf = (
        *arc_points(side, low, radius, 101.0, 0.0, 18),
        *arc_points(side, low, radius, 0.0, end, 26)[1:],
    )
    return (
        *arc_points(0.0, 0.35, radius, 90.0, -39.0, 24),
        *leaf,
        *_stem(stem, leaf[-1][1], -0.59)[1:],
    )


def _stem(half: float, top: float, foot: float) -> Coordinates:
    """Return a stem's right edge, widening down to its flat foot."""
    return _curve(
        (half, top), (half, foot + 0.17), (half + 0.05, foot + 0.05), (0.24, foot)
    )
