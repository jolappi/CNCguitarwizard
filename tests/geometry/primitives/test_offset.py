"""Tests for the even polygon offset and how far a cutter reaches in one."""

from cncguitarwizard.geometry.primitives import Point2D, cutter_reaches


def bent(width: float) -> tuple[Point2D, ...]:
    """Return a bent stroke ``width`` wide between two 3 mm wide ends."""
    half = width / 2.0
    middle = [(3.0, 0.0), (10.0, 4.0), (17.0, 0.0)]
    return tuple(
        Point2D(x, y)
        for x, y in (
            (0.0, -1.5),
            (3.0, -1.5),
            *((x, y - half) for x, y in middle),
            (17.0, -1.5),
            (20.0, -1.5),
            (20.0, 1.5),
            (17.0, 1.5),
            *((x, y + half) for x, y in reversed(middle)),
            (3.0, 1.5),
            (0.0, 1.5),
        )
    )


def test_a_cutter_reaches_all_of_a_shape_wider_than_itself() -> None:
    assert cutter_reaches(bent(1.4), 0.5, 1.0)


def test_a_thin_part_between_two_wide_ones_is_not_reached() -> None:
    # Left out, its ends would be joined straight across, past the bend.
    assert not cutter_reaches(bent(0.9), 0.5, 1.0)
    assert not cutter_reaches(bent(0.9), 0.5, 1.0, slack=0.5)


def test_only_a_short_tip_may_be_left_out() -> None:
    spike = (
        Point2D(0.0, -3.0),
        Point2D(6.0, -3.0),
        Point2D(6.0, -0.4),
        Point2D(16.0, 0.0),
        Point2D(6.0, 0.4),
        Point2D(6.0, 3.0),
        Point2D(0.0, 3.0),
    )
    assert not cutter_reaches(spike, 0.5, 2.0)
    assert cutter_reaches(spike, 0.5, 11.0)


def test_a_shape_the_cutter_does_not_fit_in_is_not_reached() -> None:
    sliver = (Point2D(0.0, 0.0), Point2D(9.0, 0.0), Point2D(9.0, 0.5))
    assert not cutter_reaches(sliver, 0.5, 20.0)
