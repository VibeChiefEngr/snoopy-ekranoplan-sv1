#!/usr/bin/env python3
"""FAST tier analyses (seconds, run on the box): trim_stab, deriv_sanity, clearance.  Each writes work/<stage>.json with flat `metrics`.
Convention (same as the sim): alpha rad, elevator de + = TE down, Cm about the ACTUAL CG, coefficients per rad."""
import os, sys, math
sys.path.insert(0, os.path.dirname(__file__))
from pcommon import *
import numpy as np
RHO, G = 1.225, 9.81

def trim_point(D, params, V, key, flap_deg=0.0):
    """Level-flight trim at speed V and h/c table `key`: solves CL(alpha,de)=W/qS and Cm(alpha,de)=Cm_thrust(0 if on the thrust line balance below)."""
    D = view(D, key); t = D['tables'][key]; c = D['ctrl']; S = params['geometry']['wing']['S_m2']; MAC = params['geometry']['wing']['MAC_m']
    q = 0.5 * RHO * V * V; W = params['mass_kg'] * G; CLr = W / (q * S)
    CD = t['CD0'] + t['k'] * CLr ** 2; Dg = q * S * CD
    z_thr = params['geometry']['nacelle_axis_z_m'] - params['cg']['z_m']          # thrust line above CG [CAD]
    Cm_thr = -z_thr * Dg / (q * S * MAC)                                          # sim: Mb_y = -Z_THR*T  (thrust above CG pitches nose down)
    df = math.radians(flap_deg); fl = D.get('flap') or {}                         # flaps (geom backend): CL0 / Cm0 / CD0 shift linearly with deflection (TE down +)
    CD += fl.get('CD_df', 0.0) * df; Dg = q * S * CD; Cm_thr = -z_thr * Dg / (q * S * MAC)
    A = np.array([[t['CLa'], c['CL_de']], [t['Cma'], c['Cm_de']]]); rhs = np.array([CLr - t['CL0'] - fl.get('CL_df', 0.0) * df, -t['Cm0'] - fl.get('Cm_df', 0.0) * df - Cm_thr])
    al, de = np.linalg.solve(A, rhs)
    return dict(V=V, CL=CLr, alpha_deg=math.degrees(al), de_deg=math.degrees(de), CD=CD, T_req_N=Dg, Cm_thr=Cm_thr)

def trim_stab():
    params = need('params'); D = need('derivatives'); gm = params['geometry']; MAC = gm['wing']['MAC_m']
    L = D['limits']; cfg = CFG['aero']; V0 = cfg['cruise_speed_mps']; m = {}
    hc85 = str(round(cfg['cruise_height_m'] / MAC, 4))
    keys = {'85mm': hc85, 'hc0.2': '0.2', 'hc0.3': '0.3', 'hc0.5': '0.5'}
    for tag, k in keys.items():
        t = D['tables'][k]; SM = -t['Cma'] / t['CLa']                               # stick-fixed static margin (fraction of MAC), tail + GE included
        m[f'static_margin_{tag}'] = round(SM, 4); m[f'np_pct_mac_{tag}'] = round(params['cg']['pct_mac'] + SM * 100, 2)
        tp = trim_point(D, params, V0, k)
        m[f'trim_alpha_deg_{tag}'] = round(tp['alpha_deg'], 2); m[f'trim_de_deg_{tag}'] = round(tp['de_deg'], 2)
    tp = trim_point(D, params, V0, hc85); full = {}
    if D.get('flap'):                                                              # trim with flaps down (CAD split-specific flap derivatives)
        for fd in (10, 20):
            tf = trim_point(D, params, V0, hc85, fd); m[f'trim_de_deg_85mm_flap{fd}'] = round(tf['de_deg'], 2); m[f'trim_alpha_deg_85mm_flap{fd}'] = round(tf['alpha_deg'], 2)
        m['flap_dCL_per_10deg'] = round(D['flap']['CL_df'] * math.radians(10), 4)
    for V in cfg['trim_speeds_mps']:
        t2 = trim_point(D, params, V, hc85); full[str(V)] = t2
    m['trim_de_frac_of_travel_85mm'] = round(abs(tp['de_deg']) / math.degrees(L['DE_MAX']), 3)
    m['trim_alpha_to_stall_deg_85mm'] = round(math.degrees(L['A_STALL_free_rad']) - tp['alpha_deg'], 2)
    m['trim_thrust_req_N_85mm'] = round(tp['T_req_N'], 3)
    m['trim_thrust_margin_85mm'] = round(D['thrust_max_N'][str(V0)] / tp['T_req_N'], 2) if 'thrust_max_N' in D else None
    # full-up elevator reaches which alpha (Cm = 0 with de = -DE_MAX)?  alpha = (-Cm0 - Cm_thr - Cm_de*de)/Cma, de = -DE_MAX
    t = D['tables'][hc85]; a_up = (-t['Cm0'] - tp['Cm_thr'] + view(D, hc85)['ctrl']['Cm_de'] * L['DE_MAX']) / t['Cma']
    m['nose_up_alpha_at_full_up_de_deg'] = round(math.degrees(a_up), 2)
    m['nose_up_alpha_margin_vs_trim_deg'] = round(math.degrees(a_up) - tp['alpha_deg'], 2)
    # control-surface margins (CAD-independent while backend = stub: Cl_da is a flat estimate)
    Dv = view(D, hc85); c = Dv['ctrl']; d = Dv['damp']; V = V0; b = gm['wing']['span_m']
    p_ss = c['Cl_da'] * L['DA_MAX'] / -d['Cl_p'] * (2 * V / b)
    m['roll_rate_ss_full_aileron_dps'] = round(math.degrees(p_ss), 1)
    req = jload(P(CFG['paths']['aero_requirements']), {})
    try:
        need_cl = req['R1_popup_as_flown']['13']['Cl_da_min_at_50pct']
        m['aileron_authority_ratio'] = round(c['Cl_da'] / need_cl, 2); m['aileron_req_Cl_da_50pct'] = round(need_cl, 4)
    except Exception: m['aileron_authority_ratio'] = None
    cnb = Dv['stab']['Cn_b']; m['cn_beta_85mm'] = round(cnb, 4); m['cn_beta_vlm_85mm'] = round(Dv['stab'].get('Cn_b_vlm', cnb), 4); m['cn_beta_used_85mm'] = round(cnb, 4); m['Cl_beta_85mm'] = round(Dv['stab']['Cl_b'], 4); m['CY_beta_85mm'] = round(Dv['stab']['CY_b'], 4); m['laterals_source'] = (params.get('laterals_cfd') or {}).get('source') or 'vlm'   # of-record Cn_b (OpenFOAM sideslip if laterals_cfd present) drives cn_beta_positive; VLM kept as cn_beta_vlm_85mm
    m['rudder_crosswind_beta_deg'] = round(math.degrees(c['Cn_dr'] * L['DR_MAX'] / cnb), 1) if cnb > 0.01 else None      # undefined for an unstable / neutral weathercock
    # ---- takeoff static check (Dyad v4 flag): full-throttle thrust line above the CG gives a nose-DOWN moment on the water; v4 finds no floating equilibrium above ~0.70 throttle
    if 'thrust_max_N' in D and '0.0' in D['thrust_max_N']:
        T0 = D['thrust_max_N']['0.0']; zT = gm['nacelle_axis_z_m'] - params['cg']['z_m']; Mfull = T0 * zT; hs = CFG.get('dyad', {}).get('hydro_pitch_stiffness_Nm_per_rad', {'cad': 16.6, 'dyad_v4': 14.2})
        m.update(takeoff_static_thrust_N=round(T0, 2), takeoff_thrust_line_above_cg_mm=round(zT * 1e3, 1), takeoff_nose_down_moment_Nm=round(Mfull, 3),
                 takeoff_nose_down_deg_cadK=round(math.degrees(Mfull / hs['cad']), 1), takeoff_nose_down_deg_dyadK=round(math.degrees(Mfull / hs['dyad_v4']), 1))
        ed = P(os.path.join(CFG['paths']['dyad_ingest_dir'], 'outputs', 'v4', 'E4_static_attitude_vs_throttle.csv'))
        if os.path.exists(ed):                 # largest |thrust moment| for which the Dyad floating-attitude solution still sits inside the hull-fit range (worst case over its cases)
            import csv as _csv; lim = {}
            for r in _csv.DictReader(open(ed)):
                if r['within_hull_fit'] == 'true': lim[r['case']] = max(lim.get(r['case'], 0.0), abs(float(r['thrust_moment_Nm'])))
            Ml = min(lim.values()); m['takeoff_hullfit_limit_Nm_dyad'] = round(Ml, 3); m['takeoff_moment_over_hullfit_limit'] = round(Mfull / Ml, 2)
    # ---- propulsion: static T/W and hump margin from the thrust tables (propulsion trade, 2026-12-07).  SOC100 = pipeline table; SOC30 = thrust_table_soc30 when given.
    pr = CFG.get('propulsion') or {}
    try:
        import numpy as _np
        def _tab(fn, scale):
            TT = _np.loadtxt(P(fn), delimiter=',', skiprows=1); sel = TT[:, 1] == TT[:, 1].max(); Vv = TT[sel, 0]; o = _np.argsort(Vv)
            return Vv[o], TT[sel, 2][o] * scale, TT[sel, 4][o]
        W_ = params['mass_kg'] * 9.81; Vh = float(pr.get('hump_speed_mps', 4.4)); hd = pr.get('hump_drag_N', {'no_foil': 5.3, 'foil': 2.8})
        for tag, fn in (('soc100', pr.get('thrust_table') or CFG['paths']['thrust_table']), ('soc30', pr.get('thrust_table_soc30'))):
            if not fn: continue
            Vv, Tc, Te = _tab(fn, float(pr.get('contra_scale', 1.23)))
            T0 = float(_np.interp(0.0, Vv, Tc)) + 2 * float(_np.interp(0.0, Vv, Te)); Th_ = float(_np.interp(Vh, Vv, Tc)) + 2 * float(_np.interp(Vh, Vv, Te))
            m[f'static_thrust_total_N_{tag}'] = round(T0, 2); m[f'static_tw_{tag}'] = round(T0 / W_, 3); m[f'tail_static_thrust_N_{tag}'] = round(float(_np.interp(0.0, Vv, Tc)), 2)
            m[f'hump_thrust_N_{tag}'] = round(Th_, 2); m[f'hump_margin_nofoil_{tag}'] = round(Th_ / hd['no_foil'], 2); m[f'hump_margin_foil_{tag}'] = round(Th_ / hd['foil'], 2)
        m['propulsion_candidate'] = pr.get('candidate', 'baseline')
    except Exception as e_: m['propulsion_note'] = f'propulsion metrics skipped: {e_}'
    stage_out('trim_stab', dict(trim_full=full), m)
    print({k: m[k] for k in m if '85mm' in k or 'ratio' in k})

def deriv_sanity():
    params = need('params'); D = need('derivatives'); gm = params['geometry']; MAC = gm['wing']['MAC_m']
    fails, rows = [], []
    def chk(name, val, lo, hi, why):
        ok = (val is not None) and lo <= val <= hi; rows.append((name, val, lo, hi, ok, why))
        if not ok: fails.append(f'{name}={val:.4g} outside [{lo:.4g},{hi:.4g}] ({why})')
    # signs / magnitude windows (standard-aero conventions; same axes as the sim)
    hc85 = str(round(CFG['aero']['cruise_height_m'] / MAC, 4)); t = D['tables'][hc85]; Dv = view(D, hc85); c = Dv['ctrl']; d = Dv['damp']; s = Dv['stab']
    chk('CLa(85mm)', t['CLa'], 3.0, 8.0, 'lift slope per rad, GE raises it above free-air ~4.5')
    chk('Cma(85mm)', t['Cma'], -6.0, -0.1, 'must be negative (statically stable)')
    chk('CL_de', c['CL_de'], 0.2, 1.2, 'elevator lift per rad'); chk('Cm_de', c['Cm_de'], -4.0, -0.5, 'TE-down elevator pitches nose down')
    chk('Cm_q', d['Cm_q'], -60.0, -5.0, 'pitch damping'); chk('Cl_p', d['Cl_p'], -1.0, -0.1, 'roll damping'); chk('Cn_r', d['Cn_r'], -0.5, -0.02, 'yaw damping')
    chk('Cl_b', s['Cl_b'], -0.3, -0.005, 'dihedral effect negative'); chk('CY_b', s['CY_b'], -2.0, -0.1, 'side force negative')
    chk('Cl_da', c['Cl_da'], 0.05, 0.6, 'roll power'); chk('Cn_dr', c['Cn_dr'], 0.01, 0.2, 'rudder yaw (dr + = yaw right)')
    # cross-checks against CAD geometry
    AR = gm['wing']['AR']; LL = 2 * math.pi * AR / (2 + math.sqrt(4 + AR ** 2)); fr = D['free']['CLa'] if D.get('free') else None
    if fr: chk('CLa_free / lifting-line(AR)', fr / LL, 0.7, 1.4, f'CFD free-air slope vs Helmbold LL {LL:.2f}/rad from CAD AR {AR:.2f}')
    arm = D['ref'].get('arm_tail_m')
    if arm: chk('|Cm_de / CL_de| x MAC / tail arm', abs(c['Cm_de'] / c['CL_de']) * MAC / arm, 0.7, 1.4, f'tail arm {arm * 1e3:.0f} mm from CAD x_ac_tail - x_cg')
    chk('tail volume V_H', gm['tail']['S_m2'] * arm / (gm['wing']['S_m2'] * MAC) if arm else None, 0.6, 1.8, 'T-tail volume coefficient from CAD areas')
    chk('fin volume V_V', gm['fin']['S_m2'] * D['ref'].get('arm_fin_m', 0.39) / (gm['wing']['S_m2'] * gm['wing']['span_m']), 0.02, 0.12, 'fin volume from CAD')
    m = {'sanity_fails': len(fails), 'sanity_checks': len(rows)}
    # roll power from CAD aileron geometry (thin-airfoil flap effectiveness, strip integration; lumped 3-D/viscous factor 0.4455 CALIBRATED so the baseline split reproduces the flap-study strip value 0.2103) vs the model's Cl_da
    semi, cr, ct = gm['wing']['semi_m'], gm['wing']['c_root_m'], gm['wing']['c_tip_m']; ya, yb = gm['aileron']['y_in_m'], gm['aileron']['y_out_m']; te = gm['aileron']['chord_m']
    yy = np.linspace(ya, yb, 400); cc = cr + (ct - cr) * yy / semi; E = np.clip(te / cc, 0.01, 0.9); th = np.arccos(2 * E - 1); tau = 1 - (th - np.sin(th)) / math.pi
    cl_da_strip = 2 * 5.655 * 0.4455 * np.trapezoid(tau * cc * yy, yy) / (gm['wing']['S_m2'] * gm['wing']['span_m'])
    m['cl_da_strip_from_cad'] = round(float(cl_da_strip), 4); m['cl_da_model_over_strip'] = round(c['Cl_da'] / float(cl_da_strip), 3)
    for r in rows:
        if r[0] in ('tail volume V_H', 'fin volume V_V'): m['tail_volume_VH' if 'V_H' in r[0] else 'fin_volume_VV'] = round(r[1], 4)
    m['flap_area_ratio_to_wing'] = round(gm['flap']['area_m2'] * 2 / gm['wing']['S_m2'], 4)
    m['aileron_area_ratio_to_wing'] = round(gm['aileron']['area_m2'] * 2 / gm['wing']['S_m2'], 4); m['flap_area_ratio_to_wing'] = round(gm['flap']['area_m2'] * 2 / gm['wing']['S_m2'], 4)
    stage_out('deriv_sanity', dict(rows=[dict(name=r[0], value=r[1], lo=r[2], hi=r[3], ok=bool(r[4]), why=r[5]) for r in rows]), m, notes=fails)
    print(m, fails)

def clearance():
    params = need('params'); gm = params['geometry']; fl = gm['floats']; MAC = gm['wing']['MAC_m']
    zc = params['cg']['z_m']; y = fl['y_m']; zb = abs(fl['zb_m']); m = {}
    def gap(h, phi_deg, pitch_deg=0.0):
        p = math.radians(phi_deg); down = (zc + zb) * math.cos(p) + y * math.sin(p)       # lowest float point below the CG (body-lateral outboard float)
        return (h + zc - down) * 1e3
    h0 = CFG['aero']['cruise_height_m']
    m['float_gap_level_85mm_mm'] = round(gap(h0, 0), 1)
    m['float_gap_bank2.6_85mm_mm'] = round(gap(h0, 2.6), 1)
    lo, hi = 0.0, 60.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if gap(h0, mid) >= 30.0: lo = mid
        else: hi = mid
    m['max_bank_for_30mm_gap_85mm_deg'] = round(lo, 2)
    for hh, tag in ((0.14, '140mm'), (0.18, '180mm'), (0.27, '270mm')):
        lo, hi = 0.0, 80.0
        for _ in range(40):
            mid = (lo + hi) / 2
            if gap(hh, mid) >= 30.0: lo = mid
            else: hi = mid
        m[f'max_bank_for_30mm_gap_{tag}_deg'] = round(lo, 2)
    m['ballast_g'] = params['ballast']['mass_g']; m['ballast_fits_nose_pod'] = bool(params['ballast']['mass_g'] <= 60.0)
    m['cg_pct_mac_error'] = round(params['cg']['pct_mac'] - params['target_cg_pct_mac'], 3)
    stage_out('clearance', {}, m); print(m)

if __name__ == '__main__': {'trim_stab': trim_stab, 'deriv_sanity': deriv_sanity, 'clearance': clearance}[sys.argv[1]]()
