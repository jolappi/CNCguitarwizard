"""Plan the two-sided machining of the Prototype001 neck.

The neck blank is planed to ``blank_thickness`` with its top face the
fretboard glue plane (model ``Z = 0``). Two dowels in the waste beyond
the headstock tip and beyond the heel, on the centerline, locate it in
both setups (a scarf blank, its headstock glued on at its angle first,
three: two beside its break line, the work zero, and the heel's):

* **top** — truss-rod channel, the 8-degree headstock face as a groove
  along its edge and a Z-limited raster inside it with the flat end mill
  (the waste beside it stays), and shallow centre marks for the tuner
  holes (which must be drilled perpendicular to the angled face, so they
  are left to a drill press with an 8-degree wedge; a flat headstock's
  are bored right through instead); on a one-piece neck
  the blank reaches up past the glue face by the fretboard's blank, and
  the board's own programs (radius, markers, fret slots) are cut into it
  first, then everything round the board milled down to the glue face;
* **back** (flipped about the centerline) — a vintage truss rod's
  curved channel and teardrop, when it is laid in from the back (the rod
  and its walnut glued in before the back is carved), a groove along the
  outline, Z-limited roughing of the neck back and headstock back inside
  it with the flat end mill, ball-nose finishing, and finally the plan
  outline cut through the remaining skin with holding tabs.

Every surface is a height function in the machine frame; the drop-cutter
offset grids in ``surfacing`` keep the tool from gouging.
"""

from __future__ import annotations

import math
from bisect import bisect_right
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Literal

from ..geometry.body import body_part
from ..geometry.neck import neck_loft_rows, side_share
from ..geometry.neck.loft import headstock_blend_span
from ..geometry.primitives import Point2D, Point3D, row_crossings
from .body import plan_body_machining
from .engraving import engraving_path, engraving_tool
from .exceptions import ToolpathError
from .fixturing import StockBounds, pin_fits, resolve_index_pins
from .fretboard import (
    INLAID_FIXTURE,
    FretboardMachiningParameters,
    fretboard_outline_polygon,
    plan_fretboard_machining,
)
from .gcode import Setup
from .operations import depth_levels, drill, pocket, profile
from .parameters import MachiningParameters, with_cutter
from .planar import offset_polygon, oriented, polygon_bounds
from .surfacing import (
    OffsetGrid,
    build_offset_grid,
    cut_groove,
    face_tips,
    interpolate_rows,
    keep_waste,
    offset_sampled_surface,
    raster_finish,
    raster_rough,
    sample_surface,
)
from .toolpath import PathBuilder, Toolpath

if TYPE_CHECKING:
    from ..geometry.neck import HeadstockSolid, TrussRodChannel, VintageTrussRod
    from ..geometry.neck.truss_rod import TrussRodBore
    from ..presets import Prototype001Geometry


def _flat_tool() -> MachiningParameters:
    return MachiningParameters(stock_margin=35.0)


def _ball_tool() -> MachiningParameters:
    return MachiningParameters(tool_tip="ball", stock_margin=35.0)


@dataclass(frozen=True, slots=True)
class NeckMachiningParameters:
    """Tools, blank and surfacing settings for the neck.

    Args:
        flat: The 6 mm flat end mill used for the truss-rod channel,
            headstock face, tuner holes or marks, roughing, and the
            outline.
        ball: The ball nose of the same diameter used to finish the back.
        blank_thickness: Planed thickness of the neck blank; ``None`` (the
            default) for the thinnest that holds the neck and headstock.
            Raised automatically when the headstock needs more.
        blank: ``"solid"`` for one plank as thick as the headstock needs;
            ``"laminated"`` to machine the neck from its own plank first
            and glue a block under the headstock end afterwards, the
            headstock then cut in programs of its own; ``"scarf"`` to
            glue the headstock on at its angle first with a scarf joint
            (``ScarfJoint``), then machine the glued blank from its break
            line (see ``plan_neck_machining``).
        skin: Wood left under the part (at the glue-plane side) outside
            the outline and along the back's edges, so the neck stays in
            its waste frame until the tabbed outline cut.
        roughing_step_over: Raster step for roughing, as a fraction of
            the tool diameter.
        back_cut: How the back is carved: ``"rough_and_finish"`` roughs it
            with the flat end mill and finishes it with the ball nose, in
            two programs (``Neck_back_rough``, ``Neck_back_finish``);
            ``"ball"`` does both with the ball nose in one (``Neck_back``),
            roughing in layers and then finishing, with no tool change.
        finishing_step_over: Raster step for the ball finish, in
            millimetres (scallop height is step² / 8r).
        face_finish_step_over: Raster step for the flat-tool pass that
            finishes the headstock face plane, in millimetres.
        grid_spacing_x: Drop-cutter grid spacing along the neck; the
            finishing raster samples the surface at this spacing too.
        grid_spacing_y: Drop-cutter grid spacing across the neck. Keep
            ``finishing_step_over`` a whole multiple of it so every pass
            runs exactly on grid rows and no interpolation is involved.
        tuner_mark_depth: Depth of the centre marks left for the tuner
            holes on the headstock face, where they are not bored (an
            angled headstock's, or holes narrower than ``flat``).
    """

    flat: MachiningParameters = field(default_factory=_flat_tool)
    ball: MachiningParameters = field(default_factory=_ball_tool)
    blank_thickness: float | None = None
    blank: Literal["solid", "laminated", "scarf"] = "solid"
    skin: float = 2.0
    roughing_step_over: float = 0.6
    back_cut: Literal["rough_and_finish", "ball"] = "rough_and_finish"
    finishing_step_over: float = 0.75
    face_finish_step_over: float = 2.0
    grid_spacing_x: float = 1.0
    grid_spacing_y: float = 0.25
    tuner_mark_depth: float = 0.5

    def __post_init__(self) -> None:
        if self.blank_thickness is not None and (
            not math.isfinite(self.blank_thickness) or self.blank_thickness <= 0.0
        ):
            raise ToolpathError("blank_thickness must be finite and positive.")
        for name, value in (
            ("skin", self.skin),
            ("finishing_step_over", self.finishing_step_over),
            ("face_finish_step_over", self.face_finish_step_over),
            ("grid_spacing_x", self.grid_spacing_x),
            ("grid_spacing_y", self.grid_spacing_y),
            ("tuner_mark_depth", self.tuner_mark_depth),
        ):
            if not math.isfinite(value) or value <= 0.0:
                raise ToolpathError(f"{name} must be finite and positive.")
        if self.blank not in ("solid", "laminated", "scarf"):
            raise ToolpathError('blank must be "solid", "laminated" or "scarf".')
        if self.back_cut not in ("rough_and_finish", "ball"):
            raise ToolpathError('back_cut must be "rough_and_finish" or "ball".')
        if not 0.0 < self.roughing_step_over <= 1.0:
            raise ToolpathError("roughing_step_over must lie in (0, 1].")
        if self.ball.tool_tip != "ball":
            raise ToolpathError("The finishing tool must be a ball nose.")

    def with_form_settings(
        self, machining: MachiningParameters
    ) -> NeckMachiningParameters:
        """Return these with the machining form's cutters: the flat end
        mill and the ball nose (``ball_cutter``), their sizes, depths and
        speeds (``with_cutter``), fed, plunged and cutting as deep a pass
        as the neck's own settings say (``neck_feed_rate``,
        ``neck_plunge_rate``, ``neck_step_down``) where it has them; and
        how far its dowels sit beyond its ends (``index_pin_distance``)."""
        cutter = replace(
            machining,
            feed_rate=machining.neck_feed_rate or machining.feed_rate,
            plunge_rate=machining.neck_plunge_rate or machining.plunge_rate,
            step_down=machining.neck_step_down or machining.step_down,
            ball_step_down=machining.neck_step_down or machining.ball_step_down,
        )
        return replace(
            self,
            flat=replace(
                with_cutter(self.flat, cutter),
                index_pin_distance=machining.index_pin_distance,
            ),
            ball=with_cutter(self.ball, cutter.ball_cutter),
        )


@dataclass(frozen=True, slots=True)
class HeadstockBlock:
    """The block glued under a plank's headstock end to make a laminated blank.

    Model frame: X from the nut (the headstock is at negative X), Y across.

    Args:
        start_x: Where the block starts, nut side: where the headstock's
            back first reaches below the plank.
        end_x: Where it ends, just past the headstock's tip (short of the
            tip's index pin, which stays in the plank alone).
        width: Its width, centred on the neck.
        thickness: Its thickness below the plank: as thick as the plank,
            or more when the headstock needs it.
    """

    start_x: float
    end_x: float
    width: float
    thickness: float

    @property
    def length(self) -> float:
        """Return the block's length along the neck."""
        return self.start_x - self.end_x


WALL_HAIR = 1e-6
"""How far to either side of a loft section's point its back is read, in mm
(``_lowest_across``)."""

SCARF_ALLOWANCE = 1.0
"""Wood, in mm, a scarf blank's headstock piece carries on each face: its
face is milled that deep, setting the break exactly behind the nut's
seat, and its back at least that deep, so a hand-sawn slope's error does
not thin the headstock."""

RISER_CLEARANCE = 2.0
"""How far, in mm, at least, a scarf blank's headstock piece hangs clear
of the spoilboard while its face is milled, the neck piece on a riser."""

PIN_SOCKET_DEPTH = 10.0
"""How deep, in mm, a scarf blank's dowel holes run on into the riser,
which holds the dowels for both faces."""

WEDGE_TIP_INSET = 10.0
"""How far, in mm, the wedge under a scarf blank's headstock face stops
short of the tip, inside the outline the cutter runs round."""

SAW_KERF = 3.0
"""What the scarf cut's saw takes, in mm, allowed for in the plank's
length."""


@dataclass(frozen=True, slots=True)
class ScarfJoint:
    """How a scarf blank's headstock piece is glued on at its angle.

    The neck piece's end is sawn into a slope at the headstock's angle,
    and the headstock piece — the offcut of the same cut, turned over —
    is glued onto it by its longer face, its sawn face then level with
    the neck's face. Its other face is the headstock's, ``SCARF_ALLOWANCE``
    proud, and meets the neck's planed face at the break line: the work
    zero. Model frame: X from the nut (the headstock at negative X), the
    glue face at Z 0.

    Args:
        angle_degrees: The slope's angle to the faces: the headstock's.
        plank: The neck piece's thickness.
        piece_thickness: The headstock piece's: the plank's, or more where
            the headstock and its allowances need it.
        break_x: Where the glued blank's face turns down onto the
            headstock piece's face: the work zero's X.
        slope_top_x: Where the slope (the glue joint) meets the neck's
            face, under the fretboard.
        slope_bottom_x: Where it meets the plank's back.
        piece_end_x: Where the headstock piece ends, just past the tip,
            room for the outline cut.
        depth: How far the piece's far end reaches below the neck's face:
            the glued blank's depth.
        riser: How thick a board, at least, lifts the neck piece while
            its face is milled, the headstock piece hanging clear.
    """

    angle_degrees: float
    plank: float
    piece_thickness: float
    break_x: float
    slope_top_x: float
    slope_bottom_x: float
    piece_end_x: float
    depth: float
    riser: float

    def back_z(self, x: float) -> float:
        """Return the glued blank's underside at ``x``, a model Z: the
        plank's back, past the slope's foot the headstock piece's glued
        face, and past the piece's end 0 (no wood)."""
        if x >= self.slope_bottom_x:
            return -self.plank
        if x < self.piece_end_x:
            return 0.0
        return (x - self.slope_top_x) * math.tan(math.radians(self.angle_degrees))


def _scarf_joint(
    headstock: HeadstockSolid, plank: float, tool_diameter: float
) -> ScarfJoint:
    """Return the scarf joint that glues an angled headstock on a
    ``plank``-thick neck piece.

    The headstock piece carries ``SCARF_ALLOWANCE`` on both faces, so it
    is the plank's own thickness unless the headstock needs more; the
    slope is its glued face, falling at the angle. It runs just past the
    tip, room for the outline cut, as a laminated blank's block does.
    """
    radians = math.radians(headstock.angle.angle_degrees)
    tangent = math.tan(radians)
    piece = max(plank, headstock.thickness + 2.0 * SCARF_ALLOWANCE)
    # How far, straight down, the piece's face lies above the headstock's
    # face plane, and its glued face below it.
    proud = SCARF_ALLOWANCE / math.cos(radians)
    glued = (piece - SCARF_ALLOWANCE) / math.cos(radians)

    def crossing(z: float, above_face: float) -> float:
        # Where the plane above_face over the face plane is at height z.
        return headstock.face_pivot_x + (z + headstock.face_drop - above_face) / tangent

    end = math.floor(-headstock.plan.reach - (tool_diameter + 2.0))
    depth = _round_up(glued - headstock.face_z(end))
    return ScarfJoint(
        angle_degrees=headstock.angle.angle_degrees,
        plank=plank,
        piece_thickness=piece,
        break_x=crossing(0.0, proud),
        slope_top_x=crossing(0.0, -glued),
        slope_bottom_x=crossing(-plank, -glued),
        piece_end_x=end,
        depth=depth,
        riser=math.ceil(depth - plank + RISER_CLEARANCE),
    )


def _scarf_pins(
    scarf: ScarfJoint,
    outline: Sequence[Point2D],
    sweep: Sequence[Point2D],
    tool: MachiningParameters,
    stock: StockBounds,
    heel_pin: tuple[float, float],
) -> tuple[tuple[tuple[float, float], ...], StockBounds]:
    """Return a scarf blank's dowels and the blank that holds them.

    Two stand beside the break line, one either side of the neck, clear
    of the back's carve, where the neck's face and the plank's back are
    both flat (each lies on the riser in turn); the third is the heel's.
    The blank runs from the headstock piece's end and is widened where
    the side dowels need it.
    """
    radius = tool.pin_diameter / 2.0
    x = max(scarf.break_x, scarf.slope_bottom_x) + radius + tool.index_pin_wall
    open_sides = StockBounds(stock.min_x, -math.inf, stock.max_x, math.inf)
    y = 0.0
    while not all(
        pin_fits(Point2D(x, side * y), outline, [sweep], tool, open_sides)
        for side in (1.0, -1.0)
    ):
        y += 0.5
    edge = radius + tool.stock_edge_margin
    blank = StockBounds(
        scarf.piece_end_x,
        min(stock.min_y, -y - edge),
        stock.max_x,
        max(stock.max_y, y + edge),
    )
    return ((x, y), (x, -y), heel_pin), blank


def _scarf_notes(
    scarf: ScarfJoint,
    headstock: HeadstockSolid,
    stock: StockBounds,
    tool: MachiningParameters,
) -> tuple[str, ...]:
    """Return how to make and fix a scarf blank: the cut, the glue-up,
    the riser and the work zero (``Neck_index_pins``' notes)."""
    radians = math.radians(scarf.angle_degrees)
    # From the plank's heel end: where the cut leaves its top and its back.
    top = stock.max_x - scarf.slope_top_x
    back = stock.max_x - scarf.slope_bottom_x
    # The piece's glued face, from the slope's top down to its far end.
    far = scarf.piece_end_x + scarf.piece_thickness * math.sin(radians)
    glued = (scarf.slope_top_x - far) / math.cos(radians)
    width = stock.width
    offcut = math.isclose(scarf.piece_thickness, scarf.plank)
    hang = scarf.riser - (scarf.depth - scarf.plank)
    return (
        (
            f"Scarf blank: one {scarf.plank:g} x {width:.0f} mm plank, at least "
            f"{top + glued + SAW_KERF:.0f} mm long. Saw it across at "
            f"{scarf.angle_degrees:g} degrees to its faces, from its top "
            f"{top:.0f} mm from the heel end to its back {back:.0f} mm from "
            "it, and plane both sawn faces flat."
            if offcut
            else f"Scarf blank: a {scarf.plank:g} x {width:.0f} mm neck plank, "
            f"at least {top:.0f} mm long on its top, its end sawn at "
            f"{scarf.angle_degrees:g} degrees down to its back {back:.0f} mm "
            f"from the heel end; and a {scarf.piece_thickness:g} x "
            f"{width:.0f} mm headstock piece, its longer face at least "
            f"{glued:.0f} mm, its end sawn at the same angle. Plane the "
            "sawn faces flat."
        ),
        (
            "Turn the offcut over"
            if offcut
            else "Turn the headstock piece so its sawn end faces up"
        )
        + " and glue its longer face onto the neck piece's slope, its thin "
        "edge at the slope's top end (a hair past it is fine), its sawn face "
        "level with the neck's face. When it has cured, plane the neck's "
        "face flat across both.",
        f"Screw a riser at least {scarf.riser:g} mm thick to the spoilboard "
        "under the neck piece, from the heel end to the slope's foot, "
        f"{scarf.slope_bottom_x - scarf.break_x:.0f} mm short of the break "
        f"line: the headstock piece hangs clear of the spoilboard by "
        f"{hang:.1f} mm at its far end; pack that gap so it does not spring. "
        "The riser stays for every program.",
        "Set X zero on the break line, where the planed face turns down onto "
        "the headstock piece (within a few millimetres: the face is milled "
        f"{SCARF_ALLOWANCE:g} mm deep, so the break falls exactly behind the "
        f"nut's {headstock.nut_seat_length:g} mm seat), Y zero on the blank's "
        "centreline and Z zero on the neck's face.",
        f"Three {tool.pin_diameter:g} mm dowels: one either side of the neck "
        "beside the break line and one beyond the heel, their holes "
        f"{PIN_SOCKET_DEPTH:g} mm on into the riser, which holds them for "
        "both faces.",
    )


@dataclass(frozen=True, slots=True)
class NeckMachiningPlan:
    """The setups that machine one neck, in running order.

    ``stock_thickness`` is the whole blank's. A laminated blank is a
    ``plank_thickness`` plank with ``headstock_block`` glued under its
    headstock end (``None`` when the plank alone is thick enough): the
    neck is cut from the plank first, and the ``headstock_*`` setups cut
    the headstock after the block is glued on, before the outline. With
    the back cut by the ball nose alone (``back_cut`` "ball") it is one
    program, ``back_rough``, and ``back_finish`` is ``None``. A vintage
    truss rod's channel and teardrop are routed from the back first
    (``back_truss_rod``), the rod and its walnut glued in before the back
    is carved; a bullet rod's channel, on the straight back alone, once
    the back is roughed (``back_truss_rod_after_rough``), before it is
    finished. A drilled bullet's hole start gets its round floor with the
    ball nose after the top (``bullet_floor``). A one-piece neck's board
    is cut into its top first (``fretboard_setups``: its radius, markers,
    fret slots, scallops). A scarf blank (``scarf``) is glued up first:
    its work zero is the break line, and its headstock's back, standing
    above the plank's, is carved in ``headstock_setups`` after the neck's.
    ``stock_length`` and ``stock_width`` leave waste round the neck to
    clamp; ``least_stock`` is the least blank the cuts and the dowels need
    (``None`` for a scarf blank).
    """

    index_pins: Setup
    top: Setup
    back_rough: Setup
    back_finish: Setup | None
    back_outline: Setup
    stock_length: float
    stock_width: float
    stock_thickness: float
    origin_x: float
    origin_y: float
    index_pin_positions: tuple[tuple[float, float], ...]
    preview_outlines: tuple[tuple[Point2D, ...], ...]
    plank_thickness: float = 0.0
    headstock_block: HeadstockBlock | None = None
    headstock_setups: tuple[Setup, ...] = ()
    top_engraving: Setup | None = None
    block_top_setups: tuple[Setup, ...] = ()
    block_back_setups: tuple[Setup, ...] = ()
    carbon_rods: Setup | None = None
    small_holes: Setup | None = None
    bullet_floor: Setup | None = None
    back_truss_rod: Setup | None = None
    back_truss_rod_after_rough: bool = False
    fretboard_setups: tuple[Setup, ...] = ()
    scarf: ScarfJoint | None = None
    least_stock: StockBounds | None = None

    @property
    def setups(self) -> tuple[Setup, ...]:
        """Return the setups in running order.

        A laminated blank's headstock programs come after the neck's own,
        once the block is glued on, and the outline last of all. A
        neck-through blank's body block (its pickup and bridge routes, its
        share of a carve) is cut with the neck's top face, and its back
        after the neck's back.
        """
        rod = () if self.back_truss_rod is None else (self.back_truss_rod,)
        after = self.back_truss_rod_after_rough
        return (
            self.index_pins,
            # A one-piece neck's board first, on the blank's untouched top.
            *self.fretboard_setups,
            self.top,
            *((self.carbon_rods,) if self.carbon_rods is not None else ()),
            *((self.small_holes,) if self.small_holes is not None else ()),
            *((self.bullet_floor,) if self.bullet_floor is not None else ()),
            *self.block_top_setups,
            *((self.top_engraving,) if self.top_engraving is not None else ()),
            *(() if after else rod),
            self.back_rough,
            *(rod if after else ()),
            *((self.back_finish,) if self.back_finish is not None else ()),
            *self.headstock_setups,
            *self.block_back_setups,
            self.back_outline,
        )


def _lettering_setup(
    geometry: Prototype001Geometry,
    frame: _Frame,
    flat: MachiningParameters,
    face_depth: Callable[[float, float], float],
    after: str,
    reference_points: tuple[tuple[float, float], ...],
    fixture: str,
) -> Setup | None:
    """Return the V-bit program for what is engraved on the headstock face
    (its lettering, lines drawn there), or ``None``.

    It follows the finished face (``face_depth``: its Z at a model point),
    so it runs right after ``after`` mills it, before the blank is turned,
    held as ``after`` is (``fixture``).
    """
    lettering = geometry.headstock_engraving
    if lettering is None:
        return None
    tool = engraving_tool(flat, lettering.depth)
    return Setup(
        "Headstock_engraving",
        f"Headstock face - engraving {lettering.depth:g} mm deep with a V-bit",
        (
            engraving_path(
                lettering,
                frame.point,
                tool,
                lambda point: face_depth(point.x, point.y),
                "Headstock engraving",
            ),
        ),
        (
            f"Same fixture, X/Y and Z zero as {after}, right after it, before "
            f"the blank is turned over; change to a {flat.engraving_tool_angle:g} "
            "degree V-bit and re-touch Z on the glue face.",
            "The bit follows the finished headstock face; its grooves come out "
            f"{tool.tool_diameter:.2f} mm wide.",
        ),
        reference_points,
        tool,
        fixture=fixture,
    )


NECK_TOP_FIXTURE = "Neck glue face up on the index pins"
"""How the glue face's programs hold the blank (``Setup.fixture``)."""

HEADSTOCK_TOP_FIXTURE = "Neck glue face up on the index pins, the block glued on"
"""How a laminated blank is held for its headstock face, once the block
is glued under it."""

CARBON_ROD_TOOL = 3.0
"""The end mill that cuts the carbon fibre bars' channels, in mm (narrower
channels take a smaller one)."""

PILOT_GUIDE_DEPTH = 2.0
"""How deep, in mm, a pilot hole narrower than the small drill is started
with it, as a guide to drill on from by hand."""

COVER_SCREW_PILOT = 1.5
"""A truss-rod cover screw's pilot hole in the headstock face, in mm."""

COVER_SCREW_DEPTH = 8.0
"""How deep a truss-rod cover screw's pilot runs into the face, in mm."""


GROOVE_ALLOWANCE = 0.5
"""Wood the groove round the neck's back leaves on its outline, in mm, for
the outline's own cut: the groove is that much wider than the cutters."""


def _round_up(depth: float) -> float:
    """Return ``depth`` rounded up to the next 0.1 mm."""
    return math.ceil(round(depth * 10.0, 6)) / 10.0


NECK_THROUGH_BLOCK = 10.0
"""The least thickness, in mm, of a block glued under a neck-through
blank's headstock: thin, as the blank is the body's thickness already and
the outline is cut through both."""


def _headstock_block(
    headstock: HeadstockSolid,
    plank: float,
    needed: float,
    tool_diameter: float,
    least: float,
) -> HeadstockBlock | None:
    """Return the block a ``plank``-thick blank needs under its headstock.

    It starts where the headstock's back first falls below the plank and
    runs just past the tip (room for the outline cut, short of the tip's
    index pin); it is as wide as the headstock plus that room either side
    and ``least`` thick, or thicker when the headstock needs more.
    ``None`` when the plank alone holds the headstock.
    """
    if needed - plank <= 1e-9:
        return None
    radians = math.radians(headstock.angle.angle_degrees)
    back_offset = headstock.thickness / math.cos(radians)
    tangent = math.tan(radians)
    # The back plane: face_z(x) - back_offset, falling toward the tip.
    if tangent > 0.0:
        start = headstock.face_pivot_x + (
            -plank + headstock.face_drop + back_offset
        ) / tangent
    else:
        start = 0.0
    start = min(0.0, math.floor(start))
    room = tool_diameter + 2.0
    end = math.floor(-headstock.plan.reach - room)
    half = max(abs(point.y) for point in headstock.plan.boundary)
    width = math.ceil(2.0 * (half + room))
    return HeadstockBlock(start, end, width, max(least, _round_up(needed - plank)))


def _nut_filler_note(truss: TrussRodChannel, shelf: float) -> tuple[str, ...]:
    """Return the note to fill the route under the nut, if it runs there.

    A headstock-adjusted rod's route starts under the nut seat, so the
    nut would rest only on the wood either side of it; a filler glued
    over the rod, flush with the seat, gives it its whole width back.
    """
    under_nut = [
        boundary
        for boundary in (truss.top_boundary, *(part.boundary for part in truss.pockets))
        if min(p.x for p in boundary) < 0.0 and max(p.x for p in boundary) > -shelf
    ]
    if not under_nut:
        return ()
    width = max(2.0 * max(abs(p.y) for p in boundary) for boundary in under_nut)
    return (
        f"The truss rod's route runs under the nut seat: after fitting the rod, "
        f"glue a wooden filler {width:g} mm wide and {round(shelf, 1):g} mm long (the "
        "nut's seat, behind the fretboard) into it over the rod, flush with "
        "the seat, before gluing the nut, so the nut sits on wood over its "
        "whole width.",
    )


def _adjuster_notes(geometry: Prototype001Geometry) -> tuple[str, ...]:
    """Return how the truss rod's adjuster is reached: a spoke wheel's in
    the neck, or one without a spoke wheel."""
    truss = geometry.truss_rod_channel
    heel_end = truss.neck_outline.heel_end_position
    if truss.wheel_recess is not None:
        front, back = truss.wheel_recess
        where, board = (
            ("the neck's end", "the fretboard's end")
            if truss.recess_in_end
            else ("the neck between its last two frets", "the fretboard")
        )
        return (
            f"The truss rod's {truss.nut_diameter:g} x {truss.nut_length:g} mm "
            f"spoke wheel turns in a recess in {where}, "
            f"{2.0 * max(p.y for p in truss.adjuster_boundary):g} mm wide, "
            f"{back - front:g} mm long and {truss.adjuster_depth:g} mm deep "
            f"from the glue face; the same recess is cut through {board} "
            "(Fretboard_outline). Lay the rod in before the fretboard is "
            "glued on, and keep glue out of the recess.",
        )
    if truss.adjustment_side == "heel" and math.isclose(truss.end_position, heel_end):
        return (
            "The route runs out through the heel's end: the rod's adjuster nut "
            "sits at the heel's end face, turned with the neck off.",
        )
    if (
        truss.adjustment_side == "nut"
        and truss.access_diameter > 0.0
        and truss.adjuster_boundary
        and truss.routed_from == "top"
    ):
        return (
            f"The truss rod's key reaches the adjuster through a "
            f"{truss.access_diameter:g} mm notch behind the nut, the open start "
            "of its hole: a key that needs it longer is drilled on by hand "
            "along the rod's axis.",
        )
    return ()


def _locking_nut_notes(geometry: Prototype001Geometry) -> tuple[str, ...]:
    """Return how to fit a locking nut or a slotted nut, if the neck has one."""
    nut = geometry.locking_nut
    if nut is None:
        return ()
    if nut.zero_fret and not nut.is_locking:
        return (
            f"Zero fret on the nut line, the nut ({nut.spec.depth:g} mm thick) "
            f"only a string guide {nut.spec.set_back:g} mm behind it: glue it "
            f"into its slot ({nut.spec.height:g} mm deep at the crown, cut in "
            "the fretboard's inlay program) and file its string slots a little "
            "below the zero fret's top; behind it the board runs on "
            f"{nut.spec.lip:g} mm, then slopes to the neck over "
            f"{nut.spec.taper:g} mm.",
        )
    if not nut.is_locking:
        return (
            f"Fender style nut, {nut.spec.depth:g} mm thick: glue it into the "
            f"slot near the fretboard's end ({nut.spec.height:g} mm deep at the "
            "crown, cut in the fretboard's inlay program), front face on the "
            f"nut line; behind it the board runs on {nut.spec.lip:g} mm, then "
            f"slopes to the neck over {nut.spec.taper:g} mm.",
        )
    seat = (
        f"it stands on the fretboard, which runs on under it {nut.shelf_height:.1f} "
        "mm thick (cut in the fretboard's outline program)"
        if nut.on_fretboard
        else f"it stands on the neck's seat on a {nut.shim:.2f} mm shim"
    )
    spacing = f"{nut.spec.screw_spacing:g} mm apart"
    screws = "two"
    if len(nut.screw_centres()) > 2:
        spacing = f"spread over {nut.spec.screw_spacing:g} mm"
        screws = str(len(nut.screw_centres()))
    front = (
        f"behind the zero fret, its front face {nut.spec.set_back:g} mm behind "
        "the nut line and its top a little below the frets' (the strings break "
        "over the zero fret)"
        if nut.zero_fret
        else "front face on the nut line"
    )
    return (
        f"{nut.spec.name} locking nut, {front}: {seat}. "
        f"Its {screws} screws' {nut.screw_diameter:g} mm pilot holes, "
        f"{nut.screw_depth:g} mm into the neck, {spacing} and "
        f"{nut.spec.set_back + nut.spec.depth / 2.0:g} mm behind the nut line, "
        "are drilled, or started, in Neck_top_small_holes.",
    )


def _overrun_truss_route(
    truss: TrussRodChannel, overrun: float
) -> list[tuple[str, tuple[Point2D, ...], float]]:
    """Return the channel, step and pocket, each run on over its neighbours.

    A round cutter leaves its radius in every corner, so where a pocket
    meets the next, narrower part of the route, its end corners would
    stand into the rod's square step and block. Each part therefore runs
    ``overrun`` (the tool's radius) on over its neighbour, deeper than
    that neighbour for that short stretch, and the pocket at the
    adjusting end runs on as far toward the adjuster (its sleeve's bore,
    or the headstock trough); only the channel's anchor end stays as
    drawn. The channel is returned first.
    """
    parts = [
        ("Truss-rod channel", truss.top_boundary, truss.depth),
        *((part.name, part.boundary, part.depth) for part in truss.pockets),
    ]
    spans = [
        (min(p.x for p in boundary), max(p.x for p in boundary))
        for _, boundary, _ in parts
    ]
    first = min(start for start, _ in spans)
    last = max(end for _, end in spans)
    heel = truss.adjustment_side == "heel"
    route = []
    for index, ((name, boundary, depth), (start, end)) in enumerate(
        zip(parts, spans, strict=True)
    ):
        # Every end that meets another part, plus the adjusting end; the
        # channel (first) keeps its anchor end.
        pocket_part = index > 0
        meets_before = start > first + 1e-9 or (not heel and pocket_part)
        meets_after = end < last - 1e-9 or (heel and pocket_part)
        before = overrun if meets_before else 0.0
        after = overrun if meets_after else 0.0
        moved = tuple(
            Point2D(
                p.x - before if abs(p.x - start) < 1e-9 else p.x + after,
                p.y,
            )
            for p in boundary
        )
        route.append((name, moved, depth))
    return route


VINTAGE_CHANNEL_STEP = 2.0
"""Longest step along a vintage truss rod's curved channel floor, in mm."""


def _vintage_rod_setup(
    rod: VintageTrussRod,
    frame: _Frame,
    thickness: float,
    tool: MachiningParameters,
    fixture_notes: tuple[str, ...],
    next_back: str,
    reference_points: tuple[tuple[float, float], ...],
    back: Callable[[float], float] | None = None,
    bullet_hole: TrussRodBore | None = None,
) -> Setup:
    """Return the vintage truss rod's routes from the blank's back.

    The teardrop for the walnut plug over the rod's anchor (a rod
    adjusted at the heel's), then the curved channel
    (``_vintage_channel``), in a blank ``thickness`` thick with Z zero on
    its back: cut down from that flat back, or with ``back`` (the
    roughed back's depth below the glue face along the centreline) from
    the roughed back, a bullet rod's. The notes say how the rod, the strip
    and the plug go in before ``next_back`` carves them with the back, and
    how the bore is drilled on from the bullet's trough, or from its hole
    (``bullet_hole``) drilled by hand under the nut.
    """
    teardrop = (
        (
            pocket(
                "Truss-rod plug teardrop",
                frame.polygon(rod.plug_outline),
                thickness - rod.plug_depth,
                tool,
            ),
        )
        if rod.has_plug
        else ()
    )
    channel = _vintage_channel(rod, frame, thickness, tool, back)
    middle = (rod.start + rod.end) / 2.0
    steps = max(2, math.ceil((rod.end - rod.channel_start) / VINTAGE_CHANNEL_STEP))
    along = [
        rod.channel_start + (rod.end - rod.channel_start) * index / steps
        for index in range(steps + 1)
    ]

    def surface(x: float) -> float:
        # The depth the channel is cut from: the blank's back, or the
        # roughed back.
        return thickness if back is None else back(x)

    strip_height = max(surface(x) - rod.strip_depth(x) for x in along)
    laid_in: tuple[str, ...]
    if rod.has_plug:
        laid_in = (
            f"Lay in the {rod.rod_diameter:g} mm rod, "
            f"{rod.end - rod.start:.0f} mm long, its anchor in the teardrop "
            "and its adjusting nut at the heel's end face.",
            f"Glue in a walnut strip {rod.width:g} mm wide, at least "
            f"{strip_height + 1.0:.0f} mm tall and "
            f"{rod.end - rod.strip_start + 1.0:.0f} mm long, from the "
            "teardrop's narrow end to the heel's end, pressed down onto the "
            f"rod; and a walnut plug in the teardrop ({rod.plug_width:g} x "
            f"{rod.plug_length:g} mm, at least "
            f"{thickness - rod.plug_depth + 1.0:.0f} mm tall) over its anchor.",
        )
    else:
        drill = (
            (
                f"Drill a {rod.bore_diameter:g} mm hole from the headstock, out "
                "of the bullet's trough behind the nut (Neck_top) along the "
                f"rod's axis, {rod.end_depth:g} mm under the glue face, into the "
                f"channel's end {rod.channel_start:.0f} mm from the nut.",
            )
            if bullet_hole is None
            else (
                f"Drill the bullet's {bullet_hole.diameter:g} mm hole by hand, "
                "out of its start behind the nut (Neck_top) along the rod's "
                f"axis, {bullet_hole.axis_depth:g} mm under the glue face (a "
                f"{bullet_hole.axis_depth - bullet_hole.diameter / 2.0:g} mm skin "
                "of wood over it, which the board covers should it break), "
                f"{bullet_hole.end - bullet_hole.start:.1f} mm on to "
                f"{bullet_hole.end:.1f} mm from the nut; then a "
                f"{rod.bore_diameter:g} mm hole on from it into the channel's "
                f"end {rod.channel_start:.0f} mm from the nut.",
            )
        )
        laid_in = (
            *drill,
            f"Lay in the {rod.rod_diameter:g} mm bullet rod, "
            f"{rod.end - rod.start:.0f} mm long: its threaded end through the "
            + (
                "hole into the bullet's trough, where the bullet nut goes on"
                if bullet_hole is None
                else f"{rod.bore_diameter:g} mm hole into the bullet's, where the "
                "bullet nut, put in through its start, goes on"
            )
            + ", its anchor in the channel's closed end by the heel.",
            f"Glue in a walnut strip {rod.width:g} mm wide, at least "
            f"{strip_height + 1.0:.0f} mm tall and "
            f"{rod.end - rod.strip_start:.0f} mm long, the channel's whole "
            "length, its ends rounded to the channel's, pressed down onto "
            "the rod and over its anchor (no plug).",
        )

    def depth(x: float) -> str:
        return f"{thickness - rod.ceiling_depth(x):.1f}"

    if rod.open_at_heel:
        where = (
            f"from {-rod.start:g} mm behind the nut out through the heel's "
            f"end, curves with the rod: {depth(rod.end)} mm deep at its ends "
            f"and {depth(middle)} mm in the middle."
        )
    else:
        cut = max(surface(x) - rod.ceiling_depth(x) for x in along)
        where = (
            f"from {rod.channel_start:.0f} to {rod.end:.0f} mm from the nut, "
            "along the neck's straight back alone (closed short of the "
            "headstock's root and the heel's rounding), curves with the rod: "
            f"{depth(rod.channel_start)} mm below Z zero at its headstock end, "
            f"{depth(rod.end)} mm at its heel end and {depth(middle)} mm in "
            "the middle"
            + (
                "."
                if back is None
                else f", cut down from the roughed back, at most {cut:.1f} mm into it."
            )
        )
    flush = "the blank's back" if back is None else "the roughed back"
    return Setup(
        "Neck_back_truss_rod",
        "Neck back - the vintage truss rod's channel"
        + (" and plug teardrop" if rod.has_plug else ""),
        (*teardrop, channel),
        (
            *fixture_notes,
            f"The truss rod's channel, {rod.width:g} mm wide on the "
            f"centreline {where} The cutter must reach "
            f"{-channel.deepest_z():.1f} mm below Z zero.",
            *laid_in,
            f"Let the glue cure, then trim the walnut flush with {flush}: "
            f"{next_back} carves it with the back.",
        ),
        reference_points,
        tool,
    )


def _vintage_channel(
    rod: VintageTrussRod,
    frame: _Frame,
    thickness: float,
    tool: MachiningParameters,
    back: Callable[[float], float] | None = None,
) -> Toolpath:
    """Return a vintage truss rod's channel, routed from the blank's back.

    The cutter runs along the channel, back and forth one depth level at
    a time, from its start (the cutter's round end there) on out past
    the heel's end, or to a bullet rod's closed end (the cutter's round
    end there too); each pass no deeper than the channel's ceiling — the
    rod's side nearest the fretboard, curving with it — so the last
    follows it. The levels are below the blank's flat back, or with
    ``back`` (the roughed back's depth below the glue face) below the
    roughed back, following it down. A cutter narrower than the channel
    runs it in lanes.

    Raises:
        ToolpathError: If the cutter is wider than the channel.
    """
    spare = rod.width - tool.tool_diameter
    if spare < -1e-9:
        raise ToolpathError(
            f"The vintage truss rod's {rod.width:g} mm channel is narrower than "
            f"the {tool.tool_diameter:g} mm cutter."
        )
    lane_count = 1 if spare <= 1e-9 else math.ceil(spare / tool.raster_spacing) + 1
    lanes = [
        0.0 if lane_count == 1 else -spare / 2.0 + spare * index / (lane_count - 1)
        for index in range(lane_count)
    ]
    start = rod.channel_start + tool.tool_radius
    end = rod.end + (tool.tool_radius + 0.5 if rod.open_at_heel else -tool.tool_radius)
    steps = max(2, math.ceil((end - start) / VINTAGE_CHANNEL_STEP))
    stations = [start + (end - start) * index / steps for index in range(steps + 1)]

    def top(x: float) -> float:
        return 0.0 if back is None else -(thickness - back(x))

    def floor(x: float) -> float:
        return -(thickness - rod.ceiling_depth(x))

    deepest = max(top(x) - floor(x) for x in stations)
    builder = PathBuilder(
        "Truss-rod channel from the back",
        safe_height=tool.safe_height,
        feed_rate=tool.feed_rate,
        plunge_rate=tool.plunge_rate,
    )
    forward = True
    for level in depth_levels(0.0, deepest, tool.step_down):
        for lane in lanes:
            run = stations if forward else stations[::-1]
            first = frame.point(Point2D(run[0], lane))
            if not builder.positioned:
                builder.rapid_to(first.x, first.y)
            else:
                # Across to the next lane in the cut, at the depth reached.
                builder.cut_to(first.x, first.y)
            builder.plunge_to(max(top(run[0]) + level, floor(run[0])))
            for x in run[1:]:
                point = frame.point(Point2D(x, lane))
                builder.cut_to(point.x, point.y, max(top(x) + level, floor(x)))
            forward = not forward
    return builder.build()


def neck_plan_polygon(geometry: Prototype001Geometry) -> tuple[Point2D, ...]:
    """Return the whole neck's plan outline: headstock, neck, and heel."""
    neck = geometry.neck_outline.boundary
    headstock = geometry.headstock.plan.boundary
    raw = [neck[1], *headstock[2:], neck[0], *reversed(neck[2:])]
    points: list[Point2D] = []
    for point in raw:
        if points and math.hypot(point.x - points[-1].x, point.y - points[-1].y) < 1e-6:
            continue
        points.append(point)
    if math.hypot(points[0].x - points[-1].x, points[0].y - points[-1].y) < 1e-6:
        points.pop()
    return tuple(points)


def plan_neck_machining(
    geometry: Prototype001Geometry,
    parameters: NeckMachiningParameters,
    body_parameters: MachiningParameters | None = None,
    fretboard: FretboardMachiningParameters | None = None,
) -> NeckMachiningPlan:
    """Return toolpaths for every machinable feature of the neck.

    The blank is as thick as the neck and headstock need — their deepest
    point below the glue face — or ``blank_thickness`` when that is more.
    A flat headstock needs no more than the neck (20 mm); an angled one
    needs a thicker blank, either one solid plank or the neck's own plank
    with a block glued under the headstock (``headstock_block``). The
    same programs cut both: they are planned for the full thickness, with
    Z zero on the blank's back — the block's underside on a laminated
    blank — so over the neck the first passes cut air.

    A neck-through blank runs on through the body as its centre block, as
    thick as the body (a deeper headstock always gets its block, at least
    ``NECK_THROUGH_BLOCK`` thick): its outline is the neck and the block together, its
    back is milled only up to where the body begins (the block's back is
    the blank's), and the block's own features are cut by the body's
    programs (``body_parameters``, else the flat tool's) on the neck's
    fixture, named ``Neck_block_...``; the outline is then cut full depth.

    A one-piece neck (``fretboard_one_piece``) has no board glued on: its
    blank reaches the board's own blank's thickness above the glue face
    (``blank_thickness_for``), and the board's programs are cut into it on the
    neck's dowels, from its untouched top (``Neck_fretboard_...``), before
    ``Neck_top`` mills everything round the board down to the glue face.

    Raises:
        ToolpathError: If an index pin cannot be placed, a neck-through
            blank is asked thicker than the body (``blank_thickness``) or
            scarf-jointed, or a one-piece neck comes without ``fretboard``.
    """
    flat = parameters.flat
    ball = parameters.ball
    headstock = geometry.headstock
    angle = math.radians(headstock.angle.angle_degrees)
    tangent = math.tan(angle)
    back_plane_offset = headstock.thickness / math.cos(angle)
    tip_x = -headstock.plan.reach
    headstock_lowest = headstock.face_z(tip_x) - back_plane_offset
    # The neck's deepest point, a volute behind the nut included.
    neck_lowest = min(
        min(point.z for row in geometry.neck_surface.mesh.rows for point in row),
        _volute_lowest(geometry),
    )
    through = geometry.neck_through
    plank = _round_up(-neck_lowest)
    needed = _round_up(-min(headstock_lowest, neck_lowest))
    thickness = max(parameters.blank_thickness or 0.0, needed)
    if through is not None:
        # The block is the body's own centre: exactly as thick as it.
        plank = geometry.body.thickness
        needed = max(needed, plank)
        thickness = max(parameters.blank_thickness or 0.0, needed)

    # A one-piece neck's board stands on it: the blank reaches up past the
    # glue face (Z zero of the glued neck) by the board's blank.
    board = 0.0
    if geometry.fretboard_one_piece:
        if fretboard is None:
            raise ToolpathError(
                "A one-piece neck's fretboard is cut with the fretboard's "
                "cutters: pass them (fretboard)."
            )
        board = fretboard.blank_thickness_for(geometry)
    outline = through.plan if through is not None else neck_plan_polygon(geometry)
    min_x, min_y, max_x, max_y = polygon_bounds(outline)
    radius = max(flat.tool_radius, ball.tool_radius)
    sweep = (
        Point2D(min_x - radius, min_y - radius),
        Point2D(max_x + radius, min_y - radius),
        Point2D(max_x + radius, max_y + radius),
        Point2D(min_x - radius, max_y + radius),
    )
    stock = StockBounds.around(outline, flat.stock_margin)
    # A block is usually cut from the plank's own wood, so as thick as it.
    block = _headstock_block(
        headstock,
        plank,
        needed,
        flat.tool_diameter,
        plank if through is None else NECK_THROUGH_BLOCK,
    )
    # One plank cannot be thicker than the body it runs through: there, a
    # headstock that needs more always gets its block.
    laminated = block is not None and (
        parameters.blank == "laminated"
        or (through is not None and parameters.blank == "solid")
    )
    # A scarf blank, where the headstock needs more than the plank: glued
    # up first, as deep as its headstock piece's far end.
    scarf: ScarfJoint | None = None
    # (A one-piece neck and a rod laid in from the back come only with a
    # flat headstock: never a scarf.)
    if parameters.blank == "scarf" and block is not None and tangent > 0.0:
        if through is not None:
            raise ToolpathError(
                "A neck-through blank is the body's own thickness: glue a block "
                "under its headstock (neck_blank 'laminated') instead of a scarf."
            )
        scarf = _scarf_joint(headstock, plank, flat.tool_diameter)
        thickness = scarf.depth
    if laminated:
        assert block is not None
        thickness = plank + block.thickness
    elif through is not None and thickness > plank + 1e-6:
        raise ToolpathError(
            f"A neck-through blank is as thick as the body, {plank:g} mm, not "
            f"{thickness:g} mm (blank_thickness)."
        )
    pins, stock = resolve_index_pins(outline, [sweep], flat, stock)
    # Work zero at index pin 1, the others checked from there; a scarf
    # blank's on its break line, every dowel checked.
    origin_x, origin_y = pins[0]
    checked = pins[1:]
    if scarf is not None:
        pins, stock = _scarf_pins(scarf, outline, sweep, flat, stock, pins[-1])
        origin_x, origin_y = scarf.break_x, 0.0
        checked = pins
    top_frame = _Frame(origin_x, origin_y, mirror_y=False)
    back_frame = _Frame(origin_x, origin_y, mirror_y=True)
    reference_points = tuple((x - origin_x, y - origin_y) for x, y in checked)
    size = f"{stock.length:.0f} x {stock.width:.0f}"
    # The groove round the outline is all the back takes of the waste: the
    # least blank holds it and the dowels. (A scarf blank's cut sheet is in
    # its own notes.)
    groove = 2.0 * radius + GROOVE_ALLOWANCE
    least = (
        StockBounds.least(outline, groove, pins, flat) if scarf is None else None
    )
    least_notes: tuple[str, ...] = ()
    if least is not None:
        low, high = math.ceil(origin_y - least.min_y), math.ceil(least.max_y - origin_y)
        least_notes = (
            f"That leaves {flat.stock_margin:g} mm of waste round the neck for "
            "clamps. Held by vacuum, by tape or by screws sunk in the corners "
            "beside the headstock's tip, which no program cuts, it needs none: "
            f"{math.ceil(least.length)} x {low + high} mm is enough for the cuts "
            f"and the dowels, the dowels' line {low} mm from one edge and {high} "
            "mm from the other, as the plots show. No waste is left at the "
            "widest point then: a few millimetres more a side keep it in one "
            "piece.",
        )
    # The back's programs: one with the ball nose alone, else two.
    first_back = "Neck_back" if parameters.back_cut == "ball" else "Neck_back_rough"
    last_back = "Neck_back" if parameters.back_cut == "ball" else "Neck_back_finish"

    if laminated:
        assert block is not None
        blank_notes: tuple[str, ...] = (
            f"Laminated blank: a {size} x {plank:g} mm plank now. After "
            f"{last_back}, glue a "
            f"{block.length:.0f} x {block.width:.0f} x {block.thickness:g} mm "
            f"block under its headstock end, from {-block.start_x:.0f} mm "
            "behind the nut to just past the tip (the tip's dowel stays in "
            "the plank alone); then run the Headstock_ programs and "
            "Neck_back_outline.",
            *least_notes,
            *(
                (
                    f"The headstock needs {needed:g} mm, the body is {plank:g} mm: "
                    "a flatter or thinner headstock (headstock_angle, "
                    "headstock_thickness) that fits it needs no block.",
                )
                if through is not None
                else ()
            ),
        )
    else:
        blank_notes = (
            f"Blank: {size} x {thickness + board:g} mm"
            + (
                f", the {board:g} mm above the neck's {thickness:g} mm for "
                "its fretboard (one piece with it)"
                if board > 0.0
                else ""
            )
            + (
                f" (more than the {parameters.blank_thickness:g} mm "
                "blank_thickness: the headstock needs it)."
                if parameters.blank_thickness is not None
                and thickness > parameters.blank_thickness
                else "."
            ),
            *least_notes,
            *(
                (
                    f"Or use a {plank:g} mm plank (blank='laminated'): the "
                    "neck is cut from it first, then a "
                    f"{block.length:.0f} x {block.width:.0f} x "
                    f"{block.thickness:g} mm block is glued under the "
                    "headstock and the headstock cut in programs of its own.",
                )
                if block is not None
                else ()
            ),
        )
    # A scarf blank's dowels go through the plank on into the riser.
    pin_depth = (
        plank + PIN_SOCKET_DEPTH
        if scarf is not None
        else (plank if laminated else thickness) + board + flat.through_overshoot
    )
    index_pins = Setup(
        "Neck_index_pins",
        f"Neck index pins - drill {'the three' if scarf else 'both'} "
        f"{flat.pin_diameter:g} mm dowel holes through the blank",
        tuple(
            drill(
                f"Index pin {index}",
                top_frame.point(Point2D(x, y)),
                flat.pin_diameter,
                pin_depth,
                flat,
            )
            for index, (x, y) in enumerate(pins, start=1)
        ),
        _scarf_notes(scarf, headstock, stock, flat)
        if scarf is not None
        else (
            "Clamp the planed blank "
            + ("its top" if board > 0.0 else "glue-face")
            + " up on a spoilboard.",
            "Set X/Y zero at the index pin 1 position and Z zero on the blank top.",
            "Both dowels sit in the waste on the centerline, beyond the "
            "headstock tip and beyond the heel.",
            *blank_notes,
        ),
        reference_points,
        flat,
    )

    # ---- top face: truss rod, headstock face, tuner marks -----------------
    shelf = headstock.nut_seat_length + headstock.nut_reach

    # The nut's flat seat runs nut_seat_length behind the nut line (a
    # locking nut's is longer), level with the glue face; the face starts
    # right behind it.
    def face_depth(model_x: float, model_y: float = 0.0) -> float:
        return headstock.top_z(model_x, model_y) - board

    lettering = _lettering_setup(
        geometry,
        top_frame,
        flat,
        face_depth,
        "Headstock_top" if laminated else "Neck_top",
        reference_points,
        HEADSTOCK_TOP_FIXTURE if laminated else NECK_TOP_FIXTURE,
    )

    truss = geometry.truss_rod_channel
    # A vintage rod is laid in from the back (Neck_back_truss_rod): nothing
    # of it is cut from the top.
    from_top = truss.routed_from == "top"
    # A bullet rod's nut in a hole drilled by hand under the nut, only the
    # hole's start cut here: down to the rod's axis, its floor rounded like
    # the hole's with the ball nose (Neck_top_bullet), where it fits.
    bullet_hole = None if from_top else truss.bore
    drilled = bullet_hole is not None
    round_floor = (
        bullet_hole is not None and ball.tool_radius < bullet_hole.diameter / 2.0
    )
    # The small end mill, for what the flat end mill is too wide to cut.
    small = replace(flat.small_cutter, finishing_allowance=0.0)

    def truss_route(tool: MachiningParameters) -> list[Toolpath]:
        """The channel, its step and pockets, the sleeve's slot and the
        access trough, cut with ``tool``."""
        route = _overrun_truss_route(truss, tool.tool_radius) if from_top else []
        # Every depth from the glue face (a one-piece neck's top is the
        # board's blank above it).
        paths = [
            pocket(name, top_frame.polygon(boundary), board + depth, tool)
            for name, boundary, depth in route
        ]
        bore = truss.bore
        if bore is not None and bore.routed:
            # The adjuster sleeve's bore, cut from the top as a slot down to
            # the bore's floor (the fretboard closes it over), out past the
            # heel's end so it opens cleanly through its end face.
            half = bore.diameter / 2.0
            end = bore.end + tool.tool_radius + 1.0
            paths.append(
                pocket(
                    "Truss-rod sleeve slot",
                    top_frame.polygon(
                        (
                            Point2D(bore.start, -half),
                            Point2D(end, -half),
                            Point2D(end, half),
                            Point2D(bore.start, half),
                        )
                    ),
                    board + bore.floor_depth,
                    tool,
                )
            )
        if truss.adjuster_boundary:
            opening = truss.adjuster_boundary
            if truss.wheel_in_neck and geometry.neck_through is None:
                # A spoke wheel's recess: out past the heel's end, so it
                # opens cleanly through its end face.
                past = tool.tool_radius + 1.0
                heel_end = truss.neck_outline.heel_end_position
                opening = tuple(
                    Point2D(p.x + past, p.y) if p.x >= heel_end else p for p in opening
                )
            paths.append(
                pocket(
                    # A bullet rod's nut sits in it, or goes in through it.
                    "Truss-rod spoke wheel recess"
                    if truss.wheel_in_neck
                    else "Truss-rod access trough"
                    if from_top
                    else "Truss-rod bullet hole start"
                    if drilled
                    else "Truss-rod bullet trough",
                    top_frame.polygon(opening),
                    board + (truss.axis_depth if round_floor else truss.adjuster_depth),
                    tool,
                )
            )
        return paths

    # The flat end mill cuts the route where it fits the channel; a wider
    # one leaves it all to the small end mill, after a tool change.
    try:
        truss_paths = truss_route(flat)
        truss_tool = flat
    except ToolpathError:
        truss_paths = truss_route(small)
        truss_tool = small
    face_paths: list[Toolpath] = []
    # A flat headstock not set down has the blank's own top for its face:
    # nothing to mill there.
    if not headstock.is_flat:
        face_x = (tip_x - radius, headstock.nut_reach - headstock.nut_seat_length)
        face_y = (min_y - radius, max_y + radius)
        # The cutter reaches its radius past its centre: its centre stops
        # that far short of the nut's seat, its edge cutting the face from
        # the seat's end (nearer, it would only run level over the seat).
        # A one-piece neck's board can run on over the seat (a slotted
        # nut's lip and slope, a locking nut's shelf); where a leaning seat
        # ends sooner, that board is sampled standing at the blank top (a
        # grid cell on, so a square seat's face is cut exactly), holding
        # the cutter up there.
        locking = geometry.locking_nut
        board_on_seat = board > 0.0 and locking is not None and locking.on_fretboard
        cutter_x = top_frame.x_range((face_x[0], face_x[1] - flat.tool_radius))

        def face_surface(model: Point2D) -> float:
            seat_end = headstock.face_start_x(model.y) + parameters.grid_spacing_x
            if board_on_seat and model.x > seat_end:
                return 0.0
            return face_depth(model.x, model.y)

        # Only the headstock's own face is cut, first a groove along its edge,
        # and the waste beside it stays: sampled some cells out past the
        # cuts, it holds the cutter off. The cutter's middle goes a grid cell
        # past the edge, on a slope its whole radius more: its uphill side
        # holds it up there. A scarf blank's waste is faced too, for the
        # wedge its headstock lies on.
        beside = parameters.grid_spacing_x
        if tangent > 0.0:
            beside += flat.tool_radius
        sample_x, sample_y = top_frame.x_range(face_x), top_frame.y_range(face_y)
        out_x, out_y = (
            spacing * math.ceil((beside + flat.tool_diameter) / spacing)
            for spacing in (parameters.grid_spacing_x, parameters.grid_spacing_y)
        )
        face_wood = sample_surface(
            lambda xm, ym: face_surface(top_frame.model_point(Point2D(xm, ym))),
            (sample_x[0] - out_x, sample_x[1]),
            (sample_y[0] - out_y, sample_y[1] + out_y),
            spacing_x=parameters.grid_spacing_x,
            spacing_y=parameters.grid_spacing_y,
        )
        groove_floor = offset_sampled_surface(face_wood, flat)
        if scarf is None:
            edge = top_frame.polygon(outline)
            face_wood = keep_waste(
                face_wood,
                offset_polygon(edge, beside + flat.tool_radius, inward=False),
            )
        face_grid = offset_sampled_surface(face_wood, flat)
        near = 4.0 * flat.raster_spacing
        # A scarf blank's headstock piece stands only its allowance above
        # the face: the finishing pass takes it, no roughing.
        if scarf is None:
            face_paths += [
                cut_groove(
                    "Headstock face groove",
                    [
                        oriented(
                            offset_polygon(edge, beside, inward=False), clockwise=False
                        )
                    ],
                    groove_floor.tip_at,
                    flat,
                    x_range=cutter_x,
                    y_range=sample_y,
                ),
                raster_rough(
                    "Headstock face roughing",
                    face_grid,
                    flat,
                    x_range=cutter_x,
                    y_range=sample_y,
                    step_over=flat.tool_diameter * parameters.roughing_step_over,
                    link_distance=near,
                ),
            ]
        face_paths.append(
            raster_finish(
                "Headstock face finishing",
                face_grid,
                flat,
                x_range=cutter_x,
                y_range=sample_y,
                step_over=parameters.face_finish_step_over,
                top=0.0,
                face=face_tips(face_wood, flat, 0.0),
                link_distance=near,
            )
        )
    face_depths = [-path.deepest_z() for path in face_paths if scarf is None]
    # A flat headstock's tuner holes stand square to the blank, so they are
    # bored right through its back. An angled one's, and holes the end mill
    # is too wide for, are only marked, to drill by hand.
    tuners = geometry.tuner_layout
    tuners_bored = tangent == 0.0 and tuners.hole_diameter >= flat.tool_diameter - 1e-6
    for hole in tuners.holes:
        surface_depth = -face_depth(hole.center.x, hole.center.y)
        face_paths.append(
            drill(
                f"Tuner {hole.side} {hole.index} "
                + ("hole" if tuners_bored else "centre mark"),
                top_frame.point(hole.center),
                hole.diameter if tuners_bored else flat.tool_diameter,
                surface_depth
                + (
                    headstock.thickness + flat.through_overshoot
                    if tuners_bored
                    else parameters.tuner_mark_depth
                ),
                flat,
                start_depth=surface_depth,
            )
        )
    # What is cut on the headstock, a headless neck having no tuners.
    face_work = "headstock face"
    if tuners.holes:
        face_work += ", tuner holes" if tuners_bored else ", tuner centre marks"
    # A one-piece neck's board is cut into the blank's top first, on its
    # own programs; then everything round it comes down to the glue face.
    board_setups: tuple[Setup, ...] = ()
    board_notes: tuple[str, ...] = ()
    if fretboard is not None and board > 0.0:
        board_plan = plan_fretboard_machining(
            geometry,
            fretboard,
            origin=(origin_x, origin_y),
            reference_points=reference_points,
        )
        board_setups = tuple(
            _cut_in_the_neck(setup)
            for setup in (
                board_plan.radius,
                board_plan.inlays,
                board_plan.slots,
                *((board_plan.scallops,) if board_plan.scallops is not None else ()),
            )
        )
        # The waste round the neck beside the board is left whole: the
        # pocket reaches only a hair past the neck's outline, where the
        # board takes up its whole width.
        around = offset_polygon(
            neck_plan_polygon(geometry), flat.tool_radius + 1.0, inward=False
        )
        face_paths[:0] = [
            *board_plan.nut_end,
            pocket(
                "Round the fretboard, down to the glue face",
                top_frame.polygon(around),
                board,
                flat,
                islands=[top_frame.polygon(fretboard_outline_polygon(geometry))],
            ),
        ]
        board_notes = (
            "One-piece neck: re-touch Z on the blank's untouched top beside "
            f"the board, as for Neck_fretboard_radius ({board:g} mm above the "
            "glue face, where a board would be glued).",
            "Everything round the board - the nut's seat, the headstock's "
            f"face, the heel past the board's end - is milled {board:g} mm "
            "down to the glue face first, the board left standing.",
            *board_plan.nut_end_notes,
        )
    # A one-piece neck's top is its board's, not a glue face.
    on_the_pins = (
        "Blank on the three index pins on the riser, glue face up, same work "
        f"zero; the headstock face is milled {SCARF_ALLOWANCE:g} mm into the "
        "headstock piece's own, falling exactly from behind the nut's seat."
        if scarf is not None
        else "Blank on the two index pins, "
        + ("its top" if board > 0.0 else "glue face")
        + " up, same work zero."
    )
    face_notes = (
        *board_notes,
        (
            f"The headstock face is milled to {headstock.angle.angle_degrees:g} "
            f"degrees right behind the nut's {shelf:g} mm flat seat, which "
            "stays level with the glue face; the nut is glued to the seat "
            "and to the fretboard's end."
            if tangent > 0.0
            else f"The headstock is flat (0 degrees), its face milled "
            f"{headstock.face_drop:g} mm below the glue face right behind "
            f"the nut's {shelf:g} mm flat seat, so the strings break over "
            "the nut; the nut is glued to the seat and to the fretboard."
            if headstock.face_drop > 0.0
            else "The headstock is flat (0 degrees): its face is level with "
            "the glue face."
            if board > 0.0
            else "The headstock is flat (0 degrees): its face is the blank's "
            "top, level with the glue face, and is not milled."
        ),
        *(
            (
                "Of the headstock's face only its own shape is milled, the waste "
                "beside it left standing"
                + (
                    ": the cutter must stick out of the collet at least "
                    f"{max(face_depths):.1f} mm."
                    if tangent > 0.0
                    else "."
                ),
            )
            if face_depths
            else ()
        ),
        *(
            (
                f"The {tuners.hole_diameter:g} mm tuner holes are bored right "
                f"through, {flat.through_overshoot:g} mm past the headstock's "
                "back: into the spoilboard, or in a thicker blank to be opened "
                "when the back is milled."
                if tuners_bored
                else f"Tuner holes get {parameters.tuner_mark_depth:g} mm centre "
                "marks only: drill them "
                + (
                    "perpendicular to the angled face on a drill press with a wedge."
                    if tangent > 0.0
                    else "straight through on a drill press (the "
                    f"{flat.tool_diameter:g} mm end mill is wider than the "
                    f"{tuners.hole_diameter:g} mm holes)."
                ),
            )
            if tuners.holes
            else ()
        ),
    )
    sleeve_from = "the spoke wheel's recess" if truss.wheel_in_neck else "the heel end"
    truss_notes = (
        *(
            (
                f"The truss-rod step and pocket each run {flat.tool_radius:g} "
                "mm on over their neighbours, so the cutter's round corners "
                "stay out of the rod's square blocks.",
            )
            if from_top
            else ()
        ),
        *(
            (
                f"The truss-rod adjuster's sleeve sits in a {truss.bore.diameter:g} "
                f"mm slot cut here along the rod's axis, "
                f"{truss.bore.end - truss.bore.start:g} mm in from {sleeve_from} "
                f"and {truss.bore.floor_depth:g} mm deep (its axis "
                f"{truss.bore.axis_depth:g} mm below the glue face): the "
                "fretboard closes it over, so no bore is drilled.",
            )
            if from_top and truss.bore is not None and truss.bore.routed
            else (
                f"Drill the truss-rod adjuster's sleeve bore by hand: "
                f"{truss.bore.diameter:g} mm, "
                f"{truss.bore.end - truss.bore.start:g} mm in from "
                f"{sleeve_from} along the rod's axis, "
                f"{truss.bore.axis_depth:g} mm below the glue face.",
            )
            if from_top and truss.bore is not None
            else ()
        ),
        *_adjuster_notes(geometry),
        *(
            (
                "Only the start of the bullet rod's nut's hole is cut behind "
                f"the nut, {max(p.y for p in truss.adjuster_boundary) * 2.0:g} "
                f"mm wide and {truss.access_length:g} mm long, open to the top, "
                + (
                    f"down to the rod's axis {truss.axis_depth:g} mm below the "
                    "glue face, its round floor, "
                    f"{truss.adjuster_depth:g} mm deep, with the ball nose in "
                    "Neck_top_bullet"
                    if round_floor
                    else f"{truss.adjuster_depth:g} mm below the glue face"
                )
                + ": the hole on under the nut is drilled by hand, the bullet "
                "put in through its start and the key after "
                "(Neck_back_truss_rod).",
            )
            if drilled and truss.adjuster_boundary
            else (
                "The bullet rod's nut sits in a "
                f"{max(p.y for p in truss.adjuster_boundary) * 2.0:g} mm wide "
                "trough behind the nut, "
                f"{truss.adjuster_depth:g} mm below the glue face, open to the "
                "top for the key: thread it onto the rod's end once the rod "
                "and its walnut are in (Neck_back_truss_rod).",
            )
            if not from_top and truss.adjuster_boundary
            else ()
        ),
        *(
            (
                "Set neck: once the neck is finished and fretted, glue its heel "
                "into the body's pocket (a tight fit, cut by Body_top) with "
                "wood glue, clamp it down onto the pocket floor and let it "
                "cure; there are no bolts.",
            )
            if geometry.set_neck
            else ()
        ),
        # A board running on under the nut covers the route there itself.
        *(
            ()
            if not from_top
            or (geometry.locking_nut is not None and geometry.locking_nut.on_fretboard)
            else _nut_filler_note(truss, shelf)
        ),
        *_locking_nut_notes(geometry),
    )
    # A route cut with the small end mill is left to its program on a face
    # with more for the flat end mill (Neck_top_small_holes); on its own it
    # is Neck_top's, cut with it.
    narrow = truss_tool is not flat
    narrow_notes = (
        (
            f"The truss-rod route is narrower than the {flat.tool_diameter:g} mm "
            f"flat end mill: it is cut with the {small.tool_diameter:g} mm end mill.",
        )
        if narrow
        else ()
    )
    small_route = truss_paths if narrow and face_paths and not laminated else []
    if laminated or (narrow and not face_paths):
        top = Setup(
            "Neck_top",
            "Neck glue face - truss-rod channel",
            tuple(truss_paths),
            (
                on_the_pins,
                *(
                    (
                        f"The headstock's work ({face_work}) waits for "
                        "Headstock_top, after the block is glued on.",
                    )
                    if laminated
                    else ()
                ),
                *narrow_notes,
                *truss_notes,
            ),
            reference_points,
            truss_tool,
            fixture=NECK_TOP_FIXTURE,
        )
    elif small_route:
        top = Setup(
            "Neck_top",
            f"Neck glue face - {face_work}",
            tuple(face_paths),
            (
                on_the_pins,
                *face_notes,
                "The truss-rod route follows in Neck_top_small_holes.",
                *truss_notes,
            ),
            reference_points,
            flat,
            fixture=NECK_TOP_FIXTURE,
        )
    else:
        top = Setup(
            "Neck_top",
            "Neck glue face - "
            + ("truss-rod channel, " if from_top else "")
            + face_work,
            # A bullet rod's trough goes into the finished face.
            (*truss_paths[:1], *face_paths, *truss_paths[1:])
            if from_top
            else (*face_paths, *truss_paths),
            (
                on_the_pins,
                *face_notes,
                *truss_notes,
            ),
            reference_points,
            flat,
            fixture=NECK_TOP_FIXTURE,
        )

    # ---- top face: carbon fibre reinforcement ------------------------------
    carbon_rods: Setup | None = None
    rods = geometry.carbon_rods
    if rods is not None:
        # The channels are narrower than the main tool: a small end mill
        # with no finishing allowance takes them to width.
        small = replace(
            flat,
            tool_diameter=min(CARBON_ROD_TOOL, rods.channel_width - 0.1),
            finishing_allowance=0.0,
            step_down=min(flat.step_down, 1.5),
            feed_rate=min(flat.feed_rate, 600.0),
            plunge_rate=min(flat.plunge_rate, 150.0),
        )
        carbon_rods = Setup(
            "Neck_carbon_rods",
            "Neck glue face - channels for the carbon fibre reinforcement",
            tuple(
                pocket(
                    f"Carbon rod channel {side}",
                    top_frame.polygon(channel),
                    rods.depth,
                    small,
                )
                for side, channel in zip(("+Y", "-Y"), rods.channels(), strict=True)
            ),
            (
                "Same fixture and X/Y zero as Neck_top; change to a "
                f"{small.tool_diameter:g} mm end mill and re-touch Z on the glue "
                "face.",
                f"Two channels {rods.channel_width:g} mm wide, {rods.depth:g} mm "
                f"deep, {rods.offset:g} mm either side of the centerline, from "
                f"{rods.start:g} to {rods.end:g} mm past the nut.",
                f"Cut two {rods.width:g} x {rods.depth:g} mm carbon fibre bars "
                f"{rods.length:.0f} mm long and glue them in with epoxy, flush "
                "with the glue face (sand them level), before the fretboard goes "
                "on.",
            ),
            reference_points,
            small,
            fixture=NECK_TOP_FIXTURE,
        )

    # ---- top face: a drilled bullet's hole start, its floor round ----------
    bullet_floor: Setup | None = None
    if round_floor:
        assert bullet_hole is not None
        hole_radius = bullet_hole.diameter / 2.0
        xs = [point.x for point in truss.adjuster_boundary]
        front, back = min(xs), max(xs)

        def start_floor(point: Point2D, rounded: bool) -> float:
            # The start as Neck_top leaves it, cut flat to the axis, or with
            # the hole's round floor (its sides' samples in it, so the ball
            # is not kept off them); the face and the wood round it
            # elsewhere.
            if front <= point.x <= back and abs(point.y) <= hole_radius:
                below = math.sqrt(hole_radius**2 - point.y**2) if rounded else 0.0
                return -(board + bullet_hole.axis_depth + below)
            return face_depth(point.x, point.y)

        reach = ball.tool_radius

        def start_grid(rounded: bool) -> OffsetGrid:
            return build_offset_grid(
                lambda xm, ym: start_floor(
                    top_frame.model_point(Point2D(xm, ym)), rounded
                ),
                top_frame.x_range((front - reach, back + reach)),
                top_frame.y_range((-hole_radius - reach, hole_radius + reach)),
                ball,
                spacing_x=parameters.grid_spacing_x,
                spacing_y=parameters.grid_spacing_y,
            )

        bullet_floor = Setup(
            "Neck_top_bullet",
            "Neck glue face - the bullet hole start's round floor",
            (
                # The ball inside the start, its round ends there.
                raster_finish(
                    "Truss-rod bullet hole start, round floor",
                    start_grid(True),
                    ball,
                    x_range=top_frame.x_range((front + reach, back - reach)),
                    y_range=top_frame.y_range(
                        (reach - hole_radius, hole_radius - reach)
                    ),
                    # A row on every grid row: the floor steepens toward
                    # the axis at its sides.
                    step_over=parameters.grid_spacing_y,
                    # Down to Neck_top's flat floor at the safe height.
                    rest=start_grid(False),
                ),
            ),
            (
                "Same fixture and X/Y zero as Neck_top; change to the "
                f"{ball.tool_diameter:g} mm ball nose and re-touch Z on the same "
                "surface.",
                f"The bullet hole's start, cut to the rod's axis in Neck_top, "
                f"gets the {bullet_hole.diameter:g} mm hole's round floor, "
                f"{truss.adjuster_depth:g} mm below the glue face, the "
                "Fender way, its ends round where the ball runs out: the hole "
                "drilled by hand runs on from it, taking the nut end's round "
                "with it.",
            ),
            reference_points,
            ball,
            fixture=NECK_TOP_FIXTURE,
        )

    # ---- top face: the locking nut's and the truss-rod cover's pilots ------
    small_holes: Setup | None = None
    nut = geometry.locking_nut
    screws = nut.screw_centres() if nut is not None else ()
    cover = next(
        (plate for plate in geometry.covers if plate.name == "Truss rod cover"), None
    )
    # A laminated neck's headstock face is cut later, on its block.
    cover_screws = (
        tuple(hole.center for hole in cover.holes)
        if cover is not None and not laminated
        else ()
    )
    if (nut is not None and screws) or cover_screws or small_route:
        drill_tool = small
        pilots: list[Toolpath] = [*small_route]
        notes: list[str] = [*(narrow_notes if small_route else ())]
        if nut is not None and screws:
            # Drilled to size where the small drill fits the pilot, else
            # started with it as a guide.
            full = drill_tool.tool_diameter <= nut.screw_diameter + 1e-6
            pilots += [
                drill(
                    f"Locking nut screw {index} pilot",
                    top_frame.point(centre),
                    nut.screw_diameter if full else drill_tool.tool_diameter,
                    nut.screw_depth if full else PILOT_GUIDE_DEPTH,
                    drill_tool,
                )
                for index, centre in enumerate(screws, start=1)
            ]
            notes.append(
                f"The {nut.spec.name} locking nut's {len(screws)} screws' "
                f"pilots, {nut.screw_diameter:g} mm and {nut.screw_depth:g} "
                "mm deep, hidden under the nut."
                if full
                else f"The {nut.spec.name} locking nut's {len(screws)} "
                f"screws' pilots are started {PILOT_GUIDE_DEPTH:g} mm deep "
                f"with the {drill_tool.tool_diameter:g} mm drill, wider than "
                f"their {nut.screw_diameter:g} mm: drill them on to "
                f"{nut.screw_depth:g} mm by hand (a {nut.screw_diameter:g} "
                "mm small_hole_tool_diameter drills them to size here)."
            )
            if nut.on_fretboard:
                notes.append(
                    "The fretboard runs on under the nut: once it is glued "
                    "on, drill on through its shelf into these pilots by hand."
                )
        if cover_screws:
            # From the headstock face, which lies below the glue face.
            full = drill_tool.tool_diameter <= COVER_SCREW_PILOT + 1e-6
            for index, centre in enumerate(cover_screws, start=1):
                face = -face_depth(centre.x, centre.y)
                pilots.append(
                    drill(
                        f"Truss rod cover screw {index} pilot",
                        top_frame.point(centre),
                        COVER_SCREW_PILOT if full else drill_tool.tool_diameter,
                        face + (COVER_SCREW_DEPTH if full else PILOT_GUIDE_DEPTH),
                        drill_tool,
                        start_depth=face,
                    )
                )
            notes.append(
                f"The truss-rod cover's {len(cover_screws)} screws' pilots in "
                f"the headstock face, {COVER_SCREW_PILOT:g} mm and "
                f"{COVER_SCREW_DEPTH:g} mm deep."
                if full
                else f"The truss-rod cover's {len(cover_screws)} screws' pilots "
                f"are started {PILOT_GUIDE_DEPTH:g} mm deep in the headstock face "
                f"with the {drill_tool.tool_diameter:g} mm drill: drill them on "
                f"to {COVER_SCREW_PILOT:g} mm and {COVER_SCREW_DEPTH:g} mm by "
                "hand, or through the cover itself."
            )
        small_holes = Setup(
            "Neck_top_small_holes",
            "Neck glue face - the "
            + " and ".join(
                what
                for what, there in (
                    ("truss-rod route", bool(small_route)),
                    ("locking nut's screw pilots", bool(screws)),
                    ("truss-rod cover's screw pilots", bool(cover_screws)),
                )
                if there
            ),
            tuple(pilots),
            (
                "Same fixture and X/Y zero as Neck_top; change to the "
                f"{drill_tool.tool_diameter:g} mm drill and re-touch Z on the "
                "glue face.",
                *notes,
            ),
            reference_points,
            drill_tool,
            fixture=NECK_TOP_FIXTURE,
        )

    # ---- back: roughing, ball finishing, outline ---------------------------
    def back_setups(
        prefix: str,
        what: str,
        blank: float,
        x_from: float,
        x_to: float,
        notes: tuple[str, ...],
        wood: Callable[[float, float], float] | None = None,
    ) -> tuple[Setup, ...]:
        """Rough and finish the back between x_from and x_to (model X).

        Two programs, the flat end mill roughing and the ball nose
        finishing, or with ``back_cut`` "ball" one, the ball nose doing
        both. The surface is sampled a little past what is cut so the tool
        never overlooks a neighbouring rise. Of the waste round the outline
        only a groove is cut, first, along it, as wide as the widest cutter
        that has to go down beside the neck: the rest stays. With ``wood``,
        the blank's own top where it lies below Z zero (a machine-frame
        height function), the roughing cuts only where wood stands.
        """
        surface = _BackSurface(
            geometry, blank, parameters.skin, back_frame, on_face=scarf is not None
        )
        back_fixture = f"{what} back face up on the index pins"
        cut_x = back_frame.x_range((x_from, x_to))
        # A whole number of cells along too: every sample a pass takes is a
        # grid node, none halfway up a wall.
        cells = math.ceil((x_to - x_from) / parameters.grid_spacing_x - 1e-9)
        spacing_x = (x_to - x_from) / cells
        margin = spacing_x * math.ceil(6.0 * radius / spacing_x)
        sample_x = (cut_x[0] - margin, cut_x[1] + margin)
        low, high = back_frame.y_range((carve_low - reach, carve_high + reach))
        # A whole number of finishing steps across, so every pass runs on
        # a grid row: one between rows, beside the heel's wall, would dip
        # into it.
        steps = math.ceil((high - low) / parameters.finishing_step_over - 1e-9)
        carve_y = (low, low + steps * parameters.finishing_step_over)
        beside = parameters.grid_spacing_y * math.ceil(
            groove / parameters.grid_spacing_y
        )
        sample_y = (carve_y[0] - beside, carve_y[1] + beside)
        sampled = sample_surface(
            surface.machine_z,
            sample_x,
            sample_y,
            spacing_x=spacing_x,
            spacing_y=parameters.grid_spacing_y,
        )
        sampled = keep_waste(
            sampled,
            offset_polygon(back_frame.polygon(outline), groove, inward=False),
        )
        # Where the planed back's edge alone holds the ball up (beside the
        # heel, along the groove's far side), it finishes nothing: the edge
        # is left as roughed.
        face = face_tips(sampled, ball, 0.0)
        stock_top = (
            None
            if wood is None
            else sample_surface(
                wood,
                sample_x,
                sample_y,
                spacing_x=spacing_x,
                spacing_y=parameters.grid_spacing_y,
            )
        )
        rougher = ball if parameters.back_cut == "ball" else flat
        rough_step = rougher.tool_diameter * parameters.roughing_step_over
        # One loop round the outline, or as many as a wider ball nose needs,
        # climb milling the neck's side as the outline's own cut does.
        near = GROOVE_ALLOWANCE + rougher.tool_radius
        wider = groove - rougher.tool_radius - near
        loops = math.ceil(wider / rough_step - 1e-9)
        groove_path = cut_groove(
            f"{what} outline groove",
            [
                oriented(
                    offset_polygon(
                        back_frame.polygon(outline),
                        near + wider * index / max(1, loops),
                        inward=False,
                    ),
                    clockwise=False,
                )
                for index in range(loops + 1)
            ],
            lambda x, y: max(
                surface.skin_z(x - rougher.tool_radius),
                surface.skin_z(x + rougher.tool_radius),
            ),
            rougher,
            x_range=cut_x,
            y_range=carve_y,
            stock=None
            if stock_top is None
            else offset_sampled_surface(stock_top, rougher),
        )
        skin_note = (
            f"Roughing stops {parameters.skin:g} mm short of the glue plane "
            + (
                "(beside the headstock, of its face)"
                if scarf is not None
                else "everywhere"
            )
            + ", so the neck stays attached to its waste frame. Of the waste "
            f"only a groove round the outline is cut, {groove:g} mm wide and "
            f"{blank - parameters.skin:g} mm deep: the cutters must stick out of "
            "the collet at least that far."
        )
        # What the finished back's plot shows short of the blank's thickness.
        edge_notes = (
            (
                f"The back is finished to {parameters.skin:g} mm above the glue "
                "face: that wood holds the neck in the blank. So the neck's "
                f"edges are left square, {parameters.skin:g} mm high: round them "
                "into the back by hand once Neck_back_outline has cut the neck "
                "free.",
            )
            if what == "Neck"
            else ()
        )
        scallop = (
            f"Scallop height about "
            f"{parameters.finishing_step_over**2 / (8.0 * ball.tool_radius):.3f} mm."
        )
        if parameters.back_cut == "ball":
            # The ball nose alone: layers no deeper than its step-down at
            # the roughing step, then the finishing rows, in one program.
            ball_surface = offset_sampled_surface(sampled, ball)
            return (
                Setup(
                    f"{prefix}_back",
                    f"{what} back - the ball nose alone, roughing then finishing",
                    (
                        groove_path,
                        raster_rough(
                            f"{what} back roughing",
                            ball_surface,
                            ball,
                            x_range=cut_x,
                            y_range=carve_y,
                            step_over=rough_step,
                            link_distance=4.0 * ball.raster_spacing,
                            stock=None
                            if stock_top is None
                            else offset_sampled_surface(stock_top, ball),
                        ),
                        raster_finish(
                            f"{what} back finishing",
                            ball_surface,
                            ball,
                            x_range=cut_x,
                            y_range=carve_y,
                            step_over=parameters.finishing_step_over,
                            top=0.0,
                            face=face,
                            link_distance=ball.eco_link_distance,
                        ),
                    ),
                    (
                        *notes,
                        f"The ball nose roughs the back in layers of at most "
                        f"{ball.step_down:g} mm, then finishes it in the same "
                        "program: no tool change.",
                        skin_note,
                        scallop,
                        *edge_notes,
                    ),
                    reference_points,
                    ball,
                    fixture=back_fixture,
                ),
            )
        flat_tips = offset_sampled_surface(sampled, flat)
        rough = Setup(
            f"{prefix}_back_rough",
            f"{what} back - Z-limited roughing with the flat end mill",
            (
                groove_path,
                raster_rough(
                    f"{what} back roughing",
                    flat_tips,
                    flat,
                    x_range=cut_x,
                    y_range=carve_y,
                    step_over=rough_step,
                    link_distance=4.0 * flat.raster_spacing,
                    stock=None
                    if stock_top is None
                    else offset_sampled_surface(stock_top, flat),
                ),
            ),
            (*notes, skin_note),
            reference_points,
            flat,
            fixture=back_fixture,
        )
        finish = Setup(
            f"{prefix}_back_finish",
            f"{what} back - ball-nose finishing",
            (
                # The heel's and a flat headstock's backs where the blank's
                # planed back is theirs are left as planed: traced only where
                # they lie below it (a block deeper than the other). In eco
                # mode, only where the end mill left wood too.
                raster_finish(
                    f"{what} back finishing",
                    offset_sampled_surface(sampled, ball),
                    ball,
                    x_range=cut_x,
                    y_range=carve_y,
                    step_over=parameters.finishing_step_over,
                    rest=flat_tips if ball.eco_mode else None,
                    top=0.0,
                    face=face,
                    link_distance=ball.eco_link_distance,
                ),
            ),
            (
                f"Same fixture and X/Y zero as {prefix}_back_rough; change to "
                "the ball nose and re-touch Z on the same surface.",
                scallop,
                *edge_notes,
                *(
                    (
                        "Eco mode: it runs only where the end mill left wood, "
                        "not over the flats it cut true.",
                    )
                    if ball.eco_mode
                    else ()
                ),
            ),
            reference_points,
            ball,
            fixture=back_fixture,
        )
        return rough, finish

    flip = (
        "Flip the blank about the neck centerline onto the same three dowels, "
        "its face down on the riser: the headstock now rises off it."
        if scarf is not None
        else "Flip the blank about the neck centerline onto the same two index pins."
    )
    back_truss_rod: Setup | None = None
    rod = geometry.vintage_truss_rod
    # A bullet rod's channel lies on the straight back alone: it is routed
    # once the back is roughed, down from the roughed back, and its walnut
    # finished with the back.
    after_rough = (
        rod is not None
        and rod.adjusted_at == "headstock"
        and parameters.back_cut != "ball"
    )
    if rod is not None:
        blank = plank if laminated else thickness
        roughed = _BackSurface(geometry, blank, parameters.skin, back_frame)

        def vintage(tool: MachiningParameters) -> Setup:
            fixture = (
                (
                    f"Same fixture and X/Y zero as {first_back}"
                    + (
                        ", the same end mill and Z zero."
                        if tool.tool_diameter == flat.tool_diameter
                        else f"; change to the {tool.tool_diameter:g} mm end "
                        "mill and re-touch Z on the same surface."
                    ),
                )
                if after_rough
                else (
                    flip,
                    "Keep X/Y zero at index pin 1; set Z zero on the (new) blank top.",
                )
            )
            return _vintage_rod_setup(
                rod,
                back_frame,
                blank,
                tool,
                fixture,
                last_back if after_rough else first_back,
                reference_points,
                (lambda x: -roughed.model_z(x, 0.0)) if after_rough else None,
                # A bullet rod's nut drilled in: the plan's bore.
                geometry.truss_rod_channel.bore,
            )

        # With the small end mill where the flat one is too wide for it.
        try:
            back_truss_rod = vintage(flat)
        except ToolpathError:
            back_truss_rod = vintage(small)
        if not after_rough:
            # The blank is face down already, the walnut flush with its back.
            flip = (
                "Back on the same two index pins, glue face down, the walnut "
                "planed flush with the blank's back."
            )
    # The back is carved across the neck and headstock: a neck-through
    # block's waste beside the neck goes with its full-depth outline cut.
    _, carve_low, _, carve_high = (
        polygon_bounds(neck_plan_polygon(geometry))
        if through is not None
        else (min_x, min_y, max_x, max_y)
    )
    # How far past the outline a cutter's centre goes in its groove.
    reach = radius + GROOVE_ALLOWANCE
    # A neck-through block's back is the blank's own: the back is milled
    # only until the body begins.
    back_end = (
        through.front_x + 3.0 * radius if through is not None else max_x + reach
    )
    headstock_setups: tuple[Setup, ...] = ()
    headstock_back: tuple[Setup, ...] = ()
    if laminated:
        assert block is not None
        split = block.start_x
        neck_back = back_setups(
            "Neck",
            "Neck",
            plank,
            split,
            back_end,
            (
                flip,
                "Keep X/Y zero at index pin 1; set Z zero on the plank's back.",
                f"Only the neck back from {-split:.0f} mm behind the nut to the "
                "heel: the headstock's back needs the block, so the headstock "
                "end stays square for now.",
            ),
        )
        headstock_top = Setup(
            "Headstock_top",
            f"{face_work.capitalize()}, with the block glued on",
            tuple(face_paths),
            (
                f"Glue the {block.length:.0f} x {block.width:.0f} x "
                f"{block.thickness:g} mm block under the headstock end, from "
                f"{-split:.0f} mm behind the nut to just past the tip, and let "
                "it cure.",
                "Glue face up again on the two index pins, the block down: "
                f"rest the neck end on a {block.thickness:g} mm spacer (an "
                "offcut of the block's board) and use dowels long enough to "
                "reach the plank.",
                "Same X/Y zero; Z zero on the glue face, as before.",
                *face_notes,
            ),
            reference_points,
            flat,
            fixture=HEADSTOCK_TOP_FIXTURE,
        )
        headstock_back = back_setups(
            "Headstock",
            "Headstock",
            thickness,
            min_x - reach,
            split + flat.tool_diameter,
            (
                flip + " The glue face lies flat; the block is on top.",
                "Keep X/Y zero at index pin 1; set Z zero on the block's "
                "underside, now the highest point.",
                "Only the headstock and its root: the neck's back is already "
                "cut, below the block.",
            ),
        )
        headstock_setups = (
            headstock_top,
            *((lettering,) if lettering is not None else ()),
            *headstock_back,
        )
    elif scarf is not None:
        # The plank's back is flat to the slope's foot; past it the
        # headstock piece stands above it, carved with Z zero raised to
        # its far end, where it stands highest.
        split = scarf.slope_bottom_x
        wedge_x = tip_x + WEDGE_TIP_INSET
        neck_back = back_setups(
            "Neck",
            "Neck",
            plank,
            split,
            back_end,
            (
                flip,
                f"Stand an {scarf.angle_degrees:g} degree wedge "
                f"{split - wedge_x:.0f} mm long on the spoilboard under the "
                "headstock's face, from the riser's end "
                f"({scarf.riser - headstock.face_z(split):.1f} mm high) to "
                f"{WEDGE_TIP_INSET:g} mm short of the tip "
                f"({scarf.riser - headstock.face_z(wedge_x):.1f} mm high), "
                "inside its outline, so it does not spring.",
                "Keep X/Y zero on the break line; set Z zero on the plank's back.",
                f"Only the neck back from {-split:.0f} mm behind the nut to the "
                "heel: the headstock piece stands above the plank's back, so "
                "its back follows in Headstock_back.",
            ),
        )
        raised = scarf.depth - plank
        headstock_back = back_setups(
            "Headstock",
            "Headstock",
            thickness,
            min_x - reach,
            split + flat.tool_diameter,
            (
                "Same fixture and X/Y zero; touch Z on the plank's back and set "
                f"it to -{raised:g} there: Z zero {raised:g} mm above it, level "
                "with the headstock piece's far end.",
                "Only the headstock and its root: the neck's back is cut "
                "already. The passes cut only where the headstock piece "
                "stands.",
            ),
            wood=lambda xm, ym: (
                -(thickness + scarf.back_z(back_frame.model_point(Point2D(xm, ym)).x))
            ),
        )
        headstock_setups = headstock_back
    else:
        neck_back = back_setups(
            "Neck",
            "Neck",
            thickness,
            min_x - reach,
            back_end,
            (
                flip,
                "Keep X/Y zero at index pin 1; set Z zero on the (new) blank top.",
            ),
        )
    # The outline is cut last, the blank as the last back program held it.
    outline_fixture = (
        f"{'Headstock' if laminated or scarf else 'Neck'} back face up on the "
        "index pins"
    )
    # Down from the skin: on a scarf blank's headstock it lies on the face,
    # highest past the tip, where the cutter's far side reaches.
    skin_top = thickness - parameters.skin
    if scarf is not None:
        skin_top += headstock.face_z(min_x - 2.0 * radius)
    back_outline = Setup(
        "Neck_back_outline",
        (
            (
                "One-piece back - plan outline of the neck and body, full depth, "
                "with tabs"
                if through.one_piece
                else "Neck-through back - plan outline of the neck and body block, "
                "full depth, with tabs"
            )
            if through is not None
            else "Neck back - plan outline through the skin, with tabs"
        ),
        (
            profile(
                "Neck outline with tabs",
                back_frame.polygon(outline),
                thickness + board + flat.through_overshoot,
                flat,
                # Round a neck-through block the waste is still whole.
                start_depth=0.0 if through is not None else skin_top - 0.5,
                with_tabs=True,
            ),
        ),
        (
            "Same fixture and X/Y zero; back to the flat end mill, re-touch Z"
            + (
                " on the block's underside."
                if laminated
                else f" {scarf.depth - plank:g} mm above the plank's back, as "
                "for Headstock_back."
                if scarf is not None
                else "."
            ),
            (
                "Cuts the whole outline of the neck and its body block, the "
                f"waste beside the block from the top, leaving {flat.tab_count} "
                "tabs; saw and sand them off, then fair the back edges into "
                "the sides by hand."
                + (
                    ""
                    if through.one_piece
                    else " The block's glue faces stay square: glue the wings to them."
                )
                if through is not None
                else f"Cuts the {parameters.skin:g} mm skin around the outline, "
                f"leaving {flat.tab_count} tabs; saw and sand them off, then "
                f"round the neck's edges, left square {parameters.skin:g} mm "
                "high, into the back by hand."
            ),
            *(
                (
                    "Round the headstock the skin lies on its face, and the "
                    "cutter runs on below it down to the riser's top: keep the "
                    "wedge inside the outline. The tabs there hold nothing; "
                    "the neck's hold it.",
                )
                if scarf is not None
                else ()
            ),
        ),
        reference_points,
        flat,
        fixture=outline_fixture,
    )
    block_top: tuple[Setup, ...] = ()
    block_back: tuple[Setup, ...] = ()
    block_top_previews: tuple[tuple[Point2D, ...], ...] = ()
    block_back_previews: tuple[tuple[Point2D, ...], ...] = ()
    if through is not None:
        block_plan = plan_body_machining(
            body_part(geometry.body, through.block),
            body_parameters or flat,
            # A one-piece instrument's "block" is its whole body.
            prefix="Neck_body" if through.one_piece else "Neck_block",
            fixture=(pins, stock),
            cut_outline=False,
        )
        top_names = {
            setup.name
            for setup in (
                block_plan.top_carve_flats,
                block_plan.top_carve,
                block_plan.top,
                block_plan.top_controls,
                block_plan.top_small_holes,
                block_plan.top_edges,
                block_plan.top_engraving,
            )
            if setup is not None
        }
        for setup, preview in zip(
            block_plan.setups, block_plan.preview_outlines, strict=True
        ):
            if setup is block_plan.index_pins or not setup.toolpaths:
                continue
            on_top = setup.name in top_names
            setup = replace(
                setup,
                notes=(
                    (
                        "The neck blank on its two index pins, glue face up, "
                        "same work zero as Neck_top."
                        if on_top
                        else "The neck blank flipped onto its two index pins, "
                        f"as for {first_back}."
                    ),
                    *(
                        note
                        for note in setup.notes
                        if "index pin" not in note and "Flip the blank" not in note
                    ),
                ),
            )
            if on_top:
                block_top += (setup,)
                block_top_previews += (preview,)
            else:
                block_back += (setup,)
                block_back_previews += (preview,)

    if scarf is not None:
        # Every program's work zero on the break line, Z as its notes say.
        def at_break(setup: Setup, z: str) -> Setup:
            return replace(
                setup,
                work_zero=f"X/Y on the break line at the blank's centreline, Z {z}",
            )

        neck_face = "on the neck's face"
        index_pins, top = at_break(index_pins, neck_face), at_break(top, neck_face)
        if small_holes is not None:
            small_holes = at_break(small_holes, neck_face)
        if bullet_floor is not None:
            bullet_floor = at_break(bullet_floor, neck_face)
        if carbon_rods is not None:
            carbon_rods = at_break(carbon_rods, neck_face)
        if lettering is not None:
            lettering = at_break(lettering, neck_face)
        neck_back = tuple(at_break(setup, "on the plank's back") for setup in neck_back)
        above = f"{scarf.depth - plank:g} mm above the plank's back"
        headstock_setups = tuple(at_break(setup, above) for setup in headstock_back)
        back_outline = at_break(back_outline, above)
    top_outline = top_frame.polygon(outline)
    back_outline_polygon = back_frame.polygon(outline)
    back_rough = neck_back[0]
    back_finish = neck_back[1] if len(neck_back) > 1 else None
    headstock_previews = (
        (
            # A laminated blank's face after its block is glued on.
            *(() if scarf is not None else (top_outline,)),
            *((top_outline,) if lettering is not None and laminated else ()),
            *((back_outline_polygon,) * len(headstock_back)),
        )
        if headstock_setups
        else ()
    )
    top_engraving = None if laminated else lettering
    return NeckMachiningPlan(
        index_pins,
        top,
        back_rough,
        back_finish,
        back_outline,
        stock_length=stock.length,
        stock_width=stock.width,
        stock_thickness=thickness + board,
        least_stock=least,
        origin_x=origin_x,
        origin_y=origin_y,
        index_pin_positions=pins,
        plank_thickness=plank,
        headstock_block=block,
        headstock_setups=headstock_setups,
        top_engraving=top_engraving,
        block_top_setups=block_top,
        block_back_setups=block_back,
        carbon_rods=carbon_rods,
        small_holes=small_holes,
        bullet_floor=bullet_floor,
        back_truss_rod=back_truss_rod,
        back_truss_rod_after_rough=after_rough,
        fretboard_setups=board_setups,
        scarf=scarf,
        preview_outlines=(
            top_outline,
            *((top_outline,) * len(board_setups)),
            top_outline,
            *((top_outline,) if carbon_rods is not None else ()),
            *((top_outline,) if small_holes is not None else ()),
            *((top_outline,) if bullet_floor is not None else ()),
            *block_top_previews,
            *((top_outline,) if top_engraving is not None else ()),
            *((back_outline_polygon,) if back_truss_rod is not None else ()),
            *((back_outline_polygon,) * len(neck_back)),
            *headstock_previews,
            *block_back_previews,
            back_outline_polygon,
        ),
    )


def _cut_in_the_neck(setup: Setup) -> Setup:
    """Return a fretboard program as a one-piece neck's: ``Neck_`` before
    its name, run on the neck's blank (the inlays glued in, for the
    scallops cut through them)."""
    return replace(
        setup,
        name=f"Neck_{setup.name[0].lower()}{setup.name[1:]}",
        description=f"One-piece neck: {setup.description[0].lower()}"
        f"{setup.description[1:]}",
        fixture=NECK_TOP_FIXTURE
        + (", the inlays glued in" if setup.fixture == INLAID_FIXTURE else ""),
    )


@dataclass(frozen=True, slots=True)
class _Frame:
    """Map model coordinates into one setup's machine frame and back."""

    origin_x: float
    origin_y: float
    mirror_y: bool

    def point(self, point: Point2D) -> Point2D:
        if self.mirror_y:
            return Point2D(point.x - self.origin_x, -point.y + self.origin_y)
        return Point2D(point.x - self.origin_x, point.y - self.origin_y)

    def model_point(self, point: Point2D) -> Point2D:
        if self.mirror_y:
            return Point2D(point.x + self.origin_x, self.origin_y - point.y)
        return Point2D(point.x + self.origin_x, point.y + self.origin_y)

    def polygon(self, points: Sequence[Point2D]) -> tuple[Point2D, ...]:
        return tuple(self.point(point) for point in points)

    def x_range(self, model_range: tuple[float, float]) -> tuple[float, float]:
        return (model_range[0] - self.origin_x, model_range[1] - self.origin_x)

    def y_range(self, model_range: tuple[float, float]) -> tuple[float, float]:
        low = self.point(Point2D(0.0, model_range[0])).y
        high = self.point(Point2D(0.0, model_range[1])).y
        return (min(low, high), max(low, high))


def _volute_lowest(geometry: Prototype001Geometry) -> float:
    """Return a volute's deepest point below the glue face (a model ``z``),
    0 without one: down its middle, where it is fullest across."""
    volute = geometry.volute
    if volute is None:
        return 0.0
    # Only its model frame is read here: no blank, skin or fixture.
    back = _BackSurface(geometry, 0.0, 0.0, _Frame(0.0, 0.0, mirror_y=False))
    steps = 60
    span = volute.point + volute.length
    return min(
        back.model_z(volute.point - span * index / steps, 0.0)
        for index in range(steps + 1)
    )


def _lowest_across(row: Sequence[Point3D]) -> tuple[list[float], list[float]]:
    """Return a loft section's back as ``(ys, zs)`` from edge to edge.

    Beside a flaring headstock a section can run out past its own edges, or
    turn back under itself, on its way up to them: over a point it passes
    twice the lower counts, and past the edges is waste. Each of its points
    is taken a hair to either side, so a wall there stays upright.
    """
    segments = [(a, b) for a, b in zip(row, row[1:], strict=False) if a.y != b.y]

    def lowest(y: float) -> float:
        return min(
            a.z + (b.z - a.z) * (y - a.y) / (b.y - a.y)
            for a, b in segments
            if min(a.y, b.y) <= y <= max(a.y, b.y)
        )

    ys = sorted(
        y
        for point in row
        for y in (point.y - WALL_HAIR, point.y + WALL_HAIR)
        if row[0].y < y < row[-1].y
    )
    return ys, [lowest(y) for y in ys]


class _BackSurface:
    """The neck's back as a machine-frame height function for the flipped setup.

    Over the neck, and behind the nut where the headstock's flat back
    turns into it, it is the back the model is lofted through
    (``neck_loft_rows``); over the rest of the headstock it is the angled
    back plane; and a volute behind the nut lies under both
    (``Volute.extra``). Outside the plan outline, and anywhere the true surface
    comes closer than ``skin`` to the glue plane, the height is clamped
    so a skin of wood remains. ``on_face`` (a scarf blank, its headstock
    piece in the air beside the headstock) keeps the skin on the
    headstock's face where that lies below the glue plane.
    """

    def __init__(
        self,
        geometry: Prototype001Geometry,
        thickness: float,
        skin: float,
        frame: _Frame,
        *,
        on_face: bool = False,
    ) -> None:
        self._thickness = thickness
        self._skin = skin
        self._frame = frame
        self._on_face = on_face
        headstock = geometry.headstock
        # Behind it the headstock's own flat back.
        self._blend_start, _ = headstock_blend_span(
            headstock, geometry.neck_surface
        )
        rows = [
            row
            for row in neck_loft_rows(
                geometry.neck_surface, headstock, geometry.joint_fillet_radius
            )
            if row[0].x >= self._blend_start - 1e-6
        ]
        self._stations = [row[0].x for row in rows]
        self._rows = [_lowest_across(row) for row in rows]
        angle = math.radians(headstock.angle.angle_degrees)
        self._plane_offset = headstock.thickness / math.cos(angle)
        self._headstock = headstock
        self._headstock_back = tuple(
            Point2D(point.x, point.y) for point in headstock.bottom_boundary
        )
        self._volute = geometry.volute
        # Where the row at each Y crosses the headstock's edge: the surface
        # is sampled a row at a time.
        self._headstock_crossings: dict[float, list[float]] = {}

    def _on_headstock(self, x: float, y: float) -> bool:
        """Return whether the headstock's back covers the point, as
        ``point_in_polygon`` says, its edges gone through once a row."""
        crossings = self._headstock_crossings.get(y)
        if crossings is None:
            crossings = sorted(row_crossings(self._headstock_back, y))
            self._headstock_crossings[y] = crossings
        return (len(crossings) - bisect_right(crossings, x)) % 2 == 1

    def model_z(self, x: float, y: float) -> float:
        """Return the part's back height in the model frame (glue plane = 0)."""
        floor = self._floor(x)
        plain = self._plain_z(x, y)
        if plain is None:
            return floor
        volute = 0.0
        if self._volute is not None:
            volute = self._volute.extra(x, y)
            if volute > 0.0:
                # Its share there: all down the middle, none at the edges.
                face = min(0.0, self._headstock.face_z(x))
                middle = self._plain_z(x, 0.0)
                volute *= side_share(
                    face - plain, face - (plain if middle is None else middle)
                )
        return min(plain - volute, floor)

    def _floor(self, x: float) -> float:
        """Return the skin's height, which the back goes no lower than."""
        face = self._headstock.face_z(x) if self._on_face else 0.0
        return min(0.0, face) - self._skin

    def skin_z(self, xm: float) -> float:
        """Return the skin's height in the flipped machine frame."""
        model = self._frame.model_point(Point2D(xm, 0.0))
        return -(self._thickness + self._floor(model.x))

    def _plain_z(self, x: float, y: float) -> float | None:
        """Return the back's height there without a volute, ``None`` off
        the neck and the headstock."""
        if x >= self._blend_start:
            return interpolate_rows(self._stations, self._rows, x, y)
        if self._on_headstock(x, y):
            return self._headstock.face_z(x) - self._plane_offset
        return None

    def machine_z(self, xm: float, ym: float) -> float:
        """Return the back height in the flipped machine frame."""
        model = self._frame.model_point(Point2D(xm, ym))
        return -(self._thickness + self.model_z(model.x, model.y))
