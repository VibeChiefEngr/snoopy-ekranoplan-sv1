"""One-at-a-time sensitivity of the recommended-split WINDOW (flap edge y_lo, aileron edge y_hi) to every [ASSUMED] input.  -> outputs/sensitivity_rank.csv"""
import json, math, csv, numpy as np
H = '..'; GD = json.load(open(f'{H}/outputs/geom_derivs.json')); SP = GD['splits']; D35 = GD['table']['0.35']['D']
KS = ['S274', 'S310', 'S337', 'S370', 'S400']; YB = np.array([0.27375, 0.310, 0.337, 0.370, 0.400])
CLDA = np.array([SP[k]['0.35']['Cl_da'] for k in KS]); CLDF = np.array([SP[k]['free']['CL_df'] for k in KS]); CLDF35 = np.array([SP[k]['0.35']['CL_df'] for k in KS])
SPR = abs(D35['roll_spring']); CLG = abs(D35['gust_Cl_per_mps']); eta = lambda d: 1 - 0.5 * d / 45.0
def window(ma=1.0, w=1.0, V=10.0, spring=1.0, mf=1.0, dcl_t=0.164, trav=0.5, d=30.0, hold=3.0, use_ge=False):
    cl = CLDA * ma; Clg = CLG * w * 12.5 / V; K = SPR * spring * (12.5 / V) ** 2
    need = (Clg - K * math.radians(hold)) / (math.radians(trav * 25.0))
    hi = float(np.interp(need, cl[::-1], YB[::-1])) if need > cl.min() else YB[-1] + 0.05  # beyond table = extrapolate marker
    if need < cl.min() and need > 0: hi = YB[-1]
    f = (CLDF35 if use_ge else CLDF) * mf * math.radians(d) * eta(d)
    lo = float(np.interp(dcl_t, f, YB)) if dcl_t > f.min() else YB[0]
    return 1e3 * lo, 1e3 * hi
def s337(ma=1.0, w=1.0, V=10.0, spring=1.0, mf=1.0, d=30.0, hold=3.0):
    Cld = CLDA[2] * ma; Clg = CLG * w * 12.5 / V; K = SPR * spring * (12.5 / V) ** 2
    return 100 * math.degrees(max(Clg - K * math.radians(hold), 0) / Cld) / 25.0, CLDF[2] * mf * math.radians(d) * eta(d)
V = [('baseline', {}, 'VLM*0.8 derivs, 1 m/s gust, V=10, spring VLM, dCL>=0.164, 50% travel')]
V += [('Cl_da x0.7 (viscous/tip loss worse)', dict(ma=0.7), 'ETA_D 0.8 -> 0.56'), ('Cl_da x1.3', dict(ma=1.3), ''), ('Cl_da x1.8 (= 2-D strip upper bound)', dict(ma=1.8), 'ETA_D 0.8 + ignoring 3-D loss'),
      ('gust 0.5 m/s', dict(w=0.5), ''), ('gust 2.0 m/s', dict(w=2.0), 'strong turbulence'), ('V=13 m/s (cruise) instead of 10', dict(V=13.0), ''),
      ('roll spring x0.7', dict(spring=0.7), 'GE roll-spring uncertainty'), ('roll spring x1.3', dict(spring=1.3), ''),
      ('flap CL_df x0.8 (strip-vs-VLM spread, flap eta)', dict(mf=0.8), ''), ('flap CL_df x1.2', dict(mf=1.2), ''),
      ('dCL target 0.12 (V_LO gain 4%)', dict(dcl_t=0.12), ''), ('dCL target 0.20 (V_LO gain 7%)', dict(dcl_t=0.20), ''),
      ('flap deflection 25 deg instead of 30', dict(d=25.0), 'linkage/torque limited'), ('travel limit 60 % instead of 50 %', dict(trav=0.6), ''), ('travel limit 40 %', dict(trav=0.4), ''),
      ('hold bank 0 deg (no spring credit)', dict(hold=0.0), 'worst case: gust at wings-level')]
rows = []; b = window(); sb = s337()
for n, kw, note in V:
    lo, hi = window(**kw); tr, dcl = s337(**{k: v for k, v in kw.items() if k in ('ma', 'w', 'V', 'spring', 'mf', 'd', 'hold')})
    ok = lo <= 337 <= hi
    rows.append(dict(case=n, window_lo_flap_mm=round(lo), window_hi_aileron_mm=round(hi), width_mm=round(hi - lo), S337_inside=ok, S337_R2_travel_pct=round(tr, 1), S337_dCL30_free=round(dcl, 3),
                     max_edge_shift_mm=round(max(abs(lo - b[0]), abs(hi - b[1]))), note=note))
base_rows = rows[0]; rank = sorted(rows[1:], key=lambda r: -r['max_edge_shift_mm'])
with open(f'{H}/outputs/sensitivity_rank.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows([base_rows] + rank)
for r in [base_rows] + rank: print(r['case'], '|', r['window_lo_flap_mm'], r['window_hi_aileron_mm'], 'S337 in' if r['S337_inside'] else 'S337 OUT', 'R2 %.0f%%' % r['S337_R2_travel_pct'], 'dCL %.3f' % r['S337_dCL30_free'])
