import trimesh, numpy as np, json
from scipy.spatial import cKDTree
m=trimesh.load('cad_out_rev2/stl_pre_joint_bak/hull_seg1.stl')
S=m.sample(800000); S=S[S[:,0]<=154.0]; T=cKDTree(S)
c=json.load(open('src/rev2/joint_cand.json'))['1']['cand']
def din(y,z,x=153.6): return T.query([[x,y,z]])[0][0]
out=[]
for p in c:
    out.append((round(din(p[1],p[2]),2),p)); 
for d,p in sorted(out,key=lambda t:-t[0]): print(d,p)
print('cur', [(s,round(din(*s),2)) for s in json.load(open('src/rev2/joint_hw.json'))['1']['screws'][:2]])
