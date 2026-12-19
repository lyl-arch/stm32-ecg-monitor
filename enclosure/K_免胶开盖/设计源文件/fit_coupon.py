"""Rev K. Same meshes cut directly from the enclosed lid, same print orientation."""
from case_k import *
def coupons():
    h=lid()
    lcd=h^b(18.5,20,51.9,83.5,66,61)
    key=h^b(109,34.2,41,141,59.7,61)
    pieces=[('LCD fit 1to1',lcd.rotate((180,0,0)),65,110),
            ('Key fit 1to1',key.rotate((180,0,0)),145,118),
            ('Mode key',cap(),155,92),('Switch cradle',tray(),116,82)]
    return [(n,norm(p),x,y) for n,p,x,y in pieces]
if __name__=='__main__':
    g=coupons()
    for n,p,x,y in g:
        assert mesh(p).is_volume and len(p.decompose())==1
    to3mf([(n,mesh(p),x,y) for n,p,x,y in g],HERE/'fit_geometry.3mf')
