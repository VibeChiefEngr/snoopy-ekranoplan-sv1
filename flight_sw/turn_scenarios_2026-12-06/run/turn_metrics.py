#!/usr/bin/env python3
"""Metrics + comparison figure for the 180-degree turn scenarios.
Usage: turn_metrics.py OUTDIR  (reads logs/<run>/physics.csv for the runs listed in SC below)"""
import sys, os, csv, json, math
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
from turn_lib import *
plt.style.use('dark_background'); BG = '#0d1117'
plt.rcParams.update({'figure.facecolor': BG, 'axes.facecolor': BG, 'savefig.facecolor': BG, 'font.size': 11, 'axes.grid': True, 'grid.alpha': 0.25})
COL = ['#8b949e', '#58a6ff', '#3fb950', '#e3b341', '#f85149', '#d2a8ff', '#f0883e']
res = {}; D = {}
for run, lab in SC + EXTRA:
    if not os.path.exists(f'{ROOT}/logs/{run}/physics.csv'): continue
    d = load(run); m, aux = metrics(d); m['label'] = lab; res[run] = m; D[run] = (d, aux)
json.dump(res, open(f'{OUT}/turn_metrics.json', 'w'), indent=1)
for r, m in res.items(): print(r, m)
# ---- figure: ground tracks + height / gap / bank vs time ----
fig = plt.figure(figsize=(17, 10)); gs = fig.add_gridspec(3, 2, width_ratios=[1, 1.25])
axT = fig.add_subplot(gs[:, 0]); axH = fig.add_subplot(gs[0, 1]); axG = fig.add_subplot(gs[1, 1], sharex=axH); axB = fig.add_subplot(gs[2, 1], sharex=axH)
for i, (run, lab) in enumerate([x for x in SC + EXTRA if x[0] in res][:7]):
    d, (i0, i180, iend, lat, n, e, h0, sgn) = D[run]; t = d['t_rel']
    sl = slice(i0 - 100, min(iend + 100, len(t))); sl0 = slice(i0, min(iend + 1, len(t)))
    # rotate so the initial heading points up (x = right of initial heading, y = ahead); mirror left turns to right
    fwd = n * math.cos(h0) + e * math.sin(h0); sd = lat * sgn
    ls = '--' if run.startswith(('tsc3b', 'tsc5b')) else '-'
    axT.plot(sd[sl0], fwd[sl0], color=COL[i % 7], lw=2, ls=ls, label=f"{lab}: width {res[run]['width_m']:.0f} m")
    tt = t[sl] - t[i0]
    axH.plot(tt, d['h_w'][sl] * 1000, color=COL[i % 7], lw=1.8, ls=ls)
    axG.plot(tt, d['clr_min'][sl] * 1000, color=COL[i % 7], lw=1.5, ls=ls)
    axB.plot(tt, d['roll'][sl] * sgn, color=COL[i % 7], lw=1.5, ls=ls)
axT.set_aspect('equal'); axT.set_xlabel('lateral offset from initial track (m)'); axT.set_ylabel('distance along initial heading (m)')
axT.set_title('Ground tracks (left turns mirrored; start at origin, heading up)'); axT.legend(fontsize=8.5, loc='lower right')
axH.set_ylabel('wing height (mm)'); axH.set_yscale('log'); axH.set_ylim(40, 1300); axG.set_ylabel('lowest float gap (mm)'); axG.set_ylim(-10, 400)
axG.axhline(30, color='#f0883e', ls='--', lw=1); axB.set_ylabel('bank (deg)'); axB.set_xlabel('time since switch (s)'); axB.set_xlim(-3, 110)
fig.suptitle('Snoopy 180 deg turn scenarios at 12.5 m/s target (flown ~13): ArduPlane SITL + snoopy_popup.lua', fontsize=15, fontweight='bold'); fig.tight_layout()
fig.savefig(f'{OUT}/fig_turn_scenarios.png', dpi=100)
