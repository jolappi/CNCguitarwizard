"""Top- and side-view geometry for a centered truss-rod channel."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Literal

from ..exceptions import TrussRodGeometryError
from ..primitives import Line2D, Point2D
from .outline import NeckOutline

WHEEL_GAP = 1.0
"""Free room round a spoke wheel in its opening, in mm: at its sides, and
ahead of it and behind it in a recess in the neck (see ``wheel_room``)."""

LEAST_WHEEL_GAP = 0.5
"""The least room ahead of a spoke wheel and behind it in a recess in the
neck, in mm."""


def wheel_room(recess_length: float, wheel_length: float) -> tuple[float, float]:
    """Return the room ahead of a spoke wheel in a recess in the neck, and
    at each of its sides.

    ``WHEEL_GAP`` each; in a recess too short for that the wheel stands in
    its middle, and what is missing ahead of it is added at its sides: the
    round corners a 6 mm cutter leaves keep clear of the wheel either way.
    """
    ahead = min(WHEEL_GAP, (recess_length - wheel_length) / 2.0)
    return ahead, 2.0 * WHEEL_GAP - ahead


@dataclass(frozen=True, slots=True)
class TrussRodPocket:
    """One routed step of the channel: a plan rectangle and its depth.

    Args:
        name: E.g. ``"Truss-rod step"``.
        boundary: Plan rectangle in the model frame.
        depth: Depth below the neck's top (the fretboard's glue face).
    """

    name: str
    boundary: tuple[Point2D, ...]
    depth: float


@dataclass(frozen=True, slots=True)
class TrussRodBore:
    """A horizontal bore along the rod's axis for the adjuster's sleeve.

    A router cannot drill it along the neck, but it can cut it from the
    neck's top as a slot the bore's width down to the bore's floor, which
    the fretboard closes over (``routed``); otherwise it is drilled by
    hand.

    Args:
        start: Bore start along the neck.
        end: Bore end along the neck.
        axis_depth: Depth of the rod's axis below the neck's top.
        diameter: Bore diameter.
        routed: Whether it is routed from the top as a slot.
    """

    start: float
    end: float
    axis_depth: float
    diameter: float
    routed: bool = False

    @property
    def floor_depth(self) -> float:
        """The bore's lowest point below the neck's top: a slot's floor."""
        return self.axis_depth + self.diameter / 2.0


@dataclass(frozen=True, slots=True)
class TrussRodChannel:
    """Represent a double-action truss-rod route and its adjusting end.

    The route is centered on the neck centerline and runs from
    ``start_position`` (measured from the nut toward the heel) for
    ``length``. Toward the adjusting end the plain channel (``width`` ×
    ``depth``) steps down twice for the rod's anchor block and adjuster
    sleeve: a ``step_*`` pocket, then a wider, deeper ``pocket_*``. The
    rod's axis lies ``rod_axis_depth`` below the neck's top (left at 0:
    half the pocket's width above its floor).

    * ``"heel"`` — the route ends ``sleeve_length`` before the heel end;
      the adjuster's sleeve runs on through a bore of ``sleeve_diameter``
      (``bore``: drilled by hand, or with ``sleeve_routed`` cut from the
      top as a slot down to the bore's floor, under the fretboard) and its round
      head, ``nut_diameter`` × ``nut_length``, sits past the heel end on
      the body side, in the body's ``access_boundary`` notch
      (``access_length`` long, 1 mm clear of the head all round). With a
      ``wheel_recess`` the head is a spoke wheel in the neck itself: in a
      recess open to the top (``adjuster_boundary``) and through the
      fretboard over it, at the heel's end (``recess_in_end``: the board is
      ``notched``) or before it, between two frets (a hole in the board);
      ``wheel_room`` clear round the wheel. The sleeve and the route end
      that much sooner, and the body gets no notch.
    * ``"nut"`` — the route starts at least ``shelf_length`` behind the
      nut, with the pockets there; the adjuster sits in a trough
      (``adjuster_boundary``) ``access_length`` long in the headstock face
      behind the route's start, under a truss-rod cover; with
      ``access_diameter`` the trough is only that wide, a notch for the
      adjusting key rather than room for the head. With a
      ``sleeve_length`` the adjuster's sleeve (a bullet rod's nut) lies
      in a bore that long behind the route's start, drilled by hand from
      the trough, which lies behind the bore: the bore's start, its floor
      the bore's round.

    With all the step, pocket, sleeve and nut sizes at 0 the route is a
    plain rectangular channel.

    Args:
        neck_outline: Neck boundary used for fit and clearance checks.
        start_position: Route start distance from the nut in millimetres.
        length: Route length (channel, step and pocket) in millimetres.
        width: Plain channel width in millimetres.
        depth: Plain channel depth in millimetres.
        adjustment_side: End from which the rod is adjusted.
        minimum_side_clearance: Required wood on each side of the channel.
        step_length: Length of the first, narrower step at the adjusting end.
        step_width: Its width.
        step_depth: Its depth.
        pocket_length: Length of the wider pocket at the very end.
        pocket_width: Its width.
        pocket_depth: Its depth.
        sleeve_length: The adjuster sleeve's bore length: at the heel past
            the route's end, at the nut behind its start.
        sleeve_diameter: The bore's diameter.
        sleeve_routed: Cut the bore from the top as a slot (see
            ``TrussRodBore``) rather than leave it to be drilled by hand.
        nut_diameter: The adjuster's round head (spoke wheel) diameter.
        nut_length: The head's length along the rod.
        access_length: At the heel, how far the body's notch runs past the
            heel end; at the nut, the headstock trough's length (``0`` for
            no trough).
        access_diameter: At the nut, a key notch's width instead of room
            for the head (``0``: room for the head).
        shelf_length: The nut shelf in front of the headstock face.
        rod_axis_depth: The rod's (and adjuster's) axis below the neck's
            top; 0 puts it half the pocket's width above the pocket floor.
        routed_from: ``"top"``, cut from the neck's top as described; or
            ``"back"``, a vintage rod laid in from the neck's back (see
            ``vintage_rod.VintageTrussRod``), where this is only its plan,
            for what must keep clear of it, and nothing is cut from the top.
        wheel_recess: At the heel, where a recess in the neck and the
            fretboard starts and ends along the neck, the head turning in it
            and not past the heel end in the body; ``None`` for no recess.

    Raises:
        TrussRodGeometryError: If the route does not fit safely in the neck.
    """

    neck_outline: NeckOutline
    start_position: float
    length: float
    width: float
    depth: float
    adjustment_side: Literal["nut", "heel"] = "heel"
    minimum_side_clearance: float = 3.0
    step_length: float = 0.0
    step_width: float = 0.0
    step_depth: float = 0.0
    pocket_length: float = 0.0
    pocket_width: float = 0.0
    pocket_depth: float = 0.0
    sleeve_length: float = 0.0
    sleeve_diameter: float = 0.0
    sleeve_routed: bool = False
    nut_diameter: float = 0.0
    nut_length: float = 0.0
    access_length: float = 0.0
    access_diameter: float = 0.0
    shelf_length: float = 0.0
    rod_axis_depth: float = 0.0
    routed_from: Literal["top", "back"] = "top"
    wheel_recess: tuple[float, float] | None = None
    end_position: float = field(init=False)
    centerline: Line2D = field(init=False)
    top_boundary: tuple[Point2D, ...] = field(init=False)
    side_boundary: tuple[Point2D, ...] = field(init=False)
    adjustment_point: Point2D = field(init=False)
    pockets: tuple[TrussRodPocket, ...] = field(init=False)
    axis_depth: float = field(init=False)
    bore: TrussRodBore | None = field(init=False)
    adjuster_boundary: tuple[Point2D, ...] = field(init=False)
    adjuster_depth: float = field(init=False)
    access_boundary: tuple[Point2D, ...] = field(init=False)

    def __post_init__(self) -> None:
        """Validate the route and construct its reference geometry."""
        self._validate_parameters()
        end_position = self.start_position + self.length
        self._validate_fit(end_position)
        heel_end = self.neck_outline.last_fret_position + self.neck_outline.heel_length
        heel = self.adjustment_side == "heel"

        # Plain channel, then the step and pocket at the adjusting end.
        steps = self.step_length + self.pocket_length
        if steps > self.length - 1e-9 and steps > 0.0:
            raise TrussRodGeometryError(
                "The truss rod's step and pocket are longer than its route."
            )
        if heel:
            channel = (self.start_position, end_position - steps)
            step = (channel[1], channel[1] + self.step_length)
            pocket = (step[1], end_position)
        else:
            pocket = (self.start_position, self.start_position + self.pocket_length)
            step = (pocket[1], pocket[1] + self.step_length)
            channel = (step[1], end_position)
        pockets: list[TrussRodPocket] = []
        if self.step_length > 0.0:
            pockets.append(
                TrussRodPocket(
                    "Truss-rod step",
                    _rectangle(*step, self.step_width / 2.0),
                    self.step_depth,
                )
            )
        if self.pocket_length > 0.0:
            pockets.append(
                TrussRodPocket(
                    "Truss-rod pocket",
                    _rectangle(*pocket, self.pocket_width / 2.0),
                    self.pocket_depth,
                )
            )
        if self.rod_axis_depth > 0.0:
            axis_depth = self.rod_axis_depth
        elif self.pocket_length > 0.0:
            axis_depth = self.pocket_depth - self.pocket_width / 2.0
        else:
            axis_depth = self.depth - self.width / 2.0
        if self.sleeve_diameter > 0.0 and self.sleeve_length > 0.0:
            if axis_depth - self.sleeve_diameter / 2.0 < 0.0:
                raise TrussRodGeometryError(
                    "The adjuster's sleeve bore would break out of the neck's top."
                )

        half_width = self.width / 2.0
        top_boundary = (
            Point2D(channel[0], half_width),
            Point2D(channel[0], -half_width),
            Point2D(channel[1], -half_width),
            Point2D(channel[1], half_width),
        )
        side_boundary = (
            Point2D(channel[0], 0.0),
            Point2D(channel[0], -self.depth),
            Point2D(channel[1], -self.depth),
            Point2D(channel[1], 0.0),
        )
        adjustment_x = self.start_position if not heel else end_position

        bore = None
        adjuster: tuple[Point2D, ...] = ()
        access: tuple[Point2D, ...] = ()
        adjuster_depth = 0.0
        if self.nut_diameter > 0.0:
            half = self.nut_diameter / 2.0 + WHEEL_GAP
            recess = self.wheel_recess
            # The head is centred on the rod's axis, 0.5 mm clear below it.
            adjuster_depth = axis_depth + self.nut_diameter / 2.0 + 0.5
            if heel:
                # The sleeve ends at the head: past the heel end, or in the
                # recess in the neck.
                sleeve_end = heel_end
                front = heel_end - self.sleeve_length
                if recess is not None:
                    sleeve_end = recess[0]
                    ahead, beside = wheel_room(recess[1] - recess[0], self.nut_length)
                    front = sleeve_end + ahead - self.sleeve_length
                    if end_position > sleeve_end + 1e-6:
                        raise TrussRodGeometryError(
                            "The truss rod's route ends "
                            f"{end_position - sleeve_end:.1f} mm inside its spoke "
                            "wheel's recess: make the route shorter "
                            "(truss_rod_length) or the sleeve longer "
                            "(truss_rod_sleeve_length)."
                        )
                    half = self.nut_diameter / 2.0 + beside
                    adjuster = _rectangle(*recess, half)
                if end_position < front - 1e-6:
                    raise TrussRodGeometryError(
                        f"The truss rod ends {front - end_position:.1f} mm short of "
                        "its adjuster at the heel; make it longer."
                    )
                if self.sleeve_length > 0.0 and self.sleeve_diameter > 0.0:
                    bore = TrussRodBore(
                        end_position,
                        sleeve_end,
                        axis_depth,
                        self.sleeve_diameter,
                        self.sleeve_routed,
                    )
                if self.access_length > 0.0 and recess is None:
                    access = _rectangle(heel_end, heel_end + self.access_length, half)
            else:
                # The sleeve's bore behind the route's start, the trough
                # behind that.
                behind = self.start_position - self.sleeve_length
                if self.sleeve_length > 0.0 and self.sleeve_diameter > 0.0:
                    bore = TrussRodBore(
                        behind,
                        self.start_position,
                        axis_depth,
                        self.sleeve_diameter,
                        self.sleeve_routed,
                    )
                if self.access_length > 0.0:
                    if self.access_diameter > 0.0:
                        # Only a notch for the key, down to the rod's axis
                        # and the key's half below it.
                        half = self.access_diameter / 2.0
                        adjuster_depth = axis_depth + half
                    adjuster = _rectangle(behind - self.access_length, behind, half)

        object.__setattr__(self, "end_position", end_position)
        object.__setattr__(
            self,
            "centerline",
            Line2D(Point2D(self.start_position, 0.0), Point2D(end_position, 0.0)),
        )
        object.__setattr__(self, "top_boundary", top_boundary)
        object.__setattr__(self, "side_boundary", side_boundary)
        object.__setattr__(self, "adjustment_point", Point2D(adjustment_x, 0.0))
        object.__setattr__(self, "pockets", tuple(pockets))
        object.__setattr__(self, "axis_depth", axis_depth)
        object.__setattr__(self, "bore", bore)
        object.__setattr__(self, "adjuster_boundary", adjuster)
        object.__setattr__(self, "adjuster_depth", adjuster_depth)
        object.__setattr__(self, "access_boundary", access)

    @property
    def wheel_in_neck(self) -> bool:
        """Return whether the head turns in a recess in the neck."""
        return self.wheel_recess is not None

    @property
    def recess_in_end(self) -> bool:
        """Return whether that recess is open at the neck's heel end, not
        closed all round between two frets."""
        heel_end = self.neck_outline.heel_end_position
        return self.wheel_recess is not None and self.wheel_recess[1] > heel_end - 1e-6

    @property
    def channel_start(self) -> float:
        """Return where the plain channel starts along the neck."""
        return min(point.x for point in self.top_boundary)

    @property
    def channel_length(self) -> float:
        """Return the plain channel's length (without the step and pocket)."""
        xs = [point.x for point in self.top_boundary]
        return max(xs) - min(xs)

    def keep_clear(self) -> tuple[tuple[float, float, float], ...]:
        """Return ``(front, back, half width)`` of every part of the route.

        Other features (the neck bolts) keep their wood to these.
        """
        parts = [self.top_boundary, *(p.boundary for p in self.pockets)]
        if self.adjuster_boundary:
            parts.append(self.adjuster_boundary)
        spans = [
            (
                min(p.x for p in part),
                max(p.x for p in part),
                max(p.y for p in part),
            )
            for part in parts
        ]
        if self.bore is not None:
            spans.append((self.bore.start, self.bore.end, self.bore.diameter / 2.0))
        return tuple(spans)

    def notched(self, board: Sequence[Point2D]) -> tuple[Point2D, ...]:
        """Return the fretboard's plan outline with a spoke wheel's recess
        cut out of its end (``recess_in_end``); as given without one there.

        Args:
            board: The board's outline, a closed polygon either way round,
                its end reaching past the recess's front.
        """
        if not self.recess_in_end:
            return tuple(board)
        front = min(p.x for p in self.adjuster_boundary)
        half = max(p.y for p in self.adjuster_boundary)
        points: list[Point2D] = []
        for here, after in zip(board, (*board[1:], board[0]), strict=True):
            if here.x <= front or abs(here.y) > half:
                points.append(here)
            # Where the board's end crosses the recess's sides, in the order
            # the outline comes to them: in along one, out along the other.
            sides = (half, -half) if here.y > after.y else (-half, half)
            for side in sides:
                if (here.y > side) == (after.y > side):
                    continue
                share = (side - here.y) / (after.y - here.y)
                end = here.x + (after.x - here.x) * share
                if end > front:
                    corner, mouth = Point2D(front, side), Point2D(end, side)
                    first = side == sides[0]
                    points += (mouth, corner) if first else (corner, mouth)
        return tuple(points)

    def _validate_parameters(self) -> None:
        """Reject invalid route dimensions and configuration."""
        dimensions = (
            self.start_position,
            self.length,
            self.width,
            self.depth,
            self.minimum_side_clearance,
        )
        if not all(math.isfinite(value) for value in dimensions):
            raise TrussRodGeometryError("Truss-rod dimensions must be finite.")
        if self.routed_from not in ("top", "back"):
            raise TrussRodGeometryError(
                "A truss-rod channel is routed from the top or the back."
            )
        # A rod laid in from the back is anchored in the headstock, past
        # the nut shelf.
        if (
            self.routed_from == "top"
            and self.adjustment_side == "heel"
            and self.start_position < -self.shelf_length - 1e-9
        ):
            raise TrussRodGeometryError(
                "Truss-rod start position must not precede the nut shelf."
            )
        extras = (
            self.step_length,
            self.step_width,
            self.step_depth,
            self.pocket_length,
            self.pocket_width,
            self.pocket_depth,
            self.sleeve_length,
            self.sleeve_diameter,
            self.nut_diameter,
            self.nut_length,
            self.access_length,
            self.access_diameter,
            self.rod_axis_depth,
        )
        if not all(math.isfinite(v) and v >= 0.0 for v in extras):
            raise TrussRodGeometryError(
                "Truss-rod step, pocket, sleeve and nut sizes must be zero or more."
            )
        for name in ("step", "pocket"):
            if getattr(self, f"{name}_length") > 0.0 and (
                getattr(self, f"{name}_width") <= 0.0
                or getattr(self, f"{name}_depth") <= 0.0
            ):
                raise TrussRodGeometryError(
                    f"The truss rod's {name} needs a width and a depth."
                )
        if self.wheel_recess is not None:
            if self.adjustment_side != "heel" or self.routed_from != "top":
                raise TrussRodGeometryError(
                    "A spoke wheel in the neck is on a rod routed from the top "
                    "and adjusted at the heel."
                )
            front, back = self.wheel_recess
            least = self.nut_length + 2.0 * LEAST_WHEEL_GAP
            if self.nut_diameter <= 0.0 or back - front < least - 1e-9:
                raise TrussRodGeometryError(
                    f"A spoke wheel's recess (truss_rod_access_length) must be at "
                    f"least {least:g} mm long: the wheel and {LEAST_WHEEL_GAP:g} mm "
                    "of room either side of it."
                )
            if back > self.neck_outline.heel_end_position + 1e-6:
                raise TrussRodGeometryError(
                    "A spoke wheel's recess in the neck must end by its heel end."
                )
        # A key's notch need not hold the head.
        if (
            self.adjustment_side == "nut"
            and self.nut_diameter > 0.0
            and self.access_diameter == 0.0
            and 0.0 < self.access_length < self.nut_length
        ):
            raise TrussRodGeometryError(
                "A headstock-adjusted rod's trough must be at least as long as "
                "its adjuster's head."
            )
        if self.length <= 0.0 or self.width <= 0.0 or self.depth <= 0.0:
            raise TrussRodGeometryError(
                "Truss-rod length, width, and depth must be positive."
            )
        if self.minimum_side_clearance < 0.0:
            raise TrussRodGeometryError(
                "Truss-rod side clearance must not be negative."
            )
        if self.adjustment_side not in ("nut", "heel"):
            raise TrussRodGeometryError(
                "Truss-rod adjustment side must be 'nut' or 'heel'."
            )

    def _validate_fit(self, end_position: float) -> None:
        """Ensure the route's length and width remain inside the neck."""
        heel_end = self.neck_outline.last_fret_position + self.neck_outline.heel_length
        if end_position > heel_end:
            raise TrussRodGeometryError("Truss-rod channel extends beyond the heel.")

        widest = max(self.width, self.step_width, self.pocket_width)
        width_at_start = self._neck_width_at(max(self.start_position, 0.0))
        width_at_end = self._neck_width_at(end_position)
        required_width = widest + 2.0 * self.minimum_side_clearance
        if min(width_at_start, width_at_end) < required_width:
            raise TrussRodGeometryError(
                "Truss-rod channel violates the requested side clearance."
            )
        if self.wheel_recess is not None:
            front, back = self.wheel_recess
            _, beside = wheel_room(back - front, self.nut_length)
            across = self.nut_diameter + 2.0 * (beside + self.minimum_side_clearance)
            if min(self._neck_width_at(front), self._neck_width_at(back)) < across:
                raise TrussRodGeometryError(
                    f"A {self.nut_diameter:g} mm spoke wheel is too wide for a "
                    "recess in this neck."
                )

    def _neck_width_at(self, position: float) -> float:
        """Return the neck width at a centerline position."""
        return 2.0 * self.neck_outline.half_width_at(position)


def _rectangle(front: float, back: float, half: float) -> tuple[Point2D, ...]:
    """Return a plan rectangle from ``front`` to ``back``, ``half`` either side."""
    return (
        Point2D(front, -half),
        Point2D(back, -half),
        Point2D(back, half),
        Point2D(front, half),
    )
