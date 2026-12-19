"""K2 bowed replacement band for the original Rev K (all measurements in mm).
The ring is printed flat, extruding along the assembly X axis. No support, no
ramp along X: both faces of the tongue are vertical and interchangeable.
"""
from pathlib import Path
import sys
THIS=Path(__file__).resolve().parent
FOLDER=THIS.parent
KDIR=FOLDER.parent
sys.path.insert(0,str(KDIR/'设计源文件'))
from case_k import H,W,D,RING_X,RW,rr,yz,b,cyl,md,join,base,lid,cap,mesh,norm,LCD_HOLES,at_band,to3mf
import numpy as np,json,math

thick=3.10
width=7.6
side=.35
head=.40
engagement=1.55
catch=engagement-head
arch=.80
relief=.70
span=42.
preload=arch-head
TOP=H+head
center=RING_X[0]-RW/2+(-.76+7.55)/2
def cosine_ramp(a,c,x):
    return .5-.5*math.cos(math.pi*max(0.,min(1.,(x-a)/(c-a))))
def rect(x,y,u,v,r):
    return md.CrossSection.square((u-x-2*r,v-y-2*r)).translate((x+r,y+r)).offset(r,circular_segments=64)
def shape(pts):
    return md.CrossSection([np.asarray(pts,dtype=float)],md.FillRule.EvenOdd)
def shape_ratio(y):
    return math.cos(math.pi*.5*min(1.,abs(y-D/2)/span))**2
def band():
    """Return the full band in use unloaded, bottom inner edges at zero, X starts at zero."""
    frame=rect(-side-thick,-thick,D+side+thick,TOP+thick,3.95)
    hole=rect(-side,0,D+side,TOP,.14)
    rim=frame-hole
    # Bow across 84 mm, flat feet at both ends. Outer relief reduces rocking.
    arc=[(float(y),shape_ratio(y)) for y in np.linspace(D/2-span,D/2+span,169)]
    rim+=shape([(6,-.2)]+[(y,arch*f) for y,f in arc]+[(90,-.2)])
    rim-=shape([(6,-thick-.2)]+[(y,relief*f-thick) for y,f in arc]+[(90,-thick-.2)])
    # Raised crown over two nail clearances. Keep more than 3 mm of material.
    crown=[(float(y),TOP+thick+1.25*cosine_ramp(17,30,min(y,D-y))) for y in np.linspace(17,79,125)]
    rim+=shape([(17,TOP+thick-.2)]+crown+[(79,TOP+thick-.2)])
    for c in [32.,64.]:
        lip=[(float(y),TOP+1.13*(.5+.5*math.cos(math.pi*(y-c)/7.5))) for y in np.linspace(c-7.5,c+7.5,49)]
        rim-=shape([(c-7.5,TOP-.2)]+lip+[(c+7.5,TOP-.2)])
    # The reliefs here are on the Y edges. They have no slope along the sliding direction X.
    shoulder=[(40.6,TOP+.13),(40.6,TOP),(40.97,TOP-.40),(40.97,H-catch+.28),(41.25,H-catch)]
    tongue=shape(shoulder+[(D-y,z) for y,z in shoulder[::-1]])
    result=(rim+tongue).simplify(1e-5).extrude(width).rotate((90,0,90))
    return result
def place(collar,idx,travel=0):
    # X symmetry verified independently in the fit audit.
    x=center-travel if not idx else W-center+travel
    return collar.translate((x-width/2,0,0))
def flat():
    return norm(band().rotate((0,-90,0)))
def build():
    item=flat()
    model=mesh(item)
    assert len(item.decompose())==1 and model.is_watertight and model.is_volume and model.is_winding_consistent
    assert np.allclose(model.extents,[TOP+2*thick+1.25,D+2*side+2*thick,width],atol=.001)
    print('Outer print extents',model.extents.round(3),'Volume',model.volume,flush=True)
    model.export(FOLDER/'K2_加紧套环_单只.stl')
    return model
if __name__=='__main__':build()
