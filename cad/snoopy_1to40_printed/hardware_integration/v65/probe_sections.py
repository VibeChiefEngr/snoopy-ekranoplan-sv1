import cadquery as cq, sys, numpy as np
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.gp import gp_Pln, gp_Pnt, gp_Dir
def section(shape, axis, val):
    o = [0,0,0]; o[axis] = val; d = [0,0,0]; d[axis] = 1
    sec = BRepAlgoAPI_Section(shape.wrapped, gp_Pln(gp_Pnt(*o), gp_Dir(*d))); sec.Build()
    w = cq.Shape.cast(sec.Shape()); segs = []
    for e in w.Edges():
        segs.append([e.positionAt(t).toTuple() for t in np.linspace(0, 1, 8)])
    return np.array(segs)
f, axis, vals = sys.argv[1], int(sys.argv[2]), [float(v) for v in sys.argv[3].split(',')]
s = cq.importers.importStep(f).val(); bb = s.BoundingBox()
print(f.split('/')[-1], 'bbox', [round(v,1) for v in (bb.xmin,bb.ymin,bb.zmin,bb.xmax,bb.ymax,bb.zmax)], 'vol', round(s.Volume()/1000,2))
for v in vals:
    p = section(s, axis, v); np.save(f'/tmp/sec_{f.split("/")[-1]}_{axis}_{v:g}.npy', p)
    print('section', axis, v, 'nseg', len(p))
