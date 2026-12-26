"""Tests for a truss rod's spoke wheel in a recess in the neck: in the
fretboard's end, or between the last two frets."""

import math
from dataclasses import replace

import pytest

from cncguitarwizard.backends.freecad import FreeCADScriptExporter
from cncguitarwizard.cam import (
    FretboardMachiningParameters,
    NeckMachiningParameters,
    fretboard_outline_polygon,
    plan_fretboard_machining,
    plan_neck_machining,
)
from cncguitarwizard.cam.toolpath import Toolpath
from cncguitarwizard.geometry.exceptions import (
    NeckGeometryError,
    TrussRodGeometryError,
)
from cncguitarwizard.presets import Prototype001Geometry, Prototype001Parameters
from cncguitarwizard.render.dxf import render_plan_dxf
from cncguitarwizard.render.preview3d import preview_parts
from cncguitarwizard.render.svg import (
    render_fretboard_svg,
    render_neck_svg,
    render_plan_view_svg,
)
from cncguitarwizard.setting_conditions import APPLIES_WHEN
from cncguitarwizard.webapp import parameter_schema


def build(**values: object) -> Prototype001Geometry:
    chosen = {"truss_rod_spoke_wheel": "fretboard_end", **values}
    return replace(Prototype001Parameters(), **chosen).build()  # type: ignore[arg-type]


def recess_of(geometry: Prototype001Geometry) -> tuple[float, float, float]:
    """The recess's front and back along the neck and its half-width."""
    boundary = geometry.truss_rod_channel.adjuster_boundary
    xs = [p.x for p in boundary]
    return min(xs), max(xs), max(p.y for p in boundary)


def reached(path: Toolpath, radius: float, x: float, y: float) -> bool:
    """Whether the cutter's flat end passes over a point at full depth."""
    deepest = path.deepest_z() + 1e-6
    for a, b in zip(path.moves, path.moves[1:], strict=False):
        if a.z > deepest or b.z > deepest:
            continue
        ex, ey = b.x - a.x, b.y - a.y
        length = ex * ex + ey * ey
        along = ((x - a.x) * ex + (y - a.y) * ey) / length if length else 0.0
        along = max(0.0, min(1.0, along))
        if math.hypot(x - a.x - ex * along, y - a.y - ey * along) <= radius + 1e-6:
            return True
    return False


def test_the_wheel_its_sleeve_and_the_route_follow_one_another() -> None:
    geometry = build()
    channel = geometry.truss_rod_channel
    front, back, half = recess_of(geometry)
    # A 15 x 6 mm wheel with 1 mm of room all round, at the neck's very end.
    assert back == pytest.approx(geometry.neck_outline.heel_end_position)
    assert back - front == pytest.approx(8.0)
    assert 2.0 * half == pytest.approx(17.0)
    assert channel.adjuster_depth == pytest.approx(7.5 + 7.5 + 0.5)
    # The sleeve joins the rod to the wheel, 1 mm into the recess: 12 mm.
    assert front + 1.0 - channel.end_position == pytest.approx(12.0)
    assert channel.bore is not None
    assert channel.bore.start == pytest.approx(channel.end_position)
    assert channel.bore.end == pytest.approx(front)
    # The body is left whole.
    assert channel.access_boundary == ()
    assert geometry.body.truss_rod_access is None


def test_the_rod_bought_is_measured_to_the_wheels_far_side() -> None:
    parameters = replace(
        Prototype001Parameters(), truss_rod_spoke_wheel="fretboard_end"
    )
    outline = parameters.neck_outline()
    fit = parameters.truss_rod_fit(outline)
    assert fit.outside == pytest.approx(18.0)
    # From truss_rod_start to 1 mm short of the neck's end.
    assert fit.longest == pytest.approx(outline.heel_end_position - 1.0 - 12.0)


@pytest.mark.parametrize(
    "values",
    [
        {},
        {"fret_slant_angle": 8.0},
        {"bass_scale_length": 673.1},
        {"truss_rod_nut_diameter": 18.0, "truss_rod_nut_length": 8.0},
        {"fret_count": 22},
    ],
)
def test_wood_is_left_behind_the_last_fret(values: dict[str, object]) -> None:
    geometry = build(**values)
    front, _, half = recess_of(geometry)
    last = geometry.neck_outline.last_fret_position
    lean = abs(geometry.fretboard_surface.skew.at(last)) * half
    assert front - (last + lean + geometry.fret_slot_width / 2.0) >= 3.0 - 1e-9


def test_a_neck_running_on_further_keeps_its_length() -> None:
    parameters = replace(
        Prototype001Parameters(), truss_rod_spoke_wheel="fretboard_end"
    )
    assert parameters.neck_end_length == pytest.approx(0.3 + 3.0 + 8.0)
    assert replace(parameters, heel_length=20.0).neck_end_length == 20.0
    # Every other adjuster leaves the neck's length as it is given.
    for wheel in ("auto", "yes", "no"):
        other = replace(Prototype001Parameters(), truss_rod_spoke_wheel=wheel)
        assert other.neck_end_length == other.heel_length


@pytest.mark.parametrize("heel_end", ["square", "round"])
def test_the_recess_is_cut_out_of_the_boards_end(heel_end: str) -> None:
    geometry = build(neck_heel_end=heel_end)
    front, back, half = recess_of(geometry)
    board = fretboard_outline_polygon(geometry)
    assert max(p.x for p in board) <= back + 1e-9
    corners = {(round(p.x, 6), round(p.y, 6)) for p in board}
    assert (round(front, 6), half) in corners
    assert (round(front, 6), -half) in corners
    # Nothing of the board is left over the recess.
    assert not any(p.x > front + 1e-6 and abs(p.y) < half - 1e-6 for p in board)
    # The end is still there either side of it.
    assert max(p.x for p in board if p.y > half) > front + 6.0
    assert max(p.x for p in board if p.y < -half) > front + 6.0


@pytest.mark.parametrize(
    "values",
    [{}, {"neck_heel_end": "round"}, {"neck_joint": "neck_through"}],
)
def test_the_wheel_fits_what_the_cutter_leaves(values: dict[str, object]) -> None:
    geometry = build(**values)
    front, back, half = recess_of(geometry)
    plan = plan_neck_machining(geometry, NeckMachiningParameters())
    path = next(p for p in plan.top.toolpaths if "spoke wheel recess" in p.name)
    assert plan.top.tool is not None
    radius = plan.top.tool.tool_radius
    ys = [move.y for move in path.moves if not move.rapid]
    middle = (min(ys) + max(ys)) / 2.0
    # The wheel stands 1 mm behind the recess's front, 7.5 mm either side.
    for along in (1.0, 4.0, 7.0):
        for across in (-7.5, -4.0, 0.0, 4.0, 7.5):
            x = front + along - plan.origin_x
            assert reached(path, radius, x, middle + across), (along, across)
    # The wood ahead of it and beside it stands.
    assert min(move.x for move in path.moves) >= front + radius - plan.origin_x - 1e-6
    assert max(ys) - min(ys) <= 2.0 * (half - radius) + 1e-6
    # Out through a heel's end, but not on into a neck-through's body.
    reach = max(move.x for move in path.moves) + radius + plan.origin_x
    if "neck_joint" in values:
        assert reach <= back + 1e-6
    else:
        assert reach > back + 1.0


def test_the_boards_program_goes_round_the_recess() -> None:
    geometry = build()
    front, back, _ = recess_of(geometry)
    plan = plan_fretboard_machining(geometry, FretboardMachiningParameters())
    path = plan.outline.toolpaths[-1]
    assert plan.outline.tool is not None
    radius = plan.outline.tool.tool_radius
    # On the centre line, the cutter goes in as far as the recess's front.
    x = front + 0.1 - plan.origin_x
    assert reached(path, radius, x, -plan.origin_y)
    assert not reached(path, radius, front - 0.1 - plan.origin_x, -plan.origin_y)
    # Beside the recess the board's end stands.
    assert not reached(path, radius, back - 1.0 - plan.origin_x, 20.0 - plan.origin_y)


def test_the_programs_notes_say_where_the_wheel_goes() -> None:
    notes = " ".join(plan_neck_machining(build(), NeckMachiningParameters()).top.notes)
    assert "15 x 6 mm spoke wheel turns in a recess in the neck's end" in notes
    assert "11 mm in from the spoke wheel's recess" in notes


def test_the_drawings_and_the_models_show_the_recess() -> None:
    geometry = build()
    front, back, half = recess_of(geometry)
    assert "Truss rod spoke wheel recess" in render_plan_view_svg(geometry)
    assert "TRUSS_ROD_ACCESS" in render_plan_dxf(geometry)
    source = FreeCADScriptExporter().render_prototype001(geometry)
    assert "'truss-rod spoke wheel recess'" in source
    assert "'spoke wheel recess in the board'" in source
    rows = FreeCADScriptExporter.neck_loft_rows(
        geometry.neck_surface, geometry.headstock, geometry.joint_fillet_radius
    )
    parts = {part.name: part for part in preview_parts(geometry, rows)}
    # No fretboard over the recess, and the neck's wood only under its floor.
    for name, top in (("Fretboard", None), ("Neck", -15.5)):
        flat = parts[name].positions
        points = zip(flat[0::3], flat[1::3], flat[2::3], strict=True)
        over = [
            z
            for x, y, z in points
            if front + 0.5 < x < back - 0.5 and abs(y) < half - 0.5
        ]
        if top is None:
            assert not over
        else:
            assert over and max(over) <= top + 0.1


@pytest.mark.parametrize("joint", ["neck_through", "one_piece"])
def test_a_block_running_on_under_the_neck_is_open_too(joint: str) -> None:
    geometry = build(neck_joint=joint)
    front, back, half = recess_of(geometry)
    # FreeCAD: the block, one piece of wood with the neck, gets its routes.
    source = FreeCADScriptExporter().render_prototype001(geometry)
    block = source[source.index("neck_block_shape = neck_block_feature.Shape") :]
    for label in ("truss-rod cut", "truss-rod sleeve slot"):
        assert f'"{label}"' in block or f"'{label}'" in block
    assert "'truss-rod spoke wheel recess'" in block
    # The recess, cut as two boxes, stops at the neck's end; the block goes
    # on past it.
    recess = block[block.index("truss_rod_nut_shapes = [") :]
    assert f"        {(back - front) / 2.0!r}, {2.0 * half!r}," in recess
    # The quick model's body leaves it open.
    rows = FreeCADScriptExporter.neck_loft_rows(
        geometry.neck_surface, geometry.headstock, geometry.joint_fillet_radius
    )
    flat = preview_parts(geometry, rows)[0].positions
    over = [
        z
        for x, y, z in zip(flat[0::3], flat[1::3], flat[2::3], strict=True)
        if front < x < back - 0.5 and abs(y) < half
    ]
    assert over and max(over) <= -15.5 + 1e-6


@pytest.mark.parametrize(
    ("values", "message"),
    [
        ({"truss_rod_adjustment": "headstock"}, "set truss_rod_adjustment to heel"),
        ({"truss_rod_access_length": 6.5}, "at least 7 mm long"),
        ({"truss_rod_nut_diameter": 24.0}, "break through"),
        ({"truss_rod_nut_diameter": 52.0}, "too wide"),
        ({"truss_rod_sleeve_length": 0.5}, "truss_rod_sleeve_length"),
        (
            {"truss_rod_install": "back", "headstock_angle": 0.0},
            "set truss_rod_spoke_wheel to auto or no",
        ),
    ],
)
def test_what_cannot_be_is_refused(values: dict[str, object], message: str) -> None:
    with pytest.raises((NeckGeometryError, TrussRodGeometryError), match=message):
        build(**values)


def test_the_web_form_offers_the_recess_and_its_measures() -> None:
    fields = {
        field["name"]: field
        for group in parameter_schema()["prototype"]
        for field in group["fields"]
    }
    options = fields["truss_rod_spoke_wheel"]["options"]
    assert {"fretboard_end", "between_frets"} <= set(options)
    for name, value in (
        ("truss_rod_sleeve_length", 12.0),
        ("truss_rod_nut_length", 6.0),
        ("truss_rod_nut_diameter", 15.0),
        ("truss_rod_sleeve_diameter", 9.0),
    ):
        assert fields[name]["default"] == value
        assert not fields[name]["advanced"]
    # The board always ends at the heel then: its own end setting is hidden.
    for condition in APPLIES_WHEN["fretboard_end"]:
        assert "fretboard_end" not in condition["truss_rod_spoke_wheel"]
        assert "between_frets" in condition["truss_rod_spoke_wheel"]


# ---- between the last two frets -----------------------------------------------


def between(**values: object) -> Prototype001Geometry:
    return build(truss_rod_spoke_wheel="between_frets", **values)


def slots_round(geometry: Prototype001Geometry, half: float) -> tuple[float, float]:
    """The room between the last two slots over a recess's width: where the
    one ahead ends and the last begins."""
    surface, reach = geometry.fretboard_surface, geometry.fret_slot_width / 2.0
    before, last = surface.station_positions[surface.fret_count - 1 :][:2]
    return (
        before + abs(surface.skew.at(before)) * half + reach,
        last - abs(surface.skew.at(last)) * half - reach,
    )


@pytest.mark.parametrize(
    "values",
    [
        {},
        {"fret_count": 21},
        {"scale_length": 647.7, "fret_count": 22, "fret_slant_angle": 2.0},
        {"scale_length": 863.6},
        {"neck_joint": "neck_through"},
    ],
)
def test_the_recess_stands_between_the_last_two_slots(
    values: dict[str, object],
) -> None:
    geometry = between(**values)
    channel = geometry.truss_rod_channel
    front, back, half = recess_of(geometry)
    assert back - front == pytest.approx(7.0)
    assert 2.0 * half == pytest.approx(18.0)
    # As much wood by either slot, and no less than 0.7 mm.
    ahead, behind = slots_round(geometry, half)
    assert front - ahead == pytest.approx(behind - back)
    assert front - ahead >= 0.7 - 1e-9
    # The sleeve reaches 0.5 mm into it, to the wheel.
    assert front + 0.5 - channel.end_position == pytest.approx(12.0)
    # The neck is as it is without a wheel in it, the body left whole.
    plain = build(truss_rod_spoke_wheel="yes", **values)
    assert geometry.neck_outline == plain.neck_outline
    assert channel.access_boundary == ()
    assert geometry.body.truss_rod_access is None


def test_the_board_keeps_its_end_and_gets_a_hole() -> None:
    geometry, plain = between(), build(truss_rod_spoke_wheel="no")
    assert fretboard_outline_polygon(geometry) == fretboard_outline_polygon(plain)
    front, back, half = recess_of(geometry)
    plan = plan_fretboard_machining(geometry, FretboardMachiningParameters())
    hole, outline = plan.outline.toolpaths
    assert "spoke wheel recess" in hole.name and "outline" in outline.name
    assert plan.outline.tool is not None
    radius = plan.outline.tool.tool_radius
    cut = [move for move in hole.moves if not move.rapid]
    # Through the board, and no further than the recess's sides.
    assert hole.deepest_z() == pytest.approx(outline.deepest_z())
    assert min(m.x for m in cut) - radius + plan.origin_x >= front - 1e-6
    assert max(m.x for m in cut) + radius + plan.origin_x <= back + 1e-6
    assert max(m.y for m in cut) + radius + plan.origin_y <= half + 1e-6
    assert reached(hole, radius, front + 3.5 - plan.origin_x, -plan.origin_y)
    assert "press those two frets in" in " ".join(plan.outline.notes)


def test_the_wheel_clears_the_round_corners_of_a_recess_between_frets() -> None:
    geometry = between()
    front, back, _ = recess_of(geometry)
    plan = plan_neck_machining(geometry, NeckMachiningParameters())
    path = next(p for p in plan.top.toolpaths if "spoke wheel recess" in p.name)
    assert plan.top.tool is not None and plan.top.tool.tool_diameter == 6.0
    radius = plan.top.tool.tool_radius
    ys = [move.y for move in path.moves if not move.rapid]
    middle = (min(ys) + max(ys)) / 2.0
    for along in (0.5, 3.5, 6.5):
        for across in (-7.5, 0.0, 7.5):
            x = front + along - plan.origin_x
            assert reached(path, radius, x, middle + across), (along, across)
    # Closed at both ends: the neck's end stands behind it.
    assert max(move.x for move in path.moves) + radius + plan.origin_x <= back + 1e-6
    assert "between its last two frets, 18 mm wide" in " ".join(plan.top.notes)


def test_a_marker_in_the_wheels_space_is_left_out() -> None:
    frets = {marker.fret_number for marker in between().inlay_layout.markers}
    plain = {marker.fret_number for marker in build().inlay_layout.markers}
    assert plain - frets == {24}
    # Only the space the recess takes: 22 frets have no marker there.
    assert between(fret_count=22).inlay_layout.markers == (
        build(fret_count=22, truss_rod_spoke_wheel="no").inlay_layout.markers
    )


@pytest.mark.parametrize("joint", ["bolt_on", "neck_through"])
def test_the_models_show_the_hole_between_the_frets(joint: str) -> None:
    geometry = between(neck_joint=joint)
    front, back, half = recess_of(geometry)
    for render in (render_plan_view_svg, render_neck_svg, render_fretboard_svg):
        assert "Truss rod spoke wheel recess" in render(geometry)
    source = FreeCADScriptExporter().render_prototype001(geometry)
    assert "'truss-rod spoke wheel recess'" in source
    assert "'spoke wheel recess in the board'" in source
    rows = FreeCADScriptExporter.neck_loft_rows(
        geometry.neck_surface, geometry.headstock, geometry.joint_fillet_radius
    )
    parts = {part.name: part for part in preview_parts(geometry, rows)}
    for name in ("Fretboard", "Neck", "Body"):
        flat = parts[name].positions
        points = list(zip(flat[0::3], flat[1::3], flat[2::3], strict=True))
        over = [
            z
            for x, y, z in points
            if front + 0.5 < x < back - 0.5 and abs(y) < half - 0.5
        ]
        # Open down to the recess's floor.
        assert max(over, default=-99.0) <= -15.5 + 0.1, name
        if name != "Body":
            # Its wood goes on behind the recess, across the middle.
            assert any(x > back + 2.0 and abs(y) < 2.0 for x, y, _ in points), name


@pytest.mark.parametrize(
    ("values", "message"),
    [
        ({"truss_rod_nut_length": 7.0}, "at most 6 mm long"),
        ({"fret_slant_angle": 8.0}, "does not fit between frets 23 and 24"),
        ({"truss_rod_access_length": 6.0}, "at least 7 mm long"),
        ({"truss_rod_adjustment": "headstock"}, "set truss_rod_adjustment to heel"),
    ],
)
def test_a_wheel_too_big_for_the_last_space_is_refused(
    values: dict[str, object], message: str
) -> None:
    with pytest.raises((NeckGeometryError, TrussRodGeometryError), match=message):
        between(**values)
