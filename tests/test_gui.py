"""Smoke tests for the editor. Skipped wherever there is no display."""

import pytest

tk = pytest.importorskip("tkinter")

from tagdad.model import Shape, TagSpec, presets  # noqa: E402


@pytest.fixture
def editor(font_path):
    from tagdad.gui.app import TagEditor

    try:
        root = tk.Tk()
    except tk.TclError as error:  # pragma: no cover - depends on the machine
        pytest.skip(f"no display: {error}")
    widget = TagEditor(root, TagSpec(font_path=font_path))
    widget.pack(fill="both", expand=True)
    root.update()
    yield widget
    root.destroy()


def test_controls_round_trip_a_design(editor, font_path):
    spec = presets()["Dog - bone 40mm"].replace(font_path=font_path)
    editor.apply_spec(spec)
    assert editor.current_spec().replace(lines=spec.lines) == spec


def test_rebuild_draws_the_tag(editor):
    editor.rebuild()
    assert editor._geometry is not None
    assert editor._canvas.find_all()


def test_a_bad_number_falls_back_instead_of_crashing(editor):
    editor._vars["width"].set("")
    editor.rebuild()
    assert editor.current_spec().width == 38.0


def test_switching_shape_enables_the_right_controls(editor):
    editor._shape_var.set(Shape.CIRCLE.label)
    editor._on_shape_change()
    assert str(editor._spin_height.cget("state")) == "disabled"
    assert str(editor._spin_corner_radius.cget("state")) == "disabled"

    editor._shape_var.set(Shape.ROUNDED_RECT.label)
    editor._on_shape_change()
    assert str(editor._spin_corner_radius.cget("state")) == "normal"


def test_a_design_that_cannot_build_shows_a_message_not_an_exception(editor):
    editor._vars["thickness"].set("0")
    editor.rebuild()
    assert editor._geometry is None
    assert editor._notes.cget("text")
