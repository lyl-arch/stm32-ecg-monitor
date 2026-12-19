from preview import *
from fit_coupon import coupons
if __name__=='__main__':
    pic=Image.new('RGB',(1620,910),'#f4f7f7')
    pen=ImageDraw.Draw(pic)
    def tx(x,y,t,n,c=ink,bd=False):
        assert x+font(n,bd).getlength(t)<1594,t
        pen.text((x,y),t,font=font(n,bd),fill=c)
    def add(lst,camera,x,y,w,h):
        im=render(lst,camera,(w*2,h*2)).resize((w,h),Image.Resampling.LANCZOS)
        pic.paste(im,(x,y))
    l,k,m,t=[p for n,p,x,y in coupons()]
    add([(l,'#72a8b0')],(-.43,-1.05,1.6),40,194,700,390)
    add([(k,'#72a8b0')],(.57,1.48,1.3),790,199,420,365)
    add([(m,gold)],(.62,1.25,1.2),1330,215,130,122)
    add([(t,teal)],(.68,1.42,1.4),1280,380,235,146)
    tx(53,24,'ECG   /   K     •     01B',25,teal,True)
    tx(50,65,'面盖实尺寸试件',48,ink,True)
    tx(803,77,'四件同盘   /   约 24 分钟   /   约 10 g PLA',31,ink,True)
    pen.line((53,150,1567,150),width=2,fill='#b6c9c9')
    tx(52,172,'屏幕试框',32,ink,True)
    tx(805,172,'按键试座',32,ink,True)
    tx(1346,336,'圆键帽',25,ink,True)
    tx(1350,531,'开关托',25,ink,True)
    tx(52,606,'把屏幕玻璃朝下放入试框。',30,teal,True)
    tx(52,665,'从正面穿原配螺丝，背面用原配金属螺母或铜柱。',25)
    tx(52,712,'先试对角两颗，检查四孔能否对齐、窗边是否遮屏。',25)
    tx(803,606,'把键帽细端穿出圆孔，宽边留在里面。',30,teal,True)
    tx(803,665,'开关放入小托，按头朝键帽，沿导轨推到底。',25)
    tx(803,712,'试座没有底壳挡肩，用手扶住小托，连按十次看回弹。',25)
    pen.line((53,793,1567,793),width=2,fill='#b6c9c9')
    tx(53,827,'图中均为内侧朝上的视角。颜色只区分零件。先清理细丝，螺丝应能直接穿过光孔，不要硬拧。',26,ink)
    pic.save(OUT/'07_试孔和按键.png')
    pic.resize((972,546),Image.Resampling.LANCZOS).save(HERE/'test_mini.png')
