"""Generate deterministic Python scripts for execution inside FreeCAD."""

from __future__ import annotations

import json
import math
import re
import string
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

from ...geometry.body import (
    BodySolid,
    CarvedTop,
    Cavity,
    Engraving,
    NeckThrough,
    ScoopedGrooves,
)
from ...geometry.body.carve import CELL
from ...geometry.fretboard import (
    FretboardScallops,
    FretboardSurface,
    FretLayout,
    InlayLayout,
)
from ...geometry.neck import (
    CarbonRods,
    HeadstockSolid,
    LockingNut,
    NeckBackSurface,
    NeckOutline,
    NutSlotJig,
    TrussRodChannel,
    TunerLayout,
    VintageTrussRod,
    Volute,
    side_share,
)
from ...geometry.neck.back_transition import BackTransition
from ...geometry.neck.outline import heel_end_curve
from ...geometry.neck.truss_rod import TrussRodBore
from ...geometry.primitives import Point2D, Point3D, point_in_polygon
from ...presets import Prototype001Geometry
from .exceptions import FreeCADBackendError

_VALID_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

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

TRANSITION_CUT_SAMPLES = 12
"""Points along the Stratocaster-style seat-to-face transition in the face cut."""

FACE_CUT_SEAT_DROP = 0.05
"""How far below the nut's seat the face cut starts at the seat's end, in
mm, easing back up to the transition's own line along it. The transition
leaves the seat level, so a cutter starting on the seat itself only
touches the loft's flat top there, and FreeCAD's boolean then skipped the
whole transition, leaving the loft's own rough step behind the seat; a
cutter crossing the top cuts clean."""

TRUSS_ROD_POCKET_PIECE_LENGTH = 5.0
"""Longest box a truss-rod nut pocket or trough is cut with (mm)."""

VINTAGE_ROD_CUT_BELOW = 60.0
"""How far below the glue face a vintage rod's channel is cut from, in mm:
past any neck's back."""

VINTAGE_ROD_STEP = 5.0
"""Longest step along a vintage rod's curved channel, in mm."""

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

TIP_CUT_CLEARANCE = 0.3
"""How far inside the lofted headstock's side a shaped tip's cut crosses
it, in mm. The tip leaves each corner along that side, and a cut grazing
the side fails in FreeCAD's boolean (leaving the loft's square end); the
sliver it leaves by the corner is no thicker than this."""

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


@dataclass(frozen=True, slots=True)
class FreeCADScriptExporter:
    """Render loft-ready geometry as a standalone FreeCAD Python script.

    The exporter itself has no FreeCAD dependency. Generated scripts import
    ``FreeCAD`` and ``Part`` only when executed inside FreeCAD.
    """

    def render_neck_back(
        self,
        surface: NeckBackSurface,
        document_name: str = "CNCguitarwizard",
        object_name: str = "NeckBack",
        fcstd_path: Path | None = None,
        step_path: Path | None = None,
    ) -> str:
        """Return a FreeCAD script that lofts the neck-back solid.

        Args:
            surface: Backend-independent neck-back surface.
            document_name: FreeCAD document identifier.
            object_name: FreeCAD object identifier.
            fcstd_path: Optional destination for the FreeCAD document.
            step_path: Optional destination for the STEP model.

        Returns:
            Standalone Python source for execution inside FreeCAD.
        """
        rows = tuple(self._close_neck_row(row) for row in surface.mesh.rows)
        return self._render_loft_script(
            rows,
            document_name,
            object_name,
            fcstd_path,
            step_path,
        )

    def render_prototype001(
        self,
        geometry: Prototype001Geometry,
        join_headstock_to_neck: bool = True,
        hide_headstock: bool = False,
        fcstd_path: Path | None = None,
        step_path: Path | None = None,
        tray_tool_radius: float = 0.0,
        parameter_table: Sequence[Sequence[str]] = (),
    ) -> str:
        """Return a complete FreeCAD script from one Prototype001 model.

        Args:
            geometry: Fully built Prototype001 geometry bundle.
            join_headstock_to_neck: Fuse headstock and neck for manufacturing.
            hide_headstock: Keep the headstock as a separate, hidden document
                object out of the inspection build while retaining the outer
                D-profile construction guides.
            fcstd_path: Optional destination for the FreeCAD document.
            step_path: Optional destination for the combined STEP export.
            tray_tool_radius: The body's main cutter's radius: an epoxy
                tray is cut only where that cutter reaches, a gap in it
                narrower than the cutter left as wood (as the G-code
                leaves it); 0 cuts the whole tray.
            parameter_table: The design's parameter sheet as rows of text
                (``ParameterSheet.as_table``), written into the model's
                ``Parameters`` spreadsheet; empty for none.

        Returns:
            Standalone Python source for execution inside FreeCAD.
        """
        return self.render_neck_assembly(
            geometry.neck_surface,
            geometry.fretboard_surface,
            truss_rod_channel=geometry.truss_rod_channel,
            headstock=geometry.headstock,
            tuner_layout=geometry.tuner_layout,
            tuner_chamfer_depth=geometry.tuner_chamfer_depth,
            joint_fillet_radius=geometry.joint_fillet_radius,
            # Prototype001 bakes the volute into NeckBackSurface.  Passing a
            # swell here would create a second, overlapping root loft and may
            # force FreeCAD to fall back to a compound rather than one solid.
            headstock_root_swell=0.0,
            nut_end_u_trim_depth=geometry.nut_end_u_trim_depth,
            nut_end_u_side_fillet_radius=(geometry.nut_end_u_side_fillet_radius),
            headstock_outer_d_profile_guide_extension=(
                geometry.headstock_outer_d_profile_guide_extension
            ),
            heel_nose_radius=geometry.heel_nose_radius,
            heel_block_start_offset=geometry.heel_block_start_offset,
            join_headstock_to_neck=(join_headstock_to_neck and not hide_headstock),
            hide_headstock=hide_headstock,
            fret_layout=geometry.fret_layout,
            fret_slot_width=geometry.fret_slot_width,
            fret_slot_depth=geometry.fret_slot_depth,
            inlay_layout=geometry.inlay_layout,
            nut_corner_radius=geometry.fret_layout.fretboard.nut_corner_radius,
            locking_nut=geometry.locking_nut,
            body=geometry.body,
            neck_through=geometry.neck_through,
            carbon_rods=geometry.carbon_rods,
            nut_jig=geometry.nut_jig,
            vintage_truss_rod=geometry.vintage_truss_rod,
            fretboard_binding_width=geometry.fretboard_binding_width,
            headstock_engraving=geometry.headstock_engraving,
            neck_tilt=geometry.neck_tilt,
            fcstd_path=fcstd_path,
            step_path=step_path,
            tray_tool_radius=tray_tool_radius,
            fretboard_scallops=geometry.fretboard_scallops,
            volute=geometry.volute,
            fretboard_one_piece=geometry.fretboard_one_piece,
            parameter_table=parameter_table,
        )

    def render_fretboard(
        self,
        surface: FretboardSurface,
        document_name: str = "CNCguitarwizard",
        object_name: str = "Fretboard",
        fcstd_path: Path | None = None,
        step_path: Path | None = None,
    ) -> str:
        """Return a FreeCAD script that lofts the fretboard solid.

        Args:
            surface: Backend-independent fretboard playing surface.
            document_name: FreeCAD document identifier.
            object_name: FreeCAD object identifier.
            fcstd_path: Optional destination for the FreeCAD document.
            step_path: Optional destination for the STEP model.

        Returns:
            Standalone Python source for execution inside FreeCAD.
        """
        rows = tuple(self._close_fretboard_row(row) for row in surface.mesh.rows)
        return self._render_loft_script(
            rows,
            document_name,
            object_name,
            fcstd_path,
            step_path,
        )

    def render_neck_assembly(
        self,
        neck_surface: NeckBackSurface,
        fretboard_surface: FretboardSurface,
        document_name: str = "CNCguitarwizard",
        neck_object_name: str = "NeckBack",
        fretboard_object_name: str = "Fretboard",
        headstock_object_name: str = "Headstock",
        truss_rod_channel: TrussRodChannel | None = None,
        headstock: HeadstockSolid | None = None,
        tuner_layout: TunerLayout | None = None,
        tuner_chamfer_depth: float = 0.2,
        joint_fillet_radius: float = 0.0,
        headstock_root_swell: float = 0.0,
        nut_end_u_trim_depth: float = 0.0,
        nut_end_u_side_fillet_radius: float = 0.0,
        headstock_outer_d_profile_guide_extension: float = 0.0,
        heel_nose_radius: float = 0.0,
        heel_block_start_offset: float | None = None,
        join_headstock_to_neck: bool = False,
        hide_headstock: bool = False,
        fret_layout: FretLayout | None = None,
        fret_slot_width: float = 0.6,
        fret_slot_depth: float = 2.7,
        inlay_layout: InlayLayout | None = None,
        nut_corner_radius: float = 8.0,
        locking_nut: LockingNut | None = None,
        body: BodySolid | None = None,
        body_object_name: str = "Body",
        neck_through: NeckThrough | None = None,
        carbon_rods: CarbonRods | None = None,
        nut_jig: NutSlotJig | None = None,
        vintage_truss_rod: VintageTrussRod | None = None,
        fretboard_binding_width: float = 0.0,
        headstock_engraving: Engraving | None = None,
        neck_tilt: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0),
        fcstd_path: Path | None = None,
        step_path: Path | None = None,
        tray_tool_radius: float = 0.0,
        fretboard_scallops: FretboardScallops | None = None,
        volute: Volute | None = None,
        fretboard_one_piece: bool = False,
        parameter_table: Sequence[Sequence[str]] = (),
    ) -> str:
        """Return a FreeCAD script containing neck and fretboard solids.

        The two solids remain separate document objects so their fit and
        manufacturing geometry can be inspected independently.

        Args:
            neck_surface: Backend-independent neck-back surface.
            fretboard_surface: Backend-independent fretboard surface.
            document_name: FreeCAD document identifier.
            neck_object_name: FreeCAD identifier for the neck object.
            fretboard_object_name: FreeCAD identifier for the fretboard.
            headstock_object_name: FreeCAD identifier for the headstock.
            truss_rod_channel: Optional rectangular channel cut from the neck.
            headstock: Optional angled headstock solid.
            tuner_layout: Optional six-hole layout cut through the headstock.
            tuner_chamfer_depth: Depth of the 45-degree top-edge chamfer.
            joint_fillet_radius: Radius for lateral heel and headstock joints.
            headstock_root_swell: Extra depth of the long, continuous
                headstock-to-neck root surface. Zero retains a plain join.
            nut_end_u_trim_depth: Maximum heelward depth of the U-shaped
                neck-end boundary. The outer corners remain at the nut line.
            nut_end_u_side_fillet_radius: Radius of the two vertical
                cylinder-side fillets at the nut-end U trim. The central U
                arc remains unchanged.
            headstock_outer_d_profile_guide_extension: Construction-only
                extension of the two outer D-profile guide lines onto the
                headstock back. It does not alter the solid or the nut seat.
            heel_nose_radius: Radius of the convex heel-block front.
            heel_block_start_offset: Distance from the final fret to the
                straight mounting block. A value greater than the surface
                flat-start offset creates a positive fusion overlap.
            join_headstock_to_neck: Fuse headstock and neck into one wood solid.
            hide_headstock: Omit the headstock solid from an inspection build
                while retaining its construction-guide references. Requires a
                non-joined headstock.
            fret_layout: Optional bounded fret slots cut into the fretboard.
            fret_slot_width: Width of each fret slot in millimetres.
            fret_slot_depth: Vertical slot depth below the playing surface.
            inlay_layout: Optional barbed-wire position markers cut into
                the fretboard surface.
            nut_corner_radius: Radius of the two nut-end corner fillets.
            body: Optional solid-body slab with its own routed cavities.
            body_object_name: FreeCAD identifier for the body object.
            fcstd_path: Optional destination for the FreeCAD document.
            step_path: Optional destination for the combined STEP export.
            tray_tool_radius: The cutter's radius an epoxy tray is cut with
                (see ``_render_body``); 0 cuts the whole tray.
            fretboard_scallops: The playing surface hollowed between the
                frets, lofted through its own rows (and the binding with
                it), or ``None``.
            volute: The volute carved into the headstock's back behind the
                nut, lofted with the neck and headstock (``_with_volute``),
                or ``None``.
            fretboard_one_piece: The fretboard cut from the neck's own
                wood: the finished board fused into the neck, one solid
                (``Neck``), and no fretboard object of its own.
            parameter_table: Rows of text for the ``Parameters``
                spreadsheet (see ``_render_parameter_sheet``); empty for
                none.

        Returns:
            Standalone Python source for execution inside FreeCAD.
        """
        self._validate_identifier(document_name, "document")
        self._validate_identifier(neck_object_name, "neck object")
        self._validate_identifier(fretboard_object_name, "fretboard object")
        self._validate_identifier(headstock_object_name, "headstock object")
        self._validate_identifier(body_object_name, "body object")
        if neck_object_name == fretboard_object_name:
            raise FreeCADBackendError(
                "Neck and fretboard object names must be different."
            )
        object_names = (neck_object_name, fretboard_object_name)
        if body is not None and body_object_name in object_names:
            raise FreeCADBackendError(
                "Body object name must differ from other assembly objects."
            )
        if headstock is not None and headstock_object_name in object_names:
            raise FreeCADBackendError(
                "Headstock object name must differ from other assembly objects."
            )
        self._validate_output_path(fcstd_path, {".fcstd"}, "FreeCAD")
        self._validate_output_path(step_path, {".step", ".stp"}, "STEP")
        self._validate_truss_rod_channel(neck_surface, truss_rod_channel)
        self._validate_tuner_layout(
            headstock,
            tuner_layout,
            tuner_chamfer_depth,
        )
        if (
            not math.isfinite(joint_fillet_radius)
            or joint_fillet_radius < 0.0
            or joint_fillet_radius > neck_surface.final_fret_thickness / 2.0
        ):
            raise FreeCADBackendError(
                "Joint fillet radius must be finite, non-negative, and no "
                "greater than half the heel thickness."
            )
        if (
            not math.isfinite(headstock_root_swell)
            or headstock_root_swell < 0.0
            or headstock_root_swell > 3.0
        ):
            raise FreeCADBackendError(
                "Headstock root swell must be finite and between 0 and 3 mm."
            )
        if (
            not math.isfinite(nut_end_u_trim_depth)
            or not 0.0 <= nut_end_u_trim_depth <= 30.0
        ):
            raise FreeCADBackendError(
                "Nut-end U trim depth must be finite and between 0 and 30 mm."
            )
        if (
            not math.isfinite(nut_end_u_side_fillet_radius)
            or not 0.0 <= nut_end_u_side_fillet_radius <= 2.0
        ):
            raise FreeCADBackendError(
                "Nut-end U side fillet radius must be finite and between 0 and 2 mm."
            )
        if (
            not math.isfinite(heel_nose_radius)
            or heel_nose_radius < 0.0
            or heel_nose_radius > neck_surface.final_fret_thickness / 2.0
        ):
            raise FreeCADBackendError(
                "Heel nose radius must be finite, non-negative, and no "
                "greater than half the heel thickness."
            )
        if (
            not math.isfinite(headstock_outer_d_profile_guide_extension)
            or headstock_outer_d_profile_guide_extension < 0.0
        ):
            raise FreeCADBackendError(
                "Outer D-profile guide extension must be finite and non-negative."
            )
        block_start_offset = (
            neck_surface.heel_flat_start_offset
            if heel_block_start_offset is None
            else heel_block_start_offset
        )
        if (
            not math.isfinite(block_start_offset)
            or block_start_offset < 0.0
            or block_start_offset
            > (
                neck_surface.heel_flat_start_offset
                + neck_surface.heel_transition_length
            )
        ):
            raise FreeCADBackendError(
                "Heel block start offset must be finite, non-negative, and "
                "must not extend beyond the heel transition."
            )
        if heel_nose_radius > 0.0 and not math.isclose(
            block_start_offset - neck_surface.heel_flat_start_offset,
            heel_nose_radius,
        ):
            raise FreeCADBackendError(
                "The heel-block overlap must equal the heel nose radius when "
                "the legacy heel nose is enabled."
            )
        self._validate_headstock_join(
            neck_surface,
            headstock,
            join_headstock_to_neck,
        )
        if hide_headstock and join_headstock_to_neck:
            raise FreeCADBackendError(
                "A headstock can be hidden only when it is not joined to the neck."
            )
        self._validate_fret_slots(
            fretboard_surface,
            fret_layout,
            fret_slot_width,
            fret_slot_depth,
        )
        self._validate_inlay_layout(fretboard_surface, inlay_layout)
        if (
            not math.isfinite(nut_corner_radius)
            or nut_corner_radius < 0.0
            or nut_corner_radius > fretboard_surface.nut_width / 2.0
        ):
            raise FreeCADBackendError(
                "Nut corner radius must be finite, non-negative, and no "
                "greater than half the nut width."
            )

        headstock_joins_neck_loft = (
            join_headstock_to_neck
            and headstock is not None
            and neck_surface.nut_root_side_extension > 0.0
        )
        neck_rows = self.neck_loft_rows(
            neck_surface,
            headstock if headstock_joins_neck_loft else None,
            joint_fillet_radius,
            volute,
        )
        heel_transition_x = (
            neck_surface.neck_outline.last_fret_position
            - neck_surface.heel_flat_start_offset
        )
        # Scalloped, the board is lofted through the hollowed rows (more of
        # them, between the frets); the slots still follow the fret rows.
        surface_rows = (
            fretboard_scallops.rows()
            if fretboard_scallops is not None
            else fretboard_surface.mesh.rows
        )
        fretboard_rows = tuple(
            self._points_apart(self._close_fretboard_row(row)) for row in surface_rows
        )
        # A zero fret's slot is cut on the nut-end row too.
        zero_fret = fret_layout is not None and fret_layout.zero_fret_slot is not None
        fret_surface_rows = fretboard_surface.mesh.rows[
            (0 if zero_fret else 1) : fretboard_surface.fret_count + 1
        ]
        # Blind slots stop short of the board's edges: their rows with them.
        if fret_layout is not None and fret_layout.slot_end_inset > 0.0:
            fret_surface_rows = tuple(
                _trimmed_row(row, fret_layout.slot_end_inset)
                for row in fret_surface_rows
            )
        export_feature_names = [
            "neck_feature",
            *(() if fretboard_one_piece else ("fretboard_feature",)),
        ]
        if carbon_rods is not None:
            export_feature_names.append("carbon_rods_feature")
        if headstock is not None and not join_headstock_to_neck and not hide_headstock:
            export_feature_names.append("headstock_feature")
        if fretboard_binding_width > 0.0:
            export_feature_names.append("fretboard_binding_feature")
        if vintage_truss_rod is not None:
            export_feature_names += [
                "truss_rod_strip_feature",
                *(("truss_rod_plug_feature",) if vintage_truss_rod.has_plug else ()),
            ]
        if body is not None and neck_through is not None:
            export_feature_names += ["neck_block_feature"]
            export_feature_names += [
                f"{name.lower()}_feature" for name in _wing_sides(neck_through)
            ]
        elif body is not None:
            export_feature_names.append("body_feature")
            if body.cap_thickness > 0.0:
                export_feature_names.append("cap_feature")
        export_features = "[" + ", ".join(export_feature_names) + "]"
        output_commands = self._render_output_commands(
            fcstd_path,
            step_path,
            export_features,
        )
        truss_rod_source = self._render_truss_rod_cut(
            truss_rod_channel
        ) + self._render_carbon_rod_cut(carbon_rods)
        # The U trim reshapes the boundary at headstock_root_start_position
        # under the assumption that it is a genuine edge of neck_shape's own
        # material — true when there is no headstock-root transition, but
        # not any more once that transition's rows are spliced directly
        # into this same loft (see above): "the boundary" is now just an
        # arbitrary interior point of one continuous surface that already
        # continues smoothly into the headstock, and cutting a U-shaped
        # scoop through it there tears a real hole through the transition.
        nut_end_u_trim_source = (
            ""
            if headstock_joins_neck_loft
            else self._render_nut_end_u_trim(
                neck_surface,
                nut_end_u_trim_depth,
                nut_end_u_side_fillet_radius,
            )
        )
        fret_slot_source = self._render_fret_slot_cut(
            fret_layout,
            fret_slot_width,
            fret_slot_depth,
        )
        inlay_source = self._render_inlay_cuts(inlay_layout)
        locking_nut_shelf_source = self._render_locking_nut_shelf(locking_nut)
        locking_nut_screw_source = self._render_locking_nut_screws(locking_nut)
        body_source = self._render_body(
            body, body_object_name, neck_through, tray_tool_radius
        )
        if body_source and neck_through is not None:
            # The block runs on under the neck, one piece of wood with it:
            # the rods' routes go on into it.
            block_routes = self._render_truss_rod_cut(
                truss_rod_channel, "neck_block_shape"
            ) + self._render_carbon_rod_cut(carbon_rods, "neck_block_shape")
            if block_routes:
                body_source += (
                    "neck_block_shape = neck_block_feature.Shape\n"
                    f"{block_routes}"
                    "neck_block_feature.Shape = neck_block_shape\n"
                )
        # A round heel end cuts the neck, the fretboard and its binding
        # back to it.
        heel_trim_source = self._render_heel_end_trim(neck_surface.neck_outline)
        board_trim_source = (
            "fretboard_shape = require_shape(\n"
            "    fretboard_shape.cut(heel_end_trim), 'round heel end on the board'\n"
            ")\n"
            if heel_trim_source
            else ""
        )
        if truss_rod_channel is not None and truss_rod_channel.wheel_in_neck:
            # The spoke wheel's recess, through the board.
            opening = _spoke_wheel_opening(truss_rod_channel)
            front, side = opening[0].x, opening[0].y
            board_trim_source += (
                "fretboard_shape = require_shape(\n"
                "    fretboard_shape.cut(Part.makeBox(\n"
                f"        {opening[1].x - front!r}, {-2.0 * side!r}, 60.0,\n"
                f"        App.Vector({front!r}, {side!r}, -30.0),\n"
                "    )),\n"
                "    'spoke wheel recess in the board',\n"
                ")\n"
            )
        binding_source = self._render_fretboard_binding(
            surface_rows, fretboard_binding_width, fretboard_object_name
        )
        if binding_source and heel_trim_source:
            binding_source += (
                "fretboard_binding_feature.Shape = "
                "fretboard_binding_feature.Shape.cut(heel_end_trim)\n"
            )
        binding_source += self._render_headstock_lettering(
            headstock, headstock_engraving
        )
        serialized_fret_rows = (
            f"FRET_SURFACE_ROWS = {self._serialize_rows(fret_surface_rows)}\n"
            if fret_layout is not None
            else ""
        )
        headstock_source = self._render_headstock(
            headstock,
            neck_surface,
            headstock_object_name,
            tuner_layout,
            tuner_chamfer_depth,
            joint_fillet_radius,
            headstock_root_swell,
            join_headstock_to_neck,
            headstock_outer_d_profile_guide_extension,
            include_headstock=not hide_headstock,
        )

        return (
            '"""Generated by CNCguitarwizard. Do not edit manually."""\n\n'
            "import math\n\n"
            "import FreeCAD as App\n"
            "import Part\n\n"
            f"NECK_SECTION_POINTS = {self._serialize_rows(neck_rows)}\n"
            "FRETBOARD_SECTION_POINTS = "
            f"{self._serialize_rows(fretboard_rows)}\n"
            f"{serialized_fret_rows}\n"
            "def flattened(vectors):\n"
            '    """Return a section\'s points put back onto its own plane.\n\n'
            "    The coordinates are rounded to SERIAL_DECIMALS; a leaning\n"
            "    section (slanted or fanned frets) comes out a hair off its\n"
            "    plane, which leaves a loft invalid and fails a face. The\n"
            "    plane's normal is Newell's, through the points' centroid.\n"
            '    """\n'
            "    normal = App.Vector(0.0, 0.0, 0.0)\n"
            "    for a, b in zip(vectors, vectors[1:] + vectors[:1]):\n"
            "        normal.x += (a.y - b.y) * (a.z + b.z)\n"
            "        normal.y += (a.z - b.z) * (a.x + b.x)\n"
            "        normal.z += (a.x - b.x) * (a.y + b.y)\n"
            "    if normal.Length == 0.0:\n"
            "        return vectors\n"
            "    normal.normalize()\n"
            "    centre = App.Vector(0.0, 0.0, 0.0)\n"
            "    for vector in vectors:\n"
            "        centre += vector\n"
            "    centre = centre * (1.0 / len(vectors))\n"
            "    return [v - normal * (v - centre).dot(normal) for v in vectors]\n\n"
            "def make_loft(section_points):\n"
            '    """Create a solid loft from closed XYZ sections."""\n'
            "    sections = []\n"
            "    for points in section_points:\n"
            "        vectors = flattened([App.Vector(*point) for point in points])\n"
            "        vectors.append(vectors[0])\n"
            "        sections.append(Part.makePolygon(vectors))\n"
            "    shape = Part.makeLoft(sections, True, False, False)\n"
            '    return require_shape(shape, "loft")\n\n'
            "def require_shape(shape, operation):\n"
            '    """Reject null or invalid FreeCAD operation results."""\n'
            "    if shape.isNull():\n"
            '        raise RuntimeError(f"{operation} produced a null shape")\n'
            "    if not shape.isValid():\n"
            '        raise RuntimeError(f"{operation} produced an invalid shape")\n'
            "    return shape\n\n"
            "def slab_outside(face, outer_box, z_bottom, height):\n"
            '    """Return everything outside a flat face (at Z 0), 20 mm round\n'
            "    outer_box, between z_bottom and height above it. FreeCAD's cut\n"
            "    can leave the slab whole round a long outline with sharp\n"
            "    points (a V's): a little fuzz is tried then, and a cut kept\n"
            '    only when it took the face\'s prism out."""\n'
            "    slab = Part.makeBox(\n"
            "        outer_box.XLength + 40.0, outer_box.YLength + 40.0, height,\n"
            "        App.Vector(\n"
            "            outer_box.XMin - 20.0, outer_box.YMin - 20.0, z_bottom\n"
            "        ),\n"
            "    )\n"
            "    inner = face.copy()\n"
            "    inner.translate(App.Vector(0.0, 0.0, z_bottom - 0.01))\n"
            "    prism = inner.extrude(App.Vector(0.0, 0.0, height + 0.02))\n"
            "    taken = face.Area * height\n"
            "    for fuzz in (0.0, 0.001, 0.01):\n"
            "        ring = slab.cut(prism, fuzz)\n"
            "        if ring.isNull() or not ring.isValid():\n"
            "            continue\n"
            "        if abs(slab.Volume - ring.Volume - taken) < 0.01 * taken:\n"
            "            return ring\n"
            '    raise RuntimeError("the slab round an outline could not be cut")\n\n'
            "HIDDEN_WHILE_BUILT = []\n\n"
            "def hidden_while_built(feature):\n"
            '    """Hide a feature in FreeCAD\'s window while the script still\n'
            "    changes its shape, so it is drawn once, finished (headless, there\n"
            '    is nothing to draw)."""\n'
            "    if App.GuiUp:\n"
            "        feature.ViewObject.Visibility = False\n"
            "        HIDDEN_WHILE_BUILT.append(feature)\n"
            "    return feature\n\n"
            "def side_joint_edges(shape, joint_x, minimum_abs_y, x_tolerance):\n"
            '    """Return lateral edges local to one solid joint."""\n'
            "    return [\n"
            "        edge\n"
            "        for edge in shape.Edges\n"
            "        if any(\n"
            "            abs(vertex.Point.y) >= minimum_abs_y\n"
            "            for vertex in edge.Vertexes\n"
            "        )\n"
            "        and edge.BoundBox.XMin >= joint_x - x_tolerance\n"
            "        and edge.BoundBox.XMax <= joint_x + x_tolerance\n"
            "    ]\n\n"
            "def extrusion_side_edges(\n"
            "    shape, vx, vy, vz, angle_tolerance_deg, max_x=None\n"
            "):\n"
            '    """Return edges running parallel to an extrusion vector.\n\n'
            "    ``max_x``, when given, excludes any edge that reaches\n"
            "    above it — used to keep a joint boundary sharp (unfilleted)\n"
            "    while still rounding the rest of the same run of edges.\n"
            '    """\n'
            "    length = math.sqrt(vx * vx + vy * vy + vz * vz)\n"
            "    ux, uy, uz = vx / length, vy / length, vz / length\n"
            "    cos_tolerance = math.cos(math.radians(angle_tolerance_deg))\n"
            "    edges = []\n"
            "    for edge in shape.Edges:\n"
            "        if max_x is not None and edge.BoundBox.XMax > max_x:\n"
            "            continue\n"
            "        p0 = edge.Vertexes[0].Point\n"
            "        p1 = edge.Vertexes[-1].Point\n"
            "        dx, dy, dz = p1.x - p0.x, p1.y - p0.y, p1.z - p0.z\n"
            "        edge_length = math.sqrt(dx * dx + dy * dy + dz * dz)\n"
            "        if edge_length < 1e-6:\n"
            "            continue\n"
            "        cos_angle = abs(\n"
            "            (dx * ux + dy * uy + dz * uz) / edge_length\n"
            "        )\n"
            "        if cos_angle >= cos_tolerance:\n"
            "            edges.append(edge)\n"
            "    return edges\n\n"
            "def nut_corner_edges(\n"
            "    shape, nut_x, nut_half_width, x_tolerance, slope=0.0\n"
            "):\n"
            '    """Return the two vertical edges at the nut corners.\n\n'
            "    With slanted frets the nut end runs along X by `slope` per\n"
            '    unit of Y."""\n'
            "    return [\n"
            "        edge\n"
            "        for edge in shape.Edges\n"
            "        if edge.BoundBox.XMin\n"
            "        >= nut_x + slope * edge.BoundBox.Center.y - x_tolerance\n"
            "        and edge.BoundBox.XMax\n"
            "        <= nut_x + slope * edge.BoundBox.Center.y + x_tolerance\n"
            "        and edge.BoundBox.ZLength > x_tolerance\n"
            "        and max(\n"
            "            abs(edge.BoundBox.YMin),\n"
            "            abs(edge.BoundBox.YMax),\n"
            "        ) >= nut_half_width - x_tolerance\n"
            "    ]\n\n"
            "def fillet_stayed_within_bounds(shape, candidate, radius):\n"
            '    """Reject a fillet that grew the bounding box.\n\n'
            "    Rounding off a corner only ever removes material — the\n"
            "    result should always fit inside the original shape's own\n"
            "    bounding box, widened by a small margin for numerical\n"
            "    noise. FreeCAD's own fillet has been observed to instead\n"
            "    bulge its blend surface out past the original envelope on\n"
            "    a tight corner, leaving a real, disconnected sliver of\n"
            "    stray geometry that isValid() does not catch (it is still\n"
            "    a technically well-formed face, just one that should not\n"
            "    be there). A fillet radius has no business explaining a\n"
            "    multi-millimetre bbox change in a dimension it is not\n"
            "    even rounding along, so the margin only needs to absorb\n"
            "    genuine floating-point slack, not the radius itself.\n"
            '    """\n'
            "    margin = 0.05\n"
            "    base = shape.BoundBox\n"
            "    box = candidate.BoundBox\n"
            "    return (\n"
            "        box.XMin >= base.XMin - margin\n"
            "        and box.XMax <= base.XMax + margin\n"
            "        and box.YMin >= base.YMin - margin\n"
            "        and box.YMax <= base.YMax + margin\n"
            "        and box.ZMin >= base.ZMin - margin\n"
            "        and box.ZMax <= base.ZMax + margin\n"
            "    )\n\n"
            "def safe_fillet(shape, radius, edges, operation):\n"
            '    """Apply the largest valid radius without aborting the build."""\n'
            "    if radius <= 0.0 or not edges:\n"
            "        return shape\n"
            "    for factor in (1.0, 0.75, 0.5, 0.25):\n"
            "        attempted_radius = radius * factor\n"
            "        try:\n"
            "            candidate = shape.makeFillet(attempted_radius, edges)\n"
            "        except Exception as error:\n"
            "            print(\n"
            '                f"WARNING: {operation} radius "\n'
            '                f"{attempted_radius:.3f} mm failed: {error}"\n'
            "            )\n"
            "            continue\n"
            "        if (\n"
            "            not candidate.isNull()\n"
            "            and candidate.isValid()\n"
            "            and fillet_stayed_within_bounds(\n"
            "                shape, candidate, attempted_radius\n"
            "            )\n"
            "        ):\n"
            "            print(\n"
            '                f"{operation}: applied {attempted_radius:.3f} mm"\n'
            "            )\n"
            "            return candidate\n"
            "        print(\n"
            '            f"WARNING: {operation} radius "\n'
            '            f"{attempted_radius:.3f} mm grew the bounding box; "\n'
            '            "discarded"\n'
            "        )\n"
            '    print(f"WARNING: {operation} skipped; base transition retained")\n'
            "    return shape\n\n"
            "def preserves_base_shape(candidate, shapes):\n"
            '    """Reject a boolean result that has lost any input solid."""\n'
            "    expected_volume = max(shape.Volume for shape in shapes)\n"
            "    if candidate.Volume < expected_volume * 0.995:\n"
            "        return False\n"
            "    candidate_box = candidate.BoundBox\n"
            "    tolerance = 0.5\n"
            "    for shape in shapes:\n"
            "        shape_box = shape.BoundBox\n"
            "        if (\n"
            "            candidate_box.XMin > shape_box.XMin + tolerance\n"
            "            or candidate_box.XMax < shape_box.XMax - tolerance\n"
            "            or candidate_box.YMin > shape_box.YMin + tolerance\n"
            "            or candidate_box.YMax < shape_box.YMax - tolerance\n"
            "            or candidate_box.ZMin > shape_box.ZMin + tolerance\n"
            "            or candidate_box.ZMax < shape_box.ZMax - tolerance\n"
            "        ):\n"
            "            return False\n"
            "    return True\n\n"
            "def drop_negligible_solids(candidate, operation):\n"
            '    """Discard near-zero-volume sliver solids from a fuse.\n\n'
            "    A boolean fuse between two surfaces that meet only at a\n"
            "    tangent boundary can leave behind extra solids with volume\n"
            "    on the order of floating-point noise (fractions of a\n"
            "    cubic micrometre) — real topology, but no real material.\n"
            "    removeSplitter() does not clean these up because they are\n"
            "    not coincident with the main solid, only vanishingly\n"
            "    small. Keeping just the dominant solid turns that into\n"
            "    the single connected result it geometrically is; a\n"
            "    genuine missing pocket would instead show up as a large\n"
            "    volume shortfall, already caught by preserves_base_shape.\n"
            '    """\n'
            "    solids = candidate.Solids\n"
            "    if len(solids) <= 1:\n"
            "        return candidate\n"
            "    solids.sort(key=lambda solid: solid.Volume, reverse=True)\n"
            "    largest = solids[0]\n"
            "    negligible = 0.01\n"
            "    if all(solid.Volume < negligible for solid in solids[1:]):\n"
            "        print(\n"
            '            f"{operation}: dropped {len(solids) - 1} "\n'
            '            "negligible sliver solid(s) from the fuse"\n'
            "        )\n"
            "        return largest\n"
            "    print(\n"
            '        f"WARNING: {operation} produced {len(solids)} solids "\n'
            '        "and more than one is non-negligible; inspect the "\n'
            '        "root before CAM."\n'
            "    )\n"
            "    return candidate\n\n"
            "def fuse_or_compound(shapes, operation):\n"
            '    """Fuse solids, retaining the complete neck on failure."""\n'
            "    # Pairwise sequential fuse is preferred over multiFuse: on\n"
            "    # overlapping, nearly-tangent lofted surfaces multiFuse has\n"
            "    # been observed to return a shape that reports isValid()\n"
            "    # True yet is missing a local pocket of material at a seam,\n"
            "    # which a bounding-box/volume safety net cannot reliably\n"
            "    # detect.\n"
            "    sequential = shapes[0]\n"
            "    sequential_failed = False\n"
            "    for shape in shapes[1:]:\n"
            "        try:\n"
            "            sequential = sequential.fuse(shape).removeSplitter()\n"
            "        except Exception as error:\n"
            "            print(\n"
            '                "WARNING: "\n'
            '                f"{operation} sequential fuse failed: "\n'
            '                f"{error}"\n'
            "            )\n"
            "            sequential_failed = True\n"
            "            break\n"
            "        if sequential.isNull() or not sequential.isValid():\n"
            "            print(\n"
            '                "WARNING: "\n'
            '                f"{operation} sequential fuse produced an "\n'
            '                "invalid shape"\n'
            "            )\n"
            "            sequential_failed = True\n"
            "            break\n"
            "    candidate = None if sequential_failed else sequential\n"
            "    if (\n"
            "        candidate is not None\n"
            "        and not candidate.isNull()\n"
            "        and candidate.isValid()\n"
            "        and preserves_base_shape(candidate, shapes)\n"
            "    ):\n"
            "        return drop_negligible_solids(candidate, operation)\n"
            "    print(\n"
            '        f"WARNING: {operation} used a compound fallback; "\n'
            '        "inspect the root before CAM."\n'
            "    )\n"
            "    compound = Part.makeCompound(shapes)\n"
            '    return require_shape(compound, operation + " fallback")\n\n'
            f'document = App.newDocument("{document_name}")\n'
            "neck_shape = make_loft(NECK_SECTION_POINTS)\n"
            f"{nut_end_u_trim_source}"
            f"joint_fillet_radius = {joint_fillet_radius}\n"
            "if joint_fillet_radius > 0.0:\n"
            "    heel_transition_edges = side_joint_edges(\n"
            "        neck_shape,\n"
            f"        {heel_transition_x},\n"
            f"        {neck_surface.neck_outline.heel_width / 2.0 - 1.0},\n"
            "        2.0,\n"
            "    )\n"
            "    neck_shape = safe_fillet(\n"
            "        neck_shape,\n"
            "        joint_fillet_radius,\n"
            "        heel_transition_edges,\n"
            '        "heel-transition fillet",\n'
            "    )\n"
            f"{truss_rod_source}"
            f"{heel_trim_source}"
            "neck_feature = hidden_while_built(document.addObject("
            f'"Part::Feature", "{neck_object_name}"))\n'
            "neck_feature.Shape = neck_shape\n"
            f"{self._render_carbon_rods(carbon_rods)}"
            "fretboard_feature = document.addObject("
            f'"Part::Feature", "{fretboard_object_name}")\n'
            "fretboard_shape = make_loft(FRETBOARD_SECTION_POINTS)\n"
            f"nut_corner_radius = {nut_corner_radius}\n"
            "if nut_corner_radius > 0.0:\n"
            "    fretboard_nut_edges = nut_corner_edges(\n"
            "        fretboard_shape,\n"
            "        0.0,\n"
            f"        {fretboard_surface.nut_width / 2.0},\n"
            "        0.01,\n"
            f"        {fretboard_surface.skew.at(0.0)!r},\n"
            "    )\n"
            "    fretboard_shape = safe_fillet(\n"
            "        fretboard_shape,\n"
            "        nut_corner_radius,\n"
            "        fretboard_nut_edges,\n"
            '        "fretboard nut-corner fillet",\n'
            "    )\n"
            f"{board_trim_source}"
            f"{locking_nut_shelf_source}"
            f"{fret_slot_source}"
            f"{inlay_source}"
            "fretboard_feature.Shape = fretboard_shape\n"
            f"{binding_source}"
            f"{headstock_source}"
            f"{locking_nut_screw_source}"
            f"{self._render_vintage_truss_rod(vintage_truss_rod)}"
            f"{self._render_one_piece(fretboard_one_piece)}"
            f"{self._render_nut_jig(nut_jig)}"
            f"{self._render_neck_tilt(neck_tilt)}"
            f"{body_source}"
            "for feature in HIDDEN_WHILE_BUILT:\n"
            "    feature.ViewObject.Visibility = True\n"
            f"{self._render_parameter_sheet(parameter_table)}"
            "document.recompute()\n"
            f"{output_commands}"
        )

    @staticmethod
    def _render_parameter_sheet(table: Sequence[Sequence[str]]) -> str:
        """Return the ``Parameters`` spreadsheet holding the parameter sheet.

        Row by row from ``A1``, a cell a column (at most 26 columns): a
        value that reads as a number is a number, any other text stays
        text (FreeCAD's leading ``'``), an empty one is left empty. After
        the first (header) row, each row's second column names the cell
        of its third, so an expression can read
        ``Parameters.scale_length``; an empty value is not named, and a
        name FreeCAD does not take is skipped rather than failing the
        build. The sheet records the design: its cells drive no solid.
        It is made last, after the neck's tilt has turned every object
        then in the document.

        Args:
            table: The rows of text (``ParameterSheet.as_table``).

        Returns:
            The source, or ``""`` for an empty table.
        """
        if not table:
            return ""
        cells = {
            f"{string.ascii_uppercase[column]}{number}": _sheet_content(text)
            for number, row in enumerate(table, start=1)
            for column, text in enumerate(row)
            if text
        }
        aliases = {
            f"C{number}": row[1]
            for number, row in enumerate(table, start=1)
            if number > 1 and len(row) > 2 and row[2]
        }
        return (
            "# The design's parameter sheet: a record of it, driving no solid.\n"
            f"PARAMETER_CELLS = {json.dumps(cells)}\n"
            f"PARAMETER_ALIASES = {json.dumps(aliases)}\n"
            "parameter_sheet = document.addObject(\n"
            '    "Spreadsheet::Sheet", "Parameters"\n'
            ")\n"
            "for cell, content in PARAMETER_CELLS.items():\n"
            "    parameter_sheet.set(cell, content)\n"
            "for cell, alias in PARAMETER_ALIASES.items():\n"
            "    try:\n"
            "        parameter_sheet.setAlias(cell, alias)\n"
            "    except ValueError:\n"
            "        pass  # not a name FreeCAD takes; the value stays unnamed\n"
        )

    @staticmethod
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

    @staticmethod
    def _render_headstock_lettering(
        headstock: HeadstockSolid | None, lettering: Engraving | None
    ) -> str:
        """Return the headstock's engraving (its lettering, lines drawn there)
        drawn as lines on its face.

        Drawn, not cut: the grooves are left to the engraving program.
        """
        if headstock is None or lettering is None or not lettering.lines:
            return ""
        lines = [
            [
                (round(p.x, 3), round(p.y, 3), round(headstock.top_z(p.x, p.y), 3))
                for p in line
            ]
            for line in lettering.lines
        ]
        label = f"Headstock engraving ({lettering.depth:g} mm deep, drawn only)"
        return (
            "# The headstock's lettering, drawn on its face.\n"
            f"HEADSTOCK_LETTERING = {lines!r}\n"
            "headstock_lettering_feature = document.addObject(\n"
            '    "Part::Feature", "HeadstockLettering"\n'
            ")\n"
            "headstock_lettering_feature.Shape = Part.Compound([\n"
            "    Part.makePolygon([App.Vector(*point) for point in line])\n"
            "    for line in HEADSTOCK_LETTERING\n"
            "])\n"
            f"headstock_lettering_feature.Label = {label!r}\n"
        )

    @staticmethod
    def _render_heel_end_trim(outline: NeckOutline) -> str:
        """Return the prism a round heel end cuts the neck back to, and that
        cut ("" for a square end).

        It is what lies past the end (``heel_end_curve``) and beside the
        heel from where the end begins to round, through the whole neck's
        height; the fretboard and its binding are cut by it too. It lies
        ``HEEL_TRIM_SLACK`` out past the heel's sides, and its curve as far
        in from the neck's end, so its faces cross the neck's instead of
        touching them (where a boolean cut fails): a curve out past the end
        left slivers of the loft's flat end beside its apex, on which a
        later boolean there (a vintage truss rod's walnut strip) failed. A
        square end cuts only a board run on to it (``fretboard_to_heel_end``):
        all past it, the neck left as it is.
        """
        if outline.heel_end_radius == 0.0:
            if not outline.fretboard_to_heel_end:
                return ""
            end_x, far = outline.heel_end_position, 30.0
            half = outline.heel_width / 2.0 + far
            square = [
                (end_x, half),
                (end_x + far, half),
                (end_x + far, -half),
                (end_x, -half),
            ]
            return (
                "# The board run on to the heel's end: what lies past it cut off.\n"
                f"HEEL_END_TRIM_POINTS = {square!r}\n"
                "heel_end_trim = Part.Face(Part.makePolygon(\n"
                "    [App.Vector(x, y, -100.0) for x, y in HEEL_END_TRIM_POINTS]\n"
                "    + [App.Vector(*HEEL_END_TRIM_POINTS[0], -100.0)]\n"
                ")).extrude(App.Vector(0.0, 0.0, 200.0))\n"
            )
        end_x = outline.last_fret_position + outline.heel_length
        half = outline.heel_width / 2.0 + HEEL_TRIM_SLACK
        end = heel_end_curve(
            end_x - HEEL_TRIM_SLACK,
            half,
            outline.heel_end_radius,
            outline.heel_corner_radius,
        )
        start, far = end[0].x, 30.0
        points = [
            (start, half + far),
            (end_x + far, half + far),
            (end_x + far, -half - far),
            (start, -half - far),
            *((point.x, point.y) for point in end),
        ]
        return (
            "# The round heel end: what lies past it cut off the neck.\n"
            f"HEEL_END_TRIM_POINTS = {points!r}\n"
            "heel_end_trim = Part.Face(Part.makePolygon(\n"
            "    [App.Vector(x, y, -100.0) for x, y in HEEL_END_TRIM_POINTS]\n"
            "    + [App.Vector(*HEEL_END_TRIM_POINTS[0], -100.0)]\n"
            ")).extrude(App.Vector(0.0, 0.0, 200.0))\n"
            "neck_shape = require_shape(\n"
            "    neck_shape.cut(heel_end_trim), 'round heel end'\n"
            ")\n"
        )

    @staticmethod
    def _render_fretboard_binding(
        rows: Sequence[tuple[Point3D, ...]], width: float, fretboard_object_name: str
    ) -> str:
        """Return the binding strips glued along the fretboard's long edges.

        Each strip is ``width`` thick, outside the (narrowed) board's edge,
        and as tall as the board's edge along ``rows`` (the playing
        surface's, scalloped or not), from the nut to the board's end.
        """
        if width <= 0.0:
            return ""
        strips = []
        for end in (0, -1):
            sections = []
            for row in rows:
                edge = row[end]
                out = width if edge.y > 0.0 else -width
                sections.append(
                    [
                        (edge.x, edge.y, 0.0),
                        (edge.x, edge.y + out, 0.0),
                        (edge.x, edge.y + out, edge.z),
                        (edge.x, edge.y, edge.z),
                    ]
                )
            strips.append(sections)
        return (
            "# The fretboard's binding strips along its long edges.\n"
            f"FRETBOARD_BINDING_SECTIONS = {strips!r}\n"
            "fretboard_binding_feature = document.addObject(\n"
            f'    "Part::Feature", "{fretboard_object_name}Binding"\n'
            ")\n"
            "fretboard_binding_feature.Shape = Part.makeCompound(\n"
            "    [make_loft(strip) for strip in FRETBOARD_BINDING_SECTIONS]\n"
            ")\n"
        )

    @staticmethod
    def _render_locking_nut_shelf(locking_nut: LockingNut | None) -> str:
        """Return the fretboard's run on under a locking nut, at its shelf.

        Behind a slotted nut the board runs on at its own section instead:
        the nut-end section carried back the whole run, less the nut's
        slot and the slope down to the glue face at its end.
        """
        if locking_nut is None or not locking_nut.on_fretboard:
            return ""
        if not locking_nut.is_locking:
            return FreeCADScriptExporter._render_slotted_board(locking_nut)
        corners = ", ".join(
            f"App.Vector({point.x!r}, {point.y!r}, 0.0)"
            for point in locking_nut.seat_outline()
        )
        # Behind a zero fret the board runs on at its full section first,
        # under the zero fret, to the nut's front.
        zero_fret = (
            (
                "# The board runs on at full height under the zero fret.\n"
                "board_end = flattened(\n"
                "    [App.Vector(*point) for point in FRETBOARD_SECTION_POINTS[0]]\n"
                ")\n"
                "zero_fret_board = Part.Face(\n"
                "    Part.makePolygon(board_end + board_end[:1])\n"
                f").extrude(App.Vector({-locking_nut.spec.set_back!r}, 0.0, 0.0))\n"
                "fretboard_shape = require_shape(\n"
                "    fretboard_shape.fuse(zero_fret_board).removeSplitter(),\n"
                '    "board under the zero fret",\n'
                ")\n"
            )
            if locking_nut.zero_fret
            else ""
        )
        return zero_fret + (
            "# The fretboard runs on under the locking nut, down at its shelf.\n"
            f"locking_nut_corners = [{corners}]\n"
            "locking_nut_shelf = Part.Face(\n"
            "    Part.makePolygon(locking_nut_corners + locking_nut_corners[:1])\n"
            f").extrude(App.Vector(0.0, 0.0, {locking_nut.shelf_height!r}))\n"
            "fretboard_shape = require_shape(\n"
            "    fretboard_shape.fuse(locking_nut_shelf).removeSplitter(),\n"
            '    "locking nut shelf",\n'
            ")\n"
        )

    @staticmethod
    def _render_one_piece(one_piece: bool) -> str:
        """Return a one-piece neck's fretboard fused into it, one solid of
        the neck's wood, its fret slots and marker pockets cut as they were."""
        if not one_piece:
            return ""
        return (
            "# One piece: the board is the neck's own wood.\n"
            "neck_feature.Shape = require_shape(\n"
            "    neck_feature.Shape.fuse(fretboard_feature.Shape).removeSplitter(),\n"
            '    "one-piece neck",\n'
            ")\n"
            "neck_feature.Label = 'Neck (one piece with its fretboard)'\n"
            "document.removeObject(fretboard_feature.Name)\n"
        )

    @staticmethod
    def _render_neck_tilt(neck_tilt: tuple[float, float, float, float]) -> str:
        """Return the neck's (and everything on it) tilt back onto the body.

        Every object made so far belongs to the neck; it turns about the
        heel's underside at its end, its nut end going down, then rises as
        far as it stands proud of the top (its heel on a shallower pocket's
        floor).
        """
        angle, pivot_x, pivot_z, lift = neck_tilt
        if angle == 0.0 and lift == 0.0:
            return ""
        return (
            f"# The neck tilted back {angle:g} degrees about the heel's end and "
            f"raised {lift:g} mm onto the pocket floor.\n"
            "neck_tilt = App.Placement(\n"
            f"    App.Vector(0.0, 0.0, {lift!r}),\n"
            f"    App.Rotation(App.Vector(0.0, 1.0, 0.0), {-angle!r}),\n"
            f"    App.Vector({pivot_x!r}, 0.0, {pivot_z!r}),\n"
            ")\n"
            "for neck_object in document.Objects:\n"
            "    neck_object.Placement = neck_tilt.multiply(neck_object.Placement)\n"
        )

    @staticmethod
    def _render_slotted_board(nut: LockingNut) -> str:
        """Return the board's run on behind a slotted nut."""
        slot = ", ".join(
            f"App.Vector({point.x!r}, {point.y!r}, 0.0)"
            for point in nut.slot_outline(reach=2.0)
        )
        run = nut.seat_length
        top = nut.board_height
        span = nut.neck_width / 2.0 + 2.0
        lip_end = nut.front - nut.spec.depth - nut.spec.lip
        # The slope's wedge, drawn in the XZ plane at the far side and
        # swept across the neck along the (leaning) nut line.
        wedge = ", ".join(
            f"App.Vector({nut.lean * -span + x!r}, {-span!r}, {z!r})"
            for x, z in (
                (lip_end, top),
                (-run, 0.0),
                (-run - 1.0, 0.0),
                (-run - 1.0, top + 2.0),
                (lip_end, top + 2.0),
            )
        )
        return (
            (
                "# The fretboard runs on behind the nut line: the nut's slot,\n"
                "# a full-height lip and a slope down to the glue face.\n"
                "board_end = flattened(\n"
                "    [App.Vector(*point) for point in FRETBOARD_SECTION_POINTS[0]]\n"
                ")\n"
                "board_run_on = Part.Face(\n"
                "    Part.makePolygon(board_end + board_end[:1])\n"
                f").extrude(App.Vector({-run!r}, 0.0, 0.0))\n"
                f"nut_slot_corners = [{slot}]\n"
                "nut_slot = Part.Face(\n"
                "    Part.makePolygon(nut_slot_corners + nut_slot_corners[:1])\n"
                f").extrude(App.Vector(0.0, 0.0, {top + 2.0!r}))\n"
                f"nut_slot.translate(App.Vector(0.0, 0.0, {nut.shelf_height!r}))\n"
                "board_run_on = board_run_on.cut(nut_slot)\n"
            )
            + (
                (
                    f"board_slope_corners = [{wedge}]\n"
                    "board_slope = Part.Face(\n"
                    "    Part.makePolygon(\n"
                    "        board_slope_corners + board_slope_corners[:1]\n"
                    "    )\n"
                    f").extrude(App.Vector({nut.lean * 2.0 * span!r}, "
                    f"{2.0 * span!r}, 0.0))\n"
                    "board_run_on = board_run_on.cut(board_slope)\n"
                )
                if nut.spec.taper > 0.0
                else ""
            )
            + (
                "fretboard_shape = require_shape(\n"
                "    fretboard_shape.fuse(board_run_on).removeSplitter(),\n"
                '    "fretboard run on behind the nut",\n'
                ")\n"
            )
        )

    @staticmethod
    def _render_locking_nut_screws(locking_nut: LockingNut | None) -> str:
        """Return the locking nut's screw pilot holes.

        They run from above the shelf through the fretboard (when it runs
        on under the nut) and ``screw_depth`` into the neck.
        """
        if locking_nut is None:
            return ""
        top = locking_nut.shelf_height + 1.0
        length = top + locking_nut.screw_depth
        lines = []
        for index, centre in enumerate(locking_nut.screw_centres(), start=1):
            lines.append(
                "locking_nut_screw = Part.makeCylinder(\n"
                f"    {locking_nut.screw_diameter / 2.0!r},\n"
                f"    {length!r},\n"
                f"    App.Vector({centre.x!r}, {centre.y!r}, {top!r}),\n"
                "    App.Vector(0.0, 0.0, -1.0),\n"
                ")\n"
                "neck_feature.Shape = require_shape(\n"
                "    neck_feature.Shape.cut(locking_nut_screw),\n"
                f'    "locking nut screw {index} in the neck",\n'
                ")\n"
            )
            if locking_nut.on_fretboard:
                lines.append(
                    "fretboard_feature.Shape = require_shape(\n"
                    "    fretboard_feature.Shape.cut(locking_nut_screw),\n"
                    f'    "locking nut screw {index} in the fretboard",\n'
                    ")\n"
                )
        return "# The locking nut's screw pilot holes.\n" + "".join(lines)

    def _render_headstock(
        self,
        headstock: HeadstockSolid | None,
        neck_surface: NeckBackSurface,
        object_name: str,
        tuner_layout: TunerLayout | None,
        tuner_chamfer_depth: float,
        joint_fillet_radius: float,
        root_swell: float,
        join_to_neck: bool,
        outer_d_profile_guide_extension: float,
        include_headstock: bool,
    ) -> str:
        """Return FreeCAD commands that create an angled headstock solid."""
        if headstock is None:
            return ""

        boundary = self._serialize_points(headstock.top_boundary)
        vector = headstock.extrusion_vector
        guide_source = self._render_headstock_outer_d_profile_guides(
            headstock,
            neck_surface,
            outer_d_profile_guide_extension,
        )
        if not include_headstock:
            return guide_source
        root_extension = neck_surface.nut_root_side_extension
        headstock_joins_via_loft = join_to_neck and root_extension > 0.0
        lateral_edge_fillet_source = ""
        if joint_fillet_radius > 0.0 and not headstock_joins_via_loft:
            # Every edge of the top/bottom boundary polygon is, by
            # construction, exactly perpendicular to the extrusion vector
            # (the vector is that tilted plane's own normal), so selecting
            # edges parallel to it picks out only the genuine lateral "side"
            # edges running the length of the headstock, wherever the plan
            # has a vertex — a flat plate's true 90-degree corner. When the
            # headstock instead joins the neck via the loft-based tip below,
            # this real circular fillet is skipped entirely: applying it
            # only away from the joint (to avoid the tip's hand-built
            # rounding disagreeing with it there) left a visible bump right
            # where the real fillet started, since a fillet selected by
            # edge range has a hard on/off boundary, not a fade. The loft
            # below rounds the whole tip with one consistent formula
            # instead, so there is nothing left for this fillet to do.
            lateral_edge_fillet_source = (
                "headstock_lateral_edges = extrusion_side_edges(\n"
                "    headstock_shape,\n"
                f"    {vector.x}, {vector.y}, {vector.z},\n"
                "    5.0,\n"
                "    None,\n"
                ")\n"
                "headstock_shape = safe_fillet(\n"
                "    headstock_shape,\n"
                "    joint_fillet_radius,\n"
                "    headstock_lateral_edges,\n"
                '    "headstock lateral edge fillet",\n'
                ")\n"
            )
        root_source = ""
        # When headstock_joins_via_loft, neck_shape's own loft already
        # carries the entire headstock — tip included — as unblended
        # stations in place of its usual x <= 0 stations (see
        # render_neck_assembly and _headstock_transition_sections). There
        # is no separate headstock solid to build or fuse here any more;
        # neck_shape already is the complete result, unless root_swell
        # (a different, older, and much smaller feature) adds one more
        # piece on top.
        joined_shapes = (
            "[neck_shape]"
            if headstock_joins_via_loft
            else "[neck_shape, headstock_shape]"
        )
        if join_to_neck and root_swell > 0.0:
            root_sections = self._headstock_root_sections(
                neck_surface,
                root_swell,
            )
            root_source += (
                "HEADSTOCK_ROOT_SECTION_POINTS = "
                f"{self._serialize_rows(root_sections)}\n"
                "headstock_root_shape = make_loft(HEADSTOCK_ROOT_SECTION_POINTS)\n"
            )
            joined_shapes = joined_shapes.removesuffix("]") + (
                ", headstock_root_shape]"
            )
        tuner_source = self._render_tuner_hole_cuts(
            headstock,
            tuner_layout,
            tuner_chamfer_depth,
            "neck_shape" if headstock_joins_via_loft else "headstock_shape",
        )
        root_edge_fillet_source = ""
        if join_to_neck and joint_fillet_radius > 0.0 and root_extension <= 0.0:
            root_edge_x_tolerance = abs(headstock.extrusion_vector.x) + 0.01
            root_edge_fillet_source = (
                "headstock_root_edges = nut_corner_edges(\n"
                "    headstock_shape,\n"
                "    0.0,\n"
                f"    {headstock.plan.nut_width / 2.0},\n"
                f"    {root_edge_x_tolerance},\n"
                ")\n"
                "headstock_shape = safe_fillet(\n"
                "    headstock_shape,\n"
                "    joint_fillet_radius,\n"
                "    headstock_root_edges,\n"
                '    "headstock-root edge fillet",\n'
                ")\n"
            )
        feature_source = (
            "neck_shape = fuse_or_compound(\n"
            f"    {joined_shapes},\n"
            '    "headstock-to-neck fusion",\n'
            ")\n"
            "neck_feature.Shape = neck_shape\n"
            if join_to_neck
            else (
                "headstock_feature = document.addObject("
                f'"Part::Feature", "{object_name}")\n'
                "headstock_feature.Shape = headstock_shape\n"
            )
        )
        if headstock_joins_via_loft:
            # The flat extrusion (and any fillet on it) is only needed to
            # build headstock_shape for the non-joined/root-swell paths
            # below. Here the entire headstock, tip included, is already
            # part of neck_shape's own loft (see render_neck_assembly and
            # _headstock_transition_sections) — skip building that unused
            # extrusion entirely, and cut tuner holes directly into
            # neck_shape rather than into a separate piece to fuse in.
            # The holes and their chamfers go in before the face is cut
            # (they reach above it, so it trims them): once faced, a loft
            # with a pointed volute is one the browser's OpenCascade cuts
            # into pieces there, though FreeCAD's cuts it either way.
            return (
                f"{root_source}"
                f"{tuner_source}"
                f"{self._render_headstock_face_cut(headstock, neck_surface)}"
                f"{self._render_headstock_tip_cut(headstock)}"
                f"{feature_source}"
                f"{guide_source}"
            )
        return (
            f"HEADSTOCK_BOUNDARY = {boundary}\n"
            "headstock_vectors = "
            "[App.Vector(x, y, z) for x, y, z in HEADSTOCK_BOUNDARY]\n"
            "headstock_vectors.append(headstock_vectors[0])\n"
            "headstock_face = Part.Face(Part.makePolygon(headstock_vectors))\n"
            "headstock_shape = headstock_face.extrude("
            f"App.Vector({vector.x}, {vector.y}, {vector.z}))\n"
            f"{lateral_edge_fillet_source}"
            f"{tuner_source}"
            f"{root_edge_fillet_source}"
            f"{root_source}"
            f"{feature_source}"
            f"{guide_source}"
        )

    @staticmethod
    def _render_headstock_tip_cut(headstock: HeadstockSolid) -> str:
        """Return source that cuts a lofted headstock back to its shaped tip.

        The loft runs on 1 mm past the tip's furthest point at the tip
        corners' width; a prism over everything past the tip line and the
        tip's own points, wider than the headstock, cuts it back. Its
        faces cross the loft rather than touching it: the tip leaves each
        corner along the loft's side, so the prism follows it only from
        where it is ``TIP_CUT_CLEARANCE`` inside the side, crossing the
        side square to it there.

        A pointed tip is lofted ``POINT_LOFT_WIDTH`` wide over its last
        run (``point_start``) and cut back to its two edges meeting in the
        point, from 1 mm before that run on.

        Returns:
            FreeCAD source for the cut, or an empty string for a straight
            tip.
        """
        plan = headstock.plan
        if plan.pointed:
            start = plan.point_start - 1.0
            steps = max(2, math.ceil((plan.length - start) / 0.5))
            distances = [
                start + (plan.length - start) * k / steps for k in range(steps)
            ]
            low_edge = [(-d, plan.edge_y(d, -1.0)) for d in distances]
            high_edge = [(-d, plan.edge_y(d, 1.0)) for d in distances]
            low = min(y for _, y in low_edge) - 10.0
            high = max(y for _, y in high_edge) + 10.0
            far = -(plan.reach + 10.0)
            outline = [
                (-start, high),
                (far, high),
                (far, low),
                (-start, low),
                *low_edge,
                (plan.tip_point.x, plan.tip_point.y),
                *reversed(high_edge),
            ]
        elif plan.tip_points:
            tip = plan.tip_outline()
            low = min(point.y for point in tip) - 10.0
            high = max(point.y for point in tip) + 10.0
            far = -(plan.reach + 10.0)
            # The loft's sides past the tip line (see envelope_y).
            past = plan.length + 1.0
            low_side = plan.envelope_y(past, -1.0) + TIP_CUT_CLEARANCE
            high_side = plan.envelope_y(past, 1.0) - TIP_CUT_CLEARANCE
            first = next(k for k, point in enumerate(tip) if point.y > low_side)
            last = max(k for k, point in enumerate(tip) if point.y < high_side)
            inner = tip[first : last + 1]
            outline = [
                (inner[-1].x, high),
                (far, high),
                (far, low),
                (inner[0].x, low),
                *((point.x, point.y) for point in inner),
            ]
        else:
            return ""
        corners = ", ".join(f"App.Vector({x!r}, {y!r}, -80.0)" for x, y in outline)
        return (
            "# The tip, lofted past its furthest point, cut back to its shape.\n"
            f"headstock_tip_corners = [{corners}]\n"
            "headstock_tip_cutter = Part.Face(\n"
            "    Part.makePolygon(headstock_tip_corners + headstock_tip_corners[:1])\n"
            ").extrude(App.Vector(0.0, 0.0, 120.0))\n"
            "neck_shape = require_shape(\n"
            "    neck_shape.cut(headstock_tip_cutter).removeSplitter(),\n"
            '    "headstock tip cut",\n'
            ")\n"
        )

    @staticmethod
    def _render_headstock_face_cut(
        headstock: HeadstockSolid,
        neck_surface: NeckBackSurface,
    ) -> str:
        """Return source that cuts the lofted headstock down to its face.

        The joined loft keeps its top flat over the nut's seat and lofts the
        headstock ``HEADSTOCK_FACE_ALLOWANCE`` proud of its face (see
        ``_headstock_transition_sections``). Cutting away everything above
        that face, from right behind the seat out past the tip, leaves the
        nut's flat seat (level with the glue face: the nut is glued to it
        and to the fretboard's end), a vertical step behind it and the
        true, planar headstock face, as the neck G-code machines them. A
        leaning (slanted or fanned) nut line is followed: the seat stays a
        strip of even length behind it, and the cutter is clipped to the
        plan area behind that. The cutter's faces all cross
        the loft rather than touching it, so the cut stays a clean boolean:
        it starts ``FACE_CUT_SEAT_DROP`` below the seat at the seat's end,
        where the transition would otherwise leave the seat's flat top
        only touched.

        Args:
            headstock: Headstock whose face is cut.
            neck_surface: The neck surface (kept for the call's shape).

        Returns:
            FreeCAD source for the cut, or an empty string for a flat
            headstock not set down (``is_flat``).
        """
        if headstock.is_flat:
            # A flat headstock not set down is lofted flush with the glue
            # face: a cutter at z = 0 would only touch it, and FreeCAD's
            # boolean fails silently on such a touching face.
            return ""
        far_x = -headstock.plan.reach - 10.0
        half_width = max(abs(point.y) for point in headstock.top_boundary) + 10.0
        length = headstock.face_transition_length
        samples = TRANSITION_CUT_SAMPLES if length > 0.0 else 0

        def profile(y: float) -> list[tuple[float, float, float]]:
            # Down the seat's back edge, along the transition curve onto the
            # face, out past the tip, and back over the top.
            seat_end = headstock.face_start_x(y)
            points = [(seat_end, y, 10.0), (seat_end, y, -FACE_CUT_SEAT_DROP)]
            for index in range(1, samples + 1):
                x = seat_end - length * index / samples
                drop = FACE_CUT_SEAT_DROP * (1.0 - index / samples)
                points.append((x, y, headstock.top_z(x, y) - drop))
            if samples == 0:
                points.append((seat_end, y, headstock.face_z(seat_end)))
            points += [(far_x, y, headstock.face_z(far_x)), (far_x, y, 10.0)]
            return [(round(x, 6), y, round(z, 6)) for x, y, z in points]

        # Two side profiles joined by a ruled loft: across the neck every
        # point moves along a straight line, exactly as the seat's leaning
        # edge and the square face do.
        profiles = [profile(-half_width), profile(half_width)]
        return (
            f"HEADSTOCK_FACE_CUT_PROFILES = {profiles!r}\n"
            "headstock_face_cutter = Part.makeLoft(\n"
            "    [Part.makePolygon([App.Vector(*p) for p in profile + profile[:1]])\n"
            "     for profile in HEADSTOCK_FACE_CUT_PROFILES],\n"
            "    True,\n"
            "    True,\n"
            ")\n"
            "neck_shape = require_shape(\n"
            "    neck_shape.cut(headstock_face_cutter).removeSplitter(),\n"
            '    "headstock face cut",\n'
            ")\n"
        )

    @staticmethod
    def _render_nut_end_u_trim(
        neck_surface: NeckBackSurface,
        depth: float,
        side_fillet_radius: float,
    ) -> str:
        """Return source that cuts the requested U-shaped neck-end boundary.

        The original neck-end line stays in place at both outer edges. Only
        the centre moves heelward by ``depth`` on a circular U curve, so this
        changes the end boundary without altering any D-profile section or
        the fixed 5 mm nut shelf on the headstock side. Only the two vertical
        cylinder side walls at the outer nut corners are then rounded into
        the surrounding side cheeks. The central U arc remains unchanged, and
        the fixed 5 mm nut shelf is unchanged.
        """
        if depth <= 0.0:
            return ""

        half_width = neck_surface.neck_outline.nut_width / 2.0
        end_x = neck_surface.headstock_root_start_position
        # The circular arc passes through both end corners and is exactly
        # ``depth`` heelward at the centreline. It is a robust replacement
        # for a tangent U-prism boolean, which OpenCASCADE can invalidate.
        center_offset = (depth**2 - half_width**2) / (2.0 * depth)
        radius = depth - center_offset
        center_x = end_x + center_offset
        return (
            f"NUT_END_U_TRIM_DEPTH = {depth}\n"
            f"NUT_END_U_TRIM_END_X = {end_x}\n"
            f"NUT_END_U_TRIM_CENTER_X = {center_x}\n"
            f"NUT_END_U_TRIM_RADIUS = {radius}\n"
            "nut_end_u_trim_shape = Part.makeCylinder(\n"
            "    NUT_END_U_TRIM_RADIUS,\n"
            "    2000.0,\n"
            "    App.Vector(NUT_END_U_TRIM_CENTER_X, 0.0, -1000.0),\n"
            "    App.Vector(0.0, 0.0, 1.0),\n"
            ")\n"
            # The circle solved above passes through both outer corners and
            # the centreline depth point, but at this width-to-depth ratio
            # its own radius is large enough that the cylinder built from it
            # reaches well past NUT_END_U_TRIM_END_X in the headstock
            # direction too — into territory this trim was never meant to
            # touch. That used to be harmless because no neck material
            # existed there; it stopped being harmless once the headstock
            # root transition began supplying material past that point as
            # part of this same loft. Clipping the cutter to x >= end_x
            # keeps its effect exactly where the U shape is meant to be.
            "nut_end_u_trim_shape = require_shape(\n"
            "    nut_end_u_trim_shape.common(\n"
            "        Part.makeBox(\n"
            "            2000.0, 2000.0, 2000.0,\n"
            "            App.Vector(\n"
            "                NUT_END_U_TRIM_END_X, -1000.0, -1000.0\n"
            "            ),\n"
            "        )\n"
            "    ),\n"
            '    "nut-end U trim cutter clip",\n'
            ")\n"
            "neck_shape = require_shape(\n"
            "    neck_shape.cut(nut_end_u_trim_shape).removeSplitter(),\n"
            '    "nut-end U trim",\n'
            ")\n"
            f"NUT_END_U_SIDE_FILLET_RADIUS = {side_fillet_radius}\n"
            "nut_end_u_side_edges = nut_corner_edges(\n"
            "    neck_shape,\n"
            "    NUT_END_U_TRIM_END_X,\n"
            f"    {half_width},\n"
            "    0.01,\n"
            ")\n"
            "neck_shape = safe_fillet(\n"
            "    neck_shape,\n"
            "    NUT_END_U_SIDE_FILLET_RADIUS,\n"
            "    nut_end_u_side_edges,\n"
            '    "nut-end U cylinder-side fillet",\n'
            ")\n\n"
        )

    @staticmethod
    def _render_headstock_outer_d_profile_guides(
        headstock: HeadstockSolid,
        neck_surface: NeckBackSurface,
        extension: float,
    ) -> str:
        """Return construction lines for the first outer D-profile runout.

        These lines deliberately do not participate in a loft or boolean.
        They let the outermost two D-profile curves be inspected before the
        neighbouring, shorter curves are introduced. Therefore neither the
        fixed 5 mm nut shelf nor any manufacturing solid can move.
        """
        if extension <= 0.0:
            return ""

        nut_row = neck_surface._build_profile_row(0.0)
        outside_points = (nut_row[1], nut_row[-2])
        radians = math.radians(headstock.angle.angle_degrees)
        headstock_back_z = headstock.face_z(
            -extension
        ) - headstock.thickness / math.cos(radians)
        guide_lines = tuple(
            (
                point,
                Point3D(-extension, point.y, headstock_back_z),
            )
            for point in outside_points
        )
        return (
            "HEADSTOCK_OUTER_D_PROFILE_GUIDES = "
            f"{FreeCADScriptExporter._serialize_rows(guide_lines)}\n"
            "outer_d_profile_guide_edges = [\n"
            "    Part.makePolygon([App.Vector(*start), App.Vector(*end)])\n"
            "    for start, end in HEADSTOCK_OUTER_D_PROFILE_GUIDES\n"
            "]\n"
            "outer_d_profile_guide_feature = document.addObject(\n"
            '    "Part::Feature", "HeadstockOuterDProfileGuides"\n'
            ")\n"
            "outer_d_profile_guide_feature.Label = (\n"
            '    "Construction: outer D-profile guide lines"\n'
            ")\n"
            "outer_d_profile_guide_feature.Shape = Part.makeCompound(\n"
            "    outer_d_profile_guide_edges\n"
            ")\n"
        )

    @staticmethod
    def _headstock_transition_sections(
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
        # _headstock_blend_span).
        blend_start, blend_end = FreeCADScriptExporter._headstock_blend_span(
            headstock, neck_surface
        )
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
            tip_rows = FreeCADScriptExporter._spaced_sections(
                FreeCADScriptExporter._headstock_tip_sections(
                    headstock,
                    neck_surface,
                    lateral_edge_fillet_radius,
                    blend_start,
                )
            )
            epsilon = 0.05
            headstock_before = FreeCADScriptExporter._angled_headstock_root_section(
                headstock,
                neck_surface,
                blend_start - epsilon,
                lateral_edge_fillet_radius,
            )
            headstock_after = FreeCADScriptExporter._angled_headstock_root_section(
                headstock,
                neck_surface,
                blend_start + epsilon,
                lateral_edge_fillet_radius,
            )
            start_row = FreeCADScriptExporter._angled_headstock_root_section(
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
            hermite_rows = FreeCADScriptExporter._hermite_stations(
                start_row,
                start_tangent,
                end_row,
                end_tangent,
                blend_start,
                blend_end,
                segments=40,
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
                FreeCADScriptExporter._offset_edge_pivot(
                    headstock,
                    neck_surface,
                    (*tip_rows, *hermite_rows),
                    flat_end=flat_end,
                    tilt_resume=flat_end - HEADSTOCK_FACE_EASE_LENGTH,
                    # A flat (0 degree) headstock's face is the glue face
                    # itself: lofted to it exactly, with nothing to cut.
                    face_allowance=(
                        0.0 if headstock.is_flat else HEADSTOCK_FACE_ALLOWANCE
                    ),
                )
            )
            root = neck_surface.root_drawn
            if root is not None:
                # A drawn root: between the blend's rows' edges, the back
                # turns from the headstock's back into the neck's own
                # profile by the drawn lines.
                sections = [
                    FreeCADScriptExporter._drawn_root_row(
                        row, headstock, neck_surface, root, lateral_edge_fillet_radius
                    )
                    if row[0].x > blend_start
                    else row
                    for row in sections
                ]
        elif not sections:
            sections.append(end_row)
        return tuple(sections)

    @staticmethod
    def _headstock_blend_span(
        headstock: HeadstockSolid, neck_surface: NeckBackSurface
    ) -> tuple[float, float]:
        """Return where the headstock's rows blend into the neck's.

        ``HEADSTOCK_BLEND_LENGTH`` behind the nut (less on a short
        headstock) to 2 mm past the neck's nut transition (see
        ``_headstock_transition_sections``); a drawn root's from behind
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

    @staticmethod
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
        block = FreeCADScriptExporter._angled_headstock_root_section(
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

    @staticmethod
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

    @staticmethod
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

    @staticmethod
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

    @staticmethod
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
        ``_headstock_transition_sections``) — rather than trimming a flat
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
            FreeCADScriptExporter._angled_headstock_root_section(
                headstock,
                neck_surface,
                position,
                lateral_edge_fillet_radius,
            )
            for position in positions
        )

    @staticmethod
    def _headstock_root_sections(
        neck_surface: NeckBackSurface,
        root_swell: float,
    ) -> tuple[tuple[Point3D, ...], ...]:
        """Create a compact, freeform volute on the back of the neck.

        The headstock itself remains its normal angled solid.  These sections
        start directly at the nut and build only the rounded neck-side swell,
        avoiding the misleading planar triangular wedge that an extended
        headstock-root loft creates. Every section spans the full D profile,
        so the two lateral secondary curves are actual visible surfaces.
        """
        neck_length = neck_surface.nut_transition_length or 20.0
        sections: list[tuple[Point3D, ...]] = []

        # The exact nut row contains coincident points where the back profile
        # changes from its flat headstock seat to the D profile. A solid loft
        # cannot use that degenerate wire, so begin one small station inside
        # the neck; the volute still overlaps the neck continuously there.
        for index in range(1, 9):
            fraction = index / 8.0
            position = neck_length * fraction
            # The long primary curve controls the central lobe. The width of
            # the lobe contracts with the same tangent-continuous function;
            # _d_profile_root_section turns that lobe sideways into the D
            # profile through its secondary curves.
            primary_weight = 1.0 - fraction**2 * (3.0 - 2.0 * fraction)
            volute_width = max(
                0.5,
                neck_surface.neck_outline.nut_width * primary_weight,
            )
            extra_depth = max(0.02, root_swell * primary_weight)
            sections.append(
                FreeCADScriptExporter._d_profile_root_section(
                    neck_surface,
                    position,
                    volute_width,
                    extra_depth,
                )
            )
        return tuple(sections)

    @staticmethod
    def _d_profile_root_section(
        neck_surface: NeckBackSurface,
        position: float,
        volute_width: float,
        extra_depth: float,
    ) -> tuple[Point3D, ...]:
        """Return one cross-section of a conventional curved volute.

        The primary volute curve is supplied by the decreasing ``extra_depth``
        along the neck. Here, a secondary curve falls away from its centre
        line to both sides of the D profile. This pair of curves gives the
        classic under-nut swell its smooth, flared transition rather than a
        flat triangular face or a separate semicircular lump.
        """
        full_row = neck_surface._build_profile_row(position)
        half_volute_width = volute_width / 2.0
        top_points = list(full_row)
        bottom_points: list[Point3D] = []
        for point in full_row:
            lateral = point.y
            top_z = point.z
            normalized = min(1.0, abs(lateral) / half_volute_width)
            # Builders shape a volute's secondary curve as a reverse curve:
            # it leaves the high center almost flat, falls more quickly in
            # the middle, then settles flat again at the neck side. The
            # complementary quintic smoothstep has exactly those two tangent
            # endpoints and the required mid-span inflection. The *section*
            # still spans the full D profile, so this curve genuinely meets
            # both neck sides instead of ending as a narrow center strip.
            secondary_weight = 1.0 - (
                6.0 * normalized**5 - 15.0 * normalized**4 + 10.0 * normalized**3
            )
            bottom_z = top_z - max(0.02, extra_depth * secondary_weight)
            bottom_points.append(
                Point3D(
                    position,
                    lateral,
                    bottom_z,
                )
            )
        return (*top_points, *reversed(bottom_points))

    @staticmethod
    def _render_tuner_hole_cuts(
        headstock: HeadstockSolid,
        layout: TunerLayout | None,
        chamfer_depth: float,
        shape_variable: str = "headstock_shape",
    ) -> str:
        """Return FreeCAD commands for six normal-through tuner holes."""
        if layout is None:
            return ""

        holes = [
            [
                hole.center.x,
                hole.center.y,
                headstock.face_z(hole.center.x),
                hole.diameter,
            ]
            for hole in layout.holes
        ]
        axis = headstock.extrusion_vector
        axis_x = axis.x / headstock.thickness
        axis_y = axis.y / headstock.thickness
        axis_z = axis.z / headstock.thickness
        return (
            f"TUNER_HOLES = {json.dumps(holes, separators=(',', ':'))}\n"
            f"tuner_axis = App.Vector({axis_x}, {axis_y}, {axis_z})\n"
            "tuner_overcut = 1.0\n"
            f"tuner_chamfer_depth = {chamfer_depth}\n"
            "# Every hole in one cut, then every chamfer in another: each\n"
            "# cut runs against the whole neck, so one is far quicker than\n"
            "# one a hole; but a chamfer's narrow end lies on its hole's wall,\n"
            "# and the two cut together can leave no shape at all.\n"
            "tuner_cutters = []\n"
            "tuner_chamfers = []\n"
            "for x, y, z, diameter in TUNER_HOLES:\n"
            "    top_center = App.Vector(x, y, z)\n"
            "    cutter_start = top_center - tuner_axis * tuner_overcut\n"
            "    tuner_cutters.append(Part.makeCylinder(\n"
            "        diameter / 2.0,\n"
            f"        {headstock.thickness} + 2.0 * tuner_overcut,\n"
            "        cutter_start,\n"
            "        tuner_axis,\n"
            "    ))\n"
            "    if tuner_chamfer_depth > 0.0:\n"
            "        # At 45 degrees from the hole's start above the face, so\n"
            "        # the cone crosses the face rather than ending on it.\n"
            "        tuner_chamfers.append(Part.makeCone(\n"
            "            diameter / 2.0 + tuner_chamfer_depth + tuner_overcut,\n"
            "            diameter / 2.0,\n"
            "            tuner_chamfer_depth + tuner_overcut,\n"
            "            cutter_start,\n"
            "            tuner_axis,\n"
            "        ))\n"
            "if tuner_cutters:\n"
            f"    {shape_variable} = require_shape(\n"
            f"        {shape_variable}.cut(tuner_cutters),\n"
            '        "tuner-hole cut",\n'
            "    )\n"
            "if tuner_chamfers:\n"
            f"    {shape_variable} = require_shape(\n"
            f"        {shape_variable}.cut(tuner_chamfers),\n"
            '        "tuner chamfer cut",\n'
            "    )\n"
        )

    @staticmethod
    def _render_fret_slot_cut(
        layout: FretLayout | None,
        slot_width: float,
        slot_depth: float,
    ) -> str:
        """Return FreeCAD commands for radius-following fret-slot cuts.

        Each runs 1 mm out past the board's edges, or, blind
        (``FretLayout.slot_end_inset``), stops on its row's own ends.
        """
        if layout is None:
            return ""
        side_overcut = 0.0 if layout.slot_end_inset > 0.0 else 1.0

        return (
            f"fret_slot_width = {slot_width}\n"
            f"fret_slot_depth = {slot_depth}\n"
            "fret_slot_surface_overcut = 0.2\n"
            f"fret_slot_side_overcut = {side_overcut}\n"
            "# Every slot in one cut, far quicker than one a slot.\n"
            "fret_slot_shapes = []\n"
            "for surface_row in FRET_SURFACE_ROWS:\n"
            "    first = surface_row[0]\n"
            "    last = surface_row[-1]\n"
            "    # A slanted slot's row runs along X as Y changes; the slot\n"
            "    # profile stays in that row's own vertical plane.\n"
            "    slope = (last[0] - first[0]) / (last[1] - first[1])\n"
            "    extended_row = [\n"
            "        (\n"
            "            first[0] - slope * fret_slot_side_overcut,\n"
            "            first[1] - fret_slot_side_overcut,\n"
            "            first[2],\n"
            "        ),\n"
            "        *surface_row,\n"
            "        (\n"
            "            last[0] + slope * fret_slot_side_overcut,\n"
            "            last[1] + fret_slot_side_overcut,\n"
            "            last[2],\n"
            "        ),\n"
            "    ]\n"
            "    half = fret_slot_width / 2.0\n"
            "    profile = [\n"
            "        App.Vector(x - half, y, z + fret_slot_surface_overcut)\n"
            "        for x, y, z in extended_row\n"
            "    ]\n"
            "    profile.extend(\n"
            "        App.Vector(x - half, y, z - fret_slot_depth)\n"
            "        for x, y, z in reversed(extended_row)\n"
            "    )\n"
            "    profile = flattened(profile)\n"
            "    profile.append(profile[0])\n"
            "    slot_face = Part.Face(Part.makePolygon(profile))\n"
            "    fret_slot_shapes.append(slot_face.extrude(\n"
            "        App.Vector(fret_slot_width, 0.0, 0.0)\n"
            "    ))\n"
            "if fret_slot_shapes:\n"
            "    fretboard_shape = require_shape(\n"
            "        fretboard_shape.cut(fret_slot_shapes).removeSplitter(),\n"
            '        "fret-slot cut",\n'
            "    )\n"
        )

    @staticmethod
    def _render_inlay_cuts(layout: InlayLayout | None) -> str:
        """Return FreeCAD commands that cut barbed-wire position markers.

        Each marker is a flat vertical pocket: its floor sits a constant
        distance below the surface centerline rather than following the
        fretboard's own camber. Over a marker's small footprint the
        radiused surface drops only a few tenths of a millimetre away
        from the centerline, so the cut ends up marginally deeper than
        ``depth`` near a marker's outer edge and never shallower — a safe
        simplification given the fretboard's much larger material margin.
        """
        if layout is None:
            return ""

        outlines = tuple(
            tuple(Point3D(point.x, point.y, 0.0) for point in marker.outline)
            for marker in layout.markers
        )
        serialized_outlines = FreeCADScriptExporter._serialize_rows(outlines)
        # The wood a marker leaves standing inside it (an ankh's loop).
        holes = [
            [[(round(p.x, 4), round(p.y, 4)) for p in hole] for hole in marker.holes]
            for marker in layout.markers
        ]
        hole_lines = (
            (
                "    for hole in INLAY_MARKER_HOLES[inlay_index - 1]:\n"
                "        hole_profile = [\n"
                "            App.Vector(x, y, inlay_surface_z + inlay_overcut)\n"
                "            for x, y in hole\n"
                "        ]\n"
                "        hole_profile.append(hole_profile[0])\n"
                "        marker_shape = marker_shape.cut(\n"
                "            Part.Face(Part.makePolygon(hole_profile)).extrude(\n"
                "                App.Vector(0.0, 0.0, -(inlay_depth + inlay_overcut))\n"
                "            )\n"
                "        )\n"
            )
            if any(holes)
            else ""
        )
        return (
            f"INLAY_MARKER_OUTLINES = {serialized_outlines}\n"
            + (f"INLAY_MARKER_HOLES = {holes!r}\n" if any(holes) else "")
            + f"inlay_depth = {layout.depth}\n"
            f"inlay_surface_z = {layout.fretboard_surface.center_thickness}\n"
            "inlay_overcut = 0.6\n"
            "# Every marker's pocket in one cut, far quicker than one each.\n"
            "inlay_marker_shapes = []\n"
            "for inlay_index, outline in enumerate(\n"
            "    INLAY_MARKER_OUTLINES,\n"
            "    start=1,\n"
            "):\n"
            "    profile = [\n"
            "        App.Vector(x, y, inlay_surface_z + inlay_overcut)\n"
            "        for x, y, _ in outline\n"
            "    ]\n"
            "    profile.append(profile[0])\n"
            "    marker_face = Part.Face(Part.makePolygon(profile))\n"
            "    marker_shape = marker_face.extrude(\n"
            "        App.Vector(0.0, 0.0, -(inlay_depth + inlay_overcut))\n"
            "    )\n" + hole_lines + "    inlay_marker_shapes.append(marker_shape)\n"
            "if inlay_marker_shapes:\n"
            "    fretboard_shape = require_shape(\n"
            "        fretboard_shape.cut(inlay_marker_shapes).removeSplitter(),\n"
            '        "inlay-marker cut",\n'
            "    )\n"
        )

    @staticmethod
    def _render_body(
        body: BodySolid | None,
        object_name: str,
        neck_through: NeckThrough | None = None,
        tray_tool_radius: float = 0.0,
    ) -> str:
        """Return FreeCAD commands that build the solid body and its cuts.

        The body's top face sits at Z = 0, the same reference plane as
        the neck-back surface's own Z = 0 — the two are meant to meet
        flush, with the neck heel recessed into the neck-pocket cavity
        cut here. Both pickup routes, the bridge's pivot holes and
        sustain-block cavity (if any), and every extra cavity are also
        cut straight down from that same top face. The control, switch and
        battery cavities are cut up from the back face at Z =
        -thickness, each with its shallow cover recess. Drilled holes
        (pot/switch shafts, pickup-screw recesses) go straight down from
        the top face; only the jack bore runs sideways, in from the
        edge.

        A neck-through body (``neck_through``) is built whole, then split
        along its glue lines into the centre block (one piece of wood with
        the neck, its heel running on into it) and the wings.

        A body with a separate top (``BodySolid.cap_thickness``) is built
        whole too, then split at the cap's underside into the core
        (``object_name``) and the cap (``Top``); the core's own routes (its
        wire channels and chambers, hidden under the cap) are then cut down
        into the core alone.

        An epoxy tray is cut where a cutter ``tray_tool_radius`` round
        reaches (the tray opened by it: shrunk by the radius and grown back),
        so a gap between its walls, or a wall and its rim, narrower than the
        cutter is left as wood, as the G-code leaves it; with 0, or if
        FreeCAD cannot offset it, the whole tray is cut.
        """
        if body is None:
            return ""

        def outline_literal(points: Iterable[Point2D]) -> str:
            return json.dumps(
                [[point.x, point.y] for point in points],
                separators=(",", ":"),
            )

        overcut = 0.6
        lines = [
            f"BODY_OUTLINE_POINTS = {outline_literal(body.outline.points)}\n",
            f"body_thickness = {body.thickness}\n",
            f"body_overcut = {overcut}\n",
            "# The body's routes and holes, gathered and cut in one go before\n",
            "# its edges are finished: each cut runs against the whole body,\n",
            "# so one is far quicker than one each.\n",
            "BODY_CUTTERS = []\n",
            "def cavity_tool(outline_points, depth, from_back=False):\n",
            "    if from_back:\n",
            "        start_z = -body_thickness - body_overcut\n",
            "        direction = 1.0\n",
            "    else:\n",
            "        start_z = body_overcut\n",
            "        direction = -1.0\n",
            "    profile = [\n",
            "        App.Vector(x, y, start_z) for x, y in outline_points\n",
            "    ]\n",
            "    profile.append(profile[0])\n",
            "    face = Part.Face(Part.makePolygon(profile))\n",
            "    return face.extrude(\n",
            "        App.Vector(0.0, 0.0, direction * (depth + body_overcut))\n",
            "    )\n",
            (
                "body_shape = Part.Face(\n"
                "    Part.makePolygon(\n"
                "        [\n"
                "            App.Vector(x, y, 0.0)\n"
                "            for x, y in BODY_OUTLINE_POINTS\n"
                "        ]\n"
                "        + [\n"
                "            App.Vector(\n"
                "                BODY_OUTLINE_POINTS[0][0],\n"
                "                BODY_OUTLINE_POINTS[0][1],\n"
                "                0.0,\n"
                "            )\n"
                "        ]\n"
                "    )\n"
                ").extrude(App.Vector(0.0, 0.0, -body_thickness))\n"
            ),
            'body_shape = require_shape(body_shape, "body outline extrude")\n',
        ]
        carve = body.carved_top
        # The arched top is cut last, in one boolean: the cavities and
        # edges cut far quicker into the plain slab than into a curved top.
        carve_lines: list[str] = []
        if carve is not None:
            # The arched top: everything above a surface through the
            # carve's heights is cut away (a hair above them). Over the
            # plateau the surface stands CARVE_PLATEAU_LIFT clear, so it
            # crosses the flat top at a slope the boolean holds to, not
            # nearly tangent as the smoothstep's start is.
            poles = _carve_held_up(
                _carve_poles(carve.surface_rows(CARVE_SURFACE_SPACING)), carve
            )
            # Only the heights go into the script, on a regular grid.
            (x0, y0, _), (x1, _, _) = poles[0][0], poles[0][1]
            y1 = poles[1][0][1]
            heights = (
                "["
                + ",".join(
                    "["
                    + ",".join(
                        f"{z + (0.02 if z < 0.0 else CARVE_PLATEAU_LIFT):.2f}".rstrip(
                            "0"
                        ).rstrip(".")
                        for _, _, z in row
                    )
                    + "]"
                    for row in poles
                )
                + "]"
            )
            carve_lines.append(
                f"CARVE_HEIGHTS = {heights}\n"
                f"CARVE_X0, CARVE_DX = {x0!r}, {x1 - x0!r}\n"
                f"CARVE_Y0, CARVE_DY = {y0!r}, {y1 - y0!r}\n"
                "CARVE_ROWS = [\n"
                "    [\n"
                "        (CARVE_X0 + i * CARVE_DX, CARVE_Y0 + j * CARVE_DY, z)\n"
                "        for i, z in enumerate(row)\n"
                "    ]\n"
                "    for j, row in enumerate(CARVE_HEIGHTS)\n"
                "]\n"
                # A cubic B-spline with the heights as its control points:
                # smooth, and never outside its points' range nearby, so it
                # cannot ripple into the flat plateau (as a cubic fitted
                # through them does at a steep fall) and stays light.
                "carve_rows = len(CARVE_ROWS)\n"
                "carve_columns = len(CARVE_ROWS[0])\n"
                "carve_surface = Part.BSplineSurface()\n"
                "carve_surface.buildFromPolesMultsKnots(\n"
                "    [[App.Vector(*point) for point in row] for row in CARVE_ROWS],\n"
                "    [4] + [1] * (carve_rows - 4) + [4],\n"
                "    [4] + [1] * (carve_columns - 4) + [4],\n"
                "    [float(k) for k in range(carve_rows - 2)],\n"
                "    [float(k) for k in range(carve_columns - 2)],\n"
                "    False,\n"
                "    False,\n"
                "    3,\n"
                "    3,\n"
                ")\n"
                "carve_cutter = carve_surface.toShape().extrude(\n"
                "    App.Vector(0.0, 0.0, 60.0)\n"
                ")\n"
                # Should the cut still fail quietly (the body back uncut,
                # or even grown, or invalid), a little fuzz is tried, and
                # a cut is kept only when it took off about the carve's
                # wood.
                f"CARVE_REMOVED = {_carve_removed(carve):.0f}\n"
                "carved_body = None\n"
                "for carve_fuzz in (0.0, 0.001, 0.01):\n"
                "    attempt = body_shape.cut(carve_cutter, carve_fuzz)\n"
                "    if attempt.isNull() or not attempt.isValid():\n"
                "        continue\n"
                "    carved_away = body_shape.Volume - attempt.Volume\n"
                "    if 0.7 * CARVE_REMOVED < carved_away < 1.3 * CARVE_REMOVED:\n"
                "        carved_body = attempt\n"
                "        break\n"
                "if carved_body is None:\n"
                "    raise RuntimeError(\n"
                '        "carved top cut failed: no cut took off about "\n'
                '        f"{CARVE_REMOVED} mm3"\n'
                "    )\n"
                "body_shape = carved_body\n"
            )
        tray = body.epoxy_tray
        if tray is not None:
            # The epoxy tray, routed over the top round its walls: its
            # outline's face less the walls', where the cutter reaches it,
            # in one cut before the routes inside the walls.
            walls = ",".join(outline_literal(wall) for wall in tray.walls)
            lines.append(
                f"TRAY_OUTLINE = {outline_literal(tray.outline)}\n"
                f"TRAY_WALLS = [{walls}]\n"
                f"TRAY_TOOL_RADIUS = {tray_tool_radius}\n"
                "def tray_face(points):\n"
                "    return Part.Face(Part.makePolygon(\n"
                "        [App.Vector(x, y, body_overcut) for x, y in points]\n"
                "        + [App.Vector(points[0][0], points[0][1], body_overcut)]\n"
                "    ))\n"
                "tray_area = tray_face(TRAY_OUTLINE)\n"
                "if TRAY_WALLS:\n"
                "    tray_area = tray_area.cut(\n"
                "        Part.Compound([tray_face(wall) for wall in TRAY_WALLS])\n"
                "    )\n"
                "# Only where the cutter reaches: a gap narrower than it is\n"
                "# left as wood, as the G-code leaves it. (The cut leaves a\n"
                "# shell, which makeOffset2D does not take: its faces do.)\n"
                "if TRAY_TOOL_RADIUS > 0.0:\n"
                "    try:\n"
                "        reached = Part.Compound(tray_area.Faces).makeOffset2D(\n"
                "            -TRAY_TOOL_RADIUS, join=0\n"
                "        ).makeOffset2D(TRAY_TOOL_RADIUS, join=0)\n"
                "        if not reached.isNull() and reached.Faces:\n"
                "            tray_area = reached\n"
                "    except (Part.OCCError, TypeError):\n"
                "        pass\n"
                f"tray_down = {tray.depth} + body_overcut\n"
                "tray_tool = tray_area.extrude(App.Vector(0.0, 0.0, -tray_down))\n"
                "body_shape = require_shape(\n"
                '    body_shape.cut(tray_tool).removeSplitter(), "epoxy tray cut"\n'
                ")\n"
            )
        cavity_cuts: list[tuple[Cavity, str]] = (
            [(body.neck_pocket, "neck pocket cut")]
            if body.neck_pocket is not None
            else []
        )
        if body.truss_rod_access is not None:
            cavity_cuts.append((body.truss_rod_access, "truss-rod access cut"))
        if body.bridge_pickup is not None:
            cavity_cuts.append((body.bridge_pickup, "bridge pickup route cut"))
        if body.neck_pickup is not None:
            cavity_cuts.append((body.neck_pickup, "neck pickup route cut"))
        if body.bridge_mounting.sustain_block_cavity is not None:
            cavity_cuts.append(
                (body.bridge_mounting.sustain_block_cavity, "sustain-block cavity cut")
            )
        for index, extra_cavity in enumerate(body.extra_cavities, start=1):
            cavity_cuts.append((extra_cavity, f"extra cavity {index} cut"))
        for control in body.control_top_cavities:
            cavity_cuts.append((control, f"{control.name.lower()} cut"))
        for channel in body.wire_channels:
            cavity_cuts.append((channel, f"{channel.name.lower()} cut"))
        for through in body.through_cavities:
            cavity_cuts.append((through, f"{through.name.lower()} through cut"))
        for cavity, label in cavity_cuts:
            if isinstance(cavity, ScoopedGrooves):
                lines += _grooves_cut_lines(cavity, label)
                continue
            outline = outline_literal(cavity.outline)
            lines.append(
                f"# {label}\n"
                f"BODY_CUTTERS.append(cavity_tool({outline}, {cavity.depth}))\n"
            )
        if body.engraving is not None and body.engraving.pockets:
            # A relief's shapes, each cleared to its level (below a stepped
            # top's band too), cut a level at a time.
            levels: dict[float, list[list[tuple[float, float]]]] = {}
            for shape in body.engraving.pockets:
                levels.setdefault(round(shape.face_drop + shape.depth, 4), []).append(
                    [(round(p.x, 3), round(p.y, 3)) for p in shape.outline]
                )
            lines.append(
                f"RELIEF_LEVELS = {sorted(levels.items())!r}\n"
                "for relief_depth, relief_outlines in RELIEF_LEVELS:\n"
                "    relief_down = App.Vector(0.0, 0.0, -relief_depth - body_overcut)\n"
                "    relief_tools = Part.Compound([\n"
                "        Part.Face(Part.makePolygon(\n"
                "            [App.Vector(x, y, body_overcut) for x, y in outline]\n"
                "            + [App.Vector(*outline[0], body_overcut)]\n"
                "        )).extrude(relief_down)\n"
                "        for outline in relief_outlines\n"
                "    ])\n"
                "    body_shape = require_shape(\n"
                "        body_shape.cut(relief_tools).removeSplitter(),\n"
                '        f"relief {relief_depth:g} mm cut",\n'
                "    )\n"
            )
        pocket = body.neck_pocket
        slope = getattr(pocket, "floor_slope", 0.0)
        if pocket is not None and slope > 0.0:
            # The pocket's floor sinks toward its mouth: the wedge under
            # its heel-end depth, within its outline.
            front = pocket.min_x - 1.0
            deep = pocket.depth + slope * (pocket.max_x - front)
            low_y, high_y = pocket.min_y - 1.0, pocket.max_y + 1.0
            outline = outline_literal(pocket.outline)
            lines.append(
                f"pocket_outline = {outline}\n"
                "pocket_prism = Part.Face(Part.makePolygon(\n"
                "    [App.Vector(x, y, 0.0) for x, y in pocket_outline]\n"
                "    + [App.Vector(pocket_outline[0][0], pocket_outline[0][1], 0.0)]\n"
                f")).extrude(App.Vector(0.0, 0.0, {-(deep + 1.0)!r}))\n"
                "pocket_wedge = Part.Face(Part.makePolygon([\n"
                f"    App.Vector({pocket.max_x!r}, {low_y!r}, {-pocket.depth!r}),\n"
                f"    App.Vector({front!r}, {low_y!r}, {-pocket.depth!r}),\n"
                f"    App.Vector({front!r}, {low_y!r}, {-deep!r}),\n"
                f"    App.Vector({pocket.max_x!r}, {low_y!r}, {-pocket.depth!r}),\n"
                f"])).extrude(App.Vector(0.0, {high_y - low_y!r}, 0.0))\n"
                "body_shape = require_shape(\n"
                "    body_shape.cut(pocket_prism.common(pocket_wedge)),\n"
                '    "neck pocket angled floor cut",\n'
                ")\n"
            )
        rear_cuts = [
            (body.control_cavity, "control cavity"),
            (body.switch_cavity, "switch cavity"),
            (body.battery_cavity, "battery cavity"),
            *((rear, rear.name.lower()) for rear in body.extra_rear_cavities),
        ]
        for rear, label in rear_cuts:
            if rear is None:
                continue
            for cavity, suffix in (
                (rear.cavity, "cut"),
                # A cover screwed onto the back has no recess.
                *(
                    ()
                    if rear.cover_on_back
                    else ((rear.cover_recess, "cover recess cut"),)
                ),
                *((step, "step cut") for step in rear.steps),
            ):
                outline = outline_literal(cavity.outline)
                lines.append(
                    f"# {label} {suffix}\n"
                    f"BODY_CUTTERS.append(cavity_tool({outline}, {cavity.depth}, "
                    "from_back=True))\n"
                )
        for index, hole in enumerate(body.bridge_mounting.pivot_holes, start=1):
            lines.append(
                "pivot_hole = Part.makeCylinder(\n"
                f"    {body.bridge_mounting.pivot_hole_diameter / 2.0},\n"
                f"    {body.bridge_mounting.pivot_hole_depth} + body_overcut,\n"
                f"    App.Vector({hole.x}, {hole.y}, body_overcut),\n"
                "    App.Vector(0.0, 0.0, -1.0),\n"
                ")\n"
                f"BODY_CUTTERS.append(pivot_hole)  # bridge pivot hole {index}\n"
            )
        for drilled in (*body.holes, *body.control_top_marks):
            # A through hole (depth == thickness) gets the overcut at both
            # ends so it breaks cleanly out of the back face too.
            lines.append(
                "drilled_hole = Part.makeCylinder(\n"
                f"    {drilled.diameter / 2.0},\n"
                f"    {drilled.depth} + 2.0 * body_overcut,\n"
                f"    App.Vector({drilled.center_x}, {drilled.center_y}, "
                "body_overcut),\n"
                "    App.Vector(0.0, 0.0, -1.0),\n"
                ")\n"
                f"BODY_CUTTERS.append(drilled_hole)  # {drilled.name.lower()}\n"
            )
        for drilled in (*body.rear_holes, *body.control_back_marks):
            # Drilled up from the back face (Z = -thickness).
            lines.append(
                "drilled_hole = Part.makeCylinder(\n"
                f"    {drilled.diameter / 2.0},\n"
                f"    {drilled.depth} + body_overcut,\n"
                f"    App.Vector({drilled.center_x}, {drilled.center_y}, "
                "-body_thickness - body_overcut),\n"
                "    App.Vector(0.0, 0.0, 1.0),\n"
                ")\n"
                f"BODY_CUTTERS.append(drilled_hole)  # {drilled.name.lower()}\n"
            )
        jack = body.jack_hole
        # None with the jack on a control plate.
        if jack is not None:
            jack_radians = math.radians(jack.direction_degrees)
            jack_direction = (
                math.cos(jack_radians),
                math.sin(jack_radians),
                0.0,
            )
            # Started 1 mm outside the edge, so the bore breaks cleanly out of it;
            # a cup jack's counterbore likewise.
            jack_start = (
                jack.start_x - jack_direction[0],
                jack.start_y - jack_direction[1],
                -body.thickness / 2.0,
            )
            bores = [("jack bore", jack.diameter, jack.depth + 1.0)]
            if jack.cup_diameter:
                bores.append(("jack cup", jack.cup_diameter, jack.cup_depth + 1.0))
            for label, diameter, length in bores:
                lines.append(
                    "jack_bore = Part.makeCylinder(\n"
                    f"    {diameter / 2.0},\n"
                    f"    {length},\n"
                    f"    App.Vector{jack_start},\n"
                    f"    App.Vector{jack_direction},\n"
                    ")\n"
                    f"BODY_CUTTERS.append(jack_bore)  # {label}\n"
                )
        # The wire holes, drilled by hand from cavity to cavity: each from
        # 1 mm inside the cavity it is drilled from to 1 mm into the other
        # (heights above the back, the model's top at Z = 0).
        for wire in body.wire_holes:
            run = (
                wire.end.x - wire.start.x,
                wire.end.y - wire.start.y,
                wire.end.z - wire.start.z,
            )
            length = math.sqrt(sum(value * value for value in run))
            direction = tuple(value / length for value in run)
            wire_start = (
                wire.start.x - direction[0],
                wire.start.y - direction[1],
                wire.start.z - body.thickness - direction[2],
            )
            lines.append(
                "wire_hole = Part.makeCylinder(\n"
                f"    {wire.diameter / 2.0},\n"
                f"    {length + 2.0},\n"
                f"    App.Vector{wire_start},\n"
                f"    App.Vector{direction},\n"
                ")\n"
                f"BODY_CUTTERS.append(wire_hole)  # {wire.name.lower()}\n"
            )
        # The holes drilled by hand at an angle (a tremolo claw's screws
        # sideways into a cavity's wall, a tilted neck plate's bolts): each
        # from 1 mm inside the cavity it is drilled from to its end, or 1 mm
        # past it into the cavity it opens into.
        for side in body.side_holes:
            run = (
                side.end.x - side.start.x,
                side.end.y - side.start.y,
                side.end.z - side.start.z,
            )
            direction = tuple(value / side.length for value in run)
            side_start = (
                side.start.x - direction[0],
                side.start.y - direction[1],
                side.start.z - body.thickness - direction[2],
            )
            past = 1.0 if side.opens_into else 0.0
            lines.append(
                "side_hole = Part.makeCylinder(\n"
                f"    {side.diameter / 2.0},\n"
                f"    {side.length + 1.0 + past},\n"
                f"    App.Vector{side_start},\n"
                f"    App.Vector{direction},\n"
                ")\n"
                f"BODY_CUTTERS.append(side_hole)  # {side.name.lower()}\n"
            )
        # Every route and hole gathered so far in one cut, before the edge
        # finishes, which come last: the cavities cut quicker into the
        # plain slab.
        lines.append(
            "if BODY_CUTTERS:\n"
            "    body_shape = require_shape(\n"
            '        body_shape.cut(BODY_CUTTERS), "routes and holes cut"\n'
            "    )\n"
            "    BODY_CUTTERS.clear()\n"
        )
        if carve is not None and carve.edge_rim > 0.0:
            # The surface is held up where the top falls too sharply to
            # follow, which would leave wood over a binding's channel by
            # the neck pocket: the strip the carve keeps at rim level all
            # round is cut to it first, in a quick cut of its own.
            lines.append(
                f"CARVE_DEPTH, CARVE_EDGE_RIM = {carve.height!r}, "
                f"{carve.edge_rim!r}\n"
                "carve_outline = Part.Face(Part.makePolygon(\n"
                "    [App.Vector(x, y, 0.0) for x, y in BODY_OUTLINE_POINTS]\n"
                "    + [App.Vector(*BODY_OUTLINE_POINTS[0], 0.0)]\n"
                "))\n"
                "carve_rim = slab_outside(\n"
                "    carve_outline.makeOffset2D(-CARVE_EDGE_RIM, join=0),\n"
                "    carve_outline.BoundBox,\n"
                "    -CARVE_DEPTH,\n"
                "    CARVE_DEPTH + 1.0,\n"
                ")\n"
                "body_shape = require_shape(\n"
                '    body_shape.cut(carve_rim), "carved top rim strip"\n'
                ")\n"
            )
        if body.stepped_top is not None:
            # Each step: everything outside its boundary cut down to its
            # depth, the outermost the deepest (geometry.body.steps).
            for index, (boundary, depth) in enumerate(body.stepped_top.bands()):
                lines.append(
                    f"step_boundary = {outline_literal(boundary)}\n"
                    "step_face = Part.Face(Part.makePolygon(\n"
                    "    [App.Vector(x, y, 0.0) for x, y in step_boundary]\n"
                    "    + [App.Vector(*step_boundary[0], 0.0)]\n"
                    "))\n"
                    f"step_depth = {depth!r}\n"
                    "step_inner = step_face.extrude(\n"
                    "    App.Vector(0.0, 0.0, step_depth + 2.0)\n"
                    ")\n"
                    "step_inner.translate(App.Vector(0.0, 0.0, -step_depth - 1.0))\n"
                    "body_box = body_shape.BoundBox\n"
                    "step_ring = Part.makeBox(\n"
                    "    body_box.XLength + 40.0,\n"
                    "    body_box.YLength + 40.0,\n"
                    "    step_depth + 1.0,\n"
                    "    App.Vector(\n"
                    "        body_box.XMin - 20.0, body_box.YMin - 20.0, -step_depth\n"
                    "    ),\n"
                    ").cut(step_inner)\n"
                    "body_shape = require_shape(\n"
                    f'    body_shape.cut(step_ring), "stepped top step {index + 1}"\n'
                    ")\n"
                )
        lines += _body_edge_lines(body, outline_literal)
        lines += carve_lines
        if body.cap_thickness > 0.0:
            lines += _cap_split_lines(body, outline_literal)
        if neck_through is None:
            lines.append(
                "body_feature = document.addObject(\n"
                f'    "Part::Feature", "{object_name}"\n'
                ")\n"
            )
            lines.append("body_feature.Shape = body_shape\n")
        elif neck_through.width is None:
            # One piece with the neck: the whole body, no glue lines.
            lines.append(
                "neck_block_feature = document.addObject(\n"
                '    "Part::Feature", "Body"\n'
                ")\n"
                "neck_block_feature.Shape = body_shape\n"
                "neck_block_feature.Label = 'Body (one piece with the neck)'\n"
            )
        else:
            # Split along the glue lines: the block joins the neck (whose
            # heel already runs on into it), each wing is its own part.
            half = neck_through.width / 2.0
            lines.append(
                f"glue_half = {half!r}\n"
                "body_box = body_shape.BoundBox\n"
                "def glue_box(y_low, y_high):\n"
                "    return Part.makeBox(\n"
                "        body_box.XLength + 20.0, y_high - y_low,\n"
                "        body_box.ZLength + 20.0,\n"
                "        App.Vector(\n"
                "            body_box.XMin - 10.0, y_low, body_box.ZMin - 10.0\n"
                "        ),\n"
                "    )\n"
                # Its own object, one piece of wood with the neck: a fuse
                # fails on the neck loft's faces lying in the block's top and
                # bottom planes.
                "neck_block_feature = document.addObject(\n"
                '    "Part::Feature", "Neck_block"\n'
                ")\n"
                "neck_block_feature.Shape = require_shape(\n"
                "    body_shape.common(glue_box(-glue_half, glue_half)),\n"
                '    "neck-through block",\n'
                ")\n"
                "neck_block_feature.Label = (\n"
                "    'Neck-through block (one piece with the neck)'\n"
                ")\n"
            )
            for name, (low, high) in _wing_sides(neck_through).items():
                variable = f"{name.lower()}_feature"
                lines.append(
                    f"{variable} = document.addObject(\n"
                    f'    "Part::Feature", "{name}"\n'
                    ")\n"
                    f"{variable}.Shape = require_shape(\n"
                    f"    body_shape.common(glue_box({low!r}, {high!r})),\n"
                    f'    "{name} split",\n'
                    ")\n"
                )
        if body.engraving is not None and body.engraving.lines:
            # The engraving is drawn as lines on the top face, not cut:
            # a hundred-odd grooves would make the solid slow to build.
            engraved = [
                [
                    (
                        round(p.x, 3),
                        round(p.y, 3),
                        round(-carve.drop_at(p.x, p.y), 3) if carve else 0.0,
                    )
                    for p in line
                ]
                for line in body.engraving.lines
            ]
            label = f"Engraving ({body.engraving.depth:g} mm deep, drawn only)"
            lines.append(
                f"engraving_lines = {engraved!r}\n"
                "engraving_feature = document.addObject(\n"
                f'    "Part::Feature", "{object_name}_engraving"\n'
                ")\n"
                "engraving_feature.Shape = Part.Compound([\n"
                "    Part.makePolygon([App.Vector(x, y, z) for x, y, z in line])\n"
                "    for line in engraving_lines\n"
                "])\n"
                f"engraving_feature.Label = {label!r}\n"
            )
        return "".join(lines)

    @staticmethod
    def _render_truss_rod_cut(
        channel: TrussRodChannel | None,
        target: str = "neck_shape",
    ) -> str:
        """Return FreeCAD commands that subtract a rectangular rod channel.

        For a vintage rod laid in from the back only a bullet rod's trough
        behind the nut, or its hole's start and the hole drilled on from it
        under the nut: its channel is cut with its walnut
        (``_render_vintage_truss_rod``).

        ``target`` is the shape it is cut from: the neck, or the body's
        block that is one piece of wood with it.
        """
        if channel is None or (
            channel.routed_from == "back" and not channel.adjuster_boundary
        ):
            return ""

        def pieces(
            boundary: tuple[Point2D, ...], depth: float, name: str, label: str
        ) -> str:
            # A pocket is cut as a row of short boxes in one boolean. Where
            # one long box wall crosses the lofted top, FreeCAD can join its
            # approximated intersection line from two pieces with a C0
            # knot, which check(True) reports as GeomAbs_C0; a short wall's
            # line comes out in one piece. Each box reaches 5 mm above the
            # top so no face lies in it.
            xs = [point.x for point in boundary]
            ys = [point.y for point in boundary]
            length = max(xs) - min(xs)
            count = max(1, math.ceil(length / TRUSS_ROD_POCKET_PIECE_LENGTH))
            return (
                f"{name} = [\n"
                "    Part.makeBox(\n"
                f"        {length / count!r}, {max(ys) - min(ys)!r}, "
                f"{depth + 5.0!r},\n"
                f"        App.Vector({min(xs)!r} + index * {length / count!r}, "
                f"{min(ys)!r}, {-depth!r}),\n"
                "    )\n"
                f"    for index in range({count})\n"
                "]\n"
                f"{target} = require_shape(\n"
                f"    {target}.cut({name}).removeSplitter(),\n"
                f"    {label!r},\n"
                ")\n"
            )

        def drilled(bore: TrussRodBore, start: float, end: float, label: str) -> str:
            # A bore drilled by hand along the rod's axis, shown for the fit.
            return (
                "truss_rod_bore = Part.makeCylinder(\n"
                f"    {bore.diameter / 2.0!r},\n"
                f"    {end - start!r},\n"
                f"    App.Vector({start!r}, 0.0, {-bore.axis_depth!r}),\n"
                "    App.Vector(1.0, 0.0, 0.0),\n"
                ")\n"
                f"{target} = require_shape(\n"
                f"    {target}.cut(truss_rod_bore),\n"
                f"    {label!r},\n"
                ")\n"
            )

        if channel.routed_from == "back":
            hole = channel.bore
            if hole is None:
                return pieces(
                    channel.adjuster_boundary,
                    channel.adjuster_depth,
                    "truss_rod_nut_shapes",
                    "truss-rod bullet trough cut",
                )
            # A drilled bullet's hole start down to the rod's axis, the
            # hole's round floor under it and the hole on under the nut.
            return pieces(
                channel.adjuster_boundary,
                channel.axis_depth,
                "truss_rod_nut_shapes",
                "truss-rod bullet hole start cut",
            ) + drilled(
                hole,
                min(point.x for point in channel.adjuster_boundary),
                hole.end,
                "truss-rod bullet hole",
            )
        # The plain channel (one box reaching 5 mm above the top: over the
        # nut shelf the lofted top only approximates z = 0), then the step
        # and pocket at the adjusting end and a headstock-adjusted rod's
        # trough, each open to the top.
        xs = [point.x for point in channel.top_boundary]
        source = (
            "truss_rod_shape = Part.makeBox("
            f"{max(xs) - min(xs)!r}, {channel.width!r}, {channel.depth + 5.0!r}, "
            f"App.Vector({min(xs)!r}, {-channel.width / 2.0!r}, {-channel.depth!r}))\n"
            f"{target} = require_shape(\n"
            f"    {target}.cut(truss_rod_shape),\n"
            '    "truss-rod cut",\n'
            ")\n"
        )
        for index, part in enumerate(channel.pockets):
            source += pieces(
                part.boundary,
                part.depth,
                f"truss_rod_pocket_shapes_{index}",
                f"{part.name.lower()} cut",
            )
        if channel.wheel_in_neck:
            # A spoke wheel's recess, one in the neck's end out through the
            # heel end, but no further into a block that runs on.
            source += pieces(
                _spoke_wheel_opening(channel)
                if target == "neck_shape"
                else channel.adjuster_boundary,
                channel.adjuster_depth,
                "truss_rod_nut_shapes",
                "truss-rod spoke wheel recess",
            )
        elif channel.adjuster_boundary:
            source += pieces(
                channel.adjuster_boundary,
                channel.adjuster_depth,
                "truss_rod_nut_shapes",
                "truss-rod access trough cut",
            )
        if channel.bore is not None and channel.bore.routed:
            # The adjuster sleeve's bore cut from the top as a slot down to
            # its floor, out through the heel end, as Neck_top routs it.
            bore = channel.bore
            half = bore.diameter / 2.0
            end = bore.end + 1.0
            source += pieces(
                (
                    Point2D(bore.start, -half),
                    Point2D(end, -half),
                    Point2D(end, half),
                    Point2D(bore.start, half),
                ),
                bore.floor_depth,
                "truss_rod_sleeve_shapes",
                "truss-rod sleeve slot",
            )
        elif channel.bore is not None:
            # The adjuster sleeve's bore, on out through the heel end.
            bore = channel.bore
            source += drilled(bore, bore.start, bore.end + 1.0, "truss-rod sleeve bore")
        return source

    @staticmethod
    def _render_carbon_rod_cut(
        rods: CarbonRods | None, target: str = "neck_shape"
    ) -> str:
        """Return the carbon fibre bars' channels cut into the neck's top,
        or into ``target`` as the truss rod's route is.

        Each as a row of short boxes reaching 5 mm above the top, as the
        truss rod's route is (see ``_render_truss_rod_cut``).
        """
        if rods is None:
            return ""
        count = max(1, math.ceil(rods.length / TRUSS_ROD_POCKET_PIECE_LENGTH))
        piece = rods.length / count
        sides = [min(point.y for point in channel) for channel in rods.channels()]
        return (
            "# The carbon fibre bars' channels beside the truss rod.\n"
            f"carbon_rod_channel_ys = {sides!r}\n"
            "carbon_rod_channels = [\n"
            "    Part.makeBox(\n"
            f"        {piece!r}, {rods.channel_width!r}, {rods.depth + 5.0!r},\n"
            f"        App.Vector({rods.start!r} + index * {piece!r}, y, "
            f"{-rods.depth!r}),\n"
            "    )\n"
            "    for y in carbon_rod_channel_ys\n"
            f"    for index in range({count})\n"
            "]\n"
            f"{target} = require_shape(\n"
            f"    {target}.cut(carbon_rod_channels).removeSplitter(),\n"
            '    "carbon rod channels",\n'
            ")\n"
        )

    @staticmethod
    def _render_vintage_truss_rod(rod: VintageTrussRod | None) -> str:
        """Return a vintage truss rod's channel and teardrop, cut from the
        neck's back, and the walnut strip and plug over the rod in them,
        objects of their own.

        The channel is a side profile — its ceiling, the rod's side nearest
        the fretboard, curving along the rod — swept across its width, on
        out past the heel's end, or to a bullet rod's closed end, along the
        straight back alone, a bore drilled from its trough on into it; the
        teardrop a prism from the plug's floor down. The strip and the plug
        are the uncut neck's wood from the rod's back side (the plug's
        floor) down to the carved back.
        """
        if rod is None:
            return ""
        below = -VINTAGE_ROD_CUT_BELOW
        steps = max(8, math.ceil((rod.end - rod.start) / VINTAGE_ROD_STEP))
        stations = [
            rod.start + (rod.end - rod.start) * index / steps
            for index in range(steps + 1)
        ]
        # Out through the heel's end, or closed at a bullet rod's end.
        past = rod.end + 1.0 if rod.open_at_heel else rod.end

        def side(depth: Callable[[float], float], start: float) -> str:
            # The curve at -depth from start to the channel's end, on past
            # the heel's, and back along a floor well below any back.
            xs = [start, *(x for x in stations if x > start + 1e-6)]
            points = [
                *((x, -depth(x)) for x in xs),
                *(((past, -depth(rod.end)),) if rod.open_at_heel else ()),
                (past, below),
                (start, below),
            ]
            return ", ".join(
                f"App.Vector({x!r}, {-rod.width / 2.0!r}, {z!r})" for x, z in points
            )

        plug = ", ".join(
            f"App.Vector({point.x!r}, {point.y!r}, {-rod.plug_depth!r})"
            for point in rod.plug_outline
        )
        # A bullet rod, adjusted at the headstock, has no plug: its strip
        # runs the channel's whole length.
        plugged = rod.has_plug
        bore = ""
        if rod.bore_length > 0.0:
            # A bullet rod's bore along the rod, from inside its trough a
            # little into the channel, so the cuts overlap.
            x0, x1 = rod.start, rod.channel_start + 0.5
            z0, z1 = -rod.axis_depth(x0), -rod.axis_depth(x1)
            bore = (
                "vintage_bore = Part.makeCylinder(\n"
                f"    {rod.bore_diameter / 2.0!r},\n"
                f"    {math.hypot(x1 - x0, z1 - z0)!r},\n"
                f"    App.Vector({x0!r}, 0.0, {z0!r}),\n"
                f"    App.Vector({x1 - x0!r}, 0.0, {z1 - z0!r}),\n"
                ")\n"
            )
        channel = side(rod.ceiling_depth, rod.channel_start)
        cutters = ", ".join(
            (
                "vintage_channel",
                *(("vintage_plug",) if plugged else ()),
                *(("vintage_bore",) if bore else ()),
            )
        )
        return (
            "# The vintage truss rod laid in from the back: its channel"
            + (" and\n# teardrop" if plugged else "")
            + (" and\n# bore" if bore else "")
            + " cut, the walnut strip"
            + (" and plug" if plugged else "")
            + " glued in over it.\n"
            "def swept_side(points):\n"
            "    return Part.Face(Part.makePolygon(points + points[:1])).extrude(\n"
            f"        App.Vector(0.0, {rod.width!r}, 0.0)\n"
            "    )\n\n"
            f"vintage_channel = swept_side([{channel}])\n"
            f"vintage_strip = swept_side([{side(rod.strip_depth, rod.strip_start)}])\n"
            + (
                f"vintage_plug_corners = [{plug}]\n"
                "vintage_plug = Part.Face(\n"
                "    Part.makePolygon(\n"
                "        vintage_plug_corners + vintage_plug_corners[:1]\n"
                "    )\n"
                f").extrude(App.Vector(0.0, 0.0, {below + rod.plug_depth!r}))\n"
                if plugged
                else ""
            )
            + bore
            + f"vintage_cutters = [{cutters}]\n"
            # Against the lofted neck a plain boolean can fail quietly (an
            # empty walnut, the neck hardly cut), so a little fuzz is tried,
            # and a cut kept only when the walnut is there and the neck lost
            # more than the walnut: the rod's room too.
            + "uncut_neck = neck_feature.Shape.copy()\n"
            "vintage_parts = None\n"
            "for vintage_fuzz in (0.0, 0.001, 0.01):\n"
            "    attempt = uncut_neck.cut(vintage_cutters, vintage_fuzz)\n"
            "    strip = uncut_neck.common(vintage_strip, vintage_fuzz)\n"
            + (
                "    plug = uncut_neck.common(vintage_plug, vintage_fuzz)\n"
                if plugged
                else "    plug = None\n"
            )
            + "    if attempt.isNull() or not attempt.isValid():\n"
            "        continue\n"
            "    removed = uncut_neck.Volume - attempt.Volume\n"
            + (
                "    if strip.Solids and plug.Solids and (\n"
                "        removed > strip.Volume + plug.Volume\n"
                "    ):\n"
                if plugged
                else "    if strip.Solids and removed > strip.Volume:\n"
            )
            + "        vintage_parts = (attempt, strip, plug)\n"
            "        break\n"
            "if vintage_parts is None:\n"
            '    raise RuntimeError("vintage truss-rod channel cut failed")\n'
            "neck_feature.Shape = vintage_parts[0]\n"
            "truss_rod_strip_feature = document.addObject(\n"
            '    "Part::Feature", "TrussRodStrip"\n'
            ")\n"
            "truss_rod_strip_feature.Shape = require_shape(\n"
            "    vintage_parts[1], 'walnut strip'\n"
            ")\n"
            "truss_rod_strip_feature.Label = 'Walnut strip'\n"
            + (
                "truss_rod_plug_feature = document.addObject(\n"
                '    "Part::Feature", "TrussRodPlug"\n'
                ")\n"
                "truss_rod_plug_feature.Shape = require_shape(\n"
                "    vintage_parts[2], 'walnut teardrop plug'\n"
                ")\n"
                "truss_rod_plug_feature.Label = 'Walnut teardrop plug'\n"
                if plugged
                else ""
            )
        )

    @staticmethod
    def _render_nut_jig(jig: NutSlotJig | None) -> str:
        """Return the nut-slot filing jig standing against the nut's face,
        an object of its own (a tool, not in the STEP model)."""
        if jig is None:
            return ""
        corners = ", ".join(
            f"App.Vector({x!r}, {y!r}, {z!r})"
            for x, y, z in (jig.placed(point) for point in jig.outline)
        )
        dx, dy = jig.toward_bridge
        return (
            "# The nut-slot filing jig, standing against the nut's face.\n"
            f"nut_jig_corners = [{corners}]\n"
            "nut_jig_feature = document.addObject(\n"
            '    "Part::Feature", "NutSlotJig"\n'
            ")\n"
            "nut_jig_feature.Shape = Part.Face(\n"
            "    Part.makePolygon(nut_jig_corners + nut_jig_corners[:1])\n"
            f").extrude(App.Vector({dx * jig.thickness!r}, "
            f"{dy * jig.thickness!r}, 0.0))\n"
            "nut_jig_feature.Label = 'Nut-slot filing jig'\n"
        )

    @staticmethod
    def _render_carbon_rods(rods: CarbonRods | None) -> str:
        """Return the carbon fibre bars themselves, an object of their own."""
        if rods is None:
            return ""
        return (
            "carbon_rods_feature = document.addObject(\n"
            '    "Part::Feature", "CarbonRods"\n'
            ")\n"
            "carbon_rods_feature.Shape = Part.makeCompound([\n"
            "    Part.makeBox(\n"
            f"        {rods.length!r}, {rods.width!r}, {rods.depth!r},\n"
            f"        App.Vector({rods.start!r}, y - {rods.width / 2.0!r}, "
            f"{-rods.depth!r}),\n"
            "    )\n"
            f"    for y in ({rods.offset!r}, {-rods.offset!r})\n"
            "])\n"
            "carbon_rods_feature.Label = 'Carbon fibre reinforcement'\n"
        )

    def write_script(self, path: Path, source: str) -> None:
        """Write generated FreeCAD source using UTF-8 encoding.

        Args:
            path: Destination ``.py`` or ``.FCMacro`` path.
            source: Script returned by a render method.
        """
        if path.suffix not in {".py", ".FCMacro"}:
            raise FreeCADBackendError(
                "FreeCAD scripts must use a .py or .FCMacro suffix."
            )
        path.write_text(source, encoding="utf-8")

    @classmethod
    def neck_loft_rows(
        cls,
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
        neck_rows = tuple(cls._close_neck_row(row) for row in neck_surface.mesh.rows)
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
            transition_sections = cls._headstock_transition_sections(
                headstock,
                neck_surface,
                joint_fillet_radius,
            )
            # The transition's own last row is built 2 mm past
            # nut_transition_length (see _headstock_transition_sections's
            # blend_end — the small margin keeps this loft's internal seam
            # clear of the truss-rod channel, which starts its cut exactly
            # at nut_transition_length), not at the nut — it now carries
            # the neck's usual rise from the nut to full thickness too, so
            # the splice picks the neck's own stations back up only past
            # that point, not past x = 0.
            # (At least NECK_SPLICE_GAP past the transition's last row: a
            # station of the neck's own a hair past it bent the loft
            # sharply between the two.)
            _, blend_end = cls._headstock_blend_span(headstock, neck_surface)
            first_unblended_index = next(
                index
                for index, position in enumerate(neck_surface.station_positions)
                if position > blend_end + NECK_SPLICE_GAP
            )
            neck_rows = transition_sections + tuple(
                cls._close_neck_row(row)
                for row in neck_surface.mesh.rows[first_unblended_index:]
            )
        if volute is not None:
            neck_rows = tuple(cls._with_volute(row, volute) for row in neck_rows)
        return tuple(cls._points_apart(row) for row in neck_rows)

    @staticmethod
    def _points_apart(row: tuple[Point3D, ...]) -> tuple[Point3D, ...]:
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

    @staticmethod
    def _with_volute(row: tuple[Point3D, ...], volute: Volute) -> tuple[Point3D, ...]:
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

    @staticmethod
    def _close_neck_row(row: tuple[Point3D, ...]) -> tuple[Point3D, ...]:
        """Return one consistent-profile neck-back loft section.

        A FreeCAD Part loft requires corresponding profiles to retain the
        same edge structure. The heel therefore uses the same sampled profile
        as the playing neck, its points spread so the mounting area is a
        rectangle: square sides and a flat bottom.
        """
        return row

    @staticmethod
    def _close_fretboard_row(row: tuple[Point3D, ...]) -> tuple[Point3D, ...]:
        """Close one radiused fretboard section across its flat underside."""
        first = row[0]
        last = row[-1]
        return (*row, Point3D(last.x, last.y, 0.0), Point3D(first.x, first.y, 0.0))

    def _render_loft_script(
        self,
        rows: tuple[tuple[Point3D, ...], ...],
        document_name: str,
        object_name: str,
        fcstd_path: Path | None,
        step_path: Path | None,
    ) -> str:
        """Return common FreeCAD loft source for closed section rows."""
        self._validate_identifier(document_name, "document")
        self._validate_identifier(object_name, "object")
        self._validate_output_path(fcstd_path, {".fcstd"}, "FreeCAD")
        self._validate_output_path(step_path, {".step", ".stp"}, "STEP")
        serialized_rows = self._serialize_rows(rows)
        output_commands = self._render_output_commands(
            fcstd_path,
            step_path,
            "[feature]",
        )

        return (
            '"""Generated by CNCguitarwizard. Do not edit manually."""\n\n'
            "import FreeCAD as App\n"
            "import Part\n\n"
            f"SECTION_POINTS = {serialized_rows}\n\n"
            "def closed_wire(points):\n"
            '    """Create one closed polygon wire from XYZ triples."""\n'
            "    vectors = [App.Vector(x, y, z) for x, y, z in points]\n"
            "    vectors.append(vectors[0])\n"
            "    return Part.makePolygon(vectors)\n\n"
            "def require_shape(shape, operation):\n"
            '    """Reject null or invalid FreeCAD operation results."""\n'
            "    if shape.isNull():\n"
            '        raise RuntimeError(f"{operation} produced a null shape")\n'
            "    if not shape.isValid():\n"
            '        raise RuntimeError(f"{operation} produced an invalid shape")\n'
            "    return shape\n\n"
            f'document = App.newDocument("{document_name}")\n'
            "sections = [closed_wire(points) for points in SECTION_POINTS]\n"
            "shape = require_shape(\n"
            "    Part.makeLoft(sections, True, False, False),\n"
            '    "loft",\n'
            ")\n"
            f'feature = document.addObject("Part::Feature", "{object_name}")\n'
            "feature.Shape = shape\n"
            "document.recompute()\n"
            f"{output_commands}"
        )

    @staticmethod
    def _render_output_commands(
        fcstd_path: Path | None,
        step_path: Path | None,
        step_objects: str,
    ) -> str:
        """Return optional FreeCAD document and STEP export commands.

        Each is written under its own name (``fcstd_path``'s and
        ``step_path``'s) beside the script, wherever it is run: the local
        build's folder, or the one a script made in the browser was saved
        to (its paths there the browser's own); FreeCAD's working folder
        where it is run with no file of its own.
        """
        commands: list[str] = []
        if fcstd_path is not None:
            name = json.dumps(fcstd_path.name)
            commands.append(f"document.saveAs(os.path.join(OUTPUT_FOLDER, {name}))")
        if step_path is not None:
            name = json.dumps(step_path.name)
            commands.append(
                f"Part.export({step_objects}, os.path.join(OUTPUT_FOLDER, {name}))"
            )
        if not commands:
            return ""
        return (
            "import os\n"
            "# Beside this script, wherever it is run.\n"
            "OUTPUT_FOLDER = (\n"
            "    os.path.dirname(os.path.abspath(__file__))\n"
            '    if "__file__" in globals()\n'
            "    else os.getcwd()\n"
            ")\n" + "\n".join(commands) + "\n"
        )

    @staticmethod
    def _serialize_rows(rows: tuple[tuple[Point3D, ...], ...]) -> str:
        """Return compact deterministic JSON for section coordinates.

        Rounded to ``SERIAL_DECIMALS`` (a tenth of a micron), which keeps
        the script far shorter than full floats would.
        """
        return json.dumps(
            [
                [
                    [
                        round(point.x, SERIAL_DECIMALS),
                        round(point.y, SERIAL_DECIMALS),
                        round(point.z, SERIAL_DECIMALS),
                    ]
                    for point in row
                ]
                for row in rows
            ],
            separators=(",", ":"),
        )

    @staticmethod
    def _serialize_points(points: tuple[Point3D, ...]) -> str:
        """Return compact deterministic JSON for three-dimensional points."""
        return json.dumps(
            [
                [
                    round(point.x, SERIAL_DECIMALS),
                    round(point.y, SERIAL_DECIMALS),
                    round(point.z, SERIAL_DECIMALS),
                ]
                for point in points
            ],
            separators=(",", ":"),
        )

    @staticmethod
    def _validate_identifier(value: str, label: str) -> None:
        """Reject names that are unsafe in generated source and FreeCAD."""
        if not _VALID_IDENTIFIER.fullmatch(value):
            raise FreeCADBackendError(
                f"FreeCAD {label} name must be a valid identifier."
            )

    @staticmethod
    def _validate_output_path(
        path: Path | None,
        allowed_suffixes: set[str],
        label: str,
    ) -> None:
        """Reject output paths with a format-specific invalid suffix."""
        if path is not None and path.suffix.lower() not in allowed_suffixes:
            suffixes = " or ".join(sorted(allowed_suffixes))
            raise FreeCADBackendError(
                f"{label} output path must use a {suffixes} suffix."
            )

    @staticmethod
    def _validate_truss_rod_channel(
        surface: NeckBackSurface,
        channel: TrussRodChannel | None,
    ) -> None:
        """Ensure an optional channel belongs to and remains within the neck."""
        if channel is None:
            return
        if channel.neck_outline != surface.neck_outline:
            raise FreeCADBackendError(
                "Truss-rod channel and neck surface must share an outline."
            )
        if channel.depth >= surface.first_fret_thickness:
            raise FreeCADBackendError(
                "Truss-rod channel must leave wood beneath its floor."
            )

    @staticmethod
    def _validate_tuner_layout(
        headstock: HeadstockSolid | None,
        layout: TunerLayout | None,
        chamfer_depth: float,
    ) -> None:
        """Ensure optional tuner holes belong to the exported headstock."""
        if layout is None:
            return
        if headstock is None:
            raise FreeCADBackendError("Tuner-hole export requires a headstock solid.")
        if layout.headstock != headstock.plan:
            raise FreeCADBackendError(
                "Tuner layout and headstock solid must share a plan."
            )
        if (
            not math.isfinite(chamfer_depth)
            or chamfer_depth < 0.0
            or chamfer_depth >= headstock.thickness
        ):
            raise FreeCADBackendError(
                "Tuner chamfer depth must be non-negative and less than "
                "the headstock thickness."
            )

    @staticmethod
    def _validate_headstock_join(
        neck_surface: NeckBackSurface,
        headstock: HeadstockSolid | None,
        join_to_neck: bool,
    ) -> None:
        """Ensure an optional headstock fusion has compatible geometry."""
        if not join_to_neck:
            return
        if headstock is None:
            raise FreeCADBackendError(
                "Joining the headstock requires a headstock solid."
            )
        if not math.isclose(
            headstock.plan.nut_width,
            neck_surface.neck_outline.nut_width,
        ):
            raise FreeCADBackendError(
                "Joined headstock and neck must share a nut width."
            )

    @staticmethod
    def _validate_fret_slots(
        surface: FretboardSurface,
        layout: FretLayout | None,
        slot_width: float,
        slot_depth: float,
    ) -> None:
        """Ensure optional fret slots match and remain within the fretboard."""
        if layout is None:
            return
        dimensions = (slot_width, slot_depth)
        if not all(math.isfinite(value) and value > 0.0 for value in dimensions):
            raise FreeCADBackendError(
                "Fret-slot width and depth must be finite and positive."
            )
        if not math.isclose(
            layout.fretboard.scale_length,
            surface.scale_length,
        ):
            raise FreeCADBackendError(
                "Fret layout and fretboard surface must share a scale length."
            )
        if layout.fret_count != surface.fret_count:
            raise FreeCADBackendError(
                "Fret layout and fretboard surface must share a fret count."
            )
        surface_positions = surface.station_positions[1 : surface.fret_count + 1]
        # Where each slot crosses the centreline (a slot cut short at a
        # board's end there is no longer centred on it).
        layout_positions = tuple(
            slot.start.x
            + (slot.end.x - slot.start.x)
            * (0.0 - slot.start.y)
            / (slot.end.y - slot.start.y)
            if abs(slot.end.y - slot.start.y) > 1e-9
            else (slot.start.x + slot.end.x) / 2.0
            for slot in layout.slots
        )
        if any(
            not math.isclose(surface_position, layout_position)
            for surface_position, layout_position in zip(
                surface_positions,
                layout_positions,
                strict=True,
            )
        ):
            raise FreeCADBackendError(
                "Fret layout positions do not match the fretboard surface."
            )
        minimum_thickness = min(point.z for row in surface.mesh.rows for point in row)
        if slot_depth >= minimum_thickness:
            raise FreeCADBackendError(
                "Fret slots must leave material beneath their floors."
            )

    @staticmethod
    def _validate_inlay_layout(
        surface: FretboardSurface,
        layout: InlayLayout | None,
    ) -> None:
        """Ensure an optional inlay layout was built from this surface."""
        if layout is None:
            return
        if layout.fretboard_surface is not surface:
            raise FreeCADBackendError(
                "Inlay layout must be built from the same fretboard surface."
            )


HEEL_TRIM_SLACK = 0.02
"""How far, in mm, a round heel end's trim lies past the heel's sides, and
its curve in from the neck's end, so a cut is not left to faces that only
touch."""

EDGE_LAYER = 1.0
"""Height of the layers a roundover or contour is modelled in, in mm."""

SERIAL_DECIMALS = 4
"""Decimals the script's coordinate data are written to (0.1 micron)."""

CARVE_SURFACE_SPACING = 4.0
"""Spacing of the heights the FreeCAD model's carved top is built from, in
mm: coarser is lighter, finer follows a steep fall more closely."""

CARVE_PLATEAU_LIFT = 0.3
"""How far above the flat plateau the FreeCAD model's carve surface
stands, in mm: the first 0.3 mm of the fall's start is left (the G-code
cuts it), and the cut crosses the top cleanly instead of nearly tangent,
where it failed quietly."""


def _spoke_wheel_opening(channel: TrussRodChannel) -> tuple[Point2D, ...]:
    """Return a spoke wheel's recess in the neck in plan, one in its end 1 mm
    on out past the heel end, so that no face of the cut lies in the end's."""
    heel_end = channel.neck_outline.heel_end_position
    return tuple(
        Point2D(p.x + 1.0, p.y) if p.x >= heel_end else p
        for p in channel.adjuster_boundary
    )


def _wing_sides(neck_through: NeckThrough) -> dict[str, tuple[float, float]]:
    """Return each side's wing name and the Y range it is split off over.

    One object a side, however many pieces the glue line leaves it; none
    for a one-piece instrument.
    """
    if neck_through.width is None:
        return {}
    half = neck_through.width / 2.0
    sides: dict[str, tuple[float, float]] = {}
    for wing in neck_through.wings:
        # A second piece (``Wing_bass_2``) joins its side's object.
        name = "_".join(wing.name.split("_")[:2])
        ys = [point.y for point in wing.outline]
        if min(ys) >= 0.0:
            reach = (half, max(ys) + 10.0)
        else:
            reach = (min(ys) - 10.0, -half)
        low, high = sides.get(name, reach)
        sides[name] = (min(low, reach[0]), max(high, reach[1]))
    return sides


def _carve_removed(carve: CarvedTop) -> float:
    """Return about how much wood (mm³) ``carve`` takes off the body."""
    removed = 0.0
    for j, row in enumerate(carve.drops):
        for i, drop in enumerate(row):
            point = Point2D(carve.x0 + i * CELL, carve.y0 + j * CELL)
            if drop > 0.0 and point_in_polygon(point, carve.outline):
                removed += drop * CELL * CELL
    return removed


def _carve_poles(
    rows: list[list[tuple[float, float, float]]],
) -> list[list[tuple[float, float, float]]]:
    """Return a carved top's heights as a cubic B-spline's control points.

    A uniform cubic B-spline sits at about a (1, 4, 1) / 6 average of its
    control points each way, which rounds a steep fall off a little; the
    heights are sharpened by that difference once, each control point then
    held between the lowest and highest height round it, so the surface
    follows the heights closely and still cannot ripple past them.
    """
    heights = [[z for _, _, z in row] for row in rows]
    count_y, count_x = len(heights), len(heights[0])

    def at(j: int, i: int) -> float:
        return heights[min(max(j, 0), count_y - 1)][min(max(i, 0), count_x - 1)]

    poles: list[list[tuple[float, float, float]]] = []
    for j, row in enumerate(rows):
        pole_row = []
        for i, (x, y, z) in enumerate(row):
            near = [at(j + dj, i + di) for dj in (-1, 0, 1) for di in (-1, 0, 1)]
            smoothed = (
                sum(
                    at(j + dj, i + di)
                    * (4.0 if dj == 0 else 1.0)
                    * (4.0 if di == 0 else 1.0)
                    for dj in (-1, 0, 1)
                    for di in (-1, 0, 1)
                )
                / 36.0
            )
            sharp = min(max(2.0 * z - smoothed, min(near)), max(near))
            pole_row.append((x, y, sharp))
        poles.append(pole_row)
    return poles


CARVE_HOLD_PASSES = 30
"""Most passes raising the carve surface's control points (``_carve_held_up``)."""

CARVE_HOLD_STEPS = (0.0, 0.25, 0.5, 0.75)
"""Where between neighbouring control points the carve surface is held up."""


def _cubic_weights(t: float) -> tuple[tuple[int, float], ...]:
    """Return a uniform cubic's control point offsets and weights at ``t``."""
    return (
        (-1, (1.0 - t) ** 3 / 6.0),
        (0, (3.0 * t**3 - 6.0 * t * t + 4.0) / 6.0),
        (1, (-3.0 * t**3 + 3.0 * t * t + 3.0 * t + 1.0) / 6.0),
        (2, t**3 / 6.0),
    )


def _carve_held_up(
    poles: list[list[tuple[float, float, float]]], carve: CarvedTop
) -> list[list[tuple[float, float, float]]]:
    """Return ``poles`` raised so their surface never dips under ``carve``.

    A cubic cannot turn as sharply as the top falls where the plateau
    comes near the edge (a pickup by a cutaway falls the whole depth in
    a few mm), and smoothing that corner it dipped into the flat, under a
    pickup ring's corner. So at every control point and at the
    ``CARVE_HOLD_STEPS`` between them the surface (a uniform cubic's
    blend there) is held at or above the carve: each pass,
    every point still below it asks its control points for the least
    rise that lifts it there, each takes the most asked, until none is
    below. The model is then never cut deeper than the top (only a little
    shallower where the fall is too sharp to follow), and away from the
    clamped borders, which lie past the body.
    """
    heights = [[z for _, _, z in row] for row in poles]
    count_y, count_x = len(heights), len(heights[0])
    if count_y < 6 or count_x < 6:
        return poles
    x0, y0 = poles[0][0][0], poles[0][0][1]
    dx, dy = poles[0][1][0] - x0, poles[1][0][1] - y0
    checks = []
    for j in range(1, count_y - 3):
        for step_y in CARVE_HOLD_STEPS:
            weights_y = _cubic_weights(step_y)
            for i in range(1, count_x - 3):
                for step_x in CARVE_HOLD_STEPS:
                    weights_x = _cubic_weights(step_x)
                    x = x0 + (i + step_x) * dx
                    y = y0 + (j + step_y) * dy
                    blend = [
                        (j + oy, i + ox, wy * wx)
                        for oy, wy in weights_y
                        for ox, wx in weights_x
                        if wy * wx > 0.0
                    ]
                    norm = sum(w * w for _, _, w in blend)
                    checks.append((-carve.drop_at(x, y), blend, norm))
    for _ in range(CARVE_HOLD_PASSES):
        rises: dict[tuple[int, int], float] = {}
        for target, blend, norm in checks:
            short = target - sum(w * heights[a][b] for a, b, w in blend)
            if short > 0.005:
                for a, b, w in blend:
                    rise = short * w / norm
                    if rise > rises.get((a, b), 0.0):
                        rises[(a, b)] = rise
        if not rises:
            break
        for (a, b), rise in rises.items():
            heights[a][b] += rise
    return [
        [(x, y, heights[j][i]) for i, (x, y, _) in enumerate(row)]
        for j, row in enumerate(poles)
    ]


GROOVE_LOFT_SECTIONS = 12
"""How many spans scooped grooves are lofted in across each groove: a
section every 15 degrees round the bit, so its round end comes out
round."""

GROOVE_LOFT_OVERLAP = 0.01
"""How far, in mm, each scooped groove's loft reaches into its
neighbour's: two grooves that only touched shared a face, and FreeCAD's
boolean then left one of them uncut. The strip is a hair of the
neighbour's own cut, so the grooves come out as they are."""


def _grooves_cut_lines(grooves: ScoopedGrooves, label: str) -> list[str]:
    """Return script lines cutting scooped grooves (a Lion's Claw).

    Each groove as its flat-bottomed bit cuts it: a solid lofted through
    sections along the neck across it, each the bit's path where its edge
    passes (full depth from the grooves' front, then the quarter circle
    up to the top face), moved on by how far the bit reaches past its
    centre there, so its end comes out round on the top and a ridge rises
    between two grooves.
    """
    centres = [round(centre, 4) for centre in grooves.centres]
    return [
        "groove_lofts = []\n",
        f"for groove_centre in {centres!r}:\n",
        "    groove_sections = []\n",
        f"    for k in range({GROOVE_LOFT_SECTIONS} + 1):\n",
        f"        angle = math.pi * (k / {GROOVE_LOFT_SECTIONS} - 0.5)\n",
        f"        across = {grooves.radius + GROOVE_LOFT_OVERLAP!r}"
        " * math.sin(angle)\n",
        "        y = groove_centre + across\n",
        # Where the bit starts lifting, moved on by its reach at y.
        f"        lift = {grooves.scoop_start!r} + math.sqrt(\n",
        f"            max(0.0, {grooves.radius!r} ** 2 - across**2)\n",
        "        )\n",
        f"        depth = {grooves.depth!r}\n",
        "        corners = [\n",
        f"            App.Vector({grooves.front!r}, y, body_overcut),\n",
        f"            App.Vector({grooves.front!r}, y, -depth),\n",
        "            App.Vector(lift, y, -depth),\n",
        "            App.Vector(lift + depth, y, 0.0),\n",
        "            App.Vector(lift + depth, y, body_overcut),\n",
        "        ]\n",
        "        quarter = App.Vector(\n",
        "            lift + depth * math.sin(math.pi / 4.0), y,\n",
        "            -depth * math.cos(math.pi / 4.0),\n",
        "        )\n",
        "        groove_sections.append(Part.Wire([\n",
        "            Part.LineSegment(corners[0], corners[1]).toShape(),\n",
        "            Part.LineSegment(corners[1], corners[2]).toShape(),\n",
        "            Part.Arc(corners[2], quarter, corners[3]).toShape(),\n",
        "            Part.LineSegment(corners[3], corners[4]).toShape(),\n",
        "            Part.LineSegment(corners[4], corners[0]).toShape(),\n",
        "        ]))\n",
        "    groove_lofts.append(Part.makeLoft(groove_sections, True, False))\n",
        # Each reaching a hair into the next, all in one boolean.
        f"body_shape = require_shape(body_shape.cut(groove_lofts), {label!r})\n",
    ]


def _cap_split_lines(
    body: BodySolid, outline_literal: Callable[[Iterable[Point2D]], str]
) -> list[str]:
    """Return FreeCAD commands that split off a separate top.

    Everything above the cap's underside becomes the ``Top`` object (the
    cap, glued on); ``body_shape`` keeps the core, and its own routes are
    cut down into it from that plane: each starts a hair above it, which
    the cap no longer fills, so no face of the cut lies in the split's.
    """
    lines = [
        f"CAP_THICKNESS = {body.cap_thickness!r}\n",
        "# The separate top: everything above its underside.\n",
        "body_box = body_shape.BoundBox\n",
        "cap_box = Part.makeBox(\n",
        "    body_box.XLength + 20.0,\n",
        "    body_box.YLength + 20.0,\n",
        "    body_box.ZMax + CAP_THICKNESS + 10.0,\n",
        "    App.Vector(body_box.XMin - 10.0, body_box.YMin - 10.0, -CAP_THICKNESS),\n",
        ")\n",
        "cap_feature = document.addObject('Part::Feature', 'Top')\n",
        "cap_feature.Shape = require_shape(body_shape.common(cap_box), 'top split')\n",
        f"cap_feature.Label = 'Top (glued on, {body.cap_thickness:g} mm)'\n",
        "body_shape = require_shape(body_shape.cut(cap_box), 'core split')\n",
    ]
    if body.core_cavities:
        lines.append(
            "# The core's own routes, hidden under the top: each down from\n"
            "# its underside.\n"
            "CORE_CUTTERS = []\n"
            "def core_tool(outline_points, depth):\n"
            "    profile = [\n"
            "        App.Vector(x, y, -CAP_THICKNESS + body_overcut)\n"
            "        for x, y in outline_points\n"
            "    ]\n"
            "    profile.append(profile[0])\n"
            "    return Part.Face(Part.makePolygon(profile)).extrude(\n"
            "        App.Vector(0.0, 0.0, -(depth + body_overcut))\n"
            "    )\n"
        )
        for cavity in body.core_cavities:
            lines.append(
                f"# {cavity.name.lower()}\n"
                f"CORE_CUTTERS.append(core_tool({outline_literal(cavity.outline)}, "
                f"{cavity.depth!r}))\n"
            )
        lines.append(
            "body_shape = require_shape(\n"
            "    body_shape.cut(CORE_CUTTERS), 'routes under the top'\n"
            ")\n"
        )
    return lines


def _body_edge_lines(
    body: BodySolid, outline_literal: Callable[[Iterable[Point2D]], str]
) -> list[str]:
    """Return script lines modelling the edge finishes and contours.

    FreeCAD's own fillet fails on outlines with pointed horns and tight
    cutaways, so a roundover is modelled as ``EDGE_LAYER``-thick rings,
    each trimmed back to the inset the fillet has at that depth (with
    FreeCAD's 2D offset, which copes with sharp corners); a binding
    channel is one such ring. Contours are terraced the same way from
    their depth map, and every layer is cut in one boolean. The G-code
    cuts the true surfaces.
    """
    top, back = body.top_edge, body.back_edge
    if (
        not (top.radius or back.radius or top.has_binding or back.has_binding)
        and not body.contours
    ):
        return []
    lines = [
        "body_outline_face = Part.Face(Part.makePolygon(\n"
        "    [App.Vector(x, y, 0.0) for x, y in BODY_OUTLINE_POINTS]\n"
        "    + [App.Vector(*BODY_OUTLINE_POINTS[0], 0.0)]\n"
        "))\n",
        "body_box = body_outline_face.BoundBox\n",
        "edge_cutters = []\n",
        "def edge_ring(inset, z_top, z_bottom, square=()):\n",
        "    # Everything outside the outline inset by `inset`, between two\n",
        "    # heights, but in the `square` regions (the roundover stopped\n",
        "    # short of a neck plate, or eased round a cover).\n",
        "    inner = body_outline_face.makeOffset2D(-inset, join=0) if inset > 1e-3 "
        "else body_outline_face\n",
        "    ring = slab_outside(inner, body_box, z_bottom, z_top - z_bottom)\n",
        "    for points in square:\n",
        "        region = Part.Face(Part.makePolygon(\n",
        "            [App.Vector(x, y, z_bottom - 1.0) for x, y in points]\n",
        "            + [App.Vector(*points[0], z_bottom - 1.0)]\n",
        "        ))\n",
        "        rise = App.Vector(0.0, 0.0, z_top - z_bottom + 2.0)\n",
        "        ring = ring.cut(region.extrude(rise))\n",
        "    edge_cutters.append(ring)\n",
        "def terrace(outline_points, z_top, z_bottom):\n",
        "    face = Part.Face(Part.makePolygon(\n",
        "        [App.Vector(x, y, z_bottom) for x, y in outline_points]\n",
        "        + [App.Vector(*outline_points[0], z_bottom)]\n",
        "    ))\n",
        "    if face.isValid():\n",
        "        rise = App.Vector(0.0, 0.0, z_top - z_bottom)\n",
        "        edge_cutters.append(face.extrude(rise))\n",
    ]
    for face, edge in (("top", top), ("back", back)):
        # Depth d below this face maps to model Z.
        # A carved top's edge work sits on its rim, the carve's height down;
        # a stepped top's on its outermost band.
        rim = body.top_edge_drop

        def z_of(depth: float, face: str = face, rim: float = rim) -> float:
            return -(depth + rim) if face == "top" else -body.thickness + depth

        if edge.radius > 0.0:
            # The regions the full roundover stops short of: a neck
            # plate's, and every stretch it eases along (round a cover),
            # cut there on its own, band by band.
            skipped = (*edge.square, *(stretch.region() for stretch in edge.eased))
            square = (
                ", [" + ", ".join(outline_literal(r) for r in skipped) + "]"
                if skipped
                else ""
            )
            layers = max(4, math.ceil(edge.radius / EDGE_LAYER))
            for index in range(layers):
                upper = edge.radius * index / layers
                lower = edge.radius * (index + 1) / layers
                middle = (upper + lower) / 2.0
                inset = edge.radius - math.sqrt(
                    max(0.0, edge.radius**2 - (edge.radius - middle) ** 2)
                )
                high, low = sorted((z_of(upper), z_of(lower)), reverse=True)
                if index == 0:
                    # The first ring also clears the overcut past the face.
                    high, low = (
                        (high + 0.6, low) if face == "top" else (high, low - 0.6)
                    )
                lines.append(f"edge_ring({inset!r}, {high!r}, {low!r}{square})\n")
                for stretch in edge.eased:
                    lines.append(
                        f"terrace({outline_literal(stretch.band(middle))}, "
                        f"{high!r}, {low!r})\n"
                    )
        if edge.has_binding:
            high, low = sorted((z_of(0.0), z_of(edge.binding_depth)), reverse=True)
            high, low = (high + 0.6, low) if face == "top" else (high, low - 0.6)
            lines.append(f"edge_ring({edge.binding_width!r}, {high!r}, {low!r})\n")
    for contour in body.contours:
        layers = max(2, math.ceil(contour.depth / EDGE_LAYER))
        for index in range(1, layers + 1):
            level = contour.depth * index / layers
            if contour.face == "top":
                high, low = 0.6, -level
            else:
                high, low = -body.thickness + level, -body.thickness - 0.6
            for region in contour.level_regions(level - contour.depth / layers / 2.0):
                if len(region) >= 3:
                    lines.append(
                        f"terrace({outline_literal(region)}, {high!r}, {low!r})\n"
                    )
    # One general boolean for every layer is far quicker than one cut per
    # layer.
    lines.append(
        "body_shape = require_shape(\n"
        "    body_shape.cut(edge_cutters), 'edge finishes and contours'\n"
        ")\n"
    )
    return lines


def _trimmed_row(row: tuple[Point3D, ...], amount: float) -> tuple[Point3D, ...]:
    """Return a surface row with ``amount`` taken off each end, along its plan.

    Raises:
        FreeCADBackendError: If that leaves nothing of the row.
    """

    def from_start(points: list[Point3D]) -> list[Point3D]:
        left = amount
        for index in range(len(points) - 1):
            a, b = points[index], points[index + 1]
            step = math.hypot(b.x - a.x, b.y - a.y)
            if step > left:
                t = left / step
                start = Point3D(
                    a.x + (b.x - a.x) * t,
                    a.y + (b.y - a.y) * t,
                    a.z + (b.z - a.z) * t,
                )
                return [start, *points[index + 1 :]]
            left -= step
        raise FreeCADBackendError(
            f"Taking {amount:g} mm off each end leaves nothing of a fret slot."
        )

    trimmed = from_start(list(row))
    return tuple(reversed(from_start(list(reversed(trimmed)))))


def _sheet_content(text: str) -> str:
    """Return a spreadsheet cell's content for a value written as text.

    A number stays as it is, so FreeCAD reads it as one; any other text
    gets FreeCAD's leading ``'``, so it stays text however it reads
    (``mm`` is not taken for a length).
    """
    try:
        float(text)
    except ValueError:
        return "'" + text
    return text
