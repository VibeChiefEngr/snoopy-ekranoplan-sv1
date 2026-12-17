"""export_ge_tables.py - export GE aero tables from the Python VLM sweep to CSV for the Julia twin.

Source: ../analysis/ge-vlm/results/sweep.json (linear VLM, polars at alpha = 2,4,6,8 deg).
For each config and h, CL, CDi, Cm (about wing-MAC LE) are fitted with a quadratic in
alpha, CDi = k(h) CL^2 (least-squares k), and evaluated on alpha = -4..12 deg (outside 2..8 deg is EXTRAPOLATION, flagged).
h is TE clearance / MAC (MAC = 0.3272 m); 'free air' is written as h = 3.0.
Output columns: cfg,h,alpha_deg,CL,CDi,Cm_le,extrap
"""
import json, os, numpy as np
SRC = '<repo>/analysis/ge-vlm/results_rev2/sweep_rev2.json'      # rev 2 tail (W+T, W+EP+T)
SRC_W = '<repo>/analysis/ge-vlm/results/sweep.json'                 # wing alone is tail-independent: rev 1 sweep
OUT = os.path.join(os.path.dirname(__file__), '..', 'data', 'ge_tables.csv')
CFGS = {'W': 'W', 'WT': 'W+T', 'WEPT': 'W+EP0.025+T'}
ALPHA = np.arange(-4, 12.01, 1.0)
H_FREE = 3.0
rows = json.load(open(SRC)) + [r for r in json.load(open(SRC_W)) if r['cfg'] == 'W']
# rev 2 sweep also holds tail-incidence cases: keep only the default -2 deg incidence polars
rows = [r for r in rows if r['cfg'] == 'W' or r.get('tail_inc', -2.0) == -2.0]
lines = ['cfg,h,alpha_deg,CL,CDi,Cm_le,extrap']
for tag, cfg in CFGS.items():
    P = [r for r in rows if r['cfg'] == cfg and r['kind'] == 'polar']
    hs = sorted({r['h'] for r in P if not r['free']})
    groups = [(h, [r for r in P if not r['free'] and r['h'] == h]) for h in hs]
    free = [r for r in P if r['free']]
    if free:
        groups.append((H_FREE, free))
    else:  # endplate config: no free-air case; hold the last (h=1) row
        groups.append((H_FREE, groups[-1][1]))
    for h, G in groups:
        G = sorted(G, key=lambda r: r['theta'])
        a = np.array([r['theta'] for r in G])
        fits = {k: np.polyfit(a, [r[k] for r in G], 2) for k in ('CL', 'Cm')}
        CLs = np.array([r['CL'] for r in G]); CDs = np.array([r['CDi'] for r in G])
        kfit = np.sum(CDs * CLs ** 2) / np.sum(CLs ** 4)      # CDi = k(h) CL^2
        for al in ALPHA:
            ex = int(al < a.min() or al > a.max())
            lines.append(f"{tag},{h:.4f},{al:.1f},{np.polyval(fits['CL'], al):.6f},"
                         f"{kfit * np.polyval(fits['CL'], al) ** 2:.7f},{np.polyval(fits['Cm'], al):.6f},{ex}")
open(OUT, 'w').write('\n'.join(lines) + '\n')
print('wrote', OUT, len(lines) - 1, 'rows')
