import trimesh, numpy as np, json
m=trimesh.load('cad_out_rev2/stl_pre_joint_bak/hull_seg1.stl')
print(m.is_watertight, m.bounds)
cur=json.load(open('src/rev2/joint_hw.json'))['1']['screws']
from scipy.spatial import cKDTree
T=cKDTree(m.sample(500000))
def din(y,z):
    xs=[153.6,155,157,159,160]
    pts=np.array([[x,y,z] for x in xs])
    d,_=T.query(pts); return d
for (y,z) in cur[:2]: print('cur',y,z,np.round(din(y,z),2))
print('grid d_in at x=153.6 | x=160 (min over x 153.6..160)')
for y in range(14,48,3):
    row=[]
    for z in range(40,160,8):
        d=din(y,z); row.append(f'{d.min():.1f}')
    print(y,' '.join(row))
