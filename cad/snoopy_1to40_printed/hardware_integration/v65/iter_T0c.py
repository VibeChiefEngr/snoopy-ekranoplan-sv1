"""v6.5 iteration 2 on T0c: +2 walls (1 mm inward) on the nacelle walls over the box-to-tailcone corner x 1118-1158 (LC2a hot spot after iteration 1)."""
import os, sys
__file__ = os.path.abspath('v65/make_v65_fixes.py'); sys.argv = ['x', 'NONE']
exec(open('v65/make_v65_fixes.py').read())
from shapely.affinity import affine_transform
N = imp(f'{OUT}/T0c_nacelle_cr2805_v65.step'); v0 = N.Volume(); W2 = 1.0; DX = 2.0
def cav(x):
    polys = sec_polys(N, 0, x, [1, 2]); fill = [Polygon(p.exterior) for p in polys]
    depth = [sum(1 for j, f in enumerate(fill) if j != i and f.area > fill[i].area and f.contains(polys[i].representative_point())) for i in range(len(polys))]
    return unary_union([Polygon(p.exterior) for p, d in zip(polys, depth) if d % 2 == 1 and p.area >= 30])
add = []
for x0 in np.arange(1118.0, 1158.0 - 1e-6, DX):
    cv = cav(x0 + 0.05).intersection(cav(x0 + DX - 0.05))
    band = cv.difference(cv.buffer(-W2, join_style=2)).buffer(0.05, join_style=2).simplify(0.03)
    for g in getattr(band, 'geoms', [band]):
        if g.area > 0.5:
            pts = list(g.exterior.coords)[:-1]
            s = cq.Workplane('YZ', origin=(x0 - 0.03, 0, 0)).polyline(pts).close().extrude(DX + 0.06).val()
            for h in g.interiors: s = s.cut(cq.Workplane('YZ', origin=(x0 - 0.1, 0, 0)).polyline(list(h.coords)[:-1]).close().extrude(DX + 0.2).val())
            add.append(s)
S = N.fuse(*add)
for c in (cyl((1116.5, 0, 293.0), (1116.5, 0, 300.1), 1.7),): S = S.cut(c)
M0 = json.load(open(JP))['T0c_nacelle_cr2805_v65']['note']
save('T0c_nacelle_cr2805_v65', S, 'LWPLA', 0.62, M0.split('; dV')[0] + f'; iteration 2: +1 mm (2 walls) inward on all walls over the box-to-tailcone corner x 1118-1158; dV total {(S.Volume()-v0)/1000 + 1.85:+.2f} cm3', [1, 0, 0], 'v6_parts/T0c_nacelle_cr2805_v6.step')
