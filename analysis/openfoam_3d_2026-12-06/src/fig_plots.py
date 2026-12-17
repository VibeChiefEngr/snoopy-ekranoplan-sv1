"""Comparison + convergence figures (dark theme)."""
import os, sys, json, csv, math, glob
import numpy as np
sys.path.insert(0, os.path.dirname(__file__)); from figstyle import plt, tag, FG, ACC
from analyse import coeffs, residuals, Kge, Kal
B = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); OLD = '<repo>/analysis/overnight_fea_cfd_2026-12-05/data'
S = json.load(open(f'{B}/data/of_cases.json')); M = list(csv.DictReader(open(f'{B}/data/of_vs_models.csv')))
V = list(csv.DictReader(open(f'{OLD}/vlm_derivs.csv'))); SU = list(csv.DictReader(open(f'{OLD}/cfd_summary.csv')))
f = lambda r, k: float(r[k]) if r.get(k) not in (None, '') else np.nan
Vh = [r for r in V if r['h_c'] != 'free']; Vf = next(r for r in V if r['h_c'] == 'free')
SUh = [r for r in SU if r['hc'] != 'free']
Mh = [r for r in M if r['h_c'] != 'free']; Mf = next((r for r in M if r['h_c'] == 'free'), {})
hx = np.linspace(0.15, 1.05, 100)
# ---------------- 03 comparison ----------------
fig, ax = plt.subplots(1, 3, figsize=(20, 6.8)); fig.subplots_adjust(top=0.80, left=0.05, right=0.985, wspace=0.24, bottom=0.12)
a = ax[0]
a.plot(hx, [Kge(h) for h in hx], '--', color=FG, lw=2.5, label='Dyad model K_ge (prompt A v4)')
a.plot([float(r['h_c']) for r in Vh], [f(r, 'CL_wing') / f(Vf, 'CL_wing') for r in Vh], 's-', color=ACC[2], lw=2, ms=8, label='3D VLM, wing (inviscid)')
a.plot([float(r['hc']) for r in SUh], [f(r, 'lift_ratio_2D_a1.5') for r in SUh], 'v-', color=ACC[3], lw=2, ms=8, label='2D SU2, section')
h = [float(r['h_c']) for r in Mh if r.get('lift_ratio_wb_a15')]
a.plot(h, [f(r, 'lift_ratio_wb_a15') for r in Mh if r.get('lift_ratio_wb_a15')], 'o-', color=ACC[1], lw=3, ms=11, label='3D RANS (OpenFOAM), wing + hull + floats')
a.plot(h, [f(r, 'lift_ratio_all_a15') for r in Mh if r.get('lift_ratio_all_a15')], 'o:', color=ACC[4], lw=2, ms=8, label='3D RANS, whole craft incl. tail')
a.set_xlabel('height h/c (flat bottom at the MAC ¼-chord)'); a.set_ylabel('lift / free-air lift at α 1.5°'); a.set_title('Ground-effect lift ratio'); a.grid(alpha=.4); a.legend(fontsize=10)
a = ax[1]
a.plot(hx, [Kge(h) for h in hx], '--', color=FG, lw=2.5, label='Dyad v4: slope × K_ge')
a.plot(hx, [Kal(h) for h in hx], '-.', color=ACC[2], lw=2, label='VLM fit K_α (proposed)')
a.plot([float(r['h_c']) for r in Vh], [f(r, 'CLa_wing_alone') / f(Vf, 'CLa_wing_alone') for r in Vh], 's', color=ACC[2], ms=9, label='3D VLM, wing')
a.plot([float(r['hc']) for r in SUh], [f(r, 'slope_ratio_2D') for r in SUh], 'v-', color=ACC[3], lw=2, ms=8, label='2D SU2, section')
hh = [(float(r['h_c']), f(r, 'slope_ratio_wb'), f(r, 'slope_ratio_all')) for r in Mh if r.get('slope_ratio_wb')]
if hh:
    a.plot([x[0] for x in hh], [x[1] for x in hh], 'o-', color=ACC[1], lw=3, ms=11, label='3D RANS, wing + hull + floats')
    a.plot([x[0] for x in hh], [x[2] for x in hh], 'o:', color=ACC[4], lw=2, ms=8, label='3D RANS, whole craft')
a.axhline(1, color='#8b949e', lw=1); a.set_xlabel('height h/c'); a.set_ylabel('CLα / free-air CLα (α 1.5–4°)'); a.set_title('Lift-curve slope ratio — the height-mode stiffness'); a.grid(alpha=.4); a.legend(fontsize=10)
a = ax[2]
a.plot([float(r['h_c']) for r in Vh] + [1.25], [f(r, 'x_np_pctMAC') for r in Vh] + [f(Vf, 'x_np_pctMAC')], 's-', color=ACC[2], lw=2, ms=8, label='3D VLM neutral point')
hn = [(float(r['h_c']), f(r, 'x_np_pctMAC'), f(r, 'x_ac_wb_pctMAC')) for r in Mh if r.get('x_np_pctMAC')]
if Mf.get('x_np_pctMAC'): hn.append((1.25, f(Mf, 'x_np_pctMAC'), f(Mf, 'x_ac_wb_pctMAC')))
if hn:
    a.plot([x[0] for x in hn], [x[1] for x in hn], 'o-', color=ACC[1], lw=3, ms=11, label='3D RANS neutral point (whole craft)')
    a.plot([x[0] for x in hn], [x[2] for x in hn], 'o:', color=ACC[4], lw=2, ms=8, label='3D RANS wing + hull + floats a.c.')
a.axhline(45, color=ACC[0], lw=2, ls='--'); a.text(0.17, 46.5, 'CG 45% MAC', color=ACC[0], fontsize=10)
a.set_xticks([0.2, 0.3, 0.5, 1.0, 1.25]); a.set_xticklabels(['0.2', '0.3', '0.5', '1.0', 'free'])
a.set_xlabel('height h/c'); a.set_ylabel('% MAC from the MAC leading edge'); a.set_title('Neutral point / aerodynamic centre'); a.grid(alpha=.4); a.legend(fontsize=10, loc='lower right')
fig.text(0.02, 0.95, 'Snoopy 3D CFD vs our models: how much does the water really help?', fontsize=19, fontweight='bold')
fig.text(0.02, 0.905, 'OpenFOAM simpleFoam, k-ω SST, half model with a moving ground at 10 m/s, compared with the 3D vortex-lattice, 2D SU2 section RANS and the Dyad K_ge fit.', fontsize=11, color='#8b949e')
tag(fig); fig.savefig(f'{B}/figures/03_of_vs_models.png', dpi=115); plt.close(fig)
# ---------------- 05 convergence ----------------
cases = [s['case'] for s in S]
fig, ax = plt.subplots(1, 3, figsize=(20, 6.4)); fig.subplots_adjust(top=0.80, left=0.05, right=0.985, wspace=0.25, bottom=0.12)
cm = plt.get_cmap('turbo')
for i, c in enumerate(cases):
    r = coeffs(c, 'fc_all')
    if r is None: continue
    it, d = r; col = cm(0.1 + 0.8 * i / max(1, len(cases) - 1))
    lab = c.replace('_', ' ').replace('h0', 'h/c 0.').replace('a15', 'α1.5').replace('a40', 'α4')
    ax[0].plot(it, d['Cl'], color=col, lw=1.6, label=lab); ax[1].plot(it, d['Cm'], color=col, lw=1.6)
    rs = residuals(c)
    if rs:
        t = sorted(rs); ax[2].semilogy(t, [float(rs[k].get('p_initial', 'nan')) for k in t], color=col, lw=1.2)
for a_ in ax[:2]: a_.axvspan(max(1200, 0), 1500, color='#3fb950', alpha=0.10)
ax[0].set_ylim(0.4, 1.3); ax[0].set_title('Lift coefficient CL (whole craft)'); ax[0].legend(fontsize=8.5, ncol=2)
ax[1].set_ylim(-0.3, 0.4); ax[1].set_title('Pitching moment Cm about 45% MAC'); ax[2].set_title('Pressure residual (initial)')
for a_ in ax: a_.set_xlabel('iteration'); a_.grid(alpha=.4)
fig.text(0.02, 0.95, 'Convergence: forces averaged over the last 300 iterations (green band)', fontsize=19, fontweight='bold')
tag(fig); fig.savefig(f'{B}/figures/05_of_convergence.png', dpi=110); plt.close(fig); print('plots ok')
