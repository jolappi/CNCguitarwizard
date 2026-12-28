"""Tests for the point-in-polygon test and the crossings it counts."""

from cncguitarwizard.geometry.primitives import (
    Point2D,
    point_in_polygon,
    row_crossings,
)

# A square with a notch cut into its right side.
NOTCHED = [
    Point2D(0.0, 0.0),
    Point2D(10.0, 0.0),
    Point2D(10.0, 4.0),
    Point2D(6.0, 5.0),
    Point2D(10.0, 6.0),
    Point2D(10.0, 10.0),
    Point2D(0.0, 10.0),
]


def test_a_row_crosses_the_edges_it_passes() -> None:
    assert sorted(row_crossings(NOTCHED, 2.0)) == [0.0, 10.0]
    # Through the notch's two sides.
    assert sorted(row_crossings(NOTCHED, 4.5)) == [0.0, 8.0]
    assert row_crossings(NOTCHED, 11.0) == []


def test_a_point_is_inside_with_an_odd_number_of_crossings_beyond_it() -> None:
    assert point_in_polygon(Point2D(5.0, 5.0), NOTCHED)
    assert not point_in_polygon(Point2D(7.0, 5.0), NOTCHED)
    assert not point_in_polygon(Point2D(-1.0, 5.0), NOTCHED)
    assert not point_in_polygon(Point2D(5.0, 11.0), NOTCHED)
