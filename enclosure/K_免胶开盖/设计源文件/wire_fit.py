"""Rev K fit study for flexible, unbound wires. Dimensions in mm.
Lengths are centreline estimates between the wire exits, no connector lengths included.
Models fit in a closed housing, not an elasticity or bend-load simulation.
"""
from case_k import *
def norm1(v):
    return v/np.linalg.norm(v)
def arc(ctrl):
    pts=np.array(ctrl,dtype=float)
    q=[pts[0]]
    curv=[]
    for j in range(1,len(pts)-1):
        a,p,c=pts[j-1:j+2]
        u,v=norm1(p-a),norm1(c-p)
        phi=math.acos(np.clip(np.dot(u,v),-.999999,.999999))
        if phi<.001:continue
        ia=.485 if j>1 else .93
        ic=.485 if j<len(pts)-2 else .93
        if j==len(pts)-2 and pts[0,0]==57.625:ia=.645
        if j==len(pts)-3 and pts[0,0]==57.625:ic=.34
        L=min(np.linalg.norm(p-a)*ia,np.linalg.norm(c-p)*ic,13*math.tan(phi/2))
        rad=L/math.tan(phi/2)
        curv.append(rad)
        w=norm1(v-u*np.dot(u,v))
        o=p-L*u+w*rad
        q.extend([o+rad*(math.sin(t)*u-math.cos(t)*w) for t in np.linspace(0,phi,max(5,math.ceil(12*phi)))])
    q.append(pts[-1])
    return np.array(q),min(curv)
def pipe(pts,r,key):
    sides=16
    d=np.diff(pts,axis=0)
    tang=np.array([norm1(t) for t in d])
    prev=norm1(np.cross(tang[0],[1,1,1]))
    ring=[]
    faces=[]
    for i,t in enumerate([tang[0]]+[norm1(a+b) for a,b in zip(tang,tang[1:])]+[tang[-1]]):
        a=norm1(prev-t*prev.dot(t))
        v=np.cross(t,a)
        prev=a
        for j in range(sides):
            ang=2*math.pi*j/sides
            delta=r/math.cos(math.pi/sides)*(a*math.cos(ang)+v*math.sin(ang))
            # At the board pin row, individual leads leave side by side before converging.
            if key in ('J2','J3','J4','J4b'):
                f=max(0,1-np.linalg.norm(pts[i]-pts[0])/10)
                delta[1]*=1-f*(1-1.2/r)
                delta[0]*=1+f*((9.85 if key=='J2' else 3.65)/r-1)
            ring.append(pts[i]+delta)
            if i:
                s=(i-1)*sides+j
                m=(i-1)*sides+(j+1)%sides
                faces.extend([(s,m,m+sides),(s,m+sides,s+sides)])
    k=(len(pts)-1)*sides
    faces.extend([(0,j+1,j) for j in range(1,sides-1)])
    faces.extend([(k,k+j,k+j+1) for j in range(1,sides-1)])
    shape=md.Manifold(md.Mesh64(np.array(ring,dtype=float),np.array(faces,dtype=np.uint64)))
    assert str(shape.status())=='Error.NoError'
    return shape
Xh=[57.625,29.05,51.275,68.42,84.295]
Yf=23.2525
Yb=70.2075
# The connector at the screen, with its plug, is modelled separately from any wire.
def keepouts():
    lidbody=lid()
    ks={'base':base(),'lid':lidbody,'key':join(cap(),tray(),b(119.8,40,41.5,130.2,48,55.5)),
        'carrier':b(10,16.9025,13.6,98.9,79.0975,15.2),
        'MCU':b(16.3,28.5,15.2,77.8,67.5,34.6),
        'SWD':b(76.8,37,18,88,54,29.5),
        'USBC':b(-20,37.5,16.5,17.6,58.5,29.5),
        'LCD':join(b(22.75,26,52.6,79.25,60,54.2),b(24,31,47,78,54,52.6),
            *[cyl(x,y,46.6,2.55,7) for x,y in LCD_HOLES]),
        'LCD socket':b(17,33,46.8,36.5,53,52.6),
        'AD':join(b(115,60.8,10.6,151,89.6,12.4),b(119.2,73,12,130.5,96,22),b(121.2,65,12.2,144,83,22),b(115.6,89.6,6.2,134.7,121,24.6)),
        'REG':b(118.5,13,7.6,147.5,27,13.45),
        'CP':b(159,23,4.4,177,81,14.4),
        'AD plug':b(123,43,9.5,141,64.5,18.5),
        'REG plug':join(*[cb(x,20,9.3,5.6,10,16.7) for x in (121.5,144.5)])}
    for j,(xc,n) in enumerate(zip(Xh,(6,8,3,3,2)),1):
        ks['J'+str(j)+' plug']=cb(xc,Yf if j==1 else Yb,15.2,n*2.54+.6,3.2,16.8)
    return ks
# J4 splits at the two ends of the regulator. Centreline runs near the common exit.
longer={
'J1':(6.,[(57.625,Yf,32),(57.625,23.25,44),(37, 17,38),(37, 10.7,24),(107,10.7,24),(107,44,22),(139,42,30),(136.8,30,15),(132,43,14)]),
'J2':(6.8,[(29.05,Yb,32),(38,73,42),(43,84.3,43),(78,84,43),(78,84,23),(23.6,85,28),(23.6,66,48),(9,63,43),(9,43,49.6),(17,43,49.6)]),
'J3':(4.4,[(51.275,Yb,32),(51.275,74.5,42),(82,61,40),(120,54,36.8),(138,45,36),(152,42,52.1),(152,11,21),(168,10,9.4),(168,23,9.4)]),
'J4':(4.8,[(68.42,Yb,32),(68.42,76,49),(85,73,50),(91,41,46.2),(61.8,22,39),(61.8,10,44),(121.5,10.6,43),(121.5,20,34),(121.5,20,26)]),
'J4b':(3.6,[(68.42,Yb,32),(68.42,76,49),(85,73,50),(91,41,46.2),(76,23,39),(76,10,44),(144.5,10.6,43),(144.5,20,34),(144.5,20,26)]),
'J5':(3.8,[(84.295,Yb,32),(84.295,65,43),(104,64,44),(105,80,53),(143,81,53),(143,81,28),(104,80,28),(105,46,32),(125,44,33),(125,44,41.5)])
}
routes={
'J1':(6.,[(57.625,Yf,32),(57.625,23.25,44),(44, 17,38),(44, 10.7,24),(107,10.7,24),(107,44,22),(139,42,30),(136.8,30,15),(132,43,14)]),
'J2':(6.8,[(29.05,Yb,32),(38,73,42),(43,84.3,43),(71,84,43),(71,84,23),(23.6,85,28),(23.6,66,48),(9,63,43),(9,43,49.6),(17,43,49.6)]),
'J3':(4.4,[(51.275,Yb,32),(51.275,74.5,42),(82,61,40),(120,54,36.8),(152,40,33),(152,11,21),(168,10,9.4),(168,23,9.4)]),
'J4':(4.8,[(68.42,Yb,32),(68.42,76,49),(85,73,50),(89,42,48),(69,23,38),(69,10,44),(121.5,10.6,43),(121.5,20,34),(121.5,20,26)]),
'J4b':(3.6,[(68.42,Yb,32),(68.42,76,49),(85,73,50),(89,42,48),(84,25,41),(84,10,44),(144.5,10.6,43),(144.5,20,34),(144.5,20,26)]),
'J5':(3.8,[(84.295,Yb,32),(84.295,65,43),(104,64,44),(107,79,48),(139,81,48),(139,81,30),(105,80,30),(105,46,32),(125,44,33),(125,44,41.5)])
}
exc={'J1':{'J1 plug','AD plug'},'J2':{'J2 plug','LCD socket'},'J3':{'J3 plug','CP'},'J4':{'J4 plug','REG plug'},'J4b':{'J4 plug','REG plug','J4'},'J5':{'J5 plug','key'}}
def inspect(routes):
    keep=keepouts()
    results={}
    for key,(diameter,control) in routes.items():
        q,rad=arc(control)
        length=np.linalg.norm(np.diff(q,axis=0),axis=1).sum()
        print(key,'L=%.1f, min R=%.1f'%(length,rad))
        body=pipe(q,diameter/2,key)
        gaps={}
        for name,k in keep.items():
            if name in exc[key]:continue
            gap=body.min_gap(k,4)
            gaps[name]=round(gap,3)
            if gap<.02:
                hit=body^k
                print('  CONTACT',name,round(hit.volume(),2),np.round(hit.bounding_box(),1))
            elif gap<1.1: print('  NEAR',name,round(gap,2))
        print('  Closest',min(gaps,key=gaps.get),min(gaps.values()))
        k1=np.r_[0.,np.linalg.norm(np.diff(q,axis=0),axis=1).cumsum()]
        t=np.arange(0,length+.1,.35)
        x=np.array([np.interp(t,k1,v) for v in q.T]).T
        dist=np.linalg.norm(x[:,None]-x[None,:],axis=-1)
        dist[abs(t[:,None]-t[None,:])<20]=1000
        gaps['distant_loop_estimate']=round(float(dist.min()-diameter),2)
        k2=np.unique(np.r_[10,k1[(k1>10)&(k1<length-11)],length-11])
        inner=pipe(np.array([np.interp(k2,k1,v) for v in q.T]).T,diameter/2,'body')
        for nm in exc[key]:
            if nm=='J4':continue
            gap=inner.min_gap(keep[nm],4)
            gaps['own_terminal_'+nm]=round(gap,3)
            if gap<1:print('  near own terminal',nm,round(gap,2),(inner^keep[nm]).bounding_box())
        print('  self margin estimate',gaps['distant_loop_estimate'])
        keep[key]=body
        results[key]={'bundle_OD_mm':diameter,'length_mm':round(length,2),'min_bend_radius_mm':round(rad,2),'gaps_mm_capped_at_4':gaps}
    return results
if __name__=='__main__':
    results={}
    for mode,group in [('approx_17cm',routes),('approx_18cm',longer)]:
        print(mode)
        results[mode]=inspect(group)
        for res in results[mode].values():
            assert min(res['gaps_mm_capped_at_4'].values())>0
    
    (HERE/'wire_envelopes.json').write_text(json.dumps(results,indent=2),encoding='utf8')

