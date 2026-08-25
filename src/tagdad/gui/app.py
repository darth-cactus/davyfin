"""The tag editor window.

Every control writes into a TagSpec, and any change re-runs the same build the
exporter uses, so the preview and the STL can never drift apart.
"""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from .. import build, fonts
from ..model import Shape, TagSpec, presets
from .preview import PreviewCanvas

REBUILD_DELAY_MS = 150
TEXT_LINE_SLOTS = 3


class TagEditor(ttk.Frame):
    """Controls on the left, live preview on the right."""

    def __init__(self, master: tk.Misc, spec: TagSpec | None = None) -> None:
        super().__init__(master, padding=10)
        self._pending: str | None = None
        self._geometry: build.TagGeometry | None = None
        self._font_path = tk.StringVar()
        self._vars: dict[str, tk.Variable] = {}
        self._line_vars: list[tk.StringVar] = []
        self._shape_labels = {shape.label: shape for shape in Shape}

        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)
        self._build_controls().grid(row=0, column=0, sticky="ns")
        self._build_preview().grid(row=0, column=1, sticky="nsew", padx=(12, 0))

        self.apply_spec(spec or TagSpec())

    # -- construction ----------------------------------------------------

    def _build_controls(self) -> ttk.Frame:
        panel = ttk.Frame(self)
        row = 0

        self._preset_var = tk.StringVar()
        ttk.Label(panel, text="Preset").grid(row=row, column=0, sticky="w")
        chooser = ttk.Combobox(
            panel,
            textvariable=self._preset_var,
            values=list(presets()),
            state="readonly",
            width=20,
        )
        chooser.grid(row=row, column=1, columnspan=2, sticky="ew", pady=2)
        chooser.bind("<<ComboboxSelected>>", self._on_preset)
        row += 1

        self._shape_var = tk.StringVar()
        ttk.Label(panel, text="Shape").grid(row=row, column=0, sticky="w")
        shapes = ttk.Combobox(
            panel,
            textvariable=self._shape_var,
            values=list(self._shape_labels),
            state="readonly",
            width=20,
        )
        shapes.grid(row=row, column=1, columnspan=2, sticky="ew", pady=2)
        shapes.bind("<<ComboboxSelected>>", lambda _e: self._on_shape_change())
        row += 1

        row = self._section(panel, row, "Blank")
        number = self._number
        self._width_label, row = number(panel, row, "width", "Width", 6.0, 200.0, 0.5)
        _, row = number(panel, row, "height", "Height", 6.0, 200.0, 0.5)
        _, row = number(panel, row, "thickness", "Thickness", 0.6, 10.0, 0.1)
        _, row = number(panel, row, "corner_radius", "Corner radius", 0.0, 40.0, 0.5)
        _, row = number(panel, row, "bone_waist", "Bone waist", 0.1, 1.0, 0.05)

        row = self._section(panel, row, "Split ring hole")
        _, row = self._number(panel, row, "hole_diameter", "Diameter", 0.0, 20.0, 0.2)
        _, row = self._number(panel, row, "hole_margin", "Edge margin", 0.0, 20.0, 0.2)

        row = self._section(panel, row, "Text")
        for index in range(TEXT_LINE_SLOTS):
            variable = tk.StringVar()
            variable.trace_add("write", lambda *_: self.schedule_rebuild())
            self._line_vars.append(variable)
            ttk.Label(panel, text=f"Line {index + 1}").grid(row=row, column=0, sticky="w")
            ttk.Entry(panel, textvariable=variable, width=22).grid(
                row=row, column=1, columnspan=2, sticky="ew", pady=2
            )
            row += 1
        _, row = self._number(panel, row, "letter_height", "Letter height", 1.0, 40.0, 0.2)
        _, row = self._number(panel, row, "line_spacing", "Line spacing", 1.0, 3.0, 0.05)
        _, row = self._number(panel, row, "relief", "Relief", 0.0, 5.0, 0.1)
        _, row = self._number(panel, row, "offset_x", "Nudge X", -50.0, 50.0, 0.5)
        _, row = self._number(panel, row, "offset_y", "Nudge Y", -50.0, 50.0, 0.5)

        ttk.Label(panel, text="Font").grid(row=row, column=0, sticky="w")
        self._font_label = ttk.Label(panel, text="-", width=14, anchor="w")
        self._font_label.grid(row=row, column=1, sticky="ew")
        ttk.Button(panel, text="...", width=3, command=self._choose_font).grid(
            row=row, column=2, sticky="e"
        )
        row += 1

        actions = ttk.Frame(panel)
        actions.grid(row=row, column=0, columnspan=3, sticky="ew", pady=(12, 0))
        ttk.Button(actions, text="Export STL", command=self.export_stl).pack(
            side="left", expand=True, fill="x"
        )
        ttk.Button(actions, text="Open", command=self.open_design, width=6).pack(
            side="left", padx=4
        )
        ttk.Button(actions, text="Save", command=self.save_design, width=6).pack(side="left")
        panel.columnconfigure(1, weight=1)
        return panel

    def _build_preview(self) -> ttk.Frame:
        frame = ttk.Frame(self)
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        self._canvas = PreviewCanvas(frame, width=560, height=440)
        self._canvas.grid(row=0, column=0, sticky="nsew")
        self._status = ttk.Label(frame, text="", anchor="w")
        self._status.grid(row=1, column=0, sticky="ew", pady=(6, 0))
        self._notes = ttk.Label(
            frame, text="", anchor="w", foreground="#a5540a", wraplength=540
        )
        self._notes.grid(row=2, column=0, sticky="ew")
        return frame

    def _section(self, panel: ttk.Frame, row: int, title: str) -> int:
        ttk.Separator(panel, orient="horizontal").grid(
            row=row, column=0, columnspan=3, sticky="ew", pady=(10, 4)
        )
        ttk.Label(panel, text=title, font=("TkDefaultFont", 9, "bold")).grid(
            row=row + 1, column=0, columnspan=3, sticky="w"
        )
        return row + 2

    def _number(
        self, panel: ttk.Frame, row: int, key: str, label: str,
        low: float, high: float, step: float,
    ) -> tuple[ttk.Label, int]:
        variable = tk.StringVar()
        variable.trace_add("write", lambda *_: self.schedule_rebuild())
        self._vars[key] = variable
        widget_label = ttk.Label(panel, text=label)
        widget_label.grid(row=row, column=0, sticky="w")
        spin = ttk.Spinbox(
            panel, from_=low, to=high, increment=step, textvariable=variable, width=8
        )
        spin.grid(row=row, column=1, columnspan=2, sticky="ew", pady=2)
        setattr(self, f"_spin_{key}", spin)
        return widget_label, row + 1

    # -- spec <-> widgets ------------------------------------------------

    def apply_spec(self, spec: TagSpec) -> None:
        """Push a whole design into the controls, then redraw once."""
        self._shape_var.set(spec.shape.label)
        values = {
            "width": spec.width,
            "height": spec.height,
            "thickness": spec.thickness,
            "corner_radius": spec.corner_radius,
            "bone_waist": spec.bone_waist,
            "hole_diameter": spec.hole_diameter,
            "hole_margin": spec.hole_margin,
            "letter_height": spec.letter_height,
            "line_spacing": spec.line_spacing,
            "relief": spec.relief,
            "offset_x": spec.text_offset[0],
            "offset_y": spec.text_offset[1],
        }
        for key, value in values.items():
            self._vars[key].set(f"{value:g}")
        for index, variable in enumerate(self._line_vars):
            variable.set(spec.lines[index] if index < len(spec.lines) else "")
        self._font_path.set(spec.font_path or "")
        self._update_font_label()
        self._on_shape_change()

    def current_spec(self) -> TagSpec:
        """Read the controls back out as a TagSpec."""
        shape = self._shape_labels.get(self._shape_var.get(), Shape.ROUNDED_RECT)
        number = self._read_number
        return TagSpec(
            shape=shape,
            width=number("width", 38.0),
            height=number("height", 22.0),
            thickness=number("thickness", 2.4),
            corner_radius=number("corner_radius", 6.0),
            bone_waist=number("bone_waist", 0.7),
            hole_diameter=number("hole_diameter", 4.0),
            hole_margin=number("hole_margin", 2.5),
            lines=[variable.get() for variable in self._line_vars],
            font_path=self._font_path.get() or None,
            letter_height=number("letter_height", 5.0),
            line_spacing=number("line_spacing", 1.45),
            relief=number("relief", 0.8),
            text_offset=(number("offset_x", 0.0), number("offset_y", 0.0)),
        )

    def _read_number(self, key: str, fallback: float) -> float:
        try:
            return float(str(self._vars[key].get()).strip())
        except (ValueError, tk.TclError):
            return fallback

    # -- events ----------------------------------------------------------

    def _on_preset(self, _event: object = None) -> None:
        chosen = presets().get(self._preset_var.get())
        if chosen is not None:
            self.apply_spec(chosen)

    def _on_shape_change(self) -> None:
        shape = self._shape_labels.get(self._shape_var.get(), Shape.ROUNDED_RECT)
        is_circle = shape is Shape.CIRCLE
        self._width_label.configure(text="Diameter" if is_circle else "Width")
        self._enable("height", not is_circle)
        self._enable("corner_radius", shape is Shape.ROUNDED_RECT)
        self._enable("bone_waist", shape is Shape.BONE)
        self.schedule_rebuild()

    def _enable(self, key: str, enabled: bool) -> None:
        getattr(self, f"_spin_{key}").configure(state="normal" if enabled else "disabled")

    def _choose_font(self) -> None:
        chosen = filedialog.askopenfilename(
            title="Choose a font",
            filetypes=[("TrueType fonts", "*.ttf *.otf *.ttc"), ("All files", "*")],
        )
        if chosen:
            self._font_path.set(chosen)
            self._update_font_label()
            self.schedule_rebuild()

    def _update_font_label(self) -> None:
        path = self._font_path.get()
        if not path:
            try:
                path = str(fonts.find_font())
            except fonts.FontNotFoundError:
                self._font_label.configure(text="none found")
                return
        self._font_label.configure(text=Path(path).name)

    # -- rebuild ---------------------------------------------------------

    def schedule_rebuild(self) -> None:
        """Coalesce rapid edits into one rebuild."""
        if self._pending is not None:
            self.after_cancel(self._pending)
        self._pending = self.after(REBUILD_DELAY_MS, self.rebuild)

    def rebuild(self) -> None:
        self._pending = None
        spec = self.current_spec()
        try:
            geometry = build.geometry(spec)
        except (ValueError, OSError, fonts.FontNotFoundError) as error:
            self._geometry = None
            self._canvas.clear(str(error))
            self._status.configure(text="")
            self._notes.configure(text=str(error))
            return

        self._geometry = geometry
        self._canvas.show(geometry, self._dimension_caption(spec))
        self._status.configure(text=self._summary(spec, geometry))
        self._notes.configure(text="  ".join(build.review(spec, geometry)))

    def _dimension_caption(self, spec: TagSpec) -> str:
        width = min(spec.width, spec.height) if spec.shape is Shape.CIRCLE else spec.width
        height = width if spec.shape is Shape.CIRCLE else spec.height
        return f"{width:g} x {height:g} mm"

    def _summary(self, spec: TagSpec, geometry: build.TagGeometry) -> str:
        volume = build.estimate_volume(spec, geometry) / 1000.0
        letters = len(geometry.letters)
        return (
            f"{spec.thickness:g} mm thick, letters {spec.relief:g} mm proud  |  "
            f"{letters} letter outline{'s' if letters != 1 else ''}  |  "
            f"about {volume:.2f} cm3 of filament"
        )

    # -- file actions ----------------------------------------------------

    def export_stl(self) -> None:
        spec = self.current_spec()
        try:
            geometry = build.geometry(spec)
            mesh = build.build_mesh(spec, geometry)
        except (ValueError, OSError, fonts.FontNotFoundError) as error:
            messagebox.showerror("tagdad", f"Cannot export this design:\n\n{error}")
            return
        path = filedialog.asksaveasfilename(
            title="Export STL",
            defaultextension=".stl",
            initialfile=f"{build.stl_name(spec)}.stl",
            filetypes=[("STL model", "*.stl")],
        )
        if not path:
            return
        mesh.write_stl(path, name=build.stl_name(spec))
        self._status.configure(text=f"Wrote {Path(path).name}: {len(mesh)} triangles")

    def save_design(self) -> None:
        spec = self.current_spec()
        path = filedialog.asksaveasfilename(
            title="Save design",
            defaultextension=".json",
            initialfile=f"{build.stl_name(spec)}.json",
            filetypes=[("Tag design", "*.json")],
        )
        if path:
            spec.save(path)
            self._status.configure(text=f"Saved {Path(path).name}")

    def open_design(self) -> None:
        path = filedialog.askopenfilename(
            title="Open design", filetypes=[("Tag design", "*.json"), ("All files", "*")]
        )
        if not path:
            return
        try:
            self.apply_spec(TagSpec.load(path))
        except (ValueError, OSError, KeyError) as error:
            messagebox.showerror("tagdad", f"Could not open that design:\n\n{error}")


def run(spec: TagSpec | None = None) -> None:
    """Open the editor window."""
    root = tk.Tk()
    root.title("tagdad - pet tag designer")
    root.minsize(880, 620)
    editor = TagEditor(root, spec)
    editor.pack(fill="both", expand=True)
    root.mainloop()
