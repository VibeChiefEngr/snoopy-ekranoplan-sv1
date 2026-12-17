"""Per split, servo model in the loop: time to 20 deg bank at 13 m/s for a 4.5 deg-equivalent aileron demand and for full throw, aileron hinge-torque SF (4.8 V stall), flap hinge SF.  -> outputs/splits_servo_loop.csv"""
import math, json, csv, numpy as np
import servo_model as SM
from servo_model import Channel, ail_eff, RHO
import closed_loop_bank as CB
YB = dict(S274=273.75, S310=310, S337=337, S370=370, S400=400, FLAPERON=148.5, A33=426.9, A25=445.5); YE = 519.75; Y0 = 148.5; C = 0.03795
GS = CB.GS; GT = CB.GT
def roll_run(split, u, hw=0.27, V=13.0, T=6.0, dt=0.001, target=20.0, spring=True, V_gust=0.0):
    q = 0.5 * RHO * V * V; ph = CB.B / (2 * V); hc = hw / CB.MAC; CL = 1.7758 * 9.81 / (q * CB.S)
    sail = SM.SURF['aileron']; save = dict(sail)
    sail.update(span=(YE - YB[split]) * 1e-3, area=C * (YE - YB[split]) * 1e-3)
    ch = Channel('aileron', da_full=25.0); Cld = CB.cl_da_new(hc, split); Clp = CB.gd('Cl_p', hc); phi = p = 0.0; t20 = float('nan'); pk = 0.0
    for i in range(int(T / dt)):
        th = ch.step(u, dt, q, 6.0); de = math.radians(ail_eff(th)); Cl = Cld * de + Clp * p * ph
        if spring: Cl += CB.roll_ge_new(hw, phi, CL)
        p += q * CB.S * CB.B * Cl / CB.IXX * dt; phi += p * dt; pk = max(pk, p)
        if math.isnan(t20) and math.degrees(phi) >= target: t20 = i * dt
    sail.clear(); sail.update(save); return t20, math.degrees(pk), math.degrees(phi)
def torque_sf(split, V):
    sail = SM.SURF['aileron']; save = dict(sail); sail.update(span=(YE - YB[split]) * 1e-3, area=C * (YE - YB[split]) * 1e-3)
    a = SM.achievable('aileron', V, ch='thin', alpha_deg=6.0, vs=4.8); sail.clear(); sail.update(save); return a['SF']
def flap_sf(split, V=13.0):
    if split == 'FLAPERON': ys = (Y0, YE)
    else: ys = (Y0, YB[split])
    fl = SM.SURF['flap']; save = dict(fl); fl.update(span=(ys[1] - ys[0]) * 1e-3, area=C * (ys[1] - ys[0]) * 1e-3)
    a = SM.achievable('flap', V, ch='thin', alpha_deg=6.0, vs=4.8); fl.clear(); fl.update(save); return a['SF']
rows = []
for k in YB:
    t45, p45, ph45 = roll_run(k, 4.5 / 25.0); tf, pf, _ = roll_run(k, 1.0); t45n, _, _ = roll_run(k, 4.5 / 25.0, hw=0.27, spring=False)
    sp = GS[k]['0.35']; sf = GS[k]['free']
    clf = sp['CL_dfail'] if k == 'FLAPERON' else sp['CL_df']; clff = sf['CL_dfail'] if k == 'FLAPERON' else sf['CL_df']; e = math.radians(30) * (1 - 0.5 * 30 / 45)
    rows.append(dict(split=k, ail_mm=round(YE - YB[k], 1), flap_mm=round((YE if k == 'FLAPERON' else YB[k]) - Y0, 1), Cl_da_GE85=round(sp['Cl_da'], 4),
                     t20_4p5deg_270mm_s=round(t45, 2), p_peak_4p5deg_dps=round(p45, 1), t20_4p5deg_nospring_s=round(t45n, 2), t20_fullthrow_270mm_s=round(tf, 2), p_peak_full_dps=round(pf, 1),
                     ail_torque_SF_13=round(torque_sf(k, 13), 1), ail_torque_SF_16=round(torque_sf(k, 16), 1), flap_torque_SF_13=round(flap_sf(k, 13), 1), flap_torque_SF_16=round(flap_sf(k, 16), 1),
                     dCL30_free=round(clff * e, 3), dCL30_GE85=round(clf * e, 3)))
with open('../outputs/splits_servo_loop.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for r in rows: print(r)
