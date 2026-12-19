"""Removable carrier edge retainers for the existing Rev E base."""

import importlib.util
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location(
    "rev_e", HERE / "后出线卡扣外壳源模型.py"
)
reve = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reve)
old = reve.old
cube, union = reve.cube, reve.union

GUIDE_CENTERS = (27, 71)
TOP = reve.BOARD_TOP
GUIDE_FRONT, GUIDE_BACK = 7.6, 9.35
BOARD_FRONT = reve.BOARD["origin_mm"][1]
NOSE_END = BOARD_FRONT + 3.3
JAW_HALF_OPENING = 4.18


def retainer(opening, gap):
    # Seat over the left and right sides of the upright guide. The side arms
    # can flex independently, with the ribs aligned over the solid guide.
    roof = cube(-5.85, 5.9, TOP + .54, 5.85, NOSE_END, TOP + 2.4)
    right_arm = cube(JAW_HALF_OPENING, 6.75, TOP - 6.8, 5.75, 9.48, TOP + .6)
    left_arm = right_arm.mirror((1, 0, 0))
    front_shoulder = cube(-4.08, 5.9, TOP - .65, 4.08, 7.42, TOP + .6)
    rear_shoulder = cube(-3.85, 9.51, TOP - .35, 3.85, 9.98, TOP + .6)
    nose = cube(-3.85, BOARD_FRONT, TOP + gap, 3.85, NOSE_END, TOP + .6)
    frame = union([roof, left_arm, right_arm, front_shoulder, rear_shoulder, nose])
    if gap > .3:
        frame -= old.cylinder(0, 5.9, TOP - .7, 1.15, 3.2)
    # A shallow rib with a ramp at each end gives a controlled interference fit.
    # The x/z profile is extruded along the middle of the guide in y.
    rib_profile = old.np.array([
        (4.30, TOP - 6.02),
        (4.30, TOP - 3.38),
        (opening / 2, TOP - 4.18),
        (opening / 2, TOP - 5.22),
    ])
    right_rib = old.md.CrossSection([rib_profile]).extrude(1.48).rotate(
        (90, 0, 0)
    ).translate((0, 9.26, 0))
    return frame, union([frame, right_rib, right_rib.mirror((1, 0, 0))])


def verify(frame, clip, center, gap, base, lid):
    mesh = old.mesh(clip)
    assert mesh.is_volume and mesh.is_watertight and len(clip.decompose()) == 1
    frame = frame.translate((center, 0, 0))
    clip = clip.translate((center, 0, 0))
    guide = cube(center - 4, GUIDE_FRONT, reve.FLOOR - reve.EPS,
                 center + 4, GUIDE_BACK, TOP + .35)
    ox, oy = reve.BOARD["origin_mm"]
    sx, sy = reve.BOARD["size_mm"]
    board = cube(ox, oy, TOP - 1.6, ox + sx, oy + sy, TOP)
    assert (clip ^ lid).volume() < 1e-5
    assert (clip ^ board).volume() < 1e-5
    assert (clip ^ board.translate((0, 0, gap + .08))).volume() > 1
    assert (clip ^ base).volume() > 0
    other_base_geometry = base - guide
    for dz in (0, .25, .5, 1, 2, 3, 4, 5, 6, 7, 8, 10, 14, 28):
        offset = (0, 0, dz)
        assert (frame.translate(offset) ^ base).volume() < 1e-5, (center, dz)
        assert (clip.translate(offset) ^ other_base_geometry).volume() < 1e-5


def main(output):
    base, lid = reve.lower_shell(), reve.upper_shell(tip_y=2.20)
    items = []
    for row, (name, width, gap) in enumerate((
        ("Loose", 7.95, .43),
        ("Snug", 7.75, .18),
    )):
        frame, clip = retainer(width, gap)
        for column, center in enumerate(GUIDE_CENTERS):
            verify(frame, clip, center, gap, base, lid)
            mesh = old.print_mesh(clip, top_face_down=True)
            items.append((f"{name} {column + 1}", mesh, 100 + 23 * column, 100 + 23 * row))
        print(f"{name} pair: {mesh.extents.round(2).tolist()} mm, {gap:.2f} mm retention gap")
    reve.revd.export_3mf(output, "Rev E carrier edge retainers", items)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
