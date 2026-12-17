import cadquery as cq, numpy as np, sys
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.gp import gp_Pln, gp_Pnt, gp_Dir
H = cq.importers.importStep('../../shop_next/hull_v6_parts/H3a_wing_stub.step').val()
bb = H.BoundingBox(); print('H3a bbox', [round(v,1) for v in (bb.xmin,bb.ymin,bb.zmin,bb.xmax,bb.ymax,bb.zmax)], 'vol', round(H.Volume()/1000,2), 'nsol', len(H.Solids()))
def sec(axis, val):
    o=[0,0,0]; o[axis]=val; d=[0,0,0]; d[axis]=1
    s=BRepAlgoAPI_Section(H.wrapped, gp_Pln(gp_Pnt(*o), gp_Dir(*d))); s.Build()
    return [np.array([e.positionAt(t).toTuple() for t in np.linspace(0,1,12)]) for e in cq.Shape.cast(s.Shape()).Edges()]
# plane x=547.8: what material surrounds the bore (y,z)
for X in (530, 547.8, 565):
    segs = sec(0, X); P = np.vstack(segs) if segs else np.zeros((0,3))
    print('x', X, 'nseg', len(segs), 'y,z range', P[:,1].min().round(1) if len(P) else None, P[:,1].max().round(1) if len(P) else None, P[:,2].min().round(1) if len(P) else None, P[:,2].max().round(1) if len(P) else None)
# along y=0 and y=30: z-extents of material versus x (inside test)
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.TopAbs import TopAbs_IN
def inside(p):
    c=BRepClass3d_SolidClassifier(H.wrapped, gp_Pnt(*p), 1e-4); return c.State()==TopAbs_IN
for Y in (0, 20, 40, 48):
    print('y', Y)
    for X in range(500, 600, 6):
        col=''.join('#' if inside((X,Y,z)) else '.' for z in np.arange(-2, 50, 1.0))
        print(f'  x{X:4d} {col}')
