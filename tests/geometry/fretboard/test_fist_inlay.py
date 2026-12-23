"""Tests for the fist fret marker."""

import pytest

from cncguitarwizard.cam.inlays import inlay_marker_outline
from cncguitarwizard.geometry.fretboard import (
    FretboardSurface,
    InlayLayout,
    InlayMarker,
)
from cncguitarwizard.geometry.fretboard.drawn_symbol import (
    DrawnSymbol,
    Fill,
    WoodLine,
    drawn_pieces,
)
from cncguitarwizard.geometry.primitives import Point2D, cutter_reaches
from cncguitarwizard.webapp import parameter_schema

FRETS = (3, 5, 7, 9, 12, 15, 17, 19, 21, 24)
SCALES = (609.6, 648.0, 685.8, 863.6)


def fists(scale: float = 648.0, bass_sign: float = -1.0) -> tuple[InlayMarker, ...]:
    return InlayLayout(
        FretboardSurface(scale, 24, 42.0, 56.0, 430.0, 6.0, 9),
        2.0,
        style="fist",
        bass_sign=bass_sign,
    ).markers


def runs(outline: tuple[Point2D, ...], y: float) -> list[float]:
    """Return how long each stretch inside an outline is along the neck,
    at ``y`` across it."""
    cuts = sorted(
        a.x + (b.x - a.x) * (y - a.y) / (b.y - a.y)
        for a, b in zip(outline, (*outline[1:], outline[0]), strict=True)
        if (a.y > y) != (b.y > y)
    )
    return [b - a for a, b in zip(cuts[::2], cuts[1::2], strict=True)]


def area(outline: tuple[Point2D, ...]) -> float:
    return 0.5 * abs(
        sum(
            a.x * b.y - b.x * a.y
            for a, b in zip(outline, (*outline[1:], outline[0]), strict=True)
        )
    )


def fingers(outline: tuple[Point2D, ...], bass_sign: float) -> int:
    """Return how many fingers stand side by side at an outline's bass end."""
    top = max(p.y * bass_sign for p in outline)
    height = top - min(p.y * bass_sign for p in outline)
    return max(
        len(runs(outline, bass_sign * (top - share * height)))
        for share in (0.02 * k for k in range(1, 16))
    )


@pytest.mark.parametrize("scale", SCALES)
def test_a_fist_in_one_piece_at_every_marker_fret(scale: float) -> None:
    markers = fists(scale)

    assert tuple(marker.fret_number for marker in markers) == FRETS
    # The cutter gets into all of it: every finger, the thumb, the spikes
    # but for their points.
    assert all(cutter_reaches(marker.outline, 0.55, 2.0) for marker in markers)


@pytest.mark.parametrize("scale", SCALES)
def test_the_cutter_leaves_the_lines_between_the_fingers(scale: float) -> None:
    # As cut with the 1 mm cutter: a line narrower than it would be gone,
    # the marker as much larger (the lines are a tenth of it).
    for marker in fists(scale):
        cut = inlay_marker_outline(marker, 0.5)
        assert fingers(cut, -1.0) >= 3
        assert area(cut) == pytest.approx(area(marker.outline), rel=0.03)


def test_the_cutter_gets_into_a_fist_at_any_fret_of_a_short_board() -> None:
    layout = InlayLayout(
        FretboardSurface(609.6, 24, 42.0, 56.0, 430.0, 6.0, 9),
        2.0,
        style="fist",
        single_marker_frets=tuple(range(1, 25)),
        double_marker_frets=(),
    )

    assert len(layout.markers) == 24
    assert all(cutter_reaches(m.outline, 0.55, 2.0) for m in layout.markers)


@pytest.mark.parametrize("bass_sign", [-1.0, 1.0])
def test_the_knuckles_are_toward_the_bass_edge(bass_sign: float) -> None:
    for marker in fists(bass_sign=bass_sign):
        assert fingers(marker.outline, bass_sign) >= 3
        # The forearm, whole, at the treble end.
        assert fingers(marker.outline, -bass_sign) == 1


def test_the_wristband_has_two_spikes_either_side() -> None:
    for marker in fists():
        # No wood left standing inside a fist: its band is plain.
        assert marker.holes == ()
        if marker.fret_number > 12:
            continue
        # As cut: each side's spikes reach 2.5 mm and more out of the notch
        # between them.
        cut = inlay_marker_outline(marker, 0.5)
        low = min(p.y * -1.0 for p in cut)
        height = max(p.y * -1.0 for p in cut) - low
        band = [p for p in cut if 0.08 < (p.y * -1.0 - low) / height < 0.31]
        notch = low + 0.194 * height
        for side in (1.0, -1.0):
            outs = [(p.y * -1.0, side * (p.x - marker.position)) for p in band]
            between = min(x for y, x in outs if x > 0.0 and abs(y - notch) < 0.6)
            for spike in (
                max(x for y, x in outs if y > notch),
                max(x for y, x in outs if y < notch),
            ):
                assert spike - between > 2.5


def test_a_fist_can_be_chosen_for_one_fret() -> None:
    surface = FretboardSurface(648.0, 24, 42.0, 56.0, 430.0, 6.0, 9)
    mixed = InlayLayout(surface, 2.0, style="mixed", mixed=("fist", "dot"))
    assert mixed.markers[0].outline == fists()[0].outline

    choices = parameter_schema()["inlay_choices"]["inlay_mixed"]
    markers = [choice["name"] for choice in choices if choice["group"] == "Markers"]
    assert "fist" in markers


def test_a_line_of_wood_is_never_under_least() -> None:
    square = Fill(((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)))
    symbol = DrawnSymbol(
        layers=((square,),),
        wood=(
            WoodLine(((0.0, 0.0), (0.0, 1.0)), 0.05, 0.1),
            # A plainer one in its place on a smaller symbol.
            WoodLine(((0.2, 0.0), (0.2, 1.0)), 0.05, 0.16, 0.1),
        ),
    )

    def beside_the_line(least: float) -> list[float]:
        ((outline, _),) = drawn_pieces(symbol, least)
        return runs(outline, 0.3)

    assert beside_the_line(0.0) == pytest.approx([0.475, 0.475], abs=0.01)
    assert beside_the_line(0.1) == pytest.approx([0.45, 0.45], abs=0.01)
    assert beside_the_line(0.12) == pytest.approx([0.64, 0.24], abs=0.01)
    assert beside_the_line(0.2) == pytest.approx([1.0], abs=0.01)
