"""Orthographic views of actual meshes. Electronic parts are coloured keep-out models."""
from case_k import *
from PIL import Image,ImageDraw,ImageFont,ImageColor,ImageFilter
def render(items,camera,size):
    W,H=size; depth=np.full((H,W),-np.inf);rgb=np.ones((H,W,3))*np.array([244,247,247])
    n=np.array(camera,dtype=float);n/=np.linalg.norm(n)
    u=np.cross([0,0,1],n);u/=np.linalg.norm(u);v=np.cross(n,u)
    data=[]; allxy=[]
    for obj,color in items:
        m=mesh(obj)
        a=np.array(m.vertices);p=np.column_stack((a@u,a@v,a@n));allxy.append(p[:,:2]);data.append((m,p,np.array(ImageColor.getrgb(color))))
    xy=np.vstack(allxy);lo=xy.min(0);hi=xy.max(0)
    scale=min((W-65)/(hi[0]-lo[0]),(H-65)/(hi[1]-lo[1]));center=(lo+hi)/2
    light=n+.72*v-.62*u;light/=np.linalg.norm(light)
    for m,p,col in data:
        screen=p.copy();screen[:,0]=(p[:,0]-center[0])*scale+W/2
        screen[:,1]=H/2-(p[:,1]-center[1])*scale
        normals=np.array(m.face_normals)
        for k,f in enumerate(m.faces):
            if normals[k]@n<=1e-8:continue
            a,b,c=screen[f];xmin=max(0,int(np.floor(min(a[0],b[0],c[0]))));xmax=min(W-1,int(np.ceil(max(a[0],b[0],c[0]))))
            ymin=max(0,int(np.floor(min(a[1],b[1],c[1]))));ymax=min(H-1,int(np.ceil(max(a[1],b[1],c[1]))))
            den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
            if abs(den)<1e-9 or xmin>xmax or ymin>ymax:continue
            yy,xx=np.mgrid[ymin:ymax+1,xmin:xmax+1];xx=xx+.5;yy=yy+.5
            w1=((b[1]-c[1])*(xx-c[0])+(c[0]-b[0])*(yy-c[1]))/den
            w2=((c[1]-a[1])*(xx-c[0])+(a[0]-c[0])*(yy-c[1]))/den
            w3=1-w1-w2;zz=w1*a[2]+w2*b[2]+w3*c[2]
            sub=depth[ymin:ymax+1,xmin:xmax+1]
            mask=(w1>=-1e-7)&(w2>=-1e-7)&(w3>=-1e-7)&(zz>sub)
            sub[mask]=zz[mask]
            shade=.56+.55*max(0,normals[k]@light)
            rgb[ymin:ymax+1,xmin:xmax+1][mask]=col*shade
    # depth occlusion near recesses and floor intersections
    valid=np.isfinite(depth)
    z=np.where(valid,depth,-1000)
    occ=np.zeros_like(z)
    for r in (2,5,12,23):
        for ax in (0,1):
            for off in (-r,r):
                occ+=np.clip((np.roll(z,off,axis=ax)-z-r*.24/scale)*.45,0,1)
    rgb*=np.where(valid,1-occ*.033,1)[:,:,None]
    return Image.fromarray(np.clip(rgb,0,255).astype('uint8'))
lo,hi=base(),lid()
blue='#376071';fog='#dae7e8';gold='#f29d37';ink='#102f43';teal='#057f7a';silver='#a9b4b9'
def black(x,y,z,w,d,h):return cb(x,y,z,w,d,h),'#203243'
def board(x,y,z,w,d,holes,r,col):
    pcb=cb(x,y,z,w,d,1.6)
    for cx,cy in holes:pcb-=cyl(cx,cy,z-1,r,4)
    return pcb,col
def row(x,y,z,n):
    return [(cb(x+(n-1)*1.27,y,z,n*2.54,2.5,2.5),'#1b3841')]+[(cb(x+i*2.54,y,z+2.4,.68,.68,3),'#e6c678') for i in range(n)]
lcdb=[board(LX,LY,Z-5.4,56.5,34,LCD_HOLES,1.2,'#116b9c'),black(LX,LY,Z-3.8,45.8,34,2.8),
      (cb(LX-2.58,LY,Z-1,35.04,28.03,.08),'#092737'),(cb(LX-24,LY,Z-10,6,18,5),'#e9e4d5')]
for x,y in LCD_HOLES:lcdb.extend([(cyl(x,y,Z-2.59,1.88,1.25),silver),(cyl(x,y,Z-11.4,2,6),'#bd8e52')])
signal=[(-16,0),(-12,0),(-11,1),(-10,0),(-8,0),(-7,-2),(-5,8),(-3,-3),(-2,0),(1,0),(3,1.6),(5,0),(8,0),(9,-2),(10,7),(11,-3),(12,0),(16,0)]
lcdb.append((engrave(stroke([(LX-2.58+x,LY+y-1) for x,y in signal],.25),Z-.91,.08),'#49dec1'))
shell=[(lo,blue),(hi,fog),(cap(),gold),*lcdb]
complete=[*shell,*[(mounted(i),'#119790') for i in (0,1)]]
released=[*shell,*[(mounted(i,31),'#119790') for i in (0,1)]]
wiring=[board(X+BX/2,Y+BY/2,BZ,BX,BY,B_HOLES,1.6,'#158673'),(cb(46.83,Y+28.24,26.2,60,32,1.6),'#146354'),
    (cb(20.6,Y+28.24,22.8,9,9,3.4),silver),black(81,45.14,22,9,10,4),
    board(AX,AY,AZ,34,27,[(AX+i*14.5,AY+j*11) for i in (-1,1) for j in (-1,1)],1.55,'#11935a'),
    black(AX-8.1,AY+7,AZ+1.6,7,14.8,6.2),black(AX+5,AY,AZ+1.6,4,4,1.5),
    (cyl(AX-8.1,0,0,2.55,5).rotate((90,0,0)).translate((0,93.2,15.2)),ink),
    (cb(RX,RY,7.6,25,11,1.6),'#225990'),black(RX,RY,9.2,6,6,2.5),
    black(132.25,62.2,12.2,15.2,2.5,2.5),
    *[black(125.9+i*2.54,54.38,12.1,2.42,13.2,2.7) for i in range(6)],
    *[(cb(125.9+i*2.54,45,13.1,.95,6,.9),k) for i,k in enumerate(['#bab1b2','#bd4546','#ecebe1','#1567a2','#70556d','#ffbc58'])],
    *row(121.8,RY,9.2,2),*row(141.7,RY,9.2,2)]
for y in (Y+15.24,Y+41.24):
    wiring.append(black(46.83,y,15.2,50.8,2.54,11))
    wiring.extend([(cyl(22.7+i*2.54,y,27.8,.85,.6),silver) for i in range(20)])
for x,y,n in [(10.16,53.305,8),(38.735,53.305,3),(55.88,53.305,3),(73.025,53.305,2),(41.275,6.35,6)]:
    wiring+=row(X+x,Y+y,15.2,n)
def usbcard(tip=78,z=4.4):
    return [(cb(CX,tip-24.2,z+1,16,24.4,1.6),'#c5474f'),(cb(CX,tip-6.25,z+1.5,12.2,12.5,4.5),silver),
            black(CX,tip-24,z+2.55,5,5,2),black(CX,tip-36,z+2,15.2,2.6,2.5),
            *[(cb(CX+i*2.54,tip-68/2-6,z+3,.68,6,.68),'#efcd86') for i in [-2.5,-1.5,-.5,.5,1.5,2.5]],
            *[black(CX+i*2.54,tip-43,z+2,2.44,12,2.5) for i in [-1.5,-.5,.5]],
            *[(cb(CX+i*2.54,tip-53,z+3,1,8,1),col) for i,col in [(-1.5,'#422821'),(-.5,'#e5725a'),(.5,'#ed9529')]]]
pads=[]
baseview=[(lo,blue),*wiring,*usbcard(75,2.25),*pads]
inside=[(hi,'#bacecf'),*lcdb[:-1],(cap(),gold),(tray(),teal),black(KX,KY,Z-7.8,6.2,6.2,4.1)]
def font(k,bd=False):return ImageFont.truetype("C:/Windows/Fonts/msyh"+('bd' if bd else '')+".ttc",k)
if __name__=='__main__':
    pic=Image.new('RGB',(1800,1510),'#f4f7f7')
    p=ImageDraw.Draw(pic)
    def tx(x,y,t,n,c=ink,bold=False):
        assert x+font(n,bold).getlength(t)<1784,(t,x+font(n,bold).getlength(t))
        p.text((x,y),t,font=font(n,bold),fill=c)
    def add(lst,xyz,x,y,w,h):
        im=render(lst,xyz,(w*2,h*2)).resize((w,h),Image.Resampling.LANCZOS)
        pic.paste(im,(x,y))
    add(complete,(-.64,-1.52,1.7),40,133,1020,550)
    add(baseview,(0,-.02,1.4),33,796,848,457)
    add(released,(0,-.01,1.5),915,806,860,425)
    tx(55,28,'ECG     /     REV K     •     2026.12',24,teal,True)
    tx(53,66,'免胶外壳   /   双环开合',47,ink,True)
    tx(1080,67,'垂直合盖，两端套入',42,ink,True)
    tx(1080,150,'两个绿环完全相同，凸台在上，斜面朝中间。',28)
    tx(1080,200,'托住环底，轻提上沿，推到定位槽处放松。',28)
    # Left ring side section. Y=48, with the actual X/Z values of the key and pocket.
    p.rounded_rectangle((1080,290,1745,641),radius=24,fill='#e6eeee')
    tx(1115,309,'左环剖面',26,teal,True)
    tx(1455,310,'右环反过来装',24,ink)
    def pos(x,z):return (1136+x*27,503-(z-H)*27)
    def section(points,colour):p.polygon([pos(*t) for t in points],fill=colour)
    section([(0,H),(3.24,H),(3.24,H-1.85),(11.55,H-1.85),(11.55,H),(21.4,H),(21.4,Z),(12.95,Z),(12.95,Z-1.45),(1.9,Z-1.45),(1.9,Z),(0,Z)],'#98aeb7')
    section([(4,RI+RT),(14.4,RI+RT),(14.4,RI),(11,RI),(7,H-1.2),(4,H-1.2)],teal)
    tx(1121,575,'壳端',24,ink,True)
    tx(1530,575,'屏幕方向  →',24,ink,True)
    tx(1540,395,'斜面',25,teal,True)
    p.line((1542,438,1384,512),width=3,fill='#c76c23')
    p.ellipse((1377,505,1391,519),fill='#c76c23')
    p.line((55,693,1745,693),width=2,fill='#a1bfc1')
    tx(55,728,'01    底壳试装',34,ink,True)
    tx(925,728,'02    开盖检修',34,ink,True)
    tx(55,1250,'导联口朝上，Type-C 在左。先接好绿板的横排六针。',26,ink,True)
    tx(55,1302,'左侧放主控底板，右上放绿板，右下放稳压板。',26)
    tx(55,1350,'红色 CP2102 放在最右槽，USB 金属头朝上。',26)
    tx(925,1250,'先断电拔线。托住环底，从绿环内侧的小浅口上提。',26,ink,True)
    tx(925,1302,'上沿中部抬高约 1.5–2 mm，两个环分别向外退出。',26)
    tx(925,1350,'双环取下后垂直揭盖，扶住盖子，留意屏线。',26)
    for x,d in [(1004,-1),(1686,1)]:
        y=851
        p.line((x-d*40,y,x+d*34,y),fill=teal,width=7)
        p.polygon([(x+d*46,y),(x+d*23,y-13),(x+d*23,y+13)],fill=teal)
    p.line((55,1412,1745,1412),width=2,fill='#a1bfc1')
    tx(55,1443,'颜色用来区分零件，可单色打印。图中省略了线束，合盖前把线收进壳内，避开四角、边沿和按键托。',25,teal)
    pic.save(OUT/'03_开合示意.png')
    pic.resize((1080,906),Image.Resampling.LANCZOS).save(HERE/'mini.png')

