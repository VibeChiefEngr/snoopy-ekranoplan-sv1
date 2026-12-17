import sys, cadquery as cq, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from shapely.geometry import Polygon
nm, axis = sys.argv[1], sys.argv[2]; vals=[float(v) for v in sys.argv[3].split(',')]
sh = cq.Shape.importBrep(f'hull_v6_parts/{nm}.brep')
fig, axs = plt.subplots(1, len(vals), figsize=(6*len(vals), 6))
for ax, v in zip(axs if len(vals)>1 else [axs], vals):
    n = {'x':(1,0,0),'y':(0,1,0),'z':(0,0,1)}[axis]; o = tuple(v*c for c in n)
    s = sh.intersect(cq.Solid.makeBox(4000,4000,4000, cq.Vector(-2000,-2000,-2000)).translate(cq.Vector(0,0,0))) if False else sh
    pl = cq.Face.makePlane(3000,3000,basePnt=o,dir=n)
    sec = sh.intersect(pl)
    for f in sec.Faces():
        for w in [f.outerWire()]+f.innerWires():
            pts = [w.positionAt(t).toTuple() for t in [k/300 for k in range(301)]]
            i,j = {'x':(1,2),'y':(0,2),'z':(0,1)}[axis]
            ax.plot([p[i] for p in pts],[p[j] for p in pts],'k-',lw=0.7)
    ax.set_aspect('equal'); ax.set_title(f'{nm} {axis}={v}'); ax.grid(alpha=.3)
plt.savefig(f'logs_v6/sec_{nm}_{axis}.png', dpi=110, bbox_inches='tight')
