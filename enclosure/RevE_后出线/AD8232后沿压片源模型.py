"""Retrofit rear-slot saddle clips for the Rev E AD8232 platform."""

import importlib.util
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("reve",HERE/"后出线卡扣外壳源模型.py")
reve=importlib.util.module_from_spec(spec)
spec.loader.exec_module(reve)
old=reve.old
cube,union=reve.cube,reve.union
W,D,EPS=reve.W,reve.D,reve.EPS

# Clips mount on the two sides of the sill, to the left and right of the jack.
# Heights are measured upwards from the printed cradle; there is no board-contact screw.
def clip(side, clearance):
    board_top=reve.LAND_Z+1.6
    ledge=board_top+clearance
    x0,x1=(92.25,96.75) if side=="left" else (112.8,116.8)
    near,far=(87.55,90.07) if clearance<.65 else (87.37,90.15)
    saddle_z=4.0
    bar=cube(x0,near-1.4,saddle_z,x1,far+1.65,saddle_z+1.55)
    inside=cube(x0,near-1.4,2.62,x1,near,saddle_z+EPS)
    outside=cube(x0,far,.6,x1,far+1.65,saddle_z+EPS)
    if side=="left":
        upright=cube(92.25,85.9,saddle_z+1.15,95.6,87.14,ledge+2.25)
        arm=cube(93.2,82.5,ledge,99.3,87.14,ledge+2.25) - cube(96.8,85.55,ledge-EPS,99.4,87.2,ledge+2.4)
    else:
        upright=cube(115.22,87.26,saddle_z+1.15,116.8,89.65,ledge+2.5)
        # Extend the right wing inwards over the bare mounting corner, outside the plug channel.
        transition=cube(115.22,86.45,ledge,125.25,87.46,ledge+2.5)
        strut=cube(117.4,85.85,ledge+.35,125.67,87.46,ledge+2.5)
        arm=union([transition,strut,cube(124.65,82.5,ledge,128.6,87.46,ledge+2.5)])
    solid=union([bar,inside,outside,upright,arm])
    if side=="right":
        solid-=cube(x0-EPS,near-1.5,4.89,115.12,far+1.8,6.7)
    if clearance>.65:
        # A small witness mark on the outside distinguishes the taller pair after printing.
        solid-=old.cylinder((x0+x1)/2,far+1.35,2.15,.52,1.4)
    return solid


def check_clip(solid,base,lid,side,gap):
    m=old.mesh(solid)
    assert m.is_watertight and m.is_volume and len(solid.decompose())==1,(side,gap,"mesh")
    protected=[
        ("base",base),
        ("closed lid",lid),
        ("nominal module",cube(96,60,reve.LAND_Z,129,87,reve.LAND_Z+1.6)),
        ("18 mm plug approach",cube(97,85.7,5,115,D+16,23)),
    ]
    for label,envelope in protected:
        overlap=round((solid^envelope).volume(),6)
        assert overlap<=.0001,(side,gap,label,overlap)
    for dz in (0,.4,.8,1.2,2,4,8,16,32):
        v=(solid.translate((0,0,dz))^base).volume()
        assert v<=.0001,(side,gap,"installation path",dz,v)


def main(work):
    work.mkdir(parents=True,exist_ok=True)
    base,lid=reve.lower_shell(),reve.upper_shell()
    items=[]
    for row,(name,gap) in enumerate((("standard",.45),("high",.85))):
        for i,side in enumerate(("left","right")):
            solid=clip(side,gap)
            check_clip(solid,base,lid,side,gap)
            # Support is generated under the cantilever arms, away from PCB seat faces.
            mesh=old.print_mesh(solid.rotate((-90,0,0)))
            items.append((f"{name} {side} sill clip",mesh,72+21*i,74+22*row))
            print(name,side,mesh.extents.round(2).tolist())
    reve.revd.export_3mf(work/"clips.3mf","Rev E AD8232 rear slot retention",items)


if __name__=="__main__":
    main(Path(sys.argv[1]))