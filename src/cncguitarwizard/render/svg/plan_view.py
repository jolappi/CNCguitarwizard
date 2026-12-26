"""A one-glance plan view of the whole Prototype001 instrument."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import TYPE_CHECKING

from ...geometry.primitives import Point2D

if TYPE_CHECKING:
    from ...presets import Prototype001Geometry


def render_plan_view_svg(
    geometry: Prototype001Geometry, frame_of: Prototype001Geometry | None = None
) -> str:
    """Return an SVG of the body, neck, headstock, and every routed feature.

    The drawing is the model seen from the front, standing up: the
    headstock at the top, the model's X (nut toward tail) running down
    the page and +Y to the right — the side view turned a quarter turn
    clockwise, not mirrored. Top-face cavities are filled,
    rear cavities and a neck plate are dashed, holes are circles, frets are lines, and
    the inlays are drawn as their own outlines. The nut is drawn on its
    seat: bone white, or dark for a locking nut; a fretboard that runs on
    under the nut (a slotted nut's, an R2 locking nut's) reaches under it
    and on behind it, a line marking where a slotted nut's board starts
    sloping down to its end. Each part carries its name (``<title>``), so
    a browser shows what it is under the pointer.

    ``frame_of`` draws it on another design's page instead of its own (its
    size and place on it): two designs so drawn lie one over the other,
    as a setting's picture shows what changing the setting does.
    """
    body = geometry.body
    frame = frame_of or geometry
    points: list[Point2D] = list(frame.body.outline.points)
    points.extend(frame.headstock.plan.boundary)
    min_x = min(point.x for point in points) - 15.0
    max_x = max(point.x for point in points) + 15.0
    min_y = min(point.y for point in points) - 15.0
    max_y = max(point.y for point in points) + 15.0
    # Portrait: the page is as wide as the instrument and as tall as it
    # is long.
    width = max_y - min_y
    height = max_x - min_x

    def screen(x: float, y: float) -> tuple[str, str]:
        # A quarter turn clockwise of "X right, +Y up": the headstock (at
        # negative X) goes to the top and +Y to the right.
        return f"{y - min_y:.2f}", f"{x - min_x:.2f}"

    def path(polygon: Iterable[Point2D], style: str, title: str = "") -> str:
        data = " ".join(
            f"{'M' if index == 0 else 'L'}{','.join(screen(point.x, point.y))}"
            for index, point in enumerate(polygon)
        )
        return _element("path", f'd="{data} Z" {style}', title)

    def circle(x: float, y: float, radius: float, style: str, title: str = "") -> str:
        cx, cy = screen(x, y)
        return _element(
            "circle", f'cx="{cx}" cy="{cy}" r="{radius:.2f}" {style}', title
        )

    def line(
        x1: float, y1: float, x2: float, y2: float, style: str, title: str = ""
    ) -> str:
        (ax, ay), (bx, by) = screen(x1, y1), screen(x2, y2)
        return _element(
            "line", f'x1="{ax}" y1="{ay}" x2="{bx}" y2="{by}" {style}', title
        )

    wood = 'fill="#f1e4c8" stroke="#6b4a1f" stroke-width="0.8"'
    fretboard = (
        # A one-piece neck's board is the neck's own wood.
        'fill="#f1e4c8" stroke="#6b4a1f" stroke-width="0.5"'
        if geometry.fretboard_one_piece
        else 'fill="#3b2a1a" stroke="#1f150c" stroke-width="0.5"'
    )
    pocket = 'fill="#f2c4b3" fill-opacity="0.85" stroke="#7a3a1a" stroke-width="0.5"'
    rear = (
        'fill="#c9b7e6" fill-opacity="0.45" stroke="#5a3a8a" stroke-width="0.6" '
        'stroke-dasharray="3,2"'
    )
    on_back = 'fill="none" stroke="#5a3a8a" stroke-width="0.4" stroke-dasharray="1,2"'
    hole = 'fill="#fff" stroke="#222" stroke-width="0.5"'
    fret = 'stroke="#d9c9a8" stroke-width="0.6"'
    inlay = 'fill="#e8e2d0" stroke="none"'

    parts = [
        (
            '<svg xmlns="http://www.w3.org/2000/svg" '
            f'viewBox="0 0 {width:.2f} {height:.2f}" '
            f'width="{width * 1.2:.0f}" height="{height * 1.2:.0f}">'
        ),
        path(body.outline.points, wood, "Body"),
        # A neck-through's block runs on from the neck, a shade darker; its
        # long sides are the glue lines to the wings.
        *(
            (
                path(
                    geometry.neck_through.block.outline,
                    'fill="#e2cc9f" stroke="#6b4a1f" stroke-width="0.6"',
                    "Neck-through block",
                ),
            )
            if geometry.neck_through is not None and not geometry.neck_through.one_piece
            else ()
        ),
        path(geometry.headstock.plan.boundary, wood, "Headstock"),
        path(geometry.neck_outline.boundary, wood, "Neck"),
    ]
    parts.append(path(_fretboard_polygon(geometry), fretboard, "Fretboard"))
    nut = geometry.locking_nut
    nut_look = (
        'fill="#3c3c3c" stroke="#111" stroke-width="0.5"'
        if nut is not None and nut.is_locking
        else 'fill="#efe8d6" stroke="#8a7a5a" stroke-width="0.5"'
    )
    nut_name = "Locking nut" if nut is not None and nut.is_locking else "Nut"
    parts.append(path(_nut_polygon(geometry), nut_look, nut_name))
    if nut is not None and not nut.is_locking and nut.spec.taper > 0.0:
        # Where the board behind a slotted nut starts sloping down.
        back = nut.spec.set_back + nut.spec.depth + nut.spec.lip
        half = nut.neck_width / 2.0
        parts.append(
            line(
                -nut.lean * half - back,
                -half,
                nut.lean * half - back,
                half,
                'stroke="#7a6040" stroke-width="0.4"',
            )
        )
    # Each slot as it is cut: blind ones short of the board's edges.
    layout = geometry.fret_layout
    zero = layout.zero_fret_slot
    named_slots = [
        *(((zero, "Zero fret slot"),) if zero is not None else ()),
        *((slot, f"Fret slot {number}") for number, slot in enumerate(layout.slots, 1)),
    ]
    for fret_line, name in named_slots:
        slot = layout.cut_slot(fret_line)
        parts.append(
            line(slot.start.x, slot.start.y, slot.end.x, slot.end.y, fret, name)
        )
    for marker in geometry.inlay_layout.markers:
        parts.append(path(marker.outline, inlay, f"Inlay, fret {marker.fret_number}"))
        # The wood left standing inside it (an ankh's loop), the board's.
        for island in marker.holes:
            parts.append(
                path(island, fretboard, f"Inlay hole, fret {marker.fret_number}")
            )
    # Carbon fibre bars under the fretboard, dashed.
    if geometry.carbon_rods is not None:
        for channel in geometry.carbon_rods.channels():
            parts.append(
                path(
                    channel,
                    'fill="none" stroke="#9a9a9a" stroke-width="0.5" '
                    'stroke-dasharray="3,2"',
                    "Carbon fibre rod",
                )
            )
    # The truss rod's channel under the fretboard, dashed as the bars.
    parts.append(
        path(
            geometry.truss_rod_channel.top_boundary,
            'fill="none" stroke="#c8b48a" stroke-width="0.5" stroke-dasharray="3,2"',
            "Truss rod channel",
        )
    )
    for tuner in geometry.tuner_layout.holes:
        parts.append(
            circle(
                tuner.center.x,
                tuner.center.y,
                tuner.diameter / 2.0,
                hole,
                f"Tuner hole, {tuner.side} {tuner.index}",
            )
        )
    # A headstock-adjusted truss rod's trough shows in the headstock face, a
    # spoke wheel's recess in the fretboard.
    truss = geometry.truss_rod_channel
    if truss.adjuster_boundary:
        title = (
            "Truss rod spoke wheel recess"
            if truss.wheel_in_neck
            else "Truss rod adjuster trough"
        )
        parts.append(path(truss.adjuster_boundary, pocket, title))
    # A vintage rod's walnut in the neck's back, dashed as the carbon bars
    # under the fretboard: the strip over the rod and the teardrop plug
    # over its anchor.
    rod = geometry.vintage_truss_rod
    if rod is not None:
        walnut = (
            'fill="none" stroke="#c08850" stroke-width="0.6" stroke-dasharray="3,2"'
        )
        parts.append(path(rod.strip_outline, walnut, "Walnut strip (back)"))
        if rod.has_plug:
            parts.append(path(rod.plug_outline, walnut, "Walnut teardrop plug (back)"))

    # A carved top's plateau, dashed: the top falls outside it.
    if body.carved_top is not None:
        parts.append(
            path(
                body.carved_top.plateau,
                'fill="none" stroke="#8a6a3a" stroke-width="0.6" '
                'stroke-dasharray="5,3"',
                "Carved top's plateau",
            )
        )
    # A stepped top's step walls, solid: each band outside one a step lower.
    if body.stepped_top is not None:
        for boundary in body.stepped_top.boundaries:
            parts.append(
                path(
                    boundary,
                    'fill="none" stroke="#6a4a8a" stroke-width="0.6"',
                    "Stepped top's step",
                )
            )
    # Arm contour (top) and belly cut (back), under the cavities.
    for contour in body.contours:
        look = (
            'fill="#9cc79a" fill-opacity="0.45" stroke="#3d6b3a" stroke-width="0.4"'
            if contour.face == "top"
            else 'fill="#9aa9d6" fill-opacity="0.35" stroke="#34457a" '
            'stroke-width="0.4" stroke-dasharray="3,2"'
        )
        parts.append(path(contour.region(), look, contour.name))
    # An epoxy tray over the top, amber, its walls left standing in wood
    # (under the routes cut inside them).
    if body.epoxy_tray is not None:
        amber = 'fill="#e8b04a" fill-opacity="0.35" stroke="#a8721a" stroke-width="0.5"'
        parts.append(path(body.epoxy_tray.outline, amber, "Epoxy tray"))
        for wall in body.epoxy_tray.walls:
            parts.append(
                path(
                    wall,
                    'fill="#f1e4c8" stroke="#a8721a" stroke-width="0.3"',
                    "Epoxy tray wall",
                )
            )
    for cavity in body.top_cavities:
        parts.append(path(cavity.outline, pocket, cavity.name))
    for rear_cavity in body.rear_cavities:
        # A cover screwed onto the back is drawn where it lies, unrouted.
        parts.append(
            path(
                rear_cavity.cover_recess.outline,
                on_back if rear_cavity.cover_on_back else rear,
                f"{rear_cavity.cover_recess.name} "
                + ("(on the back)" if rear_cavity.cover_on_back else "(back)"),
            )
        )
        for rear_pocket in rear_cavity.pockets:
            parts.append(path(rear_pocket.outline, rear, f"{rear_pocket.name} (back)"))
    # A bolt-on neck's plate on the back, dashed in steel grey.
    if body.neck_plate:
        plate = (
            'fill="#c8ccd2" fill-opacity="0.55" stroke="#4a5058" '
            'stroke-width="0.6" stroke-dasharray="3,2"'
        )
        parts.append(path(body.neck_plate, plate, "Neck plate (back)"))
    pivot_radius = body.bridge_mounting.pivot_hole_diameter / 2.0
    for pivot in body.bridge_mounting.pivot_holes:
        parts.append(circle(pivot.x, pivot.y, pivot_radius, hole, "Bridge pivot hole"))
    for drilled in (*body.holes, *body.control_top_marks):
        parts.append(
            circle(
                drilled.center_x,
                drilled.center_y,
                drilled.diameter / 2.0,
                hole,
                drilled.name,
            )
        )
    rear_hole = (
        'fill="#fff" fill-opacity="0.6" stroke="#5a3a8a" stroke-width="0.5" '
        'stroke-dasharray="2,1.5"'
    )
    # A cover's screws, small on its ledge, drawn solid to stand out.
    cover_screw = 'fill="#fff" stroke="#3b2366" stroke-width="0.7"'
    for drilled in (*body.rear_holes, *body.control_back_marks):
        parts.append(
            circle(
                drilled.center_x,
                drilled.center_y,
                drilled.diameter / 2.0,
                cover_screw if "cover screw" in drilled.name else rear_hole,
                f"{drilled.name} (back)",
            )
        )
    jack = body.jack_hole
    if jack is not None:
        parts.append(
            circle(jack.start_x, jack.start_y, jack.diameter / 2.0, hole, "Output jack")
        )
    # The holes drilled by hand at an angle (a tremolo claw's screws, a
    # tilted neck plate's bolts), dashed.
    for side in body.side_holes:
        parts.append(
            line(
                side.start.x,
                side.start.y,
                side.end.x,
                side.end.y,
                f'stroke="#7d3c98" stroke-width="{side.diameter:g}" '
                'stroke-opacity="0.45" stroke-dasharray="2,1.5"',
                side.name,
            )
        )
    # The routes into the core under a separate top (its wire channels and
    # chambers), hidden once the top is glued on: dashed green.
    for cavity in body.core_cavities:
        parts.append(
            path(
                cavity.outline,
                'fill="#2e8b57" fill-opacity="0.08" stroke="#2e8b57" '
                'stroke-width="0.6" stroke-dasharray="3,2"',
                f"{cavity.name} (under the top, {cavity.depth:g} mm deep)",
            )
        )
    # The wire holes drilled by hand, dashed from cavity to cavity.
    for wire in body.wire_holes:
        parts.append(
            line(
                wire.start.x,
                wire.start.y,
                wire.end.x,
                wire.end.y,
                f'stroke="#c0392b" stroke-width="{wire.diameter:g}" '
                'stroke-opacity="0.45" stroke-dasharray="3,2"',
                wire.name,
            )
        )
    parts.append(
        line(
            min_x + 5.0,
            0.0,
            max_x - 5.0,
            0.0,
            'stroke="#999" stroke-width="0.3" stroke-dasharray="4,3"',
        )
    )
    parts.append("</svg>")
    return "\n".join(parts)


def _element(tag: str, attributes: str, title: str) -> str:
    """Return an SVG element, its name (if any) as its tooltip."""
    if not title:
        return f"<{tag} {attributes}/>"
    return f"<{tag} {attributes}><title>{_escape(title)}</title></{tag}>"


def _escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _fretboard_polygon(geometry: Prototype001Geometry) -> Sequence[Point2D]:
    """Return the fretboard's plan outline from the nut to its end.

    Taken from the surface's end rows, so slanted frets slant both ends,
    and through the rows along a heel's flare.
    A board that runs on under the nut reaches the nut's seat further back,
    and one reaching a round heel's end is rounded with it. A spoke wheel's
    recess is cut out of its end.
    """
    first, *rest = geometry.fretboard_surface.outline_rows()
    nut = geometry.locking_nut
    back = nut.seat_length if nut is not None and nut.on_fretboard else 0.0
    board = geometry.neck_outline.trimmed(
        (
            Point2D(first[0].x - back, first[0].y),
            *(Point2D(row[0].x, row[0].y) for row in rest),
            *(Point2D(row[-1].x, row[-1].y) for row in reversed(rest)),
            Point2D(first[-1].x - back, first[-1].y),
        )
    )
    return geometry.truss_rod_channel.notched(board)


def _nut_polygon(geometry: Prototype001Geometry) -> Sequence[Point2D]:
    """Return the nut in plan, its front face on the (leaning) nut line.

    A locking or slotted nut is as deep as it is; a plain nut fills its
    shelf. A locking nut is its own width, any other the neck's.
    """
    headstock = geometry.headstock
    nut = geometry.locking_nut
    half = (
        nut.spec.width
        if nut is not None and nut.is_locking
        else headstock.plan.nut_width
    ) / 2.0
    depth = nut.spec.depth if nut is not None else headstock.nut_seat_length
    # Behind a zero fret the nut stands back from the nut line.
    front = nut.front if nut is not None else 0.0
    lean = headstock.nut_lean
    return tuple(
        Point2D(lean * y + dx, y)
        for dx, y in (
            (front, -half),
            (front, half),
            (front - depth, half),
            (front - depth, -half),
        )
    )
