"""Plant (3-DoF + prescribed bank, SITL-calibrated vbias -0.6) figures: nominal 45 deg pop-up traces and fresh-seed MC touch fractions."""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
import plant
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); V = json.load(open(f'{R}/out/val_gains.json')); C = V['cands']; Sm = V['summary']
COL = dict(it7='k', A='tab:blue', B='tab:orange', C='tab:green', dyad='tab:red', julia='tab:purple')
fig, ax = plt.subplots(2, 2, figsize=(14, 8))
for tag in ['it7', 'A', 'B', 'C', 'dyad', 'julia']:
    o, tr = plant.run(0, disp=False, trace=True, mode='turn', gains='it7', GC=C[tag]['G'])
    t = np.array([x[0] for x in tr]); h = np.array([x[1] for x in tr]); g = np.array([x[7] for x in tr]); ph = np.array([x[4] for x in tr])
    ax[0, 0].plot(t, 1e3 * h, color=COL[tag], label=tag); ax[1, 0].plot(t, 1e3 * g, color=COL[tag])
ax[0, 0].set_xlim(-1, 22); ax[1, 0].set_xlim(-1, 22); ax[1, 0].set_ylim(-30, 200); ax[1, 0].axhline(0, color='r', lw=0.8)
ax[0, 0].set_ylabel('h_w [mm]'); ax[1, 0].set_ylabel('min float gap [mm]'); ax[1, 0].set_xlabel('t from trigger [s]'); ax[0, 0].legend(); ax[0, 0].set_title('plant, nominal 45° pop-up (no dispersions)')
tags = ['it7', 'A', 'B', 'C', 'dyad', 'julia']; x = np.arange(len(tags))
ax[0, 1].bar(x - 0.2, [Sm[t]['turn']['touch_frac'] * 100 for t in tags], 0.4, label='45° pop-up turn (100 seeds)'); ax[0, 1].bar(x + 0.2, [Sm[t]['hold']['touch_frac'] * 100 for t in tags], 0.4, label='hold, gust + chop (30 seeds)')
ax[0, 1].set_xticks(x); ax[0, 1].set_xticklabels(tags); ax[0, 1].set_ylabel('runs with water touch [%]'); ax[0, 1].legend(); ax[0, 1].set_title('fresh-seed MC (relative ranking only)')
ax[1, 1].bar(x, [Sm[t]['turn']['gap_med'] for t in tags], 0.5, color=[COL[t] for t in tags]); ax[1, 1].axhline(0, color='r'); ax[1, 1].set_xticks(x); ax[1, 1].set_xticklabels(tags); ax[1, 1].set_ylabel('median min float gap, pop-up [mm]')
fig.tight_layout(); fig.savefig(f'{R}/figures/plant_popup_mc.png', dpi=110); print('ok')
