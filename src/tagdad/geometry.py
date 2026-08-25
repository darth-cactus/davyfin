"""Small 2-D geometry helpers shared by the shape, lettering and mesh code.

Coordinates are millimetres in the tag's own frame: +x right, +y up, origin at
the centre of the tag. A *ring* is a closed polygon given as an open list of
points -- the segment from the last point back to the first is implied.
"""

from __future__ import annotations

import math

Point = tuple[float, float]
Ring = list[Point]
# An outer ring plus the rings of any holes inside it.
Polygon = tuple[Ring, list[Ring]]


def signed_area(ring: Ring) -> float:
    """Twice-the-area shoelace sum, halved. Positive when the ring is CCW."""
    total = 0.0
    for i, (x0, y0) in enumerate(ring):
        x1, y1 = ring[(i + 1) % len(ring)]
        total += x0 * y1 - x1 * y0
    return total / 2.0


def is_ccw(ring: Ring) -> bool:
    return signed_area(ring) > 0.0


def orient(ring: Ring, ccw: bool) -> Ring:
    """Return the ring wound in the requested direction."""
    return list(ring) if is_ccw(ring) == ccw else list(reversed(ring))


def bounds(points: list[Point]) -> tuple[float, float, float, float]:
    """(min_x, min_y, max_x, max_y) of a point cloud."""
    if not points:
        raise ValueError("cannot take the bounds of an empty point list")
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return min(xs), min(ys), max(xs), max(ys)


def translate(ring: Ring, dx: float, dy: float) -> Ring:
    return [(x + dx, y + dy) for x, y in ring]


def point_in_ring(point: Point, ring: Ring) -> bool:
    """Ray-casting containment test. Points exactly on an edge are undefined."""
    x, y = point
    inside = False
    for i, (x0, y0) in enumerate(ring):
        x1, y1 = ring[(i - 1) % len(ring)]
        if (y0 > y) != (y1 > y):
            crossing_x = (x1 - x0) * (y - y0) / (y1 - y0) + x0
            if x < crossing_x:
                inside = not inside
    return inside


def distance_to_ring(point: Point, ring: Ring) -> float:
    """Shortest distance from a point to the ring's boundary."""
    px, py = point
    best = math.inf
    for i, (x0, y0) in enumerate(ring):
        x1, y1 = ring[(i + 1) % len(ring)]
        dx, dy = x1 - x0, y1 - y0
        length_sq = dx * dx + dy * dy
        t = 0.0 if length_sq == 0.0 else ((px - x0) * dx + (py - y0) * dy) / length_sq
        t = min(1.0, max(0.0, t))
        best = min(best, math.hypot(px - (x0 + t * dx), py - (y0 + t * dy)))
    return best


def clean_ring(ring: Ring, epsilon: float = 1e-9) -> Ring:
    """Drop repeated and collinear vertices.

    A collinear vertex is harmless on paper but makes the triangulator emit a
    zero-area triangle, which in turn leaves the extruded solid non-manifold.
    """
    points = [point for index, point in enumerate(ring) if point != ring[index - 1]]
    if len(points) < 3:
        return points
    kept = []
    for index, point in enumerate(points):
        before = points[index - 1]
        after = points[(index + 1) % len(points)]
        turn = (point[0] - before[0]) * (after[1] - before[1]) - (
            point[1] - before[1]
        ) * (after[0] - before[0])
        if abs(turn) > epsilon:
            kept.append(point)
    return kept if len(kept) >= 3 else points


def simplify(ring: Ring, tolerance: float) -> Ring:
    """Ramer-Douglas-Peucker simplification of a closed ring.

    Traced contours arrive as pixel staircases; dropping the redundant points
    keeps the exported mesh small without visibly changing the outline.
    """
    if tolerance <= 0.0 or len(ring) < 4:
        return list(ring)
    open_path = [*ring, ring[0]]
    kept = clean_ring(_rdp(open_path, tolerance)[:-1])
    return kept if len(kept) >= 3 else list(ring)


def _rdp(points: list[Point], tolerance: float) -> list[Point]:
    if len(points) < 3:
        return list(points)
    start, end = points[0], points[-1]
    farthest, max_distance = 0, -1.0
    for i in range(1, len(points) - 1):
        distance = _point_segment_distance(points[i], start, end)
        if distance > max_distance:
            farthest, max_distance = i, distance
    if max_distance <= tolerance:
        return [start, end]
    left = _rdp(points[: farthest + 1], tolerance)
    right = _rdp(points[farthest:], tolerance)
    return left[:-1] + right


def _point_segment_distance(point: Point, start: Point, end: Point) -> float:
    px, py = point
    x0, y0 = start
    x1, y1 = end
    dx, dy = x1 - x0, y1 - y0
    length_sq = dx * dx + dy * dy
    if length_sq == 0.0:
        return math.hypot(px - x0, py - y0)
    t = min(1.0, max(0.0, ((px - x0) * dx + (py - y0) * dy) / length_sq))
    return math.hypot(px - (x0 + t * dx), py - (y0 + t * dy))
