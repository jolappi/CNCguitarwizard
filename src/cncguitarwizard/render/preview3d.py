"""A quick 3D model of the guitar: triangle meshes to turn and look at.

Not the build's model (FreeCAD's, exact, minutes to make, if it makes it
at all): the surfaces the design already holds, sampled, in a second or
two — to try a change and see it at once.

* The neck, headstock included, is the loft's own rows (the back as
  FreeCAD lofts it, round into the heel and the headstock), closed across
  their top edges and at both ends.
* The fretboard is its radiused surface's rows, closed down to its flat
  underside.
* The body is its top and its back sampled on a grid (``spacing`` apart)
  as heights: the top lowered by a carve, the contours, the roundover and
  the routes from the top, the back raised by its contours, roundover
  and rear routes; the grid's points just outside the outline are moved
  onto it, so the edge is the outline's, and walls join top and back
  round the edge and round every route cut through.

The neck and the fretboard are tilted back onto the body as the build
tilts them (``Prototype001Geometry.neck_tilt``).

Holes, the truss-rod channel and the wiring are left out, but a spoke
wheel's recess in the neck shows, open to its top. The hardware is
in detail sets of its own (``DETAILS``, ``detail_parts``), each drawn or
not: frets, markers and the nut; tuners; pickguard, pickups and knobs;
bridge and strings — each in typical sizes, to look right, not to build
from.
"""

from __future__ import annotations

import math
import sys
from array import array
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

from ..exceptions import ValidationError
from ..geometry.primitives import Point2D, Point3D, point_in_polygon

if TYPE_CHECKING:
    from ..geometry.body import BodySolid
    from ..geometry.fretboard import FretboardSurface
    from ..geometry.neck import HeadstockSolid, LockingNut
    from ..geometry.primitives import Line2D
    from ..presets.prototype001 import Prototype001Geometry, Prototype001Parameters

PREVIEW_SPACING = 2.0
"""The body's sampling grid, in mm."""

_RECESS_SPACING = 1.0
"""The grid the neck's end round a spoke wheel's recess is sampled on, in mm."""

_THROUGH = 0.05
"""How thin, in mm, the body (or a separate top) may be at a point and
still be drawn there."""

PREVIEW_COLOURS = {
    "Body": "#c9a26b",
    "Top": "#ead9ae",
    "Neck": "#e7cc93",
    "Fretboard": "#4a2c1d",
    "Frets": "#cfd0cb",
    "Markers": "#f4f0e6",
    "Nut": "#efe6cf",
    "Tuners": "#b9bdc1",
    "Pickguard": "#f3f0e9",
    "Pickups": "#2c2a27",
    "Knobs": "#e2d8c0",
    "Bridge": "#b4b8bc",
    "Strings": "#9a9a96",
}
"""Each part's colour in the viewer."""

DETAILS = {
    "neck": "Frets, position markers and the nut",
    "headstock": "Tuners",
    "body": "Pickguard, pickups and knobs",
    "bridge": "Bridge and strings",
}
"""The detail sets ``detail_parts`` makes, each drawn or not: each takes a
little longer to make."""

# The hardware's sizes, typical ones (the design does not hold them).
_FRET_CROWN = 2.6
"""A fret's crown width."""
_MARKER_SPACING = 0.75
"""The markers' sampling grid (the board's radius followed across)."""
_NUT_OVER_FRETS = 0.5
"""How far the strings sit over the frets at the nut."""
_ACTION_AT_SADDLES = 3.0
"""How far the strings sit over the frets' plane at the saddles (twice
the action at the twelfth fret, less what they sit over them at the nut)."""
_POST_HEIGHT = 17.0
"""A tuner post's height over the headstock face."""
_WIND_HEIGHT = 5.0
"""How high on its post a string is wound."""
_PICKUP_RISE = 6.0
"""A pickup's top over the pickguard (or the top, without one)."""
_KNOB = (12.5, 11.0, 17.0)
"""A knob's radius at its foot and at its top, and its height."""
_PLATE_THICKNESS = 3.0
"""A bridge's plate over the top."""
_SADDLE_HEIGHT = 2.5
"""A Tune-o-matic's saddles over its bar."""
_TAILPIECE_HEIGHT = 12.0
"""A stop tailpiece's bar's top over the top."""
_TAILPIECE_RADIUS = 6.0
"""A stop tailpiece's bar's radius."""
_BLOCK_DEPTH = 40.0
"""How far a bridge's unit reaches down into its route, at most (a Floyd
Rose's block, through to its springs' cavity)."""


@dataclass(frozen=True, slots=True)
class PreviewPart:
    """One part of the quick model, a closed triangle mesh.

    Args:
        name: E.g. ``"Body"``.
        colour: Its colour, ``"#rrggbb"``.
        positions: Its vertices, ``x, y, z`` each, in mm in the model frame.
        triangles: Three vertex indices a triangle, anticlockwise seen from
            outside.
    """

    name: str
    colour: str
    positions: tuple[float, ...]
    triangles: tuple[int, ...]

    def float32(self) -> bytes:
        """Return the positions as little-endian 32-bit floats."""
        return _little_endian(array("f", self.positions))

    def uint32(self) -> bytes:
        """Return the triangles as little-endian 32-bit indices."""
        return _little_endian(array("I", self.triangles))


def preview_parts(
    geometry: Prototype001Geometry,
    neck_rows: Sequence[Sequence[Point3D]],
    spacing: float = PREVIEW_SPACING,
) -> tuple[PreviewPart, ...]:
    """Return the quick model's parts: body, neck and fretboard, and a
    separate top (``Top``, the body then its core).

    Args:
        geometry: The built design.
        neck_rows: The neck's loft rows, headstock to heel end, each across
            the back from one top edge to the other
            (``FreeCADScriptExporter.neck_loft_rows``).
        spacing: The body's sampling grid, in mm.

    Returns:
        The parts, each a closed mesh.
    """
    tilt = _Tilt(*geometry.neck_tilt)
    rows: Sequence[Sequence[Point3D]] = geometry.fretboard_surface.mesh.rows
    nut = geometry.locking_nut
    if nut is not None and not nut.is_locking:
        # A slotted nut: the board runs on past the nut line to hold it.
        rows = [*_board_past_the_nut(rows[0], nut), *rows]
    if geometry.truss_rod_channel.wheel_in_neck:
        board_pieces, neck_pieces = _round_the_wheel(geometry, rows, neck_rows)
    else:
        board_pieces = [_rows_piece([_down_to_glue(row) for row in rows])]
        neck_pieces = [_rows_piece(neck_rows)]
    board = [tilt.piece(piece) for piece in board_pieces]
    body = _body_pieces(geometry.body, spacing, _wheel_in_the_block(geometry, spacing))
    neck = [tilt.piece(piece) for piece in neck_pieces]
    parts = [
        _part("Body", body[:1]),
        # A one-piece neck's board is the neck's own wood.
        *(
            (_part("Neck", [*neck, *board]),)
            if geometry.fretboard_one_piece
            else (_part("Neck", neck), _part("Fretboard", board))
        ),
    ]
    if len(body) > 1:
        parts.append(_part("Top", body[1:]))
    return tuple(parts)


def detail_parts(
    geometry: Prototype001Geometry,
    parameters: Prototype001Parameters,
    detail: str,
) -> tuple[PreviewPart, ...]:
    """Return one detail set's parts: those of it the design has.

    Args:
        geometry: The built design.
        parameters: Its parameters (the strings' spacing, the frets' height,
            the nut's thickness).
        detail: A key of ``DETAILS``.

    Returns:
        The parts, each a closed mesh; none for what the design has not
        (a pickguard, markers).

    Raises:
        ValidationError: For a detail not in ``DETAILS``.
    """
    makers = {
        "neck": _neck_details,
        "headstock": _headstock_details,
        "body": _body_details,
        "bridge": _bridge_details,
    }
    if detail not in makers:
        raise ValidationError(
            f"No quick model detail {detail!r}: one of {', '.join(DETAILS)}."
        )
    pieces = makers[detail](geometry, parameters)
    return tuple(_part(name, found) for name, found in pieces.items() if found)


def stl_bytes(parts: Sequence[PreviewPart]) -> bytes:
    """Return the parts as one binary STL, in mm."""
    out = bytearray(b"cncguitarwizard quick model".ljust(80, b" "))
    triangles = []
    for part in parts:
        p = part.positions
        for index in range(0, len(part.triangles), 3):
            corners = [
                (p[3 * v], p[3 * v + 1], p[3 * v + 2])
                for v in part.triangles[index : index + 3]
            ]
            triangles.append(corners)
    out += array("I", [len(triangles)]).tobytes()
    for a, b, c in triangles:
        normal = _unit(_cross(_minus(b, a), _minus(c, a)))
        out += _little_endian(array("f", [*normal, *a, *b, *c]))
        out += b"\0\0"
    return bytes(out)


Vector = tuple[float, ...]

_Piece = tuple[list[float], list[int]]
"""A closed mesh's positions and triangles, one solid of a part."""


@dataclass(frozen=True, slots=True)
class _Tilt:
    """The neck tilted back onto the body, as the build tilts it: turned
    ``angle`` degrees about the line across at ``pivot_x``, ``pivot_z``,
    its nut end going down, then raised ``lift`` (a neck standing proud
    of the top; ``Prototype001Geometry.neck_tilt``)."""

    angle: float
    pivot_x: float
    pivot_z: float
    lift: float

    def __call__(self, x: float, y: float, z: float) -> Vector:
        if self.angle == 0.0 and self.lift == 0.0:
            return (x, y, z)
        turn = math.radians(self.angle)
        dx, dz = x - self.pivot_x, z - self.pivot_z
        return (
            self.pivot_x + dx * math.cos(turn) - dz * math.sin(turn),
            y,
            self.pivot_z + dx * math.sin(turn) + dz * math.cos(turn) + self.lift,
        )

    def piece(self, piece: _Piece) -> _Piece:
        """Return ``piece`` tilted."""
        positions, triangles = piece
        if self.angle == 0.0 and self.lift == 0.0:
            return piece
        tilted: list[float] = []
        for index in range(0, len(positions), 3):
            tilted += self(*positions[index : index + 3])
        return tilted, triangles


# ---- the neck and the fretboard: closed rows ---------------------------------


def _board_past_the_nut(row: Sequence[Point3D], nut: LockingNut) -> list[list[Point3D]]:
    """Return the rows of a slotted nut's board behind the nut line.

    ``row`` is the board's row on the nut line. The board runs on at full
    height over the nut's slot (the nut fills it) and its lip, then slopes
    down to the glue face over the taper (``LockingNut.slotted``).
    """
    spec = nut.spec
    full = spec.set_back + spec.depth + spec.lip
    rows = [[Point3D(p.x - full, p.y, p.z) for p in row]]
    if spec.taper > 0.0:
        end = full + spec.taper
        rows.insert(0, [Point3D(p.x - end, p.y, 0.0) for p in row])
    return rows


def _down_to_glue(row: Sequence[Point3D]) -> list[Point3D]:
    """Return a fretboard row with its sides run down to the glue face."""
    first, last = row[0], row[-1]
    return [Point3D(first.x, first.y, 0.0), *row, Point3D(last.x, last.y, 0.0)]


def _round_the_wheel(
    geometry: Prototype001Geometry,
    board_rows: Sequence[Sequence[Point3D]],
    neck_rows: Sequence[Sequence[Point3D]],
) -> tuple[list[_Piece], list[_Piece]]:
    """Return the board's and the neck's pieces round a spoke wheel's recess.

    The board's rows as far as the last fret ahead of the recess and the
    neck's as far as the recess, then plates cut to the recess's shape on to
    the board's and the heel's end: the board's, the neck's round the recess,
    and the wood under its floor.
    """
    truss, outline = geometry.truss_rod_channel, geometry.neck_outline
    surface = geometry.fretboard_surface
    front = min(p.x for p in truss.adjuster_boundary)

    def end_from(x: float, end: float) -> tuple[Point2D, ...]:
        half = outline.half_width_at(front)
        plate = truss.notched(outline.trimmed(_rectangle(x, end, -half, half)))
        if truss.recess_in_end:
            return plate
        # A hole in the plate, a slit from its corner nearest the hole's.
        hole = truss.adjuster_boundary
        nearest = min(
            range(len(plate)),
            key=lambda k: math.dist((plate[k].x, plate[k].y), (hole[0].x, hole[0].y)),
        )
        plate = (*plate[nearest:], *plate[:nearest])
        return (*plate, plate[0], *hole, hole[0])

    def back(at: Point2D) -> float:
        # The neck's back under a point: its last row's lowest there.
        heights = [
            a.z + (b.z - a.z) * (at.y - a.y) / (b.y - a.y)
            for a, b in zip(neck_rows[-1], neck_rows[-1][1:], strict=False)
            if min(a.y, b.y) <= at.y <= max(a.y, b.y) and a.y != b.y
        ]
        return min(heights, default=0.0)

    ahead = [row for row in board_rows if max(point.x for point in row) < front]
    heel_end = outline.heel_end_position + 1.0
    board = [
        _rows_piece([_down_to_glue(row) for row in ahead]),
        _plate_piece(
            end_from(
                min(point.x for point in ahead[-1]),
                outline.fretboard_end(surface.station_positions[-1]),
            ),
            _RECESS_SPACING,
            _level(0.0),
            lambda at: _board_top(surface, at.y),
        ),
    ]
    before = [row for row in neck_rows if row[0].x < front]
    neck = [
        _rows_piece([*before, [Point3D(front, p.y, p.z) for p in neck_rows[-1]]]),
        _plate_piece(end_from(front, heel_end), _RECESS_SPACING, back, _level(0.0)),
        _plate_piece(
            truss.adjuster_boundary,
            _RECESS_SPACING,
            back,
            _level(-truss.adjuster_depth),
        ),
    ]
    return board, neck


def _rows_piece(rows: Sequence[Sequence[Point3D]]) -> _Piece:
    """Return a solid through ``rows`` (each across it, as many points
    each), closed between each row's two ends and at both end rows."""
    count = len(rows[0])
    positions = [
        c for row in rows for point in row for c in (point.x, point.y, point.z)
    ]
    triangles: list[int] = []

    def at(i: int, k: int) -> int:
        return i * count + k

    for i in range(len(rows) - 1):
        for k in range(count - 1):
            a, b, c, d = at(i, k), at(i, k + 1), at(i + 1, k + 1), at(i + 1, k)
            triangles += (a, b, c, a, c, d)
        # Across between the row's ends.
        left, right = at(i, 0), at(i, count - 1)
        next_left, next_right = at(i + 1, 0), at(i + 1, count - 1)
        triangles += (left, next_left, next_right, left, next_right, right)
    for i, flip in ((0, True), (len(rows) - 1, False)):
        loop = [at(i, k) for k in range(count)]
        if flip:
            loop.reverse()
        triangles += _cap(positions, loop)
    return positions, triangles


def _cap(positions: list[float], loop: list[int]) -> list[int]:
    """Return a fan of triangles over ``loop`` (a row closed by its ends),
    from its middle."""
    xs = [positions[3 * v] for v in loop]
    ys = [positions[3 * v + 1] for v in loop]
    zs = [positions[3 * v + 2] for v in loop]
    centre = len(positions) // 3
    positions += (sum(xs) / len(xs), sum(ys) / len(ys), sum(zs) / len(zs))
    triangles: list[int] = []
    for a, b in zip(loop, (*loop[1:], loop[0]), strict=True):
        triangles += (centre, a, b)
    return triangles


# ---- the body: heights on a grid ----------------------------------------------


def _wheel_in_the_block(
    geometry: Prototype001Geometry, spacing: float
) -> list[tuple[tuple[Point2D, ...], float]]:
    """Return the spoke wheel's recess as a route in a neck-through's block,
    which fills the neck's end, and its depth; none for any other neck.

    It is a grid step wider and longer than the recess, inside the neck's own
    wood, whose walls stand round it.
    """
    channel = geometry.truss_rod_channel
    if geometry.neck_through is None or channel.wheel_recess is None:
        return []
    front, back = channel.wheel_recess
    half = max(p.y for p in channel.adjuster_boundary) + spacing
    if not channel.recess_in_end:
        back += spacing
    opening = _rectangle(front - spacing, back, -half, half)
    return [(opening, channel.adjuster_depth)]


def _body_pieces(
    body: BodySolid,
    spacing: float,
    neck_routes: Sequence[tuple[tuple[Point2D, ...], float]] = (),
) -> list[_Piece]:
    """Return the body, or with a separate top the core and the cap, with
    ``neck_routes`` (outline and depth) cut in its top as its own are."""
    outline = body.outline.points
    edge = _SegmentIndex(body.edge_points)
    x0, y0, columns, rows = _grid(outline, spacing)

    def point(i: int, j: int) -> Point2D:
        return Point2D(x0 + i * spacing, y0 + j * spacing)

    inside = _fill(outline, x0, y0, spacing, columns, rows)
    through = _filled(
        [cavity.outline for cavity in body.through_cavities],
        x0,
        y0,
        spacing,
        columns,
        rows,
    )
    # Routes from the top and from the back: the depth each cuts to.
    top_routes = _route_depths(
        [
            *(
                (cavity.outline, cavity.depth)
                for cavity in body.top_cavities
                if cavity not in body.through_cavities
            ),
            *neck_routes,
        ],
        x0,
        y0,
        spacing,
        columns,
        rows,
    )
    rear = [
        (pocket.outline, pocket.depth)
        for cavity in body.rear_cavities
        for pocket in cavity.routes
    ]
    back_routes = _route_depths(rear, x0, y0, spacing, columns, rows)
    # Each contour asked only within its own region's box (asking is a
    # search along its edge).
    boxed = []
    for contour in body.contours:
        region = contour.region(outline)
        xs_, ys_ = [p.x for p in region], [p.y for p in region]
        box = (min(xs_) - spacing, min(ys_) - spacing, max(xs_) + spacing)
        boxed.append((contour, (*box, max(ys_) + spacing)))
    top_edge, back_edge = body.top_edge, body.back_edge
    reach = max(top_edge.radius, back_edge.radius)

    def contour_depth(face: str, at: Point2D) -> float:
        deepest = 0.0
        for contour, (low_x, low_y, high_x, high_y) in boxed:
            if (
                contour.face == face
                and low_x <= at.x <= high_x
                and low_y <= at.y <= high_y
            ):
                deepest = max(deepest, contour.depth_at(at))
        return deepest

    def heights(at: Point2D, edge_distance: float) -> tuple[float, float]:
        """The top's depth below Z 0 and the back's height above its face."""
        top = body.top_drop_at(at.x, at.y) + contour_depth("top", at)
        if edge_distance < top_edge.radius and top_edge.rounds_at(at):
            top += _round_drop(top_edge.radius_at(at), edge_distance)
        back = contour_depth("back", at)
        if edge_distance < back_edge.radius and back_edge.rounds_at(at):
            back += _round_drop(back_edge.radius_at(at), edge_distance)
        return top, back

    core_routes = _route_depths(
        [(cavity.outline, cavity.depth) for cavity in body.core_cavities],
        x0,
        y0,
        spacing,
        columns,
        rows,
    )
    # Each grid point's place: inside, or just outside and moved onto the
    # edge; its top and back heights.
    faces: dict[tuple[int, int], tuple[Point2D, float, float]] = {}
    for j in range(rows):
        for i in range(columns):
            if through[j][i]:
                continue
            if inside[j][i]:
                at = point(i, j)
                top, back = heights(at, edge.distance(at, reach))
                route = top_routes[j][i]
                rear_route = back_routes[j][i]
                faces[(i, j)] = (
                    at,
                    -max(top, route),
                    -body.thickness + max(back, rear_route),
                )
            elif _next_to(inside, i, j):
                at = edge.nearest(point(i, j))
                top, back = heights(at, 0.0)
                faces[(i, j)] = (at, -top, -body.thickness + back)
    if body.cap_thickness == 0.0:
        return [_grid_piece(faces, columns, rows)]
    # A separate top: the core up to the cap's underside (lower where a
    # route reaches into it, and its own routes down from there), the cap
    # over it; either left out where a route goes clean through it.
    split = -body.cap_thickness
    core: dict[tuple[int, int], tuple[Point2D, float, float]] = {}
    cap: dict[tuple[int, int], tuple[Point2D, float, float]] = {}
    for (i, j), (at, top, back) in faces.items():
        floor = min(split, top, split - core_routes[j][i])
        if floor - back > _THROUGH:
            core[(i, j)] = (at, floor, back)
        if top - max(split, back) > _THROUGH:
            cap[(i, j)] = (at, top, max(split, back))
    return [_grid_piece(core, columns, rows), _grid_piece(cap, columns, rows)]


def _plate_piece(
    outline: Sequence[Point2D],
    spacing: float,
    bottom: Callable[[Point2D], float],
    top: Callable[[Point2D], float],
) -> _Piece:
    """Return a solid over ``outline`` from ``bottom`` up to ``top`` (each a
    height at a point), sampled ``spacing`` apart, its edge the outline's."""
    edge = _SegmentIndex(outline)
    x0, y0, columns, rows = _grid(outline, spacing)
    inside = _fill(outline, x0, y0, spacing, columns, rows)
    places: dict[tuple[int, int], tuple[Point2D, float, float]] = {}
    for j in range(rows):
        for i in range(columns):
            at = Point2D(x0 + i * spacing, y0 + j * spacing)
            if not inside[j][i]:
                if not _next_to(inside, i, j):
                    continue
                at = edge.nearest(at)
            places[(i, j)] = (at, top(at), bottom(at))
    return _grid_piece(places, columns, rows)


def _grid(outline: Sequence[Point2D], spacing: float) -> tuple[float, float, int, int]:
    """Return a grid over ``outline`` with a point to spare all round: its
    first point's ``x`` and ``y``, and its columns and rows."""
    xs = [p.x for p in outline]
    ys = [p.y for p in outline]
    x0, y0 = min(xs) - spacing, min(ys) - spacing
    columns = math.ceil((max(xs) - x0) / spacing) + 2
    rows = math.ceil((max(ys) - y0) / spacing) + 2
    return x0, y0, columns, rows


def _grid_piece(
    places: dict[tuple[int, int], tuple[Point2D, float, float]],
    columns: int,
    rows: int,
) -> _Piece:
    """Return the solid over a grid's points: each ``(at, top, bottom)``,
    a cell's top and bottom where all four corners have one, and walls
    round the cells' edge."""
    positions: list[float] = []
    top_index: dict[tuple[int, int], int] = {}
    back_index: dict[tuple[int, int], int] = {}
    for key, (at, top, back) in places.items():
        top_index[key] = len(positions) // 3
        positions += (at.x, at.y, top)
        back_index[key] = len(positions) // 3
        positions += (at.x, at.y, back)
    triangles: list[int] = []
    edges: dict[tuple[tuple[int, int], tuple[int, int]], int] = {}
    for j in range(rows - 1):
        for i in range(columns - 1):
            corners = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            if not all(corner in places for corner in corners):
                continue
            a, b, c, d = (top_index[corner] for corner in corners)
            triangles += (a, b, c, a, c, d)
            a, b, c, d = (back_index[corner] for corner in corners)
            triangles += (a, c, b, a, d, c)
            for first, second in zip(corners, (*corners[1:], corners[0]), strict=True):
                edges[(first, second)] = edges.get((first, second), 0) + 1
    # Walls up the edge (and round a route cut through): each top edge used
    # by one cell only, down to the back beneath it.
    for first, second in edges:
        if (second, first) in edges:
            continue
        a, b = top_index[first], top_index[second]
        c, d = back_index[second], back_index[first]
        triangles += (a, d, c, a, c, b)
    return positions, triangles


def _round_drop(radius: float, distance: float) -> float:
    """Return how far a roundover lowers the face ``distance`` in from the edge."""
    if radius <= 0.0 or distance >= radius:
        return 0.0
    inset = radius - distance
    return radius - math.sqrt(max(0.0, radius * radius - inset * inset))


def _next_to(inside: list[list[bool]], i: int, j: int) -> bool:
    """Return whether a grid point outside has an inside one beside it."""
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            jj, ii = j + dj, i + di
            if 0 <= jj < len(inside) and 0 <= ii < len(inside[0]) and inside[jj][ii]:
                return True
    return False


def _fill(
    polygon: Sequence[Point2D],
    x0: float,
    y0: float,
    spacing: float,
    columns: int,
    rows: int,
) -> list[list[bool]]:
    """Return which grid points lie inside ``polygon`` (by scanlines)."""
    cells = [[False] * columns for _ in range(rows)]
    edges = list(zip(polygon, (*polygon[1:], polygon[0]), strict=True))
    for j in range(rows):
        y = y0 + j * spacing
        crossings = sorted(
            a.x + (y - a.y) * (b.x - a.x) / (b.y - a.y)
            for a, b in edges
            if (a.y <= y < b.y) or (b.y <= y < a.y)
        )
        for start, end in zip(crossings[0::2], crossings[1::2], strict=False):
            first = max(0, math.ceil((start - x0) / spacing))
            last = min(columns - 1, math.floor((end - x0) / spacing))
            for i in range(first, last + 1):
                cells[j][i] = True
    return cells


def _filled(
    polygons: Sequence[Sequence[Point2D]],
    x0: float,
    y0: float,
    spacing: float,
    columns: int,
    rows: int,
) -> list[list[bool]]:
    """Return which grid points lie inside any of ``polygons``."""
    cells = [[False] * columns for _ in range(rows)]
    for polygon in polygons:
        if len(polygon) < 3:
            continue
        for j, row in enumerate(_fill(polygon, x0, y0, spacing, columns, rows)):
            for i, inside in enumerate(row):
                if inside:
                    cells[j][i] = True
    return cells


def _route_depths(
    routes: Sequence[tuple[Sequence[Point2D], float]],
    x0: float,
    y0: float,
    spacing: float,
    columns: int,
    rows: int,
) -> list[list[float]]:
    """Return the deepest route at each grid point (0 for none)."""
    depths = [[0.0] * columns for _ in range(rows)]
    for outline, depth in routes:
        if len(outline) < 3:
            continue
        for j, row in enumerate(_fill(outline, x0, y0, spacing, columns, rows)):
            for i, inside in enumerate(row):
                if inside and depth > depths[j][i]:
                    depths[j][i] = depth
    return depths


class _SegmentIndex:
    """Nearest points on a closed outline, found through a bucket grid."""

    CELL = 8.0

    def __init__(self, outline: Sequence[Point2D]) -> None:
        self.segments = list(zip(outline, (*outline[1:], outline[0]), strict=True))
        self.buckets: dict[tuple[int, int], list[int]] = {}
        for index, (a, b) in enumerate(self.segments):
            for cell in self._cells(
                min(a.x, b.x), min(a.y, b.y), max(a.x, b.x), max(a.y, b.y)
            ):
                self.buckets.setdefault(cell, []).append(index)

    def _cells(
        self, low_x: float, low_y: float, high_x: float, high_y: float
    ) -> list[tuple[int, int]]:
        size = self.CELL
        return [
            (cx, cy)
            for cx in range(math.floor(low_x / size), math.floor(high_x / size) + 1)
            for cy in range(math.floor(low_y / size), math.floor(high_y / size) + 1)
        ]

    def distance(self, point: Point2D, reach: float) -> float:
        """Return the distance to the outline, or ``math.inf`` past ``reach``."""
        best = math.inf
        for _, distance in self._near(point, reach):
            best = min(best, distance)
        return best if best <= reach else math.inf

    def nearest(self, point: Point2D) -> Point2D:
        """Return the outline's point nearest ``point``."""
        reach = self.CELL
        while True:
            found = min(
                self._near(point, reach), key=lambda pair: pair[1], default=None
            )
            if found is not None:
                return found[0]
            reach *= 2.0

    def _near(self, point: Point2D, reach: float) -> list[tuple[Point2D, float]]:
        seen: set[int] = set()
        found: list[tuple[Point2D, float]] = []
        for cell in self._cells(
            point.x - reach, point.y - reach, point.x + reach, point.y + reach
        ):
            for index in self.buckets.get(cell, ()):
                if index in seen:
                    continue
                seen.add(index)
                a, b = self.segments[index]
                foot = _foot(point, a, b)
                found.append((foot, math.hypot(foot.x - point.x, foot.y - point.y)))
        return found


def _foot(point: Point2D, a: Point2D, b: Point2D) -> Point2D:
    """Return the point of segment ``a``-``b`` nearest ``point``."""
    ex, ey = b.x - a.x, b.y - a.y
    length = ex * ex + ey * ey
    t = 0.0 if length == 0.0 else ((point.x - a.x) * ex + (point.y - a.y) * ey) / length
    t = max(0.0, min(1.0, t))
    return Point2D(a.x + ex * t, a.y + ey * t)


# ---- the details: frets, markers and the nut ------------------------------------


def _neck_details(
    geometry: Prototype001Geometry, parameters: Prototype001Parameters
) -> dict[str, list[_Piece]]:
    surface = geometry.fretboard_surface
    tilt = _Tilt(*geometry.neck_tilt)
    layout = geometry.fret_layout
    slots = [*layout.slots]
    if layout.zero_fret_slot is not None:
        slots.append(layout.zero_fret_slot)

    # The markers flush with the board, a hair proud so they show.
    def under(at: Point2D) -> float:
        return _board_top(surface, at.y) - 0.6

    def face(at: Point2D) -> float:
        return _board_top(surface, at.y) + 0.1

    return {
        "Frets": [
            tilt.piece(_fret_piece(surface, slot, parameters.fret_height))
            for slot in slots
        ],
        "Markers": [
            tilt.piece(_plate_piece(marker.outline, _MARKER_SPACING, under, face))
            for marker in geometry.inlay_layout.markers
            if len(marker.outline) >= 3
        ],
        "Nut": [tilt.piece(_nut_piece(surface, parameters, geometry.locking_nut))],
    }


def _board_top(surface: FretboardSurface, y: float) -> float:
    """Return the board's playing surface's height ``y`` off the centreline."""
    radius = surface.radius
    return surface.center_thickness - radius + math.sqrt(max(0.0, radius**2 - y**2))


def _fret_piece(surface: FretboardSurface, slot: Line2D, height: float) -> _Piece:
    """Return a fret: its crown along ``slot``, edge to edge of the board
    and on its radius."""
    start, end = slot.start, slot.end
    lean = 0.0 if end.y == start.y else (end.x - start.x) / (end.y - start.y)
    centre = start.x - lean * start.y
    reach = surface.half_width_at(centre) - 0.3
    half = _FRET_CROWN / 2.0
    rows = []
    for k in range(11):
        y = -reach + 2.0 * reach * k / 10
        x = centre + lean * y
        z = _board_top(surface, y)
        crown = [
            Point3D(
                x - half * math.cos(math.pi * s / 6),
                y,
                z + height * math.sin(math.pi * s / 6),
            )
            for s in range(7)
        ]
        rows.append(
            [Point3D(x - half, y, z - 0.3), *crown, Point3D(x + half, y, z - 0.3)]
        )
    return _rows_piece(rows)


def _nut_piece(
    surface: FretboardSurface,
    parameters: Prototype001Parameters,
    nut: LockingNut | None,
) -> _Piece:
    """Return the nut, as high as the strings sit: across the board's end
    on the neck's shelf, or a slotted nut down in its slot in the board
    (behind a zero fret, set back)."""
    reach = surface.half_width_at(0.0)
    lean = surface.skew.at(0.0)
    thickness = parameters.nut_thickness
    front, bottom = 0.0, 0.0
    if nut is not None and not nut.is_locking:
        front, bottom = nut.front, nut.shelf_height
    rows = []
    for k in range(9):
        y = -reach + 2.0 * reach * k / 8
        x = lean * y + front
        top = _board_top(surface, y) + parameters.fret_height + _NUT_OVER_FRETS
        rows.append(
            [
                Point3D(x - thickness, y, bottom),
                Point3D(x - thickness, y, top),
                Point3D(x, y, top),
                Point3D(x, y, bottom),
            ]
        )
    return _rows_piece(rows)


# ---- the details: tuners -------------------------------------------------------


def _headstock_details(
    geometry: Prototype001Geometry, parameters: Prototype001Parameters
) -> dict[str, list[_Piece]]:
    headstock = geometry.headstock
    tilt = _Tilt(*geometry.neck_tilt)
    post = parameters.tuner_post_diameter / 2.0
    bushing = parameters.tuner_hole_diameter / 2.0 + 1.5
    pieces = []
    for (hole_side, x, y), angle in zip(
        parameters.tuner_centres(), parameters.key_angles(), strict=True
    ):
        base, normal = _tuner_seat(headstock, Point2D(x, y))
        back = _along(base, normal, -headstock.thickness)
        # Its gear under the back, its button out past the headstock's
        # side, turned toward the tip by its key's angle.
        housing = _along(back, normal, -5.0)
        side = (
            parameters.headstock_sign
            if hole_side == "bass"
            else -parameters.headstock_sign
        )
        turn = math.radians(angle)
        away = (-math.sin(turn), side * math.cos(turn), 0.0)
        button = _along(_along(housing, away, 26.0), normal, -2.0)
        pieces += [
            _cylinder_piece(_along(base, normal, -0.5), normal, bushing, bushing, 3.0),
            _cylinder_piece(base, normal, post, post, _POST_HEIGHT),
            _cylinder_piece(back, _scaled(normal, -1.0), 9.0, 9.0, 10.0),
            _cylinder_piece(housing, away, 1.6, 1.6, 21.0, sides=8),
            _cylinder_piece(button, normal, 6.5, 6.5, 4.0),
        ]
    return {"Tuners": [tilt.piece(piece) for piece in pieces]}


def _tuner_seat(headstock: HeadstockSolid, centre: Point2D) -> tuple[Vector, Vector]:
    """Return where a tuner sits on the headstock face, and the face's
    normal there (its posts stand along it)."""
    rise = headstock.face_z(centre.x + 0.5) - headstock.face_z(centre.x - 0.5)
    return (centre.x, centre.y, headstock.face_z(centre.x)), _unit((-rise, 0.0, 1.0))


# ---- the details: pickguard, pickups and knobs -----------------------------------


def _body_details(
    geometry: Prototype001Geometry, parameters: Prototype001Parameters
) -> dict[str, list[_Piece]]:
    body = geometry.body

    def surface(at: Point2D) -> float:
        return -body.top_drop_at(at.x, at.y)

    plates = [cover for cover in geometry.covers if cover.face == "top"]
    guards: list[_Piece] = []
    seats: list[tuple[Sequence[Point2D], float]] = []
    for cover in plates:
        foot = max(surface(p) for p in cover.outline)
        guards.append(
            _plate_piece(
                cover.outline,
                PREVIEW_SPACING,
                _level(foot),
                _level(foot + cover.thickness),
            )
        )
        seats.append((cover.outline, foot + cover.thickness))

    def seat(at: Point2D) -> float:
        """The height a part stands on: a top plate's, else the top's."""
        for outline, height in seats:
            if point_in_polygon(at, outline):
                return height
        return surface(at)

    # The pickups as the pickguard's openings show them, else as routed.
    openings = [
        slot.outline
        for cover in plates
        for slot in cover.slots
        if "pickup" in slot.name.lower()
    ]
    routes = [
        cavity.outline
        for cavity in (body.neck_pickup, body.bridge_pickup, *body.extra_cavities)
        if cavity is not None and "pickup" in cavity.name.lower()
    ]
    pickups = []
    for outline in openings or routes:
        foot = max(seat(p) for p in (*outline, _middle(outline)))
        pickups.append(
            _plate_piece(outline, 1.0, _level(foot - 3.0), _level(foot + _PICKUP_RISE))
        )
    up = (0.0, 0.0, 1.0)
    knobs = []
    holes = [
        *(hole for cover in plates for hole in cover.holes),
        *body.holes,
    ]
    for hole in holes:
        name = hole.name.lower()
        at = Point2D(hole.center_x, hole.center_y)
        if "pot" in name and "shaft" in name:
            foot, top, height = _KNOB
            knobs.append(
                _cylinder_piece((at.x, at.y, seat(at)), up, foot, top, height, 24)
            )
        elif "switch" in name and "shaft" in name:
            # A toggle's lever and its tip.
            base = (at.x, at.y, seat(at))
            knobs += [
                _cylinder_piece(base, up, 1.6, 1.4, 18.0, sides=10),
                _cylinder_piece(_along(base, up, 14.0), up, 4.0, 3.5, 10.0, sides=16),
            ]
    for cover in plates:
        for slot in cover.slots:
            if "switch" in slot.name.lower():
                # A blade switch's tip, up through its slot.
                middle = _middle(slot.outline)
                base = (middle.x, middle.y, seat(middle))
                knobs.append(_cylinder_piece(base, up, 3.5, 3.0, 11.0, sides=16))
    return {"Pickguard": guards, "Pickups": pickups, "Knobs": knobs}


def _level(height: float) -> Callable[[Point2D], float]:
    """Return a height the same at every point."""

    def at(_: Point2D) -> float:
        return height

    return at


def _middle(outline: Sequence[Point2D]) -> Point2D:
    """Return the middle of ``outline``'s points."""
    return Point2D(
        sum(p.x for p in outline) / len(outline),
        sum(p.y for p in outline) / len(outline),
    )


# ---- the details: bridge and strings ---------------------------------------------


def _bridge_details(
    geometry: Prototype001Geometry, parameters: Prototype001Parameters
) -> dict[str, list[_Piece]]:
    """The strings from their tuners over the nut to the saddles, the action
    set over the frets on the neck (and tilted with it), on to a stop
    tailpiece or into string-through holes; the bridge drawn from what it
    leaves on the body (``_bridge_pieces``)."""
    surface = geometry.fretboard_surface
    body = geometry.body
    tilt = _Tilt(*geometry.neck_tilt)
    count = parameters.string_count
    scale = surface.scale_length
    nut_lean, bridge_lean = surface.skew.at(0.0), surface.skew.at(scale)
    frets = parameters.fret_height
    posts = _posts_of_strings(geometry, parameters)
    tail = _string_anchors(body)
    paths: list[tuple[list[Vector], float]] = []
    for string in range(1, count + 1):
        side = parameters.bass_sign * ((count + 1) / 2.0 - string)
        nut_y = side * parameters.nut_string_spacing
        bridge_y = side * parameters.bridge_string_spacing
        # Thick to thin, bass to treble.
        radius = 0.6 - 0.3 * (string - 1) / max(1, count - 1)
        nut_z = _board_top(surface, nut_y) + frets + _NUT_OVER_FRETS + radius
        front = (nut_lean * nut_y, nut_y, nut_z)
        back = (front[0] - parameters.nut_thickness, nut_y, nut_z)
        post = posts[string - 1]
        wound = post if post is not None else (back[0] - 15.0, nut_y, nut_z)
        saddle = (
            scale + bridge_lean * bridge_y,
            bridge_y,
            _board_top(surface, bridge_y) + frets + _ACTION_AT_SADDLES + radius,
        )
        path = [tilt(*point) for point in (wound, back, front, saddle)]
        anchor = tail(path[-1])
        paths.append(([*path, *((anchor,) if anchor is not None else ())], radius))
    strings = [
        _cylinder_piece(a, _unit(_minus(b, a)), radius, radius, _length(a, b), 6)
        for path, radius in paths
        for a, b in zip(path, path[1:], strict=False)
    ]
    saddles = [(path[3], radius) for path, radius in paths]
    return {
        "Bridge": _bridge_pieces(body, saddles, parameters, bridge_lean),
        "Strings": strings,
    }


def _string_anchors(body: BodySolid) -> Callable[[Vector], Vector | None]:
    """Return where a string from a saddle ends past it: on a stop
    tailpiece's bar, in a string-through hole on the top (the nearest
    across), or nowhere further (a bridge that holds its strings)."""
    studs = [h for h in body.holes if h.name.startswith("Tailpiece stud")]
    through = [h for h in body.holes if h.name.startswith("String ")]

    def surface(x: float, y: float) -> float:
        return -body.top_drop_at(x, y)

    if studs:
        x = sum(h.center_x for h in studs) / len(studs)
        z = max(surface(h.center_x, h.center_y) for h in studs) + _TAILPIECE_HEIGHT
        return lambda saddle: (x, saddle[1], z + _TAILPIECE_RADIUS)
    if through:

        def into(saddle: Vector) -> Vector:
            hole = min(through, key=lambda h: abs(h.center_y - saddle[1]))
            return (hole.center_x, hole.center_y, surface(hole.center_x, hole.center_y))

        return into
    return lambda saddle: None


def _bridge_pieces(
    body: BodySolid,
    saddles: Sequence[tuple[Vector, float]],
    parameters: Prototype001Parameters,
    lean: float,
) -> list[_Piece]:
    """Return the bridge, drawn from what it leaves on the body: a
    Tune-o-matic's bar on its posts and its stop tailpiece on its studs;
    else a plate under the saddles, over the bridge's own footprint (a
    Kahler's), its recess (a Floyd Rose's), its screws and string holes (a
    hardtail's), or across the scale line, the unit down in its own routes
    (a Kahler's baseplate in its cutout, a Floyd Rose's block in its
    route); a saddle under each string."""
    up = (0.0, 0.0, 1.0)

    def surface(x: float, y: float) -> float:
        return -body.top_drop_at(x, y)

    holes = body.holes
    posts = [h for h in holes if h.name.startswith("Bridge post")]
    studs = [h for h in holes if h.name.startswith("Tailpiece stud")]
    plated = [h for h in holes if h.name.startswith(("Bridge screw", "String "))]
    recesses = [
        c
        for c in (*body.extra_cavities, *body.through_cavities)
        if c.name.endswith(" recess") and "fine-tuner" not in c.name
    ]
    half = min(4.5, parameters.bridge_string_spacing / 2.0 - 0.6)
    pieces: list[_Piece] = []
    if posts:
        # The bar on its posts, the saddles on it.
        low = min(z - radius for (_, _, z), radius in saddles)
        bar_top = low - _SADDLE_HEIGHT
        x = sum(h.center_x for h in posts) / len(posts)
        y0 = min(h.center_y for h in posts) - 6.0
        y1 = max(h.center_y for h in posts) + 6.0
        pieces.append(_box_piece(x - 5.0, x + 5.0, y0, y1, bar_top - 6.0, bar_top))
        for post in posts:
            foot = surface(post.center_x, post.center_y)
            height = max(1.0, bar_top - 6.0 - foot)
            pieces.append(
                _cylinder_piece(
                    (post.center_x, post.center_y, foot), up, 4.0, 4.0, height, 16
                )
            )
        floor = bar_top
    else:
        if body.bridge_footprint:
            outline: Sequence[Point2D] = body.bridge_footprint
        elif recesses:
            outline = recesses[0].outline
        elif plated:
            xs = [h.center_x for h in plated]
            ys = [h.center_y for h in plated]
            outline = _rectangle(
                min(xs) - 6.0, max(xs) + 6.0, min(ys) - 6.0, max(ys) + 6.0
            )
        else:
            middle = sum(x for (x, _, _), _ in saddles) / len(saddles)
            spread = (len(saddles) - 1) / 2.0 * parameters.bridge_string_spacing + 9.0
            outline = tuple(
                Point2D(middle + dx + lean * dy, dy)
                for dx, dy in (
                    (-14.0, -spread),
                    (22.0, -spread),
                    (22.0, spread),
                    (-14.0, spread),
                )
            )
        # Under the saddles too, which may stand ahead of the plate's own
        # footprint (a Kahler's, its cutout behind the scale line).
        outline = _reaching(
            outline,
            [
                Point2D(x + dx, y + dy)
                for (x, y, _), _ in saddles
                for dx in (-3.5, 10.5)
                for dy in (-half - 2.0, half + 2.0)
            ],
        )
        heights = [surface(p.x, p.y) for p in outline]
        floor = max(heights) + _PLATE_THICKNESS
        pieces.append(
            _plate_piece(outline, 1.0, _level(min(heights) - 1.0), _level(floor))
        )
        # The unit down in its own routes: a Kahler's baseplate in its
        # cutout, a Floyd Rose's block in its route.
        for route in (*body.extra_cavities, *body.through_cavities):
            if not route.name.startswith(
                "Bridge baseplate"
            ) and not route.name.endswith("block route"):
                continue
            xs = [p.x for p in route.outline]
            ys = [p.y for p in route.outline]
            centre = Point2D(sum(xs) / len(xs), sum(ys) / len(ys))
            depth = min(route.depth, _BLOCK_DEPTH) - 1.0
            pieces.append(
                _plate_piece(
                    _rectangle(
                        min(xs) + 1.0, max(xs) - 1.0, min(ys) + 1.0, max(ys) - 1.0
                    ),
                    1.0,
                    _level(surface(centre.x, centre.y) - depth),
                    _level(floor - 0.5),
                )
            )
    for (x, y, z), radius in saddles:
        top = max(floor + 1.0, z - radius)
        pieces.append(
            _box_piece(x - 1.5, x + 8.5, y - half, y + half, floor - 0.5, top)
        )
    if studs:
        # The stop tailpiece's bar on its studs.
        x = sum(h.center_x for h in studs) / len(studs)
        foot = max(surface(h.center_x, h.center_y) for h in studs)
        for stud in studs:
            pieces.append(
                _cylinder_piece(
                    (stud.center_x, stud.center_y, foot - 1.0),
                    up,
                    5.0,
                    5.0,
                    _TAILPIECE_HEIGHT + 1.0,
                    16,
                )
            )
        y0 = min(h.center_y for h in studs) - 8.0
        y1 = max(h.center_y for h in studs) + 8.0
        pieces.append(
            _cylinder_piece(
                (x, y0, foot + _TAILPIECE_HEIGHT - _TAILPIECE_RADIUS),
                (0.0, 1.0, 0.0),
                _TAILPIECE_RADIUS,
                _TAILPIECE_RADIUS,
                y1 - y0,
                16,
            )
        )
    return pieces


def _reaching(
    outline: Sequence[Point2D], points: Sequence[Point2D]
) -> Sequence[Point2D]:
    """Return ``outline``, or the rectangle round it and ``points`` where
    any of them lies outside it."""
    if all(point_in_polygon(point, outline) for point in points):
        return outline
    xs = [p.x for p in (*outline, *points)]
    ys = [p.y for p in (*outline, *points)]
    return _rectangle(min(xs), max(xs), min(ys), max(ys))


def _rectangle(x0: float, x1: float, y0: float, y1: float) -> tuple[Point2D, ...]:
    return (Point2D(x0, y0), Point2D(x1, y0), Point2D(x1, y1), Point2D(x0, y1))


def _posts_of_strings(
    geometry: Prototype001Geometry, parameters: Prototype001Parameters
) -> list[Vector | None]:
    """Return where each string, bass first, is wound on its tuner's post
    (the tuner ``string_tuners`` gives it), or ``None`` for a string with
    no post."""
    centres = parameters.tuner_centres()
    posts: list[Vector | None] = []
    for tuner in parameters.string_tuners():
        if tuner is None:
            posts.append(None)
            continue
        _, x, y = centres[tuner]
        base, normal = _tuner_seat(geometry.headstock, Point2D(x, y))
        posts.append(_along(base, normal, _WIND_HEIGHT))
    return posts


# ---- the details: solids -------------------------------------------------------


def _cylinder_piece(
    base: Vector,
    axis: Vector,
    foot: float,
    top: float,
    height: float,
    sides: int = 20,
) -> _Piece:
    """Return a cylinder (a cone's frustum if ``foot`` and ``top``, its
    radii, differ) standing ``height`` on ``base`` along the unit ``axis``."""
    across = (1.0, 0.0, 0.0) if abs(axis[1]) > 0.9 else (0.0, 1.0, 0.0)
    u = _unit(_cross(axis, across))
    v = _cross(axis, u)
    positions: list[float] = []
    for radius, lift in ((foot, 0.0), (top, height)):
        for k in range(sides):
            turn = 2.0 * math.pi * k / sides
            c, s = math.cos(turn) * radius, math.sin(turn) * radius
            positions += (
                base[n] + axis[n] * lift + u[n] * c + v[n] * s for n in range(3)
            )
    triangles: list[int] = []
    for k in range(sides):
        a, b = k, (k + 1) % sides
        triangles += (a, b, sides + b, a, sides + b, sides + a)
    triangles += _cap(positions, list(reversed(range(sides))))
    triangles += _cap(positions, list(range(sides, 2 * sides)))
    return positions, triangles


def _box_piece(
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
    lean: float = 0.0,
) -> _Piece:
    """Return a box, its ends along X leaning ``lean`` (X across Y, as a
    fanned bridge's line)."""
    return _rows_piece(
        [
            [
                Point3D(x0 + lean * y, y, z0),
                Point3D(x0 + lean * y, y, z1),
                Point3D(x1 + lean * y, y, z1),
                Point3D(x1 + lean * y, y, z0),
            ]
            for y in (y0, y1)
        ]
    )


# ---- meshes --------------------------------------------------------------------


def _part(name: str, pieces: Sequence[_Piece]) -> PreviewPart:
    """Return the part of ``pieces``, each turned outward (a positive volume)."""
    positions: list[float] = []
    triangles: list[int] = []
    for piece_positions, piece_triangles in pieces:
        offset = len(positions) // 3
        positions += piece_positions
        triangles += (offset + v for v in _outward(piece_positions, piece_triangles))
    return PreviewPart(name, PREVIEW_COLOURS[name], tuple(positions), tuple(triangles))


def _outward(positions: list[float], triangles: list[int]) -> list[int]:
    """Return a closed mesh's triangles turned outward (a positive volume)."""
    volume = 0.0
    for index in range(0, len(triangles), 3):
        a, b, c = (
            tuple(positions[3 * v : 3 * v + 3]) for v in triangles[index : index + 3]
        )
        volume += _dot(a, _cross(b, c))
    if volume >= 0.0:
        return triangles
    return [
        vertex
        for index in range(0, len(triangles), 3)
        for vertex in (triangles[index], triangles[index + 2], triangles[index + 1])
    ]


def _minus(a: Vector, b: Vector) -> Vector:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _cross(a: Vector, b: Vector) -> Vector:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _dot(a: Vector, b: Vector) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _unit(a: Vector) -> Vector:
    size = math.sqrt(_dot(a, a)) or 1.0
    return (a[0] / size, a[1] / size, a[2] / size)


def _scaled(a: Vector, factor: float) -> Vector:
    return (a[0] * factor, a[1] * factor, a[2] * factor)


def _along(point: Vector, direction: Vector, distance: float) -> Vector:
    """Return ``point`` moved ``distance`` along the unit ``direction``."""
    return (
        point[0] + direction[0] * distance,
        point[1] + direction[1] * distance,
        point[2] + direction[2] * distance,
    )


def _length(a: Vector, b: Vector) -> float:
    return math.sqrt(_dot(_minus(b, a), _minus(b, a)))


def _little_endian(values: array) -> bytes:  # type: ignore[type-arg]
    """Return ``values``' bytes, little-endian whatever the machine."""
    if sys.byteorder == "big":
        values.byteswap()
    return values.tobytes()


__all__ = [
    "DETAILS",
    "PREVIEW_COLOURS",
    "PREVIEW_SPACING",
    "PreviewPart",
    "detail_parts",
    "preview_parts",
    "stl_bytes",
]
