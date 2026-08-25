import pytest

from tagdad import shapes
from tagdad.geometry import bounds, is_ccw, point_in_ring


@pytest.mark.parametrize(
    "ring,width,height",
    [
        (shapes.circle(30), 30, 30),
        (shapes.rounded_rect(38, 22, 6), 38, 22),
        (shapes.rounded_rect(38, 22, 0), 38, 22),
        (shapes.heart(30, 28), 30, 28),
    ],
)
def test_shapes_fill_their_box_and_wind_counter_clockwise(ring, width, height):
    min_x, min_y, max_x, max_y = bounds(ring)
    assert max_x - min_x == pytest.approx(width, rel=1e-3)
    assert max_y - min_y == pytest.approx(height, rel=1e-3)
    assert min_x == pytest.approx(-max_x, abs=1e-9)
    assert is_ccw(ring)


def test_bone_fills_its_box_and_is_centred():
    ring = shapes.bone(40, 20)
    min_x, min_y, max_x, max_y = bounds(ring)
    assert (max_x - min_x, max_y - min_y) == pytest.approx((40.0, 20.0))
    assert min_x == pytest.approx(-max_x)
    assert is_ccw(ring)


def test_bone_waist_pinches_the_middle():
    narrow = _waist_height(shapes.bone(40, 20, waist=0.2))
    wide = _waist_height(shapes.bone(40, 20, waist=1.0))
    assert narrow < wide
    assert wide == pytest.approx(10.0, abs=0.2)


def test_rounded_rect_clamps_an_oversized_radius():
    ring = shapes.rounded_rect(20, 20, 999)
    min_x, _, max_x, _ = bounds(ring)
    assert max_x - min_x == pytest.approx(20, rel=1e-3)


def _waist_height(ring, samples=400):
    """Material height on the centre line, measured by sampling."""
    inside = [
        y
        for y in (-10.0 + 20.0 * i / samples for i in range(samples + 1))
        if point_in_ring((0.0, y), ring)
    ]
    return max(inside) - min(inside)
