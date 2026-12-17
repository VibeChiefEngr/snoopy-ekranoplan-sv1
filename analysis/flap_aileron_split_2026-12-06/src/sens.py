"""One-at-a-time sensitivity of the MINIMUM AILERON SPAN (max break station y_b) to every assumption.  Writes outputs/sensitivity_aileron.csv."""
import json, csv, math
from requirements import *
NOM = dict(eta0=0.8, clp=1.0, ixx=1.0, travel=0.5, ge_spring=1.0, w=1.0, phi=3.0, block=1.0, Vg=10.0, Vp=13.0, tscale=1.0)
def need(o):
    """returns (R1 min Cl_da, R2 min Cl_da, binding y_b,max, binding name)"""
    clp = Clp_wing(None) * o['clp']
    pk1 = peak_demand(1.0, o['Vp'], tscale=o['tscale'], Clp=clp, ge_scale=o['ge_spring'], Ixx=IXX * o['ixx'])   # deg per (Cl_da=1)
    d2, _, _ = gust_hold(1.0, o['Vg'], o['w'], phi_allow_deg=o['phi'], ge_scale=o['ge_spring'], blockage=o['block'])
    lim = o['travel'] * DL_FULL
    c1 = pk1 / lim; c2 = d2 / lim
    y1 = yb_for_Clda(c1, o['eta0']); y2 = yb_for_Clda(c2, o['eta0'])
    return c1, c2, min(y1, y2), ('R1 pop-up' if y1 < y2 else 'R2 gust'), y1, y2
FLIPS = [
 ('flap/aileron effectiveness eta0 (0.8; 0.6 / 1.0) [ASSUMED]', 'eta0', 0.6, 1.0),
 ('allowed servo travel fraction (50 %; 35 / 65 %) [ASSUMED margin]', 'travel', 0.35, 0.65),
 ('gust magnitude w (1.0 m/s; 2.0 / 0.5) [ASSUMED]', 'w', 2.0, 0.5),
 ('GE roll spring x (1.0; 0 / 2) [SITL EST]', 'ge_spring', 0.0, 2.0),
 ('gust speed V (10 m/s; 9 / 13) [ASSUMED]', 'Vg', 9.0, 13.0),
 ('allowed bank excursion (3 deg; 2 / 5) [DER float gap]', 'phi', 2.0, 5.0),
 ('vertical-gust blockage near water (1.0; 1.0 / 0.5) [ASSUMED]', 'block', 1.0, 0.5),
 ('roll-in time scale (0.98 s; x0.7 faster / x1.4 slower) [MEAS+ASSUMED]', 'tscale', 0.7, 1.4),
 ('roll damping Cl_p (strip -0.47; x1.25 / x0.75) [DER]', 'clp', 1.25, 0.75),
 ('roll inertia Ixx (0.0633; x1.15 / x0.85) [CAD]', 'ixx', 1.15, 0.85),
]
if __name__ == '__main__':
    c1, c2, yb, name, y1, y2 = need(NOM); print('nominal', c1, c2, yb, name, y1, y2)
    rows = [dict(label='NOMINAL', param='-', lo_val='-', hi_val='-', yb_lo=yb, yb_hi=yb, bind_lo=name, bind_hi=name, span_lo=SEMI - yb, span_hi=SEMI - yb)]
    for lab, key, lo, hi in FLIPS:
        o1 = dict(NOM); o1[key] = lo; o2 = dict(NOM); o2[key] = hi
        a = need(o1); b = need(o2)
        rows.append(dict(label=lab, param=key, lo_val=lo, hi_val=hi, yb_lo=a[2], yb_hi=b[2], bind_lo=a[3], bind_hi=b[3], span_lo=SEMI - a[2], span_hi=SEMI - b[2]))
        print(f'{lab:75s} y_b,max {a[2]*1e3:6.1f} ({a[3]}) .. {b[2]*1e3:6.1f} ({b[3]})   min aileron span {1e3*(SEMI-a[2]):5.0f} .. {1e3*(SEMI-b[2]):5.0f} mm')
    # worst-case combination (all pessimistic flips at once, but travel allowed to 100 % = survival not margin)
    o = dict(NOM); o.update(eta0=0.6, w=2.0, ge_spring=0.0, Vg=9.0, phi=2.0, travel=1.0)
    a = need(o); rows.append(dict(label='ALL PESSIMISTIC at once, 100 % travel (survival)', param='combo', lo_val='', hi_val='', yb_lo=a[2], yb_hi=a[2], bind_lo=a[3], bind_hi=a[3], span_lo=SEMI - a[2], span_hi=SEMI - a[2]))
    print('ALL pessimistic, 100% travel:', a[2], a[3])
    with open('../outputs/sensitivity_aileron.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    # per-split pass/fail under each flip at 100% travel and nominal 50%
    out = []
    from metrics import SPL
    for nm, yb_ in SPL:
        cld = (cl_da_fast(yb_, SEMI) if yb_ else cl_da_fast(Y_ROOT, SEMI))
        res = {'split': nm}
        for lab, key, lo, hi in [('NOMINAL', 'eta0', 0.8, 0.8)] + FLIPS:
            for tag, val in (('lo', lo), ('hi', hi)):
                o = dict(NOM); o[key] = val
                clp = Clp_wing(None) * o['clp']
                pk1 = peak_demand(1.0, o['Vp'], tscale=o['tscale'], Clp=clp, ge_scale=o['ge_spring'], Ixx=IXX * o['ixx'])
                d2, _, _ = gust_hold(1.0, o['Vg'], o['w'], phi_allow_deg=o['phi'], ge_scale=o['ge_spring'], blockage=o['block'])
                cl_eff = cld * o['eta0'] / 0.8
                res[f'{key}_{tag}_pct'] = round(100 * max(pk1, d2) / cl_eff / DL_FULL, 1)
        out.append(res)
    with open('../outputs/split_worstcase_travel_pct.csv', 'w', newline='') as f:
        keys = []
        for r in out:
            for k in r:
                if k not in keys: keys.append(k)
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(out)
    for r in out: print(r['split'], 'nominal %.0f%%' % r['eta0_lo_pct'] if False else '', {k: v for k, v in r.items() if k != 'split'})
