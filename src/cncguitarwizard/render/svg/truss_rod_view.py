"""The truss rod's route drawn by itself, the fretboard lifted off.

For the web app's Neck page, and for the truss rod settings' pictures:
the whole route from above and cut down the middle of the neck, and the
end the rod is adjusted at enlarged, its spoke wheel and sleeve in it.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from ...geometry.neck.truss_rod import WHEEL_GAP
from ...geometry.primitives import Point2D
from ...presets import Prototype001Geometry
from .neck_views import (
    HOLE,
    TEXT,
    WIDTH,
    WOOD,
    _board_style,
    _board_top,
    _caption,
    _depth_at,
    _document,
    _plan,
    _View,
)

STEEL = 'fill="#b9bec4" stroke="#444" stroke-width="0.6"'
WALNUT = 'fill="#8a5a36" stroke="#4a2f1a" stroke-width="0.6"'
BODY_NOTCH = 'fill="#fff" stroke="#333" stroke-width="0.6" stroke-dasharray="4 3"'
FRET_ABOVE = 'stroke="#b89a66" stroke-width="0.5" stroke-dasharray="2 2"'
DIMENSION = 'stroke="#b0392b" stroke-width="0.8"'

DEPTH_EXAGGERATION = 2.0
"""How much deeper than long the whole route's cut is drawn: 7.5 mm deep
beside 400 mm long would hardly show."""

END_LENGTH = 60.0
"""How much of the neck the enlarged end shows at least, in mm."""

END_HALF_WIDTH = 16.0
"""How far either side of the middle it shows, in mm."""

MEASURED = ("Truss rod sleeve", "Truss rod spoke wheel", "Truss rod nut")
"""The parts whose lengths the enlarged cut is marked with."""

Shape = Sequence[tuple[float, float]]


@dataclass(frozen=True, slots=True)
class _Part:
    """One part of the route or the rod: its name, its shape from above
    (along, across) and cut down the middle (along, height), and its look."""

    name: str
    plan: Shape
    side: Shape
    style: str = HOLE


def _span(points: Sequence[Point2D]) -> tuple[float, float]:
    """Return how far along the neck a shape reaches, front and back."""
    return min(p.x for p in points), max(p.x for p in points)


def _box(front: float, back: float, low: float, high: float) -> Shape:
    """Return a box's corners."""
    return ((front, low), (back, low), (back, high), (front, high))


def _neck_top(geometry: Prototype001Geometry, x: float) -> float:
    """Return the height of the neck's top, the headstock's face ahead of
    the nut, down its middle."""
    return geometry.headstock.top_z(x, 0.0) if x < 0.0 else 0.0


def _neck_back(geometry: Prototype001Geometry) -> list[tuple[float, float]]:
    """Return the neck's back down its middle, headstock to heel, as
    (along, height)."""
    middle = [row[len(row) // 2] for row in geometry.neck_surface.mesh.rows]
    first = middle[0]
    # On into the headstock as deep under its face as where the rows start.
    tip = min(p.x for p in geometry.headstock.plan.boundary)
    fall = _neck_top(geometry, tip) - _neck_top(geometry, first.x)
    return [(tip, first.z + fall), *((point.x, point.z) for point in middle)]


def _wheel(geometry: Prototype001Geometry) -> tuple[float, float] | None:
    """Return where the spoke wheel stands along the neck, or None for a
    nut turned with a key."""
    truss = geometry.truss_rod_channel
    if truss.wheel_in_neck or truss.access_boundary:
        front = truss.end_position + truss.sleeve_length
        return front, front + truss.nut_length
    if truss.adjuster_boundary and truss.access_diameter == 0.0:
        middle = sum(_span(truss.adjuster_boundary)) / 2.0
        return middle - truss.nut_length / 2.0, middle + truss.nut_length / 2.0
    return None


def _vintage_parts(
    geometry: Prototype001Geometry, back: Sequence[tuple[float, float]]
) -> list[_Part]:
    """Return a rod laid in from the neck's back, curving along it, and
    the walnut over it: the strip and the plug over its anchor."""
    rod = geometry.vintage_truss_rod
    if rod is None:
        return []

    def side(
        start: float,
        end: float,
        upper: Callable[[float], float],
        lower: Callable[[float], float],
    ) -> Shape:
        xs = [start + (end - start) * k / 60.0 for k in range(61)]
        return [*((x, upper(x)) for x in xs), *((x, lower(x)) for x in reversed(xs))]

    def under(x: float) -> float:
        return _depth_at(back, x)

    half = rod.width / 2.0
    thin = rod.rod_diameter / 2.0
    parts = [
        _Part(
            "Truss rod channel",
            _box(rod.channel_start, rod.end, -half, half),
            side(rod.channel_start, rod.end, lambda x: -rod.strip_depth(x), under),
            WALNUT,
        ),
        _Part(
            "Truss rod",
            _box(rod.start, rod.end, -thin, thin),
            side(
                rod.start,
                rod.end,
                lambda x: -rod.ceiling_depth(x),
                lambda x: -rod.strip_depth(x),
            ),
            STEEL,
        ),
    ]
    if rod.has_plug:
        parts.append(
            _Part(
                "Truss rod plug",
                _plan(rod.plug_outline),
                side(rod.start, rod.strip_start, lambda _: -rod.plug_depth, under),
                WALNUT,
            )
        )
    return parts


def _parts(geometry: Prototype001Geometry) -> list[_Part]:
    """Return the route's parts, then the wheel and its sleeve in it."""
    truss = geometry.truss_rod_channel
    parts = _vintage_parts(geometry, _neck_back(geometry))

    def cut(
        name: str,
        boundary: Sequence[Point2D],
        floor: float,
        ceiling: float | None = None,
        style: str = HOLE,
    ) -> None:
        # Open to the neck's top, or up to a ceiling of its own.
        front, back = _span(boundary)
        tops = [
            _neck_top(geometry, x) if ceiling is None else ceiling
            for x in (front, back)
        ]
        side = ((front, -floor), (back, -floor), (back, tops[1]), (front, tops[0]))
        parts.append(_Part(name, _plan(boundary), side, style))

    if truss.routed_from == "top":
        cut("Truss rod channel", truss.top_boundary, truss.depth)
        for pocket in truss.pockets:
            cut(pocket.name.replace("-", " "), pocket.boundary, pocket.depth)
    bore = truss.bore
    if bore is not None:
        half = bore.diameter / 2.0
        ceiling = None if bore.routed else half - bore.axis_depth
        ends = [Point2D(x, y) for x, y in _box(bore.start, bore.end, -half, half)]
        cut("Truss rod sleeve hole", ends, bore.floor_depth, ceiling)
    if truss.wheel_in_neck:
        front, _ = _span(truss.adjuster_boundary)
        top = _board_top(geometry, front)
        cut(
            "Truss rod spoke wheel recess",
            truss.adjuster_boundary,
            truss.adjuster_depth,
            top,
        )
    elif truss.adjuster_boundary:
        cut("Truss rod adjuster trough", truss.adjuster_boundary, truss.adjuster_depth)
    if truss.access_boundary:
        cut(
            "Truss rod access",
            truss.access_boundary,
            truss.adjuster_depth,
            style=BODY_NOTCH,
        )
    wheel = _wheel(geometry)
    if wheel is not None:
        axis = -truss.axis_depth
        if bore is not None:
            # Drawn a little thinner than its hole.
            half = (bore.diameter - WHEEL_GAP) / 2.0
            front, back = (
                (truss.end_position, wheel[0])
                if truss.adjustment_side == "heel"
                else (wheel[1], truss.start_position)
            )
            parts.append(
                _Part(
                    "Truss rod sleeve",
                    _box(front, back, -half, half),
                    _box(front, back, axis - half, axis + half),
                    STEEL,
                )
            )
        half = truss.nut_diameter / 2.0
        vintage = geometry.vintage_truss_rod is not None
        parts.append(
            _Part(
                "Truss rod nut" if vintage else "Truss rod spoke wheel",
                _box(*wheel, -half, half),
                _box(*wheel, axis - half, axis + half),
                STEEL,
            )
        )
    return parts


def _clipped(points: Shape, x_range: tuple[float, float], reach: float) -> Shape:
    """Return a shape cut to the window ``x_range`` along and ``reach``
    either side of the middle; empty when it lies outside."""
    kept = list(points)
    for axis, limit, sign in (
        (0, x_range[0], 1.0),
        (0, x_range[1], -1.0),
        (1, -reach, 1.0),
        (1, reach, -1.0),
    ):
        corners, kept = kept, []
        for a, b in zip(corners, corners[1:] + corners[:1], strict=True):
            inside_a = sign * (a[axis] - limit) >= 0.0
            if inside_a:
                kept.append(a)
            if inside_a != (sign * (b[axis] - limit) >= 0.0):
                u = (limit - a[axis]) / (b[axis] - a[axis])
                kept.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u))
    along = {round(x, 6) for x, _ in kept}
    return kept if len(along) > 1 else []


def _adjusting_end(geometry: Prototype001Geometry) -> tuple[float, float]:
    """Return the stretch of neck the enlarged end shows: from past the
    adjuster to well into the rod's route."""
    truss = geometry.truss_rod_channel
    reaches = [x for part in _parts(geometry) for x, _ in part.plan]
    if truss.adjustment_side == "heel":
        high = max(*reaches, geometry.neck_outline.heel_end_position) + 4.0
        return min(truss.end_position - END_LENGTH / 2.0, high - END_LENGTH), high
    low = min(reaches) - 4.0
    return low, max(truss.start_position + END_LENGTH / 2.0, low + END_LENGTH)


def _end_caption(geometry: Prototype001Geometry) -> str:
    """Return what the enlarged cut shows, the adjuster's opening's sizes
    with it."""
    truss = geometry.truss_rod_channel
    opening = truss.adjuster_boundary or truss.access_boundary
    if not opening:
        return "Cut down the middle"
    front, back = _span(opening)
    across = 2.0 * max(p.y for p in opening)
    return (
        f"Cut down the middle: opening {across:.4g} mm wide, {back - front:.4g} "
        f"long, {truss.adjuster_depth:.4g} deep"
    )


def _dimension(view: _View, front: float, back: float, at: float) -> str:
    """Return the mark of a length along the neck, its millimetres under it."""
    (x1, y), (x2, _) = (map(float, view.point(x, at).split(",")) for x in (front, back))
    return (
        f'<path d="M{x1:.1f},{y - 4:.1f}v8M{x2:.1f},{y - 4:.1f}v8'
        f'M{x1:.1f},{y:.1f}H{x2:.1f}" fill="none" {DIMENSION}/>'
        f'<text x="{(x1 + x2) / 2:.1f}" y="{y + 16:.1f}" text-anchor="middle" '
        f"{TEXT}>{back - front:.4g} mm</text>"
    )


def render_truss_rod_svg(
    geometry: Prototype001Geometry, frame_of: Prototype001Geometry | None = None
) -> str:
    """Return the truss rod's route, the fretboard lifted off.

    From above and cut down the middle of the neck (its depth stretched
    ``DEPTH_EXAGGERATION`` times), nut to heel; then the end it is
    adjusted at enlarged, from above and cut down the middle, true to
    scale, with the spoke wheel and its sleeve. Each part carries its
    name, in the cut ``", from the side"`` after it and in the enlarged
    views ``", enlarged"`` too. ``frame_of`` sizes every view to another
    design instead (see ``render_plan_view_svg``).
    """
    frame = frame_of or geometry
    parts = _parts(geometry)
    outline = geometry.neck_outline
    heel_end = outline.heel_end_position
    back = _neck_back(geometry)
    board_end = outline.fretboard_end(geometry.fretboard_surface.station_positions[-1])

    fronts = [x for part in _parts(frame) for x, _ in part.plan]
    x_range = (
        min(*fronts, 0.0) - 8.0,
        max(*fronts, frame.neck_outline.heel_end_position) + 2.0,
    )
    y_reach = frame.neck_outline.heel_width / 2.0 + 1.0

    def from_above(view: _View, window: tuple[float, float], reach: float) -> list[str]:
        shapes = []
        for name, plan in (
            ("The headstock", geometry.headstock.plan.boundary),
            ("The neck", outline.boundary),
        ):
            shape = _clipped(_plan(plan), window, reach)
            if shape:
                shapes.append(view.polygon(shape, WOOD, name))
        for slot in geometry.fret_layout.slots:
            a, b = slot.start, slot.end
            lean = (b.x - a.x) / (b.y - a.y)
            line = [
                (a.x + (y - a.y) * lean, y)
                for y in (max(-reach, min(reach, p.y)) for p in (a, b))
            ]
            if all(window[0] < x < window[1] for x, _ in line):
                shapes.append(view.line(line[0], line[1], FRET_ABOVE))
        return shapes

    def cut_through(view: _View, window: tuple[float, float]) -> list[str]:
        low, high = window[0], min(window[1], heel_end)
        xs = [low + (high - low) * k / 200.0 for k in range(201)]
        wood = [(x, _neck_top(geometry, x)) for x in xs]
        wood += [(x, _depth_at(back, x)) for x in reversed(xs)]
        board_xs = [x for x in xs if 0.0 <= x < board_end] + [min(board_end, high)]
        board = [(x, _board_top(geometry, x)) for x in board_xs]
        return [
            view.polygon(wood, WOOD, "The neck from the side"),
            view.polygon(
                [*board, (board_xs[-1], 0.0), (board_xs[0], 0.0)],
                _board_style(geometry),
                "The fretboard from the side",
            ),
        ]

    drawing: list[str] = []
    top = 0.0

    drawing.append(_caption(top, "From above, the fretboard off"))
    view = _View(top + 10.0, x_range, (-y_reach, y_reach))
    drawing += from_above(view, x_range, y_reach + 60.0)
    drawing += [view.polygon(p.plan, p.style, p.name) for p in parts]
    top += 10.0 + view.height

    low = min(z for x, z in _neck_back(frame) if x >= x_range[0]) - 1.0
    high = _board_top(frame, 0.0) + 1.0
    drawing.append(
        _caption(top, f"Cut down the middle (depth x{DEPTH_EXAGGERATION:g})")
    )
    view = _View(top + 10.0, x_range, (low, high), DEPTH_EXAGGERATION)
    drawing += cut_through(view, x_range)
    drawing += [
        view.polygon(p.side, p.style, f"{p.name}, from the side") for p in parts
    ]
    top += 10.0 + view.height

    window = _adjusting_end(frame)
    half = WIDTH / 2.0
    drawing.append(_caption(top, "Where it is adjusted, from above"))
    above = _View(top + 10.0, window, (-END_HALF_WIDTH, END_HALF_WIDTH), width=half)
    drawing += from_above(above, window, END_HALF_WIDTH)
    drawing.append(_caption(top, _end_caption(geometry), half))
    side = _View(top + 10.0, window, (low, high), width=half, left=half)
    drawing += cut_through(side, window)
    for part in parts:
        for view, shape, name in (
            (above, _clipped(part.plan, window, END_HALF_WIDTH), "enlarged"),
            (side, _clipped(part.side, window, 99.0), "from the side, enlarged"),
        ):
            if shape:
                drawing.append(view.polygon(shape, part.style, f"{part.name}, {name}"))
    height = max(above.height, side.height)
    for part in parts:
        if part.name in MEASURED:
            xs = [x for x, _ in part.plan]
            drawing.append(_dimension(side, min(xs), max(xs), low - 1.5))
            height = max(above.height, side.height + 20.0)
    return _document(drawing, top + 10.0 + height, "The truss rod's route")
