"""Regret / robustness: for every split, in how many of the one-at-a-time [ASSUMED] variations does it satisfy R2 (travel) AND R-F (dCL)?  -> outputs/robustness_pick.csv"""
import json, math, csv
import sens_rank as SR
SP = SR.SP; eta = SR.eta
names = ['S274', 'S310', 'S337', 'S370', 'S400', 'FLAPERON']
CASES = [('baseline', {})] + [(n, kw) for n, kw, _ in SR.V[1:]]
def check(k, ma=1.0, w=1.0, V=10.0, spring=1.0, mf=1.0, dcl_t=0.164, trav=0.5, d=30.0, hold=3.0, **_):
    s35, sf = SP[k]['0.35'], SP[k]['free']
    Cld = s35['Cl_da'] * ma * (eta(d + 12.5) if k == 'FLAPERON' else 1.0)          # flaperon: aileron effectiveness drops with the flap down
    Clg = SR.CLG * w * 12.5 / V; K = SR.SPR * spring * (12.5 / V) ** 2
    tr = 100 * math.degrees(max(Clg - K * math.radians(hold), 0) / Cld) / 25.0
    clf = sf['CL_dfail'] if k == 'FLAPERON' else sf['CL_df']; dcl = clf * mf * math.radians(d) * eta(d)
    return tr <= 100 * trav, dcl >= dcl_t, tr, dcl
rows = []
for k in names:
    ok = [check(k, **kw) for _, kw in CASES]
    both = sum(1 for a in ok if a[0] and a[1]); r2 = sum(1 for a in ok if a[0]); rf = sum(1 for a in ok if a[1])
    rows.append(dict(split=k, cases=len(CASES), pass_both=both, pass_R2=r2, pass_RF=rf, baseline_R2_travel_pct=round(ok[0][2], 1), baseline_dCL=round(ok[0][3], 3)))
with open('../outputs/robustness_pick.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for r in rows: print(r)
