"""Tests for the instrument styles: a whole instrument in one choice."""

import pytest

from cncguitarwizard.cam.neck import NeckMachiningParameters, plan_neck_machining
from cncguitarwizard.presets.prototype001 import INSTRUMENT_OVERRIDES, NECK_TEMPLATES
from cncguitarwizard.presets.styles import STYLES
from cncguitarwizard.webapp import (
    load_design,
    neck_through_changes,
    parameter_schema,
    style_design,
)

OFFERED = [
    (key, instrument)
    for key, style in STYLES.items()
    for instrument in style.instruments
]


@pytest.mark.parametrize(("key", "instrument"), OFFERED)
def test_every_style_builds_for_every_instrument_it_is_offered_for(
    key: str, instrument: str
) -> None:
    design = style_design(instrument, key, "My guitar")

    # Loaded as a saved design is, it builds as it is.
    loaded = load_design(design)
    assert loaded.name == "My guitar"
    assert loaded.skipped == ()
    loaded.parameters.build()


def test_a_style_sets_its_body_neck_and_the_rest() -> None:
    loaded = load_design(style_design("electric_guitar", "les_paul"))
    parameters = loaded.parameters

    assert parameters.neck_joint == "set"
    assert parameters.body_pickups == "HH"
    assert parameters.body_bridge.kind == "tune_o_matic"
    assert parameters.inlay_style == "trapezoid"
    # The Gibson neck's headstock, drawn.
    for name, value in NECK_TEMPLATES["gibson"][1].items():
        assert getattr(parameters, name) == value
    # A Floyd Rose is set for the instrument's strings.
    seven = load_design(style_design("seven_string_guitar", "jackson_rr")).parameters
    assert seven.body_bridge.kind == "floyd_rose"
    assert seven.body_bridge.string_count == 7  # type: ignore[union-attr]


def test_a_razorback_and_a_fantomen_as_photographed() -> None:
    razorback = load_design(style_design("electric_guitar", "razorback")).parameters
    fantomen = load_design(style_design("electric_guitar", "fantomen")).parameters

    # The Razorback: a glued neck on a 24.75 in scale, its three pots
    # down the treble wing, the toggle on the treble horn, chevrons, and
    # the Dean V's two points either side of its V cut.
    assert razorback.scale_length == 628.65 and razorback.neck_joint == "set"
    assert razorback.body_controls == "rear_3"
    assert len(razorback.body_shape.rear_pots) == 3
    assert razorback.body_shape.switch_cavity_y > 0.0
    assert razorback.inlay_style == "custom" and razorback.inlay_points
    v_cut = razorback.headstock_tip_points
    assert len(v_cut) == 3 and all(point[2] == "corner" for point in v_cut)
    assert v_cut[1][0] < 0.0  # cut in, behind the points' tip line
    # The Fantomen: 25.5 in, a 35 mm body, four pots, the toggle on the
    # bass shoulder, blocks, and its posts where the photo's are.
    assert fantomen.scale_length == 647.7 and fantomen.body_thickness == 35.0
    assert fantomen.body_controls == "gibson_4"
    assert len(fantomen.body_shape.rear_pots) == 4
    assert fantomen.body_shape.switch_cavity_y < 0.0
    assert fantomen.inlay_style == "block"
    assert len(fantomen.tuner_hole_points) == 6
    geometry = fantomen.build()
    assert geometry.headstock.plan.length == 155.3


def test_a_snakebyte_as_drawn() -> None:
    parameters = load_design(style_design("electric_guitar", "snakebyte")).parameters
    geometry = parameters.build()
    body = geometry.body
    heel = parameters.body_layout().heel_end

    # The drawing's size, 24.75 in and 22 frets, glued.
    xs = [p.x for p in body.outline.points]
    ys = [p.y for p in body.outline.points]
    assert max(xs) - min(xs) == pytest.approx(566.9, abs=0.5)
    assert max(ys) - min(ys) == pytest.approx(451.9, abs=0.5)
    assert parameters.scale_length == 628.65 and parameters.neck_joint == "set"
    assert len(geometry.fret_layout.slots) == 22
    # Two pots and their toggle in the one cavity, under one cover.
    holes = {h.name: (h.center_x - heel, h.center_y) for h in body.holes}
    assert holes["Control pot 1 shaft hole"] == pytest.approx((246.0, 79.8))
    assert holes["Control pot 2 shaft hole"] == pytest.approx((303.3, 111.5))
    assert holes["Switch shaft hole"] == pytest.approx((204.6, 103.6))
    assert body.switch_cavity is None
    # Its hooked point 178 mm out, and a snake at the 12th fret alone.
    assert geometry.headstock.plan.length == pytest.approx(178.1)
    assert [m.fret_number for m in geometry.inlay_layout.markers] == [12]


def test_styles_are_offered_by_instrument_and_others_refused() -> None:
    styles = parameter_schema()["styles"]

    assert list(styles) == list(STYLES)
    assert styles["stratocaster"]["instruments"] == ["electric_guitar"]
    assert "bass_guitar" in styles["jazz_bass"]["instruments"]
    assert all(
        instrument in INSTRUMENT_OVERRIDES
        for style in styles.values()
        for instrument in style["instruments"]
    )
    assert "error" in style_design("bass_guitar", "stratocaster")
    assert "error" in style_design("electric_guitar", "no_such_style")


@pytest.mark.parametrize(("key", "instrument"), OFFERED)
def test_every_style_builds_neck_through_from_easy_mode(
    key: str, instrument: str
) -> None:
    # Easy mode's Neck-through tick: the joint and what such a neck
    # cannot keep, changed together.
    design = style_design(instrument, key)
    changes = neck_through_changes(design["prototype"])
    design["prototype"].update(changes)

    loaded = load_design(design)
    assert loaded.parameters.neck_joint == "neck_through"
    # Its neck is planned too (coarsely, to be quick): regression, a
    # headstock deeper than the body stopped the build.
    plan = plan_neck_machining(
        loaded.parameters.build(),
        NeckMachiningParameters(
            blank=loaded.machining.neck_blank, grid_spacing_x=10.0, grid_spacing_y=5.0
        ),
        loaded.machining,
    )
    assert plan.setups


def test_neck_through_changes_only_what_it_must() -> None:
    strat = style_design("electric_guitar", "stratocaster")["prototype"]
    assert neck_through_changes(strat) == {
        "neck_joint": "neck_through",
        "neck_heel_end": "square",
        "body_neck_plate": "ferrules",
    }
    # A Telecaster's vintage rod, adjusted at the heel with no spoke wheel.
    tele = style_design("electric_guitar", "telecaster")["prototype"]
    assert neck_through_changes(tele)["truss_rod_adjustment"] == "headstock"
    # Already neck-through, or the defaults (a missing setting): no more.
    rhoads = style_design("electric_guitar", "jackson_rr")["prototype"]
    assert neck_through_changes(rhoads) == {}
    assert neck_through_changes({}) == {"neck_joint": "neck_through"}
