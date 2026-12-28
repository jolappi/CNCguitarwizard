"""Routing templates of the Prototype001 instrument for a laser cutter.

``render_template_dxfs`` draws each template in a DXF of its own, 1:1 in
millimetres: the body's outline with its drill centres, a plate a set of
routes with a window for each, the neck, an angled headstock laid flat and
the fretboard. Cut from sheet, they guide a router's bearing or a pencil.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence
from typing import TYPE_CHECKING

from ...cam import neck_plan_polygon
from ...geometry.body import Cavity, outlines_overlap
from ...geometry.neck.outline import clip_to_heel_end
from ...geometry.primitives import Point2D, offset_polygon
from ..svg.plan_view import _fretboard_polygon, _nut_polygon
from .document import DxfDocument

if TYPE_CHECKING:
    from ...presets import Prototype001Geometry

Outline = Sequence[Point2D]

CUT_LAYER = "CUT"
"""What the laser cuts through, in red."""

MARK_LAYER = "MARK"
"""What it only marks on the surface, in blue."""

NOTES_LAYER = "NOTES"
"""The template's name and depths, below it, in green: not for the laser."""

DRILL_CENTRE = 2.0
"""The hole cut at a drill's centre, in mm, for a punch or a pencil."""

MIN_WEB = 3.0
"""The least wood between two windows of one template, in mm."""

NOTE_HEIGHT = 4.0
"""The notes' height, in mm."""


def render_template_dxfs(geometry: Prototype001Geometry) -> dict[str, str]:
    """Return every routing template's DXF by its file name's stem.

    The body's are seen from the side they lie on, the back's turned over
    about the centreline; all share the body's outline, so each lies where
    the one before it did. Shapes are the finished size: the laser's kerf
    is its own program's setting.
    """
    body = geometry.body
    mounting = body.bridge_mounting
    top_holes = [
        *((pivot, mounting.pivot_hole_diameter) for pivot in mounting.pivot_holes),
        *((h.center, h.diameter) for h in (*body.holes, *body.control_top_marks)),
    ]
    back_holes = [
        (h.center, h.diameter) for h in (*body.rear_holes, *body.control_back_marks)
    ]
    back = [_turned_over(body.outline.points)]
    templates = {
        "Template_Body_top_outline": _template(
            "Body outline and the top's drill centres",
            body.outline.points,
            holes=top_holes,
        )
    }
    if back_holes:
        templates["Template_Body_back_outline"] = _template(
            "Body outline and the back's drill centres, seen from the back",
            back[0],
            holes=[(_turned_over([at])[0], size) for at, size in back_holes],
        )
    faces: tuple[tuple[str, str, Outline, list[tuple[str, float, Outline]]], ...] = (
        ("top", "top", body.outline.points, _routes(body.top_cavities)),
        (
            "core",
            "core's top, before the cap is glued on",
            body.outline.points,
            _routes(body.core_cavities),
        ),
        (
            "back",
            "back, seen from the back",
            back[0],
            [
                (name, depth, _turned_over(outline))
                for rear in body.rear_cavities
                for name, depth, outline in _routes(rear.routes)
            ],
        ),
    )
    for face, where, outline, routes in faces:
        for number, plate in enumerate(_plates(routes), 1):
            templates[f"Template_Body_{face}_routes_{number}"] = _template(
                f"Body routes {number}: the {where}",
                outline,
                windows=[window for _, _, window in plate],
                notes=[
                    f"{name}: {round(depth, 1):g} mm deep" for name, depth, _ in plate
                ],
            )
    templates |= _neck_templates(geometry)
    layout = geometry.fret_layout
    zero = layout.zero_fret_slot
    slots = [
        layout.cut_slot(line)
        for line in (*((zero,) if zero is not None else ()), *layout.slots)
    ]
    inlays = [
        shape
        for marker in geometry.inlay_layout.markers
        for shape in (marker.outline, *marker.holes)
    ]
    templates["Template_Fretboard"] = _template(
        "Fretboard: the fret slots and inlays marked",
        _fretboard_polygon(geometry),
        marks=inlays,
        lines=[(slot.start, slot.end) for slot in slots],
    )
    return templates


def _neck_templates(geometry: Prototype001Geometry) -> dict[str, str]:
    """Return the neck's template, an angled headstock's one of its own.

    Behind its break an angled headstock is drawn flat on its face, so
    longer than its plan by the angle.
    """
    through = geometry.neck_through
    plan = through.plan if through is not None else neck_plan_polygon(geometry)
    headstock = geometry.headstock
    tuners = [(hole.center, hole.diameter) for hole in geometry.tuner_layout.holes]
    nut = [_nut_polygon(geometry)]
    angle = headstock.angle.angle_degrees
    if angle == 0.0:
        return {
            "Template_Neck": _template(
                "Neck and headstock", plan, holes=tuners, marks=nut
            )
        }
    break_x = headstock.face_pivot_x
    stretch = 1.0 / math.cos(math.radians(angle))

    def on_face(point: Point2D) -> Point2D:
        return Point2D(break_x + (point.x - break_x) * stretch, point.y)

    def ahead(points: Outline) -> list[Point2D]:
        return [Point2D(-point.x, point.y) for point in points]

    neck = ahead(_behind(ahead(plan), -break_x))
    return {
        "Template_Neck": _template(
            "Neck, to the headstock's break behind the nut", neck, marks=nut
        ),
        "Template_Headstock": _template(
            f"Headstock, flat on its {angle:g} degree face from the break on",
            [on_face(point) for point in _behind(plan, break_x)],
            holes=[(on_face(centre), size) for centre, size in tuners],
        ),
    }


def _behind(polygon: Outline, limit: float) -> tuple[Point2D, ...]:
    """Return the part of ``polygon`` with X at most ``limit``."""
    return clip_to_heel_end(polygon, limit, 0.0, 0.0, 0.0, square_too=True)


def _turned_over(points: Outline) -> tuple[Point2D, ...]:
    """Return ``points`` seen from the back, turned about the centreline."""
    return tuple(Point2D(point.x, -point.y) for point in points)


def _routes(cavities: Iterable[Cavity]) -> list[tuple[str, float, Outline]]:
    """Return each cavity's name, depth and outline."""
    return [(cavity.name, cavity.depth, cavity.outline) for cavity in cavities]


def _plates(
    routes: Iterable[tuple[str, float, Outline]],
) -> list[list[tuple[str, float, Outline]]]:
    """Share routes out so that no plate's windows meet.

    A recess and the cavity in its floor, or a pickup route and its wire
    channel, need an edge each for the bearing: every route goes in the
    first plate where ``MIN_WEB`` of it is left round the window.
    """
    plates: list[list[tuple[str, float, Outline]]] = []
    for route in routes:
        wide = offset_polygon(route[2], MIN_WEB, inward=False)
        for plate in plates:
            if not any(outlines_overlap(wide, tuple(other[2])) for other in plate):
                plate.append(route)
                break
        else:
            plates.append([route])
    return plates


def _template(
    title: str,
    outline: Outline,
    *,
    windows: Iterable[Outline] = (),
    holes: Iterable[tuple[Point2D, float]] = (),
    marks: Iterable[Outline] = (),
    lines: Iterable[tuple[Point2D, Point2D]] = (),
    notes: Iterable[str] = (),
) -> str:
    """Return one template's DXF, its lower left corner at the origin.

    A neck pocket's window runs on past the body's edge, so the laser
    leaves its mouth open.
    """
    windows = list(windows)
    drawn = [point for shape in (outline, *windows) for point in shape]
    left = min(point.x for point in drawn)
    right = max(point.x for point in drawn)
    bottom = min(point.y for point in drawn)

    def at(point: Point2D) -> Point2D:
        return Point2D(point.x - left, point.y - bottom)

    dxf = DxfDocument()
    cut = dxf.layer(CUT_LAYER, 1)
    mark = dxf.layer(MARK_LAYER, 5)
    text = dxf.layer(NOTES_LAYER, 3)
    for shape in marks:
        dxf.polyline([at(point) for point in shape], mark)
    for start, end in (*lines, (Point2D(left, 0.0), Point2D(right, 0.0))):
        dxf.line(at(start), at(end), mark)
    for centre, diameter in holes:
        if diameter > DRILL_CENTRE:
            dxf.circle(at(centre), diameter / 2.0, mark)
        dxf.circle(at(centre), min(DRILL_CENTRE, diameter) / 2.0, cut)
    for window in windows:
        dxf.polyline([at(point) for point in window], cut)
    # The outline last: the sheet holds the template until then.
    dxf.polyline([at(point) for point in outline], cut)
    for index, note in enumerate((title, *notes), 1):
        dxf.text(Point2D(0.0, -2.0 * NOTE_HEIGHT * index), NOTE_HEIGHT, note, text)
    return dxf.render()
