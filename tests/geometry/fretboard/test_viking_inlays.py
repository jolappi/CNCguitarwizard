"""Tests for the drawn symbols and the Viking fret markers."""

import math

import pytest

from cncguitarwizard.geometry.exceptions import FretboardGeometryError
from cncguitarwizard.geometry.fretboard import FretboardSurface, InlayLayout
from cncguitarwizard.geometry.fretboard.drawn_symbol import (
    DrawnSymbol,
    Fill,
    Pen,
    TriangleBand,
    WoodDot,
    trace,
)
from cncguitarwizard.geometry.fretboard.viking import (
    DEFAULT_VIKINGS,
    VIKING_CELL,
    VIKING_LEAST,
    VIKING_STEP,
    VIKING_SYMBOLS,
    viking_box,
    viking_symbol,
)
from cncguitarwizard.geometry.primitives import Point2D, point_in_polygon
from cncguitarwizard.webapp import (
    inlay_editor_layout,
    parameter_schema,
    upgrade_design,
)

CELL, TOLERANCE = 0.008, 0.003
STEPS = [
    round(k * VIKING_STEP, 2) for k in range(round(VIKING_LEAST / VIKING_STEP) + 1)
]


def surface() -> FretboardSurface:
    return FretboardSurface(609.6, 24, 42.0, 56.0, 430.0, 6.0, 9)


def width(loop: tuple[Point2D, ...], axis: str = "x") -> float:
    values = [getattr(p, axis) for p in loop]
    return max(values) - min(values)


def distance(loop: tuple[Point2D, ...], other: tuple[Point2D, ...]) -> float:
    def segment(p: Point2D, a: Point2D, b: Point2D) -> float:
        dx, dy = b.x - a.x, b.y - a.y
        t = ((p.x - a.x) * dx + (p.y - a.y) * dy) / (dx * dx + dy * dy)
        t = min(1.0, max(0.0, t))
        return math.hypot(p.x - a.x - t * dx, p.y - a.y - t * dy)

    return min(
        segment(p, a, b)
        for p in loop
        for a, b in zip(other, (*other[1:], other[0]), strict=True)
    )


def test_a_pen_is_drawn_no_thinner_than_least() -> None:
    stroke = DrawnSymbol(layers=((Pen(((-0.4, 0.0), (0.4, 0.0)), 0.05),),))

    ((thin, ()),) = trace(stroke, 0.0, CELL, TOLERANCE)
    ((thick, ()),) = trace(stroke, 0.12, CELL, TOLERANCE)
    assert width(thin, "y") == pytest.approx(0.05, abs=0.01)
    assert width(thick, "y") == pytest.approx(0.12, abs=0.01)
    # Round ends, as a rune's strokes have.
    assert width(thick) == pytest.approx(0.92, abs=0.01)


def test_wood_closed_in_is_kept_only_where_the_cutter_gets_round_it() -> None:
    ring = tuple(
        (0.1 * math.cos(math.radians(a)), 0.1 * math.sin(math.radians(a)))
        for a in range(0, 361, 6)
    )
    symbol = DrawnSymbol(layers=((Pen(ring, 0.06),),))

    ((outline, (hole,)),) = trace(symbol, 0.06, CELL, TOLERANCE)
    assert all(point_in_polygon(p, outline) for p in hole)
    assert width(hole) == pytest.approx(0.14, abs=0.01)
    # Thicker, the ring closes in wood narrower than it: filled.
    ((_, holes),) = trace(symbol, 0.14, CELL, TOLERANCE)
    assert holes == ()


def test_a_dot_of_wood_is_left_out_of_a_small_symbol() -> None:
    square = ((-0.3, -0.3), (0.3, -0.3), (0.3, 0.3), (-0.3, 0.3))
    symbol = DrawnSymbol(
        layers=((Fill(square),),), wood=(WoodDot((0.0, 0.0), 0.1, 0.08),)
    )

    ((_, (dot,)),) = trace(symbol, 0.08, CELL, TOLERANCE)
    assert width(dot) == pytest.approx(0.1, abs=0.01)
    ((_, holes),) = trace(symbol, 0.1, CELL, TOLERANCE)
    assert holes == ()


def test_woven_layers_pass_under_one_another_with_a_gap() -> None:
    # The valknut's triangles, each under the one before it: six pieces
    # (each triangle cut in two where it passes under), a gap of wood
    # between them as wide as least (over the drawn 0.02).
    pieces = viking_symbol("valknut", 0.04)
    assert len(pieces) == 6
    gaps = [
        distance(a, b)
        for index, (a, _) in enumerate(pieces)
        for b, _ in pieces[index + 1 :]
    ]
    assert min(gaps) == pytest.approx(0.04, abs=0.01)
    # Too small to weave, merged.
    assert len(viking_symbol("valknut", 0.08)) == 1


def test_a_triangle_band_has_sharp_corners() -> None:
    band = DrawnSymbol(layers=((TriangleBand((0.0, 0.0), 0.3, 0.06),),))

    ((outline, (hole,)),) = trace(band, 0.0, CELL, TOLERANCE)
    assert max(p.y for p in outline) == pytest.approx(0.36, abs=0.01)
    assert max(p.y for p in hole) == pytest.approx(0.24, abs=0.01)


def test_a_drawn_symbol_needs_parts_and_two_layers_to_weave() -> None:
    with pytest.raises(ValueError, match="needs a part"):
        DrawnSymbol(layers=((),))
    triangle = Fill(((0.0, 0.0), (1.0, 0.0), (0.0, 1.0)))
    with pytest.raises(ValueError, match="three layers"):
        DrawnSymbol(layers=((triangle,), (triangle,)), gap=0.02)


@pytest.mark.parametrize("name", list(VIKING_SYMBOLS))
def test_a_viking_symbol_fits_its_box_at_every_size(name: str) -> None:
    box_width, box_height = viking_box(name)
    for least in STEPS:
        pieces = viking_symbol(name, least)
        assert pieces
        for outline, holes in pieces:
            assert all(abs(p.x) <= box_width / 2.0 for p in outline)
            assert all(abs(p.y) <= box_height / 2.0 for p in outline)
            # The wood in it least wide, with inlay at least least round
            # it, as the layout measures it.
            for index, hole in enumerate(holes):
                assert all(point_in_polygon(p, outline) for p in hole)
                assert min(width(hole), width(hole, "y")) >= least
                assert distance(hole, outline) >= least - 1e-9
                for other in holes[index + 1 :]:
                    assert distance(hole, other) >= least - 1e-9
    # The thickest drawing fills it, a cell to spare all round.
    thickest = [p for outline, _ in viking_symbol(name, VIKING_LEAST) for p in outline]
    assert width(tuple(thickest)) == pytest.approx(box_width - 2.0 * VIKING_CELL)


def test_a_small_viking_symbol_loses_its_finest_detail() -> None:
    def counts(name: str, least: float) -> tuple[int, int]:
        pieces = viking_symbol(name, least)
        return len(pieces), sum(len(holes) for _, holes in pieces)

    # The valknut's triangles and the horns woven, in six pieces; the
    # ship's four shields.
    assert counts("valknut", 0.04) == (6, 0)
    assert counts("horn_triskelion", 0.04) == (6, 0)
    assert counts("viking_ship", 0.04) == (1, 4)
    for name in ("valknut", "horn_triskelion", "viking_ship"):
        assert counts(name, VIKING_LEAST) == (1, 0)
    # The world serpent's ring stays open.
    assert counts("jormungandr", VIKING_LEAST) == (1, 1)


def test_an_unknown_viking_symbol_or_least_is_refused() -> None:
    with pytest.raises(ValueError, match="Unknown Viking symbol 'thor'"):
        viking_symbol("thor", 0.1)
    with pytest.raises(ValueError, match="least"):
        viking_symbol("valknut", VIKING_LEAST + 0.05)


@pytest.mark.parametrize("bass_sign", [-1.0, 1.0])
def test_mjolnir_has_its_head_toward_the_bass_edge(bass_sign: float) -> None:
    layout = InlayLayout(
        surface(), 2.0, style="viking", vikings=("mjolnir",), bass_sign=bass_sign
    )
    marker = layout.markers[0]
    # Its head, toward the bass edge, many times wider along the neck than
    # its handle's end toward the treble edge.
    ys = [bass_sign * p.y for p in marker.outline]
    middle = (max(ys) + min(ys)) / 2.0

    def along(toward_bass: bool) -> float:
        xs = [p.x for p, y in zip(marker.outline, ys) if (y > middle) == toward_bass]
        return max(xs) - min(xs)

    assert along(True) > 3.0 * along(False)


def test_every_viking_marker_is_cut_round_its_wood() -> None:
    layout = InlayLayout(surface(), 2.0, style="viking", vikings=("viking_ship",))
    for marker in layout.markers:
        for hole in marker.holes:
            assert all(point_in_polygon(p, marker.outline) for p in hole)
            assert distance(hole, marker.outline) >= 1.1 - 1e-6
    # Shields along the large markers' sides, none on the smallest.
    shields = {m.fret_number: len(m.holes) for m in layout.markers}
    assert shields[3] == 4 and shields[24] == 0


def test_a_viking_symbol_too_small_for_the_cutter_is_refused() -> None:
    short = FretboardSurface(330.0, 24, 42.0, 56.0, 430.0, 6.0, 9)
    with pytest.raises(FretboardGeometryError, match="too short for a viking"):
        InlayLayout(short, 2.0, style="viking", vikings=("valknut",))


def test_the_viking_symbols_are_drawn_the_same_every_time() -> None:
    first = viking_symbol("yggdrasil", 0.1)
    again = viking_symbol("yggdrasil", 0.09)
    assert first == again


def test_each_marker_fret_has_the_viking_symbol_chosen_for_it() -> None:
    def outlines(layout: InlayLayout, fret: int) -> list[tuple[Point2D, ...]]:
        return [m.outline for m in layout.markers if m.fret_number == fret]

    chosen = InlayLayout(surface(), 2.0, style="viking", vikings=("valknut", "mjolnir"))
    # Nut first, starting over: the valknut at the 3rd, 7th, 12th...
    for index, fret in enumerate((3, 5, 7, 9, 12)):
        name = ("valknut", "mjolnir")[index % 2]
        alone = InlayLayout(surface(), 2.0, style="viking", vikings=(name,))
        assert outlines(chosen, fret) == outlines(alone, fret)
    # None chosen, all eight in order.
    every = InlayLayout(surface(), 2.0, style="viking")
    ship = InlayLayout(surface(), 2.0, style="viking", vikings=("viking_ship",))
    assert DEFAULT_VIKINGS == tuple(VIKING_SYMBOLS)
    assert DEFAULT_VIKINGS[5] == "viking_ship"
    assert outlines(every, 15) == outlines(ship, 15)


def test_an_unknown_viking_symbol_in_the_layout_is_refused() -> None:
    with pytest.raises(FretboardGeometryError, match="Unknown Viking symbol 'thor'"):
        InlayLayout(surface(), 2.0, style="viking", vikings=("mjolnir", "thor"))


def test_the_page_offers_each_fret_a_viking_symbol() -> None:
    vikings = parameter_schema()["inlay_choices"]["inlay_vikings"]
    assert [viking["name"] for viking in vikings] == list(VIKING_SYMBOLS)
    assert vikings[1] == {"name": "mjolnir", "label": "Mjölnir (Thor's hammer)"}

    layout = inlay_editor_layout({"prototype": {"inlay_style": "viking"}})
    assert layout["problem"] is None
    assert layout["choices"]["setting"] == "inlay_vikings"
    assert layout["choices"]["frets"][:2] == [
        {"fret": 3, "name": "lightning"},
        {"fret": 5, "name": "mjolnir"},
    ]


def test_a_design_saved_with_one_viking_symbol_loads_with_it_at_every_fret() -> None:
    old = {"instrument": "electric_guitar", "prototype": {"inlay_style": "mjolnir"}}
    assert upgrade_design(old)["prototype"] == {
        "inlay_style": "viking",
        "inlay_vikings": ["mjolnir"],
    }
    assert old["prototype"] == {"inlay_style": "mjolnir"}
