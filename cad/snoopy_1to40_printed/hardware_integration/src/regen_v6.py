"""Regenerate (1) the tail at TAIL_INC = -2.5 deg and (2) the wing panels at 0.8 mm skin (Option B, wing only),
using the project's build40 code UNCHANGED (module globals overridden in memory). Writes only to hardware_integration/regen/.
usage: regen_tail_wing.py tail|wing"""
import os, sys, json, time
SRC = '<repo>/cad/snoopy_1to40_printed/src'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'regen_v6'); os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, SRC); os.chdir(SRC)
import cadquery as cq
import geom40 as G
import build40 as B
what = sys.argv[1]
B.CLR_PIN = 0.4   # sockets 3.4 / 4.4 (DfAM S9 rule)
print('CLR_PIN', B.CLR_PIN, B.sockd('P3'), B.sockd('P4'))
t0 = time.time()
if what == 'tail':
    print('TAIL_INC was', G.TAIL_INC); G.TAIL_INC = -2.5
    B.tail()
elif what == 'wing':
    print('SKIN was', B.SKIN); B.SKIN = 0.8
    B.wing_panels()
info = {}
for nm, d in B.PARTS.items():
    sh = d['shape']
    cq.exporters.export(cq.Workplane().add(sh), os.path.join(OUT, f'{nm}.step'))
    sh.exportBrep(os.path.join(OUT, f'{nm}.brep'))
    c = sh.Center(); bb = sh.BoundingBox()
    info[nm] = dict(vol_cm3=round(sh.Volume() / 1000, 3), centroid=[round(c.x, 2), round(c.y, 2), round(c.z, 2)],
                    bbox=[bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax], group=d['group'], material=d['material'], note=d['note'])
    print(nm, info[nm]['vol_cm3'], info[nm]['centroid'], flush=True)
json.dump(info, open(os.path.join(OUT, f'regen_{what}.json'), 'w'), indent=1)
print(f'REGEN {what} DONE in {time.time()-t0:.0f}s')
