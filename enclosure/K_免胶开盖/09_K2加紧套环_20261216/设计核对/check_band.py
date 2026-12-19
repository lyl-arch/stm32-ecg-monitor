"""Geometric fit check for K2 against the delivered Rev K STL housing. No force or material prediction."""
from band_k2 import *
import trimesh
def solid(path):
    m=trimesh.load(path)
    assert m.is_watertight and m.is_volume
    s=md.Manifold(md.Mesh64(np.ascontiguousarray(m.vertices,dtype=np.float64),np.ascontiguousarray(m.faces,dtype=np.uint64)))
    assert str(s.status())=='Error.NoError'
    return s
def overlap(a,b):
    v=a^b
    assert str(v.status())=='Error.NoError'
    return abs(v.volume())
def housing():
    bottom=solid(KDIR/'单件_STL'/'01 Base.stl')
    cover=solid(KDIR/'单件_STL'/'02 Lid face down.stl').rotate((180,0,0)).translate((0,D,H))
    return bottom,cover
def deformed(ring,deflection,up=0.,bias=0.):
    # Prescribed lower-beam deflection profile, only a geometric hypothesis.
    # Flat ends stand on the table. Upper rail is flexed only during assembly.
    def move(p):
        x,y,z=p
        s=max(0.,1-abs(y-D/2)/span)
        lower=s*s*(3.-2.*s)*max(0.,min(1.,(12.-z)/8.))
        upper=max(0.,1-((y-D/2)/(D/2))**2)**2 * max(0.,min(1.,(z-38.)/14.))
        return (x,y,z-head+bias-deflection*lower+up*upper)
    return ring.warp(move)
def check():
    lo,hi=housing()
    src=solid(FOLDER/'K2_加紧套环_单只.stl').rotate((0,90,0)).translate((0,-thick-side,TOP+thick+1.25))
    assert np.allclose(band().bounding_box(),src.bounding_box(),atol=.0001)
    print('bounds in mm: case bottom, cover and free band',lo.bounding_box(),hi.bounding_box(),src.bounding_box())
    print('X from end, mm',center-width/2,center+width/2)
    print('Nominal H, free H at pads, nominal deflection',H,TOP-arch,preload)
    print('Total side clearance',2*side,'X clearance in slot',8.31-width,'remaining slot depth',1.85-engagement)
    sy=np.linspace(0,96,4097)
    s=np.clip(1-np.abs(sy-48)/span,0.,1.)
    f=s*s*(3-2*s)
    curv=np.array([shape_ratio(y) for y in sy])
    print('Bottom face to table at centre in test',relief-preload)
    assert (relief*curv-preload*f).min()>-1e-6
    assert (arch*curv-head-preload*f).max()<1e-6
    ref=src.refine_to_length(2.5)
    seated=deformed(ref,preload)
    lifted=deformed(ref,preload+.13,2.0,.055)
    for end in (0,1):
        # Unflexed part should project into the floor by the preload.
        projection=place(src,end).translate((0,0,-head))^lo
        assert abs(projection.bounding_box()[5]-preload)<.001
        print('Measured from STL, nominal interference in mm',end,projection.bounding_box()[5])
        for dx,dy in [(0,0),(.25,.20),(-.25,-.20)]:
            m=place(seated,end,dx).translate((0,dy,0))
            a,c=overlap(m,hi),overlap(m,lo)
            print('end',end,'shift',dx,dy,'seated volume overlap mm^3',round(a,7),round(c,7))
            assert a<.0005 and c<.0005
        for dx in (-.6,.6):
            v=overlap(place(seated,end,dx),hi)
            print('Hard stop at 0.6 mm lateral shift, positive volume means blocked',end,dx,round(v,3))
            assert v>1.
        for dist in np.linspace(0,12,25):
            m=place(lifted,end,float(dist))
            assert overlap(m,hi)<.0001 and overlap(m,lo)<.0001, (end,dist,overlap(m,hi),overlap(m,lo))
        print('Entry/exit clear at 0.5 mm steps with prescribed 2 mm top lift, end',end)
    print('Screen fastener seat margin in X',min(x for x,y in LCD_HOLES)-2.8-center-width/2)
    print('UART opening margin in X',W-center-width/2-172.4)
    print('Geometry only. Force, printer error, strength and physical retention are not verified.')
if __name__=='__main__':check()
