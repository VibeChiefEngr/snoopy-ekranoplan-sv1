#!/usr/bin/env python3
"""Plot one or more SITL runs from logs/<run>/physics.csv (+ telem.csv). Usage: plot_run.py OUTPREFIX RUN [RUN ...]"""
import sys, os, csv, json
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
plt.style.use('dark_background'); BG = '#0d1117'; C = ['#58a6ff', '#f0883e', '#3fb950', '#f778ba', '#d2a8ff', '#e3b341']
plt.rcParams.update({'figure.facecolor': BG, 'axes.facecolor': BG, 'savefig.facecolor': BG, 'font.size': 11, 'axes.grid': True, 'grid.alpha': 0.25})
STN = {0: 'OFF', 1: 'HOLD', 2: 'ACCEL', 3: 'CLIMB', 4: 'TURN', 5: 'ROLLOUT', 6: 'DESCEND', 7: 'ABORT'}
def load(run):
    d = {}
    rows = list(csv.DictReader(open(f'{ROOT}/logs/{run}/physics.csv')))
    rows = [r for r in rows if r['phase'] == 'FREE']
    for k in rows[0]:
        try: d[k] = np.array([float(r[k]) for r in rows])
        except ValueError: d[k] = np.array([r[k] for r in rows])
    tel = {}
    tp = f'{ROOT}/logs/{run}/telem.csv'
    if os.path.exists(tp):
        for r in csv.DictReader(open(tp)):
            if r['name'] and r['name'] not in ('TEXT', 'PARAM'): tel.setdefault(r['name'], []).append((float(r['time_boot_s']), float(r['value'])))
    d['tel'] = {k: np.array(v) for k, v in tel.items()}
    return d
def segments(d):
    """pop-up turn windows from ch7 edges (2000) -> next 30 s"""
    t = d['t_rel']; ch = d['ch7']; idx = np.where((ch[1:] == 2000) & (ch[:-1] != 2000))[0] + 1
    return [(t[i], min(t[i] + 24, t[-1])) for i in idx]
def metrics(d):
    out = []
    for a, b in segments(d):
        m = (d['t_rel'] >= a) & (d['t_rel'] <= b); x = d['N'][m]; y = d['E'][m]; yaw = np.unwrap(np.radians(d['yaw'][m]))
        dpsi = np.degrees(yaw - yaw[0])
        # width = max lateral excursion perpendicular to the entry heading
        h0 = yaw[0]; lat = -(x - x[0]) * np.sin(h0) + (y - y[0]) * np.cos(h0)
        i180 = np.argmax(np.abs(dpsi) >= 175) if (np.abs(dpsi) >= 175).any() else None
        back = np.where((d['t_rel'][m] > a + 3) & (np.abs(d['h_w'][m] - 0.073) < 0.02) & (np.abs(d['roll'][m]) < 3))[0]
        out.append(dict(t_trigger=round(float(a), 1), heading_change=round(float(dpsi[-1]), 1), width_m=round(float(np.max(np.abs(lat[:(i180 + 100) if i180 else None]))), 1),
                        peak_h=round(float(d['h_w'][m].max()), 3), peak_bank=round(float(np.max(np.abs(d['roll'][m]))), 1),
                        min_float_clr_mm=round(float(d['clr_min'][m].min()) * 1000, 1), min_clr_banked_mm=round(float(d['clr_min'][m][np.abs(d['roll'][m]) > 5].min()) * 1000, 1) if (np.abs(d['roll'][m]) > 5).any() else None, max_CLf_CLmax=round(float(d['CLf_over_CLmax'][m].max()), 3),
                        min_V=round(float(d['V'][m].min()), 2), V_max=round(float(d['V'][m].max()), 2), max_n=round(float(d['n'][m].max()), 2),
                        t_back_GE_s=round(float(d['t_rel'][m][back[0]] - a), 1) if len(back) else None,
                        strikes=int(np.sum(d['contact'][m] != '')) if d['contact'].dtype.kind == 'U' else 0))
    ge = d['t_rel'] > d['t_rel'][-1] - 15          # final 15 s straight in GE hold
    hold = dict(h_mean=round(float(d['h_w'][ge].mean()), 4), h_std_mm=round(float(d['h_w'][ge].std()) * 1000, 1), min_clr_mm=round(float(d['clr_min'][ge].min()) * 1000, 1), V_mean=round(float(d['V'][ge].mean()), 2)) if ge.any() else {}
    return dict(turns=out, ge_hold=hold, strikes_total=int(np.sum(d['contact'] != '')))
def plot_run(prefix, run, d):
    fig = plt.figure(figsize=(17, 9.5)); gs = fig.add_gridspec(4, 2, width_ratios=[1.1, 1])
    a = fig.add_subplot(gs[:, 0]); sc = a.scatter(d['E'], d['N'], c=d['h_w'], s=4, cmap='plasma', vmin=0, vmax=max(0.9, d['h_w'].max()))
    a.set_aspect('equal'); a.set_xlabel('east (m)'); a.set_ylabel('north (m)'); a.set_title('Top view (colour = wing height, m)'); plt.colorbar(sc, ax=a, shrink=0.7)
    for a0, b0 in segments(d):
        i = np.argmin(np.abs(d['t_rel'] - a0)); a.plot(d['E'][i], d['N'][i], 'w^', ms=10); a.annotate('pop-up', (d['E'][i], d['N'][i]), xytext=(8, 0), textcoords='offset points')
    t = d['t_rel']
    ax = fig.add_subplot(gs[0, 1]); ax.plot(t, d['h_w'], color=C[0], lw=2, label='wing height'); ax.plot(t, d['clr_min'], color=C[3], lw=1.5, label='lowest float/hull point')
    ax.axhline(0.030, color=C[5], ls='--', lw=1); ax.axhline(0, color='#1f6feb', lw=3); ax.set_ylabel('m'); ax.legend(fontsize=9, loc='upper right')
    ax = fig.add_subplot(gs[1, 1]); ax.plot(t, d['roll'], color=C[1], lw=2); ax.set_ylabel('bank (deg)')
    if 'SGT_PHIM' in d['tel'] and len(d['tel']['SGT_PHIM']):
        tt = d['tel']['SGT_PHIM']; off = t0_offset(d); ax.plot(tt[:, 0] - off, tt[:, 1], color=C[4], lw=1, ls=':', label='script bank limit'); ax.plot(tt[:, 0] - off, -tt[:, 1], color=C[4], lw=1, ls=':'); ax.legend(fontsize=9)
    ax.set_xlim(t[0], t[-1])
    ax = fig.add_subplot(gs[2, 1]); ax.plot(t, d['V'], color=C[2], lw=2); ax.axhline(9.76 * 1.15, color=C[5], ls='--', lw=1); ax.set_ylabel('airspeed (m/s)')
    ax = fig.add_subplot(gs[3, 1]); ax.plot(t, d['CLf_over_CLmax'], color=C[4], lw=1.5, label='CL/CLmax (α-based)'); ax.plot(t, d['n'], color=C[0], lw=1.5, label='load factor n')
    ax.axhline(0.75, color=C[5], ls='--', lw=1); ax.set_xlabel('time since release (s)'); ax.legend(fontsize=9, loc='upper right')
    fig.suptitle(f'Snoopy SITL closed loop (ArduPlane + snoopy_popup.lua): {run}', fontsize=15, fontweight='bold'); fig.tight_layout()
    fig.savefig(f'{prefix}_{run}.png', dpi=100); plt.close(fig)
def t0_offset(d):
    return float(d['t'][0] - d['t_rel'][0])
if __name__ == '__main__':
    prefix = sys.argv[1]; runs = sys.argv[2:]; allm = {}
    for r in runs:
        d = load(r); allm[r] = metrics(d); plot_run(prefix, r, d)
    json.dump(allm, open(f'{prefix}_metrics.json', 'w'), indent=1); print(json.dumps(allm, indent=1))
