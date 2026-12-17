"""Coarse tessellation of the origin-placed parts of placements_v66.csv -> viz_v66.npz (for light renders on the box). Run from hardware_integration."""
import csv, numpy as np, cadquery as cq, sys
pl = sys.argv[1] if len(sys.argv) > 1 else 'placements_v66.csv'
V, F, ID, names, cols = [], [], [], [], []; off = 0
for i, r in enumerate(csv.DictReader(open(pl))):
    if any(float(r[k] or 0) != 0 for k in ('x', 'y', 'z', 'rx', 'ry', 'rz')): continue
    p = r['part']
    try:
        s = cq.Shape.importBrep(p) if p.endswith('.brep') else cq.importers.importStep(p).val()
        vs, fs = s.tessellate(0.25, 0.5)
    except Exception as e: print('skip', r['instance'], e, flush=True); continue
    v = np.array([q.toTuple() for q in vs]); f = np.array(fs) + off; off += len(v)
    V.append(v); F.append(f); ID.append(np.full(len(f), len(names))); names.append(r['instance']); cols.append(r['color'])
    print(r['instance'], len(f), flush=True)
np.savez_compressed('v66/viz_v66.npz', V=np.vstack(V), F=np.vstack(F), ID=np.concatenate(ID), names=np.array(names), cols=np.array(cols)); print('VIZ_DONE')
