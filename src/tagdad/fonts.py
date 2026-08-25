"""Finding a TrueType font to engrave names with.

There is no font bundled with the project, so the first usable system font
wins unless TAGDAD_FONT points somewhere specific or the GUI picks one.
"""

from __future__ import annotations

import os
from pathlib import Path

ENV_VAR = "TAGDAD_FONT"

_SEARCH_DIRS = (
    "/usr/share/fonts",
    "/usr/local/share/fonts",
    "/Library/Fonts",
    "/System/Library/Fonts",
    "C:/Windows/Fonts",
    "~/.fonts",
    "~/Library/Fonts",
)

# Bold, wide faces read best at tag scale and print with fewer thin walls.
_PREFERRED = (
    "DejaVuSans-Bold.ttf",
    "LiberationSans-Bold.ttf",
    "Arialbd.ttf",
    "Arial Bold.ttf",
    "FreeSansBold.ttf",
    "NotoSans-Bold.ttf",
    "DejaVuSans.ttf",
    "LiberationSans-Regular.ttf",
    "Arial.ttf",
    "Helvetica.ttc",
)


class FontNotFoundError(RuntimeError):
    """Raised when no TrueType font could be located on this machine."""


def find_font() -> Path:
    """Best available font path, honouring $TAGDAD_FONT first."""
    override = os.environ.get(ENV_VAR)
    if override:
        path = Path(override).expanduser()
        if not path.is_file():
            raise FontNotFoundError(f"{ENV_VAR} points at {path}, which is not a file")
        return path

    available = list_fonts()
    by_name = {path.name.lower(): path for path in available}
    for name in _PREFERRED:
        match = by_name.get(name.lower())
        if match is not None:
            return match
    if available:
        return available[0]
    raise FontNotFoundError(
        "no TrueType font found; install one or set "
        f"{ENV_VAR}=/path/to/font.ttf"
    )


def list_fonts() -> list[Path]:
    """Every .ttf/.otf/.ttc under the usual font directories, sorted by name."""
    found: dict[str, Path] = {}
    for directory in _SEARCH_DIRS:
        root = Path(directory).expanduser()
        if not root.is_dir():
            continue
        for path in root.rglob("*"):
            if path.suffix.lower() in {".ttf", ".otf", ".ttc"} and path.is_file():
                found.setdefault(path.name.lower(), path)
    return [found[key] for key in sorted(found)]
