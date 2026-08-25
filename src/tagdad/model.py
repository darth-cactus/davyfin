"""The tag design itself: what the user is editing, in millimetres."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field, replace
from enum import StrEnum
from pathlib import Path
from typing import Any


class Shape(StrEnum):
    CIRCLE = "circle"
    ROUNDED_RECT = "rounded_rect"
    BONE = "bone"
    HEART = "heart"

    @property
    def label(self) -> str:
        return {
            Shape.CIRCLE: "Circle",
            Shape.ROUNDED_RECT: "Name plate",
            Shape.BONE: "Bone",
            Shape.HEART: "Heart",
        }[self]


@dataclass
class TagSpec:
    """Everything needed to build one tag. Distances are millimetres."""

    shape: Shape = Shape.ROUNDED_RECT
    width: float = 38.0
    height: float = 22.0
    thickness: float = 2.4

    corner_radius: float = 6.0  # rounded_rect only
    bone_waist: float = 0.7  # bone only, as a fraction of the lobe diameter

    hole_diameter: float = 4.0
    hole_margin: float = 2.5  # gap from the tag edge to the hole
    hole_center: tuple[float, float] | None = None  # overrides the per-shape default

    lines: list[str] = field(default_factory=lambda: ["Rufus", "555-0134"])
    font_path: str | None = None  # None means "pick a system font"
    letter_height: float = 4.5
    line_spacing: float = 1.45
    relief: float = 0.8  # how far the letters stand off the face
    text_offset: tuple[float, float] = (0.0, -2.0)

    resolution: float = 20.0  # letter tracing detail, pixels per millimetre

    def validate(self) -> None:
        """Raise ValueError if the design could not produce a printable solid."""
        if self.width <= 0 or self.height <= 0:
            raise ValueError("width and height must be positive")
        if self.thickness <= 0:
            raise ValueError("thickness must be positive")
        if self.relief < 0:
            raise ValueError("relief cannot be negative")
        if self.hole_diameter < 0:
            raise ValueError("hole diameter cannot be negative")
        if self.hole_diameter >= min(self.width, self.height):
            raise ValueError("hole diameter must be smaller than the tag")
        if self.letter_height <= 0 and any(line.strip() for line in self.lines):
            raise ValueError("letter height must be positive when there is text")
        if self.resolution < 4:
            raise ValueError("resolution below 4 px/mm loses letter detail")

    def replace(self, **changes: Any) -> TagSpec:
        return replace(self, **changes)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["shape"] = self.shape.value
        data["text_offset"] = list(self.text_offset)
        if self.hole_center is not None:
            data["hole_center"] = list(self.hole_center)
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TagSpec:
        known = {f for f in cls.__dataclass_fields__}
        values = {key: value for key, value in data.items() if key in known}
        if "shape" in values:
            values["shape"] = Shape(values["shape"])
        if values.get("text_offset") is not None:
            values["text_offset"] = tuple(values["text_offset"])
        if values.get("hole_center") is not None:
            values["hole_center"] = tuple(values["hole_center"])
        if "lines" in values:
            values["lines"] = list(values["lines"])
        return cls(**values)

    def save(self, path: str | Path) -> Path:
        path = Path(path)
        path.write_text(json.dumps(self.to_dict(), indent=2) + "\n", encoding="utf-8")
        return path

    @classmethod
    def load(cls, path: str | Path) -> TagSpec:
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))


def presets() -> dict[str, TagSpec]:
    """Starting points sized the way pet tags usually are."""
    return {
        "Cat - round 25mm": TagSpec(
            shape=Shape.CIRCLE,
            width=25.0,
            height=25.0,
            thickness=1.8,
            hole_diameter=3.2,
            hole_margin=2.0,
            letter_height=2.8,
            relief=0.6,
            lines=["Mochi", "555-0134"],
            text_offset=(0.0, -1.5),
        ),
        "Cat - heart 24mm": TagSpec(
            shape=Shape.HEART,
            width=24.0,
            height=22.0,
            thickness=1.8,
            hole_diameter=3.2,
            hole_margin=1.6,
            letter_height=3.6,
            relief=0.6,
            lines=["Luna"],
            text_offset=(0.0, 0.0),
        ),
        "Dog - bone 40mm": TagSpec(
            shape=Shape.BONE,
            width=40.0,
            height=20.0,
            thickness=2.4,
            hole_diameter=4.0,
            hole_margin=2.0,
            letter_height=5.0,
            relief=0.8,
            lines=["Rufus"],
            text_offset=(2.0, 0.0),
        ),
        "Dog - name plate 38mm": TagSpec(),
    }
