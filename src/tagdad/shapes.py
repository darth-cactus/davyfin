"""Outlines for the tag blanks, centred on the origin and wound counter-clockwise.

Every generator takes the tag's overall width and height in millimetres so the
shapes stay interchangeable in the UI.
"""

from __future__ import annotations

import math

from .geometry import Ring, orient


def circle(diameter: float, segments: int = 96) -> Ring:
    radius = diameter / 2.0
    return [
        (
            radius * math.cos(2 * math.pi * i / segments),
            radius * math.sin(2 * math.pi * i / segments),
        )
        for i in range(segments)
    ]


def rounded_rect(
    width: float, height: float, radius: float, segments: int = 12
) -> Ring:
    """A name-plate blank. `radius` is clamped to the largest that fits."""
    radius = max(0.0, min(radius, width / 2.0, height / 2.0))
    half_w, half_h = width / 2.0, height / 2.0
    if radius == 0.0:
        return [(half_w, half_h), (-half_w, half_h), (-half_w, -half_h), (half_w, -half_h)]
    centres = [
        (half_w - radius, half_h - radius, 0.0),
        (-half_w + radius, half_h - radius, math.pi / 2),
        (-half_w + radius, -half_h + radius, math.pi),
        (half_w - radius, -half_h + radius, 3 * math.pi / 2),
    ]
    ring: Ring = []
    for cx, cy, start in centres:
        for i in range(segments + 1):
            angle = start + (math.pi / 2) * i / segments
            ring.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
    return ring


def bone(width: float, height: float, waist: float = 0.7, segments: int = 24) -> Ring:
    """A classic dog bone: four tangent lobes joined by a straight waist.

    `waist` is the waist height as a fraction of the lobe diameter, so 1.0 is a
    bone with no pinch at all and 0.0 pinches it down to nothing.
    """
    lobe = height / 4.0
    centre_x = max(lobe, width / 2.0 - lobe)
    half_waist = max(0.0, min(waist, 1.0)) * lobe
    # Where the top lobe meets the straight waist line y = half_waist.
    end_angle = math.pi - math.asin(max(-1.0, min(1.0, (half_waist - lobe) / lobe)))
    sweep = end_angle + math.pi / 2

    # The cardinal angles are forced into the sample so the bone really does
    # reach its full width and height rather than stopping just short.
    top = _arc(centre_x, lobe, lobe, -math.pi / 2, end_angle, segments, (0.0, math.pi / 2))
    top += _arc(
        -centre_x, lobe, lobe, math.pi - end_angle, math.pi - end_angle + sweep,
        segments, (math.pi / 2, math.pi),
    )
    bottom = [(x, -y) for x, y in reversed(top)][1:-1]
    return orient(top + bottom, ccw=True)


def _arc(
    centre_x: float, centre_y: float, radius: float,
    start: float, end: float, segments: int, required: tuple[float, ...] = (),
) -> Ring:
    """Points along an arc, always including any `required` angles it covers."""
    angles = {start + (end - start) * i / segments for i in range(segments + 1)}
    angles.update(angle for angle in required if start <= angle <= end)
    return [
        (centre_x + radius * math.cos(a), centre_y + radius * math.sin(a))
        for a in sorted(angles)
    ]


def heart(width: float, height: float, segments: int = 120) -> Ring:
    """The usual cardioid-ish heart curve, scaled to the requested box."""
    raw = []
    for i in range(segments):
        t = 2 * math.pi * i / segments
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        raw.append((x, y))
    xs = [p[0] for p in raw]
    ys = [p[1] for p in raw]
    scale_x = width / (max(xs) - min(xs))
    scale_y = height / (max(ys) - min(ys))
    offset_y = (max(ys) + min(ys)) / 2.0
    return orient([(x * scale_x, (y - offset_y) * scale_y) for x, y in raw], ccw=True)
