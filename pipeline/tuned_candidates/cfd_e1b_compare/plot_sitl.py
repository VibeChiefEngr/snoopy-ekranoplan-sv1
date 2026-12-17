#!/usr/bin/env python3
"""Compare SITL hold + pop-up re-entry for Dyad / it7 / Julia gains on the E1b + OpenFOAM-laterals plant."""
import csv, json, os, sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.abspath(__file__))
CAND = os.path.dirname(ROOT)
SETS = [('dyad', 'Dyad headless\nK_TH=1.36'), ('it7', 'it7 baseline\nK_TH=3.0'), ('julia', 'Julia tuner\n(existing)')]
RUNS = [('tsc1_lazy', 'Hold + shallow turn (tsc1_lazy)'), ('tsc5_pop45', 'Pop-up 45° (tsc5_pop45)')]
HC = 0.085

def load(path):
    rows = [r for r in csv.DictReader(open(path)) if r.get('phase') == 'FREE']
    if not rows:
        rows = list(csv.DictReader(open(path)))
    def g(k):
        return np.array([float(r[k]) if r.get(k) not in ('', None) else np.nan for r in rows])
    d = {k: g(k) for k in ('t_rel', 'h_w', 'roll', 'pitch', 'yaw', 'V', 'clr_floatL', 'clr_floatR', 'ch7', 'elev', 'ail')}
    d['t'] = d['t_rel']
    d['gap'] = np.nanmin(np.vstack([d['clr_floatL'], d['clr_floatR']]), axis=0)
    return d

def reentry(d):
    t, h, gap = d['t'], d['h_w'], d['gap']
    ipk = int(np.nanargmax(h)); tpk = float(t[ipk])
    after = t >= tpk
    below = np.where(after & (h < 0.30))[0]
    i0 = int(below[0]) if len(below) else ipk
    gmin = float(np.nanmin(gap[i0:]))
    hmin = float(np.nanmin(h[i0:]))
    return dict(peak_h_mm=1e3*float(h[ipk]), t_peak_s=tpk, reentry_min_float_gap_mm=1e3*gmin,
                reentry_min_h_mm=1e3*hmin, reentry_touch=gmin < 0, max_roll=float(np.nanmax(np.abs(d['roll']))),
                capsized=float(np.nanmax(np.abs(d['roll']))) > 60, V_min=float(np.nanmin(d['V'])))

def maybe(tag):
    base = os.path.join(CAND, f'cfd_e1b_{tag}')
    out = {}
    for run, _ in RUNS:
        p = os.path.join(base, 'sitl', run, 'physics.csv')
        if os.path.exists(p):
            d = load(p); out[run] = dict(d=d, m=reentry(d))
    return out

data = {tag: maybe(tag) for tag, _ in SETS}
# figure: 2 runs x 2 (height, gap)
fig, axes = plt.subplots(2, 2, figsize=(11, 7.2), sharex=False)
colors = {'dyad': '#c0392b', 'it7': '#1f6f4a', 'julia': '#2c5aa0'}
for j, (run, title) in enumerate(RUNS):
    axh, axg = axes[0, j], axes[1, j]
    axh.axhspan((HC-0.010)*1e3, (HC+0.010)*1e3, color='#2ecc71', alpha=0.18, label='85 ±10 mm')
    axh.axhline(HC*1e3, color='#2ecc71', lw=0.8, ls='--')
    axg.axhline(0, color='k', lw=0.8)
    axg.axhline(25, color='#888', lw=0.6, ls=':')
    for tag, lab in SETS:
        if run not in data[tag]:
            continue
        d = data[tag][run]['d']; m = data[tag][run]['m']
        axh.plot(d['t'], d['h_w']*1e3, color=colors[tag], lw=1.4, label=lab.replace('\n', ' '))
        axg.plot(d['t'], d['gap']*1e3, color=colors[tag], lw=1.4, label=lab.replace('\n', ' '))
        if run == 'tsc5_pop45':
            axh.axvline(m['t_peak_s'], color=colors[tag], lw=0.5, ls=':', alpha=0.6)
    axh.set_title(title); axh.set_ylabel('ride height h_w [mm]'); axh.grid(alpha=0.3)
    axg.set_title('float/hull gap (re-entry is after peak height)')
    axg.set_ylabel('min float gap [mm]'); axg.set_xlabel('t_rel [s] (FREE)'); axg.grid(alpha=0.3)
    if j == 0:
        axh.legend(fontsize=8, loc='best')
        axg.legend(fontsize=8, loc='best')
fig.suptitle('SITL on v6.7 E1b + OpenFOAM laterals (Cn_b +0.104, Cl_b −0.097, CY_b −0.737)\nDyad headless vs it7 baseline vs Julia-tuned gains', fontsize=11)
fig.tight_layout()
fig.savefig(os.path.join(ROOT, 'sitl_dyad_vs_it7_vs_julia.png'), dpi=130)
# zoomed pop-up re-entry
fig2, ax = plt.subplots(1, 2, figsize=(10.5, 4.2))
for tag, lab in SETS:
    if 'tsc5_pop45' not in data[tag]:
        continue
    d = data[tag]['tsc5_pop45']['d']; m = data[tag]['tsc5_pop45']['m']
    ax[0].plot(d['t'], d['h_w']*1e3, color=colors[tag], lw=1.5, label=f"{lab.replace(chr(10),' ')}  peak {m['peak_h_mm']:.0f} mm")
    ax[1].plot(d['t'], d['gap']*1e3, color=colors[tag], lw=1.5, label=f"min re-entry gap {m['reentry_min_float_gap_mm']:.1f} mm" + (' TOUCH' if m['reentry_touch'] else ''))
ax[0].axhspan((HC-0.010)*1e3, (HC+0.010)*1e3, color='#2ecc71', alpha=0.18)
ax[0].axhline(HC*1e3, color='#2ecc71', lw=0.8, ls='--')
ax[0].set_xlabel('t_rel [s]'); ax[0].set_ylabel('h_w [mm]'); ax[0].set_title('Pop-up height'); ax[0].grid(alpha=0.3); ax[0].legend(fontsize=7)
ax[1].axhline(0, color='k', lw=0.8); ax[1].axhline(25, color='#888', lw=0.6, ls=':')
ax[1].set_xlabel('t_rel [s]'); ax[1].set_ylabel('float gap [mm]'); ax[1].set_title('Pop-up re-entry clearance'); ax[1].grid(alpha=0.3); ax[1].legend(fontsize=7)
fig2.suptitle('Pop-up re-entry: which gain set to carry (E1b, CFD laterals)')
fig2.tight_layout()
fig2.savefig(os.path.join(ROOT, 'sitl_popup_reentry.png'), dpi=130)
# metrics json
metrics = {tag: {run: data[tag][run]['m'] for run in data[tag]} for tag, _ in SETS}
json.dump(metrics, open(os.path.join(ROOT, 'metrics.json'), 'w'), indent=1)
print(json.dumps(metrics, indent=2))
print('wrote', ROOT)
