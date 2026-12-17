import sys, math
sys.argv=['x']
sys.path.insert(0,'<repo>/cad/src/rev2'); sys.path.insert(0,'<repo>/cad/src')
import os
os.chdir('<repo>/cad/src/rev2')
import airframe2 as F
from shapely.geometry import Point
for xj in F.SEG_X[1:-1]:
    rr,fr,h,k=F.joint_polys(xj)
    common=rr.intersection(fr)
    b,zk,zd,hc,r=F.hull_params(xj, xj>=F.X_STEP-1e-6)
    print(xj, 'b%.1f zk%.1f zd%.1f hc%.0f r%.0f'%(b,zk,zd,hc,r),'ring area %.0f common %.0f'%(rr.area,common.area),'holes',len(h),'keys',len(k), 'bounds',[round(v,1) for v in common.bounds])
    # ring max inscribed radius
    print('   max clearance (buffer test): ', max(rr_ for rr_ in [x/10 for x in range(1,40)] if not common.buffer(-rr_).is_empty))
