"""Tests for the truss rod's route drawn by itself."""

import re
from dataclasses import replace

import pytest

from cncguitarwizard.presets import Prototype001Parameters
from cncguitarwizard.render.svg import render_truss_rod_svg
from cncguitarwizard.webapp import setting_variation, setting_views

FLAT = {"headstock_angle": 0.0}


def drawn(**values: object) -> str:
    return render_truss_rod_svg(
        replace(Prototype001Parameters(), **values).build()  # type: ignore[arg-type]
    )


def shape(svg: str, name: str) -> list[tuple[float, float]]:
    """Return the corners of the one part of that name."""
    (points,) = re.findall(rf'points="([^"]*)"[^>]*><title>{name}</title>', svg)
    return [
        (float(x), float(y))
        for x, y in (corner.split(",") for corner in points.split())
    ]


def size(svg: str, name: str) -> tuple[float, float]:
    """Return how far across and down the drawing a part reaches."""
    xs, ys = zip(*shape(svg, name), strict=True)
    return max(xs) - min(xs), max(ys) - min(ys)


def test_the_route_is_drawn_from_above_from_the_side_and_enlarged() -> None:
    svg = drawn()
    for part in ("channel", "step", "pocket", "sleeve hole", "access", "spoke wheel"):
        for view in ("", ", from the side"):
            assert f"<title>Truss rod {part}{view}</title>" in svg
    # The end it is adjusted at, enlarged: the wheel 15 mm across and 6 mm
    # long, to the same scale from above and from the side.
    long, across = size(svg, "Truss rod spoke wheel, enlarged")
    assert across / long == pytest.approx(15.0 / 6.0, abs=0.02)
    assert size(svg, "Truss rod spoke wheel, from the side, enlarged") == (
        pytest.approx((long, across), abs=0.2)
    )
    sleeve, _ = size(svg, "Truss rod sleeve, enlarged")
    assert sleeve / long == pytest.approx(12.0 / 6.0, abs=0.02)
    assert ">12 mm</text>" in svg and ">6 mm</text>" in svg


def test_a_wheel_in_the_fretboards_end_is_drawn_in_its_recess() -> None:
    svg = drawn(truss_rod_spoke_wheel="fretboard_end")
    assert "opening 17 mm wide, 8 long, 15.5 deep" in svg
    assert "Truss rod access" not in svg
    recess = shape(svg, "Truss rod spoke wheel recess, from the side, enlarged")
    wheel = shape(svg, "Truss rod spoke wheel, from the side, enlarged")
    # Open above the wheel, through the fretboard; the wheel clear of it.
    assert min(y for _, y in recess) < min(y for _, y in wheel) - 10.0
    assert min(x for x, _ in recess) < min(x for x, _ in wheel)
    assert max(x for x, _ in recess) > max(x for x, _ in wheel)


def test_a_wheel_between_the_last_two_frets_has_wood_behind_it() -> None:
    svg = drawn(truss_rod_spoke_wheel="between_frets")
    assert "opening 18 mm wide, 7 long, 15.5 deep" in svg
    recess = shape(svg, "Truss rod spoke wheel recess, enlarged")
    # Both views end 4 mm past the neck's end, which is 5 mm behind it.
    wheel = shape(svg, "Truss rod spoke wheel, enlarged")
    scale = (max(x for x, _ in wheel) - min(x for x, _ in wheel)) / 6.0
    assert max(x for x, _ in recess) < 500.0 - 8.0 * scale


@pytest.mark.parametrize(
    ("values", "there", "missing"),
    [
        ({"truss_rod_adjustment": "headstock"}, "adjuster trough", "spoke wheel"),
        (
            {
                "truss_rod_adjustment": "headstock",
                "truss_rod_spoke_wheel": "yes",
                **FLAT,
            },
            "spoke wheel",
            "access",
        ),
        ({"truss_rod_spoke_wheel": "no"}, "pocket", "access"),
        ({"truss_rod_profile": "low_profile"}, "channel", "pocket"),
        ({"truss_rod_install": "back", **FLAT}, "plug", "sleeve hole"),
        (
            {
                "truss_rod_install": "back",
                "truss_rod_adjustment": "headstock",
                **FLAT,
            },
            "nut",
            "plug",
        ),
        ({"neck_joint": "neck_through"}, "spoke wheel", "plug"),
        ({"fret_slant_angle": 6.0}, "spoke wheel", "plug"),
    ],
)
def test_every_kind_of_rod_is_drawn(
    values: dict[str, object], there: str, missing: str
) -> None:
    svg = drawn(**values)
    assert f"<title>Truss rod {there}</title>" in svg
    assert f"<title>Truss rod {missing}" not in svg
    assert "nan" not in svg
    # Nothing enlarged runs out of its half of the page.
    for name in set(re.findall(r"<title>(Truss rod [^<]*enlarged)</title>", svg)):
        xs = [x for x, _ in shape(svg, name)]
        low, high = (500.0, 1000.0) if "from the side" in name else (0.0, 500.0)
        assert low <= min(xs) < max(xs) <= high, name


@pytest.mark.parametrize(
    ("setting", "part"),
    [
        ("truss_rod_depth", "Truss rod channel, from the side"),
        ("truss_rod_pocket_depth", "Truss rod pocket, from the side"),
        ("truss_rod_sleeve_length", "Truss rod sleeve hole, enlarged"),
        ("truss_rod_nut_diameter", "Truss rod spoke wheel, enlarged"),
        ("truss_rod_spoke_wheel", "Truss rod access, enlarged"),
    ],
)
def test_a_truss_rod_settings_picture_shows_what_it_moves(
    setting: str, part: str
) -> None:
    # The depths did not show at all from the front of the whole guitar.
    changed = setting_variation({"prototype": {}}, setting)
    assert "view" in changed
    assert f"<title>{part}</title>" in setting_views({"prototype": {}})["truss_rod"]
