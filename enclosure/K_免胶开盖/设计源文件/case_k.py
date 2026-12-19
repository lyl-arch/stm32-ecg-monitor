"""Rev K, millimetres. X right, Y rear, Z up. SICHIRAY horizontal header.
Run from this directory with Python 3.12 + numpy, trimesh, shapely and manifold3d.
On this computer package copies already exist under 盒子设计. All parts built in assembly coordinates.
"""
import sys, json, math, zipfile, xml.etree.ElementTree as ET
from pathlib import Path
HERE=Path(__file__).resolve().parent
OUT=HERE.parent
ROOT=OUT.parent.parent
deps=ROOT/'盒子设计'/'新版全包外壳_60x32'/'build_deps'
if deps.exists():sys.path.insert(0,str(deps))
import numpy as np, manifold3d as md, trimesh
from shapely.geometry import Polygon, LineString
from shapely.ops import unary_union
from shapely.geometry.polygon import orient
W,D,H=188.,96.,60.4
R,T,F,S=8.,2.4,2.0,30.
BWT=2.1
Z=H-T
E=.04
X,Y=10.,(D-62.195)/2
BX,BY,BZ=88.9,62.195,13.6
AX,AY,AZ=133.,75.2,10.6
RX,RY=133.,20.
LX,LY=51.,43.
KX,KY=125.,44.
KEY_D=5.4
CX=168.0
LCD_HOLES=[(LX+i*25.75,LY+j*14.5) for i in (-1,1) for j in (-1,1)]
B_HOLES=[(X+i,Y+j) for i in (3.81,85.09) for j in (3.81,58.385)]
RING_X = (9.2,178.8)
RW=10.4
RI=H+1.05
RT=2.85
def b(x,y,z,u,v,w):
    assert min(u-x,v-y,w-z)>0,(x,y,z,u,v,w)
    return md.Manifold.cube((u-x,v-y,w-z)).translate((x,y,z))
def cb(x,y,z,w,d,h): return b(x-w/2,y-d/2,z,x+w/2,y+d/2,z+h)
def cyl(x,y,z,r,h):return md.Manifold.cylinder(h,r,circular_segments=48).translate((x,y,z))
def rr(x,y,u,v,r,z,t):
    return md.CrossSection.square((u-x-2*r,v-y-2*r)).translate((x+r,y+r)).offset(r,circular_segments=64).extrude(t).translate((0,0,z))
def join(*p):return md.Manifold.batch_boolean(list(p),md.OpType.Add)
def yz(pts,x,length):
    return md.CrossSection([np.asarray(pts,dtype=float)],md.FillRule.EvenOdd).extrude(length).rotate((90,0,90)).translate((x,0,0))
def xz(pts,y,length):
    return md.CrossSection([np.asarray(pts,dtype=float)],md.FillRule.EvenOdd).extrude(length).rotate((90,0,0)).translate((0,y+length,0))
def engrave(shape,z,h):
    rings=[]
    for p in ([shape] if shape.geom_type=='Polygon' else shape.geoms):
        p=orient(p,1)
        rings.extend(np.array(r.coords[:-1]) for r in [p.exterior,*p.interiors])
    return md.CrossSection(rings,md.FillRule.NonZero).extrude(h).translate((0,0,z))
def stroke(pts,r):return LineString(pts).buffer(r,quad_segs=5)
# Rounded monoline lettering and the two lightning bolts of the Rev C carrier.
letters={'E':'404000000444 0222','G':'440400404222','C':'44040040','M':'0004224440','O':'103041433414030110','D':'00042443412300','U':'040110304144','S':'440402424000','B':'0004344322413000 0222','L':'040040','Y':'042244 2220','A':'002440 1232','R':'000434432202 2240','T':'0444 2420','P':'000434434202'}
letters['D']='00043443413000'
letters['E']='44040040 0232'
letters['R']='000434433202 2240'
letters['G']='440400404222'
def marks(s,x,y,sc=1):
    parts=[]
    for i,ch in enumerate(s):
        if ch==' ':continue
        for seg in letters[ch].split():
            parts.append(stroke([(x+(i*6+int(a))*sc,y+int(c)*sc) for a,c in zip(seg[::2],seg[1::2])],.43*sc))
    return parts
def decorations():
    shapes=[*marks('ECG',31,78,1.32),*marks('MODE',113.45,29,1.05),
        *marks('USB',24.5,70.2,.84),*marks('LEAD',115,85,.82),*marks('UART',151,85,.82)]
    t=np.linspace(0,2*np.pi,81)
    shapes.append(Polygon(zip(124.8+.29*16*np.sin(t)**3,
                     69+.29*(13*np.cos(t)-5*np.cos(2*t)-2*np.cos(3*t)-np.cos(4*t)))))
    for dx in (-8.4,8.4):
        shapes.append(Polygon([(124.8+dx+u,69+v) for u,v in [(-1,4),(1.8,4),(.25,1),(2.4,1),(-2,-4.1),(-1,-1),(-2.5,-1)]]))
    shapes.append(stroke([(22,17),(39,17),(42,19),(45,17),(48,17),(51,12),(54,23),(57,15),(60,17),(64,17),(68,19),(72,17),(80,17)],.58))
    for cx in [22,80]:shapes.append(LineString([(cx,17),(cx+.01,17)]).buffer(1.22))
    return engrave(unary_union(shapes),H-.6,.9)
# Both service collars are the same solid. Positive local x points toward the screen/centre.
# Print local x vertical. The blunt outside face (x=0) is on the bed; the ramp faces inward.
def service_band():
    frame=rr(-.8-RT,-RT,D+.8+RT,RI+RT,4.1,0,RW)
    bore=rr(-.8,0,D+.8,RI,.36,-.12,RW+.24)
    rim=(frame-bore).rotate((90,0,90))
    # Broad key on the inner surface, rides over the side under gentle bowing.
    key=xz([(0,RI+.14),(0,H-1.2),(3.0,H-1.2),(7.25,RI+.14)],41,14)
    return (rim+key).simplify(.00001)
def at_band(part,side,travel=0):
    sign=1 if side==0 else -1
    return (part if side==0 else part.mirror((1,0,0))).translate((RING_X[side]-sign*(RW/2+travel),0,0))
def mounted(side,travel=0):
    return at_band(service_band(),side,travel)
def seat_core():
    # Shallow stop and separate access scallop under the band. Solid backing under both.
    groove=rr(-.76,39.25,7.55,56.75,.85,H-1.85,2.1)
    grip=rr(6.8,26.4,17.4,37.2,2.2,H-1.45,1.8)
    back=join(rr(-2.1,37.5,8.95,58.35,2,Z-1.45,1.55),
              rr(5.2,24.8,18.8,38.8,2,Z-1.45,1.55))
    return back,join(groove,grip)
def base():
    p=rr(0,0,W,D,R,0,S)-rr(BWT,BWT,W-BWT,D-BWT,R-BWT,F,S)
    # Open to seam so a plug can be placed while the housing is open.
    p-=b(-1,36.8,16,4,59.2,S+1)
    p-=b(115.2,92,5.6,136,99,S+1)
    p-=b(CX-4.4,92,4.4,CX+4.4,99,S+1)
    add=[p]
    # Carrier on four corner lands with a closed floor. No press fit.
    for x,y in B_HOLES:
        add.append(cyl(x,y,F-E,3.9,BZ-F+E))
    for x in (X-1.95,X+BX+1.95):
        for y in (Y+7.8,Y+BY-7.8):add.append(cb(x,y,F-E,2.3,12,17.8-F+E))
    for y in (Y-1.95,Y+BY+1.95):
        for x in (X+11,X+BX-11):add.append(cb(x,y,F-E,18,2.3,17.8-F+E))
    # SICHIRAY PCB. The centred 36.4 x 29.2 bay leaves the six horizontal pins open.
    for i in (-1,1):
        for j in (-1,1):
            x=AX+14.95*i
            y=AY+11.45*j
            add.append(cb(x,y,F-E,6.,4.8 if j>0 else 5.8,AZ-F+E))
            sy=79.5 if (i,j)==(-1,1) else y
            add.append(cb(AX+19.4*i,sy,F-E,2.4,4.8 if j>0 else 7.6,14.8-F+E))
            if (i,j)!=(-1,1):add.append(cb(x,AY+15.6*j,F-E,5.8,2,14.8-F+E))
    # Regulator rests on a flat insulated central seat; solder on both sides hangs free.
    add.append(cb(RX,RY,F-E,13,10,7.6-F+E))
    for i in (-1,1):
        add += [cb(RX+16.4*i,RY,F-E,2.4,13,14.6-F+E),
                cb(RX,RY+9.2*i,F-E,14,2.8,14.6-F+E)]
    # A single braced shoulder bears on the switch tray's front edge when closed.
    add += [b(120.5,33.2,F-E,129.5,36.25,49.5),
            b(123.25,29.65,F-E,126.75,33.5,49.5)]
    # One flat bed suits a bare CP2102 with tape or the pre-attached USB lead.
    for i in (-1,1):
        add += [cb(CX+11.15*i,34,F-E,2.5,31,14.5-F+E),
                cb(CX+12.35*i,71,F-E,2.5,36,14.5-F+E)]
    return join(*add).simplify(.00005)
def lcd_seat():
    seats=[]
    for x,y in LCD_HOLES:
        side=1 if x>LX else -1
        # D-shaped bosses. Edges toward glass stop 2.1 from centre.
        seats.append(cb(x+side*1.25,y,Z-3.8,6.7,8.4,3.8+E))
    # Original screw/nut only. Registration edges stay outside the glass.
    for i in (-1,1):
        for j in (-1,1):
            seats.append(cb(LX+i*23,LY+j*18.8,Z-5.2,6.4,2,5.2+E))
    return seats
def switch_rails():
    # 45-degree lower lips print face down without a horizontal overhang.
    # The groove is open toward -Y. Rear wall at Y=53.4.
    p=[]
    for i in (-1,1):
        section=[(6.4,42.2),(11.8,42.2),(11.8,58.04),(6.4,58.04),
                 (6.4,48.9),(9.65,48.9),(9.65,48.3),(6.4,45.05)]
        p.append(xz([(KX+i*u,z) for u,z in section],36,17.4))
        p.append(cb(KX+i*9.1,54.4,42.4,5.16,2,15.66))
    return p
def cap():
    return cyl(KX,KY,Z-1.6,4.7,1.6)+cyl(KX,KY,Z-E,KEY_D/2,4.6+E)
def tray():
    z=Z-12.2
    deck=xz([(KX-6.8,z),(KX+6.8,z),(KX+9,z+2.2),(KX+9,z+2.4),
             (KX-9,z+2.4),(KX-9,z+2.2)],37,16)
    # Side-open wire passages; the soldered switch can be installed without passing a connector through a hole.
    for i in (-1,1):
        for j in (-1,1): deck-=cb(KX+5.6*i,KY+2.45*j,z-.1,7.2,3.0,2.8)
    parts=[deck,cb(KX,KY,z+2.35,4.1,6.7,2.05)]
    for i in (-1,1):
        parts.append(cb(KX,KY+i*4.45,z+2.35,3.9,2.1,3.85))
        # raised on the centre tongue, leading pins remain free
        parts.append(cb(KX+i*4.5,KY,z+3.9,2.2,1.8,2.3))
        parts.append(cb(KX+i*2.9,KY,z+2.35,2.3,1.8,2.05))
        parts.append(cb(KX+i*4.5,KY,z+2.35,2.2,1.8,1.8))
    return join(*parts)


def lid():
    p=rr(0,0,W,D,R,S,H-S)-rr(T,T,W-T,D-T,R-T,S-1,Z-S+1)
    parts=[p,*lcd_seat(),*switch_rails()]
    back,cut=seat_core()
    parts.extend(at_band(back,i) for i in (0,1))
    # Vertical lowering, relaxed clearance on all locating lips. No hooks.
    for x in (52,110):
        parts.append(cb(x,4.3,S-5.4,18,2.4,5.5))
        parts.append(cb(x,3.6,S,19,3.8,Z-S+.1))
    for x in (52,99):
        parts.append(cb(x,D-4.3,S-5.4,20,2.4,5.5))
        parts.append(cb(x,D-3.6,S,20,3.8,Z-S+.1))
    for y in (18,78):
        parts.append(cb(4.3,y,S-5.4,2.4,14,5.5))
        parts.append(cb(3.6,y,S,3.8,14,Z-S+.1))
    parts.extend([cb(W-4.3,51,S-5.4,2.4,24,5.5),cb(W-3.6,51,S,3.8,24,Z-S+.1)])
    # Drop-in rear plug and cable notches. Left side stops exactly at the seam.
    parts += [b(116,93.6,25.2,135.2,96,S+.1),b(CX-3.6,93.6,14,CX+3.6,96,S+.1)]
    # Two integral short transverse ribs limit lift, without clamping the USB board.
    for y in (29,72):
        parts += [cb(CX,y,15.7,17,3.2,Z-15.7+E),
                  cb(CX,y+2,15.7,3.2,7.4,Z-15.7+E)]
    # Stop over the front edge only. Keep a clear vertical drop for the switch.
    parts += [cb(RX,16.7,14.3,12,3.4,Z-14.3+E)]
    # Stops directly over all corner lands. No thin peg enters any PCB hole.
    for x,y in B_HOLES:
        parts.append(cb(x,y,16.2,7.2,7.2,Z-16.2+.1))
    for i in (-1,1):
        for j in (-1,1):
            if (i,j)==(-1,1):
                # Outboard D-shaped keeper clears the eccentric 3.5 mm jack.
                parts.append(b(113.0,84.0,13.4,118.8,89.0,Z+.1))
                parts.append(b(109.8,84.0,16.6,113.5,89.0,Z+.1))
                continue
            x,y=AX+15.0*i,AY+11.45*j
            parts.append(cb(x,y,13.4,5,5,Z-13.4+.1))
            parts.append(cb(x+i*3.6,y,16.6,3.2,5,Z-16.6+.1))
    p=join(*parts)
    # LCD visible area centre offset comes from Waveshare DXF, left hand cable orientation.
    p-=rr(LX-2.58-19.55,LY-15.9,LX-2.58+19.55,LY+15.9,1.35,Z-.15,3.3)
    for x,y in LCD_HOLES:
        p-=cyl(x,y,Z-4.3,1.48,8)
        p-=cyl(x,y,Z-2.6,2.8,6)
    p-=cyl(KX,KY,Z-.1,3.35,3)
    for i in (0,1):p-=at_band(cut,i)
    p-=decorations()
    return p.simplify(.00005)
def mesh(p):
    assert str(p.status())=="Error.NoError",p.status()
    a=p.to_mesh64()
    return trimesh.Trimesh(np.asarray(a.vert_properties)[:,:3].copy(),np.asarray(a.tri_verts).copy(),process=True)
def norm(p):
    return p.translate(tuple(-np.array(p.bounding_box()[:3])))
def to3mf(items,path):
    ns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
    ET.register_namespace('',ns)
    doc=ET.Element('{'+ns+'}model',unit='millimeter')
    ET.SubElement(doc,'metadata',name='Title').text='ECG enclosure K - SICHIRAY'
    res=ET.SubElement(doc,'resources')
    build=ET.SubElement(doc,'build')
    for i,(name,m,x,y) in enumerate(items,1):
        obj=ET.SubElement(res,'object',id=str(i),name=name,type='model')
        shape=ET.SubElement(obj,'mesh')
        v=ET.SubElement(shape,'vertices')
        f=ET.SubElement(shape,'triangles')
        for a,c,d in m.vertices:ET.SubElement(v,'vertex',x=f'{a:.6f}',y=f'{c:.6f}',z=f'{d:.6f}')
        for a,c,d in m.faces:ET.SubElement(f,'triangle',v1=str(a),v2=str(c),v3=str(d))
        ET.SubElement(build,'item',objectid=str(i),transform=f'1 0 0 0 1 0 0 0 1 {x} {y} 0')
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as ar:
        ar.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        ar.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        ar.writestr('3D/3dmodel.model',ET.tostring(doc,encoding='utf-8',xml_declaration=True))
def plate(lo,hi):
    flat=service_band().rotate((0,-90,0))
    pieces=[('01 Base',lo,34,80),('02 Lid face down',hi.rotate((180,0,0)),34,131),
        ('03 Mode key',cap(),210,78),('04 Switch cradle',tray(),205,46),
        ('05 Left collar',flat,34,14),('06 Right collar',flat,120,14)]
    return [(n,norm(p),x,y) for n,p,x,y in pieces]
def build():
    checks={}
    allparts=plate(base(),lid())
    for v,group in [('base',allparts[:1]),('lid',allparts[1:])]:
        items=[]
        for name,p,x,y in group:
            m=mesh(p)
            print(name,m.extents.round(2),m.is_volume,m.is_watertight,len(p.decompose()),flush=True)
            assert len(p.decompose())==1 and m.is_watertight and m.is_volume and m.is_winding_consistent,name
            assert np.all(m.extents[:2]+[x,y]<=251)
            for other,n,ox,oy in items:
                assert not np.all(np.minimum([ox,oy]+n.extents[:2],[x,y]+m.extents[:2])+4>np.maximum([ox,oy],[x,y])),(name,other)
            checks[name]=dict(size=m.extents.round(3).tolist(),mm3=round(m.volume,2),triangles=len(m.faces))
            items.append((name,m,x,y))
            m.export(OUT/'单件_STL'/(name+'.stl'))
        to3mf(items,HERE/(v+'_geometry.3mf'))
    (HERE/'mesh.json').write_text(json.dumps(checks,indent=2),encoding='utf8')
if __name__=='__main__':build()

