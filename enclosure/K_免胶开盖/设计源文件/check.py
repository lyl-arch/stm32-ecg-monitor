"""Mechanism, insertion and cable path checks. All envelopes in mm. Contact allowed, intersections fail."""
from case_k import *
lo,hi=base(),lid()
ar=lo+hi
checks={}
bad=[]
def test(name,a,b):
    hit=a^b
    v=round(abs(hit.volume()),6)
    assert str(hit.status())=='Error.NoError'
    checks[name]=v
    if v>.00001:
        bad.append(name)
        print('FAIL',name,v,np.array(hit.bounding_box()).round(3),flush=True)
# Swept volumes for insertion without stopping between frames.
def sweep(sol,axis,d):
    if not d:return sol
    boxes=[]
    # path expansion per convex piece when possible, general mesh linear sweep handled by samples
    for t in np.linspace(0,d,math.ceil(abs(d)/.5)+1):
        p=[0.,0.,0.];p[axis]=t
        boxes.append(sol.translate(tuple(p)))
    return join(*boxes)
def shift(p,dx=0,dy=0,dz=0):return p.translate((dx,dy,dz))
def switch(height=5):
    z=Z-7.8
    return join(cb(KX,KY,z,6.2,6.2,height-1.05),
                cyl(KX,KY,z+height-1.1,1.8,1.1),
                *[cb(KX+i*3.45,KY+j*2.25,z-5.3,1.8,1.6,5.55) for i in (-1,1) for j in (-1,1)])
def run():
    test('outer halves closed',lo,hi)
    for dz in [0.2,.5,1,2,3,4,5,6,8,10,12,14,16,19,22,26,31,36,42]:
        test('vertical lid lift '+str(dz),lo,shift(hi,dz=dz))
    shell=ar
    for i in (0,1):
        collar=mounted(i)
        test(f'band {i} seated',collar,shell)
        test(f'band {i} 0.35 lateral allowance',collar,shift(ar,dy=.35))
        test(f'band {i} -0.35 lateral allowance',collar,shift(ar,dy=-.35))
        test(f'band {i} plus 0.5 shell height',collar,shift(hi,dz=.5))
        assert (mounted(i,1.3)^hi).volume()>.4
        assert (shift(hi,dz=1.4)^collar).volume()>.4
        # Sweep of the relaxed loop, with underside of key lifted 1.5 mm.
        # Clearance envelope only. Force, flex and part friction require a physical check.
        outside=rr(-.8-RT,-RT,D+.8+RT,RI+RT,4.1,-28,RW+28)
        inside=rr(-.8,0,D+.8,RI,.36,-28.1,RW+28.2)
        clear=at_band(((outside-inside).rotate((90,0,90)))+b(-28,41,H+.30,RW,55,RI+RT+2.),i)
        test(f'band {i} continuous slide key raised',clear,shell+cap())
        test(f'band {i} lead and UART clearance',clear,join(b(CX-3,90,6,CX+3,114,12),b(115.6,89.6,6.2,134.7,121,24.6)))
        test(f'band {i} USB-C plug',collar,b(-24,37.5,16.5,17.6,58.5,29.5))
        test(f'band {i} LCD screws',clear,join(*[cyl(xx,yy,Z-2.6,2.48,10) for xx,yy in LCD_HOLES]))
    test('left and right collars',mounted(0),mounted(1))
    test('88.90 x 62.195 carrier',shell,cb(X+BX/2,Y+BY/2,BZ,BX,BY,1.6))
    test('carrier clearance worst lateral +/-0.6',shell,cb(X+BX/2,Y+BY/2,BZ,BX+1.2,BY+1.2,1.8))
    test('carrier drop full',lo,cb(X+BX/2,Y+BY/2,BZ,BX+.6,BY+.6,56))
    # Underside loaded solder tails, including 11mm pins minus PCB thickness.
    test('solder below H2 H5',ar,b(X+11,Y+13.2,4,X+63,Y+49,13.6))
    test('loose solder below J1',ar,b(X+39,21,5,X+56,28,13.6))
    test('loose solder below J2-5',ar,b(X+8.2,67,5,X+77,73,13.6))
    test('inverted or upright 60x32 MCU volume',shell,b(16.3,28.5,15.2,77.8,67.5,34.6))
    test('USB-C clearance at both Y positions',shell,b(-24,37.5,16.5,17.6,58.5,29.5))
    test('SWD access lid off',lo,b(74,34,17,101.9,62,75))
    test('J2 J3 J4 J5 headroom',shell,b(18.4,67.6,15.2,87.6,72.7,42))
    test('J1 headroom',shell,b(49,20.6,15.2,66,26.7,43))
    test('front wiring trough',shell,b(19,6.7,18,108,16.3,47))
    test('rear wiring trough',shell,b(19,80.2,18,105,89,47))
    test('AD full tolerance envelope 36.0x28.8',shell,cb(AX,AY,AZ,36.,28.8,1.8))
    test('AD vertical drop',lo,cb(AX,AY,AZ,36.,28.8,55))
    test('AD solder below header',shell,b(121.6,60.8,5,143,65,10.6))
    test('AD jack and parts',shell,join(b(119.2,73,12,130.5,96,22),b(121.2,65,12.2,144,83,22)))
    test('AD rear overmould 13mm plus X and Z tolerance',shell,b(115.6,89.6,6.2,134.7,121,24.6))
    test('AD rear plug lay in',lo,b(115.6,89.6,6.2,134.7,121,75))
    test('UART cable through rear notch',shell,b(CX-3,90,6,CX+3,114,12))
    test('AMS1117 body',shell,cb(RX,RY,7.6,29.,14.,1.8))
    reg_wires=join(*[cb(RX+i*11.5,RY,3,5.6,13.5,31) for i in (-1,1)])
    test('AMS1117 solder and wires both ends',shell,reg_wires)
    test('AMS body under the integral stop',ar,b(126,13.7,9.4,140,26.3,13.45))
    test('AMS placement from above',lo,cb(RX,RY,7.6,29,14,55))
    test('AMS wires above the posts',ar,reg_wires)
    # Actual right-angle header points toward -Y. Pre-connect and drop the whole set.
    full=join(shell,reg_wires,switch(),tray())
    test('plugged low header + 20mm projections',full,b(121.6,40.6,7.8,143.5,64.7,20))
    test('complete board plus connected sockets straight drop',lo+reg_wires,b(121.6,40.6,7.8,143.5,64.7,75))
    test('bend upward from sockets with front wire loop',full,b(121.6,41.6,17.6,143.5,55.2,35))
    test('bend left over AMS retainer',full,b(96,41.6,21,141,50,36))
    test('top latch above green jack and lead',hi,b(119.2,73,12,131,104,24))
    for w,d in [(33,26),(34,27),(35.5,28.4)]:
        for s in [-1,1]:
            for t in [-1,1]:
                x=AX+s*(36.4-w)/2
                y=AY+t*(29.2-d)/2
                test(f'AD corner {w} {s} {t} fitted header and socket',full,join(
                    cb(x-.9,y-d/2-9,9.3,16.4,21,8),
                    cb(x-w/2+8.7,y+d/2-3,12.2,8.2,17,8.8)))
                footprint=cb(x,y,AZ,w,d,1.6)
                for i in (-1,1):
                    for j in (-1,1):
                        corner=cb(AX+15*i,AY+11.45*j,0,9,7,30)
                        assert (lo^shift(footprint,dz=-.2)^corner).volume()>.25
                        assert (hi^shift(footprint,dz=1.6)^corner).volume()>.15
    test('LCD PCB',ar,cb(LX,LY,Z-5.4,56.5,34,1.6))
    test('LCD glass envelope',ar,cb(LX,LY,Z-3.8,46.25,34.5,3.2))
    test('LCD rear parts + left cable',ar,b(7.2,LY-10.5,Z-22,78,LY+10.5,Z-5.4))
    test('LCD clear aperture',ar,cb(LX-2.58,LY,Z-2,37.5,30.5,8))
    test('LCD drop from inside',hi,cb(LX,LY,0,56.9,34.6,Z-3.8))
    for i,(x,y) in enumerate(LCD_HOLES):
        test('LCD M2 clearance '+str(i),hi,join(cyl(x,y,Z-6,1.19,8),cyl(x,y,Z-2.6,2.48,10),cyl(x,y,Z-13,2.55,7.6)))
    test('cap full stem travel',hi,join(*[shift(cap(),dz=-t) for t in (0,.8,1.6,2,3,4,5,7)]))
    assert (shift(cap(),dz=.3)^hi).volume()>.1
    test('switch entry and full stroke',ar,join(tray(),switch(6.1),cap()))
    test('lower tray at mouth',hi+cap(),sweep(shift(tray()+switch(6.1),dy=-17.8),2,-50))
    test('switch walls around 6.2mm switch',tray(),switch(6.1))
    test('tray sliding path',hi+cap(),sweep(tray()+switch(6.1),1,-17.8))
    assert (shift(tray(),dy=-1.4)^lo).volume()>.1
    for sw in (5.0,5.5,6,6.1):
        test('switch '+str(sw)+' mm before touch',shift(cap(),dz=-(6.2-sw)),switch(sw))
        test('button reaching '+str(sw)+' mm body after 0.35mm click',shift(cap(),dz=-(6.2-sw+.35)),hi+tray())
    test('USB overmould in 8.5+2.5 board gap',cb(X+BX/2,Y+BY/2,BZ,BX,BY,1.6)+b(16.83,28.9,26.2,76.83,61.15,27.8),b(-4,35,17,16.7,57,26.1))
    assert (shift(tray(),dz=-.7)^hi).volume()>.1 and (shift(tray(),dy=1)^hi).volume()>.1
    use=join(shell,cap(),tray())
    test('seated switch cradle with lid lowered',lo,join(cap(),tray(),switch(6.1)))
    test('sampled tray vertical closing',lo,sweep(tray()+switch(6.1),2,23))
    test('cradle float .4',lo,shift(tray(),dy=-.4))
    for rise in [0,.3,.5]:
        assert (shift(tray(),dy=-1.4,dz=rise)^lo).volume()>.1
    stored=use
    cp=join(b(CX-9,20.2,4.4,CX+9,67.2,14.4), b(CX-6.45,67.15,4.4,CX+6.45,78.2,14.4))
    test('CP stored full module and sockets',stored,cp)
    test('CP stored drop',lo,sweep(cp,2,53))
    test('CP jumper wire bend inside tray',stored,b(CX-6,7.4,5,CX+6,22,36))
    test('CP front route from J3',stored,b(110,7,21,178,14,38))
    test('CP lead rising above J3',stored,b(47,68,18,61,86,40))
    test('CP lead over MCU',stored,b(47,43.2,35.8,100,70,41))
    test('CP lead below switch tray',stored,b(93,42.6,36,165,49,40.9))
    test('CP lead into side bay',stored,join(b(148,9,24,157,48,40),b(149,9,24,178,21,40)))
    # One integral bed fits both arrangements.
    usb=join(b(CX-9,7,2.4,CX+9,52.7,12.8), b(CX-10,52.4,2.4,CX+10,91,14.4), b(CX-2.5,88,6.2,CX+2.5,118,11.2))
    test('CP mated with extension 58+26 mm',use,usb)
    test('CP extension placement as assembly',lo,sweep(usb,2,46))
    test('CP extension front wire bend',use,b(CX-6,6.5,5,CX+6,18,32))
    test('CP ext cable from above',lo,b(CX-3,90,6,CX+3,119,60))
    test('lid down on CP extension',join(lo,usb),sweep(hi,2,36))
    test('lid down on CP stored',join(lo,cp),sweep(hi,2,36))
    test('front wire turn',ar,b(146.8,8,18,158.5,17,36))
    test('type-C lay-in',lo,b(-24,37.5,16.5,17.6,58.5,63))
    test('CP direct on thermal sleeve with tape',ar,b(CX-9,19,2.25,CX+9,77,12.25))
    test('CP direct worst depth shifted',ar,b(CX-9,16,2,CX+9,80,13))
    for dx,dy in [(.35,0),(-.35,0),(0,.35),(0,-.35)]:
        test(f'loose fit {dx},{dy}',lo,shift(hi,dx,dy))
    print('Checks',len(checks),'Failures',bad)
    (HERE/'paths.json').write_text(json.dumps({'collision_volume_mm3':checks,'failed':bad},indent=2),encoding='utf8')
    if bad:raise SystemExit(1)
if __name__=='__main__':run()


