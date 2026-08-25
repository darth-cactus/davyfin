"""Turn a pet's name into printable outlines.

Pillow rasterises the text, marching squares walks the edge of the ink, and the
resulting contours become polygons the extruder can lift off the tag face. The
raster step is what lets any installed TrueType font work without a font-outline
parser of our own.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .geometry import Point, Polygon, Ring, orient, point_in_ring, signed_area, simplify

# Reference glyphs whose ink height defines "letter height" for the user.
# Flat-topped capitals only: round letters overshoot slightly and Q usually
# has a tail, either of which would quietly shrink everything else.
_CAP_SAMPLE = "HEFIT"
_MEASURE_SIZE = 100


@dataclass(frozen=True)
class TracedText:
    """Letter outlines centred on the origin, in millimetres."""

    polygons: list[Polygon]
    width: float
    height: float

    @property
    def is_empty(self) -> bool:
        return not self.polygons


def trace_text(
    lines: list[str],
    font_path: str | Path,
    letter_height: float,
    line_spacing: float = 1.45,
    resolution: float = 20.0,
    simplify_px: float = 0.55,
) -> TracedText:
    """Trace `lines` set in `font_path` at `letter_height` millimetres per capital."""
    text = [line for line in lines if line.strip()]
    if not text or letter_height <= 0:
        return TracedText([], 0.0, 0.0)

    font, cap_px = _fit_font(font_path, letter_height, resolution)
    mask, mask_width, mask_height = _render_mask(text, font, cap_px, line_spacing)
    if mask_width == 0 or mask_height == 0:
        return TracedText([], 0.0, 0.0)

    mm_per_px = letter_height / cap_px
    contours = [
        [_to_mm(point, mask_width, mask_height, mm_per_px) for point in loop]
        for loop in _trace_contours(mask, mask_width, mask_height)
    ]
    tolerance = simplify_px * mm_per_px
    contours = [simplify(loop, tolerance) for loop in contours if len(loop) >= 3]
    return TracedText(
        polygons=_nest(contours),
        width=mask_width * mm_per_px,
        height=mask_height * mm_per_px,
    )


def _fit_font(font_path: str | Path, letter_height: float, resolution: float):
    """Pick the pixel size that renders capitals at roughly `resolution` px/mm."""
    probe = ImageFont.truetype(str(font_path), _MEASURE_SIZE)
    box = probe.getbbox(_CAP_SAMPLE)
    cap_at_probe = max(1, box[3] - box[1])
    wanted_cap_px = max(8.0, letter_height * resolution)
    size = max(8, round(_MEASURE_SIZE * wanted_cap_px / cap_at_probe))
    font = ImageFont.truetype(str(font_path), size)
    box = font.getbbox(_CAP_SAMPLE)
    return font, max(1, box[3] - box[1])


def _render_mask(
    text: list[str], font: ImageFont.FreeTypeFont, cap_px: int, line_spacing: float
):
    """Draw the lines centred and baseline-spaced, then crop to the ink."""
    pitch = max(1, round(cap_px * line_spacing))
    widths = [max(1, round(font.getlength(line))) for line in text]
    canvas_width = max(widths) + 4 * cap_px
    canvas_height = pitch * len(text) + 4 * cap_px

    image = Image.new("L", (canvas_width, canvas_height), 0)
    draw = ImageDraw.Draw(image)
    for index, line in enumerate(text):
        baseline = 2 * cap_px + cap_px + index * pitch
        draw.text((canvas_width / 2, baseline), line, fill=255, font=font, anchor="ms")

    ink = image.getbbox()
    if ink is None:
        return [], 0, 0
    cropped = image.crop(ink)
    width, height = cropped.size
    pixels = cropped.load()
    mask = [bytearray(1 if pixels[x, y] >= 128 else 0 for x in range(width)) for y in range(height)]
    return mask, width, height


def _to_mm(point: tuple[float, float], width: int, height: int, mm_per_px: float) -> Point:
    """Pixel space (y down, origin top-left) to tag space (y up, origin centred)."""
    x, y = point
    return ((x - width / 2.0) * mm_per_px, (height / 2.0 - y) * mm_per_px)


# Marching-squares segments per cell, keyed by the corner mask
# TL=1, TR=2, BR=4, BL=8. Ambiguous cases 5 and 10 keep the ink 8-connected so
# a diagonal stem never gets pinched into two pieces.
_T, _R, _B, _L = "T", "R", "B", "L"
_CASES: dict[int, tuple[tuple[str, str], ...]] = {
    1: ((_T, _L),),
    2: ((_T, _R),),
    3: ((_L, _R),),
    4: ((_R, _B),),
    5: ((_T, _R), (_L, _B)),
    6: ((_T, _B),),
    7: ((_L, _B),),
    8: ((_L, _B),),
    9: ((_T, _B),),
    10: ((_T, _L), (_R, _B)),
    11: ((_R, _B),),
    12: ((_L, _R),),
    13: ((_T, _R),),
    14: ((_T, _L),),
}


def _trace_contours(
    mask: list[bytearray], width: int, height: int
) -> list[list[tuple[float, float]]]:
    """Closed pixel-space loops around every run of ink in the mask."""
    adjacency: dict[tuple[int, int], list[tuple[int, int]]] = {}

    def edge_point(cell_x: int, cell_y: int, side: str) -> tuple[int, int]:
        # Half-integer coordinates kept as ints so endpoints match exactly.
        if side == _T:
            return (2 * cell_x + 1, 2 * cell_y)
        if side == _B:
            return (2 * cell_x + 1, 2 * cell_y + 2)
        if side == _L:
            return (2 * cell_x, 2 * cell_y + 1)
        return (2 * cell_x + 2, 2 * cell_y + 1)

    def ink(x: int, y: int) -> int:
        # The mask is treated as if surrounded by blank pixels so loops close.
        if 0 <= x < width and 0 <= y < height:
            return mask[y][x]
        return 0

    for cell_y in range(-1, height):
        for cell_x in range(-1, width):
            case = (
                ink(cell_x, cell_y)
                | (ink(cell_x + 1, cell_y) << 1)
                | (ink(cell_x + 1, cell_y + 1) << 2)
                | (ink(cell_x, cell_y + 1) << 3)
            )
            for side_a, side_b in _CASES.get(case, ()):
                a = edge_point(cell_x, cell_y, side_a)
                b = edge_point(cell_x, cell_y, side_b)
                adjacency.setdefault(a, []).append(b)
                adjacency.setdefault(b, []).append(a)

    loops: list[list[tuple[float, float]]] = []
    used: set[tuple[tuple[int, int], tuple[int, int]]] = set()
    for start, neighbours in adjacency.items():
        for first in neighbours:
            if (start, first) in used:
                continue
            loop = _walk_loop(adjacency, used, start, first)
            if len(loop) >= 3:
                loops.append([(x / 2.0, y / 2.0) for x, y in loop])
    return loops


def _walk_loop(adjacency, used, start, first) -> list[tuple[int, int]]:
    loop = [start]
    current = first
    used.add((start, first))
    used.add((first, start))
    while current != start:
        loop.append(current)
        following = next(
            (n for n in adjacency[current] if (current, n) not in used), None
        )
        if following is None:
            break
        used.add((current, following))
        used.add((following, current))
        current = following
    return loop


def _nest(contours: list[Ring]) -> list[Polygon]:
    """Sort traced loops into outer contours and the counters inside them."""
    ordered = sorted(contours, key=lambda ring: abs(signed_area(ring)), reverse=True)
    polygons: list[Polygon] = []
    for ring in ordered:
        parent = _containing_index(ring, polygons)
        if parent is None:
            polygons.append((orient(ring, ccw=True), []))
        else:
            polygons[parent][1].append(orient(ring, ccw=False))
    return [(outer, holes) for outer, holes in polygons if len(outer) >= 3]


def _containing_index(ring: Ring, polygons: list[Polygon]) -> int | None:
    """Index of the smallest already-known polygon that encloses `ring`."""
    probe = ring[0]
    best, best_area = None, float("inf")
    for index, (outer, holes) in enumerate(polygons):
        if not point_in_ring(probe, outer):
            continue
        if any(point_in_ring(probe, hole) for hole in holes):
            continue  # sits inside a counter, so it is an island, not a hole
        area = abs(signed_area(outer))
        if area < best_area:
            best, best_area = index, area
    return best
