"""Rev E enclosure: rear cable entry and invisible, broad lid catches."""

import importlib.util
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location(
    "rev_d", HERE.parent/"改进面盖_RevD"/"面盖和开关支架源模型.py"
)
revd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(revd)
old = revd.old
cube, union = old.cube, old.union
W,D,H,SEAM,ROOF,FLOOR,WALL,EPS = old.W,old.D,old.H,old.SEAM,old.ROOF,old.FLOOR,old.WALL,old.EPS

PORT_X0,PORT_X1,PORT_Z = 89.0,118.0,3.6
LAND_Z = 7.6
PCB = (96.0,60.0,129.0,87.0)
CATCH_X,CATCH_LENGTH = 40,28
BOARD = old.BOARD
BOARD_TOP = BOARD["bottom_z_mm"]+1.6


def rear_port():
    # X/Z opening with rounded sill, extruded through the back side of the case.
    return old.rounded_rect(PORT_X0,PORT_Z,PORT_X1,SEAM+5,2.4,0,WALL+3).rotate(
        (90,0,0)
    ).translate((0,D+1,0))


def lower_shell():
    shell = old.rounded_rect(0,0,W,D,old.CORNER,0,SEAM)
    shell -= old.rounded_rect(WALL,WALL,W-WALL,D-WALL,old.CORNER-WALL,FLOOR,SEAM)
    for port in old.P["side_ports"][:2]:
        shell -= old.port(port["y"],port["half_w"],port["bottom"],port["shoulder"],port["side"])
    shell -= rear_port()
    # The two latches seat in broad, shallow recesses inside the wall, hidden from view.
    shell -= cube(CATCH_X-.9,1.63,24.60,CATCH_X+CATCH_LENGTH+.9,WALL+EPS,27.72)
    shell -= cube(CATCH_X-.9,D-WALL-EPS,24.60,CATCH_X+CATCH_LENGTH+.9,D-1.63,27.72)

    ox,oy=BOARD["origin_mm"]
    sx,sy=BOARD["size_mm"]
    bottom=BOARD["bottom_z_mm"]
    supports=[old.cylinder(x,y,FLOOR-EPS,3.35,bottom-FLOOR+EPS) for x,y in old.carrier_holes()]
    # Seat the rear edge under two wide roofs, then lower the front onto its supports.
    rear_y=oy+sy
    rear_hooks=[]
    for x in (21,73):
        hook_profile = old.np.array([
            [rear_y+.65, BOARD_TOP+.65], [rear_y+3.08, BOARD_TOP+.65],
            [rear_y+3.08, BOARD_TOP+2.8], [rear_y-1.15, BOARD_TOP+2.8],
            [rear_y-1.15, BOARD_TOP+2.45],
        ])
        hook = old.md.CrossSection([hook_profile]).extrude(9.8).rotate((90,0,90)).translate((x+.1,0,0))
        rear_hooks += [
            cube(x,rear_y+.7,FLOOR-EPS,x+10,rear_y+3.2,BOARD_TOP+2.25), hook,
        ]
    side_guides=[
        cube(x0,y,FLOOR-EPS,x1,y+8,BOARD_TOP+.5)
        for x0,x1 in ((ox-2.4,ox-.65),(ox+sx+.65,ox+sx+2.4)) for y in (24,48)
    ]
    front_guides=[
        cube(x,oy-2.4,FLOOR-EPS,x+8,oy-.65,BOARD_TOP+.35) for x in (23,67)
    ]
    # Height and side restraints for the rotated module. Gaps leave access to solder joints.
    pads=[cube(x,62,FLOOR-EPS,x+6,84,LAND_Z) for x in (99,121)]
    stops=[
        cube(95,64,FLOOR-EPS,96,80,LAND_Z+1.65),
        cube(129,64,FLOOR-EPS,130.2,80,LAND_Z+1.65),
        cube(97,58.8,FLOOR-EPS,103,60,LAND_Z+1.65),
        cube(121,58.8,FLOOR-EPS,127,60,LAND_Z+1.65),
    ]
    return union([shell,*supports,*rear_hooks,*side_guides,*front_guides,*pads,*stops])


def latch(back=False, tip_y=2.01):
    # A large tapered hook, one continuous part with the lid. The bevels distribute release force.
    section=[(3.08,24.72),(tip_y,26.07),(3.08,27.55),(3.08,ROOF+EPS),
             (5.38,ROOF+EPS),(5.38,25.08),(4.98,24.72)]
    if back:
        section=[(D-y,z) for y,z in section]
    else:
        section.reverse()
    return old.md.CrossSection([old.np.array(section)]).extrude(CATCH_LENGTH).rotate(
        (90,0,90)
    ).translate((CATCH_X,0,0))


def upper_shell(tip_y=2.01):
    lid = revd.lid_shell()
    lid -= cube(-EPS,-EPS,0,W+EPS,D+EPS,SEAM)
    # Restore the smooth Rev C surface inside the old external strap channels.
    patch = old.lid_shell()
    for x in revd.STRAP_X:
        for low,high in ((-EPS,7+EPS),(D-7-EPS,D+EPS)):
            lid += patch ^ cube(x-revd.STRAP_WIDTH/2-EPS,low,H-.60-EPS,
                                x+revd.STRAP_WIDTH/2+EPS,high,H+EPS)
    side_guides=[
        cube(x0,y0,SEAM-4.5,x1,y1,ROOF+EPS)
        for x0,y0,x1,y1 in ((2.98,58,5.18,72),(W-5.18,39,W-2.98,51))
    ]
    keepers=[cube(x-3.4,10.7,BOARD_TOP+.70,x+3.4,15.3,ROOF+EPS) for x in (13,86)]
    lid = union([lid,latch(tip_y=tip_y),latch(True,tip_y),*side_guides,*keepers])
    # Two small fingernail recesses at the seam keep the outside free of protruding hardware.
    for low,high in ((-EPS,1.12),(D-1.12,D+EPS)):
        lid -= cube(97,low,SEAM-EPS,113,high,SEAM+1.5)
    return lid


def check(base,lid,coupons):
    metrics={}
    for name,solid in (("base",base),("lid",lid),*coupons):
        assert str(solid.status())=="Error.NoError", (name,solid.status())
        m=old.mesh(solid)
        assert m.is_volume and m.is_watertight and len(solid.decompose())==1, (name,m.is_volume,m.is_watertight,len(solid.decompose()))
        metrics[name]={"size_mm":m.extents.round(3).tolist(),"volume_mm3":round(m.volume,2)}

    def free(label,a,b):
        v=round((a^b).volume(),6)
        assert v <= .0001, (label,v)
        metrics[label]=v

    free("Closed case interference mm3",base,lid)
    free("ST-LINK hatch fit mm3",lid,old.hatch())
    free("Button outer housing fit mm3",lid,revd.button())
    for label,dims in old.bounding_boxes().items():
        if label in {"AD8232 bay","AD8232 plug passage"}:
            continue
        free(label+" overlap mm3",base+lid,cube(*dims))

    x0,y0,x1,y1=PCB
    free("AD8232 board mounting envelope mm3",base+lid,cube(x0,y0,LAND_Z,x1,y1,LAND_Z+1.6))
    free("18 mm straight plug rear insertion mm3",base+lid,cube(97,85.7,5,115,D+16,23))
    free("18 mm plug lowered from above before closing mm3",base,cube(97,85.7,5,115,D+16,SEAM+5))
    assert PORT_X1-PORT_X0 == 29.0
    metrics["Rear open slot width and height mm"]=[PORT_X1-PORT_X0,round(SEAM-PORT_Z,2)]
    metrics["Nominal hook deflection on insertion mm"]=round(WALL-2.01,2)
    metrics["Carrier clearance above top mm"]=.7
    return metrics


def main(work):
    work.mkdir(parents=True,exist_ok=True)
    base,lid=lower_shell(),upper_shell()
    samples=[
        ("Rear plug opening and AD8232 platform",base^cube(84,58,-EPS,134,D+1,SEAM+EPS)),
        ("Lower half of lid catch",(base^cube(38,-EPS,23,70,8,SEAM+EPS)) + cube(38,0,22,70,5.2,23+EPS)),
        ("Upper half of lid catch",lid^cube(38,-EPS,24,70,8,H+EPS)),
    ]
    report=check(base,lid,samples)
    (work/"geometry-check.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    revd.export_3mf(work/"base.3mf","Rev E rear-entry base",[("Rev E rear-entry base",old.print_mesh(base),55,75)])
    revd.export_3mf(work/"lid.3mf","Rev E clean snap lid",[("Rev E clean snap lid",old.print_mesh(lid,True),55,75)])
    placements=((66,69),(125,70),(125,91))
    revd.export_3mf(work/"fit.3mf","Rev E actual fit samples",
        [(name,old.print_mesh(mesh,i==2),x,y) for i,((name,mesh),(x,y)) in enumerate(zip(samples,placements))])
    print(json.dumps(report,ensure_ascii=False))


if __name__=="__main__":
    main(Path(sys.argv[1]))