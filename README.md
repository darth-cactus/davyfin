# tagdad

A small desktop app for designing 3D-printable collar tags for cats and dogs.
Pick a blank, type the pet's name and your phone number, and export an STL you
can drop straight into a slicer.

![The tagdad editor](docs/editor.png)

## What it does

- Four blanks: circle, name plate, bone and heart, each sized in millimetres.
- Raised lettering in any TrueType font installed on your machine.
- A split-ring hole placed sensibly for the shape, and movable if you disagree.
- A live top-down preview that is drawn from the same geometry that gets
  exported, so what you see is what you print.
- Warnings for the mistakes that only show up after a failed print: text
  running off the edge, text sitting over the hole, walls too thin to print.
- Binary STL export, plus designs saved as JSON so you can come back to them.

Everything is in millimetres, the tag lies flat on the bed with the lettering
facing up, and no supports are needed.

## Install

```sh
python3 -m venv .venv
.venv/bin/pip install -e .
```

Pillow is the only runtime dependency. The editor also needs Tk, which ships
with most Python builds; on Debian and Ubuntu it is `apt install python3-tk`.

## Use it

Open the editor:

```sh
tagdad            # or: python -m tagdad
```

Or skip the window and export from the command line:

```sh
tagdad presets
tagdad export --preset "Dog - bone 40mm" -o rufus.stl
tagdad export --shape heart --width 26 --height 24 \
              --line Luna --line "555-0134" --letter-height 3.5 -o luna.stl
tagdad export --design rufus.json -o rufus.stl
```

`tagdad export --help` lists every override. Warnings go to stderr and do not
stop the export, so you can ignore the ones you disagree with.

Fonts are found automatically. To choose one yourself, use the `...` button in
the editor, `--font /path/to/font.ttf`, or set `TAGDAD_FONT`. `tagdad fonts`
lists what it can see.

## Printing notes

- 1.6-2.5 mm thick is the sweet spot: thinner tags bend, thicker ones are heavy
  on a cat's collar.
- 0.6-0.8 mm of relief reads well and survives a couple of years of wear.
- Letters below about 3 mm start to lose detail with a 0.4 mm nozzle.
- Leave at least 0.8 mm of material between the hole and the edge; the editor
  says so if you do not.

## How it works

```
TagSpec ──> shapes.py ────> outline ring ─┐
        └─> lettering.py ─> letter rings ─┴─> triangulate.py ─> extrude.py ─> mesh.py ─> .stl
```

The blanks are analytic outlines. The lettering takes the longer way round:
Pillow rasterises the text, marching squares walks the edge of the ink, the
staircase is simplified, and the resulting contours are nested so that the
counter of an "o" becomes a hole rather than a separate blob. Both kinds of
outline then go through the same ear-clipping triangulator and get extruded
into closed solids -- the slab from 0 to its thickness, the letters from there
up to the relief height.

Going via a raster is what lets any installed font work without parsing font
outlines. The cost is a resolution: `TagSpec.resolution` (20 px/mm by default)
sets how finely the ink is sampled, which is well under what a 0.4 mm nozzle
can resolve.

| Module | Job |
| --- | --- |
| `model.py` | The design: a `TagSpec`, its validation, JSON, and the presets |
| `shapes.py` | Blank outlines |
| `lettering.py` | Text to contours, via Pillow and marching squares |
| `geometry.py` | Rings, areas, containment, simplification |
| `triangulate.py` | Ear clipping with hole bridging |
| `extrude.py` | Outlines to closed solids |
| `mesh.py` | Welded triangle mesh and STL output |
| `build.py` | Spec to geometry to mesh, plus the design review |
| `gui/` | The Tk editor |
| `cli.py` | `tagdad export` and friends |

## Tests

```sh
.venv/bin/pip install -e ".[dev]"
.venv/bin/python -m pytest
```

The suite checks the things a bad tag would fail on: triangulated area matches
the polygon it came from, every exported mesh is watertight with outward
normals, awkward glyphs (`@`, `%`, accents, descenders) still come out
printable, and the editor survives half-typed numbers. GUI tests skip
themselves when there is no display.

## Not there yet

Starting small on purpose. The obvious next steps:

- Engraved (recessed) text as well as raised.
- A 3D preview instead of the flat top-down one.
- Per-line letter sizes, so the name can be bigger than the phone number.
- Icons, paw prints and QR codes alongside text.
- A chamfer on the tag edge so it does not print with a sharp lip.
