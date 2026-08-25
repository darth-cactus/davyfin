import struct

import pytest

from tagdad.cli import main
from tagdad.model import TagSpec


def triangle_count(path):
    return struct.unpack("<I", path.read_bytes()[80:84])[0]


def test_export_writes_a_binary_stl(tmp_path, font_path):
    out = tmp_path / "rex.stl"
    assert main(["export", "--line", "Rex", "--font", font_path, "-o", str(out)]) == 0
    assert triangle_count(out) == len(out.read_bytes()[84:]) // 50


def test_export_defaults_the_filename_to_the_first_line(tmp_path, monkeypatch, font_path):
    monkeypatch.chdir(tmp_path)
    assert main(["export", "--line", "Mr. Whiskers", "--font", font_path]) == 0
    assert (tmp_path / "mr-whiskers.stl").is_file()


def test_export_can_start_from_a_preset(tmp_path, font_path):
    out = tmp_path / "bone.stl"
    code = main(
        ["export", "--preset", "Dog - bone 40mm", "--font", font_path, "-o", str(out)]
    )
    assert code == 0 and triangle_count(out) > 0


def test_export_overrides_beat_the_preset(tmp_path, font_path):
    design = tmp_path / "spec.json"
    out = tmp_path / "tag.stl"
    main(
        [
            "export", "--preset", "Dog - bone 40mm", "--shape", "heart",
            "--width", "26", "--height", "24", "--letter-height", "3",
            "--line", "Luna", "--font", font_path,
            "-o", str(out), "--save-design", str(design),
        ]
    )
    saved = TagSpec.load(design)
    assert saved.shape.value == "heart"
    assert (saved.width, saved.height) == (26.0, 24.0)
    assert saved.lines == ["Luna"]


def test_export_can_reload_a_saved_design(tmp_path, font_path):
    design = TagSpec(lines=["Rex"], font_path=font_path).save(tmp_path / "rex.json")
    out = tmp_path / "rex.stl"
    assert main(["export", "--design", str(design), "-o", str(out)]) == 0
    assert out.is_file()


def test_a_design_that_cannot_be_built_fails_loudly(tmp_path, capsys, font_path):
    spec = TagSpec(hole_center=(80.0, 0.0), font_path=font_path)
    design = spec.save(tmp_path / "broken.json")
    assert main(["export", "--design", str(design), "-o", str(tmp_path / "x.stl")]) == 1
    assert "outside the tag" in capsys.readouterr().err


def test_warnings_go_to_stderr_but_still_export(tmp_path, capsys, font_path):
    out = tmp_path / "big.stl"
    code = main(
        ["export", "--line", "Bartholomew", "--letter-height", "12",
         "--font", font_path, "-o", str(out)]
    )
    assert code == 0 and out.is_file()
    assert "runs past the edge" in capsys.readouterr().err


def test_unknown_preset_is_rejected():
    with pytest.raises(SystemExit, match="unknown preset"):
        main(["export", "--preset", "Elephant"])


def test_preset_and_design_are_mutually_exclusive(tmp_path):
    with pytest.raises(SystemExit, match="not both"):
        main(["export", "--preset", "Dog - bone 40mm", "--design", str(tmp_path / "x")])


def test_presets_command_lists_them(capsys):
    assert main(["presets"]) == 0
    assert "Dog - bone 40mm" in capsys.readouterr().out


def test_fonts_command_lists_something(capsys, font_path):
    assert main(["fonts"]) == 0
    assert font_path in capsys.readouterr().out
