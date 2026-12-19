"""Geometric fit check for K1 against the delivered Rev K STL housing. No force or material prediction."""
from band_k1 import *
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
def check():
    lo,hi=housing()
    ring=solid(FOLDER/'K1_防滑套环_单只.stl').rotate((0,90,0)).translate((0,-thick-side,TOP+thick+1.25))
    print('Assembled STL bounds in mm',lo.bounding_box(),hi.bounding_box(),ring.bounding_box())
    assert np.allclose(band().bounding_box(),ring.bounding_box(),atol=.0001)
    print('X positions from outer edge, mm',center-width/2,center+width/2)
    # Prescribed elastic lift of the centre rail, not a stress test.
    def lift(p):
        x,y,z=p
        bow=max(0.,1-((y-D/2)/(D/2))**2)**2
        return (x,y,z+1.85*bow*max(0.,min(1.,(z-38.)/14.)))
    raised=ring.refine_to_length(3.0).warp(lift)
    for end in (0,1):
        # Seated and shifted to either side within the designed play.
        for dx,dy,dz in [(0,0,0),(.40,.20,-.15),(-.40,-.20,-.15),(0,0,-.24)]:
            s=place(ring,end,dx).translate((0,dy,dz))
            print('end',end,'offset',dx,dy,dz,'collision with lid mm^3',round(overlap(s,hi),7))
            assert overlap(s,hi)<.0001
            assert overlap(s,lo)<.0001
        for dx in (-1.,1.):
            v=overlap(place(ring,end,dx).translate((0,0,0)),hi)
            print('Hard stop check at 1 mm shift, positive volume means blocked',end,dx,round(v,3))
            assert v>1.
        # Sweep lifted ring from 12 mm outside to its seat.
        for dist in np.linspace(0,12,25):
            s=place(raised,end,float(dist)).translate((0,0,-.05))
            assert overlap(s,hi)<.0001, (end,dist,overlap(s,hi))
        print('Raised top sweep clear at 0.5 mm steps for end',end)
    print('Screen fastener seat margin in X',min(x for x,y in LCD_HOLES)-2.8-center-width/2)
    print('UART opening margin in X',W-center-width/2-172.4)
    print('Passed in CAD only. Test physical retention and removal by hand.')
if __name__=='__main__':check()
