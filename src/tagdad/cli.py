"""Command line front end: export tags without opening the editor."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import build, fonts
from .model import Shape, TagSpec, presets


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.command == "export":
        return _export(args)
    if args.command == "presets":
        for name, spec in presets().items():
            print(f"{name:24} {spec.width:g} x {spec.height:g} mm  {spec.shape.label}")
        return 0
    if args.command == "fonts":
        for path in fonts.list_fonts():
            print(path)
        return 0
    return _gui()


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="tagdad", description=__doc__)
    sub = parser.add_subparsers(dest="command")
    sub.default = "gui"
    sub.add_parser("gui", help="open the tag editor (default)")
    sub.add_parser("presets", help="list the built-in tag presets")
    sub.add_parser("fonts", help="list TrueType fonts found on this machine")

    export = sub.add_parser("export", help="write an STL without opening the editor")
    export.add_argument("-o", "--out", type=Path, help="output .stl path")
    export.add_argument("--preset", help="start from a named preset")
    export.add_argument("--design", type=Path, help="start from a saved .json design")
    export.add_argument("--shape", choices=[s.value for s in Shape])
    export.add_argument("--width", type=float, help="overall width in mm")
    export.add_argument("--height", type=float, help="overall height in mm")
    export.add_argument("--thickness", type=float, help="tag thickness in mm")
    export.add_argument("--hole-diameter", type=float, help="split-ring hole in mm")
    export.add_argument("--line", action="append", dest="lines", help="a line of text (repeatable)")
    export.add_argument("--letter-height", type=float, help="capital height in mm")
    export.add_argument("--relief", type=float, help="how far letters stand proud, in mm")
    export.add_argument("--font", help="path to a .ttf/.otf font")
    export.add_argument("--save-design", type=Path, help="also write the design as json")
    return parser


def _spec_from_args(args: argparse.Namespace) -> TagSpec:
    if args.preset and args.design:
        raise SystemExit("use either --preset or --design, not both")
    if args.design:
        spec = TagSpec.load(args.design)
    elif args.preset:
        available = presets()
        if args.preset not in available:
            raise SystemExit(
                f"unknown preset {args.preset!r}; try: " + ", ".join(available)
            )
        spec = available[args.preset]
    else:
        spec = TagSpec()

    overrides = {
        "shape": Shape(args.shape) if args.shape else None,
        "width": args.width,
        "height": args.height,
        "thickness": args.thickness,
        "hole_diameter": args.hole_diameter,
        "lines": args.lines,
        "letter_height": args.letter_height,
        "relief": args.relief,
        "font_path": args.font,
    }
    return spec.replace(**{k: v for k, v in overrides.items() if v is not None})


def _export(args: argparse.Namespace) -> int:
    spec = _spec_from_args(args)
    try:
        geo = build.geometry(spec)
        mesh = build.build_mesh(spec, geo)
    except ValueError as error:
        print(f"tagdad: {error}", file=sys.stderr)
        return 1

    for note in build.review(spec, geo):
        print(f"warning: {note}", file=sys.stderr)

    out = args.out or Path(f"{build.stl_name(spec)}.stl")
    mesh.write_stl(out, name=build.stl_name(spec))
    print(
        f"{out}: {len(mesh)} triangles, "
        f"{spec.width:g} x {spec.height:g} x {spec.thickness + spec.relief:g} mm, "
        f"{mesh.volume_mm3() / 1000:.2f} cm3"
    )
    if args.save_design:
        spec.save(args.save_design)
        print(f"{args.save_design}: design saved")
    return 0


def _gui() -> int:
    try:
        from .gui.app import run
    except ImportError as error:  # pragma: no cover - depends on the install
        print(
            f"tagdad: the editor needs tkinter ({error}). On Debian/Ubuntu try "
            "'apt install python3-tk', or use 'tagdad export --help' instead.",
            file=sys.stderr,
        )
        return 1
    run()
    return 0
