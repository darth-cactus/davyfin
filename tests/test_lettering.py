import pytest

from tagdad.extrude import extrude_all
from tagdad.geometry import point_in_ring
from tagdad.lettering import trace_text


def test_blank_input_traces_nothing(font_path):
    assert trace_text([], font_path, 5.0).is_empty
    assert trace_text(["", "   "], font_path, 5.0).is_empty


def test_one_glyph_per_letter(font_path):
    traced = trace_text(["ABC"], font_path, 5.0)
    assert len(traced.polygons) == 3


def test_closed_letters_keep_their_counters(font_path):
    outer, holes = trace_text(["O"], font_path, 6.0).polygons[0]
    assert len(outer) >= 3
    assert len(holes) == 1
    assert point_in_ring(holes[0][0], outer)


def test_letters_are_sized_by_capital_height(font_path):
    traced = trace_text(["HHHH"], font_path, 6.0)
    assert traced.height == pytest.approx(6.0, rel=0.08)


def test_text_is_centred_on_the_origin(font_path):
    traced = trace_text(["WWW", "WWW"], font_path, 4.0)
    xs = [x for outer, _ in traced.polygons for x, _ in outer]
    assert sum(xs) / len(xs) == pytest.approx(0.0, abs=0.3)


def test_more_lines_make_a_taller_block(font_path):
    one = trace_text(["Rex"], font_path, 4.0)
    two = trace_text(["Rex", "Rex"], font_path, 4.0)
    assert two.height > one.height * 1.8


def test_traced_letters_extrude_to_a_watertight_solid(font_path):
    traced = trace_text(["Bella", "555-0100"], font_path, 4.5)
    mesh = extrude_all(traced.polygons, 2.0, 2.8)
    assert mesh.is_watertight()
    assert mesh.volume_mm3() > 0


@pytest.mark.parametrize("text", ["Zoë", "n°7", "O0oQ@&%", "jgpq", "|.,'"])
def test_awkward_characters_still_produce_printable_outlines(font_path, text):
    traced = trace_text([text], font_path, 5.0)
    mesh = extrude_all(traced.polygons, 1.0, 1.6)
    assert mesh.is_watertight()
