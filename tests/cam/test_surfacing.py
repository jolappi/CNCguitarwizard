"""Tests for the drop-cutter offset grid and raster surfacing passes."""

import math

import pytest

from cncguitarwizard.cam import (
    MachiningParameters,
    build_offset_grid,
    offset_sampled_surface,
    raster_finish,
    raster_rough,
    sample_surface,
)
from cncguitarwizard.cam.surfacing import (
    LINK_CLEARANCE,
    SampledSurface,
    cut_groove,
    face_tips,
    interpolate_rows,
    keep_waste,
)
from cncguitarwizard.cam.toolpath import Move
from cncguitarwizard.geometry.primitives import Point2D


def cylinder(radius: float, crown: float):  # type: ignore[no-untyped-def]
    def surface(x: float, y: float) -> float:
        return crown - (radius - math.sqrt(max(0.0, radius * radius - y * y)))

    return surface


def cuts(moves: tuple[Move, ...]) -> list[Move]:
    return [move for move in moves if not move.rapid and move.z < 0.0]


def test_flat_tool_tip_is_the_highest_surface_point_under_the_disc() -> None:
    slope = lambda x, y: min(0.0, -0.1 * x)  # noqa: E731
    grid = build_offset_grid(slope, (0.0, 40.0), (-5.0, 5.0), MachiningParameters())

    # Descending slope: the trailing edge of the 6 mm disc sits 3 mm uphill
    # (plus half a cell of conservative sampling).
    assert grid.tip_at(20.0, 0.0) == pytest.approx(-0.1 * 16.5)
    assert grid.tip_at(0.0, 0.0) == pytest.approx(0.0)
    assert grid.floor() == pytest.approx(-0.1 * 36.5)


def test_ball_tool_never_gouges_a_cylinder() -> None:
    radius, crown = 430.0, -1.0
    surface = cylinder(radius, crown)
    ball = MachiningParameters(tool_tip="ball")
    grid = build_offset_grid(surface, (0.0, 10.0), (-30.0, 30.0), ball, spacing_y=0.5)

    # Exact drop cutter on a convex cylinder: the ball touches the surface
    # directly below its centre, so the tip sits on the surface.
    for y in (-28.0, -10.0, 0.0, 15.0, 27.5):
        assert grid.tip_at(5.0, y) >= surface(5.0, y) - 1e-9
        # Conservative cell sampling lets the tip hover a few hundredths.
        assert grid.tip_at(5.0, y) == pytest.approx(surface(5.0, y), abs=0.03)
    # And the sphere clears every finely sampled surface point.
    r = ball.tool_radius
    for y in (-27.0, 0.0, 20.0):
        centre_z = grid.tip_at(5.0, y) + r
        for dy in [step * 0.05 for step in range(-60, 61)]:
            if abs(dy) <= r:
                clearance = surface(5.0, y + dy) + math.sqrt(r * r - dy * dy)
                assert centre_z >= clearance - 0.01


@pytest.mark.parametrize("tip", ["flat", "ball"])
def test_the_offset_is_the_highest_of_the_tools_footprint_at_every_node(
    tip: str,
) -> None:
    # Rough ground, no two nodes alike, wider and then narrower than the tool.
    for x_count, y_count in ((23, 31), (3, 9)):
        heights = tuple(
            tuple(-abs(math.sin(7.3 * i + 3.1 * j)) * 5.0 for i in range(x_count))
            for j in range(y_count)
        )
        tool = MachiningParameters(tool_tip=tip)
        grid = offset_sampled_surface(
            SampledSurface(0.0, 0.0, 1.0, 0.25, heights), tool
        )

        def lift(across: int, along: int, r: float = tool.tool_radius) -> float | None:
            nearest = (max(0.0, across - 0.5), max(0.0, along * 0.25 - 0.125))
            distance = math.hypot(*nearest)
            if distance > r + 1e-9:
                return None
            ball = math.sqrt(max(0.0, r * r - distance * distance)) - r
            return ball if tip == "ball" else 0.0

        for j in range(y_count):
            for i in range(x_count):
                under = [
                    heights[b][a] + raised
                    for b in range(y_count)
                    for a in range(x_count)
                    if (raised := lift(abs(a - i), abs(b - j))) is not None
                ]
                assert grid.tips[j][i] == max(under)


def test_a_cells_highest_sample_is_kept_its_edges_taken_once() -> None:
    asked: list[float] = []

    def ridge(x: float, y: float) -> float:
        asked.append(x)
        return 0.0 if abs(x - 2.5) < 1e-6 else -1.0

    sampled = sample_surface(ridge, (0.0, 4.0), (0.0, 1.0), spacing_y=1.0)

    # On the edge between two cells, the ridge is in both.
    assert sampled.heights == ((-1.0, -1.0, 0.0, 0.0, -1.0),) * 2
    # Five cells, their centres and the six edges round them, in two rows.
    assert len(asked) == 2 * 11


def test_raster_finish_follows_the_offset_surface() -> None:
    surface = cylinder(430.0, -1.0)
    ball = MachiningParameters(tool_tip="ball")
    grid = build_offset_grid(surface, (0.0, 50.0), (-20.0, 20.0), ball)
    path = raster_finish(
        "Finish", grid, ball, x_range=(0.0, 50.0), y_range=(-20.0, 20.0), step_over=2.0
    )
    cut_moves = cuts(path.moves)

    ys = sorted({round(move.y, 3) for move in cut_moves})
    assert ys[0] == -20.0 and ys[-1] == 20.0 and len(ys) == 21
    for move in cut_moves:
        assert move.z >= grid.tip_at(move.x, move.y) - 0.003
        assert move.z <= grid.tip_at(move.x, move.y) + 0.05 or move.x in (0.0, 50.0)


def test_raster_rough_layers_never_exceed_the_step_down_or_the_surface() -> None:
    slope = lambda x, y: -0.2 * x  # noqa: E731  (0 to -10 over 50 mm)
    flat = MachiningParameters(step_down=3.0)
    grid = build_offset_grid(slope, (0.0, 50.0), (-6.0, 6.0), flat)
    path = raster_rough(
        "Rough", grid, flat, x_range=(0.0, 50.0), y_range=(-6.0, 6.0), step_over=3.0
    )
    cut_moves = cuts(path.moves)
    levels = sorted({round(move.z, 3) for move in cut_moves if move.z < -1e-6})

    assert min(levels) == pytest.approx(grid.floor(), abs=1e-6)
    for move in cut_moves:
        assert move.z >= grid.tip_at(move.x, move.y) - 1e-6
    # The first layer is a full flat pass, deeper layers only where material
    # remained below the previous one.
    first_layer = [move for move in cut_moves if abs(move.z - levels[-1]) < 1e-6]
    assert first_layer
    plunges = [
        move for move in path.moves if not move.rapid and move.feed == flat.plunge_rate
    ]
    assert all(abs(move.z) <= grid.floor() * -1 + 1e-6 for move in plunges)


def test_linked_roughing_stays_down_between_runs() -> None:
    # A dome with a flat top: every pass splits round it.
    def dome(x: float, y: float) -> float:
        return -min(8.0, max(0.0, math.hypot(x, y) - 15.0) * 0.4)

    flat = MachiningParameters(step_down=3.0)
    span = (-40.0, 40.0)
    grid = build_offset_grid(dome, span, span, flat)
    plain = raster_rough("Rough", grid, flat, x_range=span, y_range=span, step_over=2.4)
    linked = raster_rough(
        "Rough",
        grid,
        flat,
        x_range=span,
        y_range=span,
        step_over=2.4,
        link_distance=9.6,
    )

    def retracts(path) -> int:  # type: ignore[no-untyped-def]
        moves = path.moves
        return sum(1 for a, b in zip(moves, moves[1:]) if b.rapid and b.z > a.z)

    assert retracts(linked) < retracts(plain) / 10
    assert linked.rapid_length() < plain.rapid_length() / 5
    # Never into the surface, links included, and as deep as before.
    for move in cuts(linked.moves):
        assert move.z >= grid.tip_at(move.x, move.y) - 1e-6
    assert linked.deepest_z() == pytest.approx(plain.deepest_z())


def test_interpolate_rows_blends_between_stations_and_across_a_row() -> None:
    stations = [0.0, 10.0]
    rows = [([-1.0, 0.0, 1.0], [0.0, -2.0, 0.0]), ([-1.0, 0.0, 1.0], [0.0, -4.0, 0.0])]

    assert interpolate_rows(stations, rows, 5.0, 0.0) == pytest.approx(-3.0)
    assert interpolate_rows(stations, rows, 0.0, 0.5) == pytest.approx(-1.0)
    assert interpolate_rows(stations, rows, 11.0, 0.0) is None
    assert interpolate_rows(stations, rows, 5.0, 2.0) is None


def ramp_to_floor(x: float, y: float) -> float:
    """Down from the blank top to a floor 5 mm deep over the first 10 mm."""
    return -min(5.0, 0.5 * max(0.0, x))


def test_rest_roughing_cuts_only_what_a_bigger_tool_left() -> None:
    span, across = (0.0, 60.0), (-15.0, 15.0)
    small = MachiningParameters(step_down=3.0)
    big = MachiningParameters(step_down=3.0, tool_diameter=25.4)
    small_grid = build_offset_grid(ramp_to_floor, span, across, small)
    big_grid = build_offset_grid(ramp_to_floor, span, across, big)
    full = raster_rough(
        "Rough", small_grid, small, x_range=span, y_range=across, step_over=2.4
    )
    rest = raster_rough(
        "Rough",
        small_grid,
        small,
        x_range=span,
        y_range=across,
        step_over=2.4,
        stock=big_grid,
    )

    # The big cutter reaches the floor once its whole width is on it, 12.7
    # mm past the ramp's foot: from there on there is nothing left to cut.
    assert cuts(rest.moves)
    assert all(move.x < 10.0 + 12.7 + 2.0 for move in cuts(rest.moves))
    assert any(move.x > 30.0 for move in cuts(full.moves))
    assert rest.cutting_length() < full.cutting_length() / 2.0
    for move in cuts(rest.moves):
        assert move.z >= small_grid.tip_at(move.x, move.y) - 1e-6
    assert rest.deepest_z() == pytest.approx(-5.0)


def test_rest_finishing_runs_only_where_it_takes_wood_off() -> None:
    span, across = (0.0, 60.0), (-15.0, 15.0)
    flat = MachiningParameters()
    ball = MachiningParameters(tool_tip="ball")
    flat_grid = build_offset_grid(ramp_to_floor, span, across, flat)
    ball_grid = build_offset_grid(ramp_to_floor, span, across, ball)
    full = raster_finish(
        "Finish", ball_grid, ball, x_range=span, y_range=across, step_over=2.0
    )
    rest = raster_finish(
        "Finish",
        ball_grid,
        ball,
        x_range=span,
        y_range=across,
        step_over=2.0,
        rest=flat_grid,
    )

    # Only over the ramp and its foot, where the flat tool left wood the
    # ball takes; the floor, flat already, is crossed at the safe height.
    assert cuts(rest.moves)
    assert all(move.x < 10.0 + 3.0 + 2.0 for move in cuts(rest.moves))
    assert any(move.x > 30.0 for move in cuts(full.moves))
    for move in cuts(rest.moves):
        assert move.z >= ball_grid.tip_at(move.x, move.y) - 0.003
    assert rest.cutting_length() < full.cutting_length() / 3.0


def test_finishing_leaves_the_planed_faces_edge_as_roughed() -> None:
    # Regression: beside a neck's heel, its back the blank's planed face,
    # the ball rested on the face's edge, its tip below the face, and ran a
    # ring round the heel rounding off the wood the roughing left there.
    def heel(x: float, y: float) -> float:
        return 0.0 if x < 20.0 and abs(y) < 10.0 else -10.0

    ball = MachiningParameters(tool_tip="ball")
    # Every pass on a grid row: 0.75 mm steps over 0.25 mm rows.
    span, across = (-10.0, 40.0), (-21.0, 21.0)
    sampled = sample_surface(heel, span, across, spacing_y=0.25)
    grid = offset_sampled_surface(sampled, ball)

    def finish(face):  # type: ignore[no-untyped-def]
        return raster_finish(
            "Finish",
            grid,
            ball,
            x_range=span,
            y_range=across,
            step_over=0.75,
            top=0.0,
            face=face,
        )

    def on_the_edge(path) -> float:  # type: ignore[no-untyped-def]
        """Return how far a path feeds with the ball resting on the edge."""

        def resting(move: Move) -> bool:
            return -ball.tool_radius < move.z < -0.01

        moves = path.moves
        return sum(
            math.dist((a.x, a.y), (b.x, b.y))
            for a, b in zip(moves, moves[1:])
            if not b.rapid and resting(a) and resting(b)
        )

    ringed, left = finish(None), finish(face_tips(sampled, ball, 0.0))
    assert on_the_edge(ringed) > 100.0
    assert on_the_edge(left) == 0.0
    # The floor beside the heel is still finished.
    assert any(
        m.z == pytest.approx(-10.0) and 10.0 < abs(m.y) < 14.0 and m.x < 20.0
        for m in cuts(left.moves)
    )


def test_linked_rest_finishing_hops_to_the_nearest_run_in_the_cut() -> None:
    # A dome with a flat top on a flat floor: the ball finishes only the
    # fall between them, every pass split round the top.
    def dome(x: float, y: float) -> float:
        return -min(8.0, max(0.0, math.hypot(x, y) - 15.0) * 0.4)

    flat = MachiningParameters()
    ball = MachiningParameters(tool_tip="ball")
    span = (-40.0, 40.0)
    flat_grid = build_offset_grid(dome, span, span, flat)
    ball_grid = build_offset_grid(dome, span, span, ball)

    def finish(link_distance: float):  # type: ignore[no-untyped-def]
        return raster_finish(
            "Finish",
            ball_grid,
            ball,
            x_range=span,
            y_range=span,
            step_over=1.0,
            rest=flat_grid,
            link_distance=link_distance,
        )

    plain, linked = finish(0.0), finish(12.0)

    def retracts(path) -> int:  # type: ignore[no-untyped-def]
        moves = path.moves
        return sum(1 for a, b in zip(moves, moves[1:]) if b.rapid and b.z > a.z)

    assert retracts(linked) < retracts(plain) / 10
    assert linked.rapid_length() < plain.rapid_length() / 5
    # The same runs cut, links aside: every point the plain one cuts.
    cut_points = {(m.x, m.y, m.z) for m in linked.moves if not m.rapid}
    assert all(
        (m.x, m.y, m.z) in cut_points for m in plain.moves if not m.rapid and m.z < 0.0
    )
    # Never into the surface, nor along it between runs: a link rides
    # LINK_CLEARANCE over what is left (the plateau's top at 0).
    for move in cuts(linked.moves):
        assert move.z >= ball_grid.tip_at(move.x, move.y) - 0.003
    assert any(m.z == LINK_CLEARANCE for m in linked.moves if not m.rapid)

    def rubbed(path) -> float:  # type: ignore[no-untyped-def]
        """Return how far a path feeds along the surface with nothing left."""

        def idle(move: Move) -> bool:
            tip = ball_grid.tip_at(move.x, move.y)
            left = flat_grid.tip_at(move.x, move.y)
            return abs(move.z - tip) < 0.01 and left <= tip + 0.01

        moves = path.moves
        return sum(
            math.dist((a.x, a.y), (b.x, b.y))
            for a, b in zip(moves, moves[1:])
            if not b.rapid and idle(a) and idle(b)
        )

    assert rubbed(linked) <= rubbed(plain) + 1e-6


def rectangle(x: float, y: float) -> list[Point2D]:
    """Return a rectangle's outline out to ``x`` and ``y``, a point a mm."""
    corners = [(-x, -y), (x, -y), (x, y), (-x, y), (-x, -y)]
    points = []
    for (ax, ay), (bx, by) in zip(corners, corners[1:], strict=False):
        count = round(math.hypot(bx - ax, by - ay))
        points += [
            Point2D(ax + (bx - ax) * i / count, ay + (by - ay) * i / count)
            for i in range(count)
        ]
    return points


def test_waste_outside_an_area_is_kept_whole() -> None:
    flat = sample_surface(lambda x, y: -10.0, (-20.0, 20.0), (-20.0, 20.0))
    kept = keep_waste(flat, rectangle(8.0, 5.0))
    tips = offset_sampled_surface(kept, MachiningParameters())

    for x, y, z in ((0.0, 0.0, -10.0), (7.0, 4.0, -10.0), (9.0, 0.0, 0.0)):
        column, row = round(x + 20.0), round((y + 20.0) / 0.5)
        assert kept.heights[row][column] == z
    # So the tool stays its radius inside the edge, or leaves it alone.
    assert tips.tip_at(0.0, 0.0) == -10.0
    assert tips.tip_at(6.5, 0.0) == 0.0
    assert tips.tip_at(0.0, 3.0) == 0.0


def test_a_groove_goes_round_in_layers_only_where_wood_stands() -> None:
    tool = MachiningParameters(step_down=3.0)
    loop = rectangle(30.0, 10.0)
    whole = ((-40.0, 40.0), (-20.0, 20.0))
    path = cut_groove(
        "Groove", [loop], lambda x, y: -8.0, tool, x_range=whole[0], y_range=whole[1]
    )
    # Three layers of 8 / 3 mm, each a whole loop closed on its start.
    assert {round(m.z, 3) for m in cuts(path.moves)} == {-2.667, -5.333, -8.0}
    assert path.cutting_length() == pytest.approx(3 * 160.0, abs=25.0)

    # Clipped to a range it is cut in runs, lifted over what lies outside.
    half = cut_groove(
        "Groove", [loop], lambda x, y: -8.0, tool, x_range=(0.0, 40.0), y_range=whole[1]
    )
    assert min(m.x for m in cuts(half.moves)) == 0.0
    assert half.cutting_length() == pytest.approx(3 * 80.0, abs=25.0)

    # Where the wood already stands lower, its layers wait for it.
    low = build_offset_grid(
        lambda x, y: -4.0 if x < 0.0 else 0.0, whole[0], whole[1], tool
    )
    path = cut_groove(
        "Groove",
        [loop],
        lambda x, y: -8.0,
        tool,
        x_range=whole[0],
        y_range=whole[1],
        stock=low,
    )
    assert min(m.x for m in cuts(path.moves) if m.z > -4.0) >= -4.0
    assert min(m.x for m in cuts(path.moves)) == -30.0


def test_a_roughing_link_never_rides_up_over_a_wall() -> None:
    # Regression: a link between two runs climbed the wall between them and
    # rubbed along the blank's planed face.
    ridge = lambda x, y: 0.0 if abs(x) < 1.0 else -6.0  # noqa: E731
    tool = MachiningParameters(step_down=3.0)
    grid = build_offset_grid(ridge, (-30.0, 30.0), (-10.0, 10.0), tool)
    path = raster_rough(
        "Rough",
        grid,
        tool,
        x_range=(-20.0, 20.0),
        y_range=(-6.0, 6.0),
        step_over=3.0,
        link_distance=12.0,
    )
    for a, b in zip(path.moves, path.moves[1:], strict=False):
        if not b.rapid and (a.x < 0.0) != (b.x < 0.0):
            pytest.fail(f"fed over the ridge at {b}")
    # Its rows on either side are still joined in the cut.
    assert sum(move.rapid for move in path.moves) < 20
