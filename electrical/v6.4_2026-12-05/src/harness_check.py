"""Sample every harness route at 4 mm and report samples that fall inside any solid part (implicit distance < 0)."""
import sys, os, glob, json, csv
import numpy as np, pyvista as pv
sys.path.insert(0, os.path.dirname(__file__))
from harness_routes import ROUTES
D = os.path.abspath(os.path.dirname(__file__) + '/../cad')
meshes = {os.path.basename(f)[:-4]: pv.read(f).extract_surface().triangulate() for f in glob.glob(D + '/mesh/*.stl')}
# endpoints legitimately terminate inside / on their part
rows = []
for rid, (lab, ck, d, pts, dashed) in ROUTES.items():
    P = np.array(pts, float); S = []
    for a, b in zip(P[:-1], P[1:]):
        n = max(int(np.linalg.norm(b - a) / 4), 1)
        S += [a + (b - a) * t for t in np.linspace(0, 1, n, endpoint=False)]
    S.append(P[-1]); S = np.array(S)
    inner = S[3:-3] if len(S) > 8 else S[1:-1]
    cloud = pv.PolyData(inner)
    hits = {}
    for n, m in meshes.items():
        b = m.bounds
        sel = (inner[:, 0] > b[0] - 1) & (inner[:, 0] < b[1] + 1) & (inner[:, 1] > b[2] - 1) & (inner[:, 1] < b[3] + 1) & (inner[:, 2] > b[4] - 1) & (inner[:, 2] < b[5] + 1)
        if not sel.any(): continue
        c = pv.PolyData(inner[sel]).compute_implicit_distance(m)
        dd = np.array(c['implicit_distance'])
        k = int((dd < -0.2).sum())
        if k:
            hits[n] = (k, round(float(dd.min()), 1)); print('   ', rid, n, np.round(inner[sel][dd < -0.2], 0).tolist()[:4])
    rows.append(dict(route=rid, samples=len(inner), inside_parts=json.dumps(hits)))
    print(rid, hits, flush=True)
with open(D + '/harness_check.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['route', 'samples', 'inside_parts']); w.writeheader(); w.writerows(rows)
