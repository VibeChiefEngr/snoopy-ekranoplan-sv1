"""In-plane z-rotation so a print STL fits the 220 x 220 bed (no scaling); keeps z-min 0 and re-centres on x/y."""
import sys, numpy as np, trimesh
for p in sys.argv[1:]:
    m = trimesh.load(p); best = None
    for a in np.arange(0, 90.1, 1.0):
        r = m.copy(); r.apply_transform(trimesh.transformations.rotation_matrix(np.radians(a), [0, 0, 1]))
        e = r.extents
        if best is None or max(e[:2]) < best[1]: best = (a, max(e[:2]), r)
    a, w, r = best
    c = r.bounds.mean(0); r.apply_translation([-c[0], -c[1], -r.bounds[0][2]])
    r.export(p); print(p.split('/')[-1], 'rot', a, 'deg -> footprint', np.round(r.extents, 1), 'watertight', r.is_watertight)
