import json, csv, math, numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from wing import *
from requirements import *
from sens import NOM, need, FLIPS
OUT = '../figures/flap_aileron_split_study.png'
M = pd.read_csv('../outputs/split_metrics.csv'); T = pd.read_csv('../outputs/takeoff_flap_cases.csv'); SEN = pd.read_csv('../outputs/sensitivity_aileron.csv')
names = ['S274\n(current)', 'S310', 'S337\n(wood CAD)', 'S370', 'S400', 'Flaperon\n(full span)']
keys = ['S274 (current)', 'S310', 'S337 (wood CAD)', 'S370', 'S400', 'FLAPERON (full span)']
GREEN, AMB, RED, BLUE, GREY, NAVY = '#2e9e5b', '#e0a030', '#c8443c', '#3b78b8', '#8a8f98', '#16324f'
plt.rcParams.update({'font.size': 9, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.titleweight': 'bold', 'axes.titlesize': 10.5})
import textwrap
fig = plt.figure(figsize=(22, 17), dpi=150); fig.patch.set_facecolor('white')
gs = fig.add_gridspec(4, 3, height_ratios=[0.62, 1, 1, 0.62], hspace=0.42, wspace=0.55, left=0.055, right=0.985, top=0.955, bottom=0.02)
fig.suptitle('Project Snoopy v6.6: flap / aileron span split - first-principles trade study (study only, no CAD changed)', fontsize=15, fontweight='bold', x=0.05, ha='left', y=0.985)
# ---- banner: requirement -> derivation -> decision ----
ax = fig.add_subplot(gs[0, :]); ax.axis('off')
boxes = [
 ('1  REQUIREMENTS (from physics + SITL data)',
  'R1 pop-up: fly the MEASURED SITL 0->46 deg roll-in (0.98 s, 57 deg/s peak) at 13 m/s with <= 50 % of +-25 deg travel. R2 gust: hold |bank| <= 3 deg (float gap) in a sustained 1 m/s one-wing gust at 10 m/s, h = 85 mm, <= 50 % travel. R-F flap: cut liftoff speed >= 5 % (V_LO <= 9.28 m/s) with flap <= 30 deg; nose-down trim must fit the elevator.'),
 ('2  DERIVATION',
  'Aileron: delta_req = Cl_needed / Cl_da,  Cl_da = 2 a tau eta I_ail /(S b)  (strip theory; eta 0.8 reproduces the SITL 0.20/rad). R2 binds: min Cl_da 0.134/rad -> break station y_b <= 378 mm -> MIN AILERON 141 mm/side (today 246). Flap: V_LO = sqrt(2W/(rho S (CLmax + psi dCL))) (Julia takeoff model agrees to 0.1 m/s) -> needs dCL(30 deg, free) >= 0.16 -> y_b >= ~337 mm.'),
 ('3  DECISION',
  'Window y_b = 337-378 mm. Pick S337 (flap 188 / aileron 183 mm): 40 % travel at R2, survives a 2 m/s gust (91 %), -5.4 % liftoff speed, and it is the value the wood/foam CAD already uses. S370 gives the most flap but uses 48 % travel (107 % at a 2 m/s gust). S400 fails R2. Takeoff RUN barely moves with any split (14.7 m +-0.1); the unknown EDF-assist jet trapping is the real takeoff lever, so test it on a scale before touching CAD.')]
for i, (h, b) in enumerate(boxes):
    x0 = i / 3 + 0.003
    ax.add_patch(FancyBboxPatch((x0, 0.02), 0.325, 0.93, boxstyle='round,pad=0.005,rounding_size=0.015', transform=ax.transAxes, fc=['#eef4fb', '#f4f1ea', '#e9f6ee'][i], ec=NAVY, lw=1.2))
    ax.text(x0 + 0.01, 0.95, h, transform=ax.transAxes, fontsize=11.5, fontweight='bold', color=NAVY, va='top')
    bb = '\n'.join('\n'.join(textwrap.wrap(p, 66)) for p in b.split('\n'))
    ax.text(x0 + 0.01, 0.80, bb, transform=ax.transAxes, fontsize=10.2, va='top', linespacing=1.38)
# ---- panel 1: continuous window ----
ax = fig.add_subplot(gs[1, 0])
ys = np.linspace(0.20, 0.50, 61)
def travel_pct(y, eta0=0.8, w=1.0, Vg=10.0):
    cl = cl_da_fast(y, SEMI, eta0=eta0); d2, _, _ = gust_hold(1.0, Vg, w); pk, = [peak_demand(1.0, 13)]
    return 100 * d2 / cl / DL_FULL, 100 * pk / cl / DL_FULL
R2n = np.array([travel_pct(y)[0] for y in ys]); R1n = np.array([travel_pct(y)[1] for y in ys])
R2p = np.array([travel_pct(y, eta0=0.6)[0] for y in ys]); R2w2 = np.array([travel_pct(y, w=2.0)[0] for y in ys])
ax.plot(ys * 1e3, R2n, color=RED, lw=2.2, label='R2 gust 1 m/s @10 m/s (nominal)')
ax.plot(ys * 1e3, R2p, color=RED, lw=1.3, ls='--', label='R2 with eta 0.6 (weaker aileron)')
ax.plot(ys * 1e3, R2w2, color=RED, lw=1.3, ls=':', label='R2 with 2 m/s gust')
ax.plot(ys * 1e3, R1n, color=BLUE, lw=2.0, label='R1 pop-up roll-in @13 m/s')
ax.axhline(50, color='k', lw=0.8); ax.text(201, 51.5, '50 % travel (margin x2)', fontsize=8)
ax.axhline(100, color='k', lw=0.8, ls='--'); ax.text(201, 101.5, '100 % = surface at stop', fontsize=8)
ax.set_ylim(0, 210); ax.set_xlim(200, 500); ax.set_xlabel('flap/aileron break station y_b [mm]'); ax.set_ylabel('aileron travel needed [% of +-25 deg]')
ax2 = ax.twinx(); ax2.spines['right'].set_visible(True)
VLO = [math.sqrt(2 * 1.7758 * 9.81 / (RHO * S * (1.2 + 0.8 * surface(Y_ROOT, y)['dCL_drad'] / 0.8 * 0.8 * 0 + 0.8 * (surface(Y_ROOT, y)['dCL_drad'] * (eta_delta(30) / ETA0) * math.radians(30))))) for y in ys]
red = [100 * (1 - v / 9.7507) for v in VLO]
ax2.plot(ys * 1e3, red, color=GREEN, lw=2.2, label='V_LO reduction, flap 30 deg (analytic)')
ax2.axhline(5, color=GREEN, lw=0.9, ls='-.'); ax2.text(498, 5.2, 'R-F: 5 %', color=GREEN, fontsize=8, ha='right')
ax2.set_ylim(0, 12.6); ax2.set_ylabel('liftoff-speed reduction [%]', color=GREEN)
ax.axvspan(337, 378, color=GREEN, alpha=0.13); ax.text(357, 135, 'feasible\nwindow', ha='center', va='top', fontsize=9, color=GREEN, fontweight='bold')
for v, nm in zip([273.75, 310, 337, 370, 400], ['274', '310', '337', '370', '400']):
    ax.plot([v], [0], 'v', color=NAVY, ms=7, clip_on=False); ax.text(v, -9, nm, ha='center', fontsize=7.5, color=NAVY)
h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels(); ax.legend(h1 + h2, l1 + l2, loc='upper left', fontsize=7.5, frameon=False, ncol=1)
ax.set_title('A  Requirements pincer: minimum aileron vs. needed flap')
# ---- panel 2: aileron margin per split ----
ax = fig.add_subplot(gs[1, 1]); x = np.arange(6); wd = 0.26
W = pd.read_csv('../outputs/split_worstcase_travel_pct.csv')
nom = [100 * 0 for _ in range(6)]
r1 = M['R1_popup_peak_deg_V13'].values / 25 * 100; r2 = M['R2_gust1.0_V10_deg'].values / 25 * 100
worst = W[[c for c in W.columns if c.endswith('_pct')]].max(axis=1).values
b1 = ax.bar(x - wd, r1, wd, color=BLUE, label='R1 pop-up roll-in @13 m/s'); b2 = ax.bar(x, r2, wd, color=RED, label='R2 gust 1 m/s @10 m/s')
b3 = ax.bar(x + wd, np.minimum(worst, 140), wd, color=GREY, label='worst single assumption flip (R1/R2)')
for i in range(6):
    ax.text(x[i] - wd, r1[i] + 1.5, f'{r1[i]:.0f}', ha='center', fontsize=7.5); ax.text(x[i], r2[i] + 1.5, f'{r2[i]:.0f}', ha='center', fontsize=7.5); ax.text(x[i] + wd, min(worst[i], 140) + 1.5, f'{worst[i]:.0f}', ha='center', fontsize=7.5)
ax.axhline(50, color='k', lw=0.8); ax.axhline(100, color='k', lw=0.8, ls='--'); ax.set_xticks(x); ax.set_xticklabels(names, fontsize=8)
ax.set_ylabel('% of +-25 deg aileron travel used'); ax.set_ylim(0, 150); ax.legend(fontsize=7.5, frameon=False, loc='upper left')
ax.text(0.99, 0.95, 'flaperon: full-span surface, differential only', transform=ax.transAxes, fontsize=7.5, ha='right', va='top', color=GREY)
ax.set_title('B  Aileron margin per split (lower = more margin)')
# ---- panel 3: flap dCL ----
ax = fig.add_subplot(gs[1, 2]); wd = 0.2
ax.bar(x - 1.5 * wd, M['dCL_free_d15'], wd, color='#9ec5e8', label='15 deg free air'); ax.bar(x - 0.5 * wd, M['dCL_free_d30'], wd, color=BLUE, label='30 deg free air')
ax.bar(x + 0.5 * wd, M['dCL_GE85_d15'], wd, color='#9bd3b0', label='15 deg in GE (85 mm)'); ax.bar(x + 1.5 * wd, M['dCL_GE85_d30'], wd, color=GREEN, label='30 deg in GE (85 mm)')
for i in range(6): ax.text(x[i] - 0.5 * wd, M['dCL_free_d30'][i] + 0.006, f"{M['dCL_free_d30'][i]:.2f}", ha='center', fontsize=7.5); ax.text(x[i] + 1.5 * wd, M['dCL_GE85_d30'][i] + 0.006, f"{M['dCL_GE85_d30'][i]:.2f}", ha='center', fontsize=7.5)
ax.axhline(0.16, color=BLUE, ls='-.', lw=1); ax.text(5.45, 0.165, 'R-F needs 0.16 (30 deg, free)', ha='right', fontsize=8, color=BLUE)
ax.set_xticks(x); ax.set_xticklabels(names, fontsize=8); ax.set_ylabel('flap lift increment dCL [-]'); ax.legend(fontsize=7.5, frameon=False, loc='upper left')
ax.set_title('C  Flap lift increment (strip theory, eta 0.8, psi/GE assumed)')
# ---- panel 4: takeoff ----
ax = fig.add_subplot(gs[2, 0]); m = T[(T.group == 'main') & (T.soc == 's30')]
def val(de, dl, col): return [float(m[(m.de_deg == de) & (m.delta_deg == dl) & (m.split == k)][col].iloc[0]) for k in keys]
v15 = val(-25, 15.0, 'V_lift_mps'); v30 = val(-25, 30.0, 'V_lift_mps'); wd = 0.3
ax.bar(x - wd / 2, v15, wd, color='#9ec5e8', label='flap 15 deg'); ax.bar(x + wd / 2, v30, wd, color=BLUE, label='flap 30 deg')
for i in range(6): ax.text(x[i] + wd / 2, v30[i] + 0.03, f'{v30[i]:.2f}', ha='center', fontsize=7.5); ax.text(x[i] - wd / 2, v15[i] + 0.03, f'{v15[i]:.2f}', ha='center', fontsize=7.5)
ax.axhline(9.77, color='k', lw=0.9); ax.text(-0.45, 9.8, 'flaps up 9.77 m/s', fontsize=8); ax.axhline(9.28, color=GREEN, lw=1, ls='-.'); ax.text(-0.45, 9.2, 'R-F target 9.28', fontsize=8, color=GREEN)
ax.set_ylim(8.6, 10.3); ax.set_ylabel('liftoff speed [m/s]'); ax.set_xticks(x); ax.set_xticklabels(names, fontsize=8)
axr = ax.twinx(); axr.spines['right'].set_visible(True); rn30 = val(-25, 30.0, 'dist_m'); rn15 = val(-25, 15.0, 'dist_m')
axr.plot(x, rn15, 'o-', color=AMB, label='run, flap 15 deg'); axr.plot(x, rn30, 's--', color=RED, label='run, flap 30 deg'); axr.axhline(15.38, color=AMB, lw=0.8, ls=':'); axr.set_ylim(10, 17); axr.set_ylabel('takeoff run [m]  (flaps up 15.4 m)')
h1, l1 = ax.get_legend_handles_labels(); h2, l2 = axr.get_legend_handles_labels(); ax.legend(h1 + h2, l1 + l2, fontsize=7.5, frameon=False, loc='upper right', ncol=2, bbox_to_anchor=(1.0, 0.93))
ax.set_title('D  Julia EDF-assist takeoff, v6.6 7x5, 30 % pack, elevator -25 deg')
# ---- panel 5: tornado ----
ax = fig.add_subplot(gs[2, 1]); S = SEN.iloc[1:-1].copy(); S['rng'] = (S.span_lo - S.span_hi).abs(); S = S.sort_values('rng')
nomspan = float(SEN.span_lo.iloc[0]) * 1e3
for i, (_, r) in enumerate(S.iterrows()):
    lo, hi = r.span_lo * 1e3, r.span_hi * 1e3
    ax.barh(i, hi - nomspan, left=nomspan, color=GREEN, height=0.6); ax.barh(i, lo - nomspan, left=nomspan, color=RED, height=0.6)
    ax.text(max(lo, hi) + 6, i, f'{min(lo,hi):.0f}-{max(lo,hi):.0f}', va='center', fontsize=7.5)
ax.axvline(nomspan, color='k', lw=1); ax.axvline(246, color=GREY, ls='--'); ax.text(250, -0.75, 'today 246', fontsize=8, color=GREY); ax.axvline(183, color=NAVY, ls=':'); ax.text(185, -0.75, 'S337 = 183', fontsize=8, color=NAVY)
ax.set_yticks(range(len(S))); ax.set_yticklabels(['\n'.join(textwrap.wrap(l.split(' [')[0], 30)) for l in S.label], fontsize=7)
ax.set_xlabel('minimum aileron span per side [mm]  (nominal %.0f mm)' % nomspan); ax.set_xlim(60, 400)
ax.set_title('E  What the answer is most sensitive to')
# ---- panel 6: EDF-assist bracket ----
ax = fig.add_subplot(gs[2, 2]); wd = 0.26
base = val(0, 30.0, 'dist_m'); s = T[T.group == 'sens']
def sens_run(var, de=0, dl=30.0):
    out = []
    for k in keys:
        q = s[(s.split == k) & (s.de_deg == de) & (s.delta_deg == dl) & (s.variant == var)]
        out.append(float(q.dist_m.iloc[0]) if len(q) else np.nan)
    return out
p25 = sens_run('EDF-assist trap eta_f=0.25*area ratio'); p50 = sens_run('EDF-assist trap eta_f=0.5*area ratio')
ax.bar(x - wd, base, wd, color=GREY, label='no flap EDF-assist trapping (base)'); ax.bar(x, p25, wd, color='#7fb0e0', label='eta_PAR,f = 0.25 x flap-area ratio'); ax.bar(x + wd, p50, wd, color=BLUE, label='eta_PAR,f = 0.5 x flap-area ratio')
for i in range(6):
    for dx, v in ((-wd, base[i]), (0, p25[i]), (wd, p50[i])):
        if not np.isnan(v): ax.text(x[i] + dx, v + 0.3, f'{v:.0f}', ha='center', fontsize=7.5)
ax.axhline(27.16, color='k', lw=0.8); ax.text(-0.45, 27.5, 'flaps up 27.2 m', fontsize=8)
ax.set_ylim(10, 31); ax.set_xticks(x); ax.set_xticklabels(names, fontsize=8); ax.set_ylabel('takeoff run [m], elevator 0, flap 30 deg'); ax.legend(fontsize=7.5, frameon=False, loc='lower left')
ax.set_title('F  The real takeoff lever: EDF-assist jet trapping [UNKNOWN]')
# ---- commentary ----
ax = fig.add_subplot(gs[3, :]); ax.axis('off')
paras = [
 'READ THIS FIGURE',
 'A  The aileron needs <= 50 % of its travel in a sustained 1 m/s one-wing gust (10 m/s, 85 mm) only if y_b <= 378 mm (minimum aileron 141 mm/side). The flap needs y_b >= ~337 mm to reach -5 % liftoff speed. Both hold in 337-378 mm. Dashed/dotted red = weaker aileron (eta 0.6) and a 2 m/s gust.',
 'B  Aileron travel used: today 32 % (R2); S337 40 %; S370 48 %; S400 58 %. Grey = worst single assumption flip (e.g. 2 m/s gust): S337 stays at 91 %, S370 reaches 107 %, S400 131 %. The pop-up roll-in (R1, blue) is never binding. Flaperon (full-span differential) uses 18-25 % at flaps up.',
 'C/D  Flap dCL at 30 deg: today 0.11 free air (0.14 in GE), S337 0.16 (0.21), S370 0.19 (0.25), flaperon 0.30 (0.40). Julia takeoff: liftoff speed -2 % (today), -5.4 % (S337), -6.0 % (S370), -9 % (flaperon). Run and time are flat (14.7 m, 2.75 s) because the run is hump/thrust-limited. Today\'s 30 deg bar is no better than 15 deg: flap drag/nose-down moment cancel its small lift gain (event-timing noise ~0.8 m).',
 'E  What moves the minimum aileron span: the gust magnitude (99-370 mm), then aileron effectiveness eta, travel margin and the GE roll spring. Pop-up rate, roll damping and inertia barely matter. F  If flaps trap even half the EDF jet (never measured; EDF exits sit at y < 60 mm and flaps start at 148 mm) the run falls from 27 m to 18-21 m (elevator 0): about 10x the effect of the span choice.',
 'Model facts: strip-theory Cl_da 0.210/rad vs the SITL value 0.20; my inverse-dynamics roll model reproduces the logged SITL aileron (4.98 vs 5.00 deg) - that checks the implementation, not the SITL physics. Tags: [MEASURED] SITL logs; [DERIVED] strip / thin-airfoil theory; [ASSUMED] eta, psi, gust, margin, flap drag, GE amplification, EDF-assist. Flap drag is the pessimistic Dyad 0.15 delta^2 scaled by area.',
 'Sources: analysis/takeoff_planar_2026-12-05 (Julia model), flight_sw/turn_scenarios_2026-12-06 (SITL logs), cad/snoopy_1to40_printed (geometry, masses), twin-julia/scripts/control_surfaces.py (hinge coefficients). Full tables and assumptions: report.md.']
y = 0.98
for i, p in enumerate(paras):
    t = '\n'.join(textwrap.wrap(p, 215)); ax.text(0.0, y, t, fontsize=9.6 if i else 11, fontweight='bold' if i == 0 else 'normal', color=NAVY if i == 0 else 'black', va='top', transform=ax.transAxes, linespacing=1.35)
    y -= 0.062 * (len(t.split('\n'))) + (0.03 if i == 0 else 0.03)
fig.savefig(OUT, dpi=150); print('saved', OUT)
