import sys, os, json, math
sys.path[:0]=['src/rev2','src','src/rev2hw','.']
import numpy as np, trimesh
from scipy.spatial import cKDTree
import params2 as P
from shapely.geometry import Polygon, Point
m=trimesh.load('cad_out_rev2/stl_pre_joint_bak/hull_seg1.stl')
S=m.sample(800000); S=S[S[:,0]<=154.0]; T=cKDTree(S)
din=lambda y,z: T.query([[153.6,y,z]])[0][0]
poly=Polygon(P.sec_yz(160.0,0.0,False)); bd=poly.exterior
C=json.load(open('src/rev2/joint_cand.json')); new=[]
for dist,y,z in C['1']['cand']:
    p=Point(y,z); ins=poly.exterior.distance(p)
    q=bd.interpolate(bd.project(p)); v=np.array([y-q.x,z-q.y]); v/=np.linalg.norm(v)
    for target in (5.2,):
        ny,nz=np.array([q.x,q.y])+v*target
        d=din(ny,nz); print(round(ins,2),(round(y,1),round(z,1)),'->',(round(ny,2),round(nz,2)),'d_in',round(d,2))
        if d>=1.9 and ny>0: new.append([dist,round(float(ny),2),round(float(nz),2)])
print(len(new),'kept')
C['1']['cand']=new; json.dump(C,open('src/rev2/joint_cand.json','w'),indent=1)
