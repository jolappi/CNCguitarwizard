"""The Viking fret markers: eight Norse symbols, drawn for their size.

The ``viking`` inlay style sets one at every marker fret, chosen for each
(``InlayLayout.vikings``; ``DEFAULT_VIKINGS`` when none are). Each is a
picture (``drawn_symbol``), upright as the guitar is played:

- ``lightning``: Thor's lightning, a zigzag bolt.
- ``mjolnir``: Thor's hammer, its head up, as the builder sketched it:
  the head rising to a round crown in the middle, its underside curving
  up into the handle, and a knob at the handle's end.
- ``valknut``: Odin's knot, three triangles woven together, each under
  the one before it (as the Borromean rings are).
- ``yggdrasil``: the world tree, its crown of forking branches above
  and its roots spread below.
- ``jormungandr``: the world serpent in a ring, biting its tail.
- ``viking_ship``: a longship under sail, its prow and stern rising
  and curling over, and a row of shields along its side.
- ``viking_axe``: a bearded axe.
- ``horn_triskelion``: Odin's three drinking horns, their mouths out,
  woven together at the middle.

A symbol is drawn for the size it is cut at: no stroke under the
``least`` it is drawn with (the inlay cutter's width, in its unit), so a
small one's strokes are thicker and its finest detail (a dot, the gap
where a triangle or horn passes under another, wood closed in too small
to cut round) left out. ``least`` is rounded up to a ``VIKING_STEP``, so
a few drawings serve every marker.

Points are ``(x, y)``, ``x`` across the picture (along the neck) and
``y`` up it, about the middle of the box every drawing of the symbol
fits in (``viking_box``).
"""

from __future__ import annotations

import functools
import math

from ..primitives import Point2D
from .drawn_symbol import (
    Coordinates,
    DrawnSymbol,
    Fill,
    Pen,
    Piece,
    TriangleBand,
    WoodDot,
    trace,
)

VIKING_LEAST = 0.2
"""The most ``least`` a symbol is drawn with: no stroke under a fifth of
its picture's width (about the width of the box it fits in)."""

VIKING_STEP = 0.02
"""A ``least`` is rounded up to a step of this."""

VIKING_CELL = 0.008
"""The grid a symbol is traced on."""

VIKING_TOLERANCE = 0.003
"""How far an outline may stray from its traced one."""


def _arc(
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


def _curve(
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


def _mirrored(points: Coordinates) -> Coordinates:
    """Return points mirrored across the picture's middle, in reverse."""
    return tuple((-x, y) for x, y in reversed(points))


def _lightning() -> DrawnSymbol:
    bolt = (
        (-0.10, 0.85),
        (0.42, 0.85),
        (0.12, 0.17),
        (0.42, 0.17),
        (-0.30, -0.85),
        (-0.04, -0.07),
        (-0.38, -0.07),
    )
    return DrawnSymbol(layers=((Fill(bolt),),))


def _mjolnir() -> DrawnSymbol:
    # Traced from the builder's sketch, made symmetric and its handle's
    # sides straightened. Right half, top down: the head rising to a round
    # crown in the middle, its side, its underside curving up into the
    # handle, the handle and the knob at its end, flat across the bottom.
    right = (
        (0.051, 0.705),
        (0.136, 0.663),
        (0.243, 0.626),
        (0.423, 0.62),
        (0.462, 0.61),
        (0.479, 0.597),
        (0.485, 0.546),
        (0.478, 0.447),
        (0.496, 0.381),
        (0.495, 0.296),
        (0.447, 0.28),
        (0.393, 0.285),
        (0.309, 0.334),
        (0.249, 0.351),
        (0.162, 0.349),
        (0.093, 0.321),
        (0.069, 0.09),
        (0.075, -0.44),
        (0.081, -0.468),
        (0.085, -0.513),
        (0.109, -0.564),
        (0.111, -0.594),
        (0.102, -0.627),
        (0.024, -0.706),
    )
    return DrawnSymbol(
        layers=(
            (
                Fill((*right, *_mirrored(right))),
                # The handle's middle, so it is never under least.
                Pen(((0.0, 0.25), (0.0, -0.5)), 0.13),
            ),
        )
    )


def _valknut() -> DrawnSymbol:
    # Three like triangles about the middle, a third of a turn apart, as
    # the Stora Hammars stone's valknut is drawn.
    return DrawnSymbol(
        layers=tuple(
            (
                TriangleBand(
                    (
                        0.136 * math.cos(math.radians(angle)),
                        0.136 * math.sin(math.radians(angle)),
                    ),
                    0.357,
                    0.103,
                ),
            )
            for angle in (0.0, 120.0, 240.0)
        ),
        gap=0.02,
        gap_until=0.06,
    )


def _yggdrasil() -> DrawnSymbol:
    parts = [Pen(((0.0, -0.30), (0.0, 0.10)), 0.15, 0.10)]
    # Branches fanning up from the trunk's top, each forking two thirds
    # out; the middle one alone, the rest in mirrored pairs.
    for angle, length in ((12.0, 0.46), (40.0, 0.48), (66.0, 0.46), (90.0, 0.44)):
        a = math.radians(angle)
        bend = 0.0 if angle == 90.0 else 0.10
        tip = (length * math.cos(a), 0.06 + length * math.sin(a))
        middle = (
            0.5 * tip[0] + bend * math.sin(a),
            0.06 + 0.5 * (tip[1] - 0.06) - 0.3 * bend * math.cos(a),
        )
        branch = _curve(
            (0.0, 0.06),
            (0.6 * middle[0], 0.06 + 0.6 * (middle[1] - 0.06)),
            middle,
            tip,
            14,
        )
        fx, fy = branch[int(len(branch) * 0.6)]
        twigs = tuple(
            ((fx, fy), (fx + 0.14 * math.cos(a + turn), fy + 0.14 * math.sin(a + turn)))
            for turn in (0.55, -0.55)
        )
        for points, width, end in (
            (branch, 0.075, 0.045),
            (twigs[0], 0.05, 0.04),
            (twigs[1], 0.05, 0.04),
        ):
            parts.append(Pen(points, width, end))
            if angle != 90.0:
                parts.append(Pen(_mirrored(points)[::-1], width, end))
    # Roots spreading down from the trunk's foot.
    for angle, length in ((-20.0, 0.42), (-50.0, 0.36), (-80.0, 0.32)):
        a = math.radians(angle)
        root = _curve(
            (0.0, -0.26),
            (0.12 * math.cos(a), -0.26 + 0.05 * math.sin(a)),
            (0.3 * length * math.cos(a) + 0.08, -0.26 + 0.7 * length * math.sin(a)),
            (length * math.cos(a), -0.26 + length * math.sin(a)),
            14,
        )
        parts.append(Pen(root, 0.08, 0.045))
        parts.append(Pen(_mirrored(root)[::-1], 0.08, 0.045))
    return DrawnSymbol(layers=(tuple(parts),))


def _jormungandr() -> DrawnSymbol:
    radius = 0.32
    # The body round from the neck, tapering to the tail in the mouth.
    body = _arc(0.0, 0.0, radius, 122.0, 445.0, 80)
    # The head along the ring: (angle, out, in) of its edges.
    edges = (
        (128.0, 0.07, 0.07),
        (112.0, 0.11, 0.10),
        (96.0, 0.12, 0.09),
        (82.0, 0.09, 0.06),
        (72.0, 0.04, 0.03),
    )
    outside = tuple(
        (
            (radius + out) * math.cos(math.radians(angle)),
            (radius + out) * math.sin(math.radians(angle)),
        )
        for angle, out, _ in edges
    )
    inside = tuple(
        (
            (radius - inner) * math.cos(math.radians(angle)),
            (radius - inner) * math.sin(math.radians(angle)),
        )
        for angle, _, inner in reversed(edges)
    )
    eye = (
        (radius + 0.04) * math.cos(math.radians(100.0)),
        (radius + 0.04) * math.sin(math.radians(100.0)),
    )
    # Under the head, from the tail to the neck: the ring closed, never
    # narrower than the body, however thick it is drawn.
    under = _arc(0.0, 0.0, radius, 85.0, 122.0, 10)
    return DrawnSymbol(
        layers=((Pen(body, 0.15, 0.04), Pen(under, 0.04), Fill((*outside, *inside))),),
        wood=(WoodDot(eye, 0.05, 0.05),),
    )


def _viking_ship() -> DrawnSymbol:
    bow = _curve((0.0, -0.31), (0.20, -0.30), (0.36, -0.22), (0.40, -0.06))
    hull = (
        (-0.40, -0.06),
        (0.40, -0.06),
        *bow[::-1][1:],
        *((-x, y) for x, y in bow[1:-1]),
    )
    belly = _curve((0.21, 0.05), (0.08, 0.01), (-0.08, 0.01), (-0.21, 0.05))
    sail = ((-0.23, 0.42), (0.23, 0.42), (0.25, 0.22), *belly, (-0.25, 0.22))
    # The prow rising and curling over, the stern alike: clear of the
    # sail however thick they are drawn.
    post = _curve((0.36, -0.12), (0.47, -0.04), (0.46, 0.12), (0.40, 0.20))
    head = _curve((0.40, 0.20), (0.40, 0.27), (0.46, 0.29), (0.50, 0.25))
    return DrawnSymbol(
        layers=(
            (
                Fill(hull),
                Pen(post, 0.07, 0.06),
                Pen(head, 0.06, 0.04),
                Pen(_mirrored(post)[::-1], 0.07, 0.06),
                Pen(_mirrored(head)[::-1], 0.06, 0.04),
                Pen(((0.0, -0.08), (0.0, 0.50)), 0.05),
                Fill(sail),
            ),
        ),
        # Shields along the side, wood enough between them for the cutter.
        wood=tuple(
            WoodDot((0.13 * k, -0.165), 0.07, 0.06) for k in (-1.5, -0.5, 0.5, 1.5)
        ),
    )


def _viking_axe() -> DrawnSymbol:
    top = _curve((-0.17, 0.74), (0.05, 0.74), (0.30, 0.76), (0.47, 0.88))
    edge = _curve((0.47, 0.88), (0.55, 0.62), (0.53, 0.20), (0.36, -0.12))
    beard = _curve((0.36, -0.12), (0.26, 0.18), (0.10, 0.44), (-0.17, 0.50))
    head = ((-0.37, 0.47), (-0.37, 0.77), *top, *edge[1:], *beard[1:])
    haft = _curve((-0.25, -0.84), (-0.27, -0.30), (-0.23, 0.30), (-0.25, 0.84))
    return DrawnSymbol(layers=((Pen(haft, 0.12, 0.10), Fill(head)),))


def _horn_triskelion() -> DrawnSymbol:
    layers = []
    radius, mouth, sweep, width, tip, lip, rim = (
        0.26,
        10.0,
        210.0,
        0.11,
        0.035,
        0.03,
        0.05,
    )
    for k in range(3):
        # Each horn round a circle a little out from the middle, its mouth
        # outermost, curling in to its tip.
        phi = 90.0 + 120.0 * k
        cx = 0.12 * math.cos(math.radians(phi))
        cy = 0.12 * math.sin(math.radians(phi))
        a = math.radians(phi + mouth)
        ux, uy = math.cos(a), math.sin(a)
        tx, ty = -uy, ux
        mx, my = cx + radius * ux, cy + radius * uy
        # The pen starts half its width in, its round end in the lip.
        back = math.degrees(width / 2.0 / radius)
        horn = _arc(cx, cy, radius, phi + mouth + back, phi + mouth + sweep, 50)
        half = width / 2.0 + lip
        rim_corners = (
            (mx + half * ux, my + half * uy),
            (mx - half * ux, my - half * uy),
            (mx - half * ux + rim * tx, my - half * uy + rim * ty),
            (mx + half * ux + rim * tx, my + half * uy + rim * ty),
        )
        layers.append((Pen(horn, width, tip), Fill(rim_corners)))
    return DrawnSymbol(layers=tuple(layers), gap=0.02, gap_until=0.10)


VIKING_SYMBOLS: dict[str, DrawnSymbol] = {
    "lightning": _lightning(),
    "mjolnir": _mjolnir(),
    "valknut": _valknut(),
    "yggdrasil": _yggdrasil(),
    "jormungandr": _jormungandr(),
    "viking_ship": _viking_ship(),
    "viking_axe": _viking_axe(),
    "horn_triskelion": _horn_triskelion(),
}
"""Each Viking symbol's picture, by name."""

DEFAULT_VIKINGS: tuple[str, ...] = tuple(VIKING_SYMBOLS)
"""The ``viking`` style's symbols when none are chosen: all eight, in
order, starting over."""


def viking_symbol(name: str, least: float) -> tuple[Piece, ...]:
    """Return a Viking symbol's pieces, drawn with ``least`` at the least.

    Args:
        name: The symbol, one of ``VIKING_SYMBOLS``.
        least: The thinnest a stroke may be, in the picture's unit (0 for
            as drawn), at most ``VIKING_LEAST``; rounded up to a
            ``VIKING_STEP``.

    Returns:
        Each piece's outline, counter-clockwise, with the wood left inside
        it, about the middle of ``viking_box``.

    Raises:
        ValueError: For an unknown symbol, or a ``least`` outside 0 to
            ``VIKING_LEAST``.
    """
    if name not in VIKING_SYMBOLS:
        raise ValueError(f"Unknown Viking symbol {name!r}.")
    if not 0.0 <= least <= VIKING_LEAST + 1e-9:
        raise ValueError(f"least must lie in 0 to {VIKING_LEAST:g}.")
    steps = math.ceil(least / VIKING_STEP - 1e-9)
    drawn = _traced(name, round(min(VIKING_LEAST, steps * VIKING_STEP), 6))
    left, bottom, right, top = _bounds(name)
    cx, cy = (left + right) / 2.0, (bottom + top) / 2.0

    def moved(loop: tuple[Point2D, ...]) -> tuple[Point2D, ...]:
        return tuple(Point2D(p.x - cx, p.y - cy) for p in loop)

    return tuple(
        (moved(outline), tuple(moved(hole) for hole in holes))
        for outline, holes in drawn
    )


def viking_box(name: str) -> tuple[float, float]:
    """Return the width and height of the box a Viking symbol fits in.

    Every drawing of it (any ``least``) fits in it, about its middle; the
    thickest drawing fills it but for a tracing cell all round.
    """
    left, bottom, right, top = _bounds(name)
    return right - left, top - bottom


@functools.cache
def _traced(name: str, least: float) -> tuple[Piece, ...]:
    """Return a symbol traced with ``least``, in its picture's place."""
    return trace(VIKING_SYMBOLS[name], least, VIKING_CELL, VIKING_TOLERANCE)


@functools.cache
def _bounds(name: str) -> tuple[float, float, float, float]:
    """Return the box round a symbol's thickest drawing.

    A cell wider all round: a thinner drawing lies within the thickest,
    but its tracing may stray past it by a little less.
    """
    points = [p for outline, _ in _traced(name, VIKING_LEAST) for p in outline]
    return (
        min(p.x for p in points) - VIKING_CELL,
        min(p.y for p in points) - VIKING_CELL,
        max(p.x for p in points) + VIKING_CELL,
        max(p.y for p in points) + VIKING_CELL,
    )
