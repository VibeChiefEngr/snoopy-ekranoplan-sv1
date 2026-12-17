"""Build the v4 hull pieces (H1a..H5b + lids) from the read-only snapshot and save them in the
ASSEMBLY frame (x aft from bow, z up from the wing underside datum) as STEP + BREP, for clash checks.
Writes only to hardware_integration/hull_v4_asm/."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'hull_v4_asm')
sys.path.insert(0, HERE)
import hull_v4_snapshot as H
import cadquery as cq
parts = H.build_parts()
info = {}
for nm, (sh, up, x0, x1) in parts.items():
    p = os.path.join(OUT, f'{nm}.step')
    cq.exporters.export(cq.Workplane().add(sh), p)
    sh.exportBrep(os.path.join(OUT, f'{nm}.brep'))
    bb = sh.BoundingBox()
    info[nm] = dict(x0=x0, x1=x1, vol_cm3=sh.Volume() / 1000, bbox=[bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax])
    print(nm, info[nm], flush=True)
json.dump(info, open(os.path.join(OUT, 'hull_v4_asm.json'), 'w'), indent=1)
print('HULL EXPORT DONE')
