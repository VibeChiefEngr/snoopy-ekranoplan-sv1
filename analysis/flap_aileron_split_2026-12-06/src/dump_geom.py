"""dump v6.6 CAD geometry (1:40 semi-scale wing) to outputs/cad_geometry.json  [CAD-measured]"""
import sys, json, numpy as np
sys.path.insert(0, '<repo>/cad/snoopy_1to40_printed/src')
import geom40 as G
from shapely.geometry import Polygon, box
xs = np.linspace(0, G.HULL_LEN, 300)
A = []; H = []; Wd = []
for x in xs:
    p = Polygon(G.sec_yz(x)); b = p.bounds; A.append(p.area); Wd.append(b[2] - b[0]); H.append(b[3] - b[1])
A = np.array(A)
d = dict(
 SEMI=G.SEMI, CR=G.CR, CT=G.CT, X_WLE=G.X_WLE, TAN_LE=G.TAN_LE, MAC=G.MAC, X_MAC_LE=G.X_MAC_LE, TE_CHORD=G.TE_CHORD,
 FLAP_Y=list(G.FLAP_Y), AIL_Y=list(G.AIL_Y), S_REF=G.S_REF,
 TAIL=G.TAIL, TAIL_INC=G.TAIL_INC, FIN=G.FIN, FLT=G.FLT, HULL_LEN=G.HULL_LEN,
 hull_vol_mm3=float(np.trapezoid(A, xs)), hull_Amax_mm2=float(A.max()), hull_side_mm2=float(np.trapezoid(H, xs)), hull_Wmax=max(Wd), hull_Hmax=max(H),
 X_CG_mm=630.095, Z_CG_OF_mm=47.337, Z_CG_SIM_mm=80.5)
json.dump(d, open('../outputs/cad_geometry.json', 'w'), indent=1)
print(json.dumps(d, indent=1)[:1500])
