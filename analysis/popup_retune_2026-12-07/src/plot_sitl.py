#!/usr/bin/env python3
"""SITL comparison of it7 vs retuned candidates (A/B/C) on v6.7 S274 + E1b + OpenFOAM laterals: tsc1_lazy, tsc5_pop45, tsc2_g5."""
import csv, json, os, sys
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); S = f'{ROOT}/sitl'
SETS = [t for t in ['it7', 'A', 'B', 'C'] if os.path.isdir(f'{S}/{t}')]
RUNS = [('tsc1_lazy', 'hold + lazy turn (tsc1_lazy)'), ('tsc5_pop45', '45° banked pop-up (tsc5_pop45)'), ('tsc2_g5', 'gentle 5° turn at 140 mm (tsc2_g5)')]
COL = dict(it7='k', A='tab:blue', B='tab:orange', C='tab:green')
def load(p):
    rows = [r for r in csv.DictReader(open(p)) if r.get('phase') == 'FREE']
    g = lambda k: np.array([float(r[k]) if r.get(k) not in ('', None) else np.nan for r in rows])
    d = {k: g(k) for k in ('t_rel', 'h_w', 'roll', 'pitch', 'V', 'clr_floatL', 'clr_floatR', 'contact')}
    d['t'] = d['t_rel'] - d['t_rel'][0]; d['gap'] = np.nanmin(np.vstack([d['clr_floatL'], d['clr_floatR']]), axis=0); return d
def met(d, run):
    t, h, gap = d['t'], d['h_w'], d['gap']; m = dict(t_end=round(float(t[-1]), 1), min_gap_mm=round(1e3 * float(np.nanmin(gap)), 1), max_roll=round(float(np.nanmax(np.abs(d['roll']))), 1))
    m['capsized'] = m['max_roll'] > 60; m['touch'] = m['min_gap_mm'] < 0
    w = (t > 20) & (t < 60) if run != 'tsc5_pop45' else (t > 3) & (t < 7.5)
    if w.any(): m['hold_mean_mm'] = round(1e3 * float(np.nanmean(h[w])), 1); m['hold_sd_mm'] = round(1e3 * float(np.nanstd(h[w])), 1)
    ipk = int(np.nanargmax(h)); m['peak_h_mm'] = round(1e3 * float(h[ipk]), 0); m['t_peak'] = round(float(t[ipk]), 1)
    if run == 'tsc5_pop45':
        hi = np.where(h > 0.3)[0]
        if len(hi):
            m['turn_min_gap_mm'] = round(1e3 * float(np.nanmin(gap[hi[0]:hi[-1] + 1])), 1)
            m['reentry_min_gap_mm'] = round(1e3 * float(np.nanmin(gap[hi[-1]:])), 1); m['reentry_min_h_mm'] = round(1e3 * float(np.nanmin(h[hi[-1]:])), 1)
            post = (t > t[hi[-1]] + 3); m['post_hold_mean_mm'] = round(1e3 * float(np.nanmean(h[post])), 1) if post.any() else None
            m['post_hold_sd_mm'] = round(1e3 * float(np.nanstd(h[post])), 1) if post.any() else None
    return m
M = {}; fig, ax = plt.subplots(2, 3, figsize=(17, 8.5))
for j, (run, title) in enumerate(RUNS):
    for tag in SETS:
        p = f'{S}/{tag}/{run}/physics.csv'
        if not os.path.exists(p): continue
        d = load(p); m = met(d, run); M.setdefault(tag, {})[run] = m
        lab = f"{tag}: gap {m['min_gap_mm']:.0f} mm" + (' TOUCH' if m['touch'] else '') + (' CAPSIZE' if m['capsized'] else '')
        ax[0, j].plot(d['t'], 1e3 * d['h_w'], color=COL[tag], lw=1.1, label=lab); ax[1, j].plot(d['t'], 1e3 * d['gap'], color=COL[tag], lw=1.1)
    ax[0, j].set_title(title); ax[0, j].axhline(85, color='grey', ls=':'); ax[0, j].set_ylabel('wing-bottom height h_w [mm]'); ax[0, j].legend(fontsize=8)
    ax[1, j].axhline(0, color='r', lw=0.8); ax[1, j].set_ylabel('min float gap [mm]'); ax[1, j].set_xlabel('time since FREE [s]')
    if run == 'tsc1_lazy': ax[0, j].set_ylim(0, 200); ax[1, j].set_ylim(-10, 150)
    if run == 'tsc2_g5': ax[1, j].set_ylim(-10, 200)
fig.suptitle('ArduPlane SITL, v6.7 S274 + E1b 7.0 mm + OpenFOAM laterals: it7 vs large-signal retune candidates'); fig.tight_layout()
os.makedirs(f'{ROOT}/figures', exist_ok=True); fig.savefig(f'{ROOT}/figures/sitl_popup_retune.png', dpi=110)
# zoom on the pop-up
fig, ax = plt.subplots(3, 1, figsize=(10, 9), sharex=True)
for tag in SETS:
    p = f'{S}/{tag}/tsc5_pop45/physics.csv'
    if not os.path.exists(p): continue
    d = load(p); ax[0].plot(d['t'], 1e3 * d['h_w'], color=COL[tag], label=tag); ax[1].plot(d['t'], d['roll'], color=COL[tag]); ax[2].plot(d['t'], 1e3 * d['gap'], color=COL[tag])
ax[0].set_ylabel('h_w [mm]'); ax[0].legend(); ax[1].set_ylabel('roll [deg]'); ax[2].set_ylabel('min float gap [mm]'); ax[2].axhline(0, color='r'); ax[2].set_ylim(-20, 600); ax[2].set_xlabel('time since FREE [s]')
fig.suptitle('tsc5_pop45: 45° banked pop-up, descent and re-entry'); fig.tight_layout(); fig.savefig(f'{ROOT}/figures/sitl_tsc5_popup_zoom.png', dpi=110)
json.dump(M, open(f'{ROOT}/out/sitl_metrics.json', 'w'), indent=1); print(json.dumps(M, indent=1))
