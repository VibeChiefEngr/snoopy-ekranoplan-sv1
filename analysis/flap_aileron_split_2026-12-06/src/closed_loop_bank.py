"""Closed-loop bank-step comparison, OLD actuator/plant vs NEW (servo model + geometry derivatives), same autopilot structure and gains (tuned once on the OLD plant at 85 mm).
Controller (as roll.sim_bank): sqrt-law rate command -> proportional rate loop -> aileron fraction, 40 ms AP latency [ASSUMED], saturation +-1.
Scenario banks/heights follow the 5 turn scenarios (target bank, wing-bottom height h)."""
import math, json, numpy as np, csv
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from servo_model import Channel, ail_eff, RHO
import roll as RL
GD = json.load(open('../outputs/geom_derivs.json')); GT = GD['table']; GS = GD['splits']
HCG = [0.2, 0.3, 0.35, 0.5, 1.0, 2.5]; KEYS = ['0.2', '0.3', '0.35', '0.5', '1.0', 'free']
gd = lambda n, hc: float(np.interp(hc, HCG, [GT[k]['D'].get(n, 0.0) for k in KEYS]))
CLV = GT['0.35']['D']['CL_trim_vlm']; S, B, MAC, IXX = 0.24896, 1.0395, 0.24305, 0.0633
def cl_da_new(hc, split='S274'):
    g = GS[split]; return float(np.interp(hc, [0.3, 0.35, 2.5], [g['0.3']['Cl_da'], g['0.35']['Cl_da'], g['free']['Cl_da']]))
def roll_ge_new(hw, phi, CL, ylev=0.22 * B):
    ph = max(-0.4, min(0.4, math.sin(phi))); n = 8; sg = 1.0 if ph >= 0 else -1.0; a = abs(ph); sl = 0.0
    for i in range(n): sl += gd('roll_spring', max((hw - ylev * (i + 0.5) / n * a) / MAC, 0.2))
    return sg * CL / CLV * sl * a / n
def run(which, target_deg, hw, V=13.0, kp=None, kd=None, split='S274', T=8.0, dt=0.001, delay=0.04, da_full=25.0, Cld_override=None, FF=0.20, P=0.08, I=0.08, TC=0.4, RMAX=math.radians(60)):
    """ArduPlane roll loop as in params/snoopy_sitl.parm: rate_des = e/RLL2SRV_TCONST (clip 60 dps ~ logged peak), u = FF*rd + P*(rd-p) + I*int(rd-p)."""
    q = 0.5 * RHO * V * V; ph = B / (2 * V); hc = max(hw / MAC, 0.2); CL = 1.7758 * 9.81 / (q * S)
    if which == 'old': Cld = 0.20; Clp = -0.45; unit = math.radians(20.0)
    else: Cld = cl_da_new(hc, split) if Cld_override is None else Cld_override; Clp = gd('Cl_p', hc); unit = math.radians(da_full)
    ch = Channel('aileron', da_full=da_full); buf = [0.0] * int(delay / dt); phi = p = 0.0; d_old = 0.0; tgt = math.radians(target_deg); integ = 0.0; tr = []
    for i in range(int(T / dt)):
        t = i * dt; e = tgt - phi; rd = max(-RMAX, min(RMAX, e / TC)); integ = max(-0.5 / I, min(0.5 / I, integ + (rd - p) * dt))
        u = max(-1.0, min(1.0, FF * rd + P * (rd - p) + I * integ)); buf.append(u); ud = buf.pop(0)
        if which == 'old': d_old += (ud - d_old) * dt / 0.04; de = d_old * unit
        else: th = ch.step(ud, dt, q, 6.0); de = math.radians(ail_eff(th))
        Cl = Cld * de + Clp * p * ph
        if which == 'old': Cl += RL.Cl_ge(phi, hw, CL, 1.0)
        else: Cl += roll_ge_new(hw, phi, CL)
        p += q * S * B * Cl / IXX * dt; phi += p * dt; tr.append((t, math.degrees(phi), math.degrees(p), de / unit))
    return np.array(tr)
def stats(tr, tgt, hw):
    ph = tr[:, 1]; i90 = np.where(ph >= 0.63 * tgt)[0]; ov = ph.max() - tgt
    gap = (hw * 1e3 - 21.75) - 534.0 * math.sin(math.radians(ph.max()))        # lower-float clearance at peak bank (float bottoms 21.75 mm below wing bottom, y = 534 mm)
    return dict(t63_s=tr[i90[0], 0] if len(i90) else float('nan'), overshoot_deg=ov, peak_rate_dps=np.abs(tr[:, 2]).max(), peak_cmd_pct=100 * np.abs(tr[:, 3]).max(), gap_at_peak_mm=gap, final_err_deg=ph[-1] - tgt)
if __name__ == '__main__':
    kp = kd = None
    SCN = [('lazy 2.6 deg @85 mm', 2.6, 0.085), ('5 deg @140 mm', 5, 0.14), ('10 deg @180 mm', 10, 0.18), ('20 deg @270 mm', 20, 0.27), ('45 deg pop-up @800 mm', 45, 0.8)]
    rows = []; fig, axs = plt.subplots(1, 5, figsize=(22, 4))
    for j, (lab, tg, hw) in enumerate(SCN):
        so = stats(run('old', tg, hw, kp=kp, kd=kd), tg, hw); trn = run('new', tg, hw, kp=kp, kd=kd); sn = stats(trn, tg, hw); tro = run('old', tg, hw, kp=kp, kd=kd)
        rows.append(dict(scenario=lab, **{f'{k}_old': round(float(v), 2) for k, v in so.items()}, **{f'{k}_new': round(float(v), 2) for k, v in sn.items()}))
        ax = axs[j]; ax.plot(tro[:, 0], tro[:, 1], color='tab:orange', label='OLD'); ax.plot(trn[:, 0], trn[:, 1], color='tab:blue', lw=2, label='NEW'); ax.axhline(tg, color='k', ls=':', lw=.8); ax.set_title(lab); ax.set_xlabel('t [s]'); ax.set_ylabel('bank [deg]'); ax.grid(alpha=.3); ax.set_xlim(0, 8)
        if j == 0: ax.legend()
    plt.tight_layout(); plt.savefig('../figures/closed_loop_bank_old_vs_new.png', dpi=110)
    with open('../outputs/closed_loop_bank_old_vs_new.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    
    for r in rows: print(r)
