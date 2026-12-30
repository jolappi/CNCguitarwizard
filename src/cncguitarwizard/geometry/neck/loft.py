"""The neck's back as one loft: the headstock, the neck and between them.

A headstock's flat back and the neck's rounded one meet behind the nut. The
rows here run from the headstock's tip to the heel, blending the one into
the other, so the FreeCAD model, the pictures and the neck's programs all
follow the same back.
"""

from __future__ import annotations

import math

from ..primitives import Point3D
from .back_surface import DRAWN_ROW_GAP, NeckBackSurface
from .back_transition import BackTransition
from .headstock import HeadstockSolid
from .volute import Volute, side_share

HEADSTOCK_FACE_ALLOWANCE = 0.5
"""Extra height of the lofted headstock top, cut back to the true face (mm).

The joined neck loft keeps its top edge at the nut height over the whole
nut shelf and then eases down onto the headstock's tilted face. Lofting the
headstock this much proud of that face, and cutting the true face off
afterwards, gives the same vertical step at the end of the shelf as the
neck G-code: the cutter crosses the loft cleanly instead of touching it.
"""

HEADSTOCK_FACE_EASE_LENGTH = 8.0
"""Length over which the lofted top edge eases from the shelf down (mm)."""

HEADSTOCK_BLEND_LENGTH = 20.0
"""How far behind the nut, in mm, the headstock's rows begin blending into
the neck's (see ``_headstock_transition_sections``)."""

MIN_SECTION_GAP = 0.2
"""Least distance between two loft sections along the neck, in mm."""

LOFT_POINT_GAP = 0.001
"""Least distance between neighbouring points of a loft section, in mm:
FreeCAD's polygon drops a point on top of the one before it, and a section
with fewer edges than the others stalls the loft, matching them (a
locking nut, a zero fret and a drawn root behind an angled headstock's
nut met so in three sections)."""

NECK_SPLICE_GAP = 1.0
"""How far past the headstock transition's last loft row, in mm, the
neck's own rows pick up again: a station of the neck's a hair past it
(0.03 mm) made the loft bend sharply between the two, a crease along the
neck's sides behind the nut."""

MAX_HEADSTOCK_SECTION_GAP = 3.0
"""Most distance between two loft sections along the headstock, in mm.

The headstock is one smooth loft through its sections, so where they are
far apart and the drawn edges turn sharply between them (a hooked tip)
its spline swings out into a curl past the outline.
"""

MAX_HEADSTOCK_WIDTH_STEP = 1.5
"""Most the headstock's width may change between two loft sections, in
mm, where its drawn edges turn across it (a Stratocaster's round end): two
sections there 2.5 mm apart, 6 and 32 mm wide, lofted a flat face and a
lip instead of the curve. Sections are added down to ``MIN_SECTION_GAP``
apart."""


def neck_loft_rows(
    neck_surface: NeckBackSurface,
    headstock: HeadstockSolid | None,
    joint_fillet_radius: float,
    volute: Volute | None = None,
) -> tuple[tuple[Point3D, ...], ...]:
    """Return the rows the neck is lofted through, nut to heel.

    With a ``headstock`` joined to the neck, its own rows and the blend
    from them come first, spliced into the neck's own stations, so the
    two are one loft; a ``volute`` lies under them all.

    Args:
        neck_surface: The neck's back.
        headstock: The headstock lofted with the neck, or ``None``.
        joint_fillet_radius: The headstock's edge rounding.
        volute: The volute behind the nut, or ``None``.

    Returns:
        The loft's rows, ordered along the neck.
    """
    neck_rows = neck_surface.mesh.rows
    if headstock is not None:
        # Splice the headstock-root transition directly into the neck's
        # own loft, in place of its stations for x <= 0, rather than
        # building it as a separate shape boolean-fused in afterwards.
        # A separate transition shape — however well its boundaries are
        # matched — is still a second, differently-built surface meeting
        # neck_shape at a real seam; graft the transition rows into the
        # same ordered station list as the rest of the neck and there is
        # only one loft, so nothing reads as an inserted third piece
        # between the neck and the headstock.
        transition_sections = headstock_transition_sections(
            headstock,
            neck_surface,
            joint_fillet_radius,
        )
        # The transition's own last row is built 2 mm past
        # nut_transition_length (see headstock_transition_sections's
        # blend_end — the small margin keeps this loft's internal seam
        # clear of the truss-rod channel, which starts its cut exactly
        # at nut_transition_length), not at the nut — it now carries
        # the neck's usual rise from the nut to full thickness too, so
        # the splice picks the neck's own stations back up only past
        # that point, not past x = 0.
        # (At least NECK_SPLICE_GAP past the transition's last row: a
        # station of the neck's own a hair past it bent the loft
        # sharply between the two.)
        _, blend_end = headstock_blend_span(headstock, neck_surface)
        first_unblended_index = next(
            index
            for index, position in enumerate(neck_surface.station_positions)
            if position > blend_end + NECK_SPLICE_GAP
        )
        neck_rows = transition_sections + neck_surface.mesh.rows[first_unblended_index:]
    if volute is not None:
        neck_rows = tuple(row_with_volute(row, volute) for row in neck_rows)
    return tuple(points_apart(row) for row in neck_rows)


def headstock_blend_span(
    headstock: HeadstockSolid, neck_surface: NeckBackSurface
) -> tuple[float, float]:
    """Return where the headstock's rows blend into the neck's.

    ``HEADSTOCK_BLEND_LENGTH`` behind the nut (less on a short
    headstock) to 2 mm past the neck's nut transition (see
    ``headstock_transition_sections``); a drawn root's from behind
    its furthest point to 2 mm past its neck line's, if further.

    Returns:
        ``(start, end)`` along the neck.
    """
    nearest_tip = -headstock.plan.length + 10.0
    start = max(-HEADSTOCK_BLEND_LENGTH, nearest_tip)
    end = neck_surface.nut_transition_length + 2.0
    root = neck_surface.root_drawn
    if root is not None:
        first, last = root.span
        start = max(min(start, first - 1.0), nearest_tip)
        end = max(end, last + 2.0)
    return start, end


def headstock_transition_sections(
    headstock: HeadstockSolid,
    neck_surface: NeckBackSurface,
    lateral_edge_fillet_radius: float,
) -> tuple[tuple[Point3D, ...], ...]:
    """Return the headstock-root loft: a genuinely rounded transition.

    Two things were tried and rejected here. A tight, "raced" depth
    blend inside one loft (approximating a real reference Stratocaster
    neck's near-instant thickness step) left a visible sharp facet on
    our own angled headstock, even though the same shape reads as a
    clean corner on the reference's flat, unangled peghead. Replacing
    that with a genuine boolean corner (constant depth on this piece,
    fused against the headstock's own naturally tilted ramp) is
    exactly how the reference is built, but it is still, geometrically,
    a real corner — and a real corner is a right angle by another
    name, which is the opposite of what a rounded joint needs.

    This version blends both depth (Z) and width (Y) smoothly across
    the full bridge, from ``headstock_root_start_position`` to the nut
    (x = 0.0), with a single plain smootherstep (zero slope *and* zero
    curvature at both ends, so it matches the flat ramp's constant
    slope tangentially at the root and arrives at the nut just as
    gently). Earlier attempts at a
    smooth full-bridge depth blend broke the boolean fuse when the
    bridge was only a few mm long — the curvature per millimetre was
    too high. Now that the bridge has room (headstock_root_side_extension
    is 15 mm, sized for the width taper, not squeezed to fit an
    aggressive depth blend), the same smooth blend has enough length to
    stay low-curvature and should fuse cleanly.

    The loft also carries the entire headstock blank itself — an
    unblended run of stations (pure headstock rows, fraction pinned at
    0) from the headstock's own far tip through to ``root_start`` —
    rather than fusing a separately built headstock solid on
    afterwards. Two independently constructed lofts sharing the exact
    same row formula still turned out not to be robustly fusible:
    their surfaces agreed at the shared stations but each loft fits
    its own spline through its own surrounding stations, so the
    curved, rounded lateral edge in particular could disagree by a
    hair between the two fits — enough that FreeCAD's boolean fuse
    treated it as either a degenerate near-zero-volume overlap (extra
    sliver solids) or, more often, an outright null result. Carrying
    the whole headstock as more stations in this same loft removes
    the seam (and the fuse) entirely: there is only ever one spline
    being fit, so there is nothing left to disagree with itself.
    """
    root_start = neck_surface.headstock_root_start_position
    # The rise from the headstock to the nut, and the neck's own
    # separate rise from the nut to full thickness, are each built as
    # a smootherstep-style ease — zero slope at both of *their* own
    # endpoints. Joining them right at the nut therefore meant two
    # curves that both went quiet at exactly the same point: no
    # literal flat plateau, but the eye reads the shared zero-slope
    # point as one anyway ("rise, pause, rise" rather than one hill).
    # A brief genuinely-flat run was tried right at the nut, sized for
    # physical nut clearance — but that reads exactly the same way,
    # for the same reason: a flat run bounded by two curves *is* two
    # facets meeting a flat plane, however the flat run got there. So
    # this stays one single Hermite curve, x = 0 an ordinary point
    # partway along it with whatever nonzero slope the curve is moving
    # at there — nut clearance has to be solved some other way (the
    # nut's own seat, not this surface's shape).
    #
    # It does not start at root_start: it starts a fixed
    # HEADSTOCK_BLEND_LENGTH back from the nut itself, so the rounded
    # portion is a fixed, known span measured from x = 0 (a drawn
    # root's runs from behind its flat line to past its neck line:
    # headstock_blend_span).
    blend_start, blend_end = headstock_blend_span(headstock, neck_surface)
    # A couple of millimetres past nut_transition_length, not exactly
    # at it: the surface is flat there either way (see below), but
    # the truss-rod channel happens to start its cut at exactly
    # x = nut_transition_length too, and that cut turned out to land
    # squarely on this loft's own internal seam between its Hermite
    # stations and the neck's plain ones — enough of a coincidence for
    # FreeCAD's boolean cut to return an invalid result. Moving the
    # seam a little further out costs nothing (the target value and
    # tangent are unchanged, since the neck's own taper is already
    # flat by nut_transition_length) and keeps the cut's boundary
    # clear of it.
    end_row = neck_surface._build_profile_row(blend_end)
    sections: list[tuple[Point3D, ...]] = []
    if root_start < 0.0:
        tip_rows = _spaced_sections(
            _headstock_tip_sections(
                headstock,
                neck_surface,
                lateral_edge_fillet_radius,
                blend_start,
            )
        )
        epsilon = 0.05
        headstock_before = _angled_headstock_root_section(
            headstock,
            neck_surface,
            blend_start - epsilon,
            lateral_edge_fillet_radius,
        )
        headstock_after = _angled_headstock_root_section(
            headstock,
            neck_surface,
            blend_start + epsilon,
            lateral_edge_fillet_radius,
        )
        start_row = _angled_headstock_root_section(
            headstock,
            neck_surface,
            blend_start,
            lateral_edge_fillet_radius,
        )
        # Plain per-mm slope (not pre-scaled by any span):
        # _hermite_stations applies the start_x/end_x span itself.
        start_tangent = tuple(
            Point3D(
                0.0,
                (after.y - before.y) / (2.0 * epsilon),
                (after.z - before.z) / (2.0 * epsilon),
            )
            for before, after in zip(headstock_before, headstock_after, strict=True)
        )
        # The neck's own taper is flat on both sides of
        # nut_transition_length: zero slope there too, so the target
        # tangent at this end is genuinely zero — a real boundary
        # condition, not an approximation.
        end_tangent = tuple(Point3D(0.0, 0.0, 0.0) for _ in end_row)
        # step starts at 1, not 0: step 0 would recompute start_row,
        # already placed last by _headstock_tip_sections, as a
        # redundant, coincident duplicate station.
        hermite_rows = _hermite_stations(
            start_row,
            start_tangent,
            end_row,
            end_tangent,
            blend_start,
            blend_end,
            # (A drawn root's lines can reach further than 40 mm.)
            segments=max(40, math.ceil((blend_end - blend_start) / DRAWN_ROW_GAP)),
            first_step=1,
        )
        # The lateral edge follows this same Hermite curve, at the
        # same pace, as the centreline — so it only reaches flat (its
        # own zero-slope target) at blend_end, not at the nut where
        # the fretboard's own flat underside actually starts. Between
        # x = 0 and blend_end the top edge is still partway through
        # the headstock's own tilt, which is exactly where the
        # fretboard needs a flat surface to glue against. The
        # centreline (bottom_z) is left exactly as this curve already
        # gives it — only the edge, and the rounded run-in between it
        # and the centre (unavoidably, since that run-in is a blend
        # between the two), is recomputed so the top edge is flat
        # from x = 0 on, easing smoothly back to the headstock's real
        # tilt a little further into the headstock instead.
        #
        # With a nut shelf the top edge stays flat over the whole
        # shelf, and the headstock's top is lofted
        # HEADSTOCK_FACE_ALLOWANCE proud of its real face; the
        # exporter cuts the real face off afterwards (see
        # _render_headstock_face_cut). The flat shelf is therefore
        # part of the loft itself: a flat nut-seat block fused on top
        # instead has to meet the loft's own top exactly at z = 0,
        # tangent to it just behind the nut, and FreeCAD's boolean
        # fuse silently loses the block there.
        # The top stays flat over the nut's seat (to its furthest-back
        # point for a leaning nut) and on through the transition behind
        # it, which the face cut then carves: the cutter must lie below
        # the loft all along it.
        flat_end = -(
            headstock.nut_seat_length
            + headstock.nut_reach
            + headstock.face_transition_length
        )
        sections.extend(
            _offset_edge_pivot(
                headstock,
                neck_surface,
                (*tip_rows, *hermite_rows),
                flat_end=flat_end,
                tilt_resume=flat_end - HEADSTOCK_FACE_EASE_LENGTH,
                # A flat (0 degree) headstock's face is the glue face
                # itself: lofted to it exactly, with nothing to cut.
                face_allowance=(0.0 if headstock.is_flat else HEADSTOCK_FACE_ALLOWANCE),
            )
        )
        root = neck_surface.root_drawn
        if root is not None:
            # A drawn root: between the blend's rows' edges, the back
            # turns from the headstock's back into the neck's own
            # profile by the drawn lines.
            sections = [
                _drawn_root_row(
                    row, headstock, neck_surface, root, lateral_edge_fillet_radius
                )
                if row[0].x > blend_start
                else row
                for row in sections
            ]
    elif not sections:
        sections.append(end_row)
    return tuple(sections)


def _drawn_root_row(
    row: tuple[Point3D, ...],
    headstock: HeadstockSolid,
    neck_surface: NeckBackSurface,
    root: BackTransition,
    lateral_edge_fillet_radius: float,
) -> tuple[Point3D, ...]:
    """Return one loft row of the headstock's drawn root.

    Its two top edges stay as lofted; between them each point lies its
    share (``root.share``) of the way from the neck's own profile there
    (``plain_profile_row``) to the headstock's back (its section there,
    its back plane level or falling away, rounded up its sides),
    across and down, each spread over the row's own width, none above
    the top edges; kept in order across it (a point beside one a
    little more turned could fall a hair past it, folding the row).
    """
    position = row[0].x
    plain = neck_surface.plain_profile_row(position)
    block = _angled_headstock_root_section(
        headstock, neck_surface, position, lateral_edge_fillet_radius
    )
    last = len(row) - 1
    left, right = row[0].y, row[last].y
    centre, half = (left + right) / 2.0, (right - left) / 2.0
    top = min(row[0].z, row[last].z)

    def across(section: tuple[Point3D, ...], index: int) -> float:
        """Where a section's point is across it, -1 to 1."""
        first, final = section[0].y, section[-1].y
        return (2.0 * section[index].y - first - final) / (final - first)

    points = [row[0]]
    for index in range(1, last):
        neck_across = across(plain, index)
        share = root.share(position, centre + neck_across * half)
        point_across = neck_across + (across(block, index) - neck_across) * share
        z = plain[index].z + (block[index].z - plain[index].z) * share
        points.append(Point3D(position, centre + point_across * half, min(z, top)))
    points.append(row[last])
    # In order from each edge in to the middle: none past the one
    # before it.
    middle = last // 2
    for index in range(1, middle + 1):
        if points[index].y < points[index - 1].y:
            points[index] = Point3D(position, points[index - 1].y, points[index].z)
    for index in range(last - 1, middle, -1):
        if points[index].y > points[index + 1].y:
            points[index] = Point3D(position, points[index + 1].y, points[index].z)
    return tuple(points)


def _offset_edge_pivot(
    headstock: HeadstockSolid,
    neck_surface: NeckBackSurface,
    rows: tuple[tuple[Point3D, ...], ...],
    flat_end: float,
    tilt_resume: float,
    face_allowance: float = 0.0,
) -> tuple[tuple[Point3D, ...], ...]:
    """Replace each row's two true edge points with a delayed pivot.

    Every other point in the row — the flat centre run and the
    rounded run-in leading up to the edge — is left exactly as the
    Hermite curve already gives it; only index 0 and the last index
    (the two true corner points, at the top face's own Y and Z) are
    recomputed, using the headstock's own tilt formula
    (``position * tan(angle)``) scaled by a smootherstep weight that
    is 0 at ``flat_end`` (x > flat_end reads as flat, matching the
    neck's own flat_z = 0 at its edges) and 1 at ``tilt_resume`` (x <=
    tilt_resume matches the unmodified formula exactly, value *and*
    slope, since smootherstep's own derivative is 0 at that end too —
    so this only ever touches the span between the two, converging
    back to the real geometry on both sides rather than leaving a
    permanent offset in headstock thickness far from the nut).

    Leaving the rounded run-in untouched means it still blends toward
    the *original* corner position, so there is now a small, real
    gap between its last point and the newly placed corner right at
    the very tip of each side — accepted deliberately here, since it
    keeps every other point of the back surface, including that
    run-in, byte-identical to the already-approved curve.

    ``face_allowance`` raises the edge points by up to that much, with
    the same weight, so that from ``tilt_resume`` on the top sits that
    far above the headstock's real face, to be cut back to it.

    Args:
        headstock: Headstock whose tilt and plan the edges follow.
        neck_surface: Neck surface supplying the row sample count.
        rows: Loft rows, ordered by X.
        flat_end: X up to which (toward the neck) the edges stay flat.
        tilt_resume: X past which the edges follow the headstock tilt.
        face_allowance: Height the edges end up above the real face.

    Returns:
        The rows with their two edge points replaced.
    """
    count = neck_surface.profile_sample_count
    span = flat_end - tilt_resume
    rebuilt: list[tuple[Point3D, ...]] = []
    for row in rows:
        position = row[0].x
        raw_top_z = headstock.face_z(position)
        t = max(0.0, min(1.0, (flat_end - position) / span))
        weight = NeckBackSurface._smootherstep(t)
        top_z = (raw_top_z + face_allowance) * weight
        # The top edge keeps to the headstock's own plan outline all
        # the way to the nut, over the flat seat too: held to the nut's
        # width there instead, the top beside the nut's width fell
        # away down the rounded run-in, leaving sunken wedges either
        # side of the seat and its transition (as long as a locking
        # nut's 16 mm seat made them, they were plain to see).
        # A pointed tip's last run is lofted wide (its envelope), to be
        # cut back to the point.
        top_distance = max(0.0, -position)
        edge_y = (
            headstock.plan.envelope_y
            if headstock.plan.pointed
            else headstock.plan.edge_y
        )
        low, high = edge_y(top_distance, -1.0), edge_y(top_distance, 1.0)
        if position > 0.0:
            # Past the nut the edge is the neck's own, widening on from
            # the nut's width as the fretboard does: held at the nut's,
            # it fell 0.2 mm short of the neck's first station past the
            # transition, and the loft creased there.
            half = neck_surface._width_at(position) / 2.0
            low, high = -half, half
        new_row = list(row)
        new_row[0] = Point3D(position, low, top_z)
        new_row[count - 1] = Point3D(position, high, top_z)
        rebuilt.append(tuple(new_row))
    return tuple(rebuilt)


def _hermite_stations(
    start_row: tuple[Point3D, ...],
    start_tangent: tuple[Point3D, ...],
    end_row: tuple[Point3D, ...],
    end_tangent: tuple[Point3D, ...],
    start_x: float,
    end_x: float,
    segments: int,
    first_step: int = 0,
) -> tuple[tuple[Point3D, ...], ...]:
    """Return cubic Hermite-interpolated rows from start_x to end_x.

    Tangents are in absolute mm-per-mm slope, already scaled by the
    ``end_x - start_x`` span internally (standard Hermite parameter
    convention) so callers can pass real derivatives directly.
    """
    span = end_x - start_x
    sections = []
    for step in range(first_step, segments + 1):
        t = step / segments
        position = start_x + span * t
        t2 = t * t
        t3 = t2 * t
        h00 = 2.0 * t3 - 3.0 * t2 + 1.0
        h10 = t3 - 2.0 * t2 + t
        h01 = -2.0 * t3 + 3.0 * t2
        h11 = t3 - t2
        sections.append(
            tuple(
                Point3D(
                    position,
                    h00 * p0.y + h10 * m0.y * span + h01 * p1.y + h11 * m1.y * span,
                    h00 * p0.z + h10 * m0.z * span + h01 * p1.z + h11 * m1.z * span,
                )
                for p0, m0, p1, m1 in zip(
                    start_row,
                    start_tangent,
                    end_row,
                    end_tangent,
                    strict=True,
                )
            )
        )
    return tuple(sections)


def _angled_headstock_root_section(
    headstock: HeadstockSolid,
    neck_surface: NeckBackSurface,
    position: float,
    lateral_edge_fillet_radius: float = 0.0,
) -> tuple[Point3D, ...]:
    """Return one flat cross-section on the angled headstock blank.

    The headstock is a *sheared* extrusion (its extrusion vector has a
    nonzero X component, ``thickness * sin(angle)``, since it is a
    perpendicular offset from a tilted top face, not a purely vertical
    one). That shear means the bottom face's boundary at a given X does
    not sit above the same plan distance as the top face's boundary at
    that same X — it sits above a plan distance further from the nut,
    by exactly that X shear, and is correspondingly a little wider.
    The row uses that wider bottom-face width as its one reference
    width for the full cross-section (edges included); the true,
    narrower top-face width is not tracked separately. The shear is a
    couple of millimetres against a half-width of several centimetres,
    so the resulting few percent narrowing of the very top edge is
    well inside where this formula already blends it toward the flat
    plateau, and staying with one width keeps this row consistent with
    every other row built by this same function.

    ``lateral_edge_fillet_radius`` softens the lateral edge (where the
    flat top meets the flat bottom). Unlike the neck's own back — a
    genuinely rounded D-profile everywhere, which is exactly why
    ``_heel_surface_point`` (back_surface.py) can soften it into the
    heel block with one superellipse spanning the full width — the
    headstock's top and back are real flat planes on an actual guitar,
    with rounding confined to a small radius right at the edge. So the
    row keeps a genuinely flat run (curvature exactly zero, not just
    small) across the middle of its width, matching that physical
    shape, and blends only the outer part of each side — sized to the
    given radius — from that flat run up to the flat top edge.
    Blending Y and Z as functions of the *same* fraction of the way
    through that outer part (rather than the interior points growing
    toward a separately-widening flat value) keeps the row monotonic
    by construction: nothing here can overshoot the flat run's width
    and fold back on itself before reaching the top edge, even though
    the bottom face is usually wider than the top one (the shear
    above pushes its source distance further from the nut). An
    earlier version did grow from that wider value and could fold
    back there, producing a self-intersecting row that broke the loft
    outright.
    """
    radians = math.radians(headstock.angle.angle_degrees)
    shear = headstock.thickness * math.sin(radians)
    # The plan may be asymmetric (an in-line headstock), and an edge
    # may even sit past the centerline, so the row runs between the
    # two signed edge positions rather than +-half-widths.
    top_edges = {
        y_sign: headstock.plan.envelope_y(max(0.0, -position), y_sign)
        for y_sign in (-1.0, 1.0)
    }
    bottom_edges = {
        y_sign: headstock.plan.envelope_y(max(0.0, -position + shear), y_sign)
        for y_sign in (-1.0, 1.0)
    }
    bottom_centre = (bottom_edges[1.0] + bottom_edges[-1.0]) / 2.0
    bottom_half_width = (bottom_edges[1.0] - bottom_edges[-1.0]) / 2.0
    top_z = headstock.face_z(position)
    bottom_z = top_z - headstock.thickness / math.cos(radians)
    count = neck_surface.profile_sample_count
    # The rounded outer part occupies this fraction of each side's
    # half-width, measured in from the true edge.
    rounding_fraction = (
        min(0.4, 1.5 * lateral_edge_fillet_radius / bottom_half_width)
        if lateral_edge_fillet_radius > 0.0 and bottom_half_width > 0.0
        else 0.0
    )
    flat_fraction = 1.0 - rounding_fraction
    points: list[Point3D] = []
    for index in range(count):
        if index == 0:
            points.append(Point3D(position, top_edges[-1.0], top_z))
            continue
        if index == count - 1:
            points.append(Point3D(position, top_edges[1.0], top_z))
            continue
        if rounding_fraction > 0.0:
            # The true edge points are the rounding's own last samples
            # (lateral_u = +-1), so the outermost interior point sits a
            # full sample step in from them. Squeezing every interior
            # point into -1..1 instead put it a few hundredths of a
            # millimetre from the edge, and the loft's sliver face
            # between the two self-intersected at the headstock tip.
            lateral_u = 2.0 * index / (count - 1) - 1.0
        else:
            # Without rounding the interior points span the full flat
            # back, so its two bottom corners are sampled exactly.
            lateral_u = 2.0 * (index - 1) / (count - 3) - 1.0
        abs_u = abs(lateral_u)
        side = 1.0 if lateral_u >= 0.0 else -1.0
        if rounding_fraction > 0.0 and abs_u > flat_fraction:
            edge_progress = (abs_u - flat_fraction) / rounding_fraction
            blend = NeckBackSurface._smootherstep(edge_progress)
            y = bottom_edges[side] + (top_edges[side] - bottom_edges[side]) * blend
            z = bottom_z + (top_z - bottom_z) * blend
        else:
            y = bottom_centre + bottom_half_width * lateral_u / flat_fraction
            z = bottom_z
        points.append(Point3D(position, y, z))
    return tuple(points)


def _headstock_tip_sections(
    headstock: HeadstockSolid,
    neck_surface: NeckBackSurface,
    lateral_edge_fillet_radius: float,
    end_position: float,
) -> tuple[tuple[Point3D, ...], ...]:
    """Return a loft covering the headstock, tip to ``end_position``.

    Built entirely from ``_angled_headstock_root_section`` — the same
    row formula, with the same lateral rounding, used for the
    headstock-root transition's own blended run (see
    ``headstock_transition_sections``) — rather than trimming a flat
    extrusion that has its lateral edges rounded by a separate, real
    circular fillet. That combination worked as two independently
    rounded surfaces that only approximately agreed: close enough to
    pass a volume/bbox sanity check, not close enough to avoid a
    visible bump where the real fillet's selected-edge range started.
    Building the whole tip from this one formula instead means there
    is no second rounding to disagree with — identical construction
    from the headstock's own tip all the way to the join.
    """
    # A shaped tip is lofted 1 mm past its furthest point and cut back
    # to its outline afterwards (see _render_headstock_tip_cut).
    plan = headstock.plan
    tip_x = -(plan.reach + 1.0) if plan.tip_points else -plan.length
    segments = 32
    positions = [tip_x]
    for step in range(1, segments + 1):
        u = step / segments
        # Bias sampling density toward the end: that is where this
        # loft has to agree with the following blended run's own
        # unblended starting value closely enough for one continuous
        # loft to actually track it, rather than chording across it.
        fraction = 1.0 - (1.0 - u) ** 2
        position = tip_x + (end_position - tip_x) * fraction
        # The tip end is sparser, but never more than
        # MAX_HEADSTOCK_SECTION_GAP: 11 mm apart there, a hooked drawn
        # tip's sharp turn swung the loft out into a curl.
        previous = positions[-1]
        fill = math.ceil((position - previous) / MAX_HEADSTOCK_SECTION_GAP)
        positions += [
            previous + (position - previous) * k / fill for k in range(1, fill + 1)
        ]
    # Closer where the edges turn across the headstock (a round end):
    # each span halved while its width changes more than
    # MAX_HEADSTOCK_WIDTH_STEP.

    def width(position: float) -> float:
        distance = min(max(-position, 0.0), plan.length)
        return plan.edge_y(distance, 1.0) - plan.edge_y(distance, -1.0)

    def refined(start: float, end: float) -> list[float]:
        if (
            abs(width(end) - width(start)) <= MAX_HEADSTOCK_WIDTH_STEP
            or end - start <= 2.0 * MIN_SECTION_GAP
        ):
            return [end]
        middle = (start + end) / 2.0
        return [*refined(start, middle), *refined(middle, end)]

    positions = [
        positions[0],
        *(
            position
            for start, end in zip(positions, positions[1:], strict=False)
            for position in refined(start, end)
        ),
    ]
    return tuple(
        _angled_headstock_root_section(
            headstock,
            neck_surface,
            position,
            lateral_edge_fillet_radius,
        )
        for position in positions
    )


def _spaced_sections(
    sections: tuple[tuple[Point3D, ...], ...],
) -> tuple[tuple[Point3D, ...], ...]:
    """Return ``sections`` less any within ``MIN_SECTION_GAP`` of the next.

    The tip's stations crowd together as they reach the blend; on a
    short (headless) head they come within hundredths of a millimetre,
    and FreeCAD's loft fails on sections that nearly coincide. The last
    section, where the blend starts, is always kept.
    """
    if not sections:
        return sections
    kept = [sections[-1]]
    for section in reversed(sections[:-1]):
        if kept[-1][0].x - section[0].x >= MIN_SECTION_GAP:
            kept.append(section)
    return tuple(reversed(kept))


def row_with_volute(row: tuple[Point3D, ...], volute: Volute) -> tuple[Point3D, ...]:
    """Return one loft row with the volute's wood under its back.

    Only the back's points move down, each its share of the volute's
    wood (``side_share``: how deep it is below the row's top edges
    against the deepest), so the volute's sides come down evenly to
    the edges; the two top edges (the row's first and last points)
    stay, so the face is never touched.
    """
    last = len(row) - 1
    top = max(row[0].z, row[last].z)
    middle = top - min(point.z for point in row)
    return tuple(
        point
        if index in (0, last)
        else Point3D(
            point.x,
            point.y,
            point.z
            - volute.extra(point.x, point.y) * side_share(top - point.z, middle),
        )
        for index, point in enumerate(row)
    )


def points_apart(row: tuple[Point3D, ...]) -> tuple[Point3D, ...]:
    """Return a closed loft section with no point on top of the one
    before it: such a point moved ``LOFT_POINT_GAP`` on toward the next
    point apart from it, so every section keeps its edges."""

    def gap(a: Point3D, b: Point3D) -> float:
        return math.dist((a.x, a.y, a.z), (b.x, b.y, b.z))

    points = list(row)
    count = len(points)
    for index in range(count):
        point = points[index]
        if gap(points[index - 1], point) >= LOFT_POINT_GAP:
            continue
        ahead = [
            points[(index + step) % count]
            for step in range(1, count)
            if gap(points[(index + step) % count], point) >= LOFT_POINT_GAP
        ]
        if not ahead:
            continue
        share = LOFT_POINT_GAP / gap(ahead[0], point)
        points[index] = Point3D(
            point.x + (ahead[0].x - point.x) * share,
            point.y + (ahead[0].y - point.y) * share,
            point.z + (ahead[0].z - point.z) * share,
        )
    return tuple(points)
