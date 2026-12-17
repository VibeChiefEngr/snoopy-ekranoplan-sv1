#!/usr/bin/env python3
"""MEDIUM tier python analyses (seconds-scale numerics, run on the box; the Julia takeoff cases run on a mini):
  linmodes : linear longitudinal (u, w, q, theta, h  -> short period + ground-effect height/phugoid) and lateral (beta, p, r, phi) modes vs h/c
  quickturn: reduced-order 180-degree turn model (coordinated point-mass + first-order roll + float-gap geometry) for the 5 SITL scenarios, NO SITL.
             NOT a 6-DOF: it is a fast regression proxy for width / time / load / aileron use / float gap; the heavy tier flies the real thing."""
import os, sys, math, json
sys.path.insert(0, os.path.dirname(__file__))
from pcommon import *
import numpy as np
from fast import trim_point, RHO, G

def modal(ev):
    out = []
    for e in ev:
        if e.imag > 1e-9:
            wn = abs(e); out.append(dict(kind='osc', wn=wn, zeta=-e.real / wn, sigma=e.real, period=2 * math.pi / e.imag))
        elif abs(e.imag) <= 1e-9: out.append(dict(kind='real', sigma=e.real, tau=(-1 / e.real if e.real < 0 else None), t2=(math.log(2) / e.real if e.real > 0 else None)))
    return out

def linmodes():
    params = need('params'); D = need('derivatives'); gm = params['geometry']; S, MAC, b = gm['wing']['S_m2'], gm['wing']['MAC_m'], gm['wing']['span_m']
    m_, I = params['mass_kg'], params['inertia']; V = CFG['aero']['cruise_speed_mps']; q = 0.5 * RHO * V * V
    keys = sorted(D['tables'], key=float); res = {}; M = {}
    for ki, k in enumerate(keys):
        t = D['tables'][k]; hc = float(k); tp = trim_point(D, params, V, k); CL, CD0t = tp['CL'], tp['CD']
        # finite-difference ground-effect gradients d/dh from neighbouring tables (per metre of wing height)
        j = max(0, min(len(keys) - 2, ki)); ta, tb = D['tables'][keys[j]], D['tables'][keys[j + 1]]; dh = (float(keys[j + 1]) - float(keys[j])) * MAC
        al = tp['alpha_deg'] * math.pi / 180; CLf = lambda T: T['CL0'] + T['CLa'] * al
        dCLdh = (CLf(tb) - CLf(ta)) / dh; dCmdh = ((tb['Cm0'] + tb['Cma'] * al) - (ta['Cm0'] + ta['Cma'] * al)) / dh
        dCDdh = ((tb['CD0'] + tb['k'] * CLf(tb) ** 2) - (ta['CD0'] + ta['k'] * CLf(ta) ** 2)) / dh
        qSm = q * S / m_; Iy = I['Iyy']; Dk0 = view(D, k)
        dCDda = 2 * t['k'] * CL * t['CLa']
        # state x = [u, w, q, theta, h]; fixed throttle (thrust-speed slope 0, conservative) ; w = V*alpha
        Xu = -2 * tp['CD'] * qSm / V; Xw = qSm / V * (CL - dCDda); Xh = -qSm * dCDdh
        Zu = -2 * CL * qSm / V; Zw = -qSm / V * (t['CLa'] + tp['CD']); Zh = -qSm * dCLdh
        Mw = q * S * MAC * t['Cma'] / (Iy * V); Mq = q * S * MAC * MAC * Dk0['damp']['Cm_q'] / (2 * V * Iy); Mh = q * S * MAC * dCmdh / Iy
        A = np.array([[Xu, Xw, 0, -G, Xh], [Zu, Zw, V, 0, Zh], [0, Mw, Mq, 0, Mh], [0, 0, 1, 0, 0], [0, -1, 0, V, 0]])
        evl = np.linalg.eigvals(A); lm = modal(evl)
        osc = sorted([x for x in lm if x['kind'] == 'osc'], key=lambda x: -x['wn'])
        sp = osc[0] if osc else None; slow = osc[1] if len(osc) > 1 else None
        # lateral: x = [beta, p, r, phi]
        Dk = view(D, k); st, cl, dm = Dk['stab'], Dk['ctrl'], Dk['damp']; ph = b / (2 * V); Ixz = I['Ixz']
        Ymat = np.array([[I['Ixx'], -Ixz], [-Ixz, I['Izz']]]); invI = np.linalg.inv(Ymat); qSb = q * S * b
        Clphi = D['ge_roll_per_CL'][k] * CL if 'ge_roll_per_CL' in D else 0.0
        Lrow = np.array([qSb * st['Cl_b'], qSb * dm['Cl_p'] * ph, qSb * dm['Cl_r'] * ph, qSb * Clphi]); Nrow = np.array([qSb * st['Cn_b'], qSb * dm['Cn_p'] * ph, qSb * dm['Cn_r'] * ph, qSb * (Dk.get('ge_yaw_cur') or 0.0) * CL])
        pr = invI @ np.vstack([Lrow, Nrow])      # rows: pdot, rdot over [beta, p, r, phi]
        Yb = q * S * st['CY_b'] / (m_ * V)
        Al = np.array([[Yb, 0, -1, G / V], pr[0], pr[1], [0, 1, 0, 0]])
        el = modal(np.linalg.eigvals(Al)); oscl = sorted([x for x in el if x['kind'] == 'osc'], key=lambda x: x['zeta'])
        dr = oscl[0] if oscl else None; other = oscl[1] if len(oscl) > 1 else None          # lowest-damped lateral pair = Dutch roll (yaw/sideslip-roll coupled); ground-effect roll stiffness turns the roll mode into a 2nd pair
        real = sorted([x for x in el if x['kind'] == 'real'], key=lambda x: x['sigma'])
        roll = real[0] if real else None; spiral = real[-1] if len(real) > 1 else None
        key = k.replace('.', 'p')
        M.update({f'sp_zeta_hc{key}': round(sp['zeta'], 3) if sp else None, f'sp_wn_hc{key}': round(sp['wn'], 2) if sp else None,
                  f'height_mode_zeta_hc{key}': round(slow['zeta'], 3) if slow else None, f'height_mode_wn_hc{key}': round(slow['wn'], 3) if slow else None,
                  f'dutch_zeta_hc{key}': round(dr['zeta'], 3) if dr else None, f'dutch_wn_hc{key}': round(dr['wn'], 2) if dr else None,
                  f'lat_pair2_zeta_hc{key}': round(other['zeta'], 3) if other else None, f'lat_pair2_wn_hc{key}': round(other['wn'], 2) if other else None,
                  f'lat_real_roots_hc{key}': len(real)})
        res[k] = dict(long_eigs=[str(complex(e)) for e in evl], lat_eigs=[str(complex(e)) for e in np.linalg.eigvals(Al)], long_modes=lm, lat_modes=el, hc=hc)
        M[f'max_re_long_hc{key}'] = round(float(evl.real.max()), 3)
    M['worst_sp_zeta'] = float(min(v for kk, v in M.items() if kk.startswith('sp_zeta') and v is not None))
    M['worst_dutch_zeta'] = float(min(v for kk, v in M.items() if kk.startswith('dutch_zeta') and v is not None))
    M['n_unstable_long_modes'] = int(sum(1 for r in res.values() for x in r['long_modes'] if x['sigma'] > 1e-6))
    M['n_unstable_lat_modes'] = int(sum(1 for r in res.values() for x in r['lat_modes'] if x['sigma'] > 1e-6))
    M['height_mode_zeta_min_hc>=0.3'] = min(v for kk, v in M.items() if kk.startswith('height_mode_zeta') and v is not None and float(kk.split('hc')[1].replace('p', '.')) >= 0.3)
    stage_out('linmodes', dict(modes=res, note='lateral modes use the stub damping/stability derivatives; fixed-throttle longitudinal'), M); print({k: v for k, v in M.items() if 'hc0p35' in k or k.startswith('worst')})

# --- quick turn --------------------------------------------------------------------------------------------------------------------------------------
SCEN = {  # run: (target bank deg, nominal turn height m, rudder-assist yaw-rate boost deg/s, label)
    'tsc1_lazy': (2.6, 0.085, 0.0, 'lazy 2.6 deg @ 85 mm'), 'tsc2_g5': (5.0, 0.14, 0.0, 'gentle 5 deg @ 140 mm'), 'tsc3_g10r': (10.0, 0.18, 3.0, 'gentle 10 deg @ 180 mm + rudder assist'),
    'tsc4_g20': (20.0, 0.27, 0.0, 'gentle 20 deg @ 270 mm'), 'tsc5_pop45': (45.0, 0.80, 0.0, 'pop-up 45 deg @ 0.8 m')}
def quickturn():
    params = need('params'); D = need('derivatives'); gm = params['geometry']; MAC, b, S = gm['wing']['MAC_m'], gm['wing']['span_m'], gm['wing']['S_m2']; L = D['limits']
    fl = gm['floats']; zc = params['cg']['z_m']; V = 13.1; q = 0.5 * RHO * V * V; m_ = params['mass_kg']
    Dv = view(D, str(round(CFG['aero']['cruise_height_m'] / MAC, 4))); c = Dv['ctrl']; d = Dv['damp']; p_ss = c['Cl_da'] * L['DA_MAX'] / -d['Cl_p'] * (2 * V / b)     # full-aileron steady roll rate rad/s
    base = jload(P(CFG['paths']['turn_baseline_metrics']), {}); out = {}; M = {}
    sag = {'tsc1_lazy': 0.047, 'tsc2_g5': 0.0, 'tsc3_g10r': 0.0, 'tsc4_g20': 0.0, 'tsc5_pop45': 0.0}     # empirical height-loop sag/peak offsets are NOT modelled; see 'gap_ref' for the SITL value
    for run, (phi_d, h, rsk, lab) in SCEN.items():
        phi = math.radians(phi_d); dt = 0.01; psi = 0.0; ph_ = 0.0; t = 0.0; x = y = 0.0; ymin = ymax = 0.0; Imax = 0.0; da_pk = 0.0
        tau_roll = 1.0 / (-d['Cl_p'] * 0 + 1.0)  # placeholder (rate-limited roll below)
        while psi < math.radians(175) and t < 400:
            err = phi - ph_; p = max(-0.5 * p_ss, min(0.5 * p_ss, 2.0 * err))      # bank loop: rate limited to 50 % of full-aileron roll rate (gentle commanded roll-in)
            ph_ += p * dt; da = abs(p) * (-d['Cl_p']) * (b / (2 * V)) / c['Cl_da']; da_pk = max(da_pk, da)
            rate = G * math.tan(ph_) / V + math.radians(rsk) * (1 if ph_ > 0.5 * phi else 0)
            psi += rate * dt; x += V * math.cos(psi) * dt; y += V * math.sin(psi) * dt; t += dt; ymax = max(ymax, y)
        n = 1 / math.cos(phi); CLt = n * (params['mass_kg'] * G) / (q * S); tp = D['tables'][min(D['tables'], key=lambda k: abs(float(k) * MAC - h))]
        Dt = q * S * (tp['CD0'] + tp['k'] * CLt ** 2); Tmax = D['thrust_max_N'].get('13.0', 6.5) if 'thrust_max_N' in D else 6.5
        p_ = phi; down = (zc + abs(fl['zb_m'])) * math.cos(p_) + fl['y_m'] * math.sin(p_); gap = (h + zc - down) * 1e3
        r = dict(label=lab, width_m=round(ymax, 1), t180_s=round(t, 1), load_factor=round(n, 3), aileron_peak_deg=round(math.degrees(da_pk), 2), aileron_frac_of_travel=round(da_pk / L['DA_MAX'], 3),
                 float_gap_at_nominal_mm=round(gap, 1), thrust_margin=round(Tmax / Dt, 2), CL_turn=round(CLt, 3), CL_over_CLmax=round(CLt / L['CLMAX'], 3))
        ref = base.get(run)
        if ref: r.update(sitl_ref_width_m=ref['width_m'], sitl_ref_t180_s=ref['t_180_s'], sitl_ref_gap_mm=ref['min_float_gap_mm'], width_over_ref=round(ymax / ref['width_m'], 3))
        out[run] = r; k = run.split('_')[0]
        M.update({f'qt_{k}_width_m': r['width_m'], f'qt_{k}_t180_s': r['t180_s'], f'qt_{k}_gap_mm': r['float_gap_at_nominal_mm'], f'qt_{k}_ail_deg': r['aileron_peak_deg']})
        if ref: M[f'qt_{k}_width_over_ref'] = r['width_over_ref']
    M['qt_min_gap_mm'] = min(v for kk, v in M.items() if kk.endswith('_gap_mm')); M['qt_max_ail_frac'] = max(v['aileron_frac_of_travel'] for v in out.values())
    M['qt_min_thrust_margin'] = min(v['thrust_margin'] for v in out.values()); M['qt_max_CL_over_CLmax'] = max(v['CL_over_CLmax'] for v in out.values())
    stage_out('quickturn', dict(scenarios=out), M, notes=['reduced-order kinematic turn (not 6-DOF); compare with SITL widths only as a regression proxy']); print(json.dumps(out, indent=0)[:1800])

# ------------------------------------------------------------------------------------------------ Dyad v4 longitudinal cross-check
def _hp_mode(A):
    """height-pitch pair of the 5-state longitudinal matrix: the complex pair that is NOT the short period (largest |lambda|); returns (wn, zeta, max Re over all eigenvalues, all modes)"""
    ev = np.linalg.eigvals(A); lm = [x for x in modal(ev) if x['kind'] == 'osc']; lm.sort(key=lambda x: -x['wn'])
    hp = lm[1] if len(lm) > 1 else None
    return (hp['wn'], hp['zeta']) if hp else (None, None), float(max(ev.real)), lm

def dyad_xcheck():
    """Compare the pipeline's linear longitudinal model with the Dyad v4 model (the owner's runs, mirrored by lib/dyad_sync.py).  Like-for-like: our model is rebuilt at the Dyad case mass / CG (v3 case 1.534 kg, CG 47.6 % MAC),
    V = 10 / 12 m/s and the Dyad heights; then at the v6.6 as-built mass/CG.  Differences to expect: Dyad uses a lifting-line + K_ge ground-effect fit with downwash lag, we use the OpenFOAM tables + finite-difference gradients."""
    import csv, copy, aero, plant
    params = need('params'); gm = params['geometry']; MAC = gm['wing']['MAC_m']; x_le = gm['wing']['x_mac_le_m']
    d4 = os.path.join(P(CFG['paths']['dyad_ingest_dir']), 'outputs', 'v4'); e1 = os.path.join(d4, 'E1_eigen_check.csv'); e2 = os.path.join(d4, 'E2_sweep.csv')
    if not os.path.exists(e1): stage_out('dyad_xcheck', {}, {}, status='skipped', notes=['Dyad v4 outputs not mirrored (analysis/dyad_ingest_*/outputs/v4)']); return
    tmp = os.path.join(WORK, 'xcheck_params.json')
    def at(mass, cgpct, V, hckey, tag=None):
        P_ = copy.deepcopy(params); P_['mass_kg'] = mass; sc = mass / params['mass_kg']; P_['inertia'] = {k: v * sc for k, v in params['inertia'].items()}
        P_['cg']['x_m'] = x_le + cgpct / 100 * MAC; P_['cg']['pct_mac'] = cgpct; jdump(P_, tmp)
        D = aero.geom(P_, tmp); D = view(D, hckey); pl = plant.long_lat(D, P_, V, hckey); A = np.array(pl['A_long']).reshape(5, 5)
        t = D['tables'][hckey]; return dict(A=A, SM=-t['Cma'] / t['CLa'], np_pct=cgpct - 100 * t['Cma'] / t['CLa'], D=D)
    rows = []; m = {}; nearest = lambda hc: min(['0.2', '0.3', '0.5'], key=lambda k: abs(float(k) - hc))
    for r in csv.DictReader(open(e1)):
        if not r['case'].startswith('v3 case'): continue
        V, hc = float(r['V']), float(r['h_over_c']); k = nearest(hc); o = at(1.534, 47.6, V, k); (wn, ze), mre, _ = _hp_mode(o['A'])
        dw, dz, dre = float(r['wn_height_rad_s']), float(r['zeta_height']), float(r['max_re_per_s'])
        rows.append(dict(V=V, h_m=float(r['h_m']), dyad_hc=hc, our_hc=float(k), wn_ours=wn, wn_dyad=dw, zeta_ours=ze, zeta_dyad=dz, maxre_ours=mre, maxre_dyad=dre, np_ours=o['np_pct'], np_dyad=100 * float(r['x_np_MAC']), sm_ours=o['SM'], sm_dyad=float(r['SM_MAC'])))
    for r in rows:
        r['wn_diff_pct'] = round(100 * (r['wn_ours'] / r['wn_dyad'] - 1), 1) if r['wn_ours'] else None
    nom = next(r for r in rows if r['V'] == 10.0 and abs(r['h_m'] - 0.05) < 1e-6)
    m.update(dx_case='v3 1.534 kg CG 47.6% V10 h0.05', dx_hp_wn_ours=round(nom['wn_ours'], 2), dx_hp_wn_dyad=round(nom['wn_dyad'], 2), dx_hp_wn_diff_pct=nom['wn_diff_pct'],
             dx_hp_zeta_ours=round(nom['zeta_ours'], 3), dx_hp_zeta_dyad=round(nom['zeta_dyad'], 3), dx_hp_zeta_diff=round(nom['zeta_ours'] - nom['zeta_dyad'], 3),
             dx_maxre_ours=round(nom['maxre_ours'], 3), dx_maxre_dyad=round(nom['maxre_dyad'], 3), dx_np_ours_pct_mac=round(nom['np_ours'], 1), dx_np_dyad_pct_mac=round(nom['np_dyad'], 1),
             dx_np_diff_pct_mac=round(nom['np_ours'] - nom['np_dyad'], 1), dx_sm_ours=round(nom['sm_ours'], 3), dx_sm_dyad=round(nom['sm_dyad'], 3))
    m['dx_hp_wn_absdiff_pct_max'] = round(max(abs(r['wn_diff_pct']) for r in rows if r['wn_diff_pct'] is not None), 1)
    m['dx_all_stable_ours'] = bool(all(r['maxre_ours'] < 0 for r in rows)); m['dx_all_stable_dyad'] = bool(all(r['maxre_dyad'] < 0 for r in rows))
    # E2: CG at which the height-pitch mode loses damping at low h/c (Dyad: 54-55 % MAC at h/c <= 0.35, 10 m/s, v3 mass)
    cg_crit = {}
    for k in ('0.2', '0.3'):
        crit = None
        for cg in np.arange(40.0, 70.01, 1.0):
            o = at(1.534, float(cg), 10.0, k); (_, _), mre, lm = _hp_mode(o['A'])
            if mre > 0: crit = float(cg); break
        cg_crit[k] = crit
    m['dx_cg_unstable_onset_hc0p2_ours'] = cg_crit['0.2']; m['dx_cg_unstable_onset_hc0p3_ours'] = cg_crit['0.3']; m['dx_cg_unstable_onset_dyad'] = 54.0
    m['dx_cg_onset_margin_vs_limit'] = (min(v for v in cg_crit.values() if v is not None) - 54.0) if any(v is not None for v in cg_crit.values()) else None
    # v6.6 as built (mass / CG of this run)
    o = at(params['mass_kg'], params['cg']['pct_mac'], 10.0, '0.2'); (w6, z6), mre6, _ = _hp_mode(o['A']); m['dx_v66_hp_wn_V10_hc0p2'] = round(w6, 2) if w6 else None; m['dx_v66_hp_zeta_V10_hc0p2'] = round(z6, 3) if z6 else None
    # out-of-ground-effect phugoid (Dyad: unstable at h/c >= 0.85 at every CG; the pop-up passes through there): free-air tables, no GE gradients
    D = aero.geom(params, os.path.join(WORK, 'params.json')); fr = D['free']; V = 13.0; q = 0.5 * RHO * V * V; S = gm['wing']['S_m2']; mm = params['mass_kg']; Iy = params['inertia']['Iyy']
    CL = mm * G / (q * S); CD = fr['CD0'] + fr['k'] * CL ** 2; al = (CL - fr['CL0']) / fr['CLa']; qSm = q * S / mm
    Dv = view(D, str(round(CFG['aero']['cruise_height_m'] / MAC, 4))); CLde, Cmde, Cmq = Dv['ctrl']['CL_de'], Dv['ctrl']['Cm_de'], Dv['damp']['Cm_q']
    Xu = -2 * CD * qSm / V; Xw = qSm / V * (CL - 2 * fr['k'] * CL * fr['CLa']); Zu = -2 * CL * qSm / V; Zw = -qSm / V * (fr['CLa'] + CD)
    Mw = q * S * MAC * fr['Cma'] / (Iy * V); Mq = q * S * MAC * MAC * Cmq / (2 * V * Iy)
    A = np.array([[Xu, Xw, 0, -G, 0], [Zu, Zw, V, 0, 0], [0, Mw, Mq, 0, 0], [0, 0, 1, 0, 0], [0, -1, 0, V, 0]]); ev = np.linalg.eigvals(A); lm = [x for x in modal(ev) if x['kind'] == 'osc']; lm.sort(key=lambda x: -x['wn'])
    ph = lm[1] if len(lm) > 1 else None
    m['dx_oge_phugoid_zeta_ours'] = round(ph['zeta'], 3) if ph else None; m['dx_oge_phugoid_wn_ours'] = round(ph['wn'], 3) if ph else None; m['dx_oge_max_re_ours'] = round(float(max(ev.real)), 4)
    notes = ['Cross-check vs Dyad v4 (the owner\'s runs): ours rebuilt at the Dyad v3-case mass/CG (1.534 kg, CG 47.6 %); v6.6 is 1.776 kg / CG 45 %. Differences: Dyad = lifting-line + K_ge fit with downwash lag and hull/float hydrostatics; ours = OpenFOAM tables with finite-difference ground-effect gradients and no hydrostatic terms.',
             f"Height-pitch mode: ours {m['dx_hp_wn_ours']} rad/s zeta {m['dx_hp_zeta_ours']} vs Dyad {m['dx_hp_wn_dyad']} rad/s zeta {m['dx_hp_zeta_dyad']} (nominal point). Neutral point ours {m['dx_np_ours_pct_mac']} % vs Dyad {m['dx_np_dyad_pct_mac']} % MAC.",
             'Out-of-GE phugoid: Dyad finds it UNSTABLE at h/c >= 0.85 at every CG (ground effect faded, Irodov margin 0.01-0.08 MAC): the 45 deg pop-up (to ~0.8-1 m, h/c ~3-4) needs pitch/speed hold above h/c 0.85. Our free-air model has the classical (stable) phugoid and no GE gradient there, so it cannot confirm this; keep the pitch/speed hold active through the pop-up.']
    stage_out('dyad_xcheck', dict(rows=rows, cg_onset=cg_crit), m, notes=notes); print(json.dumps(m, indent=0)[:1500])

if __name__ == '__main__': {'linmodes': linmodes, 'quickturn': quickturn, 'dyad_xcheck': dyad_xcheck}[sys.argv[1]]()
