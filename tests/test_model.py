import json

import pytest

from tagdad.model import Shape, TagSpec, presets


def test_defaults_are_valid():
    TagSpec().validate()


@pytest.mark.parametrize("name", list(presets()))
def test_every_preset_is_valid(name):
    presets()[name].validate()


@pytest.mark.parametrize(
    "change",
    [
        {"width": 0},
        {"height": -5},
        {"thickness": 0},
        {"relief": -0.1},
        {"hole_diameter": -1},
        {"hole_diameter": 40},
        {"letter_height": 0},
        {"resolution": 1},
    ],
)
def test_impossible_designs_are_rejected(change):
    with pytest.raises(ValueError):
        TagSpec().replace(**change).validate()


def test_letter_height_may_be_zero_when_there_is_no_text():
    TagSpec(lines=[], letter_height=0).validate()


def test_replace_leaves_the_original_alone():
    spec = TagSpec()
    assert spec.replace(width=50).width == 50
    assert spec.width == 38


def test_round_trips_through_json(tmp_path):
    spec = presets()["Dog - bone 40mm"].replace(lines=["Rex", "555-0100"])
    path = spec.save(tmp_path / "rex.json")
    assert TagSpec.load(path) == spec
    assert json.loads(path.read_text())["shape"] == "bone"


def test_unknown_keys_in_a_saved_design_are_ignored():
    data = TagSpec().to_dict() | {"from_a_future_version": True}
    assert TagSpec.from_dict(data) == TagSpec()


def test_shape_labels_are_unique_and_human_readable():
    labels = [shape.label for shape in Shape]
    assert len(set(labels)) == len(labels)
    assert "Name plate" in labels
