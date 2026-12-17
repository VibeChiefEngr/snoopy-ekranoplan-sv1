"""Geometry-derived 6-DOF derivative set for Snoopy v6.6 (CAD geometry -> VLM + standard-method corrections).
Writes outputs/geom_derivs.json (tables vs h/c and vs split), outputs/geom_derivs_raw.csv, outputs/old_vs_new.csv/.md.
Every number is tagged: [CAD] measured from CAD, [VLM] computed here (Katz&Plotkin horseshoe VLM, image method for GE, validated
against AeroSandbox VLM), [OF] OpenFOAM table cross-check, [DATCOM]/[Etkin]/[Munk] standard method, [ASSUMED]."""
import json, math, numpy as np
from aircraft import *
HC = [0.2, 0.3, 0.35, 0.5, 1.0, None]           # None = free air
SPLITS = {'S274': 0.27375, 'S310': 0.310, 'S337': 0.337, 'S370': 0.370, 'S400': 0.400, 'FLAPERON': Y_F0 + 1e-4}
# ---- corrections (all tagged) ----
K_CAL = 0.91        # [DERIVED] OF/VLM whole-aircraft CL_alpha (mean of 4 heights 1.07,1.10,1.17,1.06 -> 1/1.10): lifting-surface viscous reduction, applied to rate derivatives
ETA_D = 0.8         # [ASSUMED, DATCOM large-deflection flap effectiveness ratio]: applied to every control derivative
KFIN = 1.45         # [ASSUMED, DATCOM T-tail endplate: A_v,eff = 1.6 A_v -> fin lift-slope x ~1.45]: applied to fin component (stability and rudder)
KI_HULL = 1.0       # [ASSUMED] DATCOM wing-body interference factor for CY_beta,body
KN_MUNK = 0.9       # [ASSUMED] Munk factor (k2-k1) for fineness ~10 prolate body, 0.9..0.95
K_ADV = -0.075      # [ASSUMED, Etkin] Cn_da = 2 K CL Cl_da (adverse yaw), range -0.05..-0.10
G_ = json.load(open(f'{HERE}/../outputs/cad_geometry.json'))
VOL = G_['hull_vol_mm3'] * 1e-9; A0 = 0.0100        # hull volume [CAD] and cross-section at x0 [CAD, A(x0)~max 0.0108]
def hull():
    cyb = -2 * KI_HULL * A0 / S
    cnb = -2 * KN_MUNK * VOL / (S * Bm)
    return dict(CY_b=cyb, Cn_b=cnb)

def per_comp_diff(mk, h, **kw):
    tp, pp = mk(+h); tm, pm = mk(-h)
    return (tp - tm) / (2 * h), {k: (pp[k] - pm[k]) / (2 * h) for k in pp}

def raw(m):
    """returns dict name -> (total, per-comp dict of 6-vectors [CL CD CY Cl Cm Cn])"""
    out = {}
    h = math.radians(1.0)
    out['a'] = per_comp_diff(lambda s: m.coef(alpha=m.a0 + s), h)
    out['b'] = per_comp_diff(lambda s: m.coef(beta=s), h)
    out['p'] = per_comp_diff(lambda s: m.coef(p=s), 0.02)
    out['q'] = per_comp_diff(lambda s: m.coef(qr=s), 0.02)
    out['r'] = per_comp_diff(lambda s: m.coef(r=s), 0.02)
    def ctl(tags):
        hd = 2.0
        f = lambda s: m.coef(defl={t: s * sg for t, sg in tags.items()})
        return per_comp_diff(f, math.radians(hd) * 0 + hd) if False else per_comp_diff_deg(f, hd)
    out['de'] = ctl({'elev': 1}); out['da'] = ctl({'ail_R': -1, 'ail_L': +1}); out['df'] = ctl({'flap': 1}); out['dr'] = ctl({'rud': 1})
    out['dfail'] = ctl({'ail_R': 1, 'ail_L': 1})
    return out
def per_comp_diff_deg(f, hd):
    tp, pp = f(+hd); tm, pm = f(-hd); r = 1 / (2 * math.radians(hd))
    return (tp - tm) * r, {k: (pp[k] - pm[k]) * r for k in pp}

def combine(R, cl0=None):
    """apply component factors and add hull; returns the final derivative dict (corrected) and raw dict"""
    def tot(key, idx, fin=KFIN, rate=False):
        t, pc = R[key]
        v = sum((fin if c == 'fin' else 1.0) * pc[c][idx] for c in pc)
        return v
    D = {}; RAW = {}
    for nm, key, idx in [('CL_a', 'a', 0), ('Cm_a', 'a', 4), ('CD_a', 'a', 1), ('CY_b', 'b', 2), ('Cl_b', 'b', 3), ('Cn_b', 'b', 5),
                         ('Cl_p', 'p', 3), ('Cn_p', 'p', 5), ('CY_p', 'p', 2), ('Cm_q', 'q', 4), ('CL_q', 'q', 0),
                         ('Cn_r', 'r', 5), ('Cl_r', 'r', 3), ('CY_r', 'r', 2),
                         ('CL_de', 'de', 0), ('Cm_de', 'de', 4), ('Cl_da', 'da', 3), ('Cn_da', 'da', 5), ('CY_da', 'da', 2),
                         ('CL_df', 'df', 0), ('Cm_df', 'df', 4), ('CD_df', 'df', 1), ('CY_dr', 'dr', 2), ('Cn_dr', 'dr', 5), ('Cl_dr', 'dr', 3),
                         ('CL_dfail', 'dfail', 0), ('Cm_dfail', 'dfail', 4), ('CD_dfail', 'dfail', 1)]:
        RAW[nm] = R[key][0][idx]
        fin = KFIN if key in ('b', 'p', 'r', 'dr') else 1.0
        D[nm] = tot(key, idx, fin)
    # rudder sign: lattice deflection about +z (down) rotates TE to starboard-> positive deflection = yaw LEFT; flip so dr>0 = yaw right
    for k in ('CY_dr', 'Cn_dr', 'Cl_dr'): D[k] = -D[k]; RAW[k] = -RAW[k]
    # factors
    for k in ('Cl_p', 'Cn_p', 'Cm_q', 'Cn_r', 'Cl_r', 'CL_q', 'CY_p', 'CY_r'): D[k] *= K_CAL
    for k in D:
        if k.endswith(('_de', '_da', '_df', '_dr', '_dfail')): D[k] *= ETA_D
    hh = hull(); D['CY_b'] += hh['CY_b']; D['Cn_b'] += hh['Cn_b']
    D['hull_CY_b'] = hh['CY_b']; D['hull_Cn_b'] = hh['Cn_b']
    return D, RAW

def main():
    res = {'hc': [], 'free': None}; table = {}
    # whole derivative set at S274 vs hc
    for hc in HC:
        m = Model(hc=hc, y_b=SPLITS['S274'])
        R = raw(m); D, RAW = combine(R)
        D['CL_trim_vlm'] = m.coef()[0][0]; gg = gust_roll(m, 1.0, +1); D['gust_Cl_per_mps'] = gg[3]; D['gust_dCL_per_mps'] = gg[0]; D['gust_dCm_per_mps'] = gg[4]
        if hc is not None:
            D['roll_spring'] = float(roll_spring(hc, m=m)[3]); D['roll_spring_dCn'] = float(roll_spring(hc, m=m)[5]); D['alpha_trim_deg'] = math.degrees(m.a0)
        else: D['roll_spring'] = 0.0
        table['free' if hc is None else str(hc)] = dict(D=D, RAW=RAW)
        print('hc', hc, {k: round(v, 4) for k, v in D.items() if k in ('CL_a', 'Cm_a', 'Cl_da', 'CL_de', 'Cm_de', 'Cn_b', 'CY_b', 'Cl_p', 'Cn_r', 'roll_spring')}, flush=True)
    # per split controls at hc 0.35 / 0.3 / free
    sp = {}
    for nm, yb in SPLITS.items():
        sp[nm] = {}
        for hc in (0.3, 0.35, None):
            m = Model(hc=hc, y_b=yb)
            R = raw(m); D, RAW = combine(R)
            sp[nm]['free' if hc is None else str(hc)] = {k: D[k] for k in ('Cl_da', 'Cn_da', 'CY_da', 'CL_df', 'Cm_df', 'CD_df', 'CL_dfail', 'Cm_dfail', 'CD_dfail')}
            sp[nm]['free' if hc is None else str(hc)]['RAW_Cl_da'] = RAW['Cl_da']; sp[nm]['free' if hc is None else str(hc)]['RAW_CL_df'] = RAW['CL_df']
        print(nm, {k: round(v, 4) for k, v in sp[nm]['0.35'].items()}, flush=True)
    json.dump(dict(consts=dict(K_CAL=K_CAL, ETA_D=ETA_D, KFIN=KFIN, KI_HULL=KI_HULL, KN_MUNK=KN_MUNK, K_ADV=K_ADV, VOL=VOL, A0=A0, XCG=XCG, ZCG=ZCG),
                   table=table, splits=sp, HC=[h if h is not None else 99 for h in HC]), open(f'{HERE}/../outputs/geom_derivs.json', 'w'), indent=1)
if __name__ == '__main__': main()
