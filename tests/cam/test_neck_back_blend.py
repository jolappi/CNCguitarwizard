"""Tests that the neck's back is cut as the model has it behind the nut."""

from dataclasses import replace

import pytest

from cncguitarwizard.cam.neck import _BackSurface, _Frame, neck_plan_polygon
from cncguitarwizard.geometry.neck import neck_loft_rows
from cncguitarwizard.geometry.primitives import Point2D, Point3D, point_in_polygon
from cncguitarwizard.presets import Prototype001Geometry, Prototype001Parameters
from cncguitarwizard.presets.styles import STYLES


def styled(style: str, volute: bool) -> Prototype001Geometry:
    """Return a style's guitar, its headstock with or without a volute."""
    parameters = replace(
        Prototype001Parameters.for_instrument("electric_guitar"),
        **STYLES[style].prototype_values("electric_guitar"),
    )
    return replace(parameters, headstock_pointed_volute=volute).build()


def model_back(row: tuple[Point3D, ...], y: float) -> float:
    """Return the lowest the model's section lies at ``y`` across it."""
    return min(
        a.z + (b.z - a.z) * (y - a.y) / (b.y - a.y)
        for a, b in zip(row, row[1:], strict=False)
        if a.y != b.y and min(a.y, b.y) <= y <= max(a.y, b.y)
    )


@pytest.mark.parametrize("volute", [False, True])
@pytest.mark.parametrize(
    # A flaring angled headstock, two whose sections turn back under
    # themselves at the edges, and a flat one with square shoulders.
    "style",
    ["les_paul", "fantomen", "music_man_axis", "telecaster"],
)
def test_the_programs_cut_the_back_the_model_has_behind_the_nut(
    style: str, volute: bool
) -> None:
    # The programs took the neck's round back or the headstock's flat one,
    # whichever lay deeper: 5 to 19 mm of wood stood in a spike at each
    # side of the nut, where the model turns smoothly from one to the other.
    geometry = styled(style, volute)
    back = _BackSurface(geometry, 0.0, 0.0, _Frame(0.0, 0.0, mirror_y=False))
    outline = neck_plan_polygon(geometry)
    rows = [
        row
        for row in neck_loft_rows(
            geometry.neck_surface,
            geometry.headstock,
            geometry.joint_fillet_radius,
            geometry.volute,
        )
        if -19.0 < row[0].x < 14.0
    ]
    assert len(rows) > 30
    checked = 0
    for row in rows:
        x = row[0].x
        for y in range(-21, 22):
            # The wall at the very edge is the outline program's.
            if all(
                point_in_polygon(Point2D(x, y + aside), outline)
                for aside in (-1.5, 1.5)
            ):
                # (A volute's share up the sides is read off the point here,
                # off the section's points there.)
                assert back.model_z(x, float(y)) == pytest.approx(
                    min(0.0, model_back(row, float(y))), abs=1.6 if volute else 0.01
                )
                checked += 1
    assert checked > 1000


def test_no_spike_stands_beside_the_nut() -> None:
    geometry = styled("les_paul", volute=True)
    back = _BackSurface(geometry, 0.0, 0.0, _Frame(0.0, 0.0, mirror_y=False))
    # Along the neck's side the back rises and falls gently, never a step.
    for y in (-19.0, 19.0):
        along = [back.model_z(index / 2.0, y) for index in range(-40, 41)]
        steps = [abs(b - a) for a, b in zip(along, along[1:], strict=False)]
        assert max(steps) < 1.0
