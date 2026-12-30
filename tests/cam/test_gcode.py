"""Tests for the G-code writer and its dialects."""

import re
from dataclasses import replace

import pytest

from cncguitarwizard.cam import (
    POST_PROCESSOR_LABELS,
    GCodeWriter,
    GRBLWriter,
    MachiningParameters,
    Setup,
    Toolpath,
    program_stem,
)
from cncguitarwizard.cam.exceptions import ToolpathError
from cncguitarwizard.cam.gcode import COMMENT_WIDTH, REVIEW_REQUIRED_NOTE
from cncguitarwizard.cam.toolpath import Move, PathBuilder


def make_setup() -> Setup:
    builder = PathBuilder(
        "Square", safe_height=5.0, feed_rate=1000.0, plunge_rate=300.0
    )
    builder.rapid_to(0.0, 0.0)
    builder.plunge_to(-2.0)
    builder.cut_to(10.0, 0.0)
    builder.cut_to(10.0, 10.0)
    builder.cut_to(0.0, 10.0)
    builder.cut_to(0.0, 0.0)
    return Setup("Test", "Test setup (square)", (builder.build(),), ("Note one",))


def test_writer_emits_a_grbl_program_with_header_and_footer() -> None:
    source = GRBLWriter().render(make_setup(), MachiningParameters())
    lines = source.splitlines()

    # The review note is long: it is wrapped over two comment lines.
    assert " ".join(line[1:-1] for line in lines[1:3]) == REVIEW_REQUIRED_NOTE
    assert lines[3] == "(Setup: Test setup [square])"
    assert "(Note one)" in lines
    assert "G21" in lines and "G90" in lines and "G17" in lines
    assert "M3 S10000" in lines
    # Every program starts and ends parked over index pin 1.
    assert lines.index("G0 X0.000 Y0.000") < lines.index("M3 S10000")
    assert lines[-5:] == [
        "M5",
        "G0 Z5.000",
        "(Return over index pin 1)",
        "G0 X0.000 Y0.000",
        "M2",
    ]
    assert "(-- Square --)" in lines


def test_writer_omits_unchanged_words_and_repeats_feed_only_on_change() -> None:
    source = GRBLWriter().render(make_setup(), MachiningParameters())
    body = source.split("(-- Square --)")[1].split("\nM5")[0].splitlines()[1:]

    # The rapid to (0, 0) at the safe height is where the program already
    # is, so nothing is written for it.
    assert body[0] == "G1 Z-2.000 F300"
    assert body[1] == "G1 X10.000 F1000"
    assert body[2] == "G1 Y10.000"
    assert body[-1] == "G0 Z5.000"
    assert all(re.fullmatch(r"G[01]( [XYZF]-?\d+(\.\d{3})?)+", line) for line in body)


def test_writer_visits_reference_points_before_starting_the_spindle() -> None:
    setup = make_setup()
    with_reference = Setup(
        setup.name, setup.description, setup.toolpaths, setup.notes, ((426.0, 0.0),)
    )
    lines = GRBLWriter().render(with_reference, MachiningParameters()).splitlines()
    start = lines.index("G0 X0.000 Y0.000")

    assert lines[start + 1 : start + 5] == [
        "(Check dowel 2)",
        "G0 X426.000 Y0.000",
        "(Back over index pin 1)",
        "G0 X0.000 Y0.000",
    ]
    assert lines[start + 5] == "M3 S10000"


def test_a_work_zero_off_the_dowels_has_every_dowel_checked() -> None:
    # A scarf neck's zero is its break line: dowel 1 is checked too.
    setup = replace(
        make_setup(),
        reference_points=((7.0, 46.0), (7.0, -46.0)),
        work_zero="X/Y on the break line at the blank's centreline, Z on the face",
    )
    lines = GRBLWriter().render(setup, MachiningParameters()).splitlines()
    start = lines.index("G0 X0.000 Y0.000")

    assert (
        "(Work zero: X/Y on the break line at the blank's centreline, Z on the face)"
        in lines
    )
    assert lines[start + 1 : start + 7] == [
        "(Check dowel 1)",
        "G0 X7.000 Y46.000",
        "(Check dowel 2)",
        "G0 X7.000 Y-46.000",
        "(Back over the work zero)",
        "G0 X0.000 Y0.000",
    ]


def test_writer_dips_over_where_the_cuts_begin_and_end() -> None:
    setup = replace(make_setup(), reference_points=((426.0, 0.0),))
    machining = MachiningParameters(cut_ends_dip_height=2.0)
    lines = GCodeWriter.for_parameters(machining).render(setup, machining)
    rows = lines.splitlines()
    start = rows.index("G0 X0.000 Y0.000")

    # The square is cut from X 0 to X 10: the cutter dips to 2 mm over
    # the stock at each end, then runs on to dowel 2.
    assert rows[start + 1 : start + 10] == [
        "(The cuts begin here)",
        "G0 X0.000 Y0.000",
        "G0 Z2.000",
        "G0 Z5.000",
        "(The cuts end here)",
        "G0 X10.000 Y0.000",
        "G0 Z2.000",
        "G0 Z5.000",
        "(Check dowel 2)",
    ]


def test_the_dips_follow_a_turned_blank_at_the_lift_feed() -> None:
    # Dowel 2 at (300, 400): the line runs 3:4, and the square's far corner
    # (10, 10) is the furthest along it, 14 mm from pin 1.
    setup = replace(make_setup(), reference_points=((300.0, 400.0),))
    writer = GCodeWriter(z_lift_rate=600.0, cut_ends_dip_height=2.0)
    rows = writer.render(setup, MachiningParameters()).splitlines()
    end = rows.index("(The cuts end here)")

    # F600 is already in force from the program's first lift.
    assert rows[end + 1 : end + 4] == [
        "G0 X8.400 Y11.200",
        "G1 Z2.000",
        "G1 Z5.000",
    ]


def test_the_dips_run_toward_a_dowel_behind_pin_1() -> None:
    # Toward dowel 2 at X -426 the square's cuts begin at X 10; the Y of
    # the line is written 0, never -0.
    setup = replace(make_setup(), reference_points=((-426.0, 0.0),))
    lines = GCodeWriter(cut_ends_dip_height=2.0).render(setup, MachiningParameters())
    rows = lines.splitlines()

    assert rows[rows.index("(The cuts begin here)") + 1] == "G0 X10.000 Y0.000"
    assert rows[rows.index("(The cuts end here)") + 1] == "G0 X0.000 Y0.000"
    assert "-0.000" not in lines


def test_no_dips_without_dowels_to_check_or_when_unset() -> None:
    dips = GCodeWriter(cut_ends_dip_height=2.0).render(
        make_setup(), MachiningParameters()
    )
    assert "The cuts begin here" not in dips
    with_dowel = replace(make_setup(), reference_points=((426.0, 0.0),))
    assert "The cuts begin here" not in GRBLWriter().render(
        with_dowel, MachiningParameters()
    )


@pytest.mark.parametrize("height", [-1.0, 5.0, 6.0])
def test_a_dip_must_stay_above_the_stock_and_below_the_safe_height(
    height: float,
) -> None:
    with pytest.raises(ToolpathError, match="cut_ends_dip_height"):
        MachiningParameters(safe_height=5.0, cut_ends_dip_height=height)


def test_setup_lengths_and_time_estimate() -> None:
    setup = make_setup()
    parameters = MachiningParameters(rapid_rate=3000.0)

    # The plunge starts at the 5 mm safe height: 7 mm down, 40 mm around,
    # and a 7 mm rapid back up.
    assert setup.cutting_length() == 47.0
    assert setup.rapid_length() == 7.0
    minutes = setup.estimated_minutes(parameters)
    assert minutes == (7.0 / 300.0) + (40.0 / 1000.0) + (7.0 / 3000.0)


def test_path_builder_never_rapids_below_the_safe_height() -> None:
    builder = PathBuilder("P", safe_height=5.0, feed_rate=1000.0, plunge_rate=300.0)
    builder.rapid_to(1.0, 1.0)
    builder.plunge_to(-4.0)
    builder.rapid_to(20.0, 20.0)
    path = builder.build()

    rapids = [move for move in path.moves if move.rapid]
    assert all(move.z >= 5.0 for move in rapids)
    assert path.moves[2] == Move(1.0, 1.0, 5.0, True)


def test_empty_toolpath_lengths_are_zero() -> None:
    path = Toolpath("Empty", ())

    assert path.cutting_length() == 0.0
    assert path.rapid_length() == 0.0
    assert path.deepest_z() == 0.0


def test_preview_draws_each_cut_as_a_tool_wide_band() -> None:
    from cncguitarwizard.cam import MachiningParameters, render_setup_svg
    from cncguitarwizard.cam.operations import pocket
    from cncguitarwizard.geometry.primitives import Point2D

    parameters = MachiningParameters()
    square = [
        Point2D(0.0, 0.0),
        Point2D(40.0, 0.0),
        Point2D(40.0, 40.0),
        Point2D(0.0, 40.0),
    ]
    setup = Setup("Test", "test", (pocket("Pocket", square, 5.0, parameters),))

    svg = render_setup_svg(setup, square, parameters.tool_diameter)

    assert 'stroke-width="6.00" stroke-opacity="0.25"' in svg
    assert "Shaded bands show the 6 mm tool width" in svg
    assert 'stroke-width="6.00"' not in render_setup_svg(setup, square)


def test_a_ball_noses_passes_are_drawn_as_wide_as_they_cut() -> None:
    from cncguitarwizard.cam import MachiningParameters, render_setup_svg
    from cncguitarwizard.geometry.primitives import Point2D

    ball = MachiningParameters(tool_tip="ball")
    passes = Toolpath(
        "Passes",
        (
            Move(0.0, 0.0, -1.0, rapid=False, feed=800.0),
            Move(20.0, 0.0, -1.0, rapid=False, feed=800.0),
            Move(20.0, 1.0, -2.0, rapid=False, feed=800.0),
            Move(0.0, 1.0, -2.0, rapid=False, feed=800.0),
        ),
    )
    square = [Point2D(0, 0), Point2D(20, 0), Point2D(20, 20), Point2D(0, 20)]

    svg = render_setup_svg(Setup("Test", "test", (passes,), tool=ball), square)

    # Not the 6 mm of the tool, round at every pass's end: that drew a
    # smooth joint in wrinkles.
    assert 'stroke-width="6.00"' not in svg and "stroke-opacity" not in svg
    assert 'stroke-width="1"/>' in svg
    assert "it cuts with its tip" in svg


def test_a_small_parts_preview_is_wide_enough_for_its_title() -> None:
    import re

    from cncguitarwizard.cam import render_setup_svg
    from cncguitarwizard.geometry.primitives import Point2D

    square = [Point2D(0, 0), Point2D(10, 0), Point2D(10, 10), Point2D(0, 10)]
    title = "A long title for a part ten millimetres across, cut from sheet"
    svg = render_setup_svg(Setup("Small", title, ()), square, 1.0)
    match = re.search(r'viewBox="0 0 ([\d.]+) ', svg)
    assert match is not None
    # 20 mm in, then 6 mm letters about 0.55 of their size wide; the part
    # itself would take only 50 mm.
    assert float(match.group(1)) >= 20.0 + 0.55 * 6.0 * len(title) - 0.01
    big = [Point2D(0, 0), Point2D(400, 0), Point2D(400, 10), Point2D(0, 10)]
    svg = render_setup_svg(Setup("Big", title, ()), big, 1.0)
    assert 'viewBox="0 0 440.00 ' in svg


def test_writer_names_a_setups_own_work_zero() -> None:
    setup = make_setup()
    own_zero = Setup(
        setup.name,
        setup.description,
        setup.toolpaths,
        work_zero="the centre of the cover, Z at the sheet top",
    )
    lines = GRBLWriter().render(own_zero, MachiningParameters()).splitlines()

    assert "(Work zero: the centre of the cover, Z at the sheet top)" in lines
    assert "(Start over the work zero - check it here)" in lines
    assert lines[-3] == "(Return over the work zero)"
    assert not any("index pin" in line for line in lines)


def moves(source: str) -> list[str]:
    """Return the program's G0/G1 lines, which every dialect shares."""
    return [line for line in source.splitlines() if re.match(r"G[01] ", line)]


def test_every_dialect_writes_the_same_moves() -> None:
    setup, parameters = make_setup(), MachiningParameters()
    grbl = GCodeWriter().render(setup, parameters)
    # KOSY writes two decimals and nccad's own feed units (see below).
    for dialect in (d for d in POST_PROCESSOR_LABELS if d != "kosy"):
        source = GCodeWriter(dialect).render(setup, parameters)
        assert moves(source) == moves(grbl), dialect


def test_the_default_writer_is_grbl() -> None:
    setup, parameters = make_setup(), MachiningParameters()

    assert GRBLWriter is GCodeWriter
    assert GCodeWriter().render(setup, parameters) == GCodeWriter("grbl").render(
        setup, parameters
    )
    assert "G4" not in GCodeWriter().render(setup, parameters)


def test_marlin_uses_semicolon_comments_and_no_end_code() -> None:
    lines = (
        GCodeWriter("marlin").render(make_setup(), MachiningParameters()).splitlines()
    )

    # A ; comment runs to the end of the line: brackets need no escaping.
    assert "; Setup: Test setup (square)" in lines
    assert not any(line.startswith("(") for line in lines)
    assert "G17" not in lines and "G94" not in lines
    assert lines[-1] == "G0 X0.000 Y0.000"


def test_fanuc_wraps_the_program_and_changes_the_tool() -> None:
    lines = (
        GCodeWriter("fanuc").render(make_setup(), MachiningParameters()).splitlines()
    )

    assert lines[0] == "%" and lines[-1] == "%"
    assert lines[1] == "O1000 (CNCGUITARWIZARD TEST)"
    assert "(SETUP: TEST SETUP [SQUARE])" in lines
    assert lines.index("T1 M6") < lines.index("S10000 M3")
    assert lines[-2] == "M30"


def test_the_spindle_dwell_is_written_in_each_dialects_units() -> None:
    parameters = MachiningParameters(spindle_dwell=2.5)
    expected = {
        "grbl": "G4 P2.500",
        "linuxcnc": "G4 P2.500",
        "mach3": "G4 P2500",
        "marlin": "G4 P2500",
        "fanuc": "G4 X2.500",
    }
    for dialect, dwell in expected.items():
        writer = GCodeWriter.for_parameters(replace(parameters, post_processor=dialect))
        lines = writer.render(make_setup(), parameters).splitlines()
        spindle = next(i for i, line in enumerate(lines) if "M3" in line)
        assert lines[spindle + 1] == dwell, dialect


def make_two_pocket_setup() -> Setup:
    builder = PathBuilder("Two", safe_height=5.0, feed_rate=1000.0, plunge_rate=300.0)
    builder.rapid_to(0.0, 0.0)
    builder.plunge_to(-2.0)
    builder.cut_to(10.0, 0.0)
    builder.rapid_to(20.0, 0.0)
    builder.rapid_down_to(-2.0)
    builder.plunge_to(-4.0)
    builder.cut_to(30.0, 0.0)
    return Setup("Two", "Two pockets", (builder.build(),))


def test_a_z_lift_speed_feeds_every_move_straight_up_or_down() -> None:
    parameters = MachiningParameters(z_lift_rate=600.0)
    writer = GCodeWriter.for_parameters(parameters)
    lines = writer.render(make_two_pocket_setup(), parameters).splitlines()
    body = lines[lines.index("(-- Two --)") + 1 : lines.index("M5")]

    assert " ".join(line[1:-1] for line in lines[4:6]) == (
        "Tool: 6.000 mm end mill, S10000, F1000, plunge F300, "
        "step-down 3.000 mm, Z lifts F600"
    )
    # The program's first move up to the safe height is fed too.
    assert lines[lines.index("G0 X0.000 Y0.000") - 2] == "G1 Z5.000 F600"
    assert body == [
        "G1 Z-2.000 F300",
        "G1 X10.000 F1000",
        "G1 Z5.000 F600",
        # Only the move across at the safe height is still a rapid.
        "G0 X20.000",
        "G1 Z-1.000",
        "G1 Z-4.000 F300",
        "G1 X30.000 F1000",
        "G1 Z5.000 F600",
    ]
    assert lines[lines.index("M5") + 1] == "G1 Z5.000"
    assert not any(line.startswith("G0 Z") for line in lines)


def test_without_a_z_lift_speed_the_lifts_are_rapids() -> None:
    parameters = MachiningParameters()
    lines = GRBLWriter().render(make_two_pocket_setup(), parameters).splitlines()

    assert [line for line in lines if line.startswith("G0 Z")] == [
        "G0 Z5.000",
        "G0 Z5.000",
        "G0 Z-1.000",
        "G0 Z5.000",
        "G0 Z5.000",
    ]
    assert not any("Z lifts" in line for line in lines)


def test_kosy_writes_the_z_lift_speed_in_nccads_units() -> None:
    parameters = MachiningParameters(z_lift_rate=600.0, post_processor="kosy")
    writer = GCodeWriter.for_parameters(parameters)
    lines = writer.render(make_two_pocket_setup(), parameters).splitlines()

    assert "G1 Z5.00 F100.0" in lines
    assert "G1 Z-1.00" in lines


def test_the_time_estimate_counts_the_lifts_at_their_speed() -> None:
    setup = make_two_pocket_setup()
    rapids = MachiningParameters(rapid_rate=3000.0)
    lifts = MachiningParameters(rapid_rate=3000.0, z_lift_rate=600.0)

    # 32 mm of rapids: 22 mm of them up and down, 10 mm across.
    assert setup.rapid_length() == 32.0
    difference = setup.estimated_minutes(lifts) - setup.estimated_minutes(rapids)
    assert difference == pytest.approx(22.0 / 600.0 - 22.0 / 3000.0)


def test_a_parts_own_tool_has_its_lifts_timed_at_the_forms_speed() -> None:
    # A neck's or a fretboard's tool is its own, without the form's lift
    # speed; the writer feeds its lifts at the form's all the same.
    setup = replace(make_two_pocket_setup(), tool=MachiningParameters())
    lifts = MachiningParameters(z_lift_rate=600.0)

    assert setup.estimated_minutes(lifts) == pytest.approx(
        replace(setup, tool=lifts).estimated_minutes(lifts)
    )


def test_a_negative_z_lift_speed_is_rejected() -> None:
    with pytest.raises(ToolpathError, match="z_lift_rate"):
        MachiningParameters(z_lift_rate=-1.0)


def test_an_unknown_post_processor_is_rejected() -> None:
    with pytest.raises(ToolpathError, match="post_processor"):
        MachiningParameters(post_processor="haas")  # type: ignore[arg-type]


def test_kosy_writes_a_knc_program_in_nccads_units() -> None:
    writer = GCodeWriter("kosy")
    lines = writer.render(make_setup(), MachiningParameters()).splitlines()

    assert writer.extension == ".knc" and GCodeWriter().extension == ".nc"
    assert lines[:2] == ["_", "_"]
    assert "; Setup: Test setup (square)" in lines
    assert "G90" in lines and "G21" not in lines
    # Relay 6 switches the spindle; nccad takes no spindle speed.
    assert lines.index("M10 O6.1") < lines.index("M10 O6.0")
    assert not any(line.startswith("M3") for line in lines)
    body = [line for line in lines if re.match(r"G[01] ", line)]
    # Two decimals, and feeds in nccad's units: mm/min / 6.
    assert "G1 Z-2.00 F50.0" in body
    assert "G1 X10.00 F166.7" in body
    assert lines[-1] == "G99"


def test_kosy_caps_feeds_at_ncads_fastest_and_says_so() -> None:
    parameters = MachiningParameters(
        feed_rate=1800.0, spindle_dwell=2.0, post_processor="kosy"
    )
    builder = PathBuilder("Fast", safe_height=5.0, feed_rate=1800.0, plunge_rate=300.0)
    builder.rapid_to(0.0, 0.0)
    builder.plunge_to(-1.0)
    builder.cut_to(20.0, 0.0)
    setup = Setup("Fast", "Fast cut", (builder.build(),))
    writer = GCodeWriter.for_parameters(parameters)
    lines = writer.render(setup, parameters).splitlines()

    assert "; Feeds over 1200 mm/min are cut at nccad's F200" in lines
    assert any(line.endswith("F200.0") for line in lines)
    # The dwell counts 1/18 s.
    assert lines[lines.index("M10 O6.1") + 1] == "M30 P36"


def test_a_preview_says_how_deep_its_colours_cut() -> None:
    from cncguitarwizard.cam import render_setup_svg
    from cncguitarwizard.geometry.primitives import Point2D

    square = [Point2D(0, 0), Point2D(10, 0), Point2D(10, 10), Point2D(0, 10)]
    svg = render_setup_svg(make_setup(), square, 1.0)

    # The bar runs from the surface's blue to the deepest cut's red.
    assert 'stop-color="rgb(40,60,220)"' in svg
    assert 'stop-color="rgb(240,60,40)"' in svg
    assert ">0 mm</text>" in svg
    assert ">−2.0 mm</text>" in svg
    assert ">cut depth</text>" in svg
    assert 'text-anchor="end"' in svg
    # Wide enough for it under a small part, and none without cuts.
    match = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)', svg)
    assert match is not None and float(match.group(1)) >= 20.0 + 72.0 - 0.01
    empty = render_setup_svg(Setup("Empty", "e", ()), square, 1.0)
    assert "cut depth" not in empty
    # In room of its own under the part: the plot is that much taller.
    plain = re.search(r'viewBox="0 0 [\d.]+ ([\d.]+)', empty)
    assert plain is not None and float(match.group(2)) == pytest.approx(
        float(plain.group(1)) + 8.0
    )
    # Drawn larger on a large part, to read at the size it is shown.
    big = [Point2D(0, 0), Point2D(400, 0), Point2D(400, 10), Point2D(0, 10)]
    assert 'font-size="8.8"' in render_setup_svg(make_setup(), big, 1.0)


def test_a_preview_names_each_toolpath_under_the_pointer() -> None:
    import xml.dom.minidom

    from cncguitarwizard.cam import render_setup_svg
    from cncguitarwizard.geometry.primitives import Point2D

    square = [Point2D(0, 0), Point2D(10, 0), Point2D(10, 10), Point2D(0, 10)]
    setup = make_setup()
    two = replace(
        setup, toolpaths=(*setup.toolpaths, replace(setup.toolpaths[0], name="A & B"))
    )
    svg = render_setup_svg(two, square, 1.0)

    groups = xml.dom.minidom.parseString(svg).getElementsByTagName("g")
    names = [group.getElementsByTagName("title")[0].firstChild.data for group in groups]
    assert names == ["Square", "A & B"]
    # Every cut and rapid of a toolpath lies in its group.
    for group in groups:
        assert group.getElementsByTagName("path")


def test_a_program_is_named_for_its_tool() -> None:
    setup = make_setup()
    flat = MachiningParameters()

    assert program_stem(setup, flat) == "Test_6mm_flathead"
    assert (
        program_stem(setup, replace(flat, tool_diameter=3.175, tool_tip="ball"))
        == "Test_3.175mm_ballnose"
    )
    # A V-bit by its angle, its width at full depth said in the header.
    vee = replace(flat, tool_tip="vee", engraving_tool_angle=90.0)
    assert program_stem(setup, vee) == "Test_90deg_vbit"
    # A setup's own tool before the parameters'.
    own = replace(setup, tool=replace(flat, tool_diameter=0.6))
    assert program_stem(own, flat) == "Test_0.6mm_flathead"


@pytest.mark.parametrize("dialect", list(POST_PROCESSOR_LABELS))
def test_a_long_note_is_wrapped_to_fit_grbls_receive_buffer(dialect: str) -> None:
    # A sender that counts characters (OpenBuilds CONTROL) never sends a
    # line longer than GRBL's 128-byte buffer: the program stalls there.
    note = " ".join(["A long note, wrapped over comment lines"] * 6)
    setup = replace(make_setup(), notes=(note,))
    parameters = MachiningParameters(post_processor=dialect)  # type: ignore[arg-type]

    lines = GCodeWriter.for_parameters(parameters).render(setup, parameters)

    assert max(len(line) for line in lines.splitlines()) <= COMMENT_WIDTH

    def words(text: str) -> str:
        return re.sub(r"[\s();]", "", text).upper()

    assert words(note) in words(lines)


@pytest.mark.parametrize("dialect", list(POST_PROCESSOR_LABELS))
def test_every_program_says_it_needs_review_before_cutting(dialect: str) -> None:
    parameters = MachiningParameters(post_processor=dialect)  # type: ignore[arg-type]
    writer = GCodeWriter.for_parameters(parameters)

    header = writer.render(make_setup(), parameters).splitlines()[:6]

    # In the dialect's own comment, ahead of the setup, tool and work zero;
    # never "ready" or "safe to cut" on the program's own word.
    assert any("REVIEW REQUIRED" in line.upper() for line in header), dialect
    assert "air-cut" in REVIEW_REQUIRED_NOTE
    assert not any("SAFE TO CUT" in line.upper() for line in header)
