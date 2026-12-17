"""Open-loop actuator/plant replay of the 5 logged turn scenarios: same flight-controller OUTPUT (command reconstructed from the logged surface
position), pushed through (OLD) lumped derivatives + 40 ms lag vs (NEW) geometry derivatives + ES08MA II servo/linkage/hinge-load model.
The OLD replay is first checked against the logged bank angle (validation of the replay itself).  Closed-loop effects (autopilot reacting to the new plant) are NOT included -
that needs the SITL re-fly (run_scenarios_geom.sh)."""
import closed_loop_bank as CBK
import csv, math, json, numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from servo_model import Channel, ail_eff, RHO
import roll as RL
L = '<repo>/flight_sw/turn_scenarios_2026-12-06/logs/'
GD = json.load(open('../outputs/geom_derivs.json'))['table']
HCG = [0.2, 0.3, 0.35, 0.5, 1.0, 2.5]; KEYS = ['0.2', '0.3', '0.35', '0.5', '1.0', 'free']
def gd(n, hc): return float(np.interp(hc, HCG, [GD[k]['D'].get(n, 0.0) for k in KEYS]))
CLV = GD['0.35']['D']['CL_trim_vlm']
S, B, MAC, IXX = 0.24896, 1.0395, 0.24305, 0.0633
SC = [('tsc1_lazy', 'lazy 2.6 deg'), ('tsc2_g5', '5 deg'), ('tsc3_g10r', '10 deg +rudder'), ('tsc4_g20', '20 deg @270 mm'), ('tsc5_pop45', '45 deg pop-up')]
def load(n):
    R = [r for r in csv.DictReader(open(L + n + '/physics.csv')) if r['t_rel'] != '']
    f = lambda k: np.array([float(r[k]) for r in R])
    return dict(t=f('t_rel'), roll=np.radians(f('roll')), ail=f('ail'), rud=f('rud'), V=f('V'), hw=f('h_w'), beta=np.radians(f('beta')), r=np.radians(f('r_dps')), CL=f('CL'),
                gL=f('clr_floatL') * 1e3, gR=f('clr_floatR') * 1e3)
def cmd_from_log(d):
    """invert the 40 ms first-order lag: u = s + tau ds/dt"""
    dt = np.gradient(d['t']); s = d['ail']; ds = np.gradient(s) / dt
    return s + 0.04 * ds
def simulate(d, which, T=None):
    t = d['t']; dt = 0.001; tt = np.arange(t[0], t[-1], dt)
    I = lambda x: np.interp(tt, t, x)
    u = I(cmd_from_log(d)); V = I(d['V']); hw = I(d['hw']); be = I(d['beta']); rr = I(d['r']); CL = I(d['CL']); ur = I(d['rud'])
    phi = np.interp(tt[0], t, d['roll']); p = 0.0; ch = Channel('aileron', da_full=25.0); da_s = 0.0
    out = np.zeros((len(tt), 3))
    for i, ti in enumerate(tt):
        q = 0.5 * RHO * V[i] ** 2; ph = B / (2 * V[i]); hc = max(hw[i] / MAC, 0.2)
        if which == 'old':
            da_s += (u[i] - da_s) * dt / 0.04; de = math.radians(20.0) * da_s
            Cl = 0.20 * de + (-0.45) * p * ph + 0.10 * rr[i] * ph - 0.05 * be[i] + 0.004 * 25 * math.radians(1) * ur[i]
            Cl += RL.Cl_ge(phi, hw[i], CL[i], 1.0)
        else:
            th = ch.step(u[i], dt, q, 6.0); de = math.radians(ail_eff(th))
            Cl = gd('Cl_da', hc) * 0 + 0   # placeholder replaced below
            # Cl_da from the S274 split table (hc 0.3/0.35/free) interpolated
            cd = {0.3: GSP['0.3']['Cl_da'], 0.35: GSP['0.35']['Cl_da'], 2.5: GSP['free']['Cl_da']}
            cld = np.interp(hc, [0.3, 0.35, 2.5], [cd[0.3], cd[0.35], cd[2.5]]) if hc >= 0.3 else cd[0.3] * gd('Cl_da', hc) / gd('Cl_da', 0.3) if gd('Cl_da', 0.3) else cd[0.3]
            Cl = cld * de + gd('Cl_p', hc) * p * ph + gd('Cl_r', hc) * rr[i] * ph + gd('Cl_b', hc) * be[i] + gd('Cl_dr', hc) * math.radians(25) * ur[i]
            Cl += CBK.roll_ge_new(hw[i], phi, CL[i])
        p += q * S * B * Cl / IXX * dt; phi += p * dt; out[i] = (ti, phi, p)
    return out
import os; SPL = os.environ.get('SPLIT', 'S274'); SFX = '' if SPL == 'S274' else '_' + SPL
GSP = json.load(open('../outputs/geom_derivs.json'))['splits'][SPL]
def metrics(t, phi, p, log_phi=None):
    pk = np.max(np.abs(p)); i10 = np.where(np.abs(p) > math.radians(10))[0]
    return dict(peak_p_dps=math.degrees(pk), t_p10_s=t[i10[0]] if len(i10) else float('nan'), peak_bank_deg=math.degrees(np.max(np.abs(phi))))
rows = []; fig, axs = plt.subplots(2, 5, figsize=(22, 8))
for j, (n, lab) in enumerate(SC):
    d = load(n); i0 = np.argmax(np.abs(d['roll']) > math.radians(1.0))
    o_old = simulate(d, 'old'); o_new = simulate(d, 'new')
    t = o_old[:, 0]; lg = np.interp(t, d['t'], d['roll'])
    # replay validation: old replay vs logged bank angle
    rmse = math.degrees(np.sqrt(np.mean((o_old[:, 1] - lg) ** 2))); pkl = math.degrees(np.max(np.abs(lg)))
    # logged roll rate for onset
    plog = np.gradient(gaussian := lg, t)
    m_log = metrics(t, lg, plog); m_old = metrics(t, o_old[:, 1], o_old[:, 2]); m_new = metrics(t, o_new[:, 1], o_new[:, 2])
    # float gap: lower float
    gapL = np.interp(t, d['t'], d['gL']); gapR = np.interp(t, d['t'], d['gR'])
    dphi_new = np.sin(o_new[:, 1]) - np.sin(o_old[:, 1])
    gmin_log = min(gapL.min(), gapR.min()); gmin_new = min((gapL + 534 * dphi_new).min(), (gapR - 534 * dphi_new).min())
    # replay aileron actually delivered: peak of effective deflection new vs old, and servo-limited fraction
    rows.append(dict(scenario=lab, run=n, replay_rmse_bank_deg=round(rmse, 2), bank_peak_logged_deg=round(pkl, 1), bank_peak_oldreplay_deg=round(m_old['peak_bank_deg'], 1), bank_peak_newreplay_deg=round(m_new['peak_bank_deg'], 1),
                     peak_bankrate_logged_dps=round(m_log['peak_p_dps'], 1), peak_bankrate_old_dps=round(m_old['peak_p_dps'], 1), peak_bankrate_new_dps=round(m_new['peak_p_dps'], 1),
                     onset_t_p10_old_s=round(m_old['t_p10_s'], 2), onset_t_p10_new_s=round(m_new['t_p10_s'], 2),
                     bank_diff_peak_deg=round(math.degrees(np.max(np.abs(o_new[:, 1] - o_old[:, 1]))), 2),
                     float_gap_min_logged_mm=round(gmin_log, 1), float_gap_min_new_open_loop_mm=round(gmin_new, 1), float_gap_delta_mm=round(gmin_new - gmin_log, 1)))
    ax = axs[0, j]; ax.plot(d['t'], np.degrees(d['roll']), 'k', lw=1, label='SITL log'); ax.plot(t, np.degrees(o_old[:, 1]), color='tab:orange', lw=1, label='replay OLD'); ax.plot(t, np.degrees(o_new[:, 1]), color='tab:blue', lw=1.5, label='replay NEW'); ax.set_title(lab); ax.set_ylabel('bank [deg]'); ax.grid(alpha=.3)
    if j == 0: ax.legend(fontsize=8)
    ax = axs[1, j]; ax.plot(t, np.degrees(o_old[:, 2]), color='tab:orange', lw=1); ax.plot(t, np.degrees(o_new[:, 2]), color='tab:blue', lw=1.5); ax.plot(t, np.degrees(plog), 'k', lw=.7); ax.set_ylabel('bank rate [dps]'); ax.set_xlabel('t after release [s]'); ax.grid(alpha=.3)
plt.tight_layout(); plt.savefig('../figures/turn_replay_old_vs_new' + SFX + '.png', dpi=110)
keys = list(rows[0]);
with open('../outputs/turn_replay_old_vs_new' + SFX + '.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
for r in rows: print(r)
