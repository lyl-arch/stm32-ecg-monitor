"""Extend only the exposed ends of the previously printed low-profile caps."""

import importlib.util
from pathlib import Path
import sys
from xml.etree import ElementTree
from zipfile import ZipFile


HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location(
    "rev_e", HERE / "后出线卡扣外壳源模型.py"
)
reve = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reve)
revd, old = reve.revd, reve.old

EXTENSION = .40
NS = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}


def narrow_cap():
    source = HERE.parent / "RevC_窄底按键帽_三种高度.3mf"
    with ZipFile(source) as archive:
        model = ElementTree.fromstring(archive.read("3D/3dmodel.model"))
    obj = model.find(".//m:object[@name='01 - Short - 1.4mm']", NS)
    vertices = old.np.array([
        [float(v.attrib[axis]) for axis in "xyz"]
        for v in obj.findall("m:mesh/m:vertices/m:vertex", NS)
    ])
    faces = [
        [int(face.attrib[k]) for k in ("v1", "v2", "v3")]
        for face in obj.findall("m:mesh/m:triangles/m:triangle", NS)
    ]
    original_height = vertices[:, 2].max()
    # Shift the existing top bevel and top face together. The stem sides
    # lengthen, with the original bottom and guide surfaces at full width.
    assert old.np.isclose(original_height, 4.8)
    top = vertices[:, 2] >= original_height - .25 - 1e-6
    vertices[top, 2] += EXTENSION
    mesh = old.trimesh.Trimesh(vertices, faces, process=True)
    assert old.np.allclose(mesh.extents, [3.7, 7.2, 5.2])
    return mesh


def round_cap(diameter, lid):
    original = revd.button(stem_diameter=diameter)
    z_top = reve.H + 1.2
    tip = old.cylinder(revd.X, revd.Y, z_top - reve.EPS,
                       diameter / 2, EXTENSION + reve.EPS)
    extended = original + tip
    assert (extended - original).volume() > 0
    assert (original - extended).volume() < 1e-5
    for travel in (0, .3, .6, .9, 1.2, 2, 4, 7, 12, 19):
        assert (lid ^ extended.translate((0, 0, -travel))).volume() < 1e-5
    mesh = old.print_mesh(extended)
    assert old.np.isclose(mesh.extents[2], 5.6)
    return mesh


def main(output):
    lid = reve.upper_shell(tip_y=2.21)
    caps = [
        ("01 Narrow Short +0.4 mm", narrow_cap(), 95, 100),
        ("02 Round Easy 5.4 +0.4 mm", round_cap(5.4, lid), 112, 100),
        ("03 Round Standard 5.8 +0.4 mm", round_cap(5.8, lid), 129, 100),
    ]
    for name, mesh, _, _ in caps:
        assert mesh.is_watertight and mesh.is_volume
        print(name, mesh.extents.round(2).tolist())
    revd.export_3mf(output, "ECG button caps raised by 0.4 mm", caps)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
