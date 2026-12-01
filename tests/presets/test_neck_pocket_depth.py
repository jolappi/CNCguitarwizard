"""Tests for the neck pocket's own depth: a neck standing proud of the top."""

from dataclasses import replace

import pytest

from cncguitarwizard.backends.freecad import FreeCADScriptExporter
from cncguitarwizard.cam import MachiningParameters, plan_body_machining
from cncguitarwizard.geometry.exceptions import BodyGeometryError
from cncguitarwizard.presets import Prototype001Parameters

FLUSH = Prototype001Parameters()
# A Fender's 5/8 in pocket under the default 20 mm heel: 4.1 mm proud.
PROUD = replace(FLUSH, body_neck_pocket_depth=15.9)


def test_the_pocket_is_as_deep_as_the_heel_unless_set() -> None:
    assert FLUSH.neck_pocket_depth == FLUSH.heel_thickness == 20.0
    assert FLUSH.neck_lift == 0.0
    flush = FLUSH.build().body.neck_pocket
    assert flush is not None and flush.depth == 20.0

    assert PROUD.neck_pocket_depth == 15.9
    assert PROUD.neck_lift == pytest.approx(4.1)
    proud = PROUD.build().body.neck_pocket
    assert proud is not None and proud.depth == 15.9


def test_the_body_program_cuts_the_pocket_that_deep() -> None:
    plan = plan_body_machining(PROUD.build().body, MachiningParameters())
    pocket = next(path for path in plan.top.toolpaths if path.name == "Neck pocket")
    assert pocket.deepest_z() == pytest.approx(-15.9)


def test_the_neck_stands_proud_and_the_bridge_stays() -> None:
    # Its glue face 4.1 mm above the top, its heel on the pocket floor.
    assert PROUD.neck_to_body(0.0, 0.0) == pytest.approx((0.0, 4.1))
    heel_end, heel_bottom = PROUD.neck_pivot()
    assert PROUD.neck_to_body(heel_end, heel_bottom)[1] == pytest.approx(-15.9)
    assert PROUD.build().neck_tilt[3] == pytest.approx(4.1)
    # Raised straight up, the strings keep their scale: the 12th fret
    # stays halfway.
    assert PROUD.bridge_scale_line() == FLUSH.bridge_scale_line()


def test_the_truss_rod_access_rises_with_the_neck() -> None:
    flush = FLUSH.build().body.truss_rod_access
    proud = PROUD.build().body.truss_rod_access
    assert flush is not None and proud is not None
    assert proud.depth == pytest.approx(flush.depth - 4.1)
    # An adjuster above the top needs no route into the body.
    high = replace(FLUSH, body_neck_pocket_depth=4.0)
    assert high.build().body.truss_rod_access is None


def test_the_freecad_model_raises_the_neck() -> None:
    script = FreeCADScriptExporter().render_prototype001(PROUD.build())
    assert "neck_tilt = App.Placement(" in script
    assert "App.Vector(0.0, 0.0, 4.1" in script


def test_a_pocket_deeper_than_the_heel_is_refused() -> None:
    with pytest.raises(BodyGeometryError, match="cannot be deeper"):
        replace(FLUSH, body_neck_pocket_depth=21.0).build()
    with pytest.raises(BodyGeometryError, match="body_neck_pocket_depth"):
        replace(FLUSH, body_neck_pocket_depth=0.0).build()


def test_a_neck_through_ignores_it() -> None:
    through = replace(FLUSH, neck_joint="neck_through", body_neck_pocket_depth=10.0)
    assert through.neck_pocket_depth == through.heel_thickness
    assert through.neck_lift == 0.0
