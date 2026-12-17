import sys, os, json
sys.path.insert(0, '<repo>/cad/snoopy_1to40_printed/src')
os.environ.setdefault('SNOOPY_WING','semi')
import geom40 as G
from shapely.geometry import Polygon
import numpy as np
print('WING', G.WING, 'SPAN', G.SPAN, 'CR', G.CR, 'CT', G.CT, 'MAC', G.MAC, 'XMACLE', G.X_MAC_LE, 'X_WLE', G.X_WLE, 'TANLE', G.TAN_LE, 'S', G.S_REF, 'TE', G.TE_CHORD, 'FLAP', G.FLAP_Y, 'AIL', G.AIL_Y)
print('HULL_LEN', G.HULL_LEN, 'X_STEP', G.X_STEP)
print('TAIL', G.TAIL); print('FIN', G.FIN); print('NAC', G.NAC); print('PYLON', G.PYLON); print('FLT', G.FLT); print('INC', G.TAIL_INC)
for x in np.linspace(5, G.HULL_LEN-5, 25):
    p = Polygon(G.sec_yz(x, aft=x > G.X_STEP))
    b, zk, zd, hc, r = G.hull_params(x, x > G.X_STEP)
    print(f'x {x:6.1f} area {p.area:7.0f} perim {p.length:6.1f} b {b:5.1f} zk {zk:5.1f} zd {zd:5.1f} bounds {np.round(p.bounds,1)}')
af = G.af_poly(100.0); print('af area c=100', af.area, af.length, af.bounds)
