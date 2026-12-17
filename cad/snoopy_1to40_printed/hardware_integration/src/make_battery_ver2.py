"""CNHL Black 3S 1300 Ver.2.0 130C (chinahobbyline listing 2026-12-05): 78 x 39 x 19 mm (1-5 mm tolerance), 113 g +-5, 12 AWG leads, XT60. Rough model, same frame as the older pack:
x along the pack (leads exit at x=0 face -> -x), centred y, bottom z=0."""
import os, hashlib, cadquery as cq
from cadquery import Vector as V
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'vendor_step', 'modeled'); nm = 'cnhl_black_3s1300_v2_130c'
Lp, W, H = 78, 39, 19
def box(x0, x1, y0, y1, z0, z1): return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))
def cylx(x0, x1, r, y=0, z=0): return cq.Solid.makeCylinder(r, x1 - x0, V(x0, y, z), V(1, 0, 0))
b = cq.Workplane().box(Lp, W, H, centered=(True, True, False)).edges('|Z').fillet(3.0).val().translate(V(Lp / 2, 0, 0))
b = b.fuse(cylx(-14, 0, 2.6, y=-6, z=14.1)).fuse(cylx(-14, 0, 2.6, y=6, z=14.1)).fuse(box(-30, -14, -8.1, 8.1, 10.0, 18.2)).clean()
p = os.path.join(OUT, nm + '.step'); cq.exporters.export(cq.Workplane().add(b), p)
bb = b.BoundingBox(); print(nm, round(bb.xmin, 1), round(bb.xmax, 1), round(bb.ymin, 1), round(bb.ymax, 1), round(bb.zmin, 1), round(bb.zmax, 1), round(b.Volume()))
print(hashlib.sha256(open(p, 'rb').read()).hexdigest())
