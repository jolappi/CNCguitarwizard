"""Tests for the mixed inlay style: any marker chosen for each fret."""

import pytest

from cncguitarwizard.geometry.exceptions import FretboardGeometryError
from cncguitarwizard.geometry.fretboard import FretboardSurface, InlayLayout
from cncguitarwizard.geometry.fretboard.inlay_layout import (
    INLAY_STYLES,
    MIXED_CHOICES,
)
from cncguitarwizard.geometry.fretboard.runes import RUNES
from cncguitarwizard.geometry.fretboard.viking import VIKING_SYMBOLS
from cncguitarwizard.webapp import inlay_editor_layout, parameter_schema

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
    styles = set(INLAY_STYLES) - {"runes", "viking", "mixed"}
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
