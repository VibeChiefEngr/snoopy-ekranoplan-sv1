"""Full re-fly figures: SITL tsc1..5 (set A), gust cases A vs it7, MC bars. Reads pipeline/work/{sitl_logs,gust_logs} copies in sitl_setA_full/ and gust_setA/."""
import csv, json, os, sys
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def load(p):
    rows = [r for r in csv.DictReader(open(p)) if r.get('phase') == 'FREE']
    g = lambda k: np.array([float(r[k]) if r.get(k) not in ('', None) else np.nan for r in rows])
    d = {k: g(k) for k in ('t_rel', 'h_w', 'roll', 'V', 'clr_floatL', 'clr_floatR')}; d['gap'] = np.nanmin(np.vstack([d['clr_floatL'], d['clr_floatR']]), axis=0); return d
# 1 gusts
fig, ax = plt.subplots(2, 3, figsize=(17, 8))
G = f'{R}/gust_setA'
cases = [('hold_w1_up', 'ref_it7_hold_w1_up', '+1 m/s vertical gust, hold'), ('hold_w1_dn', 'ref_it7_hold_w1_dn', '-1 m/s vertical gust, hold (the gate case)')]
for j, (a, b, ttl) in enumerate(cases):
    for nm, c, lab in ((a, 'tab:blue', 'set A'), (b, 'k', 'it7')):
        p = f'{G}/{nm}/physics.csv'
        if not os.path.exists(p): continue
        d = load(p); ax[0, j].plot(d['t_rel'], 1e3 * d['h_w'], color=c, label=lab); ax[1, j].plot(d['t_rel'], 1e3 * d['gap'], color=c, label=f"{lab}: min {1e3*np.nanmin(d['gap'][(d['t_rel']>24)&(d['t_rel']<37)]):.0f} mm")
    ax[0, j].set_xlim(15, 45); ax[1, j].set_xlim(15, 45); ax[0, j].set_title(ttl); ax[1, j].axhline(25, color='orange', ls='--', label='25 mm gate'); ax[1, j].axhline(0, color='r'); ax[1, j].legend(fontsize=8); ax[0, j].legend(fontsize=8)
    ax[0, j].set_ylabel('h_w [mm]'); ax[1, j].set_ylabel('min float gap [mm]'); ax[1, j].set_xlabel('t since release [s]')
M = json.load(open(f'{R}/out/gust_metrics.json')) if os.path.exists(f'{R}/out/gust_metrics.json') else {}
names = [n for n in M if not n.startswith('ref_')]
ax[0, 2].bar(range(len(names)), [M[n].get('min_gap_mm', 0) for n in names], color=['r' if M[n].get('touch') else 'tab:blue' for n in names]); ax[0, 2].set_xticks(range(len(names))); ax[0, 2].set_xticklabels(names, rotation=70, fontsize=7); ax[0, 2].axhline(25, color='orange', ls='--'); ax[0, 2].axhline(0, color='r'); ax[0, 2].set_ylabel('min float gap in window [mm]'); ax[0, 2].set_title('set A, all gust/chop cases (red = touch)')
ax[1, 2].axis('off')
fig.tight_layout(); fig.savefig(f'{R}/figures/gust_setA_vs_it7.png', dpi=110)
# 2 MC
V = json.load(open(f'{R}/out/mc400_A_it7.json'))['summary'] if os.path.exists(f'{R}/out/mc400_A_it7.json') else None
if V:
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.5)); t = ['it7', 'A']; x = np.arange(2)
    ax[0].bar(x - .2, [V[k]['turn']['touch_frac'] * 100 for k in t], .4, label='45° pop-up'); ax[0].bar(x + .2, [V[k]['hold']['touch_frac'] * 100 for k in t], .4, label='hold gust+chop'); ax[0].set_xticks(x); ax[0].set_xticklabels(t); ax[0].set_ylabel('% runs with water touch'); ax[0].legend()
    ax[1].bar(x - .2, [V[k]['turn']['gap_med'] for k in t], .4, label='median'); ax[1].bar(x + .2, [V[k]['turn']['gap_p5'] for k in t], .4, label='5th pct'); ax[1].set_xticks(x); ax[1].set_xticklabels(t); ax[1].axhline(0, color='r'); ax[1].set_ylabel('pop-up min float gap [mm]'); ax[1].legend()
    ax[2].bar(x, [V[k]['hold']['sd_med'] for k in t], .5); ax[2].set_xticks(x); ax[2].set_xticklabels(t); ax[2].set_ylabel('median hold sd [mm] (gust+chop)')
    fig.suptitle('Plant Monte Carlo, 400 pop-ups + 400 holds per set (fresh seeds; relative comparison)'); fig.tight_layout(); fig.savefig(f'{R}/figures/mc400_A_vs_it7.png', dpi=110)
# 3 SITL tsc1..5
S = f'{R}/sitl_setA_full'
fig, ax = plt.subplots(2, 5, figsize=(22, 7))
for j, n in enumerate(['tsc1_lazy', 'tsc2_g5', 'tsc3_g10r', 'tsc4_g20', 'tsc5_pop45']):
    p = f'{S}/{n}/physics.csv'
    if not os.path.exists(p): continue
    d = load(p); ax[0, j].plot(d['t_rel'], 1e3 * d['h_w']); ax[0, j].set_title(n); ax[1, j].plot(d['t_rel'], 1e3 * d['gap']); ax[1, j].axhline(0, color='r'); ax[1, j].set_ylim(-10, 250 if n != 'tsc5_pop45' else 300)
    ax[0, j].set_ylabel('h_w [mm]'); ax[1, j].set_ylabel('min float gap [mm]'); ax[1, j].set_xlabel('t [s]')
fig.suptitle('SITL set A, full scenarios (v6.7 S274, E1b, OpenFOAM laterals)'); fig.tight_layout(); fig.savefig(f'{R}/figures/sitl_setA_tsc1to5.png', dpi=100)
print('ok')
