"""Tests for a square heel's rounded corners (``heel_corner_radius``): the
cutter leaves its own radius in the neck pocket's, and the heel must still
go right down into it."""

import ast
from dataclasses import replace

import pytest

from cncguitarwizard.backends.freecad import FreeCADScriptExporter
from cncguitarwizard.cam import MachiningParameters, fretboard_outline_polygon
from cncguitarwizard.cam.body import plan_body_machining
from cncguitarwizard.cam.neck import neck_plan_polygon
from cncguitarwizard.cam.planar import distance_to_boundary, offset_polygon
from cncguitarwizard.geometry.exceptions import NeckGeometryError
from cncguitarwizard.geometry.primitives import point_in_polygon
from cncguitarwizard.presets import Prototype001Parameters
from cncguitarwizard.presets.prototype001 import FENDER_HEEL_CORNER_RADIUS

DEFAULT = Prototype001Parameters()


def wood_in_the_way(parameters: Prototype001Parameters, diameter: float) -> float:
    """Return how far the heel would run into the wood an end mill of
    ``diameter`` leaves in its pocket's end corners, in mm."""
    layout = parameters.body_layout()
    reached = offset_polygon(layout.neck_pocket.outline, diameter / 2.0, inward=True)
    return max(
        0.0
        if point_in_polygon(point, reached)
        else distance_to_boundary(point, reached) - diameter / 2.0
        for point in parameters.neck_outline().boundary
        if point.x > layout.heel_end - 20.0
    )


@pytest.mark.parametrize("diameter", [6.0, 6.35])
@pytest.mark.parametrize("joint", ["bolt_on", "set"])
def test_the_heel_goes_down_into_its_pocket_as_it_is_cut(
    diameter: float, joint: str
) -> None:
    # Regression: a heel with sharp corners stood on the wood a 6 mm end
    # mill leaves in the pocket's.
    cut = replace(DEFAULT, neck_joint=joint)

    assert wood_in_the_way(replace(cut, heel_corner_radius=0.0), diameter) > 1.0
    assert wood_in_the_way(cut, diameter) == pytest.approx(0.0, abs=0.01)


def test_the_board_stays_square_over_the_corners() -> None:
    geometry = replace(DEFAULT, fretboard_end="heel").build()
    end = geometry.neck_outline.heel_end_position

    def width_at_the_end(polygon: tuple) -> float:
        return max(abs(p.y) for p in polygon if p.x > end - 0.01)

    # The board's taper goes on to the end: a hair past the heel's 28 mm.
    board = fretboard_outline_polygon(geometry)
    assert width_at_the_end(board) == pytest.approx(28.0, abs=0.1)
    assert width_at_the_end(neck_plan_polygon(geometry)) == pytest.approx(24.5)


def test_only_a_square_heel_in_a_pocket_takes_the_setting() -> None:
    fender = replace(DEFAULT, neck_heel_end="round").neck_outline()
    assert fender.heel_corner_radius == FENDER_HEEL_CORNER_RADIUS
    # A neck run through the body has no heel end: nothing to round.
    through = replace(DEFAULT, neck_joint="neck_through").neck_outline()
    assert through.heel_corner_radius == 0.0
    for radius in (-1.0, 28.0, float("nan")):
        with pytest.raises(NeckGeometryError, match="heel_corner_radius"):
            replace(DEFAULT, heel_corner_radius=radius).neck_outline()


def test_a_bigger_end_mill_is_told_of() -> None:
    def notes(parameters: Prototype001Parameters, tool: MachiningParameters) -> str:
        plan = plan_body_machining(parameters.build().body, tool)
        return " ".join(plan.top.notes)

    wide = MachiningParameters(tool_diameter=12.0, small_hole_tool_diameter=3.0)
    told = "set heel_corner_radius to 6 or more"
    assert told in notes(DEFAULT, wide)
    assert told not in notes(replace(DEFAULT, heel_corner_radius=6.0), wide)
    assert told not in notes(DEFAULT, replace(wide, corner_cleanup="neck_pocket"))
    assert "heel_corner_radius" not in notes(DEFAULT, MachiningParameters())


def test_the_model_s_heel_has_them_too() -> None:
    def script(**changes: object) -> str:
        source = FreeCADScriptExporter().render_prototype001(
            replace(DEFAULT, **changes).build()  # type: ignore[arg-type]
        )
        ast.parse(source)
        return source

    glued_on = script()
    rounding = "neck_feature.Shape = round_heel_corners(neck_feature.Shape)"
    # The last thing done to the neck: a cut ahead of the headstock's could
    # make those come out empty.
    assert glued_on.index(rounding) > glued_on.index('"headstock face cut"')
    assert "'heel corners on the board'" not in glued_on
    # Cut from the neck's own wood, the board is rounded with it.
    assert "'heel corners on the board'" in script(
        fretboard_one_piece=True, truss_rod_install="back", headstock_angle=0.0
    )
    assert "heel_corners" not in script(heel_corner_radius=0.0)
    assert "heel_corners" not in script(neck_heel_end="round")
