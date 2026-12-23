"""Tests for the scythe fret marker."""

import pytest

from cncguitarwizard.geometry.fretboard import FretboardSurface, InlayLayout
from cncguitarwizard.geometry.fretboard.inlay_layout import InlayStyle
from cncguitarwizard.geometry.primitives import Point2D, cutter_reaches
from cncguitarwizard.webapp import parameter_schema


def surface(scale: float = 648.0) -> FretboardSurface:
    return FretboardSurface(scale, 24, 42.0, 56.0, 430.0, 6.0, 9)


def outlines(layout: InlayLayout, fret: int) -> list[tuple[Point2D, ...]]:
    return [m.outline for m in layout.markers if m.fret_number == fret]


FRETS = (3, 5, 7, 9, 12, 15, 17, 19, 21, 24)


def test_one_scythe_at_every_marker_fret() -> None:
    layout = InlayLayout(surface(), 2.0, style="scythe")

    assert tuple(marker.fret_number for marker in layout.markers) == FRETS
    # Never any wood left inside one.
    assert all(marker.holes == () for marker in layout.markers)


def test_a_pair_of_scythes_at_the_double_marker_frets() -> None:
    layout = InlayLayout(surface(), 2.0, style="scythe_pair")
    single = InlayLayout(surface(), 2.0, style="scythe")

    for fret in (3, 5, 7, 9, 15, 17, 19, 21):
        assert outlines(layout, fret) == outlines(single, fret)
    for fret in (12, 24):
        first, second = outlines(layout, fret)
        middle = next(m.position for m in layout.markers if m.fret_number == fret)
        # The second is the first turned half round about the fret space's
        # middle.
        assert max(p.y for p in first) == pytest.approx(
            -min(p.y for p in second), abs=0.1
        )
        assert max(p.x for p in first) - middle == pytest.approx(
            middle - min(p.x for p in second), abs=0.1
        )


@pytest.mark.parametrize("style", ["scythe", "scythe_pair"])
@pytest.mark.parametrize("scale", [609.6, 648.0, 863.6])
def test_the_cutter_gets_into_all_of_a_scythe_at_every_fret(
    scale: float, style: InlayStyle
) -> None:
    layout = InlayLayout(surface(scale), 2.0, style=style)

    assert all(cutter_reaches(marker.outline, 0.55, 1.5) for marker in layout.markers)


def test_the_blade_is_toward_the_bass_edge_on_either_hand() -> None:
    for bass in (-1.0, 1.0):
        layout = InlayLayout(surface(), 2.0, style="scythe", bass_sign=bass)
        (scythe,) = outlines(layout, 3)
        # The blade, the widest part along the neck, is at the bass end.
        end = max(p.y * bass for p in scythe)
        blade = [p.x for p in scythe if p.y * bass > end - 6.0]
        handle = [p.x for p in scythe if p.y * bass < end - 6.0]
        assert max(blade) - min(blade) > 2.0 * (max(handle) - min(handle))


def test_the_blade_is_wider_than_the_handle_at_every_fret() -> None:
    def across(points: tuple[Point2D, ...], point: Point2D, axis: str) -> float:
        """Return how far apart the outline's sides are through a point,
        along an axis."""
        other = "y" if axis == "x" else "x"
        at = getattr(point, other)
        cuts = []
        for a, b in zip(points, (*points[1:], points[0]), strict=True):
            low, high = getattr(a, other), getattr(b, other)
            if (low > at) != (high > at):
                share = (at - low) / (high - low)
                cuts.append(
                    getattr(a, axis) + share * (getattr(b, axis) - getattr(a, axis))
                )
        assert len(cuts) == 2
        return abs(cuts[0] - cuts[1])

    for marker in InlayLayout(surface(), 2.0, style="scythe").markers:
        xs = [p.x for p in marker.outline]
        ys = [p.y for p in marker.outline]
        low, high = min(ys), max(ys)
        # Half way along the blade, and near the handle's end.
        blade = across(marker.outline, Point2D(sum((min(xs), max(xs))) / 2.0, 0), "y")
        handle = across(marker.outline, Point2D(0, high - 0.2 * (high - low)), "x")
        assert blade > 1.15 * handle


def test_a_scythe_or_a_pair_can_be_chosen_for_one_fret() -> None:
    names = ("scythe", "dot", "dot", "dot", "scythe_pair")
    mixed = InlayLayout(surface(), 2.0, style="mixed", mixed=names)
    single = InlayLayout(surface(), 2.0, style="scythe")
    pair = InlayLayout(surface(), 2.0, style="scythe_pair")
    assert outlines(mixed, 3) == outlines(single, 3)
    # Two at the 12th, the fifth marker fret.
    assert outlines(mixed, 12) == outlines(pair, 12)

    choices = parameter_schema()["inlay_choices"]["inlay_mixed"]
    markers = [choice["name"] for choice in choices if choice["group"] == "Markers"]
    assert {"scythe", "scythe_pair"} <= set(markers)
