"""Tests for the playing card fret markers: spade, heart, diamond, club."""

import pytest

from cncguitarwizard.cam.inlays import inlay_marker_outline
from cncguitarwizard.geometry.fretboard import FretboardSurface, InlayLayout
from cncguitarwizard.geometry.fretboard.card_suits import (
    CARD_STEM,
    CARD_STEM_MOST,
    CARD_SUITS,
    card_suit,
)
from cncguitarwizard.geometry.primitives import Point2D, cutter_reaches
from cncguitarwizard.presets import Prototype001Parameters
from cncguitarwizard.webapp import inlay_editor_layout, parameter_schema

FRETS = (3, 5, 7, 9, 12, 15, 17, 19, 21, 24)
SCALES = (609.6, 863.6)


def surface(scale: float = 648.0) -> FretboardSurface:
    return FretboardSurface(scale, 24, 42.0, 56.0, 430.0, 6.0, 9)


def width_at(outline: tuple[Point2D, ...], y: float) -> float:
    """Return how wide an outline is, side to side, at a height ``y``."""
    cuts = [
        a.x + (b.x - a.x) * (y - a.y) / (b.y - a.y)
        for a, b in zip(outline, (*outline[1:], outline[0]), strict=True)
        if (a.y > y) != (b.y > y)
    ]
    return max(cuts) - min(cuts)


def test_the_suits_go_in_turn_and_start_over() -> None:
    alone = {
        suit: InlayLayout(surface(), 2.0, style=suit).markers for suit in CARD_SUITS
    }
    markers = InlayLayout(surface(), 2.0, style="card_suits").markers

    assert CARD_SUITS == ("card_spade", "card_heart", "card_diamond", "card_club")
    assert tuple(marker.fret_number for marker in markers) == FRETS
    for index, marker in enumerate(markers):
        assert marker == alone[CARD_SUITS[index % 4]][index]


@pytest.mark.parametrize("frets_per_octave", [12, 24])
def test_a_marker_at_the_1st_fret_moves_no_other_suit(frets_per_octave: int) -> None:
    def markers(first: bool, style: str = "card_suits") -> tuple[object, ...]:
        return (
            Prototype001Parameters(
                inlay_style=style,
                inlay_first_fret=first,
                frets_per_octave=frets_per_octave,
                fret_count=24,
            )
            .inlay_design()
            .markers
        )

    with_first = markers(True)
    assert with_first[1:] == markers(False)
    # The suit before the next one's, the spade.
    assert with_first[0] == markers(True, "card_club")[0]


@pytest.mark.parametrize("scale", SCALES)
@pytest.mark.parametrize("suit", CARD_SUITS)
def test_the_cutter_gets_into_a_suit_at_any_fret(suit: str, scale: float) -> None:
    layout = InlayLayout(
        surface(scale),
        2.0,
        style=suit,
        single_marker_frets=(1, 2, *FRETS, 23),
        double_marker_frets=(),
    )

    assert len(layout.markers) == 13
    for marker in layout.markers:
        # One solid piece, but for the last of its points.
        assert marker.holes == ()
        assert cutter_reaches(marker.outline, 0.55, 2.0)
        assert inlay_marker_outline(marker, 0.5)


@pytest.mark.parametrize("bass_sign", [-1.0, 1.0])
def test_a_suit_stands_with_its_top_toward_the_bass_edge(bass_sign: float) -> None:
    # A spade's point is its top, a heart's its bottom.
    for suit, wide_at_the_top in (("card_spade", False), ("card_heart", True)):
        marker = InlayLayout(surface(), 2.0, style=suit, bass_sign=bass_sign).markers[0]
        top = max(p.y * bass_sign for p in marker.outline)
        near_top = width_at(marker.outline, bass_sign * (top - 2.0))
        near_bottom = width_at(marker.outline, -bass_sign * (top - 2.0))
        assert (near_top > near_bottom) is wide_at_the_top


@pytest.mark.parametrize("least", [0.0, CARD_STEM_MOST])
@pytest.mark.parametrize("suit", CARD_SUITS)
def test_a_suit_is_symmetric_about_the_middle_of_its_box(
    suit: str, least: float
) -> None:
    outline = card_suit(suit, least)
    corners = {(round(p.x, 9) + 0.0, round(p.y, 9)) for p in outline}

    assert corners == {(-x + 0.0, y) for x, y in corners}
    ys = [p.y for p in outline]
    assert max(ys) == pytest.approx(-min(ys))
    # Counter-clockwise, no point twice.
    assert len(corners) == len(outline)
    assert (
        sum(
            a.x * b.y - b.x * a.y
            for a, b in zip(outline, (*outline[1:], outline[0]), strict=True)
        )
        > 0.0
    )


@pytest.mark.parametrize("suit", ["card_spade", "card_club"])
def test_a_small_suits_stem_is_thicker(suit: str) -> None:
    def stem(least: float) -> float:
        # Where it leaves the leaves: the innermost of the outline's points.
        points = card_suit(suit, least)
        return 2.0 * min(p.x for p in points if p.x > 1e-9 and p.y < -0.15)

    assert stem(0.0) == pytest.approx(CARD_STEM, abs=1e-3)
    assert stem(0.16) == pytest.approx(0.16, abs=1e-3)


def test_an_unknown_suit_or_too_thick_a_stem_is_refused() -> None:
    with pytest.raises(ValueError, match="Unknown card suit"):
        card_suit("card_joker", 0.0)
    with pytest.raises(ValueError, match="least"):
        card_suit("card_spade", 0.3)


def test_each_suit_can_be_chosen_for_one_fret() -> None:
    mixed = InlayLayout(surface(), 2.0, style="mixed", mixed=("card_heart", "dot"))
    alone = InlayLayout(surface(), 2.0, style="card_heart")
    assert mixed.markers[0] == alone.markers[0]

    choices = parameter_schema()["inlay_choices"]["inlay_mixed"]
    markers = [choice["name"] for choice in choices if choice["group"] == "Markers"]
    assert set(CARD_SUITS) <= set(markers)
    assert "card_suits" not in markers


@pytest.mark.parametrize("style", ["card_suits", *CARD_SUITS])
def test_the_editor_starts_from_a_suit_with_few_handles(style: str) -> None:
    layout = inlay_editor_layout({"prototype": {"inlay_style": style}})

    assert layout["problem"] is None
    assert len(layout["markers"]) == len(FRETS)
    assert 12 < len(layout["points"]) < 90
