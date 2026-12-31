"""Tests for a neck stopped by its pickup's frame, the neck pocket run on
into the pickup's route (``body_neck_pickup_against_neck``)."""

from dataclasses import replace

import pytest

from cncguitarwizard.backends.freecad import FreeCADScriptExporter
from cncguitarwizard.cam import MachiningParameters
from cncguitarwizard.cam.body import plan_body_machining
from cncguitarwizard.cam.planar import offset_polygon
from cncguitarwizard.geometry.exceptions import BodyGeometryError
from cncguitarwizard.geometry.primitives import Point2D, point_in_polygon
from cncguitarwizard.presets import Prototype001Parameters
from cncguitarwizard.presets.pickup_frames import nearest_the_neck
from cncguitarwizard.presets.styles import STYLES
from cncguitarwizard.webapp import body_editor_layout

HELD = replace(Prototype001Parameters(), body_neck_pickup_against_neck=True)
# A body with room for every frame that near the neck.
AXIS = replace(
    Prototype001Parameters(
        **STYLES["music_man_axis"].prototype_values(
            STYLES["music_man_axis"].instruments[0]
        )
    ),
    body_neck_pickup_against_neck=True,
)


def neck_pickup_centre(parameters: Prototype001Parameters) -> float:
    """Return how far past the heel end the neck pickup's centre lies."""
    layout = parameters.body_layout()
    return dict(layout.pickup_centres)["neck"] - layout.heel_end


def test_a_bought_ring_sets_the_pickups_place_by_its_width() -> None:
    assert neck_pickup_centre(HELD) == pytest.approx(22.5)
    wider = replace(HELD, body_neck_pickup_ring_width=46.0)
    assert neck_pickup_centre(wider) == pytest.approx(23.0)
    # The pickup has no place or angle of its own meanwhile.
    moved = replace(HELD, body_neck_pickup_offset=40.0, body_neck_pickup_angle=5.0)
    assert moved.body_layout().neck_pickup == HELD.body_layout().neck_pickup


@pytest.mark.parametrize("style", ["ring", "horns", "hook"])
def test_a_frame_cut_here_lies_against_the_fretboards_end(style: str) -> None:
    parameters = replace(AXIS, body_pickup_frame=style)
    layout = parameters.body_layout()
    (frame,) = [f for f in layout.pickup_frames if f.position == "neck"]
    assert frame.problem is None
    edge = nearest_the_neck(frame.plate.outline, parameters.heel_width / 2.0)
    assert edge == pytest.approx(layout.heel_end, abs=0.01)


def test_a_drawn_frame_is_measured_as_drawn() -> None:
    square = tuple(
        (a, c, "corner")
        for a, c in ((-26.0, -53.0), (26.0, -53.0), (26.0, 53.0), (-26.0, 53.0))
    )
    drawn = replace(AXIS, body_pickup_frame="ring", body_neck_frame_points=square)
    assert neck_pickup_centre(drawn) == pytest.approx(26.0)


@pytest.mark.parametrize("tool", [6.0, 12.7])
def test_no_round_corner_is_left_for_the_heel_to_stand_on(tool: float) -> None:
    # A heel with sharp corners goes in whole.
    parameters = replace(HELD, heel_corner_radius=0.0)
    layout = parameters.body_layout()
    assert layout.neck_pickup is not None
    radius = tool / 2.0
    cut = [
        offset_polygon(
            offset_polygon(cavity.outline, radius, inward=True), radius, inward=False
        )
        for cavity in (layout.neck_pocket, layout.neck_pickup)
    ]
    neck = parameters.neck_outline()
    end = layout.heel_end
    for back in range(0, 80):
        x = end - 0.01 - back / 4.0
        half = neck.half_width_at(x) - 0.01
        for y in (-half, 0.0, half):
            point = Point2D(x, y)
            assert any(point_in_polygon(point, outline) for outline in cut)
    # And on into the pickup's route, no wall between.
    for ahead in range(0, 5):
        point = Point2D(end + ahead / 2.0, 0.0)
        assert any(point_in_polygon(point, outline) for outline in cut)


def test_the_pocket_runs_on_and_the_bridge_stays_as_it_was() -> None:
    before = replace(HELD, body_neck_pickup_against_neck=False).body_layout()
    after = HELD.body_layout()
    # One pocket, as wide and deep, 6.5 mm into the pickup's route.
    assert after.neck_pickup is not None
    assert after.neck_pocket.max_x == pytest.approx(after.neck_pickup.min_x + 6.5)
    assert after.neck_pocket.depth == before.neck_pocket.depth
    assert after.neck_pocket.min_x == before.neck_pocket.min_x
    assert after.neck_pocket.max_y == pytest.approx(before.neck_pocket.max_y)
    assert after.bridge_mounting == before.bridge_mounting
    assert after.bridge_pickup == before.bridge_pickup
    # Run on, it gives a heel-adjusted rod its room: no notch of its own.
    assert before.truss_rod_access is not None and after.truss_rod_access is None


def test_a_tilted_pockets_floor_runs_on_in_its_plane() -> None:
    tilted = replace(HELD, neck_angle=2.0)
    before = replace(tilted, body_neck_pickup_against_neck=False).body_layout()
    after = tilted.body_layout()
    for back in (0.0, 20.0, 50.0):
        x = after.heel_end - back
        assert after.neck_pocket.depth_at(x) == pytest.approx(
            before.neck_pocket.depth_at(x)
        )
    assert after.neck_pocket.depth < before.neck_pocket.depth


@pytest.mark.parametrize(
    "other",
    [
        {"body_pickups": "SSS"},
        {"body_pickups": "H"},
        {"neck_heel_end": "round"},
        {"neck_joint": "neck_through"},
    ],
)
def test_without_a_frame_and_a_square_end_it_does_nothing(
    other: dict[str, str],
) -> None:
    held = replace(HELD, **other)  # type: ignore[arg-type]
    free = replace(held, body_neck_pickup_against_neck=False)
    assert not held.pickup_stops_neck
    assert held.body_layout() == free.body_layout()


def test_a_heel_proud_of_the_top_past_the_board_is_what_the_frame_meets() -> None:
    proud = replace(HELD, heel_length=6.0, body_neck_pocket_depth=17.0)
    assert proud.neck_lift == pytest.approx(3.0)
    assert neck_pickup_centre(proud) == pytest.approx(22.5)
    # Flush with the top, the frame lies over the heel, against the board.
    flush = replace(HELD, heel_length=5.0)
    assert neck_pickup_centre(flush) == pytest.approx(21.5)


@pytest.mark.parametrize(
    ("change", "says"),
    [
        ({"body_neck_pickup_ring_width": 40.0}, "measure the ring"),
        ({"heel_length": 12.0}, "into the neck pickup's route"),
        ({"fret_slant_angle": 4.0, "fretboard_end": "fret"}, "square end"),
    ],
)
def test_what_cannot_hold_the_neck_says_why(
    change: dict[str, object], says: str
) -> None:
    with pytest.raises(BodyGeometryError, match=says):
        replace(HELD, **change).build()  # type: ignore[arg-type]


def test_fanned_frets_leave_the_pickup_square_against_the_neck() -> None:
    fanned = replace(HELD, bass_scale_length=660.0)
    layout = fanned.body_layout()
    assert layout.neck_pickup is not None
    assert layout.neck_pickup.min_x - layout.heel_end == pytest.approx(2.0)


def test_the_program_cuts_one_pocket_and_says_what_holds() -> None:
    geometry = HELD.build()
    top = plan_body_machining(geometry.body, MachiningParameters()).top
    # In one go: no path of its own for the part in front of the pickup.
    names = [path.name for path in top.toolpaths if "Neck pocket" in path.name]
    free = replace(HELD, body_neck_pickup_against_neck=False).build()
    assert names == [
        path.name
        for path in plan_body_machining(free.body, MachiningParameters()).top.toolpaths
        if "Neck pocket" in path.name
    ]
    assert any("sets the scale length" in note for note in top.notes)
    # The heel's corners are free whatever the cutter: no word of them.
    big = MachiningParameters(tool_diameter=12.0)
    notes = plan_body_machining(geometry.body, big).top.notes
    assert not any("would stand on them" in note for note in notes)
    # Nor corners for the small end mill to clean out there.
    cleaned = MachiningParameters(corner_cleanup="neck_pocket")
    assert plan_body_machining(geometry.body, cleaned).top_small_holes is None
    script = FreeCADScriptExporter().render_prototype001(geometry)
    assert script.count("# neck pocket cut") == 1


def test_the_editor_draws_the_bought_ring_against_the_neck() -> None:
    def ring(**values: object) -> list[list[float]] | None:
        layout = body_editor_layout(
            {"prototype": {"body_neck_pickup_against_neck": True, **values}}
        )
        names = [p["name"] for p in layout["polygons"]]
        if "Neck pickup ring" not in names:
            return None
        # The route shows through it, and it covers the pocket's end.
        at = names.index("Neck pickup ring")
        assert names.index("Neck pocket") < at
        assert at < names.index("Neck pickup route")
        points: list[list[float]] = layout["polygons"][at]["points"]
        return points

    drawn = ring()
    assert drawn is not None
    assert min(x for x, _ in drawn) == pytest.approx(0.0)
    assert max(x for x, _ in drawn) == pytest.approx(45.0)
    wider = ring(body_neck_pickup_ring_width=46.0)
    assert wider is not None
    assert min(x for x, _ in wider) == pytest.approx(0.0)
    assert max(x for x, _ in wider) == pytest.approx(46.0)
    # A frame cut here is drawn as it is, and without the option there is none.
    assert ring(body_pickup_frame="horns") is None
    assert ring(body_neck_pickup_against_neck=False) is None


def test_the_editor_draws_one_pocket_and_does_not_turn_the_pickup() -> None:
    layout = body_editor_layout({"prototype": {"body_neck_pickup_against_neck": True}})
    (drawn,) = [p for p in layout["polygons"] if p["role"] == "pocket"]
    assert drawn["name"] == "Neck pocket"
    assert max(x for x, _ in drawn["points"]) == pytest.approx(8.5)
    assert "pickup:neck" not in layout["pickups"]
    assert "pickup:bridge" in layout["pickups"]
