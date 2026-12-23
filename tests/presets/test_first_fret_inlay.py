"""A fret marker at the 1st fret too (``inlay_first_fret``), off by default."""

from dataclasses import replace
from typing import Any

import pytest

from cncguitarwizard.geometry.fretboard.inlay_layout import INLAY_STYLES, InlayStyle
from cncguitarwizard.presets import Prototype001Parameters
from cncguitarwizard.webapp import (
    import_marker,
    inlay_editor_layout,
    marker_template,
)

GUITAR = Prototype001Parameters()
FRETS = (3, 5, 7, 9, 12, 15, 17, 19, 21, 24)
NAMES = ("cross", "dot", "ankh", "fehu", "mjolnir", "block", "dot", "x_mark", "uruz")


def outlines(parameters: Prototype001Parameters) -> dict[int, list[Any]]:
    found: dict[int, list[Any]] = {}
    for marker in parameters.inlay_design().markers:
        found.setdefault(marker.fret_number, []).append((marker.outline, marker.holes))
    return found


def test_no_marker_at_the_first_fret_unless_asked_for() -> None:
    assert GUITAR.inlay_first_fret is False
    assert GUITAR.marker_choice_frets() == FRETS
    assert tuple(sorted(outlines(GUITAR))) == FRETS


@pytest.mark.parametrize("style", [s for s in INLAY_STYLES if s != "bullet_hole"])
def test_the_first_fret_gets_one_and_the_others_stay(style: InlayStyle) -> None:
    # (A bullet hole is turned on from marker to marker.)
    off = replace(GUITAR, inlay_style=style)
    on = replace(off, inlay_first_fret=True)

    before, after = outlines(off), outlines(on)
    first = after.pop(1)
    assert first
    assert after == before
    # Between the nut and the 1st fret, on the board.
    fret = GUITAR.scale_length * (1.0 - 2.0 ** (-1.0 / 12.0))
    for outline, _ in first:
        assert all(0.0 < p.x < fret for p in outline)
        assert all(abs(p.y) < GUITAR.nut_width / 2.0 + 1.0 for p in outline)


def test_each_fret_keeps_the_marker_chosen_for_it() -> None:
    # Nine names for ten frets: they start over at the 24th.
    off = replace(GUITAR, inlay_style="mixed", inlay_mixed=NAMES)
    on = replace(off, inlay_first_fret=True)
    before, after = outlines(off), outlines(on)
    assert {fret: after[fret] for fret in before} == before

    # An eleventh is the 1st fret's, there once it is turned on.
    chosen = (*NAMES, "cross", "iron_cross")
    on = replace(on, inlay_mixed=chosen)
    assert on.marker_choice_frets() == (*FRETS, 1)
    alone = replace(on, inlay_mixed=("iron_cross",))
    assert outlines(on)[1] == outlines(alone)[1]


def test_the_editor_names_the_first_frets_marker_last() -> None:
    prototype = {
        "inlay_style": "mixed",
        "inlay_mixed": [*NAMES, "dot", "iron_cross"],
        "inlay_first_fret": True,
    }
    layout = inlay_editor_layout({"prototype": prototype})

    assert layout["problem"] is None
    assert layout["fret"] == 1
    assert layout["choices"]["frets"][-1] == {"fret": 1, "name": "iron_cross"}
    assert layout["choices"]["frets"][0] == {"fret": 3, "name": "cross"}


def test_a_first_fret_already_listed_keeps_its_place() -> None:
    listed = replace(GUITAR, inlay_single_marker_frets=(1, 3, 5))
    assert listed.marker_choice_frets() == (1, 3, 5, 12, 24)
    both = replace(listed, inlay_first_fret=True)
    assert both.marker_choice_frets() == listed.marker_choice_frets()
    assert both.marker_frets() == listed.marker_frets()


@pytest.mark.parametrize("kind", ["svg", "dxf"])
def test_a_drawing_imported_at_the_first_fret_changes_only_it(kind: str) -> None:
    prototype = {
        "inlay_style": "mixed",
        "inlay_mixed": ["cross", "ankh", "dot"],
        "inlay_first_fret": True,
    }
    template = marker_template({"prototype": prototype}, 1, kind)[kind]
    values = import_marker({"prototype": prototype}, 1, template)["values"]

    assert values["inlay_mixed"] == [
        *("cross", "ankh", "dot") * 3,
        "cross",
        "imported_1",
    ]
