import sys, math, json
sys.path.insert(0,'<repo>/cad/src/rev2'); sys.path.insert(0,'<repo>/cad/src')
import os; os.chdir('<repo>/cad/src/rev2')
import airframe2 as F
import cadquery as cq
from shapely.geometry import Point
from shapely.prepared import prep
OLD='<repo>/cad/cad_out_rev2_pre_hw_bak/step/' if False else '<repo>/cad/cad_out_rev2/step/'
segs={k:cq.importers.importStep(OLD+f'hull_seg{k}.step').val() for k in range(1,9)}
def inside(sol,x,y,z): return sol.isInside(cq.Vector(x,y,z),1e-3)
res={}
for j,xj in enumerate(F.SEG_X[1:-1],1):
    aft = xj>=F.X_STEP-1e-6
    pre=F.sec_poly(xj,0,False if xj<=F.X_STEP+1e-6 else True); post=F.sec_poly(xj,0,aft)
    band=lambda p:p.difference(p.buffer(-(F.WALL+F.FL_W),join_style=2))
    common=band(pre).intersection(band(post))
    cl=common.buffer(-3.2)
    minx,miny,maxx,maxy=common.bounds
    good=[]
    y=miny
    while y<=maxy:
        z=-30.0
        while z<=190:
            if cl.contains(Point(y,z)):
                ok=True
                for (dy,dz) in [(0,0)]+[(3.0*math.cos(a*math.pi/4),3.0*math.sin(a*math.pi/4)) for a in range(8)]:
                    if not inside(segs[j],xj-1.5,y+dy,z+dz) or not inside(segs[j+1],xj+2.25,y+dy,z+dz): ok=False;break
                if ok: good.append((round(y,1),round(z,1)))
            z+=2.0
        y+=2.0
    res[j]=good
    zs=sorted(set(g[1] for g in good if g[0]>0))
    print(j,xj,'valid pts',len(good),'port z-range',(zs[0],zs[-1]) if zs else None, 'center y=0 z:',sorted(g[1] for g in good if abs(g[0])<1))
json.dump({str(k):v for k,v in res.items()},open('<repo>/cad/first_print/diag/probe.json','w'))
