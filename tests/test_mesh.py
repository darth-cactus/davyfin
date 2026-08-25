import struct

import pytest

from tagdad.extrude import extrude, extrude_all
from tagdad.mesh import Mesh

SQUARE = [(0.0, 0.0), (2.0, 0.0), (2.0, 2.0), (0.0, 2.0)]
INNER = [(0.5, 0.5), (0.5, 1.5), (1.5, 1.5), (1.5, 0.5)]


def test_vertices_are_welded_on_insertion():
    mesh = Mesh()
    mesh.add_triangle((0, 0, 0), (1, 0, 0), (0, 1, 0))
    mesh.add_triangle((0, 0, 0), (0, 1, 0), (-1, 0, 0))
    assert len(mesh.vertices) == 4
    assert len(mesh) == 2


def test_degenerate_triangles_are_not_stored():
    mesh = Mesh()
    mesh.add_triangle((0, 0, 0), (1, 0, 0), (1, 0, 0))
    assert len(mesh) == 0


def test_a_box_is_watertight_and_has_the_expected_volume():
    mesh = extrude((SQUARE, []), 0.0, 3.0)
    assert mesh.is_watertight()
    assert mesh.volume_mm3() == pytest.approx(12.0)
    assert mesh.bounds() == ((0.0, 0.0, 0.0), (2.0, 2.0, 3.0))


def test_a_hole_is_subtracted_from_the_volume():
    mesh = extrude((SQUARE, [INNER]), 0.0, 3.0)
    assert mesh.is_watertight()
    assert mesh.volume_mm3() == pytest.approx(9.0)


def test_normals_point_outwards_whatever_the_input_winding():
    mesh = extrude((list(reversed(SQUARE)), [list(reversed(INNER))]), 0.0, 3.0)
    assert mesh.volume_mm3() > 0


def test_extrude_rejects_a_zero_height_slab():
    with pytest.raises(ValueError):
        extrude((SQUARE, []), 1.0, 1.0)


def test_extrude_all_stacks_solids_into_one_mesh():
    far = [(x + 10, y) for x, y in SQUARE]
    mesh = extrude_all([(SQUARE, []), (far, [])], 0.0, 1.0)
    assert mesh.is_watertight()
    assert mesh.volume_mm3() == pytest.approx(8.0)


def test_written_stl_round_trips(tmp_path):
    mesh = extrude((SQUARE, [INNER]), 0.0, 3.0)
    path = mesh.write_stl(tmp_path / "box.stl", name="box")
    data = path.read_bytes()

    count = struct.unpack("<I", data[80:84])[0]
    assert data[:3] == b"box"
    assert count == len(mesh)
    assert len(data) == 84 + 50 * count

    corners = []
    for index in range(count):
        offset = 84 + 50 * index
        values = struct.unpack("<12f", data[offset : offset + 48])
        corners.extend([values[3:6], values[6:9], values[9:12]])
    assert min(c[2] for c in corners) == pytest.approx(0.0)
    assert max(c[2] for c in corners) == pytest.approx(3.0)


def test_empty_mesh_has_no_bounds():
    with pytest.raises(ValueError):
        Mesh().bounds()
