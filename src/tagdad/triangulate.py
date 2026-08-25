"""Turn a polygon with holes into triangles.

Holes are stitched into the outer ring with zero-width bridges and the result
is ear-clipped. That is enough for the shapes this project deals with: tag
outlines, split-ring holes and traced letter contours.

Sliver triangles are kept rather than filtered out. They carry no area, but
they do carry edges, and dropping them would leave the extruded solid with
T-junctions along any run of collinear points.
"""

from __future__ import annotations

import math

from .geometry import Point, Ring, orient, point_in_ring, signed_area

Triangle = tuple[Point, Point, Point]

_EPS = 1e-12


def triangulate(outer: Ring, holes: list[Ring] | None = None) -> list[Triangle]:
    """Triangulate `outer` (CCW) minus `holes`, returning CCW triangles."""
    if len(outer) < 3:
        raise ValueError("an outer ring needs at least 3 points")
    ring = orient(outer, ccw=True)
    for hole in sorted(holes or [], key=lambda h: -max(p[0] for p in h)):
        if len(hole) >= 3:
            ring = _splice_hole(ring, orient(hole, ccw=False))
    return _ear_clip(ring)


def _splice_hole(ring: Ring, hole: Ring) -> Ring:
    """Join `hole` to `ring` with a two-sided bridge, yielding one simple ring."""
    entry = max(range(len(hole)), key=lambda i: hole[i][0])
    rotated = hole[entry:] + hole[:entry]
    bridge = _find_bridge(ring, rotated[0], hole)
    return ring[: bridge + 1] + rotated + [rotated[0]] + ring[bridge:]


def _find_bridge(ring: Ring, hole_point: Point, hole: Ring) -> int:
    """Index of the ring vertex to bridge `hole_point` to."""
    candidate = _ray_candidate(ring, hole_point)
    if candidate is not None and _bridge_is_clear(ring, hole, hole_point, candidate):
        return candidate
    order = sorted(range(len(ring)), key=lambda i: math.dist(ring[i], hole_point))
    for index in order:
        if _bridge_is_clear(ring, hole, hole_point, index):
            return index
    # Nothing was provably clear (near-degenerate input); the nearest vertex is
    # still the least bad choice and keeps the triangulation moving.
    return order[0]


def _ray_candidate(ring: Ring, hole_point: Point) -> int | None:
    """Cast +x from `hole_point` and return the nearest hit edge's outer vertex."""
    hx, hy = hole_point
    best_x, best_index = math.inf, None
    for i, (x0, y0) in enumerate(ring):
        x1, y1 = ring[(i + 1) % len(ring)]
        if (y0 > hy) == (y1 > hy):
            continue
        x = x0 + (hy - y0) * (x1 - x0) / (y1 - y0)
        if hx <= x < best_x:
            best_x = x
            best_index = i if x0 > x1 else (i + 1) % len(ring)
    return best_index


def _bridge_is_clear(ring: Ring, hole: Ring, hole_point: Point, index: int) -> bool:
    """True when the bridge segment stays inside the ring and crosses nothing."""
    target = ring[index]
    if target == hole_point:
        return False
    for edges in (ring, hole):
        for i, start in enumerate(edges):
            end = edges[(i + 1) % len(edges)]
            # Traced contours sit on a grid, so a bridge often runs exactly
            # through a vertex. That touch is not a crossing, but it still
            # ruins the ring, so reject it explicitly.
            if start not in (hole_point, target) and _point_on_segment(
                start, hole_point, target
            ):
                return False
            if start in (hole_point, target) or end in (hole_point, target):
                continue
            if _segments_cross(hole_point, target, start, end):
                return False
    midpoint = ((hole_point[0] + target[0]) / 2, (hole_point[1] + target[1]) / 2)
    return point_in_ring(midpoint, ring) and not point_in_ring(midpoint, hole)


def _point_on_segment(point: Point, start: Point, end: Point) -> bool:
    if abs(_cross(start, end, point)) > _EPS:
        return False
    return (
        min(start[0], end[0]) - _EPS <= point[0] <= max(start[0], end[0]) + _EPS
        and min(start[1], end[1]) - _EPS <= point[1] <= max(start[1], end[1]) + _EPS
    )


def _cross(o: Point, a: Point, b: Point) -> float:
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def _segments_cross(a: Point, b: Point, c: Point, d: Point) -> bool:
    """Proper intersection test -- segments merely touching do not count."""
    d1, d2 = _cross(c, d, a), _cross(c, d, b)
    d3, d4 = _cross(a, b, c), _cross(a, b, d)
    return ((d1 > _EPS) != (d2 > _EPS)) and ((d3 > _EPS) != (d4 > _EPS))


def _ear_clip(ring: Ring) -> list[Triangle]:
    points = list(ring)
    indices = list(range(len(points)))
    triangles: list[Triangle] = []
    while len(indices) > 3:
        clipped = _clip_one_ear(points, indices, require_empty=True)
        if clipped is None:
            # Numerically awkward ring: force progress rather than spinning
            # forever, accepting a slightly worse triangle fan.
            clipped = _clip_one_ear(points, indices, require_empty=False)
        if clipped is None:
            break
        triangles.append(clipped)
    if len(indices) == 3:
        triangles.append(tuple(points[i] for i in indices))  # type: ignore[arg-type]
    return triangles


def _clip_one_ear(
    points: list[Point], indices: list[int], require_empty: bool
) -> Triangle | None:
    for position in range(len(indices)):
        prev = points[indices[position - 1]]
        current = points[indices[position]]
        following = points[indices[(position + 1) % len(indices)]]
        if _cross(prev, current, following) <= _EPS:
            continue
        if require_empty and not _triangle_is_empty(points, indices, position):
            continue
        indices.pop(position)
        return (prev, current, following)
    if not require_empty:
        # Every remaining corner is reflex or degenerate; drop one to converge.
        indices.pop(0)
    return None


def _triangle_is_empty(points: list[Point], indices: list[int], position: int) -> bool:
    a = points[indices[position - 1]]
    b = points[indices[position]]
    c = points[indices[(position + 1) % len(indices)]]
    for offset, index in enumerate(indices):
        if offset in _ear_positions(position, len(indices)):
            continue
        point = points[index]
        if point in (a, b, c):
            continue
        if _point_in_triangle(point, a, b, c):
            return False
    return True


def _point_in_triangle(p: Point, a: Point, b: Point, c: Point) -> bool:
    """Inclusive of the boundary: a point sitting on an edge still blocks the ear."""
    return (
        _cross(a, b, p) >= -_EPS and _cross(b, c, p) >= -_EPS and _cross(c, a, p) >= -_EPS
    )


def _ear_positions(position: int, count: int) -> tuple[int, int, int]:
    return ((position - 1) % count, position, (position + 1) % count)


def polygon_area(outer: Ring, holes: list[Ring] | None = None) -> float:
    """Area of the outer ring less its holes -- handy for verifying meshes."""
    area = abs(signed_area(outer))
    for hole in holes or []:
        area -= abs(signed_area(hole))
    return area
