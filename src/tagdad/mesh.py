"""A minimal triangle mesh with STL output.

Vertices are welded on insertion so the mesh can be checked for the property a
slicer cares about: every edge shared by exactly two triangles.
"""

from __future__ import annotations

import struct
from collections import Counter
from pathlib import Path

Vec3 = tuple[float, float, float]
Face = tuple[int, int, int]

_WELD_PLACES = 6


class Mesh:
    """Triangles in millimetres, +z up."""

    def __init__(self) -> None:
        self.vertices: list[Vec3] = []
        self.faces: list[Face] = []
        self._index: dict[tuple[int, int, int], int] = {}

    def __len__(self) -> int:
        return len(self.faces)

    def add_vertex(self, vertex: Vec3) -> int:
        key = tuple(round(c, _WELD_PLACES) for c in vertex)
        existing = self._index.get(key)  # type: ignore[arg-type]
        if existing is not None:
            return existing
        self._index[key] = len(self.vertices)  # type: ignore[index]
        self.vertices.append(vertex)
        return len(self.vertices) - 1

    def add_triangle(self, a: Vec3, b: Vec3, c: Vec3) -> None:
        face = (self.add_vertex(a), self.add_vertex(b), self.add_vertex(c))
        if len(set(face)) == 3:
            self.faces.append(face)

    def add_quad(self, a: Vec3, b: Vec3, c: Vec3, d: Vec3) -> None:
        self.add_triangle(a, b, c)
        self.add_triangle(a, c, d)

    def bounds(self) -> tuple[Vec3, Vec3]:
        if not self.vertices:
            raise ValueError("mesh is empty")
        axes = list(zip(*self.vertices, strict=True))
        return tuple(min(a) for a in axes), tuple(max(a) for a in axes)  # type: ignore[return-value]

    def volume_mm3(self) -> float:
        """Signed volume via the divergence theorem; positive for outward normals."""
        total = 0.0
        for i, j, k in self.faces:
            ax, ay, az = self.vertices[i]
            bx, by, bz = self.vertices[j]
            cx, cy, cz = self.vertices[k]
            total += (
                ax * (by * cz - bz * cy)
                - ay * (bx * cz - bz * cx)
                + az * (bx * cy - by * cx)
            )
        return total / 6.0

    def open_edges(self) -> list[tuple[int, int]]:
        """Edges not shared by exactly two triangles. Empty means watertight."""
        counts: Counter[tuple[int, int]] = Counter()
        for i, j, k in self.faces:
            for a, b in ((i, j), (j, k), (k, i)):
                counts[(a, b) if a < b else (b, a)] += 1
        return [edge for edge, count in counts.items() if count != 2]

    def is_watertight(self) -> bool:
        return not self.open_edges()

    def extend(self, other: Mesh) -> None:
        for i, j, k in other.faces:
            self.add_triangle(other.vertices[i], other.vertices[j], other.vertices[k])

    def write_stl(self, path: str | Path, name: str = "tagdad") -> Path:
        """Write a binary STL and return the path."""
        path = Path(path)
        with path.open("wb") as handle:
            handle.write(name.encode("ascii", "replace")[:80].ljust(80, b"\0"))
            handle.write(struct.pack("<I", len(self.faces)))
            for i, j, k in self.faces:
                a, b, c = self.vertices[i], self.vertices[j], self.vertices[k]
                handle.write(struct.pack("<3f", *_normal(a, b, c)))
                for vertex in (a, b, c):
                    handle.write(struct.pack("<3f", *vertex))
                handle.write(struct.pack("<H", 0))
        return path


def _normal(a: Vec3, b: Vec3, c: Vec3) -> Vec3:
    ux, uy, uz = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    vx, vy, vz = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    nx, ny, nz = (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)
    length = (nx * nx + ny * ny + nz * nz) ** 0.5
    return (0.0, 0.0, 0.0) if length == 0 else (nx / length, ny / length, nz / length)
