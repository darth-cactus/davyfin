"""Lift 2-D outlines into solid slabs."""

from __future__ import annotations

from .geometry import Polygon, Ring, clean_ring, orient
from .mesh import Mesh
from .triangulate import triangulate


def extrude(polygon: Polygon, z_bottom: float, z_top: float, mesh: Mesh | None = None) -> Mesh:
    """Extrude one polygon-with-holes between two heights into a closed solid."""
    if z_top <= z_bottom:
        raise ValueError("z_top must be above z_bottom")
    mesh = mesh if mesh is not None else Mesh()
    outer = clean_ring(orient(polygon[0], ccw=True))
    holes = [clean_ring(orient(hole, ccw=False)) for hole in polygon[1]]
    holes = [hole for hole in holes if len(hole) >= 3]
    if len(outer) < 3:
        return mesh

    for a, b, c in triangulate(outer, holes):
        mesh.add_triangle((*a, z_top), (*b, z_top), (*c, z_top))
        mesh.add_triangle((*a, z_bottom), (*c, z_bottom), (*b, z_bottom))

    for ring in [outer, *holes]:
        _add_walls(mesh, ring, z_bottom, z_top)
    return mesh


def extrude_all(
    polygons: list[Polygon], z_bottom: float, z_top: float, mesh: Mesh | None = None
) -> Mesh:
    mesh = mesh if mesh is not None else Mesh()
    for polygon in polygons:
        extrude(polygon, z_bottom, z_top, mesh)
    return mesh


def _add_walls(mesh: Mesh, ring: Ring, z_bottom: float, z_top: float) -> None:
    """Skirt one ring. A CCW ring faces outward, a CW ring faces into a hole."""
    for i, start in enumerate(ring):
        end = ring[(i + 1) % len(ring)]
        mesh.add_quad(
            (*start, z_bottom), (*end, z_bottom), (*end, z_top), (*start, z_top)
        )
