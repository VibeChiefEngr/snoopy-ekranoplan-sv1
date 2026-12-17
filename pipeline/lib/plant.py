#!/usr/bin/env python3
"""Linear plant export for the Julia controls-tuning stage: state-space matrices at the 85 mm GE cruise (and h/c 0.2/0.3/0.5 for robustness), built from
derivatives.json (CG-corrected aero), params.json (mass/inertia/geometry) and actuators.json (servo / motor lags, limits).  Written as TOML (Julia stdlib reads it)."""
import os, sys, math, re, json
sys.path.insert(0, os.path.dirname(__file__))
from pcommon import *
import numpy as np
from fast import trim_point, RHO, G

def long_lat(D, params, V, key, thr_exp=1.5):
    """Same linearisation as medium.linmodes (verified identical eigenvalues) plus control inputs.
    long x=[u,w,q,theta,h]  inputs: elevator 'up' command (rad of surface per unit, + = nose up) and throttle (%).
    lat  x=[beta,p,r,phi]   input: aileron (+ = right roll)."""
    gm = params['geometry']; S, MAC, b = gm['wing']['S_m2'], gm['wing']['MAC_m'], gm['wing']['span_m']; m_, I = params['mass_kg'], params['inertia']
    D = view(D, key); q = 0.5 * RHO * V * V; keys = sorted(D['tables'], key=float); ki = keys.index(key); t = D['tables'][key]; tp = trim_point(D, params, V, key); CL = tp['CL']
    j = max(0, min(len(keys) - 2, ki)); ta, tb = D['tables'][keys[j]], D['tables'][keys[j + 1]]; dh = (float(keys[j + 1]) - float(keys[j])) * MAC; al = math.radians(tp['alpha_deg'])
    CLf = lambda T: T['CL0'] + T['CLa'] * al
    dCLdh = (CLf(tb) - CLf(ta)) / dh; dCmdh = ((tb['Cm0'] + tb['Cma'] * al) - (ta['Cm0'] + ta['Cma'] * al)) / dh
    dCDdh = ((tb['CD0'] + tb['k'] * CLf(tb) ** 2) - (ta['CD0'] + ta['k'] * CLf(ta) ** 2)) / dh
    qSm = q * S / m_; Iy = I['Iyy']; dCDda = 2 * t['k'] * CL * t['CLa']
    Xu = -2 * tp['CD'] * qSm / V; Xw = qSm / V * (CL - dCDda); Xh = -qSm * dCDdh
    Zu = -2 * CL * qSm / V; Zw = -qSm / V * (t['CLa'] + tp['CD']); Zh = -qSm * dCLdh
    Mw = q * S * MAC * t['Cma'] / (Iy * V); Mq = q * S * MAC * MAC * D['damp']['Cm_q'] / (2 * V * Iy); Mh = q * S * MAC * dCmdh / Iy
    A = np.array([[Xu, Xw, 0, -G, Xh], [Zu, Zw, V, 0, Zh], [0, Mw, Mq, 0, Mh], [0, 0, 1, 0, 0], [0, -1, 0, V, 0]])
    c = D['ctrl']
    Bde_up = np.array([0, q * S / m_ * c['CL_de'], -q * S * MAC * c['Cm_de'] / Iy, 0, 0])                 # de(+TE down) = -de_up : CL_de>0, Cm_de<0
    T_trim = tp['T_req_N']; Tmax = D['thrust_max_N'][str(V)] if str(V) in D['thrust_max_N'] else D['thrust_max_N']['12.5']
    thr_trim = 100 * (T_trim / Tmax) ** (1 / thr_exp); dTdthr = thr_exp * T_trim / thr_trim              # N per % throttle (T ~ thr^1.5, anchored on the thrust table)
    Bthr = np.array([dTdthr / m_, 0, 0, 0, 0])
    st, dm = D['stab'], D['damp']; ph = b / (2 * V); Ixz = I['Ixz']; invI = np.linalg.inv(np.array([[I['Ixx'], -Ixz], [-Ixz, I['Izz']]])); qSb = q * S * b
    Clphi = D['ge_roll_per_CL'][key] * CL if 'ge_roll_per_CL' in D else 0.0
    Lrow = np.array([qSb * st['Cl_b'], qSb * dm['Cl_p'] * ph, qSb * dm['Cl_r'] * ph, qSb * Clphi]); Nrow = np.array([qSb * st['Cn_b'], qSb * dm['Cn_p'] * ph, qSb * dm['Cn_r'] * ph, qSb * (D.get('ge_yaw_cur') or 0.0) * CL])
    pr = invI @ np.vstack([Lrow, Nrow]); Yb = q * S * st['CY_b'] / (m_ * V)
    Al = np.array([[Yb, 0, -1, G / V], pr[0], pr[1], [0, 1, 0, 0]])
    Bda = np.zeros(4); Bda[1], Bda[2] = invI @ np.array([qSb * c['Cl_da'], qSb * c['Cn_da']])
    return dict(V=V, h_over_c=float(key), CL=CL, alpha_deg=tp['alpha_deg'], T_trim_N=T_trim, thr_trim_pct=thr_trim, dTdthr_N_per_pct=dTdthr,
                A_long=A.flatten().tolist(), B_elev_up=Bde_up.flatten().tolist(), B_thr=Bthr.flatten().tolist(), A_lat=Al.flatten().tolist(), B_ail=Bda.flatten().tolist(), a_u=-Xu)

def baseline_gains():
    """Gains currently flown in SITL: ArduPilot parm file + Lua defaults (the 'before' column of the tuning report)."""
    sd = P(CFG['paths']['scenario_dir']); g = {}
    for ln in open(f'{sd}/params/snoopy_sitl.parm'):
        mm = re.match(r'^(RLL_RATE_\w+|PTCH_RATE_\w+|RLL2SRV_TCONST|PTCH2SRV_TCONST)\s+([-\d.eE]+)', ln)
        if mm: g[mm.group(1)] = float(mm.group(2))
    for ln in open(f'{sd}/lua/snoopy_popup.lua'):
        mm = re.match(r'^P\.(\w+)\s*=\s*bind_add_param\("(\w+)",\s*\d+,\s*([-\d.eE]+)\)', ln)
        if mm and mm.group(2) in ('K_PHI', 'K_TH', 'K_H', 'I_H', 'K_GAM_GE', 'I_GAM', 'K_V', 'I_V', 'RRATE', 'CLIMB', 'SINK'): g['SGT_' + mm.group(2)] = float(mm.group(3))
    return g

def toml_dump(d, prefix=''):
    out = []; scal = {k: v for k, v in d.items() if not isinstance(v, dict)}; sub = {k: v for k, v in d.items() if isinstance(v, dict)}
    def fmt(v):
        if isinstance(v, bool): return 'true' if v else 'false'
        if isinstance(v, (int, float)): return repr(float(v)) if isinstance(v, float) else str(v)
        if isinstance(v, str): return json.dumps(v)
        return '[' + ', '.join(fmt(x) for x in v) + ']'
    if prefix: out.append(f'[{prefix}]')
    for k, v in scal.items(): out.append(f'{k} = {fmt(v)}')
    for k, v in sub.items(): out.append(''); out.append(toml_dump(v, f'{prefix}.{k}' if prefix else k))
    return '\n'.join(out)

def build(params, D, act, outfile):
    A = act['actuators']; sv = act['servo_tf']; V = CFG['aero']['cruise_speed_mps']; L = D['limits']; keys = sorted(D['tables'], key=float)
    hc85 = str(round(CFG['aero']['cruise_height_m'] / params['geometry']['wing']['MAC_m'], 4)); cases = {hc85: 'cruise85mm'}
    for k in keys:
        if k != hc85: cases[k] = 'hc' + k.replace('.', 'p')
    P_ = {'design_key': cases[hc85]}
    for k, nm in cases.items(): P_[nm] = long_lat(D, params, V, k)
    if '0.2' in D['tables']:                       # Dyad v4 point: 10 m/s at h/c 0.2 (h = 0.05 m) -> the lightly damped ~5 rad/s height-pitch mode the tuner must damp
        P_['v10_hc0p2'] = long_lat(D, params, 10.0, '0.2'); cases = dict(cases); cases['v10:0.2'] = 'v10_hc0p2'
    d = dict(meta=dict(source=act['source'], run=run_id()), design=dict(key=cases[hc85]),
             servo=dict(tau_s=sv['tau_s'], delay_s=sv['delay_s'], rate_dps=sv['rate_dps'], deadband_deg=sv['deadband_deg']),
             limits=dict(DE_MAX=L['DE_MAX'], DA_MAX=L['DA_MAX'], DR_MAX=L['DR_MAX']),
             motor=dict(lag_s=A['propulsion']['contra_lag_s'], slew_per_s=A['propulsion']['throttle_slew_per_s']),
             ardupilot=dict(fltd_hz=12.0, lua_period_s=0.02, rate_loop_hz=50.0),
             plant=P_, baseline={k: v for k, v in baseline_gains().items()}, cases=dict(names=list(cases.values()), hc=[float(k.split(':')[-1]) for k in cases]))
    open(outfile, 'w').write('# generated by pipeline/lib/plant.py -- do not edit\n' + toml_dump(d) + '\n'); return d

if __name__ == '__main__':
    import json
    params = need('params'); D = need('derivatives'); a = need('actuators'); d = build(params, D, a, os.path.join(WORK, 'plant.toml'))
    # cross-check against linmodes
    pl = d['plant']['cruise85mm']; ev = np.linalg.eigvals(np.array(pl['A_long']).reshape(5, 5)); print(sorted(ev, key=lambda e: -abs(e))[:5])
    print(baseline_gains())
