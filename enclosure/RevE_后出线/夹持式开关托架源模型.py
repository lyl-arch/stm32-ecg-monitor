"""Rev E side-grip switch trays for the existing 6 mm square tactile switch."""

import importlib.util
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("reve",HERE/"后出线卡扣外壳源模型.py")
reve=importlib.util.module_from_spec(spec)
spec.loader.exec_module(reve)
revd,old=reve.revd,reve.old
cube,union=reve.cube,reve.union
T=revd.TRAY_THICKNESS
X,Y,ROOF=revd.X,revd.Y,revd.ROOF
HEIGHT_CHOICES=[
    ("01 Standard riser 3.4 regular grip",3.4,5.84),
    ("02 Standard riser 3.4 easy grip",3.4,6.03),
    ("03 Low riser 2.0 regular grip",2.0,5.84),
    ("04 High riser 4.8 regular grip",4.8,5.84),
]


def gripping_wall(riser,gap,left):
    """Wide tapered jaw with a short inward rib; exposed lead positions stay open."""
    shoulder=T+riser
    grip=shoulder+1.15
    profile=[
        (5.27,T-.17), (6.48,T-.17), (6.48,T+.60),
        (4.76,shoulder+.10), (4.52,grip+1.02),
        (3.44,grip+1.02), (gap/2,grip+.32), (gap/2,grip-.18),
        (3.34,grip-.54), (3.42,shoulder-.25),
        (5.27,T+.47),
    ]
    if left:
        profile=[(-x,z) for x,z in reversed(profile)]
    return old.md.CrossSection([old.np.array(profile)]).extrude(3.1).rotate((90,0,0)).translate((0,1.55,0))


def holder(riser,gap):
    tray=revd.tray(riser)
    shoulder=T+riser
    stops=[
        cube(-1.88,3.24,T-.12,1.88,4.42,shoulder+1.75),
        cube(-1.88,-4.42,T-.12,1.88,-3.24,shoulder+1.75),
    ]
    return union([tray,*stops,gripping_wall(riser,gap,False),gripping_wall(riser,gap,True)])


def check(lid,part,riser,gap):
    mesh=old.mesh(part)
    assert mesh.is_watertight and mesh.is_volume and len(part.decompose())==1
    transform=(X,Y,ROOF-revd.SLOT_OUTER_DEPTH)
    seated=part.translate(transform)
    for slide in range(-15,1):
        moved=seated.translate((0,slide,0))
        assert (moved ^ lid).volume() < .0001,(riser,gap,slide,"lid")
        assert (moved ^ revd.button()).volume() < .0001,(riser,gap,slide,"cap")
    for travel in (0,.3,.6):
        assert (seated ^ revd.button().translate((0,0,-travel))).volume() < .0001
    shoulder=T+riser
    for x0,x1 in ((-5.1,-3.05),(3.05,5.1)):
        for y0,y1 in ((-3,-1.72),(1.72,3)):
            leads=cube(x0,y0,T+.05,x1,y1,shoulder+.6)
            assert (part ^ leads).volume() < .0001,"lead clearance"
    return mesh


def main(work):
    work.mkdir(parents=True,exist_ok=True)
    lid=reve.upper_shell()
    parts=[]
    for i,(name,riser,gap) in enumerate(HEIGHT_CHOICES):
        part=holder(riser,gap)
        mesh=check(lid,part,riser,gap)
        parts.append((name,old.print_mesh(part),55+23*(i%2),70+22*(i//2)))
        print(name,mesh.extents.round(2).tolist())
    revd.export_3mf(work/"holder.3mf","Rev E captive tactile switch trays",parts)


if __name__=="__main__":
    main(Path(sys.argv[1]))