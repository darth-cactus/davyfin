"""Assemble a TagSpec into outlines and, from those, a printable mesh."""

from __future__ import annotations

import math
from dataclasses import dataclass

from . import shapes
from .extrude import extrude, extrude_all
from .fonts import find_font
from .geometry import (
    Point,
    Polygon,
    Ring,
    distance_to_ring,
    point_in_ring,
    signed_area,
    translate,
)
from .lettering import trace_text
from .mesh import Mesh
from .model import Shape, TagSpec

# Thinner than this and a 0.4 mm nozzle starts to struggle.
MIN_WALL = 0.8


@dataclass(frozen=True)
class TagGeometry:
    """The flat outlines a tag is made of, ready to extrude or draw."""

    outline: Ring
    hole: Ring | None
    letters: list[Polygon]


def outline_ring(spec: TagSpec) -> Ring:
    if spec.shape is Shape.CIRCLE:
        return shapes.circle(min(spec.width, spec.height))
    if spec.shape is Shape.ROUNDED_RECT:
        return shapes.rounded_rect(spec.width, spec.height, spec.corner_radius)
    if spec.shape is Shape.BONE:
        return shapes.bone(spec.width, spec.height, spec.bone_waist)
    return shapes.heart(spec.width, spec.height)


def hole_center(spec: TagSpec) -> Point:
    """Where the split ring goes -- somewhere with material around it."""
    if spec.hole_center is not None:
        return spec.hole_center
    radius = spec.hole_diameter / 2.0
    if spec.shape is Shape.BONE:
        lobe = spec.height / 4.0
        return (-(max(lobe, spec.width / 2.0 - lobe)), lobe)
    if spec.shape is Shape.HEART:
        return (-spec.width * 0.21, spec.height * 0.24)
    top = (min(spec.width, spec.height) if spec.shape is Shape.CIRCLE else spec.height) / 2.0
    return (0.0, top - spec.hole_margin - radius)


def hole_ring(spec: TagSpec) -> Ring | None:
    if spec.hole_diameter <= 0:
        return None
    x, y = hole_center(spec)
    return translate(shapes.circle(spec.hole_diameter, 48), x, y)


def letter_polygons(spec: TagSpec) -> list[Polygon]:
    if spec.relief <= 0 or not any(line.strip() for line in spec.lines):
        return []
    font = spec.font_path or find_font()
    traced = trace_text(
        spec.lines,
        font,
        spec.letter_height,
        line_spacing=spec.line_spacing,
        resolution=spec.resolution,
    )
    dx, dy = spec.text_offset
    return [(translate(outer, dx, dy), [translate(h, dx, dy) for h in holes])
            for outer, holes in traced.polygons]


def geometry(spec: TagSpec) -> TagGeometry:
    """Everything about the design that lives in the XY plane."""
    spec.validate()
    return TagGeometry(outline_ring(spec), hole_ring(spec), letter_polygons(spec))


def build_mesh(spec: TagSpec, geo: TagGeometry | None = None) -> Mesh:
    """The slab, its hole and the raised lettering as one closed mesh."""
    geo = geo if geo is not None else geometry(spec)
    if geo.hole is not None and not _hole_fits(geo):
        raise ValueError(
            "the split-ring hole falls outside the tag outline; move it or "
            "shrink it before exporting"
        )
    holes = [geo.hole] if geo.hole is not None else []
    mesh = extrude((geo.outline, holes), 0.0, spec.thickness)
    if geo.letters and spec.relief > 0:
        extrude_all(geo.letters, spec.thickness, spec.thickness + spec.relief, mesh)
    return mesh


def review(spec: TagSpec, geo: TagGeometry | None = None) -> list[str]:
    """Human-readable warnings about a design that will still build."""
    geo = geo if geo is not None else geometry(spec)
    notes: list[str] = []

    if geo.hole is not None:
        if not _hole_fits(geo):
            notes.append("The hole is not fully inside the tag.")
        elif _min_clearance(geo.hole, geo.outline) < MIN_WALL:
            notes.append(
                f"Less than {MIN_WALL:g} mm of material between the hole and the edge."
            )

    if geo.letters:
        sampled = _sample_letter_points(geo.letters)
        if any(not point_in_ring(point, geo.outline) for point in sampled):
            notes.append("The text runs past the edge of the tag.")
        elif min(distance_to_ring(p, geo.outline) for p in sampled) < MIN_WALL:
            notes.append("The text is very close to the edge of the tag.")
        if geo.hole is not None and any(
            point_in_ring(p, geo.hole) or distance_to_ring(p, geo.hole) < MIN_WALL
            for p in sampled
        ):
            notes.append("The text collides with the hole.")

    if spec.thickness < 1.2:
        notes.append("Tags thinner than 1.2 mm bend easily; 1.6-2.5 mm prints better.")
    if spec.relief > 0 and spec.relief < 0.4:
        notes.append("Relief under 0.4 mm may not show up in the print.")
    return notes


def estimate_volume(spec: TagSpec, geo: TagGeometry | None = None) -> float:
    """Rough filament volume in mm3, without building the mesh."""
    geo = geo if geo is not None else geometry(spec)
    face = abs(signed_area(geo.outline))
    if geo.hole is not None:
        face -= abs(signed_area(geo.hole))
    letters = sum(
        abs(signed_area(outer)) - sum(abs(signed_area(h)) for h in holes)
        for outer, holes in geo.letters
    )
    return face * spec.thickness + letters * spec.relief


def stl_name(spec: TagSpec) -> str:
    """A filename stem taken from the first line of text."""
    first = next((line.strip() for line in spec.lines if line.strip()), "")
    words = "".join(c if c.isalnum() or c in "-_" else " " for c in first).split()
    return "-".join(words).lower() or "tag"


def _hole_fits(geo: TagGeometry) -> bool:
    assert geo.hole is not None
    return all(point_in_ring(point, geo.outline) for point in geo.hole)


def _min_clearance(ring: Ring, outline: Ring) -> float:
    return min(distance_to_ring(point, outline) for point in ring)


def _sample_letter_points(letters: list[Polygon], limit: int = 240) -> list[Point]:
    """A bounded sample of letter outline points, enough to spot overruns."""
    points = [point for outer, _ in letters for point in outer]
    if len(points) <= limit:
        return points
    step = math.ceil(len(points) / limit)
    return points[::step]
