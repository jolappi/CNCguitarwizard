"""Tests for the routing templates drawn for a laser cutter."""

import math
from dataclasses import replace
from typing import get_args

import pytest

from cncguitarwizard.drawings import read_dxf_drawing
from cncguitarwizard.geometry.body import outlines_overlap
from cncguitarwizard.geometry.primitives import Point2D
from cncguitarwizard.presets import Prototype001Parameters
from cncguitarwizard.presets.prototype001 import Instrument
from cncguitarwizard.render.dxf import render_template_dxfs
from cncguitarwizard.render.dxf.templates import CUT_LAYER, MARK_LAYER, MIN_WEB
from cncguitarwizard.webapp import load_design, style_design

Shape = tuple[Point2D, ...]


def _layer(dxf: str, layer: str) -> list[Shape]:
    """Return the closed shapes on ``layer``, as another program reads them."""
    return [points for points, closed in _pieces(dxf, layer) if closed]


def _pieces(dxf: str, layer: str) -> list[tuple[Shape, bool]]:
    """Return every line on ``layer`` and whether it is closed."""
    shapes, _ = read_dxf_drawing(dxf)
    return [
        (tuple(points), closed)
        for shape in shapes
        if layer in (shape.element_id, shape.label, *shape.groups)
        for points, closed in zip(shape.subpaths, shape.closed, strict=True)
    ]


def _size(shape: Shape) -> tuple[float, float]:
    xs = [point.x for point in shape]
    ys = [point.y for point in shape]
    return max(xs) - min(xs), max(ys) - min(ys)


def _style(instrument: str, key: str) -> Prototype001Parameters:
    return load_design(style_design(instrument, key)).parameters


@pytest.mark.parametrize("instrument", get_args(Instrument))
def test_every_instrument_has_its_templates(instrument: Instrument) -> None:
    geometry = Prototype001Parameters.for_instrument(instrument).build()
    templates = render_template_dxfs(geometry)

    assert {"Template_Body_top_outline", "Template_Neck", "Template_Fretboard"} <= set(
        templates
    )
    body = _size(tuple(geometry.body.outline.points))
    for name, dxf in templates.items():
        *_, outline = _layer(dxf, CUT_LAYER)
        if name.startswith("Template_Body"):
            # 1:1, the outline cut last, so the sheet holds it till then.
            assert _size(outline) == pytest.approx(body, abs=1e-3)
        # From the origin on, where a laser's bed starts.
        points = [point for shape in _layer(dxf, CUT_LAYER) for point in shape]
        assert min(point.x for point in points) == pytest.approx(0.0, abs=1e-3)
        assert min(point.y for point in points) == pytest.approx(0.0, abs=1e-3)


def test_routes_that_meet_are_on_templates_of_their_own() -> None:
    geometry = _style("electric_guitar", "jackson_rr").build()
    templates = render_template_dxfs(geometry)

    for face, count in (
        ("top", len(geometry.body.top_cavities)),
        ("back", sum(len(rear.routes) for rear in geometry.body.rear_cavities)),
    ):
        plates = [
            _layer(dxf, CUT_LAYER)[:-1]
            for name, dxf in templates.items()
            if name.startswith(f"Template_Body_{face}_routes_")
        ]
        # A Floyd Rose's recesses and block route lie one in another.
        assert len(plates) == 3
        assert sum(map(len, plates)) == count
        for windows in plates:
            for index, window in enumerate(windows):
                assert not any(
                    outlines_overlap(window, other) for other in windows[index + 1 :]
                )
    assert MIN_WEB > 0.0


def test_the_back_is_seen_from_the_back() -> None:
    geometry = Prototype001Parameters().build()
    templates = render_template_dxfs(geometry)
    top = _layer(templates["Template_Body_top_outline"], CUT_LAYER)[-1]
    back = _layer(templates["Template_Body_back_outline"], CUT_LAYER)[-1]
    height = _size(top)[1]

    for front, turned in zip(top, back, strict=True):
        assert turned.x == pytest.approx(front.x, abs=1e-3)
        assert turned.y == pytest.approx(height - front.y, abs=1e-3)


def test_drill_centres_are_cut_and_their_size_marked() -> None:
    geometry = Prototype001Parameters().build()
    dxf = render_template_dxfs(geometry)["Template_Neck"]
    if geometry.headstock.angle.angle_degrees:
        dxf = render_template_dxfs(geometry)["Template_Headstock"]
    tuners = geometry.tuner_layout.holes

    centres = [s for s in _layer(dxf, CUT_LAYER) if _size(s)[0] < 3.0]
    assert len(centres) == len(tuners)
    sizes = [_size(shape)[0] for shape in _layer(dxf, MARK_LAYER)]
    for tuner in tuners:
        assert any(size == pytest.approx(tuner.diameter, abs=0.05) for size in sizes)


def test_an_angled_headstock_is_drawn_flat_on_its_face() -> None:
    angled = replace(Prototype001Parameters(), headstock_angle=13.0).build()
    templates = render_template_dxfs(angled)
    plan = angled.headstock.plan.boundary
    length = angled.headstock.face_pivot_x - min(point.x for point in plan)

    headstock = _layer(templates["Template_Headstock"], CUT_LAYER)[-1]
    # As long as its face, not as its plan seen from above.
    assert _size(headstock)[0] == pytest.approx(
        length / math.cos(math.radians(13.0)), abs=1e-3
    )
    neck = _layer(templates["Template_Neck"], CUT_LAYER)[-1]
    heel = max(point.x for point in angled.neck_outline.boundary)
    assert _size(neck)[0] == pytest.approx(
        heel - angled.headstock.face_pivot_x, abs=1e-3
    )

    # A flat one is one piece with the neck.
    flat = replace(Prototype001Parameters(), headstock_angle=0.0).build()
    assert "Template_Headstock" not in render_template_dxfs(flat)


def test_the_fretboard_has_its_slots_marked() -> None:
    geometry = _style("electric_guitar", "stratocaster").build()
    dxf = render_template_dxfs(geometry)["Template_Fretboard"]
    lines = [line for line, closed in _pieces(dxf, MARK_LAYER) if not closed]

    # Every slot, and the centreline.
    assert len(lines) == len(geometry.fret_layout.slots) + 1
