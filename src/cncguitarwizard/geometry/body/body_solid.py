"""Complete parametric solid-body assembly."""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

from ..exceptions import BodyGeometryError
from ..primitives import Point2D, nudge_inward, point_in_polygon
from .bridges import SideHole
from .carve import CarvedTop
from .edges import Contour, EdgeProfile, HeelRelief
from .engraving import Engraving
from .hardware import (
    BridgeMounting,
    Cavity,
    DrilledHole,
    JackHole,
    RearCavity,
    ScoopedGrooves,
)
from .outline import BodyOutline, TracedOutline
from .steps import SteppedTop
from .tray import EpoxyTray
from .wiring import WireHole

Outline = BodyOutline | TracedOutline

EDGE_RIM_TOLERANCE = 1.0
"""How far a roundover may lower a cavity's rim, in mm (a pickup ring or
cover hides it)."""


SIDE_HOLE_SAMPLE = 2.0
"""How often, in mm, a sideways hole is checked along its length."""

OPENING_SAMPLE = 1.0
"""How often, in mm, scooped grooves are checked against a recess they
open out of."""


def rim_drop(radius: float, inset: float) -> float:
    """Return how far below the face a roundover of ``radius`` is at ``inset``.

    ``inset`` is measured in from the edge; past the radius the face is
    untouched.
    """
    if radius <= 0.0 or inset >= radius:
        return 0.0
    return radius - math.sqrt(radius**2 - (radius - inset) ** 2)


def max_radius_for(inset: float) -> float:
    """Return the largest roundover that lowers a rim at ``inset`` by the tolerance.

    Solving ``rim_drop(r, inset) = t`` for ``r`` gives
    ``r = t + inset + sqrt(2 t inset)``.
    """
    t = EDGE_RIM_TOLERANCE
    return t + inset + math.sqrt(2.0 * t * max(inset, 0.0))


CARVE_WALL = 3.0
"""Least wood a carved top leaves over a cavity routed from the back, in mm."""

NECK_PLATE_EDGE_WALL = 1.0
"""Least flat back, in mm, between a neck plate and the back edge's
roundover or binding (or the edge itself, when square)."""

COVER_EDGE_WALL = 2.0
"""Flat back, in mm, the back edge's roundover eases to leave before a rear
cavity's cover too near the edge for it."""


@dataclass(frozen=True, slots=True)
class BodySolid:
    """A flat slab body with every routed cavity it needs to play.

    Combines the outline with the neck pocket, both pickup routes, the
    bridge mounting, the rear control and switch cavities, and the jack
    bore, and cross-checks that every cavity both fits within the
    body's thickness and falls inside the outline's own bounding box.
    The faces are flat unless ``contours`` bevel them, and the edges
    square unless ``top_edge`` / ``back_edge`` round them over or cut a
    binding channel.

    Args:
        outline: The body's plan-view silhouette.
        thickness: Overall slab thickness in millimetres.
        neck_pocket: Recess that receives the neck heel, or ``None`` on a
            neck-through body (the neck blank runs on through it).
        bridge_pickup: Route for the bridge-position pickup, or ``None``.
        neck_pickup: Route for the neck-position pickup, or ``None``.
        bridge_mounting: Kahler-style bridge cavity and pivot holes.
        control_cavity: Optional rear-routed cavity for the
            potentiometers, with its cover recess.
        jack_hole: Bore for the edge-mounted output jack, or ``None``
            with the jack on a control plate.
        switch_cavity: Optional rear-routed cavity for the pickup
            selector, with its cover recess.
        battery_cavity: Optional rear-routed pocket for a 9 V battery,
            with its cover recess.
        extra_cavities: Any further top-routed pockets not covered by
            the named fields above — for example, a traced
            baseplate-clearance cutout that sits alongside the bridge
            mounting.
        holes: Vertical holes drilled from the top face — pot and
            switch shaft holes, pickup-screw clearance recesses.
        control_top_cavities: Electronics routed from the top — a
            control plate's recess and the deeper cavity inside it; cut
            in their own program with the top-face screw spots.
        control_back_marks: Cover-screw spots drilled from the back.
        control_top_marks: Cover-screw spots drilled from the top.
        rear_holes: Vertical holes drilled from the back face, their
            depth measured from the back — the neck-bolt ferrule
            counterbores and the bolt holes through to the neck pocket.
        through_cavities: Routes cut from the top that open into a rear
            cavity (a tremolo's sustain-block route into its spring
            cavity) or clean through the body; exempt from the floor and
            break-through checks by design, but each must actually reach
            the back face or a rear cavity it overlaps.
        extra_rear_cavities: Further rear-routed cavities with cover
            recesses beyond the named electronics cavities — a tremolo
            spring cavity, for example.
        top_edge: Roundover or binding channel on the top edge.
        back_edge: Roundover or binding channel on the back edge.
        contours: Planar bevels — an arm contour on the top, a belly cut
            on the back.
        truss_rod_access: A notch out of the neck pocket's tail wall so a
            heel-adjusted truss rod's spoke wheel can be turned; it starts
            inside the pocket, so its overlap with it is allowed.
        pocket_opening: The neck pocket run on into the neck pickup's route,
            the pickup's frame stopping the neck; it starts inside the one
            and ends inside the other, so it may overlap both.
        carved_top: The top arched from a flat plateau down to a flat rim
            (``CarvedTop``), or ``None`` for a flat top. Every rear cavity
            must leave ``CARVE_WALL`` of wood under it.
        stepped_top: The top lowered in bands along the edge
            (``SteppedTop``), or ``None``; not with a carved top. Every rear
            cavity must leave ``CARVE_WALL`` under it too.
        engraving: Decorative lines engraved into the top, or ``None``;
            it must leave half the slab.
        wire_channels: Wire channels routed from the top between the
            routes they join (under a pickguard); they open into those
            routes by design.
        wire_holes: Wire holes drilled by hand from one cavity into
            another (``wiring.WireHole``); modelled, not machined.
        side_holes: Holes drilled by hand at an angle
            (``bridges.SideHole``: a tremolo claw's screws sideways into
            its cavity's wall, a tilted neck plate's bolts square to their
            bevel); modelled, not machined. Each must stay in the body and
            keep out of every other cavity but the one it opens into.
        wire_notes: The wiring left to the builder (a way no straight
            hole fits), for the programs' notes.
        bridge_notes: The bridge's fitting notes (its routing sheet, what
            to check or do by hand), for the programs' notes.
        joint_notes: The neck joint's notes (how to drill a tilted neck
            plate's bolts by hand), for the programs' notes.
        epoxy_tray: A shallow tray routed over the top for an epoxy pour
            (``EpoxyTray``), or ``None``. It needs the flat top: not with a
            carved or stepped top or a contour on the top; and it must leave
            ``CARVE_WALL`` of wood over every rear cavity under it.
        neck_plate: The outline of a bolt-on neck's plate on the back (a
            Fender style four-bolt plate), or empty with ferrules. Bought,
            not cut, it must sit wholly on the flat back: in from the back
            edge's roundover or binding by ``NECK_PLATE_EDGE_WALL``, off
            every back contour and clear of the rear cavities' covers.
        strap_guide: The outline of a flame strap guide's plate on the
            back, or empty: it must sit wholly on the flat back, as the
            neck plate must (in from the back edge's roundover or binding
            by ``NECK_PLATE_EDGE_WALL``, off every back contour, clear of
            the rear cavities' covers and of the neck plate).
        edge_outline: The outline the edge finishes (roundover, binding)
            follow, if not ``outline``: on one part of a neck-through body,
            the body's outline carried on past its glue lines into the
            part's waste, so its glue faces stay square.
        checked: ``False`` for one part of a neck-through body, cut from
            its own blank: the whole body was checked, and the part carries
            every feature that reaches it, past its glue lines too.
        cap_thickness: A separate top's thickness (a Les Paul's maple cap),
            glued onto the core under it; ``0`` for a body of one piece.
            Every feature is cut through both as through one; only the
            ``core_cavities`` are the core's own.
        bridge_footprint: What the bridge's own plate covers on the top
            past its routes (a Kahler's, a headless bridge's), or empty:
            the bought bridge, drawn, not cut.
        core_cavities: Routes into the core's top, cut before the cap is
            glued on and hidden under it (wire channels, chambers), each
            ``depth`` deep from the cap's underside; they must leave wood
            over the back.

    Raises:
        BodyGeometryError: If any cavity is deeper than the slab, falls
            outside the outline (the neck pocket may open onto the horn
            gap, but its tail-ward wall must lie in body wood), a rear
            cavity would break through into a top cavity above it, or
            a hole is deeper than the slab or centred outside the
            outline, the neck plate is not wholly on the flat back, or the
            epoxy tray is not on the flat top or leaves too little wood over
            a rear cavity.
    """

    outline: Outline
    thickness: float
    neck_pocket: Cavity | None
    bridge_pickup: Cavity | None
    neck_pickup: Cavity | None
    bridge_mounting: BridgeMounting
    jack_hole: JackHole | None
    control_cavity: RearCavity | None = None
    switch_cavity: RearCavity | None = None
    battery_cavity: RearCavity | None = None
    extra_cavities: tuple[Cavity, ...] = ()
    holes: tuple[DrilledHole, ...] = ()
    through_cavities: tuple[Cavity, ...] = ()
    extra_rear_cavities: tuple[RearCavity, ...] = ()
    rear_holes: tuple[DrilledHole, ...] = ()
    control_top_cavities: tuple[Cavity, ...] = ()
    control_back_marks: tuple[DrilledHole, ...] = ()
    control_top_marks: tuple[DrilledHole, ...] = ()
    top_edge: EdgeProfile = field(default_factory=EdgeProfile)
    back_edge: EdgeProfile = field(default_factory=EdgeProfile)
    contours: tuple[Contour, ...] = ()
    truss_rod_access: Cavity | None = None
    pocket_opening: Cavity | None = None
    engraving: Engraving | None = None
    carved_top: CarvedTop | None = None
    stepped_top: SteppedTop | None = None
    wire_channels: tuple[Cavity, ...] = ()
    wire_holes: tuple[WireHole, ...] = ()
    side_holes: tuple[SideHole, ...] = ()
    wire_notes: tuple[str, ...] = ()
    bridge_notes: tuple[str, ...] = ()
    joint_notes: tuple[str, ...] = ()
    epoxy_tray: EpoxyTray | None = None
    neck_plate: tuple[Point2D, ...] = ()
    strap_guide: tuple[Point2D, ...] = ()
    edge_outline: tuple[Point2D, ...] = ()
    checked: bool = True
    cap_thickness: float = 0.0
    core_cavities: tuple[Cavity, ...] = ()
    bridge_footprint: tuple[Point2D, ...] = ()

    def __post_init__(self) -> None:
        """Cross-check every cavity against the slab and outline bounds."""
        if not math.isfinite(self.thickness) or self.thickness <= 0.0:
            raise BodyGeometryError("Body thickness must be finite and positive.")
        if not (
            math.isfinite(self.cap_thickness)
            and 0.0 <= self.cap_thickness < self.thickness
        ):
            raise BodyGeometryError(
                "A separate top must be thinner than the body (0 for none)."
            )
        if self.core_cavities and self.cap_thickness == 0.0:
            raise BodyGeometryError(
                "Routes under the top need a separate top to hide them: set its "
                "thickness."
            )
        if not self.checked:
            return
        # An outline that crosses itself makes no body at all (FreeCAD's
        # face of it is no face): said where, rather than lost there.
        crossing = _first_crossing(self.outline.points)
        if crossing is not None:
            raise BodyGeometryError(
                "The body's outline crosses itself near X "
                f"{crossing.x:.0f} Y {crossing.y:.0f}: move the points drawn "
                "there apart."
            )
        if self.carved_top is not None and self.stepped_top is not None:
            raise BodyGeometryError(
                "A top is either carved or stepped: turn off body_carved_top or "
                "body_stepped_top."
            )
        if self.carved_top is not None:
            self._check_carve()
        if self.stepped_top is not None:
            self._check_steps()
        if self.engraving is not None and self.engraving.depth >= self.thickness / 2.0:
            raise BodyGeometryError(
                "The engraving must be shallower than half the body's thickness."
            )
        # The plate first: off the body, its bolts would be blamed for it.
        if self.neck_plate:
            self._check_neck_plate()
        if self.strap_guide:
            self._check_strap_guide()
        if self.epoxy_tray is not None:
            self._check_epoxy_tray(self.epoxy_tray)
        for hole in (
            *self.holes,
            *self.rear_holes,
            *self.control_back_marks,
            *self.control_top_marks,
        ):
            if hole.depth > self.thickness:
                raise BodyGeometryError(
                    f"{hole.name} must not be deeper than the body."
                )
            if not point_in_polygon(hole.center, self.outline.points):
                raise BodyGeometryError(f"{hole.name} falls outside the body outline.")

        for cavity in self._cavities():
            if cavity in self.through_cavities:
                continue
            if cavity.depth >= self.thickness:
                raise BodyGeometryError(
                    f"{cavity.name} depth must leave material beneath its floor."
                )
        for cavity in self.through_cavities:
            if cavity.depth < self.thickness and not self._reaches_rear_cavity(cavity):
                raise BodyGeometryError(
                    f"{cavity.name} is a through route and must reach the back "
                    "face or a rear cavity beneath it."
                )
        # Top cavities are separate features; two that overlap in plan
        # would merge into one unintended pocket (typically a bridge
        # feature that has been moved onto a body feature by a scale
        # or fret-count change). Two exceptions: a through route sits
        # inside its recess by design, and a *step* — a deeper cavity
        # whose outline lies entirely inside a shallower one — is how a
        # recess with two floor levels is described (a tremolo recess
        # cut over its whole footprint first, then deepened behind the
        # studs), so its walls stay continuous instead of two pockets
        # meeting at a wall; and scooped grooves may open out of a
        # shallower recess (a Lion's Claw's, out of its tremolo's).
        top_cavities = tuple(
            cavity
            for cavity in self.top_cavities
            if cavity not in self.through_cavities and cavity not in self.wire_channels
        )
        for index, first in enumerate(top_cavities):
            for second in top_cavities[index + 1 :]:
                if not (
                    first.min_x < second.max_x
                    and second.min_x < first.max_x
                    and first.min_y < second.max_y
                    and second.min_y < first.max_y
                ) or not outlines_overlap(first.outline, second.outline):
                    continue
                if {id(first), id(second)} in (
                    {id(self.neck_pocket), id(self.truss_rod_access)},
                    {id(self.neck_pocket), id(self.pocket_opening)},
                    {id(self.neck_pickup), id(self.pocket_opening)},
                ):
                    continue
                if self.is_step(second, first) or self.is_step(first, second):
                    continue
                if self.opens_out_of(first, second) or self.opens_out_of(second, first):
                    continue
                if self.encloses(first, second) or self.encloses(second, first):
                    raise BodyGeometryError(
                        f"{first.name} overlaps {second.name}: nested, but the "
                        "inner one is not deeper, so not a step."
                    )
                raise BodyGeometryError(f"{first.name} overlaps {second.name}.")
        # Each rear cavity closes with its own plate, so two cover
        # recesses must not overlap: the plates would sit on each other.
        rears = self.rear_cavities
        for index, rear in enumerate(rears):
            for other in rears[index + 1 :]:
                a, b = rear.cover_recess, other.cover_recess
                if (
                    a.min_x < b.max_x
                    and b.min_x < a.max_x
                    and a.min_y < b.max_y
                    and b.min_y < a.max_y
                    and outlines_overlap(a.outline, b.outline)
                ):
                    raise BodyGeometryError(f"{a.name} overlaps {b.name}.")
        # No hole is meant to open into the battery box: a top hole must
        # stop short of its floor (string-through holes would run into
        # it), and a hole from the back must stay off its cover.
        if self.battery_cavity is not None:
            box = self.battery_cavity
            for hole in (*self.holes, *self.rear_holes):
                from_back = hole in self.rear_holes
                for pocket in (box.cavity, box.cover_recess):
                    reaches = from_back or hole.depth + pocket.depth >= self.thickness
                    if reaches and _circle_meets_outline(
                        hole.center_x, hole.center_y, hole.diameter / 2.0, pocket
                    ):
                        raise BodyGeometryError(
                            f"{hole.name} would break into {pocket.name}."
                        )
        # A rear cavity and a top cavity that overlap in plan must
        # together leave wood between their floors, or the two rout
        # into one another.
        for rear in self.rear_cavities:
            for pocket in rear.pockets:
                for top in self.top_cavities:
                    if top in self.through_cavities:
                        continue
                    overlaps = (
                        pocket.min_x < top.max_x
                        and top.min_x < pocket.max_x
                        and pocket.min_y < top.max_y
                        and top.min_y < pocket.max_y
                        and outlines_overlap(pocket.outline, top.outline)
                    )
                    if overlaps and pocket.depth + top.depth >= self.thickness:
                        raise BodyGeometryError(
                            f"{pocket.name} would break through into {top.name}."
                        )
        self._check_side_holes()
        for wire in self.wire_holes:
            for end in (wire.start, wire.end):
                if not 0.0 < end.z < self.thickness or not point_in_polygon(
                    Point2D(end.x, end.y), self.outline.points
                ):
                    raise BodyGeometryError(f"{wire.name} must lie in the body.")
        if self.bridge_mounting.pivot_hole_depth >= self.thickness:
            raise BodyGeometryError(
                "Bridge pivot holes must leave material beneath their floor."
            )
        for cavity in self.core_cavities:
            if cavity.depth >= self.core_thickness:
                raise BodyGeometryError(
                    f"{cavity.name} must leave wood of the core over the back."
                )
            if not all(
                point_in_polygon(point, self.outline.points) for point in cavity.outline
            ):
                raise BodyGeometryError(f"{cavity.name} falls outside the body.")
        if (
            self.jack_hole is not None
            and self.jack_hole.depth >= self._outline_half_span()
        ):
            raise BodyGeometryError("Jack bore must not reach clean through the body.")

        # Testing every one of a cavity's own outline points (not just its
        # bounding-box corners) catches a concave or irregular traced
        # shape poking past the body outline between those corners.
        # Insetting each one very slightly toward the cavity's own
        # centre keeps a cavity that legitimately runs flush against the
        # outline from being rejected by floating-point noise where the
        # ray-casting test's horizontal ray passes through a coincident
        # outline vertex — a real containment failure is never this
        # close.
        #
        # The neck pocket is the one deliberate exception: on a bolt-on
        # body its nut-ward end opens onto the horn gap, so part of its
        # footprint lies outside the wood by design. It only has to
        # reach the body at all — its tail-ward wall must be in wood. Its
        # opening into the neck pickup's route starts beside it.
        inset = 0.1
        for cavity in self._cavities():
            test_points = self._inset_outline(cavity, inset)
            if cavity is self.neck_pocket or cavity is self.pocket_opening:
                tail_points = [
                    point
                    for point in test_points
                    if point.x >= cavity.max_x - inset * 2.0
                ]
                if not all(
                    point_in_polygon(point, self.outline.points)
                    for point in tail_points
                ):
                    raise BodyGeometryError(
                        f"{cavity.name} tail-ward wall falls outside the body outline."
                    )
                continue
            if not all(
                point_in_polygon(point, self.outline.points) for point in test_points
            ):
                raise BodyGeometryError(
                    f"{cavity.name} falls outside the body outline."
                )
        for pivot_hole in self.bridge_mounting.pivot_holes:
            if not point_in_polygon(pivot_hole, self.outline.points):
                raise BodyGeometryError(
                    "Bridge pivot hole falls outside the body outline."
                )
        self._validate_edges()

    def _check_carve(self) -> None:
        """Refuse a carve that would leave a rear cavity too thin a top."""
        carve = self.carved_top
        assert carve is not None
        if carve.height >= self.thickness / 2.0:
            raise BodyGeometryError(
                "The carved top's depth (body_carve_depth) must be under half the "
                "body's thickness."
            )
        self._check_walls(carve.drop_at, "carved top", "body_carve_depth")

    def _check_steps(self) -> None:
        """Refuse steps that would leave a rear cavity too thin a top."""
        steps = self.stepped_top
        assert steps is not None
        if steps.depth >= self.thickness / 4.0:
            raise BodyGeometryError(
                "The stepped top's steps (body_top_step_height times their "
                "number) must come to under a quarter of the body's thickness."
            )
        self._check_walls(steps.drop_at, "stepped top", "body_top_step_height")

    def _check_walls(
        self, drop_at: Callable[[float, float], float], what: str, setting: str
    ) -> None:
        """Refuse a lowered top leaving under ``CARVE_WALL`` over a rear cavity."""
        rears = [
            (rear.cavity.name, part)
            for rear in (
                self.control_cavity,
                self.switch_cavity,
                self.battery_cavity,
                *self.extra_rear_cavities,
            )
            if rear is not None
            for part in (rear.cavity, *rear.steps)
        ]
        for name, part in rears:
            for point in part.outline:
                wood = self.thickness - drop_at(point.x, point.y) - part.depth
                if wood < CARVE_WALL - 1e-6:
                    raise BodyGeometryError(
                        f"The {what} leaves {max(wood, 0.0):.1f} mm over the "
                        f"{name.lower()}; lower {setting} or use a thicker body."
                    )

    def top_drop_at(self, x: float, y: float) -> float:
        """Return how far a carved or stepped top lies below its full height."""
        if self.carved_top is not None:
            return self.carved_top.drop_at(x, y)
        if self.stepped_top is not None:
            return self.stepped_top.drop_at(x, y)
        return 0.0

    @property
    def top_edge_drop(self) -> float:
        """Return how far the top's edge lies below its full height.

        A carved top's rim, the carve's height down; a stepped top's
        outermost band, all its steps down. The edge finishes start there.
        """
        if self.carved_top is not None:
            return self.carved_top.height
        if self.stepped_top is not None:
            return self.stepped_top.depth
        return 0.0

    def _validate_edges(self) -> None:
        """Check the edge finishes and bevels against the cavities."""
        half = self.thickness / 2.0
        outline = self.outline.points
        for face, edge in (("Top", self.top_edge), ("Back", self.back_edge)):
            if edge.reach > half - 2.0:
                raise BodyGeometryError(
                    f"{face} edge finish reaches too deep for a "
                    f"{self.thickness:g} mm body."
                )
        # A roundover lowers the rim of a cavity near the edge by the
        # fillet's depth at that inset; up to EDGE_RIM_TOLERANCE is hidden
        # under a pickup ring or cover. A binding channel must leave a
        # wall of wood between itself and the cavity.
        faces: tuple[tuple[str, EdgeProfile, tuple[Cavity, ...]], ...] = (
            (
                "top",
                self.top_edge,
                tuple(
                    c
                    for c in self.top_cavities
                    if c is not self.neck_pocket and c is not self.pocket_opening
                ),
            ),
            (
                "back",
                self.back_edge,
                tuple(rear.cover_recess for rear in self.rear_cavities),
            ),
        )
        for face, edge, cavities in faces:
            if edge.radius <= 0.0 and not edge.has_binding:
                continue
            for cavity in cavities:
                nearest = min(
                    cavity.outline, key=lambda p: _distance_to_outline(p, outline)
                )
                gap = _distance_to_outline(nearest, outline)
                if edge.has_binding and gap < edge.binding_width + 1.0:
                    raise BodyGeometryError(
                        f"{cavity.name} is {gap:.1f} mm from the edge; the {face} "
                        f"binding channel ({edge.binding_width:g} mm) needs "
                        f"{edge.binding_width + 1.0:g} mm."
                    )
                # Where the roundover eases round it (a cover), its radius there.
                radius = edge.radius_at(nearest)
                drop = rim_drop(radius, gap)
                if drop > EDGE_RIM_TOLERANCE:
                    raise BodyGeometryError(
                        f"{cavity.name} is {gap:.1f} mm from the edge, so the "
                        f"{radius:g} mm {face} roundover would lower its rim "
                        f"by {drop:.1f} mm; use a radius under "
                        f"{max_radius_for(gap):.1f} mm or move the cavity."
                    )
        # A roundover runs on down from a contour's floor; each face can
        # only be machined to the body's middle.
        for contour in self.contours:
            edge = self.top_edge if contour.face == "top" else self.back_edge
            reach = contour.depth + edge.radius
            if edge.radius > 0.0 and reach > half:
                raise BodyGeometryError(
                    f"{contour.name} ({contour.depth:g} mm) and the "
                    f"{edge.radius:g} mm {contour.face} roundover reach "
                    f"{reach:g} mm into the {self.thickness:g} mm body; from the "
                    f"{contour.face} it can be machined to {half:g} mm, so keep "
                    "their sum at most that."
                )
        for contour in self.contours:
            deepest = contour.max_depth(outline)
            if deepest > half - 2.0:
                raise BodyGeometryError(
                    f"{contour.name} is {deepest:.1f} mm deep; keep it under "
                    f"{half - 2.0:g} mm."
                )
            same_face: tuple[Cavity, ...]
            if contour.face == "top":
                same_face = self.top_cavities
                other_face = tuple(
                    pocket for rear in self.rear_cavities for pocket in rear.pockets
                )
                holes = (*self.holes, *self.control_top_marks)
            else:
                same_face = tuple(
                    pocket for rear in self.rear_cavities for pocket in rear.pockets
                )
                other_face = self.top_cavities
                holes = (*self.rear_holes, *self.control_back_marks)
            for cavity in same_face:
                if any(contour.cuts(p) for p in cavity.outline):
                    raise BodyGeometryError(f"{contour.name} cuts into {cavity.name}.")
            for hole in holes:
                if not contour.cuts(hole.center):
                    continue
                bevel = contour.depth_at(hole.center)
                # A hole drilled from the bevel's surface (its depth takes
                # the bevel in) may start on it, if it still reaches into
                # the wood below.
                if (
                    isinstance(contour, HeelRelief)
                    and hole.name in contour.carries
                    and hole.depth > bevel
                ):
                    continue
                raise BodyGeometryError(f"{contour.name} cuts into {hole.name}.")
            # A cavity routed from the other face must keep 3 mm of wood
            # under the bevel.
            for cavity in other_face:
                if cavity in self.through_cavities:
                    continue
                bevel = max(
                    contour.depth_at(p) if contour.cuts(p) else 0.0
                    for p in cavity.outline
                )
                if bevel > 0.0 and cavity.depth + bevel > self.thickness - 3.0:
                    raise BodyGeometryError(
                        f"{contour.name} leaves too little wood over {cavity.name}."
                    )

    @staticmethod
    def encloses(outer: Cavity, inner: Cavity) -> bool:
        """Return whether ``inner``'s outline lies inside ``outer``'s.

        Walls the two share are tolerated: each inner point is nudged
        very slightly into the inner cavity first.
        """
        return all(
            point_in_polygon(point, outer.outline)
            for point in nudge_inward(inner.outline, 0.05)
        )

    @staticmethod
    def opens_out_of(grooves: Cavity, recess: Cavity) -> bool:
        """Return whether scooped grooves open out of a shallower recess.

        Scooped grooves (a Lion's Claw) start inside a recess and lift out
        of the wood past its end: where the two overlap, the grooves'
        floor must lie deeper than the recess's, so none of its floor is
        left standing in them. Checked on a ``OPENING_SAMPLE`` grid.
        """
        if not isinstance(grooves, ScoopedGrooves) or isinstance(
            recess, ScoopedGrooves
        ):
            return False
        low_x = max(grooves.min_x, recess.min_x)
        high_x = min(grooves.max_x, recess.max_x)
        low_y = max(grooves.min_y, recess.min_y)
        high_y = min(grooves.max_y, recess.max_y)
        columns = math.ceil((high_x - low_x) / OPENING_SAMPLE)
        rows = math.ceil((high_y - low_y) / OPENING_SAMPLE)
        for column in range(columns + 1):
            for row in range(rows + 1):
                point = Point2D(
                    low_x + (high_x - low_x) * column / max(1, columns),
                    low_y + (high_y - low_y) * row / max(1, rows),
                )
                if (
                    point_in_polygon(point, grooves.outline)
                    and point_in_polygon(point, recess.outline)
                    and grooves.floor_depth(point) <= recess.depth
                ):
                    return False
        return True

    @staticmethod
    def is_step(inner: Cavity, outer: Cavity) -> bool:
        """Return whether ``inner`` is a deeper floor inside ``outer``."""
        return inner.depth > outer.depth and BodySolid.encloses(outer, inner)

    def step_start_depth(self, cavity: Cavity) -> float:
        """Return the depth already cleared above ``cavity`` by the cavities
        it steps down from, or 0 when it starts at the top face."""
        return max(
            (
                other.depth
                for other in self.top_cavities
                if other is not cavity and self.is_step(cavity, other)
            ),
            default=0.0,
        )

    def _reaches_rear_cavity(self, cavity: Cavity) -> bool:
        """Return whether a top route opens into some rear pocket under it."""
        for rear in self.rear_cavities:
            for pocket in rear.pockets:
                overlaps = (
                    pocket.min_x < cavity.max_x
                    and cavity.min_x < pocket.max_x
                    and pocket.min_y < cavity.max_y
                    and cavity.min_y < pocket.max_y
                )
                if overlaps and pocket.depth + cavity.depth >= self.thickness:
                    return True
        return False

    @staticmethod
    def _inset_outline(cavity: Cavity, inset: float) -> list[Point2D]:
        """Return the cavity outline with each point nudged toward its centre."""
        center_x = (cavity.min_x + cavity.max_x) / 2.0
        center_y = (cavity.min_y + cavity.max_y) / 2.0
        test_points: list[Point2D] = []
        for point in cavity.outline:
            dx, dy = center_x - point.x, center_y - point.y
            length = math.hypot(dx, dy)
            if length == 0.0:
                test_points.append(point)
                continue
            test_points.append(
                Point2D(
                    point.x + dx / length * inset,
                    point.y + dy / length * inset,
                )
            )
        return test_points

    @property
    def rear_cavities(self) -> tuple[RearCavity, ...]:
        """Return every rear-routed cavity actually present on this body."""
        return tuple(
            rear
            for rear in (
                self.control_cavity,
                self.switch_cavity,
                self.battery_cavity,
                *self.extra_rear_cavities,
            )
            if rear is not None
        )

    @property
    def edge_points(self) -> tuple[Point2D, ...]:
        """Return the outline the edge finishes follow (see ``edge_outline``)."""
        return self.edge_outline or self.outline.points

    @property
    def core_thickness(self) -> float:
        """Return the core's thickness under a separate top (the whole
        body's without one)."""
        return self.thickness - self.cap_thickness

    @property
    def top_cavities(self) -> tuple[Cavity, ...]:
        """Return every cavity cut down from the top face, through routes last."""
        cavities: list[Cavity] = (
            [self.neck_pocket] if self.neck_pocket is not None else []
        )
        if self.truss_rod_access is not None:
            cavities.append(self.truss_rod_access)
        if self.pocket_opening is not None:
            cavities.append(self.pocket_opening)
        cavities.extend(
            pickup
            for pickup in (self.neck_pickup, self.bridge_pickup)
            if pickup is not None
        )
        if self.bridge_mounting.sustain_block_cavity is not None:
            cavities.append(self.bridge_mounting.sustain_block_cavity)
        cavities.extend(self.extra_cavities)
        cavities.extend(self.control_top_cavities)
        cavities.extend(self.wire_channels)
        cavities.extend(self.through_cavities)
        return tuple(cavities)

    def _cavities(self) -> tuple[Cavity, ...]:
        """Return every plan-view cavity outline to depth- and bounds-check."""
        cavities = list(self.top_cavities)
        for rear in self.rear_cavities:
            cavities.extend(rear.pockets)
            cavities.append(rear.cover_recess)
        return tuple(cavities)

    def _outline_half_span(self) -> float:
        """Return half the outline's lateral span, as a jack-depth cap."""
        outline_min_y = min(point.y for point in self.outline.points)
        outline_max_y = max(point.y for point in self.outline.points)
        return (outline_max_y - outline_min_y) / 2.0

    def _check_neck_plate(self) -> None:
        """Check the neck plate sits wholly on the flat back, or on a bevel.

        A heel relief with a ``"plane"`` profile (a bevel) is flat too: the
        plate may sit on it, tilted, if wholly on its slope.

        Raises:
            BodyGeometryError: If it comes within ``NECK_PLATE_EDGE_WALL``
                of the back edge's roundover or binding (or of the edge),
                lies on a back contour other than wholly on a bevel's
                slope, or overlaps a rear cavity's cover.
        """
        edge = self.back_edge
        wall = max(edge.radius, edge.binding_width) + NECK_PLATE_EDGE_WALL
        # Where the roundover stops short of the plate (edge.square), the
        # edge beside it is square: the plate keeps only the wall from it.
        square_wall = edge.binding_width + NECK_PLATE_EDGE_WALL
        rounds = [edge.rounds_at(point) for point in self.edge_points]
        for point in self.neck_plate:
            if (
                not point_in_polygon(point, self.outline.points)
                or _distance_to_outline(point, self.edge_points) < square_wall
                or _distance_to_outline(point, self.edge_points, rounds) < wall
            ):
                raise BodyGeometryError(
                    f"The neck plate must keep {wall:g} mm of flat back to the "
                    "body's edge (past its roundover or binding); move it "
                    "toward the heel end (body_neck_bolt_center_offset) or "
                    "use a smaller plate."
                )
        for contour in self.contours:
            if contour.face != "back" or not outlines_overlap(
                self.neck_plate, contour.region()
            ):
                continue
            # A plate may sit tilted on a bevel (sloping along the neck, or
            # across the treble corner), on its slope short of its full depth.
            if isinstance(contour, HeelRelief) and contour.profile == "plane":
                region = contour.region()
                deep, face = contour.plane
                if not all(
                    point_in_polygon(point, region)
                    and (contour.along_plane(point) - deep) * (face - deep) >= 0.0
                    for point in self.neck_plate
                ):
                    raise BodyGeometryError(
                        "The neck plate must sit wholly on the heel bevel's "
                        "slope: draw the bevel's line round it in the body "
                        "editor, or move the plate (body_neck_bolt_center_offset)."
                    )
            else:
                raise BodyGeometryError(
                    f"The neck plate sits on the {contour.name}: it needs the "
                    f"flat back; draw the {contour.name.lower()}'s line clear "
                    "of it in the body editor."
                )
        for rear in self.rear_cavities:
            if outlines_overlap(self.neck_plate, rear.cover_recess.outline):
                raise BodyGeometryError(
                    f"The neck plate overlaps {rear.cover_recess.name}."
                )

    def _check_strap_guide(self) -> None:
        """Check the flame strap guide sits wholly on the flat back.

        Raises:
            BodyGeometryError: If it comes within ``NECK_PLATE_EDGE_WALL``
                of the back edge's roundover or binding (or of the edge),
                lies on a back contour, or overlaps a rear cavity's cover
                or the neck plate.
        """
        edge = self.back_edge
        wall = max(edge.radius, edge.binding_width) + NECK_PLATE_EDGE_WALL
        for point in self.strap_guide:
            if (
                not point_in_polygon(point, self.outline.points)
                or _distance_to_outline(point, self.edge_points) < wall
            ):
                raise BodyGeometryError(
                    f"The strap guide must keep {wall:g} mm of flat back to the "
                    "body's edge (past its roundover or binding): move it in, "
                    "in the body editor."
                )
        for contour in self.contours:
            if contour.face == "back" and outlines_overlap(
                self.strap_guide, contour.region()
            ):
                raise BodyGeometryError(
                    f"The strap guide sits on the {contour.name}: it needs the "
                    "flat back; move it in the body editor."
                )
        for rear in self.rear_cavities:
            if outlines_overlap(self.strap_guide, rear.cover_recess.outline):
                raise BodyGeometryError(
                    f"The strap guide overlaps {rear.cover_recess.name}: move "
                    "it in the body editor."
                )
        if self.neck_plate and outlines_overlap(self.strap_guide, self.neck_plate):
            raise BodyGeometryError("The strap guide overlaps the neck plate.")

    def _check_epoxy_tray(self, tray: EpoxyTray) -> None:
        """Check the epoxy tray is on the flat top, over enough wood.

        Raises:
            BodyGeometryError: With a carved or stepped top or a contour on
                the top, or where it leaves under ``CARVE_WALL`` over a
                rear cavity.
        """
        if self.carved_top is not None or self.stepped_top is not None:
            raise BodyGeometryError(
                "An epoxy tray needs the flat top: turn off body_carved_top or "
                "body_stepped_top."
            )
        for contour in self.contours:
            if contour.face == "top":
                raise BodyGeometryError(
                    f"An epoxy tray needs the flat top: it would run into the "
                    f"{contour.name.lower()}."
                )
        for rear in self.rear_cavities:
            for pocket in (*rear.pockets, rear.cover_recess):
                if (
                    pocket.depth + tray.depth > self.thickness - CARVE_WALL
                    and outlines_overlap(pocket.outline, tray.outline)
                ):
                    raise BodyGeometryError(
                        f"The epoxy tray leaves under {CARVE_WALL:g} mm of wood "
                        f"over {pocket.name}; make it shallower."
                    )

    def _check_side_holes(self) -> None:
        """Keep each hand-drilled hole in the body and out of the other cavities.

        Sampled along it from 1 mm into the wood: every point in the
        outline, between the back and the top, and in no rear pocket below
        its floor or top route above its floor — but the one it opens into.
        """
        for hole in self.side_holes:
            steps = max(1, math.ceil(hole.length / SIDE_HOLE_SAMPLE))
            for step in range(steps + 1):
                point = hole.along(min(hole.length, 1.0 + step * SIDE_HOLE_SAMPLE))
                plan = Point2D(point.x, point.y)
                if not (
                    0.0 < point.z < self.thickness
                    and point_in_polygon(plan, self.outline.points)
                ):
                    raise BodyGeometryError(f"{hole.name} must lie in the body.")
                for rear in self.rear_cavities:
                    for pocket in rear.pockets:
                        if (
                            pocket.name != hole.opens_into
                            and point.z < pocket.depth
                            and point_in_polygon(plan, pocket.outline)
                        ):
                            raise BodyGeometryError(
                                f"{hole.name} would break into {pocket.name}."
                            )
                for top in self.top_cavities:
                    if (
                        top.name != hole.opens_into
                        and point.z > self.thickness - top.depth
                        and point_in_polygon(plan, top.outline)
                    ):
                        raise BodyGeometryError(
                            f"{hole.name} would break into {top.name}."
                        )


def _distance_to_outline(
    point: Point2D,
    outline: tuple[Point2D, ...],
    along: Sequence[bool] | None = None,
) -> float:
    """Return the distance from ``point`` to the closed polyline ``outline``,
    or to the stretches of it ``along`` marks (a segment whose ends both
    are)."""
    best = math.inf
    marks = list(along) if along is not None else [True] * len(outline)
    for (a, b), (near, far) in zip(
        zip(outline, (*outline[1:], outline[0]), strict=True),
        zip(marks, (*marks[1:], marks[0]), strict=True),
        strict=True,
    ):
        if not (near and far):
            continue
        ex, ey = b.x - a.x, b.y - a.y
        length_squared = ex * ex + ey * ey
        t = 0.0
        if length_squared > 0.0:
            t = ((point.x - a.x) * ex + (point.y - a.y) * ey) / length_squared
            t = min(1.0, max(0.0, t))
        best = min(best, math.hypot(a.x + ex * t - point.x, a.y + ey * t - point.y))
    return best


def _first_crossing(outline: Sequence[Point2D]) -> Point2D | None:
    """Return where a closed outline first crosses itself, or ``None``.

    Only edges sharing a cell of a 10 mm grid are tried against each other.
    """
    cell = 10.0
    edges = list(zip(outline, (*outline[1:], outline[0]), strict=True))
    count = len(edges)
    buckets: dict[tuple[int, int], list[int]] = {}
    for index, (a, b) in enumerate(edges):
        for cx in range(
            math.floor(min(a.x, b.x) / cell), math.floor(max(a.x, b.x) / cell) + 1
        ):
            for cy in range(
                math.floor(min(a.y, b.y) / cell), math.floor(max(a.y, b.y) / cell) + 1
            ):
                buckets.setdefault((cx, cy), []).append(index)
    tried: set[tuple[int, int]] = set()
    for members in buckets.values():
        for first in members:
            for second in members:
                # Edges next to each other share a point, not a crossing.
                if second <= first + 1 or (first == 0 and second == count - 1):
                    continue
                if (first, second) in tried:
                    continue
                tried.add((first, second))
                a, b = edges[first]
                c, d = edges[second]
                if _proper_crossing(a, b, c, d):
                    return Point2D((a.x + b.x) / 2.0, (a.y + b.y) / 2.0)
    return None


def _proper_crossing(a: Point2D, b: Point2D, c: Point2D, d: Point2D) -> bool:
    """Return whether segments ``a``-``b`` and ``c``-``d`` cross."""

    def turn(p: Point2D, q: Point2D, r: Point2D) -> float:
        return (q.x - p.x) * (r.y - p.y) - (q.y - p.y) * (r.x - p.x)

    return (turn(c, d, a) > 0.0) != (turn(c, d, b) > 0.0) and (turn(a, b, c) > 0.0) != (
        turn(a, b, d) > 0.0
    )


def outlines_overlap(first: tuple[Point2D, ...], second: tuple[Point2D, ...]) -> bool:
    """Return whether two closed outlines share any area.

    Their bounding boxes may overlap without the shapes doing so (two
    pickups turned for fanned frets), so this tests the edges themselves:
    two edges crossing, or one outline lying inside the other. Outlines
    whose bounding boxes are apart are told apart at once.
    """
    if (
        max(p.x for p in first) < min(p.x for p in second)
        or max(p.x for p in second) < min(p.x for p in first)
        or max(p.y for p in first) < min(p.y for p in second)
        or max(p.y for p in second) < min(p.y for p in first)
    ):
        return False

    def cross(o: Point2D, a: Point2D, b: Point2D) -> float:
        return (a.x - o.x) * (b.y - o.y) - (a.y - o.y) * (b.x - o.x)

    edges_first = list(zip(first, (*first[1:], first[0]), strict=True))
    edges_second = list(zip(second, (*second[1:], second[0]), strict=True))
    for a, b in edges_first:
        for c, d in edges_second:
            if (
                max(a.x, b.x) < min(c.x, d.x)
                or max(c.x, d.x) < min(a.x, b.x)
                or max(a.y, b.y) < min(c.y, d.y)
                or max(c.y, d.y) < min(a.y, b.y)
            ):
                continue
            d1, d2 = cross(c, d, a), cross(c, d, b)
            d3, d4 = cross(a, b, c), cross(a, b, d)
            if d1 * d2 <= 0.0 and d3 * d4 <= 0.0:
                return True
    return point_in_polygon(first[0], second) or point_in_polygon(second[0], first)


def _circle_meets_outline(x: float, y: float, radius: float, cavity: Cavity) -> bool:
    """Return whether a hole of ``radius`` at (x, y) opens into ``cavity``."""
    centre = Point2D(x, y)
    return (
        point_in_polygon(centre, cavity.outline)
        or _distance_to_outline(centre, cavity.outline) < radius
    )
