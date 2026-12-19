from band_k2 import *
from check_band import deformed
from preview import render,font,lo,hi
from PIL import Image,ImageDraw
bg='#f4f7f7'
ink='#102f43'
sea='#007972'
orange='#ef8637'
dim='#455e69'
pic=Image.new('RGB',(1536,1080),bg)
p=ImageDraw.Draw(pic)
def tx(x,y,t,n,color=ink,b=True,anchor='lt'):
    f=font(n,b)
    assert (x+f.getlength(t) if anchor=='lt' else x+f.getlength(t)/2)<=1534,(t,f.getlength(t))
    p.text((x,y),t,font=f,fill=color,anchor=anchor)
def line(a,b,c=ink,w=3):p.line([a,b],fill=c,width=w)
tx(56,36,'K2    /    加紧套环怎么装',44)
tx(1480,56,'',23)
tx(1055,51,'原 K 版盒盖、底壳继续用',27,sea)
line((56,107),(1480,107),'#bbccce',2)
ring=band()
v=render([(ring,sea)],(1,-.23,.16),(640,413))
pic.paste(v,(68,176))
snug=deformed(ring.refine_to_length(3),preload)
v=render([(lo,orange),(hi,orange),(place(snug,0),sea),(place(snug,1),sea),(cap(),ink)],(-.54,-1,.94),(730,417))
pic.paste(v,(758,174))
tx(60,137,'01    上梁在上，内侧凸块朝下',28)
tx(790,137,'02    两端各装一只，左右通用',28)
tx(388,311,'凸块',23,sea,True,'mt')
line((388,298),(388,254),sea)
tx(238,275,'轻抬',22,dim)
line((286,287),(314,243),dim)
tx(385,435,'底边朝内微拱 0.8 mm',23,sea,True,'mt')
line((385,470),(385,519),sea)
tx(55,596,'手指从凸块旁的弧形缺口轻抬上梁约 2 mm。',24,dim,False)
tx(790,596,'先将弧形底边托在盒底下，再抬起上梁对准长槽。',24,dim,False)
line((56,655),(1480,655),'#bbccce',2)
tx(56,689,'03    侧面剖视  /  以盒子左端为例',29)
def polygon(x,coords,fill):
    p.polygon([(x+a*29,865-b*22) for a,b in coords],fill=fill)
for x,variant in [(95,0),(828,1)]:
    polygon(x,[(0,0),(3.24,0),(3.24,-1.85),(11.55,-1.85),(11.55,0),(19.8,0),(19.8,-3.45),(0,-3.45)],orange)
    if not variant:
        polygon(x,[(4,-1.2),(7,-1.2),(11.25,1.05),(14.4,1.05),(14.4,3.92),(4,3.92)],'#49687f')
        tx(x+5,743,'旧环    直面朝外，坡面朝盒子中间',23,dim)
        tx(x+34,805,'直面',21,ink)
        line((x+86,820),(x+112,847),ink)
        tx(x+436,810,'斜坡',21,ink)
        line((x+456,839),(x+289,853),ink)
    else:
        polygon(x,[(3.595,-1.55),(11.195,-1.55),(11.195,4.35),(3.595,4.35)],sea)
        tx(x+4,721,'K2    两边都是直面，套入后落槽',23,sea)
        tx(x+350,797,'环外侧离盒端',21,dim)
        tx(x+350,830,'约 3.6 mm',22,sea)
        line((x,846),(x+104,846),ink,3)
        for x1 in [x,x+104]:line((x1,838),(x1,853),ink,3)
    tx(x,951,'←  盒端',20,dim)
    tx(x+435,951,'盒子中间  →',20,dim)
p.rounded_rectangle((50,991,1485,1062),radius=16,fill='#def0ec')
tx(75,1013,'落槽后轻拉，套环应能挡住。轻抬上梁后才能向外退出。遇阻别硬推，出现发白或裂纹就停用。',24,sea)
pic.save(FOLDER/'02_套环装配图.png')

