#!/usr/bin/env python3
"""Iteration comparison + EDF figures. Usage: plot_compare.py OUTDIR"""
import sys, os, csv, json
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = sys.argv[1]
plt.style.use('dark_background'); BG = '#0d1117'; C = ['#8b949e', '#f85149', '#d2a8ff', '#58a6ff', '#3fb950', '#f0883e', '#e3b341', '#ff7b72', '#79c0ff', '#56d364', '#ffa657']
plt.rcParams.update({'figure.facecolor': BG, 'axes.facecolor': BG, 'savefig.facecolor': BG, 'font.size': 11, 'axes.grid': True, 'grid.alpha': 0.25})
def load(run):
    R = [r for r in csv.DictReader(open(f'{ROOT}/logs/{run}/physics.csv')) if r['phase'] == 'FREE']
    d = {k: np.array([float(r[k]) if r[k] not in ('',) else np.nan for r in R]) for k in R[0] if k not in ('phase', 'contact')}
    d['contact'] = np.array([r['contact'] for r in R]); return d
def trig(d, k=0):
    ch = d['ch7']; i = np.where((ch[1:] == 2000) & (ch[:-1] != 2000))[0] + 1; return d['t_rel'][i[k]]
# ---- iteration comparison (first 45 deg pop-up of each iteration) ----
ITS = [('it1_b45', 'it1 baseline: gamma->q loop'), ('it2_b45', 'it2 + bank FF, speed-loop accel (crashed)'),
       ('it3a_b45', 'it3 + GE gain schedule, V 12.5'), ('it4_b45', 'it4 + target slew, height integrator'),
       ('it5_b45', 'it5 + softer height I, +20 mm in ACCEL'), ('it7_b45', 'it7 + GE cruise height 85 mm (final)'),
       ('it7_edf', 'it7 + EDF burst 100%'), ('it4_zoom', 'it4 + bird zoom climb (V_entry 15)')]
ITS = [x for x in ITS if os.path.exists(f'{ROOT}/logs/{x[0]}/physics.csv')]
fig, ax = plt.subplots(4, 1, figsize=(15, 13), sharex=True)
for i, (run, lab) in enumerate(ITS):
    d = load(run); t0 = trig(d); m = (d['t_rel'] >= t0 - 1) & (d['t_rel'] <= t0 + 22); t = d['t_rel'][m] - t0
    ax[0].plot(t, d['h_w'][m], color=C[i], lw=2, label=lab); ax[1].plot(t, d['clr_min'][m] * 1000, color=C[i], lw=1.8)
    ax[2].plot(t, d['roll'][m], color=C[i], lw=1.8); ax[3].plot(t, d['V'][m], color=C[i], lw=1.8)
ax[0].set_ylabel('wing height (m)'); ax[0].set_ylim(-0.05, 1.6); ax[0].legend(fontsize=9, ncol=2)
ax[1].axhline(30, color=C[6], ls='--'); ax[1].set_ylabel('lowest float gap (mm)'); ax[1].set_ylim(-40, 250)
ax[2].set_ylabel('bank (deg)'); ax[2].set_ylim(-10, 60); ax[3].set_ylabel('airspeed (m/s)'); ax[3].set_ylim(5, 17); ax[3].set_xlabel('time since pop-up trigger (s)')
fig.suptitle('Snoopy pop-up 180 deg turn, ArduPlane SITL: iteration comparison', fontsize=15, fontweight='bold'); fig.tight_layout()
fig.savefig(f'{OUT}/fig_iterations.png', dpi=100); plt.close(fig)
# ---- skid turns ----
SK = [('skid3_rud', 'rudder only'), ('skid3_rud_edf', 'rudder + differential EDF'), ('skid3_rudfail', 'rudder stuck, no EDF'), ('skid3_rudfail_edf', 'rudder stuck, EDF only')]
SK_OLD = [('skid_rud', 'rudder only'), ('skid_rud_edf', 'rudder + differential EDF'), ('skid_rudfail', 'rudder stuck, no EDF'), ('skid_rudfail_edf', 'rudder stuck, EDF only')]
SK = [x for x in SK if os.path.exists(f'{ROOT}/logs/{x[0]}/physics.csv')]
res = {}
if SK:
    fig, ax = plt.subplots(1, 2, figsize=(16, 7))
    for i, (run, lab) in enumerate(SK):
        d = load(run); t0 = trig(d); m = (d['t_rel'] >= t0) & (d['t_rel'] <= t0 + 12)
        n, e = d['N'][m] - d['N'][m][0], d['E'][m] - d['E'][m][0]
        yaw = np.degrees(np.unwrap(np.radians(d['yaw'][m]))); tt = d['t_rel'][m] - t0
        # track angle from velocity (the skid turns the nose more than the path)
        trk = np.degrees(np.unwrap(np.arctan2(np.gradient(e), np.gradient(n)))); dtrk = trk - trk[0]
        k = np.where(np.abs(dtrk) >= 45)[0]
        V = np.nanmean(d['V'][m]); w = np.radians(np.abs(dtrk[k[0]])) / tt[k[0]] if len(k) else np.radians(abs(dtrk[-1])) / tt[-1]
        R = V / w
        res[run] = dict(label=lab, track_change_12s_deg=round(float(dtrk[-1]), 1), heading_change_12s_deg=round(float(yaw[-1] - yaw[0]), 1),
                        t_to_45deg_track_s=round(float(tt[k[0]]), 2) if len(k) else None, mean_radius_m=round(float(R), 0),
                        max_beta_deg=round(float(np.nanmax(np.abs(d['beta'][m]))), 1), max_bank_deg=round(float(np.nanmax(np.abs(d['roll'][m]))), 1),
                        min_clr_mm=round(float(np.nanmin(d['clr_min'][m])) * 1000, 1))
        ax[0].plot(e, n, color=C[i + 3], lw=2, label=f"{lab}: R ~ {R:.0f} m"); ax[1].plot(tt, dtrk, color=C[i + 3], lw=2, label=lab)
        ax[1].plot(tt, yaw - yaw[0], color=C[i + 3], lw=1, ls=':')
    ax[0].set_aspect('equal'); ax[0].set_xlabel('east (m)'); ax[0].set_ylabel('north (m)'); ax[0].legend(fontsize=9); ax[0].set_title('Flat skid turns in GE (12 s), wings level')
    ax[1].set_xlabel('time (s)'); ax[1].set_ylabel('track change (solid) / heading change (dotted), deg'); ax[1].legend(fontsize=9)
    fig.suptitle('Bow EDFs as a yaw aid: differential thrust, 19 mm lateral arm (v6.4 CAD)', fontsize=14, fontweight='bold'); fig.tight_layout()
    fig.savefig(f'{OUT}/fig_edf_skid.png', dpi=100); plt.close(fig)
# ---- burst ----
BU = [('it4_b45', 'it4 props only'), ('it4_edf', 'it4 props + EDF burst'), ('it7_b45', 'it7 props only'), ('it7_edf', 'it7 props + EDF burst'),
      ('it4_zoom', 'zoom climb (bird-style)')]
BU = [x for x in BU if os.path.exists(f'{ROOT}/logs/{x[0]}/physics.csv')]
if BU:
    fig, ax = plt.subplots(2, 1, figsize=(13, 8), sharex=True)
    for i, (run, lab) in enumerate(BU):
        d = load(run); t0 = trig(d); m = (d['t_rel'] >= t0 - 0.5) & (d['t_rel'] <= t0 + 8); tt = d['t_rel'][m] - t0
        hb = np.where(d['h_w'][m] >= 0.41)[0]; tb = tt[hb[0]] if len(hb) else np.nan
        mm = (tt >= 0) & (tt <= (tb if np.isfinite(tb) else 4))
        res[run] = dict(label=lab, t_to_045m_s=round(float(tb), 2), V_at_045m=round(float(d['V'][m][hb[0]]), 2) if len(hb) else None,
                        Vmax_before=round(float(np.max(d['V'][m][mm])), 2), V_min_after_045m=round(float(np.min(d['V'][m][tt >= tb])), 2) if np.isfinite(tb) else None,
                        speed_loss_ms=round(float(np.max(d['V'][m][mm]) - np.min(d['V'][m][tt >= tb])), 2) if np.isfinite(tb) else None)
        ax[0].plot(tt, d['h_w'][m], color=C[i + 3], lw=2, label=f'{lab}: 0.41 m (45 deg bank height) at {tb:.2f} s')
        ax[1].plot(tt, d['V'][m], color=C[i + 3], lw=2)
    ax[0].axhline(0.41, color=C[6], ls='--'); ax[0].set_ylabel('wing height (m)'); ax[0].legend(fontsize=9)
    ax[1].set_ylabel('airspeed (m/s)'); ax[1].set_xlabel('time since trigger (s)')
    fig.suptitle('Pop-up pull-up: EDF burst vs props only vs zoom climb', fontsize=14, fontweight='bold'); fig.tight_layout()
    fig.savefig(f'{OUT}/fig_edf_burst.png', dpi=100); plt.close(fig)
json.dump(res, open(f'{OUT}/edf_metrics.json', 'w'), indent=1); print(json.dumps(res, indent=1))
