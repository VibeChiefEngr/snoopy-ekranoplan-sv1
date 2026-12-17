"""Commanded vs actual surface deflection: steps and 1/2/5 Hz phase lag, new servo model vs the old SITL physics actuator (first-order lag tau=0.04 s, no rate/torque limit, no latency)."""
import math, json, numpy as np, csv
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from servo_model import *
DT = 0.0005; V = 13.0; Q = 0.5 * RHO * V * V
def run(kind, ufun, T, q=Q, alpha=6.0, ch='thin'):
    c = Channel(kind, ch=ch); n = int(T / DT); out = np.zeros((n, 3)); old = 0.0
    for i in range(n):
        t = i * DT; u = ufun(t)
        th = c.step(u, DT, q, alpha); old += (u - old) * DT / 0.04
        out[i] = (t, c.effective(th), old * (25.0))       # old: command 1 -> 25 deg surface (same full travel)
    return out
def fit(out, f, ncyc=3):
    t = out[:, 0]; m = t > t[-1] - ncyc / f
    def ph(y):
        a = 2 * np.mean(y[m] * np.sin(2 * np.pi * f * t[m])); b = 2 * np.mean(y[m] * np.cos(2 * np.pi * f * t[m])); return math.hypot(a, b), math.atan2(b, a)
    return ph
rows = []
# --- steps (aileron, effective deflection) ---
steps = {}
for amp in (2, 5, 15):
    o = run('aileron', lambda t: (-1.0 * amp / 25.0) * 0 + (amp / 25.0 if t > 0.1 else 0.0), 0.6)     # u>0 = roll right
    tgt = amp; e = o[:, 1]
    # eff deflection sign: roll right = +; find 10-90 rise & 63 % time
    t0 = 0.1; y = np.abs(e); y_old = np.abs(o[:, 2])
    def tt(y, frac): idx = np.where(y >= frac * tgt)[0]; return (o[idx[0], 0] - t0) if len(idx) else float('nan')
    steps[amp] = o
    rows.append(dict(test=f'step {amp} deg', t63_new_ms=1e3 * tt(y, 0.63), t90_new_ms=1e3 * tt(y, 0.9), t63_old_ms=1e3 * tt(y_old, 0.63), t90_old_ms=1e3 * tt(y_old, 0.9),
                     peak_rate_new_dps=float(np.max(np.abs(np.gradient(e, DT)))), peak_rate_old_dps=float(np.max(np.abs(np.gradient(o[:, 2], DT))))))
# --- frequency response ---
freq = {}
for f in (1, 2, 5):
    for amp in (5, 15):
        o = run('aileron', lambda t: (amp / 25.0) * math.sin(2 * math.pi * f * t) * -1.0 * -1.0, 3.0 / f + 2.0 / f * 0 + 1.0)
        # command in surface-deg units is amp*sin ; actual effective sign: u>0 -> servo negative -> ail_eff positive ; compare to u*25
        cmd = np.column_stack([o[:, 0], np.array([amp * math.sin(2 * np.pi * f * t) for t in o[:, 0]])])
        a_c, p_c = fit(np.column_stack([o[:, 0], cmd[:, 1]]), f)(cmd[:, 1]); a_n, p_n = fit(o, f)(o[:, 1]); a_o, p_o = fit(o, f)(o[:, 2])
        freq[(f, amp)] = o
        rows.append(dict(test=f'sine {f} Hz amp {amp} deg', amp_ratio_new=a_n / a_c, lag_new_deg=math.degrees(p_c - p_n), amp_ratio_old=a_o / a_c, lag_old_deg=math.degrees(p_c - p_o)))
keys = []
for r in rows:
    for k in r:
        if k not in keys: keys.append(k)
with open('../outputs/servo_response.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
for r in rows: print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items()})
# --- figure ---
fig, ax = plt.subplots(2, 3, figsize=(15, 8))
for j, amp in enumerate((2, 5, 15)):
    o = steps[amp]; a = ax[0, j]
    a.plot(o[:, 0] * 1e3, np.where(o[:, 0] > 0.1, amp, 0), 'k--', lw=1, label='command (50 Hz ZOH not shown)'); a.plot(o[:, 0] * 1e3, o[:, 2], color='tab:orange', label='OLD: 1st-order lag 40 ms')
    a.plot(o[:, 0] * 1e3, o[:, 1], color='tab:blue', lw=2, label='NEW: ES08MA II + linkage + load'); a.set_xlim(50, 400); a.set_title(f'aileron step {amp} deg (effective, 13 m/s hinge load)'); a.set_xlabel('t [ms]'); a.set_ylabel('deflection [deg]'); a.grid(alpha=.3)
    if j == 0: a.legend(fontsize=8)
for j, amp in enumerate((5, 15)):
    a = ax[1, j]
    for f, col in ((1, 'tab:green'), (2, 'tab:purple'), (5, 'tab:red')):
        o = freq[(f, amp)]; T = 2.0 / f; m = o[:, 0] <= o[-1, 0]
        tt_ = o[:, 0] - (o[-1, 0] - T); mm = tt_ >= 0
        a.plot(tt_[mm] * f, o[mm, 1], color=col, lw=2, label=f'{f} Hz new'); a.plot(tt_[mm] * f, o[mm, 2], color=col, ls=':', label=f'{f} Hz old')
    a.set_title(f'sine amplitude {amp} deg: last 2 cycles (x = cycles)'); a.set_xlabel('cycles'); a.set_ylabel('deflection [deg]'); a.grid(alpha=.3)
    if j == 0: a.legend(fontsize=7, ncol=2)
a = ax[1, 2]; a.axis('off')
txt = 'phase lag [deg] new vs old (amp 5 deg / 15 deg)\n' + '\n'.join(f"{r['test']}: new {r['lag_new_deg']:.0f} (x{r['amp_ratio_new']:.2f})  old {r['lag_old_deg']:.0f} (x{r['amp_ratio_old']:.2f})" for r in rows if r['test'].startswith('sine'))
a.text(0, 1, txt, va='top', family='monospace', fontsize=8)
plt.tight_layout(); plt.savefig('../figures/servo_response_commanded_vs_actual.png', dpi=130)
