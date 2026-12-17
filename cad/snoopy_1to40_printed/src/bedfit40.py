"""Bed-fit check for Ender 3 V3 SE (220x220x250). Uses each part's print 'up' vector from manifest,
rotates the mesh so up->+Z, then searches the in-plane rotation that minimises the footprint
of the 2-D convex hull. Margin: 4 mm (usable 216x216) for skirt/brim-free LW-PLA; Z limit 250."""
import json, os, sys, math
import numpy as np, trimesh
from scipy.spatial import ConvexHull
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
EXP = os.path.join(ROOT, os.environ.get('SNOOPY_EXP', 'exports'))
BED, ZMAX, MARGIN = 220.0, 250.0, 4.0
def rot_to_z(u):
    u = np.asarray(u, float); u /= np.linalg.norm(u); z = np.array([0, 0, 1.0])
    v = np.cross(u, z); c = float(np.dot(u, z))
    if np.linalg.norm(v) < 1e-9: return np.eye(3) if c > 0 else np.diag([1, -1, -1.0])
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + vx + vx @ vx * (1 / (1 + c))
def fit(path, up):
    m = trimesh.load(path); P = m.vertices @ rot_to_z(up).T
    h = P[:, 2].max() - P[:, 2].min(); xy = P[:, :2]; hull = xy[ConvexHull(xy).vertices]
    best = None
    for a in np.arange(0, 180, 0.5):
        r = math.radians(a); R = np.array([[math.cos(r), -math.sin(r)], [math.sin(r), math.cos(r)]])
        q = hull @ R.T; w, d = np.ptp(q[:, 0]), np.ptp(q[:, 1]); w, d = max(w, d), min(w, d)
        key = max(w, d)
        if best is None or key < best[0]: best = (key, a, w, d)
    return h, best
def main():
    man = json.load(open(os.path.join(EXP, 'manifest.json'))); rows = []; bad = 0
    for nm, d in sorted(man.items()):
        h, (k, a, w, dd) = fit(os.path.join(EXP, 'stl', d['file'] + '.stl'), d['up'])
        ok = (w <= BED - MARGIN) and (dd <= BED - MARGIN) and (h <= ZMAX)
        bad += (not ok)
        rows.append((nm, d['qty'], round(w, 1), round(dd, 1), round(h, 1), a, 'OK' if ok else 'FAIL', round(min(BED - MARGIN - w, ZMAX - h), 1)))
    out = os.path.join(ROOT, 'reports', os.path.basename(EXP) + '_bedfit.csv')
    with open(out, 'w') as f:
        f.write('part,qty,footprint_long_mm,footprint_short_mm,height_mm,rot_deg,result,min_margin_mm\n')
        for r in rows: f.write(','.join(map(str, r)) + '\n')
    for r in rows: print(*r)
    print('FAILS', bad, '->', out)
if __name__ == '__main__': main()
