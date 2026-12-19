"""K assembly top view from the delivered CAD meshes. Leads represented by their flexible envelope."""
from preview import *
from wire_fit import routes,pipe,arc,keepouts,Xh,Yf,Yb
cols={'J1':'#fe7062','J2':'#36c7f6','J3':'#ffae26','J4':'#b699ff','J4b':'#b699ff','J5':'#f9f6d5'}
parts=[(lo,'#425969'),*wiring,*usbcard(81,4.4)]
for k,piece in keepouts().items():
    if k.endswith(' plug'):parts.append((piece,'#2e3743'))
    if k=='LCD socket':parts.append((piece,'#dce4ec'))
for k,(od,way) in routes.items():
    pts,rad=arc(way)
    parts.append((pipe(pts,od/2,k),cols[k]))
# Show the contact faces projected down from the lid.
for x,y in B_HOLES:parts.append((cb(x,y,16.2,7.2,7.2,4.0),'#c6d4d8'))
for i in (-1,1):
    for j in (-1,1):
        x,y=AX+15*i,AY+11.45*j
        p=b(113,84,13.4,118.8,89,17) if (i,j)==(-1,1) else cb(x,y,13.4,5,5,3)
        parts.append((p,'#c6d4d8'))
parts.append((cb(125,44,41.5,8.5,7.5,1.6),'#cecebb'))
parts.append((cb(133,16.7,14.3,12,3.4,6),'#c6d4d8'))
for y in (29,72):parts.append((cb(CX,y,15.7,17,3.2,6),'#c6d4d8'))
if __name__=='__main__':
    bg='#f4f7f7'
    pic=Image.new('RGB',(1800,1480),bg)
    p=ImageDraw.Draw(pic)
    def tx(x,y,t,n,c=ink,bd=False,align='la'):
        length=font(n,bd).getlength(t)
        assert x+length*(1 if align=='la' else .5)<1785,(t,length)
        p.text((x,y),t,font=font(n,bd),fill=c,anchor=align)
    tx(62,36,'ECG     /     REV K',24,teal,True)
    tx(58,82,'杜邦线怎么放',50,ink,True)
    tx(590,102,'从上往下看，导联口朝远处，Type-C 在左。颜色只区分线束，接线以丝印为准。',26,ink)
    # Matching camera and geometry scaling: 8.5 px per mm
    wid,hgt=1630,850
    x0,y0=(1800-wid)//2,201
    arr=render(parts,(0,-.00001,1),(wid*2,hgt*2)).resize((wid,hgt),Image.Resampling.LANCZOS)
    pic.paste(arr,(x0,y0))
    scale=min((wid-32.5)/188,(hgt-32.5)/96)
    def xy(x,y):return (900+(x-94)*scale,y0+hgt/2+(48-y)*scale)
    def tag(x,y,txt,col,dark=False,size=24):
        a,c=xy(x,y);wd=font(size,True).getlength(txt)/2+14
        p.rounded_rectangle((a-wd,c-21,a+wd,c+21),radius=10,fill=col,outline=ink,width=2)
        tx(a,c-2,txt,size,'white' if dark else ink,True,'mm')
    for j,xc in enumerate(Xh,1):
        tag(xc,24.2 if j==1 else 69.7,'J'+str(j),cols['J'+str(j)])
    tag(47,46,'主控板',ink,True)
    tag(132,58,'六针',cols['J1'],False,21)
    tag(59,84,'屏线折回',cols['J2'],False,21)
    tag(127,80,'按键线折回',cols['J5'],False,21)
    tag(16,42,'屏线',cols['J2'])
    tag(126,44,'按键',cols['J5'])
    tag(132,70,'AD8232',ink,True,22)
    tag(133,21.5,'稳压',ink,True,22)
    tag(168,53,'CP2102',ink,True,22)
    a,c=xy(125,96)
    tx(a,c-41,'导联口',26,teal,True,'mm')
    a,c=xy(168,96)
    tx(a,c-41,'串口线槽',26,teal,True,'mm')
    tx(46,624,'USB',25,teal,True,'mm')
    p.line((61,1073,1739,1073),width=2,fill='#b4c9cd')
    def note(x,y,j,t,second):
        tagcol=cols[j]
        p.rounded_rectangle((x,y,x+69,y+45),radius=10,fill=tagcol,outline=ink,width=2)
        tx(x+34,y+21,j,24,ink,True,'mm')
        tx(x+88,y+2,t,28,ink,True)
        tx(x+88,y+49,second,24,ink)
    note(62,1108,'J1','心电线走前边，从挡肩左侧向后绕','先接绿板横排六针，再把余线摊在前侧。')
    note(62,1226,'J2','屏线从左侧下弯，余线放后边','在左后角的压柱前折回，别贴着墙硬绕。')
    note(62,1344,'J3','串口线走下层，穿过按键托下方','从右仓靠自己的一端接入，别压在横筋上。')
    note(920,1108,'J4','稳压线从串口线上面跨过去','沿主控右边转到前侧，再分到稳压板两端。')
    note(920,1226,'J5','按键线留一个松弯，方便开盖','灰白方块为压柱落点，别跨过板角。')
    tx(923,1355,'先断电试合，不套环。四边能自然贴平再锁环。',26,teal,True)
    tx(923,1401,'图中省略面盖和屏幕，保留出线位置。',24)
    pic.save(OUT/'05_杜邦线走线图.png')
    pic.resize((1080,888),Image.Resampling.LANCZOS).save(HERE/'wires_preview.png')

