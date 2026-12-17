import sys, json, numpy as np, trimesh
from shapely.geometry import Polygon
from shapely.strtree import STRtree
from shapely.ops import nearest_points
name=sys.argv[1]
m=trimesh.load(f"out/{name}_oriented.stl"); m.merge_vertices()
zmax=m.extents[2]; hs=np.arange(0.1,zmax-0.05,1.0)
secs=m.section_multiplane(plane_origin=[0,0,0],plane_normal=[0,0,1],heights=hs)
L=[]
for h,s in zip(hs,secs):
    if s is None: continue
    loops=[]
    for e in s.discrete:
        if len(e)>=4:
            p=Polygon(e)
            if not p.is_valid: p=p.buffer(0)
            if p.area>0.2: loops.append(p)
    n=len(loops); mn=None; cross=0; crosspt=None; mnpt=None; mnpair=None
    if n>1:
        T=STRtree(loops)
        for i,p in enumerate(loops):
            for j in T.query(p.buffer(1.5)):
                if j<=i: continue
                q=loops[j]
                if p.boundary.intersects(q.boundary):
                    cross+=1; 
                    if crosspt is None: crosspt=list(map(float,p.boundary.intersection(q.boundary).representative_point().coords[0]))
                    d=0.0
                else:
                    d=p.boundary.distance(q.boundary)
                if mn is None or d<mn:
                    mn=d; mnpt=[round(float(c),1) for c in nearest_points(p.boundary,q.boundary)[0].coords[0]] if d>0 else crosspt
                    mnpair=[round(p.area,1),round(q.area,1)]
    L.append({'z':round(float(h),1),'minwall':None if mn is None else round(float(mn),2),'cross':cross,'cp':crosspt,'mp':mnpt,'pair':mnpair,'nloops':n})
mw=[l['minwall'] for l in L if l['minwall'] is not None]
res={'part':name,'layers':L,'min_wall_geom':min(mw) if mw else None,'p05_wall_geom':float(np.percentile(mw,5)) if mw else None,
 'cross_layers':sum(1 for l in L if l['cross']),'lt08_layers':sum(1 for x in mw if x<0.8),'lt04_layers':sum(1 for x in mw if x<0.4),'n_layers':len(L)}
json.dump(res,open(f"out/{name}_walls.json","w"))
print(name,'min',res['min_wall_geom'],'p05',res['p05_wall_geom'],'cross',res['cross_layers'],'<0.8',res['lt08_layers'],'<0.4',res['lt04_layers'],'/',res['n_layers'],flush=True)
