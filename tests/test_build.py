import pytest

from tagdad import build
from tagdad.model import Shape, TagSpec, presets

SHAPES = list(Shape)


@pytest.mark.parametrize("name", list(presets()))
def test_presets_build_a_watertight_solid(name, font_path):
    spec = presets()[name].replace(font_path=font_path)
    mesh = build.build_mesh(spec)
    assert mesh.is_watertight()
    assert mesh.volume_mm3() > 0


@pytest.mark.parametrize("name", list(presets()))
def test_presets_have_nothing_to_warn_about(name, font_path):
    assert build.review(presets()[name].replace(font_path=font_path)) == []


@pytest.mark.parametrize("shape", SHAPES)
def test_every_shape_builds_with_text_and_a_hole(shape, font_path):
    spec = TagSpec(shape=shape, width=40, height=24, font_path=font_path, lines=["Rex"])
    mesh = build.build_mesh(spec)
    assert mesh.is_watertight()


@pytest.mark.parametrize("shape", SHAPES)
def test_the_default_hole_sits_inside_every_shape(shape):
    spec = TagSpec(shape=shape, width=40, height=24, lines=[], relief=0)
    geo = build.geometry(spec)
    assert geo.hole is not None
    assert "The hole is not fully inside the tag." not in build.review(spec, geo)


def test_the_mesh_is_as_tall_as_the_tag_plus_its_lettering(font_path):
    spec = TagSpec(thickness=2.0, relief=0.8, font_path=font_path, lines=["Rex"])
    (_, _, low), (_, _, high) = build.build_mesh(spec).bounds()
    assert (low, high) == pytest.approx((0.0, 2.8))


def test_a_tag_without_text_is_just_the_blank(font_path):
    spec = TagSpec(lines=[], font_path=font_path)
    geo = build.geometry(spec)
    assert geo.letters == []
    assert build.build_mesh(spec).is_watertight()


def test_zero_relief_leaves_the_letters_off(font_path):
    spec = TagSpec(relief=0.0, font_path=font_path)
    assert build.geometry(spec).letters == []


def test_a_tag_can_be_built_without_a_hole(font_path):
    spec = TagSpec(hole_diameter=0.0, font_path=font_path)
    geo = build.geometry(spec)
    assert geo.hole is None
    assert build.build_mesh(spec, geo).is_watertight()


def test_the_volume_estimate_matches_the_real_mesh(font_path):
    spec = presets()["Dog - name plate 38mm"].replace(font_path=font_path)
    geo = build.geometry(spec)
    estimate = build.estimate_volume(spec, geo)
    assert estimate == pytest.approx(build.build_mesh(spec, geo).volume_mm3(), rel=1e-6)


def test_a_hole_pushed_off_the_tag_is_refused(font_path):
    spec = TagSpec(hole_center=(100.0, 0.0), font_path=font_path)
    geo = build.geometry(spec)
    assert "The hole is not fully inside the tag." in build.review(spec, geo)
    with pytest.raises(ValueError, match="outside the tag"):
        build.build_mesh(spec, geo)


def test_oversized_text_is_reported(font_path):
    spec = TagSpec(letter_height=12.0, lines=["Bartholomew"], font_path=font_path)
    assert "The text runs past the edge of the tag." in build.review(spec)


def test_text_over_the_hole_is_reported(font_path):
    spec = TagSpec(lines=["Rex"], text_offset=(0.0, 7.0), font_path=font_path)
    assert "The text collides with the hole." in build.review(spec)


def test_thin_tags_and_shallow_relief_are_flagged(font_path):
    notes = build.review(TagSpec(thickness=0.8, relief=0.2, font_path=font_path))
    assert any("bend easily" in note for note in notes)
    assert any("may not show up" in note for note in notes)


@pytest.mark.parametrize(
    "lines,expected",
    [(["Rufus"], "rufus"), (["Mr. Whiskers"], "mr-whiskers"), ([], "tag"), (["   "], "tag")],
)
def test_stl_name_comes_from_the_first_line(lines, expected):
    assert build.stl_name(TagSpec(lines=lines)) == expected
