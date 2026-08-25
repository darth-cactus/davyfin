import math

import pytest

from tagdad.geometry import (
    bounds,
    clean_ring,
    distance_to_ring,
    is_ccw,
    orient,
    point_in_ring,
    signed_area,
    simplify,
    translate,
)

SQUARE = [(0.0, 0.0), (4.0, 0.0), (4.0, 4.0), (0.0, 4.0)]


def test_signed_area_is_positive_for_counter_clockwise_rings():
    assert signed_area(SQUARE) == pytest.approx(16.0)
    assert signed_area(list(reversed(SQUARE))) == pytest.approx(-16.0)
    assert is_ccw(SQUARE)


def test_orient_flips_only_when_needed():
    assert orient(SQUARE, ccw=True) == SQUARE
    assert orient(SQUARE, ccw=False) == list(reversed(SQUARE))


def test_point_in_ring():
    assert point_in_ring((2.0, 2.0), SQUARE)
    assert not point_in_ring((5.0, 2.0), SQUARE)
    assert not point_in_ring((2.0, -0.5), SQUARE)


def test_distance_to_ring_measures_the_boundary_not_the_interior():
    assert distance_to_ring((2.0, 2.0), SQUARE) == pytest.approx(2.0)
    assert distance_to_ring((6.0, 2.0), SQUARE) == pytest.approx(2.0)


def test_bounds_and_translate():
    assert bounds(SQUARE) == (0.0, 0.0, 4.0, 4.0)
    assert bounds(translate(SQUARE, 1.0, -2.0)) == (1.0, -2.0, 5.0, 2.0)


def test_bounds_rejects_empty_input():
    with pytest.raises(ValueError):
        bounds([])


def test_simplify_drops_points_on_a_straight_run():
    staircase = [(0.0, 0.0), (1.0, 0.0), (2.0, 0.0), (2.0, 2.0), (0.0, 2.0)]
    assert len(simplify(staircase, 0.01)) == 4


def test_simplify_keeps_real_corners():
    circle = [
        (math.cos(a * math.pi / 8), math.sin(a * math.pi / 8)) for a in range(16)
    ]
    assert len(simplify(circle, 0.001)) == 16


def test_clean_ring_removes_duplicate_and_collinear_points():
    ring = [(0.0, 0.0), (0.0, 0.0), (2.0, 0.0), (4.0, 0.0), (4.0, 4.0), (0.0, 4.0)]
    assert clean_ring(ring) == [(0.0, 0.0), (4.0, 0.0), (4.0, 4.0), (0.0, 4.0)]


def test_clean_ring_gives_up_rather_than_returning_a_degenerate_ring():
    line = [(0.0, 0.0), (1.0, 0.0), (2.0, 0.0)]
    assert clean_ring(line) == line
