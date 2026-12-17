"""Find where harness routes pass through printed walls (v6.5 geometry) and pick clear spots for the 330 uF bus cap and D1.
writes crossings_v66.json"""
import json, csv, numpy as np, cadquery as cq, trimesh, os
E = json.load(open('elec_extra_parts_v64.json'))['_routes']
PL = {r['instance']: r for r in csv.DictReader(open('../placements_v65.csv'))}
PARTS = ['H5a_fin_socket', 'T0_fin_lower_v6', 'T0b_stub_pylon_v65', 'T0c_nacelle_cr2805_v65', 'H3b_wing_stub', 'H4a_servo_bay_v65', 'W2L_wing_outboard', 'W1L_wing_inboard_v65', 'H3a_wing_stub']
ROUTES = {'P5P6': 6.0, 'S3S4B2': 6.0, 'S2': 5.0, 'I2': 4.0, 'B1': 5.0, 'C2': 4.0}
def mesh(p):
    sh = cq.importers.importStep('../' + p).val() if p.endswith('.step') else None
    vs, fs = sh.tessellate(0.05, 0.3); return trimesh.Trimesh(np.array([v.toTuple() for v in vs]), np.array(fs), process=True)
M = {n: mesh(PL[n]['part']) for n in PARTS}
for n, m in M.items(): print(n, 'watertight', m.is_watertight, flush=True)
out = dict(holes=[], spots={})
for rid, dia in ROUTES.items():
    pts = np.array(E[rid]['points'], float); S = []
    for a, b in zip(pts[:-1], pts[1:]):
        L = np.linalg.norm(b - a); k = max(int(L / 0.25), 1); S += [a + (b - a) * t for t in np.linspace(0, 1, k, endpoint=False)]
    S = np.array(S + [pts[-1]])
    for n, m in M.items():
        ins = m.contains(S)
        if not ins.any(): continue
        idx = np.where(ins)[0]; runs = np.split(idx, np.where(np.diff(idx) > 1)[0] + 1)
        for r in runs:
            i0, i1 = max(r[0] - 1, 0), min(r[-1] + 1, len(S) - 1); c = S[r].mean(0); d = S[i1] - S[i0]
            d = d / (np.linalg.norm(d) + 1e-9); Lrun = np.linalg.norm(S[r[-1]] - S[r[0]]) + 0.25
            out['holes'].append(dict(route=rid, part=n, center=np.round(c, 2).tolist(), dir=np.round(d, 4).tolist(), run_mm=round(float(Lrun), 2), dia=dia))
            print(rid, n, np.round(c, 1), np.round(d, 2), round(float(Lrun), 1), flush=True)
# candidate spots: 330 uF cap (10 x 10 x 13 box) near ESC pads, D1 (6 x 4 x 3 heat-shrunk) near U7/RP1
ALL = {r['instance']: r for r in csv.DictReader(open('../placements_v65.csv'))}
def boxmesh(c, dims): return trimesh.creation.box(extents=dims, transform=trimesh.transformations.translation_matrix(c))
near = ['H1b_edf_camera', 'H2_battery_avionics_bay_v65', 'ARK_ESC_4IN1', 'ARK_PAB_12S', 'PETG_tray_xt60_v6', 'PETG_battery_shoe_v6', 'PETG_gps_shelf_v6', 'BATT_3S1300', 'BEC_5V_D24V50F5', 'RX_RP1', 'ARK_FPV_FC', 'ARK_SAM_GPS_MINI', 'EDF_L', 'EDF_R']
NM = {}
for n in near:
    if n not in ALL: print('no', n); continue
    r = ALL[n]; p = r['part']
    if p.startswith('box:'):
        dims = [float(v) for v in p[4:].split('x')]; NM[n] = boxmesh([float(r['x']), float(r['y']), float(r['z'])], dims)
    else:
        try:
            sh = cq.importers.importStep('../' + p).val()
            if any(float(r[k]) for k in ('rx', 'ry', 'rz')): print('rotated, skip', n); continue
            sh = sh.translate(cq.Vector(float(r['x']), float(r['y']), float(r['z'])))
            vs, fs = sh.tessellate(0.1, 0.5); NM[n] = trimesh.Trimesh(np.array([v.toTuple() for v in vs]), np.array(fs))
        except Exception as e: print('fail', n, e)
def clearance(c, dims):
    b = boxmesh(c, dims); pts = trimesh.sample.sample_surface_even(b, 400)[0]
    best = (1e9, None)
    for n, m in NM.items():
        if m.contains(np.array([c]))[0]: return (-1, n)
        q = trimesh.proximity.ProximityQuery(m); d = np.abs(q.signed_distance(pts)).min()
        inside = m.is_watertight and m.contains(pts).any()
        if inside: return (-1, n)
        if d < best[0]: best = (float(d), n)
    return best
for key, dims, cands in [('C3_cap_330uF', [10, 10, 13], [(x, y, z) for x in (238, 244, 250, 290, 296) for y in (-14, 14, 22) for z in (14, 18, 40, 44)]),
                         ('D1_schottky', [6, 4, 3], [(x, y, z) for x in (288, 296, 304, 312) for y in (14, 20, 26, 32) for z in (62, 66, 70)])]:
    res = []
    for c in cands:
        cl, n = clearance(c, dims); res.append((cl, c, n))
    res.sort(key=lambda t: -t[0]); out['spots'][key] = [dict(clear=round(a, 2), c=list(b), nearest=n) for a, b, n in res[:6]]
    print(key, out['spots'][key][:3], flush=True)
json.dump(out, open('crossings_v66.json', 'w'), indent=1); print('CROSSINGS_DONE')
