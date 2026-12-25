"""Tests for the mixed inlay style: any marker chosen for each fret."""

import math
from collections.abc import Sequence

import pytest

from cncguitarwizard.geometry.exceptions import FretboardGeometryError
from cncguitarwizard.geometry.fretboard import (
    FretboardSurface,
    FretSkew,
    InlayLayout,
)
from cncguitarwizard.geometry.fretboard.inlay_layout import (
    CUSTOM_CLEARANCE,
    INLAY_STYLES,
    MIXED_CHOICES,
    ImportedMarker,
)
from cncguitarwizard.geometry.fretboard.runes import RUNES
from cncguitarwizard.geometry.fretboard.viking import VIKING_SYMBOLS
from cncguitarwizard.geometry.primitives import Point2D, cutter_reaches
from cncguitarwizard.presets import Prototype001Parameters
from cncguitarwizard.webapp import (
    _coerce,
    import_marker,
    inlay_editor_layout,
    marker_template,
    parameter_schema,
)

CHOSEN = ("fehu", "mjolnir", "block", "ankh", "dot")


def surface() -> FretboardSurface:
    return FretboardSurface(609.6, 24, 42.0, 56.0, 430.0, 6.0, 9)


def at(layout: InlayLayout, fret: int) -> list[object]:
    return [(m.outline, m.holes) for m in layout.markers if m.fret_number == fret]


def test_each_marker_fret_is_made_as_its_chosen_style_makes_it() -> None:
    mixed = InlayLayout(surface(), 2.0, style="mixed", mixed=CHOSEN)
    alone = {
        "dot": InlayLayout(surface(), 2.0, style="dot"),
        "fehu": InlayLayout(surface(), 2.0, style="runes", runes=("fehu",)),
        "mjolnir": InlayLayout(surface(), 2.0, style="viking", vikings=("mjolnir",)),
        "block": InlayLayout(surface(), 2.0, style="block"),
        "ankh": InlayLayout(surface(), 2.0, style="ankh"),
    }
    # Nut first, starting over: two dots at the 12th and 24th, the double
    # frets.
    frets = (3, 5, 7, 9, 12, 15, 17, 19, 21, 24)
    for index, fret in enumerate(frets):
        name = CHOSEN[index % len(CHOSEN)]
        assert at(mixed, fret) == at(alone[name], fret)
    assert len(at(mixed, 12)) == len(at(mixed, 24)) == 2
    # None chosen, a dot at every marker fret.
    assert InlayLayout(surface(), 2.0, style="mixed").markers == alone["dot"].markers


def test_a_mixed_layout_starts_the_editor_from_its_first_marker() -> None:
    mixed = InlayLayout(surface(), 2.0, style="mixed", mixed=("block", "dot"))
    block = InlayLayout(surface(), 2.0, style="block")
    assert mixed.editable_points() == block.editable_points()


def test_any_style_viking_symbol_or_rune_can_be_chosen() -> None:
    styles = set(INLAY_STYLES) - {"runes", "card_suits", "viking", "mixed"}
    assert set(MIXED_CHOICES) == styles | set(VIKING_SYMBOLS) | set(RUNES)
    with pytest.raises(FretboardGeometryError, match="Unknown marker 'viking'"):
        InlayLayout(surface(), 2.0, style="mixed", mixed=("dot", "viking"))


def test_the_page_offers_each_fret_any_marker() -> None:
    choices = parameter_schema()["inlay_choices"]["inlay_mixed"]
    assert [choice["name"] for choice in choices] == list(MIXED_CHOICES)
    assert choices[0] == {
        "name": "barbed_wire",
        "label": "Barbed wire (two at the 12th and 24th)",
        "group": "Markers",
    }
    groups = {choice["name"]: choice["group"] for choice in choices}
    assert groups["mjolnir"] == "Viking symbols" and groups["fehu"] == "Runes"

    layout = inlay_editor_layout(
        {"prototype": {"inlay_style": "mixed", "inlay_mixed": list(CHOSEN)}}
    )
    assert layout["problem"] is None
    assert layout["choices"]["setting"] == "inlay_mixed"
    assert [each["name"] for each in layout["choices"]["frets"]][:6] == [
        *CHOSEN,
        "fehu",
    ]


# A 20 mm square with a 6 mm square of wood left in it, and a triangle.
SQUARE: ImportedMarker = (
    (
        ((-10.0, -10.0), (10.0, -10.0), (10.0, 10.0), (-10.0, 10.0)),
        ((-3.0, -3.0), (3.0, -3.0), (3.0, 3.0), (-3.0, 3.0)),
    ),
)
TRIANGLE: ImportedMarker = ((((0.0, 0.0), (4.0, 0.0), (2.0, 6.0)),),)


def _box(points: Sequence[Point2D]) -> tuple[float, float, float, float]:
    xs = [p.x for p in points]
    ys = [p.y for p in points]
    return min(xs), max(xs), min(ys), max(ys)


def test_an_imported_marker_is_set_as_drawn_and_shrunk_where_it_does_not_fit() -> None:
    layout = InlayLayout(
        surface(),
        2.0,
        style="mixed",
        mixed=("imported_1", "imported_2"),
        imported=(SQUARE, TRIANGLE),
    )
    third = next(m for m in layout.markers if m.fret_number == 3)
    low_x, high_x, low_y, high_y = _box(third.outline)
    # At its drawn size round the middle of fret 3's space.
    assert (low_x, high_x) == pytest.approx(
        (third.position - 10.0, third.position + 10.0)
    )
    assert (low_y, high_y) == pytest.approx((-10.0, 10.0))
    assert _box(third.holes[0]) == pytest.approx(
        (third.position - 3.0, third.position + 3.0, -3.0, 3.0)
    )
    # The triangle, off the middle as drawn.
    fifth = next(m for m in layout.markers if m.fret_number == 5)
    assert _box(fifth.outline) == pytest.approx(
        (fifth.position, fifth.position + 4.0, 0.0, 6.0)
    )
    # Fret 21's space is under 22 mm: the square shrunk evenly to keep
    # 1 mm from its frets, square still.
    last = next(m for m in layout.markers if m.fret_number == 21)
    low_x, high_x, low_y, high_y = _box(last.outline)
    space = 609.6 * (2 ** (-20 / 12) - 2 ** (-21 / 12))
    assert high_x - low_x == pytest.approx(space - 2 * CUSTOM_CLEARANCE, abs=1e-6)
    assert high_y - low_y == pytest.approx(high_x - low_x)
    assert last.holes


# A blade and a bent handle under 1 mm wide, 14 mm long and 30 mm across.
HOOK: ImportedMarker = (
    (
        (
            (-7.0, -12.0),
            (-3.0, -14.5),
            (6.5, -15.0),
            (7.0, -14.0),
            (3.95, 2.0),
            (6.5, 15.0),
            (5.6, 15.0),
            (3.05, 2.0),
            (5.5, -12.5),
            (-2.0, -12.0),
        ),
    ),
)


def test_an_imported_marker_is_thickened_until_the_cutter_gets_into_it() -> None:
    layout = InlayLayout(
        surface(), 2.0, style="mixed", mixed=("imported_1",), imported=(HOOK,)
    )
    positions = {fret: 609.6 * (1.0 - 2.0 ** (-fret / 12.0)) for fret in range(25)}
    for marker in layout.markers:
        assert not cutter_reaches([Point2D(x, y) for x, y in HOOK[0][0]], 0.5, 2.0)
        assert cutter_reaches(marker.outline, 0.5, 2.0)
        # Clear of the frets either side, its handle still to its end.
        low_x, high_x, low_y, high_y = _box(marker.outline)
        assert low_x >= positions[marker.fret_number - 1] + CUSTOM_CLEARANCE - 5e-3
        assert high_x <= positions[marker.fret_number] - CUSTOM_CLEARANCE + 5e-3
        assert (high_y - low_y) / (high_x - low_x) == pytest.approx(30.0 / 14.0, 0.1)
    # At the 3rd fret, where it fits, no more than it needs.
    low_x, high_x, _, _ = _box(layout.markers[0].outline)
    assert 14.0 < high_x - low_x < 14.5


def test_a_thickened_piece_may_lie_in_the_wood_inside_another() -> None:
    # A thin dash in the wood inside a frame: two pieces, neither over
    # the other's wood.
    frame, wood = SQUARE[0]
    dash = ((-1.0, -0.4), (1.0, -0.4), (1.0, 0.4), (-1.0, 0.4))
    third = [
        marker
        for marker in InlayLayout(
            surface(),
            2.0,
            style="mixed",
            mixed=("imported_1",),
            imported=(((frame, wood), (dash,)),),
            single_marker_frets=(3,),
            double_marker_frets=(),
        ).markers
        if marker.fret_number == 3
    ]
    assert len(third) == 2
    low_x, high_x, low_y, high_y = _box(third[1].outline)
    assert high_y - low_y >= 1.1 - 1e-6


def test_thickened_pieces_may_not_run_into_each_other() -> None:
    near: ImportedMarker = (
        (((-5.0, -0.7), (5.0, -0.7), (5.0, -0.1), (-5.0, -0.1)),),
        (((-5.0, 0.1), (5.0, 0.1), (5.0, 0.7), (-5.0, 0.7)),),
    )
    with pytest.raises(FretboardGeometryError, match="too close together at fret 3"):
        InlayLayout(
            surface(), 2.0, style="mixed", mixed=("imported_1",), imported=(near,)
        )


def test_an_imported_marker_turns_half_round_on_the_other_hand() -> None:
    right, left = (
        InlayLayout(
            surface(),
            2.0,
            style="mixed",
            mixed=("imported_1",),
            imported=(TRIANGLE,),
            bass_sign=bass,
        ).markers[0]
        for bass in (-1.0, 1.0)
    )
    turned = {(round(right.position - p.x, 6), round(-p.y, 6)) for p in right.outline}
    assert {(round(p.x - left.position, 6), round(p.y, 6)) for p in left.outline} == {
        (x, y) for x, y in turned
    }


def test_an_imported_marker_turns_with_slanted_frets_about_its_middle() -> None:
    slanted = FretboardSurface(609.6, 24, 42.0, 56.0, 430.0, 6.0, 9, skew=FretSkew(0.1))
    marker = InlayLayout(
        slanted, 2.0, style="mixed", mixed=("imported_1",), imported=(SQUARE,)
    ).markers[0]
    # Turned about its fret space's middle with the frets there, not
    # stretched: its sides as long as drawn.
    assert sum(p.x for p in marker.outline) / 4 == pytest.approx(marker.position)
    a, b = marker.outline[0], marker.outline[1]
    assert math.hypot(b.x - a.x, b.y - a.y) == pytest.approx(20.0)
    assert abs(b.y - a.y) > 1.0


def test_an_imported_marker_must_be_there_and_whole() -> None:
    with pytest.raises(FretboardGeometryError, match="no marker 'imported_2': 1"):
        InlayLayout(
            surface(), 2.0, style="mixed", mixed=("imported_2",), imported=(SQUARE,)
        )
    with pytest.raises(FretboardGeometryError, match="no marker 'imported_0'"):
        InlayLayout(
            surface(), 2.0, style="mixed", mixed=("imported_0",), imported=(SQUARE,)
        )
    flat: ImportedMarker = ((((0.0, 0.0), (4.0, 0.0)),),)
    with pytest.raises(FretboardGeometryError, match="three or more"):
        InlayLayout(surface(), 2.0, style="mixed", mixed=("dot",), imported=(flat,))
    # Wood left inside a 3 mm square: no room for the cutter round it.
    tight: ImportedMarker = (
        (
            ((-1.5, -1.5), (1.5, -1.5), (1.5, 1.5), (-1.5, 1.5)),
            ((-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)),
        ),
    )
    with pytest.raises(FretboardGeometryError, match="imported marker 1"):
        InlayLayout(
            surface(), 2.0, style="mixed", mixed=("imported_1",), imported=(tight,)
        )


def test_the_editor_starts_from_an_imported_first_marker() -> None:
    layout = InlayLayout(
        surface(), 2.0, style="mixed", mixed=("imported_1",), imported=(SQUARE,)
    )
    along = [p[0] for p in layout.editable_points()]
    across = [p[1] for p in layout.editable_points()]
    assert len(along) == 4 and min(along) > 0.0 and max(along) < 1.0
    assert max(across) == pytest.approx(-min(across))


MIXED = {"inlay_style": "mixed", "inlay_mixed": list(CHOSEN)}


def _area(points: Sequence[Point2D]) -> float:
    return abs(
        sum(
            a.x * b.y - b.x * a.y
            for a, b in zip(points, (*points[1:], points[0]), strict=True)
        )
        / 2.0
    )


def _cut(prototype: dict[str, object], fret: int) -> list[tuple[float, int]]:
    """Each piece's area at a fret, with how much wood it leaves in it."""
    layout = Prototype001Parameters(**_coerce(prototype)).inlay_design()
    return sorted(
        (_area(m.outline), len(m.holes))
        for m in layout.markers
        if m.fret_number == fret
    )


@pytest.mark.parametrize("kind", ["svg", "dxf"])
@pytest.mark.parametrize("hand", ["right", "left"])
def test_a_fret_marker_goes_out_as_a_template_and_comes_back(
    kind: str, hand: str
) -> None:
    prototype = {**MIXED, "handedness": hand}
    # Fret 9's ankh, the wood left in its loop.
    template = marker_template({"prototype": prototype}, 9, kind)[kind]
    result = import_marker({"prototype": prototype}, 9, template)

    values = result["values"]
    assert values["inlay_style"] == "mixed"
    assert values["inlay_mixed"] == [
        "fehu", "mjolnir", "block", "imported_1", "dot",
        "fehu", "mjolnir", "block", "ankh", "dot",
    ]  # fmt: skip
    assert len(values["inlay_imported"]) == 1
    assert result["message"] == (
        "Imported fret 9's marker as Imported 1: 1 piece with 1 hole of wood "
        "left standing."
    )
    # As cut before, but for the outline thinned to within 0.05 mm.
    [(before, wood)] = _cut(prototype, 9)
    assert _cut({**prototype, **values}, 9) == [(pytest.approx(before, rel=0.01), 1)]
    assert wood == 1
    assert (
        inlay_editor_layout({"prototype": {**prototype, **values}})["choices"][
            "imported"
        ]
        == 1
    )


def test_importing_again_at_a_fret_replaces_its_own_imported_marker() -> None:
    prototype: dict[str, object] = dict(MIXED)
    for fret in (9, 9, 3):
        template = marker_template({"prototype": prototype}, fret, "svg")["svg"]
        prototype |= import_marker({"prototype": prototype}, fret, template)["values"]
    assert len(prototype["inlay_imported"]) == 2  # type: ignore[arg-type]
    assert prototype["inlay_mixed"][:4] == [  # type: ignore[index]
        "imported_2",
        "mjolnir",
        "block",
        "imported_1",
    ]


def test_a_shape_inside_a_shape_is_wood_and_one_inside_that_a_piece() -> None:
    template = marker_template({"prototype": MIXED}, 3, "svg")["svg"]
    start = template.index('<g id="cgwOutlineLayer"')
    end = template.index("</g>", start)

    def square(half: float) -> str:
        # Round the middle of fret 3's 34 mm space (the SVG's Y down).
        return f'<path d="M{17 - half} {-half} H{17 + half} V{half} H{17 - half} Z"/>'

    drawing = (
        template[:start]
        + '<g id="cgwOutlineLayer">'
        + square(12.0)
        + square(6.0)
        + square(3.0)
        + '<path d="M0 20 L30 20"/>'
        + template[end:]
    )
    result = import_marker({"prototype": MIXED}, 3, drawing)
    assert result["message"] == (
        "Imported fret 3's marker as Imported 1: 2 pieces with 1 hole of wood "
        "left standing; 1 open line left out: only closed shapes are cut."
    )
    # The outer square with its wood, the innermost a piece of its own.
    pieces = result["values"]["inlay_imported"][0]
    assert sorted(len(piece) for piece in pieces) == [1, 2]
    assert _cut({**MIXED, **result["values"]}, 3) == [
        (pytest.approx(36.0), 0),
        (pytest.approx(576.0), 1),
    ]


def test_a_fret_without_a_marker_has_none_to_export_or_import() -> None:
    assert marker_template({"prototype": MIXED}, 4, "svg") == {
        "error": "Fret 4 has no marker."
    }
    assert import_marker({"prototype": MIXED}, 4, "") == {
        "error": "Fret 4 has no marker."
    }
