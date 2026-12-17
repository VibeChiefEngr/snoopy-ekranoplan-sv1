"""Re-base the flap/aileron split study on the geometry-derived (VLM) derivatives.  Old = strip theory (split_metrics.csv).  -> outputs/split_rebased.csv"""
import json, math, csv, numpy as np, sys
from roll import *            # roll constants, t45 etc.
import requirements as RQ
from requirements import peak_demand, t45_bangbang
H = '..'
GD = json.load(open(f'{H}/outputs/geom_derivs.json')); T = GD['table']
D35 = T['0.35']['D']; SPR125 = D35['roll_spring']; CLG = D35['gust_Cl_per_mps']      # at V=12.5, CL=0.731
ClP = D35['Cl_p']
SP = GD['splits']
old = {r['split']: r for r in csv.DictReader(open(f'{H}/outputs/split_metrics.csv'))}
names = [('S274', 'S274 (current)'), ('S310', 'S310'), ('S337', 'S337 (wood CAD)'), ('S370', 'S370'), ('S400', 'S400'), ('FLAPERON', 'FLAPERON (full span)')]
def eta(dd): return 1 - 0.5 * dd / 45.0
rows = []
spr_old_85_13 = RQ.spring(0.085, RQ.CL_cruise(13))
for k, on in names:
    s35 = SP[k]['0.35']; sf = SP[k]['free']
    Cld = s35['Cl_da']; r = dict(split=k, Cl_da_GE85=round(Cld, 4), Cl_da_free=round(sf['Cl_da'], 4), Cl_da_strip_free=float(old[on]['Cl_da_per_rad']))
    r['ratio_VLM_GE_over_strip_free'] = round(Cld / float(old[on]['Cl_da_per_rad']), 3)
    for V in (10, 13):
        for dl in (12.5, 25):
            r[f'p_ss_dps_V{V}_d{dl}'] = round(math.degrees(Cld * math.radians(dl) / abs(ClP) * 2 * V / B), 1)
            r[f't45_bb_s_V{V}_d{dl}'] = round(t45_bangbang(Cld, V, dl, Clp=ClP), 3)
        ge_scale = (SPR125 * (12.5 / V) ** 2) / RQ.spring(0.085, RQ.CL_cruise(V))
        pk = peak_demand(Cld, V, Clp=ClP, ge_scale=ge_scale); r[f'R1_popup_peak_deg_V{V}'] = round(pk, 2)
        for w in (0.5, 1.0, 2.0):
            Clg = abs(CLG) * w * 12.5 / V; K = abs(SPR125) * (12.5 / V) ** 2
            need = max(Clg - K * math.radians(3.0), 0.0) / Cld
            r[f'R2_gust{w}_V{V}_deg'] = round(math.degrees(need), 2); r[f'R2_travel_pct_w{w}_V{V}'] = round(100 * math.degrees(need) / 25.0, 1)
    # flap lift: small-delta VLM slope * delta * eta(delta)/1 (eta decay 1-0.5 d/45)
    if k != 'FLAPERON':
        clf35, clff = s35['CL_df'], sf['CL_df']; cmf = s35['Cm_df']
    else:
        clf35, clff = s35['CL_dfail'], sf['CL_dfail']; cmf = s35['Cm_dfail']
    for d in (15, 30):
        e = math.radians(d) * eta(d)
        r[f'dCL_free_d{d}'] = round(clff * e, 4); r[f'dCL_GE85_d{d}'] = round(clf35 * e, 4)
        r[f'dCm_CG_GE85_d{d}'] = round(cmf * e, 4)
        r[f'elev_trim_deg_d{d}'] = round(math.degrees(cmf * e / abs(D35['Cm_de'])), 2)
    r['dCL_GE85_d30_strip'] = float(old[on]['dCL_GE85_d30']); r['dCL_free_d30_strip'] = float(old[on]['dCL_free_d30'])
    r['VLO_analytic_d30'] = round(math.sqrt(2 * 1.7758 * 9.81 / (1.225 * 0.24896 * (1.2 + 0.8 * r['dCL_free_d30']))), 2)
    if k == 'FLAPERON':
        r['Cl_da_eff_with_30deg_flap'] = round(Cld * eta(30 + 12.5), 4)
    rows.append(r)
keys = []
for r in rows:
    for k in r:
        if k not in keys: keys.append(k)
with open(f'{H}/outputs/split_rebased.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
# min aileron span for R2 (V=10, 1 m/s, hold 3 deg, <=50 % of 25 deg) and flap need
yb = np.array([0.27375, 0.310, 0.337, 0.370, 0.400]); cl = np.array([SP[k]['0.35']['Cl_da'] for k in ('S274', 'S310', 'S337', 'S370', 'S400')])
Clg = abs(CLG) * 12.5 / 10; K = abs(SPR125) * (12.5 / 10) ** 2; cl_min = (Clg - K * math.radians(3)) / math.radians(12.5)
yb_max = float(np.interp(cl_min, cl[::-1], yb[::-1]))
print('Cl_da_min(R2,50%%) = %.4f -> y_b <= %.0f mm -> aileron >= %.0f mm/side' % (cl_min, 1e3 * yb_max, 1e3 * (0.51975 - yb_max)))
fl = {k: SP[k]['free']['CL_df'] * math.radians(30) * eta(30) for k in ('S274', 'S310', 'S337', 'S370', 'S400')}
print('flap dCL free 30 deg:', {k: round(v, 3) for k, v in fl.items()}, ' need >= 0.164')
yfl = np.array(list(fl.values())); y_need = float(np.interp(0.164, yfl, yb))
print('flap need -> y_b >= %.0f mm' % (1e3 * y_need))
json.dump(dict(Cl_da_min_R2=cl_min, yb_max_R2=yb_max, yb_min_flap=y_need, ail_min_mm=1e3 * (0.51975 - yb_max)), open(f'{H}/outputs/requirements_rebased.json', 'w'), indent=1)
for r in rows: print(r['split'], {k: v for k, v in r.items() if k in ('Cl_da_GE85', 'ratio_VLM_GE_over_strip_free', 'R1_popup_peak_deg_V13', 'R1_popup_peak_deg_V10', 'R2_travel_pct_w1.0_V10', 'R2_travel_pct_w2.0_V10', 'dCL_free_d30', 'dCL_GE85_d30', 'dCL_GE85_d30_strip', 't45_bb_s_V13_d25', 'VLO_analytic_d30')})
