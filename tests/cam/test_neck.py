"""Tests for the two-sided neck machining plan on Prototype001."""

import math
from dataclasses import replace

import pytest

from cncguitarwizard.cam import (
    GRBLWriter,
    MachiningParameters,
    NeckMachiningParameters,
    Setup,
    ToolpathError,
    neck_plan_polygon,
    plan_neck_machining,
)
from cncguitarwizard.cam.neck import SCARF_ALLOWANCE
from cncguitarwizard.cam.planar import distance_to_boundary, offset_polygon
from cncguitarwizard.geometry.neck import neck_loft_rows
from cncguitarwizard.geometry.primitives import Point2D, point_in_polygon
from cncguitarwizard.geometry.primitives.offset import EdgeGrid, signed_area
from cncguitarwizard.presets import Prototype001Parameters


@pytest.fixture(scope="module")
def geometry():  # type: ignore[no-untyped-def]
    return Prototype001Parameters().build()


@pytest.fixture(scope="module")
def parameters() -> NeckMachiningParameters:
    return NeckMachiningParameters()


@pytest.fixture(scope="module")
def plan(geometry, parameters):  # type: ignore[no-untyped-def]
    return plan_neck_machining(geometry, parameters)


def test_plan_polygon_joins_headstock_neck_and_heel(geometry) -> None:  # type: ignore[no-untyped-def]
    polygon = neck_plan_polygon(geometry)
    xs = [point.x for point in polygon]

    assert min(xs) == pytest.approx(-150.0)
    assert max(xs) == pytest.approx(461.2)
    assert point_in_polygon(Point2D(-100.0, 0.0), polygon)
    assert point_in_polygon(Point2D(300.0, 0.0), polygon)
    assert point_in_polygon(Point2D(459.0, 27.0), polygon)
    assert not point_in_polygon(Point2D(300.0, 40.0), polygon)


def test_plan_has_five_setups_with_their_tools(plan, parameters) -> None:  # type: ignore[no-untyped-def]
    assert [setup.name for setup in plan.setups] == [
        "Neck_index_pins",
        "Neck_top",
        "Neck_back_rough",
        "Neck_back_finish",
        "Neck_back_outline",
    ]
    assert plan.back_finish.tool is parameters.ball
    assert plan.back_rough.tool is parameters.flat
    top_names = [path.name for path in plan.top.toolpaths]
    assert top_names[0] == "Truss-rod channel"
    assert "Headstock face roughing" in top_names
    assert sum(name.endswith("centre mark") for name in top_names) == 6


def test_index_pins_sit_in_the_waste_beyond_tip_and_heel(  # type: ignore[no-untyped-def]
    plan, geometry, parameters
) -> None:
    polygon = neck_plan_polygon(geometry)
    (x1, y1), (x2, y2) = plan.index_pin_positions
    clearance = (
        parameters.flat.pin_diameter / 2.0
        + parameters.flat.tool_diameter
        + parameters.flat.index_pin_wall
    )

    assert y1 == 0.0 and y2 == 0.0
    assert x1 < -150.0 and x2 > 461.2
    for pin in (Point2D(x1, y1), Point2D(x2, y2)):
        assert not point_in_polygon(pin, polygon)
        assert distance_to_boundary(pin, polygon) >= clearance
    assert plan.top.reference_points == ((x2 - x1, 0.0),)
    assert plan.back_finish.reference_points == plan.top.reference_points


def test_index_pin_distance_sets_both_neck_pins_from_its_ends(geometry) -> None:  # type: ignore[no-untyped-def]
    machining = MachiningParameters(index_pin_distance=40.0)
    # Planned coarsely: the dowels and blank are the same, the back sooner.
    coarse = replace(NeckMachiningParameters(), grid_spacing_x=10.0, grid_spacing_y=5.0)
    plan = plan_neck_machining(geometry, coarse.with_form_settings(machining))

    # 150 mm before the nut is the headstock's tip, 461.2 past it the heel's
    # end; the blank reaches 3 + 8 mm (dowel radius, edge margin) past each.
    (x1, _), (x2, _) = plan.index_pin_positions
    assert x1 == pytest.approx(-190.0) and x2 == pytest.approx(501.2)
    assert plan.stock_length == pytest.approx(501.2 + 190.0 + 22.0)


def test_the_least_blank_holds_every_cut_and_dowel(plan) -> None:  # type: ignore[no-untyped-def]
    # Regression: the blank with its 35 mm of waste to clamp all round was
    # called the least, far more than the cuts and the dowels need.
    least = plan.least_stock
    assert least is not None
    # 3 + 8 mm (dowel radius, edge margin) past each dowel; the groove's
    # 6.5 mm beside the neck.
    (x1, _), (x2, _) = plan.index_pin_positions
    assert least.length == pytest.approx(math.ceil(x2 - x1 + 22.0))
    assert least.width == pytest.approx(plan.stock_width - 2.0 * (35.0 - 6.5), abs=2)
    for setup in plan.setups:
        mirror = -1.0 if "_back" in setup.name else 1.0
        for path in setup.toolpaths:
            for move in path.moves:
                if move.rapid or move.z > -0.1:
                    continue
                x, y = plan.origin_x + move.x, plan.origin_y + mirror * move.y
                assert least.min_x + 2.5 <= x <= least.max_x - 2.5, path.name
                assert least.min_y + 2.5 <= y <= least.max_y - 2.5, path.name
    # The corners beside the headstock's tip are left whole for screws.
    corner = Point2D(least.min_x + 9.0, least.max_y - 9.0)
    for setup in plan.setups[1:]:
        mirror = -1.0 if "_back" in setup.name else 1.0
        for path in setup.toolpaths:
            for move in path.moves:
                if not move.rapid and move.z < -0.1:
                    x, y = plan.origin_x + move.x, plan.origin_y + mirror * move.y
                    assert math.hypot(x - corner.x, abs(y) - corner.y) > 9.0 + 3.0
    notes = " ".join(plan.index_pins.notes)
    assert "35 mm of waste" in notes
    assert f"{least.length:.0f} x {least.width:.0f} mm is enough" in notes


def test_the_least_blank_says_where_a_one_sided_headstocks_dowels_go() -> None:
    from cncguitarwizard.presets.styles import STYLES

    style = STYLES["stratocaster"]
    strat = Prototype001Parameters(**style.prototype_values(style.instruments[0]))
    plan = plan_neck_machining(strat.build(wired=False), NeckMachiningParameters())
    least = plan.least_stock
    assert least is not None
    low, high = math.ceil(-least.min_y), math.ceil(least.max_y)
    assert high - low > 10
    note = f"{low} mm from one edge and {high} mm from the other"
    assert any(note in text for text in plan.index_pins.notes)


def test_truss_rod_and_headstock_face_depths(plan, geometry) -> None:  # type: ignore[no-untyped-def]
    paths = {path.name: path for path in plan.top.toolpaths}
    truss = geometry.truss_rod_channel
    headstock = geometry.headstock

    assert paths["Truss-rod channel"].deepest_z() == pytest.approx(-truss.depth)
    # A flat tool can go no deeper than the highest surface point under
    # it, so the face pass bottoms out at the headstock tip's own height.
    face = paths["Headstock face finishing"]
    assert face.deepest_z() == pytest.approx(
        headstock.face_z(-headstock.plan.length), abs=0.1
    )
    mark = paths["Tuner bass 1 centre mark"]
    hole = geometry.tuner_layout.holes[0]
    assert mark.deepest_z() == pytest.approx(
        headstock.face_z(hole.center.x) - 0.5, abs=1e-6
    )


def test_ball_finish_never_cuts_below_the_neck_back(plan, geometry, parameters) -> None:  # type: ignore[no-untyped-def]
    """Every finishing move keeps the ball above every sampled back-surface point."""
    thickness = plan.stock_thickness
    r = parameters.ball.tool_radius
    origin_x, origin_y = plan.index_pin_positions[0]
    # The model's own sections, the turn into the headstock with them.
    rows = [
        row
        for row in neck_loft_rows(
            geometry.neck_surface, geometry.headstock, geometry.joint_fillet_radius
        )
        if row[0].x > -20.0
    ][::6]
    vertices = [
        (point.x - origin_x, -(point.y - origin_y), -(thickness + point.z))
        for row in rows
        for point in row[::2]
    ]
    finish_moves = [
        move for move in plan.back_finish.toolpaths[0].moves if not move.rapid
    ]
    checked = 0
    for vx, vy, vz in vertices:
        for move in finish_moves:
            d = math.hypot(move.x - vx, move.y - vy)
            if d > r:
                continue
            checked += 1
            centre_z = move.z + r
            # 0.1 mm covers the grid sampling of the steep edge zone.
            assert centre_z >= vz + math.sqrt(r * r - d * d) - 0.1, (vx, vy, vz)
    assert checked > 1000


def test_roughing_stays_above_the_finished_surface_and_within_the_blank(  # type: ignore[no-untyped-def]
    plan, parameters
) -> None:
    rough = plan.back_rough.toolpaths[0]
    finish = plan.back_finish.toolpaths[0]
    skin_level = -(plan.stock_thickness - parameters.skin)

    assert rough.deepest_z() >= skin_level - 1e-6
    assert finish.deepest_z() >= skin_level - 1e-6
    # The heel back (20 mm thick) is the shallowest neck-wood cut: 20 mm
    # above the glue plane, whatever the blank's thickness.
    assert finish.deepest_z() <= -(plan.stock_thickness - 20.0)


def test_outline_cuts_the_skin_with_tabs(plan, parameters) -> None:  # type: ignore[no-untyped-def]
    outline = plan.back_outline.toolpaths[0]
    thickness = plan.stock_thickness
    cut_moves = [move for move in outline.moves if not move.rapid]

    assert outline.deepest_z() == pytest.approx(
        -(thickness + parameters.flat.through_overshoot)
    )
    tab_top = (
        -(thickness + parameters.flat.through_overshoot) + parameters.flat.tab_height
    )
    assert any(abs(move.z - tab_top) < 1e-6 for move in cut_moves)
    # Nothing but the tab lifts rises above the skin: the pass starts
    # 0.5 mm above it and the tabs stay within the carved trench.
    assert all(move.z <= tab_top + 1e-6 for move in cut_moves if move.z < 0.0)


def test_the_finish_says_the_edges_are_left_square(geometry, parameters) -> None:  # type: ignore[no-untyped-def]
    def says(setup: Setup) -> bool:
        return any("edges are left square, 2 mm high" in note for note in setup.notes)

    plan = plan_neck_machining(geometry, parameters)
    assert not says(plan.back_rough) and says(plan.back_finish)
    assert any("left square 2 mm high" in n for n in plan.back_outline.notes)
    ball = plan_neck_machining(geometry, replace(parameters, back_cut="ball"))
    assert says(ball.back_rough) and ball.back_finish is None
    # The headstock's edges are cut square through: nothing left to round.
    block = plan_neck_machining(geometry, replace(parameters, blank="laminated"))
    assert says(block.back_finish)
    assert block.headstock_setups
    assert not any(says(setup) for setup in block.headstock_setups)


def test_blank_too_thin_for_the_headstock_is_thickened(geometry) -> None:  # type: ignore[no-untyped-def]
    plan = plan_neck_machining(geometry, NeckMachiningParameters(blank_thickness=30.0))

    # The face falls from the nut's 5 mm seat: the last 145 mm at 8 deg drop
    # 20.38 mm, plus 16 mm / cos 8 deg.
    assert plan.stock_thickness == pytest.approx(36.6, abs=0.05)
    assert "more than the 30 mm blank_thickness" in " ".join(plan.setups[0].notes)


def test_a_six_in_line_headstock_thickens_the_blank() -> None:
    from dataclasses import replace

    from cncguitarwizard.presets import Prototype001Parameters

    geometry = replace(Prototype001Parameters(), headstock_style="6_inline").build()
    plan = plan_neck_machining(geometry, NeckMachiningParameters())

    assert plan.stock_thickness == pytest.approx(42.9, abs=0.05)


def test_setups_render_with_their_own_tool_lines(plan) -> None:  # type: ignore[no-untyped-def]
    writer = GRBLWriter()
    finish = writer.render(plan.back_finish, MachiningParameters())
    rough = writer.render(plan.back_rough, MachiningParameters())

    # The tool line follows the version, the review note (two lines) and
    # the setup.
    assert "ball nose" in finish.splitlines()[4]
    assert "end mill" in rough.splitlines()[4]
    assert finish.rstrip().endswith("M2")


def test_plan_follows_a_longer_scale(geometry) -> None:  # type: ignore[no-untyped-def]
    longer = replace(Prototype001Parameters(), scale_length=647.7).build()
    plan = plan_neck_machining(longer, NeckMachiningParameters())

    assert plan.index_pin_positions[1][0] > 489.8
    assert plan.stock_length > 681.0


def _cut_span(path) -> float:  # type: ignore[no-untyped-def]
    """Return how far along X the tool centre travels while cutting."""
    xs = [move.x for move in path.moves if not move.rapid and move.z < 0.0]
    return max(xs) - min(xs)


@pytest.mark.parametrize("adjustment", ["heel", "headstock"])
def test_truss_rod_steps_run_over_their_neighbours(adjustment: str) -> None:
    # A round cutter leaves its radius in every corner: each pocket runs a
    # tool radius on over the next part (and toward the adjuster), so the
    # rod's square blocks meet no corner; the channel's anchor end stays.
    geometry = replace(
        Prototype001Parameters(), truss_rod_adjustment=adjustment
    ).build()
    parameters = NeckMachiningParameters()
    radius = MachiningParameters(stock_margin=35.0).tool_radius
    paths = {p.name: p for p in plan_neck_machining(geometry, parameters).top.toolpaths}
    truss = geometry.truss_rod_channel

    # Tool-centre travel = part length + 2 overruns - the tool's diameter.
    assert _cut_span(paths["Truss-rod step"]) == pytest.approx(
        truss.step_length, abs=0.05
    )
    assert _cut_span(paths["Truss-rod pocket"]) == pytest.approx(
        truss.pocket_length, abs=0.05
    )
    assert _cut_span(paths["Truss-rod channel"]) == pytest.approx(
        truss.channel_length - radius, abs=0.05
    )
    notes = " ".join(plan_neck_machining(geometry, parameters).top.notes)
    assert "each run 3 mm on over their neighbours" in notes


def test_a_flat_headstock_face_is_milled_4_mm_down() -> None:
    # At 0 degrees the face is set 4 mm below the glue face behind the nut
    # shelf, so the strings break over the nut toward the tuners.
    geometry = replace(Prototype001Parameters(), headstock_angle=0.0).build()
    top = plan_neck_machining(geometry, NeckMachiningParameters()).top
    paths = {path.name: path for path in top.toolpaths}

    assert paths["Headstock face finishing"].deepest_z() == pytest.approx(-4.0)
    assert any("milled 4 mm below the glue face" in note for note in top.notes)


@pytest.mark.parametrize("face_drop", [None, 0.0])
def test_a_flat_headstocks_tuner_holes_are_bored_right_through(
    face_drop: float | None,
) -> None:
    geometry = replace(
        Prototype001Parameters(), headstock_angle=0.0, headstock_face_drop=face_drop
    ).build()
    parameters = NeckMachiningParameters(grid_spacing_x=10.0, grid_spacing_y=5.0)
    plan = plan_neck_machining(geometry, parameters)
    headstock = geometry.headstock
    holes = [path for path in plan.top.toolpaths if path.name.startswith("Tuner")]
    origin_x, origin_y = plan.index_pin_positions[0]

    assert [path.name for path in holes] == [
        f"Tuner {hole.side} {hole.index} hole" for hole in geometry.tuner_layout.holes
    ]
    for path, hole in zip(holes, geometry.tuner_layout.holes, strict=True):
        # From the face through the headstock's back, and no deeper.
        assert path.deepest_z() == pytest.approx(
            -headstock.face_drop
            - headstock.thickness
            - parameters.flat.through_overshoot
        )
        reach = max(
            math.hypot(
                move.x - (hole.center.x - origin_x), move.y - (hole.center.y - origin_y)
            )
            for move in path.moves
        )
        assert reach + parameters.flat.tool_radius == pytest.approx(hole.diameter / 2)
    assert plan.top.description.endswith("tuner holes")
    assert any("bored right through" in note for note in plan.top.notes)
    assert not any("centre marks" in note for note in plan.top.notes)


def test_tuner_holes_narrower_than_the_end_mill_are_only_marked() -> None:
    geometry = replace(Prototype001Parameters(), headstock_angle=0.0).build()
    wide = NeckMachiningParameters(
        flat=MachiningParameters(tool_diameter=12.0, stock_margin=35.0),
        grid_spacing_x=10.0,
        grid_spacing_y=5.0,
    )
    plan = plan_neck_machining(geometry, wide)
    names = [path.name for path in plan.top.toolpaths]

    assert "Tuner bass 1 centre mark" in names
    assert not any(name.endswith("hole") for name in names)
    assert any(
        "12 mm end mill is wider than the 10 mm holes" in note
        for note in plan.top.notes
    )


def test_a_headless_neck_says_nothing_of_tuner_holes() -> None:
    geometry = replace(
        Prototype001Parameters(),
        headless=True,
        headstock_angle=0.0,
        headstock_root_length=20.0,
    ).build()
    coarse = NeckMachiningParameters(grid_spacing_x=10.0, grid_spacing_y=5.0)
    top = plan_neck_machining(geometry, coarse).top

    assert "tuner" not in top.description.lower()
    assert not any("Tuner" in note or "tuner holes" in note for note in top.notes)


def test_a_flat_headstock_not_set_down_leaves_its_face_unmilled() -> None:
    geometry = replace(
        Prototype001Parameters(), headstock_angle=0.0, headstock_face_drop=0.0
    ).build()
    top = plan_neck_machining(geometry, NeckMachiningParameters()).top
    names = [path.name for path in top.toolpaths]

    assert "Headstock face roughing" not in names
    assert "Headstock face finishing" not in names
    assert any("level with the glue face" in note for note in top.notes)


def test_a_flat_headstock_neck_comes_from_a_20_mm_plank() -> None:
    # The neck and the set-down flat headstock both end 20 mm below the
    # glue face: the plank alone is enough, with no block to glue on.
    geometry = replace(Prototype001Parameters(), headstock_angle=0.0).build()
    plan = plan_neck_machining(geometry, NeckMachiningParameters())

    assert plan.stock_thickness == 20.0
    assert plan.plank_thickness == 20.0
    assert plan.headstock_block is None
    assert not any("laminate" in note for note in plan.index_pins.notes)


def test_an_angled_headstock_block_is_as_thick_as_the_neck_plank(geometry) -> None:  # type: ignore[no-untyped-def]
    plan = plan_neck_machining(geometry, NeckMachiningParameters())
    block = plan.headstock_block
    headstock = geometry.headstock

    assert block is not None
    # The block is usually cut from the same 20 mm plank as the neck.
    assert plan.plank_thickness == 20.0 and block.thickness == 20.0
    # It starts where the headstock's back first falls below the plank.
    back = headstock.face_z(block.start_x) - headstock.thickness / math.cos(
        math.radians(headstock.angle.angle_degrees)
    )
    assert -21.0 < back <= -20.0 + 1e-6
    # It runs just past the tip, short of the tip's index pin, and is wide
    # enough for the outline cut.
    tip_pin_x = min(x for x, _ in plan.index_pin_positions)
    assert block.end_x < -headstock.plan.length
    assert tip_pin_x + 0.5 * NeckMachiningParameters().flat.pin_diameter < block.end_x
    assert block.width >= 2.0 * max(abs(p.y) for p in headstock.plan.boundary) + 12
    # A solid blank's notes offer the laminated way.
    assert any("blank='laminated'" in note for note in plan.index_pins.notes)


def test_a_laminated_blank_cuts_the_neck_first_and_the_headstock_after(  # type: ignore[no-untyped-def]
    geometry,
) -> None:
    plan = plan_neck_machining(geometry, NeckMachiningParameters(blank="laminated"))
    block = plan.headstock_block
    assert block is not None
    origin_x = plan.index_pin_positions[0][0]

    assert [setup.name for setup in plan.setups] == [
        "Neck_index_pins",
        "Neck_top",
        "Neck_back_rough",
        "Neck_back_finish",
        "Headstock_top",
        "Headstock_back_rough",
        "Headstock_back_finish",
        "Neck_back_outline",
    ]
    assert len(plan.preview_outlines) == len(plan.setups)
    assert plan.stock_thickness == plan.plank_thickness + block.thickness == 40.0

    def cuts(setup):  # type: ignore[no-untyped-def]
        return [m for p in setup.toolpaths for m in p.moves if not m.rapid]

    # Before the block: everything within the 20 mm plank, the neck's back
    # only from where the headstock needs the block on to the heel.
    assert min(m.z for m in cuts(plan.index_pins)) == pytest.approx(-20.5)
    for setup in (plan.top, plan.back_rough, plan.back_finish):
        assert min(m.z for m in cuts(setup)) >= -20.0
    for setup in (plan.back_rough, plan.back_finish):
        assert min(m.x for m in cuts(setup)) + origin_x >= block.start_x - 1e-6
    assert not any(
        "Headstock face" in path.name or "Tuner" in path.name
        for path in plan.top.toolpaths
    )
    # After it: the face and tuner marks, then the headstock's back through
    # the full 40 mm, only back to its root.
    headstock_top, headstock_rough, headstock_finish = plan.headstock_setups
    assert any("Tuner" in path.name for path in headstock_top.toolpaths)
    assert min(m.z for m in cuts(headstock_top)) < -20.0
    for setup in (headstock_rough, headstock_finish):
        assert max(m.x for m in cuts(setup)) + origin_x <= block.start_x + 6.0 + 1e-6
        assert min(m.z for m in cuts(setup)) == pytest.approx(-38.0)
    assert any("Glue the" in note for note in headstock_top.notes)
    # The outline last, through the whole 40 mm.
    assert min(m.z for m in cuts(plan.back_outline)) == pytest.approx(-40.5)


def test_a_flat_headstock_needs_no_laminating(  # type: ignore[no-untyped-def]
) -> None:
    geometry = replace(Prototype001Parameters(), headstock_angle=0.0).build()
    plan = plan_neck_machining(geometry, NeckMachiningParameters(blank="laminated"))

    assert plan.headstock_setups == () and plan.headstock_block is None
    assert plan.stock_thickness == 20.0


def test_a_given_blank_thickness_is_raised_when_too_thin_and_kept_when_thicker() -> (
    None
):
    geometry = Prototype001Parameters().build()
    thick = plan_neck_machining(geometry, NeckMachiningParameters(blank_thickness=45.0))

    assert thick.stock_thickness == 45.0


def test_the_ball_nose_alone_can_carve_the_back(geometry, plan) -> None:  # type: ignore[no-untyped-def]
    ball = plan_neck_machining(geometry, NeckMachiningParameters(back_cut="ball"))
    assert [setup.name for setup in ball.setups] == [
        "Neck_index_pins",
        "Neck_top",
        "Neck_back",
        "Neck_back_outline",
    ]
    back = ball.back_rough
    assert ball.back_finish is None
    assert back.tool.tool_tip == "ball"
    groove, rough, finish = back.toolpaths
    assert [path.name for path in back.toolpaths] == [
        "Neck outline groove",
        "Neck back roughing",
        "Neck back finishing",
    ]
    # Its finish is the two-program plan's own, and so is the depth.
    assert plan.back_finish is not None
    two = plan.back_finish.toolpaths[0]
    assert finish.deepest_z() == pytest.approx(two.deepest_z())
    assert len(finish.moves) == len(two.moves)
    # Layers no deeper than the ball's step-down, from the top.
    for path in (groove, rough):
        levels = sorted({round(m.z, 3) for m in path.moves if m.z < 0.0}, reverse=True)
        assert levels[0] >= -back.tool.step_down
    assert "no tool change" in " ".join(back.notes)
    assert len(ball.preview_outlines) == len(ball.setups)


def test_a_laminated_neck_cuts_its_headstock_with_the_ball_nose_too(geometry) -> None:  # type: ignore[no-untyped-def]
    plan = plan_neck_machining(
        geometry, NeckMachiningParameters(back_cut="ball", blank="laminated")
    )
    names = [setup.name for setup in plan.setups]
    assert names == [
        "Neck_index_pins",
        "Neck_top",
        "Neck_back",
        "Headstock_top",
        "Headstock_back",
        "Neck_back_outline",
    ]
    assert "After Neck_back, glue" in " ".join(plan.index_pins.notes)
    assert len(plan.preview_outlines) == len(plan.setups)
    with pytest.raises(ToolpathError, match="back_cut"):
        NeckMachiningParameters(back_cut="flat")  # type: ignore[arg-type]


@pytest.fixture(scope="module")
def scarf_plan(geometry):  # type: ignore[no-untyped-def]
    return plan_neck_machining(geometry, NeckMachiningParameters(blank="scarf"))


def _cuts(setup):  # type: ignore[no-untyped-def]
    return [m for p in setup.toolpaths for m in p.moves if not m.rapid]


def test_a_scarf_blank_glues_the_headstock_on_at_its_angle(  # type: ignore[no-untyped-def]
    geometry, scarf_plan
) -> None:
    headstock = geometry.headstock
    scarf = scarf_plan.scarf
    assert scarf is not None
    cosine = math.cos(math.radians(headstock.angle.angle_degrees))

    # The offcut of the same 20 mm plank, sawn across at the headstock's 8
    # degrees: the slope runs from the neck's face to the plank's back.
    assert scarf.angle_degrees == 8.0
    assert scarf.plank == scarf.piece_thickness == 20.0
    tangent = math.tan(math.radians(scarf.angle_degrees))
    assert (scarf.slope_top_x - scarf.slope_bottom_x) * tangent == pytest.approx(20.0)
    # Past the slope's foot the blank's underside is the piece's glued face.
    assert scarf.back_z(scarf.slope_bottom_x - 1e-9) == pytest.approx(-20.0)
    assert scarf.back_z(-100.0) == pytest.approx((-100.0 - scarf.slope_top_x) * tangent)
    # The joint lies under the fretboard, past the nut; the break line, where
    # the piece's face meets the neck's, is its allowance behind the face's.
    assert scarf.slope_top_x > 100.0
    assert headstock.face_z(scarf.break_x) + SCARF_ALLOWANCE / cosine == (
        pytest.approx(0.0)
    )
    # Wood on both faces: the glued face lies at least the allowance under
    # the headstock's back.
    back = headstock.face_z(-100.0) - headstock.thickness / cosine
    assert scarf.back_z(-100.0) <= back - SCARF_ALLOWANCE / cosine + 1e-9
    # Its far end, just past the tip, is the glued blank's deepest point;
    # the riser holds it clear of the spoilboard.
    assert scarf.piece_end_x < -headstock.plan.reach
    assert scarf_plan.stock_thickness == scarf.depth
    assert scarf.depth >= -scarf.back_z(scarf.piece_end_x) - 1e-9
    assert scarf.riser >= scarf.depth - scarf.plank + 2.0
    notes = " ".join(scarf_plan.index_pins.notes)
    assert "Saw it across at 8 degrees" in notes and "Turn the offcut over" in notes
    assert f"riser at least {scarf.riser:g} mm" in notes


def test_a_scarf_blank_is_cut_from_its_break_line_on_three_dowels(  # type: ignore[no-untyped-def]
    scarf_plan,
) -> None:
    scarf = scarf_plan.scarf
    assert scarf is not None
    assert [setup.name for setup in scarf_plan.setups] == [
        "Neck_index_pins",
        "Neck_top",
        "Neck_back_rough",
        "Neck_back_finish",
        "Headstock_back_rough",
        "Headstock_back_finish",
        "Neck_back_outline",
    ]
    assert len(scarf_plan.preview_outlines) == len(scarf_plan.setups)
    # The work zero is the break line on the centreline, every program's.
    assert (scarf_plan.origin_x, scarf_plan.origin_y) == (scarf.break_x, 0.0)
    for setup in scarf_plan.setups:
        assert setup.work_zero is not None and "break line" in setup.work_zero
    # Two dowels beside the break, mirrored about the centreline so the
    # flip keeps them, where the face and the plank's back are both flat;
    # the third beyond the heel. Every one is checked.
    first, second, heel = scarf_plan.index_pin_positions
    assert first == (second[0], -second[1]) and first[1] > 0.0
    assert first[0] > max(scarf.break_x, scarf.slope_bottom_x)
    assert heel[1] == 0.0 and heel[0] > 400.0
    assert len(scarf_plan.top.reference_points) == 3
    # Through the plank and on into the riser.
    assert min(m.z for m in _cuts(scarf_plan.index_pins)) == pytest.approx(-30.0)


def test_a_scarf_blank_mills_only_its_face_allowance_and_carves_what_stands(  # type: ignore[no-untyped-def]
    geometry, scarf_plan
) -> None:
    headstock = geometry.headstock
    scarf = scarf_plan.scarf
    assert scarf is not None
    origin = scarf_plan.origin_x
    names = [path.name for path in scarf_plan.top.toolpaths]
    assert "Headstock face finishing" in names
    assert "Headstock face roughing" not in names
    # The waste beside it is faced as well: its wedge lies on all of it.
    assert "Headstock face groove" not in names
    # Its plank's size is in its own cut sheet.
    assert scarf_plan.least_stock is None
    # The neck's back from the slope's foot on, within the plank.
    for setup in (scarf_plan.back_rough, scarf_plan.back_finish):
        cuts = _cuts(setup)
        assert min(m.x for m in cuts) + origin >= scarf.slope_bottom_x - 1e-6
        assert min(m.z for m in cuts) >= -20.0
    # The headstock's back, Z zero raised to the piece's far end: no pass in
    # the air over the plank's back, none below a skin on the face.
    raised = scarf.depth - scarf.plank
    rough, finish = scarf_plan.headstock_setups
    radius = rough.tool.tool_radius if rough.tool is not None else 3.0
    for setup in (rough, finish):
        for move in _cuts(setup):
            x = move.x + origin
            if x > scarf.slope_bottom_x + radius:
                assert move.z <= -raised + 1e-6
            floor = min(0.0, headstock.face_z(x)) - 2.0
            assert move.z >= -(scarf.depth + floor) - 1e-6
    assert max(m.z for m in _cuts(rough)) <= 0.0
    # The outline starts at the skin on the face past the tip and runs on
    # down to the riser.
    outline = _cuts(scarf_plan.back_outline)
    assert max(m.z for m in outline) > -(scarf.depth + headstock.face_z(-150.0))
    assert min(m.z for m in outline) == pytest.approx(-(scarf.depth + 0.5))


def test_a_scarf_blank_needs_an_angled_headstock_off_the_body() -> None:
    flat = replace(Prototype001Parameters(), headstock_angle=0.0).build()
    plan = plan_neck_machining(flat, NeckMachiningParameters(blank="scarf"))
    assert plan.scarf is None and plan.headstock_setups == ()

    # A 13 degree headstock reaches deeper than the 44 mm body it runs
    # through: a block glued under it, not a scarf.
    through = replace(
        Prototype001Parameters(), neck_joint="neck_through", headstock_angle=13.0
    ).build()
    with pytest.raises(ToolpathError, match="laminated"):
        plan_neck_machining(through, NeckMachiningParameters(blank="scarf"))


def test_a_neck_through_glues_a_thin_block_under_a_deeper_headstock() -> None:
    flat = NeckMachiningParameters(grid_spacing_x=10.0, grid_spacing_y=5.0)
    base = replace(Prototype001Parameters(), neck_joint="neck_through")
    # The body's 44 mm hold the default headstock: no block.
    assert plan_neck_machining(base.build(), flat).headstock_block is None

    # A 13 degree one is deeper: its block is planned unasked, as thin as
    # it needs, not as thick as the body.
    deeper = replace(base, headstock_angle=13.0).build()
    plan = plan_neck_machining(deeper, flat)
    block = plan.headstock_block
    lowest = -min(point.z for point in deeper.headstock.bottom_boundary)
    assert block is not None and plan.headstock_setups
    assert plan.plank_thickness == 44.0
    assert plan.stock_thickness == 44.0 + block.thickness
    assert block.thickness == pytest.approx(max(10.0, lowest - 44.0), abs=0.1)
    assert plan == plan_neck_machining(deeper, replace(flat, blank="laminated"))
    # The way to do without is noted.
    assert any("needs no block" in note for note in plan.index_pins.notes)

    with pytest.raises(ToolpathError, match="as thick as the body"):
        plan_neck_machining(base.build(), replace(flat, blank_thickness=60.0))


def _strays(setup, groove, radius) -> list[Point2D]:  # type: ignore[no-untyped-def]
    """Return where a program's cutter, down to its full width, comes out
    over the groove's far edge."""
    edges = EdgeGrid(groove, radius)
    centres = {
        Point2D(move.x, move.y)
        for path in setup.toolpaths
        for move in path.moves
        if not move.rapid and move.z < -radius
    }
    return [
        at
        for at in centres
        if edges.within(at, radius) or not point_in_polygon(at, groove)
    ]


@pytest.mark.parametrize("ball_diameter", [6.0, 10.0])
def test_only_a_groove_of_the_waste_round_the_neck_is_cut(ball_diameter) -> None:  # type: ignore[no-untyped-def]
    # Regression: the back was carved as a rectangle as wide as the
    # headstock, the waste beside the neck milled away down to the skin and
    # then finished with the ball nose.
    from cncguitarwizard.presets.styles import STYLES

    style = STYLES["stratocaster"]
    wide = Prototype001Parameters(**style.prototype_values(style.instruments[0]))
    parameters = NeckMachiningParameters()
    parameters = replace(
        parameters, ball=replace(parameters.ball, tool_diameter=ball_diameter)
    )
    plan = plan_neck_machining(wide.build(wired=False), parameters)
    outline = plan.preview_outlines[-1]
    rough, finish = plan.back_rough, plan.back_finish
    assert finish is not None
    # Half a millimetre wider than the wider of the cutters.
    width = ball_diameter + 0.5
    whole = offset_polygon(outline, width, inward=False)
    assert _strays(rough, whole, 3.0 - 0.4) == []
    assert _strays(finish, whole, ball_diameter / 2.0 - 0.4) == []
    assert any(f"{width:g} mm wide" in note for note in rough.notes)

    # The groove comes first, round the whole outline in layers down to the
    # skin, clear of the outline cut's own path.
    groove = rough.toolpaths[0]
    assert groove.name == "Neck outline groove"
    # Climb milling, round the neck the way the outline's own cut goes.
    first = [Point2D(m.x, m.y) for m in groove.moves if m.z == groove.moves[3].z]
    assert signed_area(first) > 0.0
    skin = -(plan.stock_thickness - 2.0)
    assert groove.deepest_z() == pytest.approx(skin)
    levels = sorted({round(m.z, 3) for m in groove.moves if m.z < 0.0}, reverse=True)
    steps = [a - b for a, b in zip([0.0, *levels], levels, strict=False)]
    assert max(steps) <= 3.0 + 1e-6
    at_skin = [
        Point2D(m.x, m.y) for m in groove.moves if m.z == pytest.approx(skin, abs=1e-6)
    ]
    for corner in outline[::5]:
        assert min(math.hypot(p.x - corner.x, p.y - corner.y) for p in at_skin) < 4.5


@pytest.mark.parametrize("angle", [0.0, 13.0])
def test_only_the_headstocks_own_face_is_milled(angle) -> None:  # type: ignore[no-untyped-def]
    # Regression: the face was milled as a rectangle as wide as the
    # headstock at its widest and as long, the waste beside it too.
    neck = Prototype001Parameters(headstock_angle=angle).build(wired=False)
    plan = plan_neck_machining(neck, NeckMachiningParameters())
    outline = [Point2D(p.x, -p.y) for p in plan.preview_outlines[-1]]
    groove, rough, finish = (
        path for path in plan.top.toolpaths if path.name.startswith("Headstock face")
    )
    assert groove.name == "Headstock face groove"
    # The cutter's middle a grid cell past the edge, on a slope its radius
    # more, as its uphill side holds it up.
    past = 1.0 + (3.0 if angle else 0.0)
    edges = EdgeGrid(outline, past + 0.25)
    for path in (groove, rough, finish):
        for move in path.moves:
            at = Point2D(move.x, move.y)
            assert (
                move.rapid
                or move.z > -0.1  # a hop over the waste, not a cut
                or point_in_polygon(at, outline)
                or edges.within(at, past + 0.25)
            ), (path.name, at)
    assert groove.deepest_z() <= finish.deepest_z() + 0.1
    deep = max(-path.deepest_z() for path in (groove, rough, finish))
    assert any("only its own shape is milled" in note for note in plan.top.notes)
    if angle:
        assert any(f"at least {deep:.1f} mm" in note for note in plan.top.notes)


def _traced_on_the_face(path) -> float:  # type: ignore[no-untyped-def]
    """Return how far a toolpath feeds along the blank's face (Z 0), in mm."""
    return sum(
        math.hypot(b.x - a.x, b.y - a.y)
        for a, b in zip(path.moves, path.moves[1:], strict=False)
        if not b.rapid and abs(a.z) < 0.01 and abs(b.z) < 0.01
    )


def test_a_heel_and_headstock_on_the_planed_back_are_left_as_planed() -> None:
    # Regression: the ball nose traced the heel's and the headstock's flat
    # backs though they were the blank's planed back, as a Stratocaster's
    # both are (one plane, 18.6 mm below the glue face).
    from cncguitarwizard.presets.styles import STYLES

    style = STYLES["stratocaster"]
    strat = Prototype001Parameters(**style.prototype_values(style.instruments[0]))
    for back_cut in ("rough_and_finish", "ball"):
        plan = plan_neck_machining(
            strat.build(wired=False), NeckMachiningParameters(back_cut=back_cut)
        )
        assert plan.stock_thickness == pytest.approx(18.6)
        for setup in plan.setups:
            if setup.name.startswith("Neck_back") and "outline" not in setup.name:
                for path in setup.toolpaths:
                    assert _traced_on_the_face(path) < 10.0, (back_cut, path.name)
    # A headstock back above the heel's (the plane): milled down to it.
    higher = replace(strat, headstock_face_drop=0.0, headstock_thickness=15.0)
    plan = plan_neck_machining(higher.build(wired=False), NeckMachiningParameters())
    assert plan.back_finish is not None
    finish = plan.back_finish.toolpaths[0]
    headstock = [m for m in finish.moves if not m.rapid and m.z < -3.0]
    assert headstock and _traced_on_the_face(finish) < 10.0


def test_the_ball_leaves_the_planed_heels_edge_as_roughed() -> None:
    # Regression: beside a heel whose back is the blank's planed back, the
    # ball rested on the heel's edge, its tip below the face, and ran a ring
    # round the heel rounding off the wood the roughing left beside it.
    from cncguitarwizard.presets.styles import STYLES

    style = STYLES["stratocaster"]
    strat = Prototype001Parameters(**style.prototype_values(style.instruments[0]))
    parameters = NeckMachiningParameters()
    plan = plan_neck_machining(strat.build(wired=False), parameters)
    assert plan.back_finish is not None
    outline = plan.preview_outlines[plan.setups.index(plan.back_finish)]
    heel_end = max(point.x for point in outline)
    radius = parameters.ball.tool_radius

    def on_the_edge(move) -> bool:  # type: ignore[no-untyped-def]
        """Return whether the ball rests on the heel's edge from outside."""
        return (
            move.x > heel_end - 60.0
            and -radius < move.z < -0.01
            and not point_in_polygon(Point2D(move.x, move.y), outline)
        )

    moves = plan.back_finish.toolpaths[0].moves
    ridden = sum(
        math.hypot(b.x - a.x, b.y - a.y)
        for a, b in zip(moves, moves[1:], strict=False)
        if not b.rapid and on_the_edge(a) and on_the_edge(b)
    )
    assert ridden < 1.0
    # Every pass on a drop-cutter grid row, none interpolated across the
    # heel's wall (it dipped into the heel's side).
    rows = {(m.y - moves[0].y) / parameters.grid_spacing_y for m in moves}
    assert all(row == pytest.approx(round(row), abs=1e-6) for row in rows)
