import os, sys, json, glob
import cadquery as cq
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, '..', 'hull_v4_asm')
info = json.load(open(os.path.join(D, 'hull_v4_asm.json')))
shapes = {n: cq.Shape.importBrep(os.path.join(D, n + '.brep')) for n in info}
xs = [float(a) for a in sys.argv[1].split(',')]
out = sys.argv[2]
n = len(xs); cols = 4; rows = (n + cols - 1) // cols
fig, axs = plt.subplots(rows, cols, figsize=(4 * cols, 4 * rows))
for ax, x in zip(axs.flat, xs):
    pl = cq.Face.makePlane(400, 400, basePnt=cq.Vector(x, 0, 100), dir=cq.Vector(1, 0, 0))
    for nm, sh in shapes.items():
        bb = sh.BoundingBox()
        if not (bb.xmin - 0.1 <= x <= bb.xmax + 0.1): continue
        sec = sh.intersect(pl)
        for e in sec.Edges():
            pts = [e.positionAt(t) for t in [i / 20 for i in range(21)]]
            ax.plot([p.y for p in pts], [p.z for p in pts], 'k-', lw=0.8)
    ax.set_title(f'x={x:.0f}'); ax.set_aspect('equal'); ax.grid(True, lw=0.3)
    ax.set_xlim(-60, 60); ax.set_ylim(-30, 150)
plt.tight_layout(); plt.savefig(out, dpi=80)
print('ok')
