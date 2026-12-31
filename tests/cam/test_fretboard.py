"""Tests for the single-sided fretboard machining plan on Prototype001."""

import math
from dataclasses import replace
from typing import Literal

import pytest

from cncguitarwizard.cam import (
    FretboardMachiningParameters,
    MachiningParameters,
    ToolpathError,
    fretboard_outline_polygon,
    plan_fretboard_machining,
    plan_fretboard_radius,
)
from cncguitarwizard.cam.fretboard import RERADIUS_OVERRUN
from cncguitarwizard.cam.gcode import GCodeWriter
from cncguitarwizard.cam.inlays import plan_inlay_machining
from cncguitarwizard.geometry.primitives import Point2D, point_in_polygon
from cncguitarwizard.presets import Prototype001Parameters
from cncguitarwizard.webapp import fretboard_radius_program, parameter_schema


@pytest.fixture(scope="module")
def geometry():  # type: ignore[no-untyped-def]
    return Prototype001Parameters().build()


@pytest.fixture(scope="module")
def parameters() -> FretboardMachiningParameters:
    # 1 mm more than the board: the radius takes it off the top.
    return FretboardMachiningParameters(blank_thickness=7.0)


@pytest.fixture(scope="module")
def plan(geometry, parameters):  # type: ignore[no-untyped-def]
    return plan_fretboard_machining(geometry, parameters)


def test_outline_is_the_tapered_board_with_square_nut_corners(geometry) -> None:  # type: ignore[no-untyped-def]
    polygon = fretboard_outline_polygon(geometry)

    assert min(point.x for point in polygon) == pytest.approx(0.0)
    assert max(point.x for point in polygon) == pytest.approx(461.2)
    assert max(point.y for point in polygon) == pytest.approx(28.06, abs=0.01)
    # Square nut corners: the outline is exactly the four-corner trapezoid.
    assert len(polygon) == 4
    assert Point2D(0.0, 21.0) in polygon and Point2D(0.0, -21.0) in polygon
    assert point_in_polygon(Point2D(230.0, 0.0), polygon)


def test_outline_rounds_the_nut_corners_when_asked(geometry) -> None:  # type: ignore[no-untyped-def]
    from dataclasses import replace

    from cncguitarwizard.presets import Prototype001Parameters

    rounded = replace(Prototype001Parameters(), fretboard_nut_corner_radius=8.0).build()
    polygon = fretboard_outline_polygon(rounded)

    assert len(polygon) > 4
    assert all(math.hypot(point.x, abs(point.y) - 21.0) > 2.0 for point in polygon)


def test_plan_has_five_setups_in_tool_order(plan, parameters) -> None:  # type: ignore[no-untyped-def]
    assert [setup.name for setup in plan.setups] == [
        "Fretboard_index_pins",
        "Fretboard_radius",
        "Fretboard_inlays",
        "Fretboard_slots",
        "Fretboard_outline",
    ]
    assert plan.radius.tool is parameters.ball
    assert plan.inlays.tool is parameters.inlay
    assert plan.slots.tool is parameters.slot
    assert len(plan.inlays.toolpaths) == 12
    assert len(plan.slots.toolpaths) == 24


def test_radius_surface_sits_at_the_crown_and_drops_toward_the_edges(  # type: ignore[no-untyped-def]
    plan, geometry, parameters
) -> None:
    skim = parameters.blank_thickness - geometry.fretboard_surface.center_thickness
    origin_y = plan.origin_y
    moves = [move for move in plan.radius.toolpaths[0].moves if not move.rapid]

    def expected(model_y: float) -> float:
        return -(skim + 430.0 - math.sqrt(430.0**2 - model_y**2))

    crown = min(moves, key=lambda move: abs(move.y + origin_y))
    assert abs(crown.y + origin_y) < 0.6
    assert crown.z == pytest.approx(expected(crown.y + origin_y), abs=0.01)
    edge = [move for move in moves if abs(abs(move.y + origin_y) - 28.0) < 0.6]
    assert edge
    # Never below the surface; the pass itself sits on it (the link moves
    # between passes hover a little higher).
    for move in edge:
        assert move.z >= expected(move.y + origin_y) - 0.01
    assert min(move.z for move in edge) == pytest.approx(
        expected(edge[0].y + origin_y), abs=0.05
    )
    assert min(move.z for move in edge) < crown.z - 0.8


def test_fret_slots_follow_the_radius_across_the_board(  # type: ignore[no-untyped-def]
    plan, geometry, parameters
) -> None:
    skim = parameters.blank_thickness - geometry.fretboard_surface.center_thickness
    depth = geometry.fret_slot_depth
    first = plan.slots.toolpaths[0]
    origin_x, origin_y = plan.index_pin_positions[0]
    cut_moves = [move for move in first.moves if not move.rapid]

    assert first.name == "Fret 1 slot"
    slot_x = geometry.fret_layout.slots[0].start.x
    assert all(abs(move.x + origin_x - slot_x) < 1e-6 for move in cut_moves)
    centre = [move for move in cut_moves if abs(move.y + origin_y) < 0.51]
    assert min(move.z for move in centre) == pytest.approx(-(skim + depth), abs=0.01)
    half = abs(geometry.fret_layout.slots[0].start.y) + parameters.slot_overshoot
    assert max(abs(move.y + origin_y) for move in cut_moves) == pytest.approx(half)
    # Passes of at most 0.2 mm, so the 0.6 mm cutter does not snap, at
    # 30 000 rpm.
    depths = sorted({round(move.z, 3) for move in centre}, reverse=True)
    assert len(depths) == math.ceil(depth / 0.2 - 1e-9)
    assert all(a - b <= 0.2 + 1e-6 for a, b in zip(depths, depths[1:], strict=False))
    assert plan.slots.tool is not None
    assert plan.slots.tool.spindle_speed == 30000.0
    assert plan.slots.tool.step_down == 0.2


def test_inlay_pockets_are_cut_from_the_crown_to_their_depth(  # type: ignore[no-untyped-def]
    plan, geometry, parameters
) -> None:
    skim = parameters.blank_thickness - geometry.fretboard_surface.center_thickness
    for path in plan.inlays.toolpaths:
        assert path.deepest_z() == pytest.approx(-(skim + geometry.inlay_layout.depth))


def test_outline_and_pins(plan, geometry, parameters) -> None:  # type: ignore[no-untyped-def]
    polygon = fretboard_outline_polygon(geometry)
    (x1, y1), (x2, y2) = plan.index_pin_positions

    assert x1 < 0.0 and x2 > 461.2 and y1 == 0.0 and y2 == 0.0
    assert plan.outline.toolpaths[0].deepest_z() == pytest.approx(
        -(parameters.blank_thickness + parameters.flat.through_overshoot)
    )
    assert plan.stock_thickness == parameters.blank_thickness
    assert not point_in_polygon(Point2D(x1, y1), polygon)


def test_blank_thinner_than_the_board_is_rejected(geometry) -> None:  # type: ignore[no-untyped-def]
    with pytest.raises(ToolpathError, match="thick"):
        plan_fretboard_machining(
            geometry, FretboardMachiningParameters(blank_thickness=5.0)
        )


def test_index_pin_distance_sets_both_fretboard_pins_from_its_ends(geometry) -> None:  # type: ignore[no-untyped-def]
    machining = MachiningParameters(index_pin_distance=30.0)
    plan = plan_fretboard_machining(
        geometry, FretboardMachiningParameters().with_form_settings(machining)
    )
    xs = [point.x for point in fretboard_outline_polygon(geometry)]

    (x1, _), (x2, _) = plan.index_pin_positions
    assert x1 == pytest.approx(min(xs) - 30.0)
    assert x2 == pytest.approx(max(xs) + 30.0)


@pytest.mark.parametrize("gap", [None, 5.1, 5.2, 5.3, 5.4, 5.7])
def test_index_pins_at_their_least_distance_are_not_refused(
    gap: float | None,
) -> None:
    # 3 mm of dowel radius, 6 of tool and 6 of wall: exactly 15 mm, which
    # the board's end computed as 14.999999999999996 behind a zero fret.
    parameters = replace(
        Prototype001Parameters(),
        nut_style="zero_fret",
        locking_nut="r2",
        scale_length=609.0,
        zero_fret_gap=gap,
    )
    settings = FretboardMachiningParameters()
    form = settings.with_form_settings(MachiningParameters(index_pin_distance=15.0))
    plan = plan_fretboard_machining(parameters.build(), form)

    x1 = plan.index_pin_positions[0][0]
    board = fretboard_outline_polygon(parameters.build())
    assert x1 == pytest.approx(min(point.x for point in board) - 15.0)


def test_the_machining_form_sets_the_fret_slot_cutter(geometry) -> None:  # type: ignore[no-untyped-def]
    machining = MachiningParameters(
        fret_slot_spindle_speed=24000.0,
        fret_slot_step_down=0.3,
        fret_slot_feed_rate=200.0,
    )
    plan = plan_fretboard_machining(
        geometry, FretboardMachiningParameters().with_form_settings(machining)
    )
    tool = plan.slots.tool
    assert tool is not None
    assert tool.spindle_speed == 24000.0 and tool.step_down == 0.3
    assert tool.feed_rate == 200.0
    assert f"in {math.ceil(geometry.fret_slot_depth / 0.3 - 1e-9)} passes" in " ".join(
        plan.slots.notes
    )
    program = GCodeWriter.for_parameters(machining).render(plan.slots, machining)
    assert "M3 S24000" in program
    assert "F200" in program and "F300" not in program
    # The defaults: 30 000 rpm, 0.2 mm a pass, 300 mm/min.
    default = MachiningParameters()
    assert default.fret_slot_spindle_speed == 30000.0
    assert default.fret_slot_step_down == 0.2
    assert default.fret_slot_feed_rate == 300.0
    with pytest.raises(ToolpathError, match="fret_slot_step_down"):
        MachiningParameters(fret_slot_step_down=0.0)
    with pytest.raises(ToolpathError, match="fret_slot_feed_rate"):
        MachiningParameters(fret_slot_feed_rate=0.0)
    fields = {
        field["name"]: field
        for group in parameter_schema()["machining"]
        for field in group["fields"]
    }
    for name in (
        "fret_slot_spindle_speed",
        "fret_slot_step_down",
        "fret_slot_feed_rate",
        "inlay_spindle_speed",
        "inlay_step_down",
    ):
        assert not fields[name]["advanced"] and fields[name]["help"]


def test_the_inlay_cutter_is_fast_and_shallow_too(geometry) -> None:  # type: ignore[no-untyped-def]
    default = plan_fretboard_machining(geometry, FretboardMachiningParameters())
    tool = default.inlays.tool
    assert tool is not None
    assert tool.spindle_speed == 30000.0 and tool.step_down == 0.2
    # Every pocket in passes of at most 0.2 mm down to its floor.
    levels = sorted(
        {round(move.z, 3) for move in default.inlays.toolpaths[0].moves if move.z < 0},
        reverse=True,
    )
    assert all(a - b <= 0.2 + 1e-6 for a, b in zip(levels, levels[1:], strict=False))
    machining = MachiningParameters(inlay_spindle_speed=28000.0, inlay_step_down=0.4)
    tuned = FretboardMachiningParameters().with_form_settings(machining)
    plan = plan_fretboard_machining(geometry, tuned)
    assert plan.inlays.tool is not None
    assert plan.inlays.tool.spindle_speed == 28000.0
    assert plan.inlays.tool.step_down == 0.4
    pieces = plan_inlay_machining(geometry.inlay_layout, tuned)
    assert pieces is not None and pieces.pieces.tool is not None
    assert pieces.pieces.tool.spindle_speed == 28000.0
    assert "M3 S28000" in GCodeWriter.for_parameters(machining).render(
        pieces.pieces, machining
    )


@pytest.mark.parametrize("nut_style", ["shelf", "zero_fret"])
def test_every_slot_starts_one_step_into_the_radius(nut_style: str) -> None:
    """No slot starts deeper than a pass: its cutter comes down over the
    radius at the start and feeds in one step."""
    geometry = replace(Prototype001Parameters(), nut_style=nut_style).build()  # type: ignore[arg-type]
    parameters = FretboardMachiningParameters(blank_thickness=7.0)
    plan = plan_fretboard_machining(geometry, parameters)
    surface = geometry.fretboard_surface
    skim = parameters.blank_thickness - surface.center_thickness
    origin_y = plan.index_pin_positions[0][1]

    def radius_z(machine_y: float) -> float:
        y = machine_y + origin_y
        return -(skim + surface.radius - math.sqrt(surface.radius**2 - y**2))

    step = parameters.slot.step_down
    for path in plan.slots.toolpaths:
        first = next(move for move in path.moves if not move.rapid)
        assert radius_z(first.y) - first.z <= step + 1e-6
        # Rapids stay over the radius, the last one 1 mm over it.
        rapids = [move for move in path.moves if move.rapid]
        assert all(move.z >= radius_z(move.y) + 1.0 - 1e-6 for move in rapids)
    assert any("not on the radiused surface" in note for note in plan.slots.notes)


def test_the_least_blank_is_told_unless_the_blank_is_given(plan, geometry) -> None:  # type: ignore[no-untyped-def]
    least = plan.least_stock
    assert least is not None
    (x1, _), (x2, _) = plan.index_pin_positions
    assert least.length == pytest.approx(math.ceil(x2 - x1 + 22.0))
    # The outline cutter's 6 mm each side instead of 35.
    assert least.width == pytest.approx(plan.stock_width - 2.0 * (35.0 - 6.0), abs=2)
    notes = " ".join(plan.index_pins.notes)
    assert f"{least.length:.0f} x {least.width:.0f} mm is enough" in notes
    given = plan_fretboard_machining(
        geometry, FretboardMachiningParameters(blank_width=70.0)
    )
    assert given.least_stock is None


def test_a_bought_blank_is_cut_as_it_is(geometry) -> None:  # type: ignore[no-untyped-def]
    # A 540 x 70 blank (all a tester can buy): the board centred on it,
    # the dowels still in its ends.
    parameters = FretboardMachiningParameters(blank_length=540.0, blank_width=70.0)
    plan = plan_fretboard_machining(geometry, parameters)
    assert (plan.stock_length, plan.stock_width) == (540.0, 70.0)
    assert plan.carrier is None
    (x1, _), (x2, _) = plan.index_pin_positions
    # The board runs 0 to 461.2 mm: 39.4 mm of blank past each end.
    assert -39.4 + 11.0 <= x1 < 0.0 and 461.2 < x2 <= 500.6 - 11.0
    notes = " ".join(plan.index_pins.notes)
    assert "540 x 70 x 6 mm, the board centred on it" in notes
    assert "39.4 mm of waste at each end, 6.9 mm each side" in notes
    # 6.9 mm beside the board, the cutter 6 mm: fix the blank down.
    assert any("double-sided tape" in note for note in plan.outline.notes)


def test_a_blank_too_short_for_the_pins_goes_on_a_carrier(geometry) -> None:  # type: ignore[no-untyped-def]
    short = FretboardMachiningParameters(blank_length=500.0, blank_width=70.0)
    with pytest.raises(ToolpathError, match="need 527 mm.*carrier"):
        plan_fretboard_machining(geometry, short)
    plan = plan_fretboard_machining(geometry, replace(short, carrier_thickness=12.0))
    carrier = plan.carrier
    assert carrier is not None
    assert plan.stock_length == 500.0
    assert carrier.length == pytest.approx(527.2, abs=0.1)
    assert carrier.nut_overhang + carrier.end_overhang == pytest.approx(
        carrier.length - 500.0
    )
    assert (carrier.width, carrier.thickness) == (70.0, 12.0)
    # Drilled through the blank and the carrier into the spoilboard.
    for path in plan.index_pins.toolpaths:
        assert path.deepest_z() == pytest.approx(-(6.0 + 12.0 + 0.5))
    assert "carrier board at least 527 x 70 x 12 mm" in " ".join(plan.index_pins.notes)
    assert not any("double-sided tape" in note for note in plan.outline.notes)


@pytest.mark.parametrize(
    ("given", "message"),
    [
        ({"blank_length": 400.0}, "461.2 mm long: a 400 mm blank"),
        ({"blank_width": 50.0}, "56.1 mm wide at its widest: a 50 mm blank"),
        ({"carrier_thickness": 0.0}, "carrier_thickness must be"),
    ],
)
def test_the_board_must_fit_its_blank(geometry, given, message) -> None:  # type: ignore[no-untyped-def]
    with pytest.raises(ToolpathError, match=message):
        plan_fretboard_machining(geometry, FretboardMachiningParameters(**given))


def test_a_thick_blank_is_roughed_before_the_radius(geometry) -> None:  # type: ignore[no-untyped-def]
    plan = plan_fretboard_machining(
        geometry, FretboardMachiningParameters(blank_thickness=11.0)
    )
    rough, finish = plan.radius.toolpaths
    assert rough.name == "Radius roughing"
    # Down to 6 mm at the edges, its first layer no deeper than 3 mm.
    cutting = [move.z for move in rough.moves if move.z < 0.0]
    assert max(cutting) >= -3.0
    assert min(cutting) == pytest.approx(finish.deepest_z())
    assert finish.deepest_z() < -5.0
    assert any("Roughed first in layers" in note for note in plan.radius.notes)
    # One as thick as the board needs no roughing.
    default = plan_fretboard_machining(geometry, FretboardMachiningParameters())
    assert [path.name for path in default.radius.toolpaths] == ["Radius surface"]


@pytest.mark.parametrize("radius_tool", ["ball", "flat"])
@pytest.mark.parametrize("thickness", [6.0, 8.0])
def test_a_blank_as_thick_as_the_board_is_enough(
    thickness: float, radius_tool: Literal["ball", "flat"]
) -> None:
    # Left empty, a 6 mm board is cut from 6 mm of wood (it asked for 7,
    # and refused an 8 mm board).
    board = replace(Prototype001Parameters(), fretboard_thickness=thickness).build()
    parameters = FretboardMachiningParameters(radius_tool=radius_tool)
    plan = plan_fretboard_machining(board, parameters)
    through = thickness + parameters.flat.through_overshoot

    assert plan.stock_thickness == thickness
    assert plan.index_pins.toolpaths[0].deepest_z() == pytest.approx(-through)
    assert plan.outline.toolpaths[-1].deepest_z() == pytest.approx(-through)
    # The crown is the blank's own top, the sides fall by the radius.
    cut = [move for move in plan.radius.toolpaths[0].moves if not move.rapid]
    crown = [move.z for move in cut if abs(move.y + plan.origin_y) < 0.51]
    assert min(crown) == pytest.approx(0.0, abs=0.001)
    assert min(move.z for move in cut) < -0.8
    # Markers and slots are as deep under the crown as ever.
    assert min(path.deepest_z() for path in plan.inlays.toolpaths) == (
        pytest.approx(-board.inlay_layout.depth)
    )
    slot = plan.slots.toolpaths[0]
    middle = [m.z for m in slot.moves if abs(m.y + plan.origin_y) < 0.51]
    assert min(middle) == pytest.approx(-board.fret_slot_depth, abs=0.01)
    # The programs say so, and none speaks of a crown 0 mm lower.
    notes = [" ".join(setup.notes) for setup in plan.setups]
    assert f"x {thickness:g} mm, with 35 mm of waste" in notes[0]
    assert "The crown is the blank's own top" in notes[1]
    assert "falls away either side of the crown" in notes[2]
    assert not any(" 0 mm" in note for note in notes)


def test_the_flat_end_mill_can_cut_the_radius(geometry) -> None:  # type: ignore[no-untyped-def]
    parameters = FretboardMachiningParameters(blank_thickness=7.0, radius_tool="flat")
    plan = plan_fretboard_machining(geometry, parameters)
    surface = geometry.fretboard_surface
    skim = parameters.blank_thickness - surface.center_thickness

    assert plan.radius.tool is parameters.flat
    assert plan.radius.description.endswith("flat end mill")
    tips: dict[float, float] = {}
    for move in plan.radius.toolpaths[0].moves:
        if not move.rapid and move.z < 0.0:
            tips[move.y] = min(move.z, tips.get(move.y, 0.0))
    # Its edge reaches a radius past its middle, up the board's curve: the
    # lowest pass over each point leaves the radius whole, low steps on it.
    for y in range(-28, 29):
        left = min(
            z
            for pass_y, z in tips.items()
            if abs(pass_y + plan.origin_y - y) <= parameters.flat.tool_radius
        )
        radius = surface.radius - math.sqrt(surface.radius**2 - y * y)
        assert -0.001 <= left + skim + radius < 0.1
    # The scallops stay the ball nose's.
    scalloped = replace(Prototype001Parameters(), fretboard_scalloped=True).build()
    scallops = plan_fretboard_machining(scalloped, parameters).scallops
    assert scallops is not None and scallops.tool is parameters.ball


def test_the_form_chooses_the_radius_s_cutter() -> None:
    chosen = {"machining": {"fretboard_radius_tool": "flat"}}
    result = fretboard_radius_program(chosen)
    assert result["name"] == "Fretboard_radius_only_6mm_flathead.nc"
    assert "flat end mill" in result["text"] and "ball nose" not in result["text"]
    # A thick blank is roughed in layers with it too.
    thick = {"fretboard_radius_tool": "flat", "fretboard_blank_thickness": 11.0}
    assert "Radius roughing" in fretboard_radius_program({"machining": thick})["text"]

    fields = {
        field["name"]: field for field in parameter_schema()["machining"][0]["fields"]
    }
    choice = fields["fretboard_radius_tool"]
    assert choice["default"] == "ball" and choice["options"] == ["ball", "flat"]
    assert choice["advanced"] is False
    assert choice["labels"]["flat"].startswith("Flat end mill")
    with pytest.raises(ToolpathError, match="fretboard_radius_tool"):
        MachiningParameters(fretboard_radius_tool="vee")  # type: ignore[arg-type]


def test_the_form_sets_the_blank() -> None:
    machining = MachiningParameters(
        fretboard_blank_length=540.0,
        fretboard_blank_width=70.0,
        fretboard_blank_thickness=8.0,
        fretboard_carrier_thickness=10.0,
    )
    parameters = FretboardMachiningParameters().with_form_settings(machining)
    assert (
        parameters.blank_length,
        parameters.blank_width,
        parameters.blank_thickness,
        parameters.carrier_thickness,
    ) == (540.0, 70.0, 8.0, 10.0)
    fields = {
        field["name"]: field for field in parameter_schema()["machining"][0]["fields"]
    }
    for name in (
        "fretboard_blank_length",
        "fretboard_blank_width",
        "fretboard_blank_thickness",
        "fretboard_carrier_thickness",
    ):
        assert fields[name]["advanced"] is False
    assert fields["fretboard_blank_length"]["type"] == "optional_float"
    assert fields["fretboard_blank_thickness"]["type"] == "optional_float"
    assert fields["fretboard_blank_thickness"]["default"] is None
    with pytest.raises(ToolpathError, match="fretboard_blank_width"):
        MachiningParameters(fretboard_blank_width=-1.0)
    with pytest.raises(ToolpathError, match="fretboard_blank_thickness"):
        MachiningParameters(fretboard_blank_thickness=0.0)


def test_a_board_already_made_gets_its_radius_alone(geometry, parameters) -> None:  # type: ignore[no-untyped-def]
    setup = plan_fretboard_radius(geometry, parameters)
    outline = fretboard_outline_polygon(geometry)
    length = max(p.x for p in outline) - min(p.x for p in outline)
    half = max(abs(p.y) for p in outline)
    surface = geometry.fretboard_surface
    skim = parameters.blank_thickness - surface.center_thickness

    assert setup.name == "Fretboard_radius_only"
    assert setup.tool is parameters.ball and setup.reference_points == ()
    assert "centre of the fretboard's end" in (setup.work_zero or "")
    # From the centre of the board's end, along the centre line toward the
    # nut first; run 10 mm past the board every way.
    first = next(path for path in setup.toolpaths if path.moves)
    start = next(move for move in first.moves if not move.rapid)
    assert (start.x, start.y) == (-RERADIUS_OVERRUN, 0.0)
    moves = [move for path in setup.toolpaths for move in path.moves]
    cut = [move for move in moves if not move.rapid]
    assert min(move.x for move in cut) == pytest.approx(-RERADIUS_OVERRUN)
    assert max(move.x for move in cut) == pytest.approx(length + RERADIUS_OVERRUN)
    assert max(abs(move.y) for move in cut) == pytest.approx(half + RERADIUS_OVERRUN)
    # The crown its skim down, nothing deeper than the edges' depth.
    crown = [move.z for move in cut if move.y == 0.0]
    assert max(crown) == pytest.approx(-skim, abs=0.01)
    edge = skim + surface.radius - math.sqrt(surface.radius**2 - half**2)
    assert min(move.z for move in cut) >= -edge - 0.01
    # A board thinner now than the design's cannot be cut to it.
    with pytest.raises(ToolpathError, match="at least as thick"):
        plan_fretboard_radius(geometry, replace(parameters, blank_thickness=3.0))


def test_the_page_gets_the_radius_alone_as_a_program() -> None:
    result = fretboard_radius_program({"prototype": {}, "machining": {}})

    assert result["name"] == "Fretboard_radius_only_6mm_ballnose.nc"
    assert "(Work zero: the centre of the fretboard's end at the body" in result["text"]
    thin = {"machining": {"fretboard_blank_thickness": 3.0}}
    assert "at least as thick" in fretboard_radius_program(thin)["error"]
