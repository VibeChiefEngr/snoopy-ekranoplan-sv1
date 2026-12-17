"""T0c iteration 2b: 1.2 mm inner doubler on the side walls across the box-to-tailcone corner (2 clean prisms), replaces the stacked-band iteration 2 (unmeshable)."""
import os, sys
__file__ = os.path.abspath('v65/make_v65_fixes.py'); sys.argv = ['x', 'T0c']
exec(open('v65/make_v65_fixes.py').read())       # rebuild iteration 1 (bottom-skin doubler)
N = imp(f'{OUT}/T0c_nacelle_cr2805_v65.step'); v0 = N.Volume(); T = 1.2
P = np.vstack(sec_segments(N, 2, 312.0, 60)); add = []
xs = np.arange(1112.0, 1147.01, 0.5)
yt = np.abs(P[P[:, 0] > 1162.0, 1]).max(); yc = np.abs(P[(P[:, 0] > 1100) & (P[:, 0] < 1130), 1]).max()
yo = np.where(xs <= 1138.0, yc, yc + (yt - yc) * (xs - 1138.0) / (1162.95 - 1138.0)); print('yc yt', yc, yt)
for sg in (1, -1):
    for (xa, xb, za, zb) in ((1112.0, 1138.0, 296.0, 329.5), (1138.0, 1147.0, 301.5, 323.0)):
        m = (xs >= xa) & (xs <= xb); X = xs[m]; Y = yo[m]
        outer = [(x, sg * (y - 0.9)) for x, y in zip(X, Y)]; inner = [(x, sg * (y - 1.0 - T)) for x, y in zip(X, Y)]
        add.append(prism_xy(Polygon(outer + inner[::-1]).buffer(0), za, zb))
print('half-width', yo[0], yo[-1])
S = N.fuse(*add)
note = json.load(open(JP))['T0c_nacelle_cr2805_v65']['note'].split('; dV')[0]
save('T0c_nacelle_cr2805_v65', S, 'LWPLA', 0.62, note + f'; iteration 2: {T:g} mm inner doubler on both side walls across the box-to-tailcone corner, x 1112-1147; dV total {(S.Volume()-v0)/1000 + 1.85:+.2f} cm3', [1, 0, 0], 'v6_parts/T0c_nacelle_cr2805_v6.step')
import cadquery as cq
b = imp(f'{OUT}/T0b_stub_pylon_v65.step'); dz = b.BoundingBox().zmax - S.BoundingBox().zmin
u = b.fuse(S.translate(cq.Vector(0, 0, dz - 0.01))); print('union valid', u.isValid(), len(u.Solids()))
cq.exporters.export(u, f'{OUT}/FEA_T0bc_union_v65.step')
