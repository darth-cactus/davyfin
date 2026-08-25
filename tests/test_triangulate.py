import math

import pytest

from tagdad import shapes
from tagdad.geometry import signed_area
from tagdad.triangulate import polygon_area, triangulate

SQUARE = [(0.0, 0.0), (4.0, 0.0), (4.0, 4.0), (0.0, 4.0)]
INNER = [(1.0, 1.0), (1.0, 3.0), (3.0, 3.0), (3.0, 1.0)]


def total_area(triangles):
    return sum(abs(signed_area(list(triangle))) for triangle in triangles)


def test_a_square_becomes_two_triangles():
    assert len(triangulate(SQUARE)) == 2


def test_triangles_come_out_counter_clockwise():
    assert all(signed_area(list(t)) > 0 for t in triangulate(SQUARE, [INNER]))


def test_a_hole_is_cut_out_of_the_area():
    triangles = triangulate(SQUARE, [INNER])
    assert total_area(triangles) == pytest.approx(polygon_area(SQUARE, [INNER]))
    assert total_area(triangles) == pytest.approx(12.0)


def test_clockwise_input_is_re_oriented():
    triangles = triangulate(list(reversed(SQUARE)), [list(reversed(INNER))])
    assert total_area(triangles) == pytest.approx(12.0)


@pytest.mark.parametrize(
    "outline",
    [
        shapes.circle(20),
        shapes.rounded_rect(38, 22, 6),
        shapes.bone(40, 20),
        shapes.heart(30, 28),
    ],
)
def test_concave_outlines_keep_their_area_with_a_hole(outline):
    hole = [
        (2.0 * math.cos(a * math.pi / 12), 2.0 * math.sin(a * math.pi / 12))
        for a in range(24)
    ]
    triangles = triangulate(outline, [hole])
    assert total_area(triangles) == pytest.approx(polygon_area(outline, [hole]), rel=1e-9)


def test_too_few_points_is_an_error():
    with pytest.raises(ValueError):
        triangulate([(0.0, 0.0), (1.0, 1.0)])
