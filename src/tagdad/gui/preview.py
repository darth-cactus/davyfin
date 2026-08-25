"""Top-down preview of a tag, drawn straight from the build geometry."""

from __future__ import annotations

import tkinter as tk

from ..build import TagGeometry
from ..geometry import Ring, bounds

BACKDROP = "#eceae5"
TAG_FILL = "#cfc9bd"
TAG_EDGE = "#4a4640"
LETTERS = "#33302b"
MARGIN = 18


class PreviewCanvas(tk.Canvas):
    """Draws the tag at whatever scale fits the widget."""

    def __init__(self, master: tk.Misc, **kwargs) -> None:
        super().__init__(master, background=BACKDROP, highlightthickness=0, **kwargs)
        self._geometry: TagGeometry | None = None
        self._caption = ""
        self.bind("<Configure>", lambda _event: self.redraw())

    def show(self, geometry: TagGeometry, caption: str = "") -> None:
        self._geometry = geometry
        self._caption = caption
        self.redraw()

    def clear(self, message: str = "") -> None:
        self._geometry = None
        self._caption = message
        self.redraw()

    def redraw(self) -> None:
        self.delete("all")
        width, height = self.winfo_width(), self.winfo_height()
        if width < 2 or height < 2:
            return
        if self._geometry is None:
            self.create_text(
                width / 2, height / 2, text=self._caption, fill=TAG_EDGE, justify="center"
            )
            return

        geometry = self._geometry
        min_x, min_y, max_x, max_y = bounds(geometry.outline)
        span_x = max(max_x - min_x, 1e-6)
        span_y = max(max_y - min_y, 1e-6)
        scale = min((width - 2 * MARGIN) / span_x, (height - 2 * MARGIN) / span_y)
        centre_x, centre_y = (min_x + max_x) / 2, (min_y + max_y) / 2

        def to_canvas(ring: Ring) -> list[float]:
            points: list[float] = []
            for x, y in ring:
                points.append(width / 2 + (x - centre_x) * scale)
                points.append(height / 2 - (y - centre_y) * scale)
            return points

        self.create_polygon(
            to_canvas(geometry.outline), fill=TAG_FILL, outline=TAG_EDGE, width=1.5
        )
        if geometry.hole is not None:
            self.create_polygon(
                to_canvas(geometry.hole), fill=BACKDROP, outline=TAG_EDGE, width=1.2
            )
        for outer, counters in geometry.letters:
            self.create_polygon(to_canvas(outer), fill=LETTERS, outline="")
            for counter in counters:
                self.create_polygon(to_canvas(counter), fill=TAG_FILL, outline="")
        if self._caption:
            self.create_text(
                MARGIN / 2, height - MARGIN / 2, text=self._caption, anchor="sw", fill=TAG_EDGE
            )
