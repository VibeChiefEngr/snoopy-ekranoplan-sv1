"""search servo positions that clear the structure (ribs/spars/hull); writes vendor_step/cache/servo_place.json"""
import sys; sys.path.insert(0, 'src/rev2hw'); sys.path.insert(0, 'src'); sys.path.insert(0, 'src/rev2')
from hwlib import *
import params2 as P, common as C
S = Struct()
def vm(key): return pickle.load(open(os.path.join(CACHE, 'mesh_' + key + '.pkl'), 'rb'))
def centre(d): b = d['bbox']; return np.array([(b[0] + b[1]) / 2, (b[2] + b[3]) / 2, (b[4] + b[5]) / 2])
def clash_v(d, M, targets, inflate=0.0):
    mw = [(xf(v, M), f) for v, f in d['meshes']]
    m, bad = union_manifold(mw)
    if inflate:
        a = np.vstack([v for v, f in mw]); lo, hi = a.min(0) - inflate, a.max(0) + inflate
        m = m3d.Manifold.cube(tuple(hi - lo)).translate(tuple(lo))
    tot = 0.0; det = {}
    for k in targets:
        lo2, hi2 = S.bb[k]
        a = np.vstack([v for v, f in mw]); 
        if np.any(a.max(0) < lo2) or np.any(a.min(0) > hi2): continue
        sm = S.manifold(k)
        if sm is None: continue
        vv = (m ^ sm).volume()
        if vv > 1e-3: tot += vv; det[k] = round(vv, 2)
    return tot, det
def col_z(k, x, y, dx=8.0, dy=30.0):
    v = np.vstack([a for a, f, vol in S.raw[k]]); sel = (abs(v[:, 0] - x) < dx) & (abs(v[:, 1] - y) < dy)
    return v[sel, 2].min(), v[sel, 2].max()
res = {}
sv, sw, kst = vm('savox_SV1250MGP'), vm('savox_SW0250MGP'), vm('kst_X10Mini')
def search(name, d, cands, targets, extra_rots=()):
    c = centre(d); best = None
    for (pos, rots) in cands:
        M = make_M(c, rots, pos)
        t, det = clash_v(d, M, targets); t2, det2 = clash_v(d, M, targets, inflate=0.8)
        sc = t * 1000 + t2
        if best is None or sc < best[0]: best = (sc, pos, rots, t, t2, det)
    sc, pos, rots, t, t2, det = best
    res[name] = dict(pos=[float(p) for p in pos], rots=rots, clash=t, clash_inflated=t2, det=det)
    print(name, [round(float(p), 1) for p in pos], rots, 'clash', round(t, 2), 'infl', round(t2, 1), det, flush=True)
# wing servos (shaft along Y, thickness vertical), centred in a rib bay
for nm, d, yc in (('flap', sv, 220.3), ('ail', sw, 407.8)):
    for sy in (1, -1):
        rots = [] if sy > 0 else [('z', 180)]
        tg = ['wing_panel_L_structure' if sy > 0 else 'wing_panel_R_structure', 'wing_center_structure']
        chord = C.chord_at(yc); xle = P.X_WLE + C.xle_at(yc); poly = C.airfoil_poly(chord)
        cands = []
        for fx in np.arange(0.36, 0.64, 0.02):
            zr = C.zrange(poly, fx * chord); zc = 0.5 * (zr[0] + zr[1])
            cands.append(((xle + fx * chord, sy * yc, zc), rots))
        search(f'{nm}_{"L" if sy > 0 else "R"}', d, cands, tg)
# elevator servos (tailplane, shaft along Y), root bay between ribs y=45 and 100
yc = 72.5
for sy in (1, -1):
    rots = [('y', P.TAIL_INC_DEG)] + ([] if sy > 0 else [('z', 180)])
    cands = []
    for xx in np.arange(1500, 1620, 4.0):
        try: zl, zh = col_z('tailplane_structure', xx, sy * yc)
        except ValueError: continue
        cands.append(((xx, sy * yc, 0.5 * (zl + zh)), rots))
    search(f'elev_{"L" if sy > 0 else "R"}', sv, cands, ['tailplane_structure'])
# rudder servo (fin, shaft vertical), bay between fin ribs z=213.5..263
cands = []
for xx in np.arange(1250, 1420, 4.0):
    for zz in (232.0, 236.0, 240.0, 244.0):
        cands.append(((xx, 0.0, zz), []))
search('rudder', kst, cands, ['fin_structure', 'hull_seg7', 'hull_seg8', 'nacelle_pylon'])
# outlet servos (bow EDF outlets): aft of the outlet pivot in hull seg3, shaft along Y
for sy in (1, -1):
    cands = []
    for xx in np.arange(400, 440, 4.0):
        for yy in (30, 36, 42, 48):
            for zz in (80, 86, 92, 98):
                cands.append(((xx, sy * yy, zz), [] if sy > 0 else [('z', 180)]))
    search(f'noz_{"L" if sy > 0 else "R"}', sw, cands, [n for n in S.names() if n.startswith(('hull_seg', 'outlet', 'batt_cradle', 'edf_bulkhead', 'hatch'))])
json.dump(res, open(os.path.join(CACHE, 'servo_place.json'), 'w'), indent=1)
print('DONE')
