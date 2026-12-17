#!/usr/bin/env python3
"""STAGE b (FAST): aero derivatives -> work/derivatives.json.
BACKEND 'stub' (default): derivative set of the current sim model flight_sw/.../model/snoopy_physics.py (OpenFOAM tables + estimated control/damping terms),
  read by exec'ing its constant block (so edits to that file flow through), with the CG-shift correction the sim itself lacks (Cm about 45 % MAC -> actual CG)
  and tail/fin-arm scaling of the control/damping terms.  Kept only as the comparison baseline (SNOOPY_AERO_BACKEND=stub).
BACKEND 'geom' (default since 2026-12-06): exec of the constants + derivative block of aero.geom_module (snoopy_physics_geom.py) with SNOOPY_PARAMS=work/params.json:
  OpenFOAM tables + CAD-geometry VLM control/damping/stability/flap derivatives scheduled in h/c, split S274 (as-built) or S337..., mass/CG/inertia from the roll-up.
Schema: {'tables': {str(h/c): {CL0,CLa,Cm0,Cma,CD0,k}}   # about the actual CG, per rad
         'free': {...}, 'ctrl': {CL_de,Cm_de,Cl_da,Cn_da,Cn_dr,CY_dr,Cl_dr}, 'damp': {Cm_q,Cl_p,Cn_r,Cl_r,Cn_p}, 'stab': {CY_b,Cn_b,Cl_b},
         'limits': {DE_MAX,DA_MAX,DR_MAX (rad), CLMAX}, 'ref': {...}, 'tags': {name: source-tag}}"""
import os, sys, re, math, csv, json, importlib.util
sys.path.insert(0, os.path.dirname(__file__))
from pcommon import *
import numpy as np

def physics_consts():
    src = open(P(CFG['paths']['physics_model'])).read().split('\n')
    def find(prefix, start=0):
        for i in range(start, len(src)):
            if src[i].startswith(prefix): return i
        raise SystemExit(f'physics model marker not found: {prefix!r} (snoopy_physics.py layout changed; update pipeline/lib/aero.py)')
    i_hdr = find('g = 9.81'); i_hdr_end = find('P_WAND')
    i0 = find("R = {r['case']"); i1 = find('DE_MAX, DA_MAX, DR_MAX'); i2 = find('# ---------------- helpers')
    ns = dict(np=np, math=math, csv=csv, HERE=os.path.dirname(P(CFG['paths']['physics_model'])))
    ns['HERE'] = os.path.dirname(P(CFG['paths']['of_cases'])).rsplit('/data', 1)[0]
    exec('\n'.join(src[i_hdr:i_hdr_end + 1]), ns)        # m, I, S, MAC, b, ZCG, PTS, P_TOF, P_WAND
    exec('\n'.join(src[i0:i2]), ns)                       # tables, coeffs, control + damping derivatives, thrust tables/functions
    return ns

def stub(params):
    ns = physics_consts(); g = params['geometry']; MAC = g['wing']['MAC_m']
    x_ref = g['wing']['x_mac_le_m'] + 0.45 * MAC; x_cg = params['cg']['x_m']; dxc = (x_cg - x_ref) / MAC
    # tail / fin arms: CAD at the reference CG (45 % MAC) vs actual CG
    arm_t0 = g['tail']['x_ac_m'] - x_ref; arm_t = g['tail']['x_ac_m'] - x_cg
    arm_f0 = g['fin']['x_ac_m'] - x_ref; arm_f = g['fin']['x_ac_m'] - x_cg
    rt, rf = arm_t / arm_t0, arm_f / arm_f0
    tabs = {}
    for hc in sorted(set(CFG['aero']['hc_grid'] + [round(CFG['aero']['cruise_height_m'] / MAC, 4)])):
        c = ns['coeffs'](hc)
        tabs[str(hc)] = dict(CL0=c[0], CLa=c[1], Cm0=c[2] + c[0] * dxc, Cma=c[3] + c[1] * dxc, CD0=c[4], k=c[5], Cm0_ref45=c[2], Cma_ref45=c[3])
    F = ns['FREE']; free = dict(CL0=F[0], CLa=F[1], Cm0=F[2] + F[0] * dxc, Cma=F[3] + F[1] * dxc, CD0=F[4], k=F[5])
    ctrl = dict(CL_de=ns['CL_de'], Cm_de=ns['Cm_de'] * rt, Cl_da=ns['Cl_da'], Cn_da=ns['Cn_da'], Cn_dr=ns['Cn_dr'] * rf, CY_dr=ns['CY_dr'], Cl_dr=ns['Cl_dr'])
    damp = dict(Cm_q=ns['Cm_q'] * rt ** 2, Cl_p=ns['Cl_p'], Cn_r=ns['Cn_r'] * rf ** 2, Cl_r=ns['Cl_r'], Cn_p=ns['Cn_p'])
    stab = dict(CY_b=ns['CY_b'], Cn_b=ns['Cn_b'], Cl_b=ns['Cl_b'])
    tags = {'tables': '[CFD] OpenFOAM RANS h/c 0.2/0.3/0.5 + free air (of_cases.csv); Cm/Cma shifted to actual CG: Cm += CL*dxc (the sim itself has no CG term)',
            'ctrl.Cm_de': '[EST->scaled] physics value x tail-arm ratio', 'ctrl.CL_de': '[EST] tail volume', 'ctrl.Cl_da': '[EST] flat textbook value, NOT tied to the 246 mm aileron span (known stub weakness)',
            'ctrl.Cn_dr': '[EST->scaled] x fin-arm ratio', 'damp.Cm_q': '[EST->scaled] x tail-arm^2', 'damp.Cn_r': '[EST->scaled] x fin-arm^2', 'damp.Cl_p,Cl_r,Cn_p': '[EST]',
            'stab': '[EST] not CG-adjusted', 'flaps': 'NOT MODELLED in the stub (known gap; geometry-derived backend adds them)'}
    # ground-effect roll stiffness: Cl_ge = CL*0.21*(kL-kR)/mean(k) (physics model) -> d(Cl)/d(phi) per unit CL, at each h/c
    ge = {}
    for hc in tabs:
        hw = float(hc) * MAC; yR = 0.22 * ns['b']; ph = 0.01
        kL, kR = ns['kge'](max(hw - math.sin(ph) * -yR, 0.02) / MAC), ns['kge'](max(hw - math.sin(ph) * yR, 0.02) / MAC)
        ge[hc] = 0.21 * (kL - kR) / (0.5 * (kL + kR)) / ph
    thr = {str(v): float(ns['thrust'](v, 1.0)) for v in (0.0, 8.0, 10.0, 12.5, 13.0, 15.0)}
    return dict(tables=tabs, ge_roll_per_CL=ge, thrust_max_N=thr, free=free, ctrl=ctrl, damp=damp, stab=stab,
                limits=dict(DE_MAX=ns['DE_MAX'], DA_MAX=ns['DA_MAX'], DR_MAX=ns['DR_MAX'], CLMAX=ns['CLMAX'], A_STALL_free_rad=ns['A_STALL']),
                ref=dict(x_ref45_m=x_ref, dxc=dxc, arm_tail_m=arm_t, arm_tail_ref45_m=arm_t0, arm_fin_m=arm_f, arm_fin_ref45_m=arm_f0),
                sim_model=dict(m=ns['m'], S=ns['S'], MAC=ns['MAC'], b=ns['b'], ZCG=ns['ZCG'], Iyy=float(ns['I'][1, 1]), Ixx=float(ns['I'][0, 0]), Izz=float(ns['I'][2, 2])), tags=tags)

def geom_block(params, params_path=None):
    """Execute the constants + derivative block (everything above '# ---------------- helpers') of the geometry-derived sim model snoopy_physics_geom.py, with
    SNOOPY_PARAMS = work/params.json so mass / CG / inertia / geometry / split come from the CAD roll-up.  The SAME code the SITL runs -> FAST/MEDIUM and HEAVY cannot drift apart."""
    gp = P(CFG['aero']['geom_module']); src = open(gp).read(); k = src.index('# ---------------- helpers')
    env0 = os.environ.get('SNOOPY_PARAMS'); argv0 = sys.argv
    os.environ['SNOOPY_PARAMS'] = params_path or os.path.join(WORK, 'params.json'); sys.argv = [gp]
    try:
        ns = {'__file__': gp, '__name__': 'snoopy_geom_block', 'np': np}
        exec(compile(src[:k], gp, 'exec'), ns)
    finally:
        sys.argv = argv0
        if env0 is None: os.environ.pop('SNOOPY_PARAMS', None)
        else: os.environ['SNOOPY_PARAMS'] = env0
    pr = CFG.get('propulsion') or {}
    if pr.get('thrust_table'):                      # propulsion trade candidate: rebuild the sim's thrust tables from inputs/propulsion/<cand>.csv (same schema, contra_scale from pipeline.json)
        TT = np.loadtxt(P(pr['thrust_table']), delimiter=',', skiprows=1); Vt = np.unique(TT[:, 0]); Th = np.unique(TT[:, 1])
        TC = np.zeros((len(Th), len(Vt))); TE = np.zeros((len(Th), len(Vt)))
        for r_ in TT: TC[np.searchsorted(Th, r_[1]), np.searchsorted(Vt, r_[0])] = r_[2] * float(pr.get('contra_scale', 1.0)); TE[np.searchsorted(Th, r_[1]), np.searchsorted(Vt, r_[0])] = r_[4]
        ns.update(TT=TT, Vt=Vt, Th=Th, TC=TC, TE=TE)
    return ns

def geom(params, params_path=None):
    ns = geom_block(params, params_path); g = params['geometry']; MAC = g['wing']['MAC_m']; cfg = CFG['aero']; V0 = cfg['cruise_speed_mps']
    split = params.get('split', {}).get('name', 'S274')
    if ns['A'].split != split: raise SystemExit(f"split mismatch: params {split} vs model {ns['A'].split}")
    dxc, RT, RF = ns['DXC'], ns['RT'], ns['RF']; x_ref = g['wing']['x_mac_le_m'] + 0.45 * MAC
    q0 = 0.5 * 1.225 * V0 ** 2; CLr = params['mass_kg'] * 9.81 / (q0 * g['wing']['S_m2'])           # trim CL at cruise (for Cn_da 'etkin')
    hc_c = round(cfg['cruise_height_m'] / MAC, 4); tabs = {}; by = {}
    for hc in sorted(set(cfg['hc_grid'] + [hc_c])):
        c = ns['coeffs'](hc)
        tabs[str(hc)] = dict(CL0=c[0], CLa=c[1], Cm0=c[2] + c[0] * dxc, Cma=c[3] + c[1] * dxc, CD0=c[4], k=c[5], Cm0_ref45=c[2], Cma_ref45=c[3])
        D, ks = ns['geom_D'](min(max(hc, 0.2), 2.5), CLr)
        by[str(hc)] = dict(ctrl=dict(CL_de=D['CL_de'], Cm_de=D['Cm_de'], Cl_da=D['Cl_da'], Cn_da=D['Cn_da'], Cn_dr=D['Cn_dr'], CY_dr=D['CY_dr'], Cl_dr=D['Cl_dr']),
                           damp=dict(Cm_q=D['Cm_q'], Cl_p=D['Cl_p'], Cn_r=D['Cn_r'], Cl_r=D['Cl_r'], Cn_p=D['Cn_p'], CY_p=D['CY_p'], CY_r=D['CY_r']),
                           stab=dict(CY_b=D['CY_b'], Cn_b=D['Cn_b'], Cl_b=D['Cl_b'], Cn_b_vlm=D.get('Cn_b_vlm', D['Cn_b']), CY_b_vlm=D.get('CY_b_vlm', D['CY_b']), Cl_b_vlm=D.get('Cl_b_vlm', D['Cl_b'])),
                            flap=dict(CL_df=D['CL_df'], Cm_df=D['Cm_df'], CD_df=D['CD_df']),
                           ge_roll_per_CL=ks[0], ge_yaw_per_CL=ks[1])
    wi = (params.get('overrides') or {}).get('aero_what_if') or {}                       # LABELLED what-if (inputs/overrides.json): replaces a derivative everywhere; the VLM value stays visible as Cn_b_vlm
    F = ns['FREE']; free = dict(CL0=F[0], CLa=F[1], Cm0=F[2] + F[0] * dxc, Cma=F[3] + F[1] * dxc, CD0=F[4], k=F[5])
    cv = by[str(hc_c)]; thr = {str(v): float(ns['thrust'](v, 1.0)) for v in (0.0, 4.4, 8.0, 10.0, 12.5, 13.0, 15.0)}; thr_edf = {str(v): float(2 * ns['thrust_edf'](v, 1.0)) for v in (0.0, 4.4, 8.0, 10.0, 12.5, 13.0, 15.0)}
    tags = {'tables': '[CFD] OpenFOAM RANS h/c 0.2/0.3/0.5 + free air (of_cases.csv); Cm shifted to the actual CG: Cm += CL*dxc',
            'ctrl/damp/stab': f"[VLM] CAD-geometry vortex-lattice derivatives (data/geom_derivs.json), split {split}, scheduled in h/c; tail/fin arm scaled to the actual CG",
            'ctrl.Cl_da': f'[VLM] aileron span from the {split} split (as-built CAD flap/aileron boundary y=273.75 mm for S274)', 'ctrl.Cn_da': f"[EST] Etkin adverse-yaw model (--cn-da {ns['A'].cn_da})",
            'flaps': '[VLM] CL_df, Cm_df, CD_df per rad of flap deflection (split-specific flap span)', 'ge_roll': '[CFD/VLM] nonlinear ground-effect roll spring (roll_ge), linearised',
            'stab.Cn_b': '[VLM] directional stability (raw lattice; no hull/pylon side area)'}
    lat = params.get('laterals_cfd') or {}
    if lat.get('Cn_b') is not None:
        tags['stab.Cn_b'] = f"{lat.get('tag', '[OpenFOAM]')} as-built tail sideslip (13 m/s, h_w 85 mm, alpha 3, one-sided +5 deg; {lat.get('report', 'analysis/sideslip_2026-12-06/REPORT.md')}): Cn_b {float(lat['Cn_b']):+.3f} /rad (band {lat.get('Cn_b_band')}); VLM was {cv['stab'].get('Cn_b_vlm')}"
        tags['stab.CY_b'] = f"{lat.get('tag', '[OpenFOAM]')} CY_b {lat.get('CY_b')} (VLM {cv['stab'].get('CY_b_vlm')}; hull+pylon side force)"
        tags['stab.Cl_b'] = f"{lat.get('tag', '[OpenFOAM]')} Cl_b {lat.get('Cl_b')} (VLM {cv['stab'].get('Cl_b_vlm')})"
        tags['ctrl/damp/stab'] = tags.get('ctrl/damp/stab', '') + '; stab.Cn_b/CY_b/Cl_b replaced by OpenFOAM sideslip of record (VLM kept as *_vlm)'
    if wi:
        tags['what_if'] = f"LABELLED what-if override (not CFD/VLM of record): {wi}"
    return dict(tables=tabs, ge_roll_per_CL={k: v['ge_roll_per_CL'] for k, v in by.items()}, ge_yaw_per_CL={k: v['ge_yaw_per_CL'] for k, v in by.items()}, thrust_max_N=thr, free=free,
                ctrl=cv['ctrl'], damp=cv['damp'], stab=cv['stab'], flap=cv['flap'], by_hc=by, split=split, what_if=wi, thrust_edf_N=thr_edf,
                limits=dict(DE_MAX=ns['DE_MAX'], DA_MAX=ns['DA_MAX'], DR_MAX=ns['DR_MAX'], CLMAX=ns['CLMAX'], A_STALL_free_rad=ns['A_STALL']),
                ref=dict(x_ref45_m=x_ref, dxc=dxc, arm_ratio_tail=RT, arm_ratio_fin=RF, arm_tail_m=g['tail']['x_ac_m'] - params['cg']['x_m'], arm_fin_m=g['fin']['x_ac_m'] - params['cg']['x_m'], XCG_vlm_ref_m=json.load(open(os.path.join(ns['HERE'], 'data/geom_derivs.json')))['consts']['XCG']),
                sim_model=dict(m=ns['m'], S=ns['S'], MAC=ns['MAC'], b=ns['b'], ZCG=ns['ZCG'], Iyy=float(ns['I'][1, 1]), Ixx=float(ns['I'][0, 0]), Izz=float(ns['I'][2, 2])), tags=tags)

def main():
    params = need('params'); be = os.environ.get('SNOOPY_AERO_BACKEND', CFG['aero']['backend'])
    d = {'stub': stub, 'geom': geom}[be](params)
    ns_note = []
    sm = d.get('sim_model')
    if sm:   # stale-constant checks: physics file vs CAD
        g = params['geometry']
        for k, a, b_, tol in (('S', sm['S'], g['wing']['S_m2'], 0.01), ('MAC', sm['MAC'], g['wing']['MAC_m'], 0.01), ('b', sm['b'], g['wing']['span_m'], 0.01)):
            if abs(a / b_ - 1) > tol: ns_note.append(f'sim model {k}={a:.5g} differs from CAD {b_:.5g}')
    st = (d.get('stab') or {}); lat = params.get('laterals_cfd') or {}
    m = {'aero_what_if': json.dumps(d.get('what_if')) if d.get('what_if') else None, 'aero_what_if_active': bool(d.get('what_if')), 'laterals_source': ('what_if' if d.get('what_if') else ('openfoam' if lat.get('Cn_b') is not None else 'vlm')), 'Cn_b': st.get('Cn_b'), 'Cn_b_vlm': st.get('Cn_b_vlm'), 'CY_b': st.get('CY_b'), 'CY_b_vlm': st.get('CY_b_vlm'), 'Cl_b': st.get('Cl_b'), 'Cl_b_vlm': st.get('Cl_b_vlm'), 'aero_backend': be, 'sim_const_mismatch': len(ns_note), 'sim_mass_vs_cad_pct': round((sm['m'] / params['mass_kg'] - 1) * 100, 2) if sm else None,
         'sim_Iyy_vs_cad_pct': round((sm['Iyy'] / params['inertia']['Iyy'] - 1) * 100, 2) if sm else None, 'dxc_cg_vs_45pct_mac': round(d['ref'].get('dxc', 0), 4) if d.get('ref') else None, 'split': d.get('split')}
    if d.get('flap'): m.update(flap_CL_df_per_rad=round(d['flap']['CL_df'], 4), flap_Cm_df_per_rad=round(d['flap']['Cm_df'], 4), flap_CD_df_per_rad=round(d['flap']['CD_df'], 4))
    stage_out('derivatives', d, m, notes=ns_note + ([f"WHAT-IF ACTIVE (not a CAD/VLM result): {d.get('what_if')}"] if d.get('what_if') else []) + (['backend=stub: control derivatives are lumped estimates; flaps not modelled'] if be == 'stub' else [f"backend=geom: CAD-geometry VLM control/damping derivatives, split {d.get('split')}"]))
    print(m)
if __name__ == '__main__': main()
