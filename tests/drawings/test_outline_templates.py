"""Tests for the outline templates: written out, read back, fitted."""

import dataclasses
import math
from collections.abc import Callable

import pytest

from cncguitarwizard.drawings import (
    DrawingError,
    TemplateFrame,
    fit_closed_spline,
    fit_headstock,
    read_template_outline,
    read_template_pattern,
    read_template_shapes,
    template_dxf,
    template_svg,
)
from cncguitarwizard.drawings.outlines import headstock_spans
from cncguitarwizard.geometry.primitives import (
    Point2D,
    SmoothCurve,
    bezier_point,
    closed_catmull_rom,
    closed_catmull_rom_spans,
    drawn_points,
    smooth_curve_spans,
)
from cncguitarwizard.presets import Prototype001Parameters
from cncguitarwizard.presets.body_shapes import YOUR_DESIGN_TEMPLATES
from cncguitarwizard.presets.prototype001 import NECK_TEMPLATES
from cncguitarwizard.webapp import _coerce, _jsonable

BODY = TemplateFrame((Point2D(0, 0), Point2D(100, 0), Point2D(0, 100)))
HEADSTOCK = TemplateFrame((Point2D(0, 0), Point2D(-100, 0), Point2D(0, 50)))


def _body_svg(points: list[Point2D], corners: tuple[bool, ...] = ()) -> str:
    return template_svg("body", BODY, closed_catmull_rom_spans(points, corners), [])


def _wrapped(svg: str, transform: str) -> str:
    """The whole drawing moved and scaled, as another program saves it."""
    return svg.replace(
        '  <g id="cgwReference"', f'  <g transform="{transform}"><g id="cgwReference"'
    ).replace("</svg>", "</g></svg>")


def test_the_curves_are_exact_bezier_spans() -> None:
    points = [Point2D(0, 0), Point2D(40, 5), Point2D(60, 40), Point2D(10, 50)]
    sampled = closed_catmull_rom(points, 4)
    spans = closed_catmull_rom_spans(points)
    for index, span in enumerate(spans):
        for step in range(4):
            expected = sampled[index * 4 + step]
            got = bezier_point(span, step / 4)
            assert (got.x, got.y) == pytest.approx((expected.x, expected.y))
    corners = (False, True, True, False)
    sampled = closed_catmull_rom(points, 4, corners)
    for index, span in enumerate(closed_catmull_rom_spans(points, corners)):
        for step in range(4):
            expected = sampled[index * 4 + step]
            got = bezier_point(span, step / 4)
            assert (got.x, got.y) == pytest.approx((expected.x, expected.y))
    curve = SmoothCurve(((0, 21), (40, 30), (150, 24)))
    for span in smooth_curve_spans(curve):
        for t in (0.25, 0.5, 0.75):
            point = bezier_point(span, t)
            assert point.y == pytest.approx(curve.value_at(point.x))


@pytest.mark.parametrize("key", list(YOUR_DESIGN_TEMPLATES))
def test_a_body_template_read_back_unchanged_is_the_same_body(key: str) -> None:
    drawn, corners = drawn_points(YOUR_DESIGN_TEMPLATES[key][1].control_points)
    points = list(drawn)
    # Moved and scaled to 72 pixels to the inch, as Illustrator saves it.
    for svg in (
        _body_svg(points, corners),
        _wrapped(_body_svg(points, corners), "translate(30 40) scale(0.75)"),
    ):
        read = read_template_outline(svg, BODY)
        fit = fit_closed_spline(read.points, read.nodes, corners=read.corners)
        assert [(round(p.x, 6), round(p.y, 6)) for p in fit.points] == [
            (round(p.x, 6), round(p.y, 6)) for p in points
        ]
        assert fit.corners == corners
    assert read.scale == pytest.approx(0.75)


def test_a_body_drawn_with_few_nodes_or_as_a_polyline_is_fitted_close() -> None:
    points = [
        Point2D(x, y)
        for x, y in YOUR_DESIGN_TEMPLATES["stratocaster"][1].control_points
    ]
    # A smooth path with a third of the nodes: its nodes are the handles.
    few = fit_closed_spline(*_read(_body_svg(points[::3])))
    assert len(few.points) == len(points[::3]) and few.deviation <= 0.25
    # A polyline's nodes are no handles: as many as keep it within 0.25 mm.
    polyline = closed_catmull_rom(points, 8)
    spans = [(a, a, b, b) for a, b in zip(polyline, (*polyline[1:], polyline[0]))]
    read = read_template_outline(template_svg("body", BODY, spans, []), BODY)
    fit = fit_closed_spline(read.points, read.nodes)
    assert fit.deviation <= 0.3 and len(fit.points) < len(polyline) / 3


def _read(svg: str) -> tuple:  # type: ignore[type-arg]
    read = read_template_outline(svg, BODY)
    return read.points, read.nodes


def test_an_outline_drawn_anew_is_the_largest_closed_shape() -> None:
    points = [
        Point2D(x, y) for x, y in ((0, -50), (300, -150), (450, 0), (300, 150), (0, 50))
    ]
    svg = _body_svg(points).replace('id="cgwOutline" ', "")
    svg = svg.replace(
        "  </g>\n</svg>",
        '    <circle cx="200" cy="0" r="40"/><path d="M0 0 H5"/>\n  </g>\n</svg>',
    )
    read = read_template_outline(svg, BODY)
    # The circle and the line beside it are no outline (they are read
    # into the pattern).
    assert read.ignored == 2
    assert max(p.x for p in read.points) == pytest.approx(450, abs=0.1)
    beside = read_template_pattern(svg, BODY)
    assert beside is not None and beside.beside == 2 and len(beside.lines) == 2


def test_a_template_without_its_marks_or_an_outline_is_refused() -> None:
    svg = _body_svg([Point2D(0, 0), Point2D(10, 0), Point2D(10, 10), Point2D(0, 10)])
    with pytest.raises(DrawingError, match="registration mark cgwMarkB is missing"):
        read_template_outline(svg.replace('id="cgwMarkB"', 'id="other"'), BODY)
    start = svg.index('<path id="cgwOutline"')
    end = svg.index("/>", start) + 2
    # An open line is no outline (ends more than 3 mm apart).
    open_line = (
        svg[:start] + '<path id="cgwOutline" d="M0 0 L50 0 L50 50"/>' + svg[end:]
    )
    with pytest.raises(DrawingError, match="no closed outline"):
        read_template_outline(open_line, BODY)


def _headstocks() -> dict[str, Prototype001Parameters]:
    base = Prototype001Parameters()
    found = {}
    for key, (_, values) in NECK_TEMPLATES.items():
        parameters = dataclasses.replace(base, **_coerce(_jsonable(values)))
        if parameters.headstock_bass_edge:
            found[key] = parameters
    return found


@pytest.mark.parametrize("key", list(_headstocks()))
def test_a_headstock_read_back_unchanged_is_the_same_headstock(key: str) -> None:
    parameters = _headstocks()[key]
    plan = parameters.headstock_plan()
    svg = template_svg(key, HEADSTOCK, headstock_spans(plan), [])
    for drawing in (svg, _wrapped(svg, "translate(-20 15) scale(1.3333)")):
        read = read_template_outline(drawing, HEADSTOCK)
        fit = fit_headstock(
            read.points,
            parameters.nut_width / 2,
            plan.bass_sign,
            read.nodes,
            corners=read.corners,
        )
        for got, expected in (
            (fit.bass_edge, plan.bass_edge),
            (fit.treble_edge, plan.treble_edge),
            (fit.tip_points, plan.tip_points),
        ):
            assert _flat(got) == pytest.approx(_flat(expected), abs=0.011)


def _flat(points: tuple) -> list[float]:  # type: ignore[type-arg]
    return [value for point in points or () for value in point]


def _headstock(bass: tuple, treble: tuple, tip: tuple = ()) -> Prototype001Parameters:  # type: ignore[type-arg]
    return dataclasses.replace(
        Prototype001Parameters(),
        headstock_outline="drawn",
        headstock_bass_edge=bass,
        headstock_treble_edge=treble,
        headstock_tip_points=tip,
    )


def test_a_headstock_edited_elsewhere_comes_back_as_drawn() -> None:
    parameters = _headstock(
        ((40.0, 30.0), (150.0, 24.0)), ((40.0, 30.0), (150.0, 24.0))
    )
    plan = parameters.headstock_plan()
    svg = template_svg("h", HEADSTOCK, headstock_spans(plan), [])
    longer = svg.replace(
        '<path id="cgwOutline"', '<path id="cgwOutline" transform="scale(1.1 1)"'
    )
    read = read_template_outline(longer, HEADSTOCK)
    fit = fit_headstock(
        read.points, parameters.nut_width / 2, plan.bass_sign, read.nodes
    )
    assert fit.bass_edge[-1] == pytest.approx((165.0, 24.0), abs=0.02)
    assert fit.deviation <= 0.25
    rebuilt = dataclasses.replace(
        parameters,
        headstock_bass_edge=fit.bass_edge,
        headstock_treble_edge=fit.treble_edge,
    ).headstock_plan()
    assert rebuilt.length == pytest.approx(165.0, abs=0.02)


def test_a_pointed_headstock_and_a_hooked_tip() -> None:
    # Edges meeting at the tip: a pointed headstock, no tip points.
    pointed = _headstock(
        ((40.0, 30.0), (120.0, 25.0), (180.0, 0.0)),
        ((40.0, 30.0), (120.0, 25.0), (180.0, 0.0)),
    )
    plan = pointed.headstock_plan()
    assert plan.pointed
    read = read_template_outline(
        template_svg("p", HEADSTOCK, headstock_spans(plan), []), HEADSTOCK
    )
    fit = fit_headstock(read.points, pointed.nut_width / 2, plan.bass_sign, read.nodes)
    assert fit.tip_points == () and fit.bass_edge[-1][0] == fit.treble_edge[-1][0]
    assert abs(fit.bass_edge[-1][1] + fit.treble_edge[-1][1]) < 1.0
    # An ear hooking back toward the nut past the tip: neither an edge
    # (it turns back) nor the tip (it turns back across) can draw it.
    hook = [
        Point2D(x, y)
        for x, y in (
            (0, -21),
            (-150, -25),
            (-185, -25),
            (-185, 30),
            (-160, 45),
            (-175, 40),
            (-150, 25),
            (0, 21),
        )
    ]
    with pytest.raises(DrawingError, match="hook"):
        fit_headstock(hook, 21.0, -1.0)
    with pytest.raises(DrawingError, match="does not reach past the nut"):
        fit_headstock([Point2D(0, -21), Point2D(-10, 0), Point2D(0, 21)], 21.0, -1.0)
    assert math.isfinite(fit.deviation)


def test_a_pattern_layer_is_written_and_read_back() -> None:
    points = [Point2D(x, y) for x, y in ((0, -50), (300, -150), (450, 0), (300, 150))]
    pattern = (
        (Point2D(50, 0), Point2D(150, 20), Point2D(250, 0)),
        (Point2D(100, -60), Point2D(140, -60), Point2D(140, -20), Point2D(100, -60)),
    )
    svg = template_svg("body", BODY, closed_catmull_rom_spans(points), [], (), pattern)
    assert 'inkscape:label="Pattern"' in svg
    # Moved and scaled as another program saves it: read back in place.
    for drawing in (svg, _wrapped(svg, "translate(10 -5) scale(0.75)")):
        read_back = read_template_pattern(drawing, BODY, tolerance=None)
        assert read_back is not None and len(read_back.lines) == 2
        for line, original in zip(read_back.lines, pattern, strict=True):
            assert [(round(p.x, 3), round(p.y, 3)) for p in line] == [
                (p.x, p.y) for p in original
            ]
    # The pattern's shapes are never taken for the outline, however big.
    big = svg.replace(
        '<g id="cgwPatternLayer" inkscape:groupmode="layer" inkscape:label="Pattern">',
        '<g id="cgwPatternLayer" inkscape:groupmode="layer" inkscape:label="Pattern">'
        '<rect x="-100" y="-300" width="700" height="600"/>',
    ).replace('id="cgwOutline" ', "")
    read = read_template_outline(big, BODY)
    assert max(p.x for p in read.points) == pytest.approx(450, abs=0.5)
    # Straight lines are thinned to their ends; no layer, no pattern.
    straight = (tuple(Point2D(x, 0.0) for x in range(0, 101, 10)),)
    thin = template_svg("b", BODY, closed_catmull_rom_spans(points), [], (), straight)
    thinned_back = read_template_pattern(thin, BODY)
    assert thinned_back is not None
    (line,) = thinned_back.lines
    assert len(line) == 2
    assert read_template_pattern(_body_svg(points), BODY) is None


def test_a_small_drawing_is_as_wide_as_its_notes() -> None:
    import re

    square = [Point2D(0, 0), Point2D(10, 0), Point2D(10, 10), Point2D(0, 10)]
    spans = tuple((a, a, b, b) for a, b in zip(square, square[1:] + square[:1]))
    frame = TemplateFrame((Point2D(0, 0), Point2D(10, 0), Point2D(0, 10)))
    note = "A note far longer than the small drawing above it is wide, every word."
    svg = template_svg("small", frame, spans, [], (note,))
    match = re.search(r'width="([\d.]+)mm"', svg)
    assert match is not None
    # 15 mm each side, then 3.5 mm letters about 0.55 of their size wide.
    assert float(match.group(1)) >= 30.0 + 0.55 * 3.5 * len(note) - 0.01
    # The drawing itself is read back unchanged.
    assert len(read_template_outline(svg, frame).points) >= 4


@pytest.mark.parametrize("key", list(YOUR_DESIGN_TEMPLATES)[:4])
@pytest.mark.parametrize("mirrored", [False, True])
def test_a_body_dxf_template_read_back_unchanged_is_the_same_body(
    key: str, mirrored: bool
) -> None:
    points = [Point2D(x, y) for x, y in YOUR_DESIGN_TEMPLATES[key][1].control_points]
    frame = TemplateFrame(BODY.marks, mirrored)
    dxf = template_dxf("body", frame, closed_catmull_rom_spans(points), [], ("note",))
    assert "cgwOutline" in dxf and "cgwHandles" in dxf and "AC1009" in dxf
    read = read_template_outline(dxf, frame)
    # The handles' points are the outline's nodes: the same handles.
    fit = fit_closed_spline(read.points, read.nodes)
    assert [(round(p.x, 3), round(p.y, 3)) for p in fit.points] == [
        (round(p.x, 3), round(p.y, 3)) for p in points
    ]
    assert read.scale == pytest.approx(1.0)


def test_a_headstock_dxf_template_read_back_unchanged() -> None:
    parameters = next(iter(_headstocks().values()))
    plan = parameters.headstock_plan()
    dxf = template_dxf("h", HEADSTOCK, headstock_spans(plan), [])
    read = read_template_outline(dxf, HEADSTOCK)
    fit = fit_headstock(
        read.points, parameters.nut_width / 2, plan.bass_sign, read.nodes
    )
    assert _flat(fit.bass_edge) == pytest.approx(_flat(plan.bass_edge), abs=0.011)
    assert _flat(fit.treble_edge) == pytest.approx(_flat(plan.treble_edge), abs=0.011)


def test_a_pointed_headstock_dxf_template_keeps_its_corners() -> None:
    parameters = _headstocks()["jackson"]
    plan = parameters.headstock_plan()
    dxf = template_dxf("h", HEADSTOCK, headstock_spans(plan), [])
    assert "cgwCorners" in dxf
    read = read_template_outline(dxf, HEADSTOCK)
    fit = fit_headstock(
        read.points,
        parameters.nut_width / 2,
        plan.bass_sign,
        read.nodes,
        corners=read.corners,
    )
    assert _flat(fit.bass_edge) == pytest.approx(_flat(plan.bass_edge), abs=0.011)
    assert _flat(fit.treble_edge) == pytest.approx(_flat(plan.treble_edge), abs=0.011)


def test_an_outline_drawn_anew_in_a_cad_program_and_its_pattern() -> None:
    from cncguitarwizard.render.dxf import DxfDocument

    # The template's three marks (a circle each), a 200 x 100 mm outline
    # drawn line by line on layer 0, and a line on the pattern layer.
    dxf = DxfDocument()
    for mark_id, mark in zip(("cgwMarkA", "cgwMarkB", "cgwMarkC"), BODY.marks):
        dxf.circle(mark, 2.4, mark_id)
    corners = [(0, -50), (200, -50), (200, 50), (0, 50)]
    for a, b in zip(corners, corners[1:] + corners[:1]):
        dxf.line(Point2D(*a), Point2D(*b), "0")
    dxf.polyline([Point2D(20, 0), Point2D(60, 0)], "cgwPatternLayer", closed=False)
    text = dxf.render()
    read = read_template_outline(text, BODY)
    assert sorted((round(p.x, 6), round(p.y, 6)) for p in read.points) == sorted(
        corners
    )
    assert read.scale == pytest.approx(1.0)
    pattern = read_template_pattern(text, BODY)
    assert pattern is not None
    assert [[(p.x, p.y) for p in line] for line in pattern.lines] == [
        [(20.0, 0.0), (60.0, 0.0)]
    ]


@pytest.mark.parametrize("render", [template_svg, template_dxf])
def test_every_closed_shape_drawn_is_written_and_read_back(
    render: Callable[..., str],
) -> None:
    square = [Point2D(0, 0), Point2D(40, 0), Point2D(40, 40), Point2D(0, 40)]
    inner = (Point2D(10, 10), Point2D(30, 10), Point2D(30, 30), Point2D(10, 30))
    apart = (Point2D(60, 0), Point2D(70, 0), Point2D(65, 9))
    spans = tuple((a, a, b, b) for a, b in zip(square, square[1:] + square[:1]))
    text = render("marker", BODY, spans, [], others=[inner, apart])

    read = read_template_shapes(text, BODY)
    assert read.scale == pytest.approx(1.0) and read.open == 0
    assert sorted(len(ring) for ring in read.rings) == [3, 4, 4]
    assert {(round(p.x, 3), round(p.y, 3)) for ring in read.rings for p in ring} == {
        (p.x, p.y) for p in (*square, *inner, *apart)
    }
    # The outline is still the one read as the outline.
    assert max(p.x for p in read_template_outline(text, BODY).points) == 40


def test_open_lines_are_left_out_of_the_closed_shapes() -> None:
    svg = _body_svg([Point2D(0, 0), Point2D(10, 0), Point2D(10, 10), Point2D(0, 10)])
    svg = svg.replace(
        "  </g>\n</svg>", '    <path d="M0 0 L50 0 L50 50"/>\n  </g>\n</svg>'
    )
    read = read_template_shapes(svg, BODY)
    assert len(read.rings) == 1 and read.open == 1
    start = svg.index('<path id="cgwOutline"')
    end = svg.index("/>", start) + 2
    with pytest.raises(DrawingError, match="no closed shape"):
        read_template_shapes(svg[:start] + svg[end:], BODY)
