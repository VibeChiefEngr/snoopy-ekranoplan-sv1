"""Parse force coefficients, convergence and build the comparison table."""
import os, glob, json, csv, re, math
import numpy as np
B = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); R = f'{B}/raw'
OLD = '<repo>/analysis/overnight_fea_cfd_2026-12-05/data'
NAV = 300
Kge = lambda hc: 1 + 0.1669 / (max(hc, 0.17) + 0.38) ** 2.2
Kal = lambda hc: 1 + 0.1567 / (hc + 0.686) ** 2.2

def coeffs(case, fo):
    fs = sorted(glob.glob(f'{R}/{case}/postProcessing/{fo}/*/coefficient*.dat'), key=lambda f: float(f.split('/')[-2]))
    rows = {}
    for f in fs:
        for line in open(f):
            if line.startswith('#') or not line.strip(): continue
            v = line.split(); rows[int(float(v[0]))] = [float(x) for x in v[1:]]
    if not rows: return None
    it = np.array(sorted(rows)); a = np.array([rows[i] for i in it])
    return it, dict(Cd=a[:, 0], Cl=a[:, 3], Cm=a[:, 6])

def residuals(case):
    fs = sorted(glob.glob(f'{R}/{case}/postProcessing/res/*/solverInfo*.dat'), key=lambda f: float(f.split('/')[-2]))
    out = {}
    for f in fs:
        hdr = None
        for line in open(f):
            if line.startswith('# Time'): hdr = line[1:].split('\t'); hdr = [h.strip() for h in hdr]; continue
            if line.startswith('#') or not line.strip(): continue
            v = line.split('\t'); t = int(float(v[0])); out[t] = {h: v[i].strip() for i, h in enumerate(hdr) if i < len(v)}
    return out

def ncells(case):
    try:
        s = open(f'{R}/{case}/log.snappy', errors='ignore').read(); m = re.findall(r'Snapped mesh : cells:(\d+)', s); return int(m[-1])
    except Exception: return None

def summarise(case):
    meta = json.load(open(f'{R}/{case}/case.json'))
    out = dict(case=case, hc=meta['hc'], alpha=meta['alpha'], res=meta['res'], cells=ncells(case), done=os.path.exists(f'{R}/{case}/DONE'))
    for fo in ('all', 'wing', 'tail', 'hull', 'finpylon'):
        c = coeffs(case, 'fc_' + fo)
        if c is None: return None
        it, d = c; n = min(NAV, len(it)); out['iters'] = int(it[-1])
        for k in ('Cl', 'Cd', 'Cm'):
            w = d[k][-n:]; out[f'{k}_{fo}'] = float(w.mean())
            if fo == 'all': out[f'{k}_range'] = float(w.max() - w.min())
    out['Cl_wb'] = out['Cl_all'] - out['Cl_tail'] - out['Cl_finpylon']
    out['Cm_wb'] = out['Cm_all'] - out['Cm_tail'] - out['Cm_finpylon']
    rs = residuals(case)
    if rs:
        last = rs[max(rs)]; out['res_p'] = float(last.get('p_initial', 'nan')); out['res_Ux'] = float(last.get('Ux_initial', 'nan'))
    return out

def main():
    cases = sorted(d for d in os.listdir(R) if os.path.isdir(f'{R}/{d}') and os.path.exists(f'{R}/{d}/case.json'))
    S = [s for s in (summarise(c) for c in cases) if s]
    json.dump(S, open(f'{B}/data/of_cases.json', 'w'), indent=1)
    keys = ['case', 'hc', 'alpha', 'res', 'cells', 'iters', 'done', 'Cl_all', 'Cd_all', 'Cm_all', 'Cl_wing', 'Cl_hull', 'Cl_tail', 'Cl_finpylon', 'Cl_wb', 'Cm_wb', 'Cd_wing', 'Cl_range', 'Cd_range', 'Cm_range', 'res_p', 'res_Ux']
    with open(f'{B}/data/of_cases.csv', 'w') as f:
        w = csv.writer(f); w.writerow(keys); [w.writerow([s.get(k) for k in keys]) for s in S]
    med = {(s['hc'], s['alpha']): s for s in S if s['res'] == 'medium'}
    V = {r['h_c']: r for r in csv.DictReader(open(f'{OLD}/vlm_derivs.csv'))}
    SU = {r['hc']: r for r in csv.DictReader(open(f'{OLD}/cfd_summary.csv'))}
    fr15, fr40 = med.get((None, 1.5)), med.get((None, 4.0))
    da = math.radians(2.5); rows = []
    for hc in (0.2, 0.3, 0.5, None):
        a, b = med.get((hc, 1.5)), med.get((hc, 4.0))
        r = dict(h_c='free' if hc is None else hc)
        if a: r.update(CL_a15=a['Cl_all'], CD_a15=a['Cd_all'], Cm45_a15=a['Cm_all'], CLwb_a15=a['Cl_wb'], CLtail_a15=a['Cl_tail'], LD_a15=a['Cl_all'] / a['Cd_all'])
        if b: r.update(CL_a4=b['Cl_all'], CD_a4=b['Cd_all'], Cm45_a4=b['Cm_all'])
        if a and b:
            r['CLa_all'] = (b['Cl_all'] - a['Cl_all']) / da; r['CLa_wb'] = (b['Cl_wb'] - a['Cl_wb']) / da
            r['dCm_dCL'] = (b['Cm_all'] - a['Cm_all']) / (b['Cl_all'] - a['Cl_all']); r['x_np_pctMAC'] = 45 - 100 * r['dCm_dCL']
            r['x_ac_wb_pctMAC'] = 45 - 100 * (b['Cm_wb'] - a['Cm_wb']) / (b['Cl_wb'] - a['Cl_wb'])
        if a and fr15: r['lift_ratio_wb_a15'] = a['Cl_wb'] / fr15['Cl_wb']; r['lift_ratio_all_a15'] = a['Cl_all'] / fr15['Cl_all']
        if a and b and fr15 and fr40:
            fa = (fr40['Cl_wb'] - fr15['Cl_wb']) / da; fA = (fr40['Cl_all'] - fr15['Cl_all']) / da
            r['slope_ratio_wb'] = r['CLa_wb'] / fa; r['slope_ratio_all'] = r['CLa_all'] / fA
        if hc is not None:
            v = V.get(str(hc)) or V.get(f'{hc:g}'); su = SU.get(str(hc)) or SU.get(f'{hc:g}')
            r['Kge_dyad'] = Kge(hc); r['Kalpha_vlmfit'] = Kal(hc)
            if v:
                r['VLM_lift_ratio_wing'] = float(v['CL_wing']) / float(V['free']['CL_wing'])
                r['VLM_slope_ratio_wing'] = float(v['CLa_wing_alone']) / float(V['free']['CLa_wing_alone'])
                r['VLM_slope_ratio_all'] = float(v['CL_alpha']) / float(V['free']['CL_alpha']); r['VLM_x_np'] = float(v['x_np_pctMAC'])
            if su: r['SU2_lift_ratio'] = float(su['lift_ratio_2D_a1.5']); r['SU2_slope_ratio'] = float(su['slope_ratio_2D'])
        else:
            r['VLM_x_np'] = float(V['free']['x_np_pctMAC']); r['Kge_dyad'] = 1.0
        rows.append(r)
    allk = []
    for r in rows: allk += [k for k in r if k not in allk]
    with open(f'{B}/data/of_vs_models.csv', 'w') as f:
        w = csv.DictWriter(f, fieldnames=allk); w.writeheader(); [w.writerow(r) for r in rows]
    for s in S: print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in s.items() if k in keys})
    for r in rows: print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()})

if __name__ == '__main__': main()
