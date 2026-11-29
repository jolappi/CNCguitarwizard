"""Tests for turning a part's programs a quarter to fit the machine."""

import json
from dataclasses import replace
from pathlib import Path
from typing import Literal

import pytest

from cncguitarwizard.cam import (
    GCodeWriter,
    MachineWays,
    MachiningParameters,
    Setup,
    fitted_to_machine,
    machine_ways,
    program_span,
    turned_point,
)
from cncguitarwizard.cam.exceptions import ToolpathError
from cncguitarwizard.cam.toolpath import PathBuilder, Toolpath
from cncguitarwizard.geometry.primitives import Point2D
from cncguitarwizard.presets import Prototype001Parameters
from cncguitarwizard.webapp import (
    advance_build,
    finish_build,
    leave_out_misfits,
    parameter_schema,
    start_build,
)
from cncguitarwizard.workflows import build_prototype001

OUTLINE = (Point2D(0.0, -20.0), Point2D(800.0, -20.0), Point2D(800.0, 20.0))


def long_path(length: float) -> Toolpath:
    builder = PathBuilder("Long", safe_height=5.0, feed_rate=1000.0, plunge_rate=300.0)
    builder.rapid_to(10.0, -20.0)
    builder.plunge_to(-2.0)
    builder.cut_to(length, 20.0)
    return builder.build()


def part(length: float) -> Setup:
    return Setup(
        "Part_top",
        "A long part",
        (long_path(length),),
        ("Its own note.",),
        reference_points=((length - 5.0, 0.0),),
    )


def machine(
    x: float | None, y: float | None, axis: Literal["auto", "x", "y"] = "auto"
) -> MachiningParameters:
    return replace(
        MachiningParameters(),
        machine_x_travel=x,
        machine_y_travel=y,
        machine_blank_axis=axis,
    )


def test_the_span_counts_the_work_zero_and_the_dowels() -> None:
    assert program_span([part(800.0)]) == (800.0, 40.0)


def test_without_the_machines_travel_every_part_runs_sideways() -> None:
    setup = part(800.0)

    fit = fitted_to_machine([setup], [OUTLINE], MachiningParameters())

    assert fit.setups == (setup,) and fit.outlines == (OUTLINE,)
    assert not fit.turned and fit.fits is None


def test_a_part_that_fits_along_x_stays_sideways() -> None:
    setup = part(700.0)

    fit = fitted_to_machine([setup], [OUTLINE], machine(750.0, 1000.0))

    assert fit.setups == (setup,)
    assert not fit.turned and fit.fits is True


def test_a_part_longer_than_x_but_not_y_runs_along_y() -> None:
    setup = part(800.0)

    fit = fitted_to_machine([setup], [OUTLINE], machine(750.0, 1000.0))

    (turned,) = fit.setups
    assert fit.turned and fit.fits is True
    assert fit.span == (40.0, 800.0)
    before = setup.toolpaths[0].moves
    after = turned.toolpaths[0].moves
    assert [(m.x, m.y, m.z) for m in after] == [(-m.y + 0.0, m.x, m.z) for m in before]
    assert turned.reference_points == ((0.0, 795.0),)
    assert fit.outlines[0][1] == Point2D(20.0, 800.0)
    assert turned.notes[0].startswith(
        "Turned a quarter to fit the machine's 750 x 1000"
    )
    assert turned.notes[1:] == setup.notes
    # The cutting is the same, only turned.
    assert turned.cutting_length() == setup.cutting_length()
    assert "-0.000" not in GCodeWriter().render(turned, MachiningParameters())


def test_one_travel_limits_only_its_own_axis() -> None:
    assert fitted_to_machine([part(800.0)], [OUTLINE], machine(750.0, None)).turned
    assert not fitted_to_machine([part(800.0)], [OUTLINE], machine(None, 30.0)).turned


def test_a_part_too_big_either_way_stays_sideways_and_says_so() -> None:
    setup = part(800.0)

    fit = fitted_to_machine([setup], [OUTLINE], machine(500.0, 600.0))

    assert not fit.turned and fit.fits is False
    assert fit.setups[0].toolpaths == setup.toolpaths
    assert fit.setups[0].notes[0] == (
        "Too big for the machine's 500 x 600 mm travel either way: it needs "
        "800 x 40 mm."
    )


def test_a_bass_neck_runs_along_y_on_a_750_by_1000_machine(tmp_path: Path) -> None:
    result = build_prototype001(
        tmp_path / "output",
        Prototype001Parameters.for_instrument("bass_guitar"),
        run_freecad=False,
        machining=machine(750.0, 1000.0),
    )

    report = json.loads(result.report_path.read_text(encoding="utf-8"))
    neck, body = report["stock"]["Neck"], report["stock"]["Body"]
    assert neck["machine_turned"] is True and neck["fits_machine"] is True
    assert neck["machine_span_mm"][0] < 750.0 < neck["machine_span_mm"][1]
    # The far dowel lies along the machine's Y now.
    (_, far) = neck["index_pins_machine_xy"]
    assert abs(far[0]) < 1.0 and far[1] > 750.0
    assert body["machine_turned"] is False and body["fits_machine"] is True
    top = (tmp_path / "output" / "Neck_top_6mm_flathead.nc").read_text(encoding="utf-8")
    assert "(Turned a quarter to fit the machine's 750 x 1000 mm travel" in top


def test_a_blank_set_along_y_is_turned_even_where_it_fits_sideways() -> None:
    setup = part(700.0)

    fit = fitted_to_machine([setup], [OUTLINE], machine(750.0, 1000.0, "y"))

    (turned,) = fit.setups
    assert fit.turned and fit.fits is True and fit.span == (40.0, 700.0)
    assert turned.notes[0].startswith(
        "Turned a quarter as the blank is set to lie along the machine's Y: "
        "the part runs along Y (700 mm)"
    )
    assert turned.notes[1:] == setup.notes
    # Without the machine's travel too.
    unknown = fitted_to_machine([setup], [OUTLINE], machine(None, None, "y"))
    assert unknown.turned and unknown.fits is None


def test_a_blank_set_along_x_stays_sideways_and_says_when_it_does_not_fit() -> None:
    setup = part(800.0)

    fit = fitted_to_machine([setup], [OUTLINE], machine(750.0, 1000.0, "x"))

    assert not fit.turned and fit.fits is False
    assert fit.setups[0].toolpaths == setup.toolpaths
    assert fit.setups[0].notes[0] == (
        "Too big for the machine's 750 x 1000 mm travel lying along X: it "
        "needs 800 x 40 mm."
    )
    # Set along Y on a machine too short that way, it is turned and says so.
    (turned,) = fitted_to_machine([setup], [OUTLINE], machine(750.0, 600.0, "y")).setups
    assert turned.notes[1] == (
        "Too big for the machine's 750 x 600 mm travel lying along Y: it "
        "needs 40 x 800 mm."
    )


def test_the_blanks_way_is_a_basic_machining_choice() -> None:
    with pytest.raises(ToolpathError, match="machine_blank_axis"):
        MachiningParameters(machine_blank_axis="z")  # type: ignore[arg-type]
    fields = {
        field["name"]: field
        for group in parameter_schema()["machining"]
        for field in group["fields"]
    }
    choice = fields["machine_blank_axis"]
    assert choice["advanced"] is False and choice["default"] == "auto"
    assert choice["options"] == ["auto", "x", "y"]
    assert choice["labels"]["y"].startswith("Lengthways")


def test_a_point_turns_about_the_work_zero() -> None:
    assert turned_point(800.0, 20.0, 90.0) == (-20.0, 800.0)
    assert turned_point(-5.0, 0.0, 90.0) == (0.0, -5.0)
    assert str(turned_point(0.0, 0.0, 90.0)) == "(0.0, 0.0)"
    assert turned_point(10.0, 0.0, 45.0) == pytest.approx((7.071068, 7.071068))


def test_a_part_that_fits_a_small_machine_neither_way_is_laid_diagonally() -> None:
    # A 500 mm fretboard on a 460 x 460 mm machine: square, so at 45
    # degrees, the most room either side.
    setup = part(500.0)

    fit = fitted_to_machine([setup], [OUTLINE], machine(460.0, 460.0))

    (laid,) = fit.setups
    assert fit.angle == 45.0 and fit.turned and fit.fits is True
    assert max(fit.span) <= 460.0
    assert laid.notes[0].startswith(
        "Laid diagonally to fit the machine's 460 x 460 mm travel: turned 45 "
        "degrees counter-clockwise from the machine's X"
    )
    assert laid.notes[1:] == setup.notes
    (dowel,) = laid.reference_points
    assert dowel == pytest.approx((495.0 / 2**0.5, 495.0 / 2**0.5))
    assert laid.cutting_length() == pytest.approx(setup.cutting_length())
    assert fit.outlines[0][1] == Point2D(*turned_point(800.0, -20.0, 45.0))

    # A machine a little longer along Y takes it turned further toward Y;
    # set along X or Y it is never laid diagonally.
    def angle(parameters: MachiningParameters) -> float:
        return fitted_to_machine([setup], [OUTLINE], parameters).angle

    assert 45.0 < angle(machine(460.0, 480.0)) < 90.0
    assert angle(machine(460.0, 460.0, "x")) == 0.0
    assert angle(machine(460.0, 460.0, "y")) == 90.0


def test_on_a_460_machine_the_fretboard_is_laid_diagonally_and_misfits_left_out(
    tmp_path: Path,
) -> None:
    # As the web app builds: stage by stage, asked once it has checked how
    # every part fits what to do with those too big for the machine.
    started = start_build(
        {"machining": {"machine_x_travel": 460.0, "machine_y_travel": 460.0}},
        str(tmp_path / "output"),
    )
    assert "Checking what fits the machine" in started["stages"]
    asked = []
    misfits: dict[str, list[float]] = {}
    while True:
        step = advance_build()
        if step["misfits"]:
            asked.append(step["next"])
            misfits = {item["part"]: item["needs_mm"] for item in step["misfits"]}
            assert set(misfits) == {"Body", "Neck"}
            assert misfits["Neck"][0] > 600.0
            assert leave_out_misfits() == {"left_out": ["Body", "Neck"]}
        if step["done"]:
            break
    # Once, before the neck's slow back is planned.
    assert asked == ["Planning the neck toolpaths"]
    result = finish_build()

    report = result["report"]
    board = report["stock"]["Fretboard"]
    assert board["machine_angle_deg"] == 45.0 and board["fits_machine"] is True
    assert not board["left_out"]
    # Its far dowel lies on the diagonal.
    (_, far) = board["index_pins_machine_xy"]
    assert far[0] == pytest.approx(far[1], abs=0.01) and far[0] > 300.0
    assert board["machine_ways"]["diagonal_deg"] == 45.0
    assert board["machine_ways"]["needs_mm"][0] > 460.0
    # The neck is too long for it any way: left out, it has no programs,
    # but its blank and how it fits are still told.
    neck = report["stock"]["Neck"]
    assert neck["left_out"] and neck["fits_machine"] is False
    # Checked on a coarse grid, it needs just what its programs do.
    assert misfits["Neck"] == neck["machine_ways"]["needs_mm"]
    assert neck["machine_ways"] == {
        "needs_mm": neck["machine_span_mm"],
        "sideways": False,
        "lengthways": False,
        "diagonal_deg": None,
    }
    programs = {info["part"] for info in report["gcode"].values()}
    assert "Neck" not in programs and "Body" not in programs
    assert "Fretboard" in programs
    assert not [name for name in result["files"] if name.startswith(("Neck_", "Body_"))]
    # The 3D model's script keeps every part.
    assert "Prototype001_freecad.py" in result["files"]


def test_a_build_on_an_unlimited_machine_asks_nothing(tmp_path: Path) -> None:
    started = start_build({}, str(tmp_path / "output"))
    assert "Checking what fits the machine" not in started["stages"]
    misfits = []
    while not (step := advance_build())["done"]:
        misfits += step["misfits"]
    assert misfits == []
    assert leave_out_misfits() == {"left_out": []}


@pytest.mark.parametrize(
    ("length", "travel", "ways", "best"),
    [
        (700.0, (750.0, 1000.0), (True, True, None), 0.0),
        (800.0, (750.0, 1000.0), (False, True, None), 90.0),
        (500.0, (460.0, 460.0), (False, False, 45.0), 45.0),
        (800.0, (500.0, 600.0), (False, False, None), None),
        (800.0, (None, None), (None, None, None), 0.0),
    ],
)
def test_the_ways_a_part_fits_and_the_best_of_them(
    length: float,
    travel: tuple[float | None, float | None],
    ways: tuple[bool | None, bool | None, float | None],
    best: float | None,
) -> None:
    found = machine_ways([part(length)], machine(*travel))

    assert found == MachineWays((length, 40.0), *ways)
    assert found.best == best
    # Whichever way the blank is set to lie, the advice stays the same.
    for axis in ("auto", "x", "y"):
        fit = fitted_to_machine([part(length)], [OUTLINE], machine(*travel, axis))
        assert fit.ways == found


def test_the_site_names_the_machining_area_and_says_what_fits() -> None:
    site = Path(__file__).resolve().parents[2] / "site"
    script = (site / "app.js").read_text(encoding="utf-8")
    assert 'machine_x_travel: "Machining area X",' in script
    assert '"∞ no limit"' in script
    assert "rows.push([`Machine fit (${area} mm)`" in script
    # The area and the blanks' way under the instrument, as copies of the
    # form's fields.
    assert (
        '"machining.machine_x_travel", "machining.machine_y_travel", '
        '"machining.machine_blank_axis",'
    ) in script
    page = (site / "index.html").read_text(encoding="utf-8")
    assert '<div id="machine-options" class="machine-options"></div>' in page
    desktop = (site / "desktop.js").read_text(encoding="utf-8")
    assert '"machine-options": ["design", "Instrument"],' in desktop
