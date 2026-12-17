import csv, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
R = lambda f: list(csv.DictReader(open('../outputs/' + f)))
sl = {r['split']: r for r in R('splits_servo_loop.csv')}; rb = {r['split']: r for r in R('split_rebased.csv')}; ap = {r['split']: r for r in R('airliner_splits.csv')}
names = ['S274', 'S310', 'S337', 'S370', 'S400', 'FLAPERON', 'A33', 'A25']; col = ['#888', '#888', '#1f77b4', '#888', '#888', '#2ca02c', '#d62728', '#d62728']
f = lambda d, k: [float(d[n][k]) if d[n][k] not in ('nan', '') else np.nan for n in names]
fig, ax = plt.subplots(2, 3, figsize=(19, 10)); x = np.arange(len(names))
def bar(a, v, title, yl, hl=None, hll='', fmt='%.2f'):
    b = a.bar(x, v, color=col)
    for i, t in enumerate(v): a.text(i, (0 if np.isnan(t) else t), fmt % t if not np.isnan(t) else 'n/a', ha='center', va='bottom', fontsize=8)
    if hl is not None: a.axhline(hl, color='k', ls='--', lw=1); a.text(len(names) - .5, hl, hll, ha='right', va='bottom', fontsize=8)
    a.set_xticks(x); a.set_xticklabels(names, rotation=30, fontsize=8); a.set_title(title, fontsize=10); a.set_ylabel(yl); a.grid(axis='y', alpha=.3)
bar(ax[0, 0], f(sl, 'Cl_da_GE85'), 'Roll power Cl_da (VLM x0.8, GE h/c .35) [per rad]', 'Cl_da', 0.1208, 'R2 min 0.121 (1 m/s gust, V=10, <=50 % travel)', '%.3f')
t = f(sl, 't20_4p5deg_270mm_s'); bar(ax[0, 1], [min(v, 6) if not np.isnan(v) else 6 for v in t], 'Time to 20 deg bank, 4.5 deg aileron, 13 m/s, 270 mm, servo in loop [s]\n(A33, A25: never reach 20 deg with the 270 mm spring, plotted as 6)', 't20 [s]', 1.0, '1 s')
bar(ax[0, 2], [float(rb[n]['R2_travel_pct_w1.0_V10']) if n in rb else np.nan for n in names], 'Aileron travel to hold 3 deg bank vs 1 m/s one-wing gust, V=10 [% of 25 deg]', '%', 50, 'limit 50 %', '%.0f')
bar(ax[1, 0], f(sl, 'dCL30_free'), 'Flap lift gain dCL (30 deg, free air; FLAPERON = full span)', 'dCL', 0.164, 'need >= 0.164 (V_LO -5 %) [ASSUMED]', '%.3f')
w = 0.38; a = ax[1, 1]; a.bar(x - w / 2, f(sl, 'ail_torque_SF_16'), w, label='aileron @16 m/s', color='#4c72b0'); a.bar(x + w / 2, f(sl, 'flap_torque_SF_13'), w, label='flap 30 deg @13 m/s (ONE flap servo, both sides)', color='#dd8452')
a.axhline(3, color='k', ls='--'); a.text(len(names) - .5, 3, 'SF 3', ha='right', va='bottom'); a.set_yscale('log'); a.set_xticks(x); a.set_xticklabels(names, rotation=30, fontsize=8); a.legend(fontsize=8); a.set_title('ES08MA II torque safety factor (4.8 V stall, thin-airfoil Ch)', fontsize=10); a.grid(alpha=.3)
S = R('sensitivity_rank.csv'); a = ax[1, 2]; y = np.arange(len(S))[::-1]
for i, r in zip(y, S):
    lo, hi = float(r['window_lo_flap_mm']), float(r['window_hi_aileron_mm']); ok = lo <= hi
    a.plot([lo, hi] if ok else [hi, lo], [i, i], lw=6, color='#2ca02c' if ok else '#d62728', solid_capstyle='butt')
a.axvline(337, color='#1f77b4', lw=2); a.text(338, len(S) - .3, 'S337', color='#1f77b4', fontsize=9)
a.set_yticks(y); a.set_yticklabels([r['case'][:42] for r in S], fontsize=7); a.set_xlim(270, 410); a.set_xlabel('boundary y [mm]  (green = feasible window; red = empty)'); a.set_title('Feasible boundary window vs each [ASSUMED] input', fontsize=10); a.grid(axis='x', alpha=.3)
plt.suptitle('Snoopy flap/aileron split decision (geometry-derived VLM x ETA_D 0.8, ES08MA II in the loop) - S337 recommended, FLAPERON runner-up (needs one servo per side); airliner splits rejected', fontsize=12)
plt.tight_layout(rect=[0, 0, 1, .96]); plt.savefig('../figures/split_decision_ver2.png', dpi=110)
