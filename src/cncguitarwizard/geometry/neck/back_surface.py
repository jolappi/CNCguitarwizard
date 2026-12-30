"""Lofted three-dimensional surface for the neck back."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from itertools import pairwise

from ..exceptions import NeckGeometryError
from ..fret.calculator import FretCalculator
from ..primitives import Point3D, QuadFace, SurfaceMesh
from .back_transition import BackTransition
from .outline import NeckOutline
from .side_profile import MIN_PROFILE_EXPONENT

HEEL_SUPERELLIPSE_EXPONENT = 32.0
"""The squarish superellipse a section passes through on its way from the
playing D to the heel's rectangle."""

DRAWN_STATION_MERGE = 0.5
"""How close two of a drawn transition's station references may come, in
mm, before they are taken as one: a hair apart they would loft a sliver."""

DRAWN_ROW_GAP = 1.0
"""How far apart the rows across a drawn transition may lie, in mm: its lines
run aslant over them, and between rows further apart the back came out in
waves along the line."""


@dataclass(frozen=True, slots=True)
class NeckBackSurface:
    """Generate a loft-ready mesh through the neck profile references.

    The longitudinal surface passes exactly through the nut, fret 1, fret 12,
    final fret, and heel-end reference stations. Each interval is divided
    into the same configurable number of segments, or as many more as keep
    the rows across a drawn transition ``DRAWN_ROW_GAP`` apart.

    Args:
        neck_outline: Top-view outline controlling local neck width.
        first_fret_thickness: Wood depth at fret 1.
        twelfth_fret_thickness: Wood depth at fret 12.
        final_fret_thickness: Wood depth at the final fret.
        exponent: Superellipse exponent controlling the profile: a V under
            2 (``MIN_PROFILE_EXPONENT`` the least), 2 a round C, a D over it.
        profile_sample_count: Odd number of points across each section.
        segments_per_region: Longitudinal segments between reference stations.
        preserve_d_profile_at_heel: Keep the rounded playing profile through
            the heel instead of flattening it into the mounting block.
        heel_drawn: The heel's transition drawn as two lines (its flat
            block's start and where the neck's profile begins), in place
            of the smooth lead-in ``heel_transition_length`` sets; the
            block is its ``depth_at`` deep. ``None`` for the smooth one.
        root_drawn: The headstock's root drawn likewise, into its back (a
            flat one's level, an angled one's falling away), in place of
            the smooth nut transition and shelf; ``None`` for the smooth
            one.

    Raises:
        NeckGeometryError: If dimensions or mesh resolution are invalid.
    """

    neck_outline: NeckOutline
    first_fret_thickness: float
    twelfth_fret_thickness: float
    final_fret_thickness: float
    nut_transition_thickness: float | None = None
    nut_shelf_length: float = 0.0
    nut_transition_length: float = 0.0
    nut_volute_depth: float = 0.0
    nut_volute_peak_fraction: float = 0.5
    nut_root_side_extension: float = 0.0
    heel_transition_length: float = 0.0
    heel_flat_start_offset: float = 0.0
    heel_scoop_depth: float = 0.0
    heel_root_center_extension: float = 0.0
    preserve_d_profile_at_heel: bool = False
    heel_drawn: BackTransition | None = None
    root_drawn: BackTransition | None = None
    exponent: float = 3.5
    profile_sample_count: int = 33
    segments_per_region: int = 8
    station_positions: tuple[float, ...] = field(init=False)
    mesh: SurfaceMesh = field(init=False)

    def __post_init__(self) -> None:
        """Validate parameters and construct all mesh rows and faces."""
        self._validate()

        # The final fret is the neck's own; its 1st and 12th fret
        # stations stay where a semitone and the octave are, whatever the
        # fretting (see station_positions_reference).
        final_position = self.neck_outline.last_fret_position
        first_position = self.station_positions_reference(1)
        twelfth_position = self.station_positions_reference(12)
        heel_end_position = final_position + self.neck_outline.heel_length
        heel_flat_start = final_position - self.heel_flat_start_offset
        heel_transition_start = heel_flat_start - self.heel_transition_length
        references: tuple[float, ...] = (
            self.headstock_root_start_position,
            0.0,
            self.nut_transition_length,
            first_position,
            twelfth_position,
            heel_transition_start,
            heel_flat_start,
            final_position,
            heel_end_position,
        )
        drawn = [
            transition
            for transition in (self.root_drawn, self.heel_drawn)
            if transition is not None
        ]
        if drawn:
            # Stations where the drawn lines begin and end too, so the
            # rows follow them, but none a hair from another: the fixed
            # references stay exactly where they are.
            extra: list[float] = []
            for position in (x for each in drawn for x in each.span):
                if all(
                    abs(position - other) > DRAWN_STATION_MERGE
                    for other in (*references, *extra)
                ):
                    extra.append(position)
            references = tuple(sorted((*references, *extra)))
        station_positions = self._build_station_positions(
            tuple(dict.fromkeys(references))
        )
        rows = tuple(
            self._build_profile_row(position) for position in station_positions
        )
        faces = tuple(
            QuadFace(
                first_pair[0],
                first_pair[1],
                second_pair[1],
                second_pair[0],
            )
            for first_row, second_row in pairwise(rows)
            for first_pair, second_pair in zip(
                pairwise(first_row),
                pairwise(second_row),
                strict=True,
            )
        )

        object.__setattr__(self, "station_positions", station_positions)
        object.__setattr__(self, "mesh", SurfaceMesh(rows, faces))

    def _validate(self) -> None:
        """Reject invalid geometry and mesh-resolution values."""
        dimensions = (
            self.first_fret_thickness,
            self.twelfth_fret_thickness,
            self.final_fret_thickness,
        )
        if not all(math.isfinite(value) and value > 0.0 for value in dimensions):
            raise NeckGeometryError(
                "Neck-back surface dimensions must be finite and positive."
            )
        if not (
            self.first_fret_thickness
            <= self.twelfth_fret_thickness
            <= self.final_fret_thickness
        ):
            raise NeckGeometryError(
                "Neck-back thickness must not decrease toward the heel."
            )
        if not math.isfinite(self.exponent) or self.exponent < MIN_PROFILE_EXPONENT:
            raise NeckGeometryError(
                "The neck back's shape (neck_profile_exponent) must be at least "
                f"{MIN_PROFILE_EXPONENT:g}: that is a sharp V, 1.5 a soft V, 2 a "
                "round C, 3 to 4 a fuller, flatter D or U."
            )
        if self.profile_sample_count < 3 or self.profile_sample_count % 2 == 0:
            raise NeckGeometryError(
                "Profile sample count must be an odd integer of at least three."
            )
        if self.segments_per_region < 1:
            raise NeckGeometryError(
                "At least one longitudinal segment per region is required."
            )
        if self.neck_outline.fret_count < 12:
            raise NeckGeometryError(
                "At least 12 frets are required for the neck-back surface."
            )
        first_position = self.station_positions_reference(1)
        twelfth_position = self.station_positions_reference(12)
        final_position = self.neck_outline.last_fret_position
        transition_thickness = (
            self.first_fret_thickness
            if self.nut_transition_thickness is None
            else self.nut_transition_thickness
        )
        # A drawn root takes the smooth transition's place: the back runs
        # into the headstock's own back plane, however thin its face drop
        # leaves the headstock (a Stratocaster's).
        if self.root_drawn is None and (
            not math.isfinite(transition_thickness)
            or transition_thickness < self.first_fret_thickness
        ):
            raise NeckGeometryError(
                "Nut-transition thickness must be finite and at least the "
                "first-fret wood thickness."
            )
        if not math.isfinite(self.nut_shelf_length) or self.nut_shelf_length < 0.0:
            raise NeckGeometryError("Nut shelf length must be finite and non-negative.")
        if (
            not math.isfinite(self.nut_transition_length)
            or not 0.0 <= self.nut_transition_length <= first_position
        ):
            raise NeckGeometryError(
                "Nut-transition length must run from zero to fret one."
            )
        if (
            not math.isfinite(self.nut_volute_depth)
            or self.nut_volute_depth < 0.0
            or self.nut_volute_depth > transition_thickness / 2.0
        ):
            raise NeckGeometryError(
                "Nut volute depth must be finite, non-negative, and no "
                "greater than half the nut-transition thickness."
            )
        if (
            not math.isfinite(self.nut_volute_peak_fraction)
            or not 0.05 <= self.nut_volute_peak_fraction <= 0.95
        ):
            raise NeckGeometryError(
                "Nut volute peak fraction must lie between 0.05 and 0.95."
            )
        if (
            not math.isfinite(self.nut_root_side_extension)
            or not 0.0 <= self.nut_root_side_extension <= 30.0
        ):
            raise NeckGeometryError(
                "Nut root side extension must be between 0 and 30 mm."
            )
        if (
            not math.isfinite(self.heel_transition_length)
            or not 0.0
            <= self.heel_transition_length
            <= final_position - self.heel_flat_start_offset - twelfth_position
        ):
            raise NeckGeometryError(
                "Heel-transition length must fit between fret 12 and the final fret."
            )
        if (
            not math.isfinite(self.heel_flat_start_offset)
            or not 0.0
            <= self.heel_flat_start_offset
            < final_position - twelfth_position
        ):
            raise NeckGeometryError("Heel flat-start offset must fit after fret 12.")
        if (
            not math.isfinite(self.heel_scoop_depth)
            or self.heel_scoop_depth < 0.0
            or self.heel_scoop_depth >= self.final_fret_thickness / 2.0
        ):
            raise NeckGeometryError(
                "Heel scoop depth must be finite, non-negative, and less "
                "than half the heel thickness."
            )
        heel_flat_start = final_position - self.heel_flat_start_offset
        if self.heel_drawn is not None:
            start, end = self.heel_drawn.span
            if start <= twelfth_position or end > heel_flat_start + 1e-9:
                raise NeckGeometryError(
                    "The heel's drawn lines must lie between the 12th fret and "
                    "the heel's flat block."
                )
        if self.root_drawn is not None:
            _, end = self.root_drawn.span
            if end >= first_position:
                raise NeckGeometryError(
                    "The headstock's drawn root must end before the first fret."
                )
        transition_start = heel_flat_start - self.heel_transition_length
        if (
            not math.isfinite(self.heel_root_center_extension)
            or not 0.0
            <= self.heel_root_center_extension
            <= transition_start - twelfth_position
        ):
            raise NeckGeometryError(
                "Heel root center extension must fit between fret 12 and "
                "the heel runout."
            )

    def _build_station_positions(
        self,
        references: tuple[float, ...],
    ) -> tuple[float, ...]:
        """Return ordered stations including every thickness reference."""
        positions: list[float] = []
        for region_index, (start, end) in enumerate(pairwise(references)):
            segments = max(self.segments_per_region, self._drawn_rows(start, end))
            for segment in range(segments + 1):
                if region_index > 0 and segment == 0:
                    continue
                fraction = segment / segments
                positions.append(start + (end - start) * fraction)
        return tuple(positions)

    def _drawn_rows(self, start: float, end: float) -> int:
        """Return the segments a region across a drawn transition needs, 0
        for one beside them."""
        middle = (start + end) / 2.0
        for drawn in (self.root_drawn, self.heel_drawn):
            if drawn is not None and drawn.span[0] < middle < drawn.span[1]:
                return math.ceil((end - start) / DRAWN_ROW_GAP)
        return 0

    def _build_profile_row(self, position: float) -> tuple[Point3D, ...]:
        """Return one D-profile row at a longitudinal station."""
        width = self._width_at(position)
        depth = self._depth_at(position)
        half_width = width / 2.0
        step = width / (self.profile_sample_count - 1)
        return tuple(
            self._surface_point(
                position,
                index,
                -half_width + index * step,
                half_width,
                depth,
            )
            for index in range(self.profile_sample_count)
        )

    def plain_profile_row(self, position: float) -> tuple[Point3D, ...]:
        """Return the rounded profile's row at a station, nothing squared.

        The D at the neck's width and depth there (``_depth_at``: under a
        drawn root or heel the playing profile's own), with neither the
        headstock's root nor the heel's block squaring it off: what a
        drawn root turns from (``root_drawn``).
        """
        width = self._width_at(position)
        depth = self._depth_at(position)
        half_width = width / 2.0
        step = width / (self.profile_sample_count - 1)
        points = []
        for index in range(self.profile_sample_count):
            lateral = -half_width + index * step
            fill = (1.0 - (abs(lateral) / half_width) ** self.exponent) ** (
                1.0 / self.exponent
            )
            points.append(Point3D(position, lateral, -depth * fill))
        return tuple(points)

    def _surface_point(
        self,
        position: float,
        index: int,
        lateral: float,
        half_width: float,
        depth: float,
    ) -> Point3D:
        """Return one point on the playing profile or a continuous root."""
        normalized_lateral = abs(lateral) / half_width
        side_weight = self._smootherstep(normalized_lateral)
        nut_root_side_weight = self._smootherstep(math.sqrt(normalized_lateral))
        center_weight = 1.0 - side_weight
        nut_blend = self._nut_transition_blend_at(
            position,
            nut_root_side_weight,
            lateral,
        )
        heel_blend = self._heel_transition_blend_at(position, center_weight, lateral)
        # A drawn transition deepens (or shallows) the plain profile to its
        # block's depth by the same blend that squares it off.
        if self.heel_drawn is not None and heel_blend > 0.0:
            depth += (self.heel_drawn.depth_at(position) - depth) * heel_blend
        elif self.root_drawn is not None and nut_blend > 0.0:
            depth += (self.root_drawn.depth_at(position) - depth) * nut_blend
        normalized_depth = (1.0 - normalized_lateral**self.exponent) ** (
            1.0 / self.exponent
        )
        curved_z = -depth * normalized_depth
        if heel_blend > 0.0:
            return self._heel_surface_point(
                position,
                index,
                lateral,
                half_width,
                depth,
                curved_z,
                heel_blend,
            )

        last_index = self.profile_sample_count - 1
        if index in (0, last_index):
            flat_lateral = lateral
            flat_z = 0.0
        else:
            flat_fraction = (index - 1) / (self.profile_sample_count - 3)
            flat_lateral = -half_width + 2.0 * half_width * flat_fraction
            flat_z = -depth
        base_point = Point3D(
            position,
            self._interpolate_value(nut_blend, 0.0, 1.0, lateral, flat_lateral),
            self._interpolate_value(nut_blend, 0.0, 1.0, curved_z, flat_z),
        )
        return base_point

    def _heel_surface_point(
        self,
        position: float,
        index: int,
        lateral: float,
        half_width: float,
        depth: float,
        curved_z: float,
        blend: float,
    ) -> Point3D:
        """Return a D section that progressively becomes the heel rectangle.

        Intermediate sections use a superellipse rather than a linear
        D-to-rectangle interpolation. This makes the center of the back settle
        into the heel plane while the shoulders open outward as continuous
        curves, avoiding the triangular ramp produced by moving every profile
        point along a straight line.

        The superellipse alone never reaches the corners: its last points
        fall away to the edge, leaving the heel's sides sloping in at the
        bottom. So, by the same blend, the inner points also move out to
        the flat rectangle's own spacing (the first and last onto the
        sides) and down onto its bottom, and the mounting block is a true
        rectangle — square sides that fit the pocket's walls, no rounding.
        """
        last_index = self.profile_sample_count - 1
        if index in (0, last_index):
            return Point3D(position, lateral, 0.0)

        heel_exponent = self._interpolate_value(
            blend,
            0.0,
            1.0,
            self.exponent,
            HEEL_SUPERELLIPSE_EXPONENT,
        )
        normalized_lateral = abs(lateral) / half_width

        def superellipse_z(exponent: float) -> float:
            fill: float = (1.0 - normalized_lateral**exponent) ** (1.0 / exponent)
            return -depth * fill

        heel_z = superellipse_z(heel_exponent)
        section_blend = self._smootherstep(blend)
        z = self._interpolate_value(section_blend, 0.0, 1.0, curved_z, heel_z)
        # Toward the rectangle: its points evenly across the full width, the
        # first and last on the sides, all on the bottom.
        flat_lateral = -half_width + 2.0 * half_width * (index - 1) / (last_index - 2)
        corner_z = -depth - superellipse_z(HEEL_SUPERELLIPSE_EXPONENT)
        return Point3D(
            position,
            lateral + section_blend * (flat_lateral - lateral),
            z + section_blend * corner_z,
        )

    def _width_at(self, position: float) -> float:
        """Return the fretboard-following taper through the heel."""
        return 2.0 * self.neck_outline.half_width_at(position)

    def _depth_at(self, position: float) -> float:
        """Return piecewise-linear depth through the locked references."""
        first_position = self.station_positions_reference(1)
        twelfth_position = self.station_positions_reference(12)
        final_position = self.neck_outline.last_fret_position
        heel_flat_start = final_position - self.heel_flat_start_offset

        if self.root_drawn is not None and position < first_position:
            # The plain profile: the drawn root deepens it point by point.
            return self.first_fret_thickness + self._nut_volute_depth_at(position)
        if position <= 0.0:
            if self.nut_transition_thickness is None:
                return self.first_fret_thickness
            return self.nut_transition_thickness + self._nut_volute_depth_at(position)
        if (
            self.nut_transition_thickness is not None
            and self.nut_transition_length > 0.0
            and position < self.nut_transition_length
        ):
            fraction = self._smoothstep(position / self.nut_transition_length)
            base_depth = self._interpolate_value(
                fraction,
                0.0,
                1.0,
                self.nut_transition_thickness,
                self.first_fret_thickness,
            )
            return base_depth + self._nut_volute_depth_at(position)
        if position >= heel_flat_start:
            return self.final_fret_thickness
        if position <= first_position:
            return self.first_fret_thickness
        if position <= twelfth_position:
            return self._interpolate_value(
                position,
                first_position,
                twelfth_position,
                self.first_fret_thickness,
                self.twelfth_fret_thickness,
            )
        transition_start = heel_flat_start - self.heel_transition_length
        first_position = self.station_positions_reference(1)
        playing_slope = (self.twelfth_fret_thickness - self.first_fret_thickness) / (
            twelfth_position - first_position
        )
        if self.heel_transition_length <= 0.0 or self.heel_drawn is not None:
            # No lead-in (a drawn heel deepens the plain profile point by
            # point): the playing taper runs on.
            return self.twelfth_fret_thickness + playing_slope * (
                position - twelfth_position
            )
        transition_start_depth = self.twelfth_fret_thickness + playing_slope * (
            transition_start - twelfth_position
        )
        if position <= transition_start:
            return self.twelfth_fret_thickness + playing_slope * (
                position - twelfth_position
            )
        fraction = (position - transition_start) / self.heel_transition_length
        tangent_depth = self._hermite_value(
            fraction,
            transition_start_depth,
            self.final_fret_thickness,
            playing_slope * self.heel_transition_length,
            0.0,
        )
        remaining_depth = self.final_fret_thickness - tangent_depth
        total_depth_change = self.final_fret_thickness - transition_start_depth
        scoop = (
            16.0
            * self.heel_scoop_depth
            * fraction**2
            * (1.0 - fraction) ** 2
            * remaining_depth
            / total_depth_change
        )
        return tangent_depth + scoop

    def _nut_transition_blend_at(
        self,
        position: float,
        side_weight: float = 0.0,
        lateral: float = 0.0,
    ) -> float:
        """Return the laterally tapered headstock-root blend.

        The centre begins its transition at the nut. Near each fretboard edge,
        the same-length D-profile transition begins farther toward the
        headstock. This forms a rear-facing U-shaped root: the side profiles
        continue past the nut while the centre remains at the nut reference,
        without adding an outward material swell. A drawn root
        (``root_drawn``) is its lines' instead, at ``lateral``.
        """
        if self.root_drawn is not None:
            return self.root_drawn.share(position, lateral)
        if self.nut_shelf_length > 0.0:
            # The fixed nut shelf stays exactly 5 mm long at the centerline.
            # Only the side rows lead into the D profile earlier, so the
            # shoulders can keep curving right up to the neck end without
            # moving the nut line or extending the shelf.
            shelf_length = self.nut_shelf_length
            shelf_entry_blend = 1.0 - self._smootherstep(side_weight)
            extra_extension = (
                max(
                    self.nut_root_side_extension - shelf_length,
                    0.0,
                )
                * side_weight
            )
            transition_start = -(shelf_length + extra_extension)
            if position < transition_start:
                return 1.0
            if position < -shelf_length and extra_extension > 0.0:
                fraction = (position - transition_start) / extra_extension
                return self._interpolate_value(
                    self._smootherstep(fraction),
                    0.0,
                    1.0,
                    1.0,
                    shelf_entry_blend,
                )
            if position < 0.0:
                shelf_fraction = (position + shelf_length) / shelf_length
                effective_fraction = min(
                    max(shelf_fraction + side_weight, 0.0),
                    1.0,
                )
                return 1.0 - self._smootherstep(effective_fraction)
            return 0.0

        if self.nut_transition_length <= 0.0:
            return 0.0
        fraction = min(
            max(position / self.nut_transition_length, 0.0),
            1.0,
        )
        return 1.0 - self._smootherstep(fraction)

    def _nut_volute_depth_at(self, position: float) -> float:
        """Return the smooth, local extra depth of the headstock volute.

        The volute is a tangent-continuous material swell on the back of the
        neck.  It is zero at the nut and at the end of the volute length, so
        it cannot introduce a step at either adjoining surface.  The peak can
        be moved toward the nut to reproduce a compact Strat-style runout.
        The same shape mirrors onto the headstock side (negative positions),
        so the swell reaches the headstock rather than stopping dead at the
        nut with nothing on the headstock side to meet it.
        """
        if self.nut_transition_length <= 0.0 or self.nut_volute_depth == 0.0:
            return 0.0
        fraction = min(max(abs(position) / self.nut_transition_length, 0.0), 1.0)
        peak = self.nut_volute_peak_fraction
        if fraction <= peak:
            rise = self._smootherstep(fraction / peak)
        else:
            fall = self._smootherstep((1.0 - fraction) / (1.0 - peak))
            rise = fall
        return self.nut_volute_depth * rise

    @property
    def headstock_root_start_position(self) -> float:
        """Return the earliest station needed by the joined headstock root:
        a drawn root's furthest point behind the nut, if further."""
        start = -max(
            self.nut_shelf_length,
            self.nut_root_side_extension,
        )
        if self.root_drawn is not None:
            start = min(start, self.root_drawn.span[0])
        return start

    def _heel_transition_blend_at(
        self,
        position: float,
        center_weight: float = 0.0,
        lateral: float = 0.0,
    ) -> float:
        """Return the laterally tapered D-to-flat bolt-on heel blend.

        The full, planar mounting block always begins at the configured heel
        flat-start station. The centre of its lead-in begins farther toward
        the neck than the two side edges, forming the broad, rounded
        Strat-style triangular root without reducing the flat mounting area.
        A drawn heel (``heel_drawn``) is its lines' instead, at ``lateral``.
        """
        final_position = self.neck_outline.last_fret_position
        heel_flat_start = final_position - self.heel_flat_start_offset
        if self.preserve_d_profile_at_heel:
            return 0.0
        if position >= heel_flat_start:
            return 1.0
        if self.heel_drawn is not None:
            return self.heel_drawn.share(position, lateral)
        if self.heel_transition_length <= 0.0:
            return 0.0
        transition_start = (
            heel_flat_start
            - self.heel_transition_length
            - self.heel_root_center_extension * center_weight
        )
        if position <= transition_start:
            return 0.0
        fraction = (position - transition_start) / (heel_flat_start - transition_start)
        return self._smootherstep(fraction)

    @staticmethod
    def _smoothstep(fraction: float) -> float:
        """Return cubic interpolation with zero slope at both ends."""
        return fraction * fraction * (3.0 - 2.0 * fraction)

    @staticmethod
    def _smootherstep(fraction: float) -> float:
        """Return quintic interpolation with zero first and second slopes."""
        return fraction**3 * (fraction * (fraction * 6.0 - 15.0) + 10.0)

    @staticmethod
    def _hermite_value(
        fraction: float,
        start_value: float,
        end_value: float,
        start_tangent: float,
        end_tangent: float,
    ) -> float:
        """Return cubic Hermite interpolation with controlled end tangents."""
        squared = fraction * fraction
        cubed = squared * fraction
        return (
            (2.0 * cubed - 3.0 * squared + 1.0) * start_value
            + (cubed - 2.0 * squared + fraction) * start_tangent
            + (-2.0 * cubed + 3.0 * squared) * end_value
            + (cubed - squared) * end_tangent
        )

    def station_positions_reference(self, fret_number: int) -> float:
        """Return where fret ``fret_number`` of a 12-per-octave neck lies.

        The neck's carving is set at its 1st and 12th frets' places, a
        semitone and the octave up: a microtonal neck's frets fall
        elsewhere, the places stay.
        """
        return FretCalculator.calculate(
            self.neck_outline.scale_length,
            fret_number,
        )[-1].distance_from_nut

    @staticmethod
    def _interpolate_value(
        position: float,
        start_position: float,
        end_position: float,
        start_value: float,
        end_value: float,
    ) -> float:
        """Linearly interpolate a value between longitudinal references."""
        fraction = (position - start_position) / (end_position - start_position)
        return start_value + (end_value - start_value) * fraction


def straight_span(
    nut_transition_length: float,
    nut_volute_depth: float,
    root_drawn: BackTransition | None,
    heel_flat_start: float,
    heel_transition_length: float,
    heel_root_center_extension: float,
    heel_drawn: BackTransition | None,
) -> tuple[float, float]:
    """Return where a neck's back is its own rounded profile right across.

    The neck's straight part, as ``NeckBackSurface`` shapes it from the
    same values, between the headstock's root and the heel's lead-in.

    Args:
        nut_transition_length: How far onto the neck the smooth root's
            depth, and any volute, run out.
        nut_volute_depth: The volute's depth: under a drawn root it runs
            out ``nut_transition_length`` onto the neck too.
        root_drawn: The headstock's root drawn, or ``None``.
        heel_flat_start: Where the heel's flat block begins.
        heel_transition_length: The smooth lead-in's length before it.
        heel_root_center_extension: How much further toward the nut the
            smooth lead-in starts down the middle.
        heel_drawn: The heel's transition drawn, or ``None``.

    Returns:
        ``(start, end)`` from the nut toward the heel: where the root's
        rounding ends (a drawn root's neck line where it reaches furthest
        onto the neck) and where the heel's begins (a drawn heel's where
        it reaches furthest toward the nut).
    """
    start = nut_transition_length
    if root_drawn is not None:
        reach = max(point.x for point in root_drawn.neck)
        start = max(reach, nut_transition_length) if nut_volute_depth else reach
    end = (
        heel_flat_start - heel_transition_length - heel_root_center_extension
        if heel_drawn is None
        else min(point.x for point in heel_drawn.neck)
    )
    return start, end
