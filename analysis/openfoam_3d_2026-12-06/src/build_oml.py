"""Build the outer mold line (OML) of Snoopy v6.4 for CFD, port half (y >= -3 mm, symmetry at y = 0).
Bulky parts (hull + lids + EDF + ballast pod; fin + rudder + pylon + nacelle + contra + fairings) are voxelised from the
v6.4 assembly part meshes (surface voxels -> fill enclosed cavities -> close small gaps -> marching cubes), so the
printed-shell internals disappear.  Thin lifting surfaces (wing incl. flaps/ailerons, floats, tailplane incl. elevators,
TAIL_INC -2.5 deg as in v6) are rebuilt as solid lofts from the CAD generator geometry.  Output: geom/*.stl in mm,
CAD frame (x aft from bow, y port, z up, flat wing bottom z = 0)."""
import os, sys, glob, math, json
import numpy as np, trimesh
from scipy import ndimage
from skimage import measure
OUT = os.path.join(os.path.dirname(__file__), '..', 'geom'); os.makedirs(OUT, exist_ok=True)
CAD = '<repo>/cad/snoopy_1to40_printed'
MC = CAD + '/hardware_integration/mesh_cache'
YCUT = -3.0

def latest(n):
    fs = sorted(glob.glob(f'{MC}/{n}_*.stl'), key=os.path.getmtime); return fs[-1]

def voxel_oml(names, lo, hi, pitch, close_mm, name, extra=(), TR=0.9):
    lo = np.array(lo, float); hi = np.array(hi, float)
    shape = np.ceil((hi - lo) / pitch).astype(int) + 1
    surf = np.zeros(shape, bool)
    ms = [trimesh.load(latest(n)) for n in names] + list(extra)
    for m in ms:
        T = m.vertices[m.faces]
        emax = np.max(np.linalg.norm(T - np.roll(T, 1, axis=1), axis=2), axis=1)
        nn = np.clip(np.ceil(emax / (pitch / 2.5)).astype(int), 1, 400)
        for n in np.unique(nn):
            sel = T[nn == n]
            i, j = np.meshgrid(np.arange(n + 1), np.arange(n + 1), indexing='ij'); keep = (i + j) <= n
            a = (i[keep] / n)[:, None]; b = (j[keep] / n)[:, None]       # barycentric grid
            for c0 in range(0, len(sel), max(1, 2_000_000 // len(a))):
                S = sel[c0:c0 + max(1, 2_000_000 // len(a))]
                pts = S[:, None, 0] + a[None] * (S[:, None, 1] - S[:, None, 0]) + b[None] * (S[:, None, 2] - S[:, None, 0])
                idx = np.floor((pts.reshape(-1, 3) - lo) / pitch + 0.5).astype(int)
                ok = np.all((idx >= 0) & (idx < shape), axis=1); idx = idx[ok]
                surf[idx[:, 0], idx[:, 1], idx[:, 2]] = True
    k = max(1, int(round(close_mm / pitch)))
    st = ndimage.generate_binary_structure(3, 1)
    dil = ndimage.binary_dilation(surf, st, iterations=k)
    # keep y >= YCUT open boundary: the voxel box starts at YCUT, pad so fill_holes treats the cut face as outside
    sol = ndimage.binary_fill_holes(dil)
    sol = ndimage.binary_erosion(sol, st, iterations=k, border_value=0)
    sol = sol | (ndimage.binary_fill_holes(surf))
    # drop small islands
    lab, n = ndimage.label(sol); sizes = ndimage.sum(sol, lab, range(1, n + 1))
    sol = lab == (1 + int(np.argmax(sizes))) if n > 1 else sol
    jy = int(np.floor((YCUT - lo[1]) / pitch)); sol = sol[:, jy:, :]; lo = lo.copy(); lo[1] = lo[1] + jy * pitch
    print(name, 'voxels', shape, 'solid frac', sol.mean().round(4), 'islands', n)
    sol = np.pad(sol, 1)
    vs, fs, _, _ = measure.marching_cubes(sol.astype(np.float32), 0.5, spacing=(pitch,) * 3)
    vs = vs + lo - pitch
    m = trimesh.Trimesh(vs, fs, process=True); print(name, 'MC faces', len(m.faces), 'watertight', m.is_watertight, 'vol', round(m.volume))
    trimesh.smoothing.filter_taubin(m, lamb=0.5, nu=-0.53, iterations=12)
    import fast_simplification
    ver2, f2 = fast_simplification.simplify(m.vertices, m.faces, target_reduction=TR)
    m = trimesh.Trimesh(ver2, f2, process=True); m.fix_normals()
    print(name, 'faces', len(m.faces), 'watertight', m.is_watertight, 'bounds', m.bounds.round(1).tolist())
    m.export(f'{OUT}/{name}.stl'); return m

def cq_parts():
    os.environ.setdefault('SNOOPY_WING', 'semi')
    sys.path.insert(0, CAD + '/src')
    import cadquery as cq
    import geom40 as G
    G.TAIL_INC = -2.5
    import build40 as B
    B.G.TAIL_INC = -2.5
    from cadlib import loft, resample, section_wire_xz
    from cadquery import Vector as V
    res = {}
    # wing: full Clark Y 14 flat bottom, flaps/ailerons neutral, from y = YCUT (inside hull) to the tip
    ys = [YCUT, G.SEMI]
    ws = [section_wire_xz(resample(G.af_poly(G.chord_at(y)), 120), G.xle_at(y), y, 0.0) for y in ys]
    res['wing'] = loft(ws, ruled=True)
    # floats (port), outer shell of build40.floats()
    Fl = G.FLT; L = Fl['x1'] - Fl['x0']; Fx = B.F
    def fsec(x):
        f = (x - Fl['x0']) / L
        k = min(1.0, (max(f, 0) / 0.22) ** 0.55) * min(1.0, ((1 - min(f, 1)) / 0.20) ** 0.7); k = max(k, 0.12)
        w = Fl['w'] * (0.55 + 0.45 * k)
        zb = Fl['zb'] + 15 * Fx / 1.5 * max(0.0, (0.25 - f) / 0.25) ** 2
        zt = Fl['zt'] - 11 * Fx / 1.5 * max(0.0, (0.15 - f) / 0.15) ** 2 - 4 * Fx / 1.5 * max(0.0, (f - 0.85) / 0.15) ** 2
        zt = max(zt, zb + 3); zc, hh = 0.5 * (zb + zt), 0.5 * (zt - zb); pts = []
        for j in range(48):
            th = 2 * math.pi * j / 48; c, s_ = math.cos(th), math.sin(th)
            yy = -1.5 + (w + 1.5) * (abs(c) ** 0.5) if c > 0 else -1.5      # flat inner face pushed 1.5 mm into the wing tip
            pts.append((yy, zc + hh * math.copysign(abs(s_) ** 0.5, s_)))
        out = [pts[0]]
        for p in pts[1:]:
            if abs(p[0] - out[-1][0]) + abs(p[1] - out[-1][1]) > 1e-3: out.append(p)
        return out
    y0 = G.SEMI + 0.3
    fw = [cq.Wire.makePolygon([V(x, y0 + py, pz) for py, pz in fsec(x)], close=True) for x in np.linspace(Fl['x0'] + 0.5, Fl['x1'] - 0.5, 24)]
    res['floats'] = loft(fw, ruled=False)
    # tailplane incl. elevators (neutral), NACA0010, -2.5 deg
    tw = []
    for y in (YCUT, G.TAIL['b'] / 2):
        p = B.tail_sec_poly(B.tail_c(y), 'full')
        tw.append(B.wire3([B.tail_xform(px, pz, y) for px, pz in resample(p, 120)]))
    res['tailplane'] = loft(tw, ruled=True)
    for k, s in res.items():
        f = f'{OUT}/{k}.stl'; cq.exporters.export(cq.Workplane().add(s), f, tolerance=0.03, angularTolerance=0.08)
        m = trimesh.load(f); print(k, 'faces', len(m.faces), 'watertight', m.is_watertight, m.bounds.round(1).tolist())
    json.dump(dict(SEMI=G.SEMI, MAC=G.MAC, X_MAC_LE=G.X_MAC_LE, S_REF=G.S_REF, CR=G.CR, CT=G.CT, TAIL=G.TAIL, TAIL_INC=-2.5),
              open(f'{OUT}/geom_params.json', 'w'), indent=1, default=float)

if __name__ == '__main__':
    what = sys.argv[1:] or ['cq', 'hull', 'tailgroup']
    if 'cq' in what: cq_parts()
    if 'hull' in what:
        hull = ['H1a_bow', 'H1b_edf_camera', 'H2_battery_avionics_bay', 'H3a_wing_stub', 'H3b_wing_stub', 'H4a_servo_bay',
                'H4b_aft', 'H5a_fin_socket', 'H5b_tailcone', 'LID_battery_hatch', 'LID_servo_hatch', 'EDF_L', 'EDF_R', 'BALLAST_POD_nose']
        voxel_oml(hull, (-2, -52, -19), (1153, 52, 138), 0.5, 3.0, 'hull', TR=0.93)
    if 'tailgroup' in what:
        tg = ['T0_fin_lower_v6', 'T0_fin_upper_v6', 'CR_rudder', 'T0b_stub_pylon_v6', 'T0c_nacelle_cr2805_v6', 'CONTRA_CR2805',
              'FAIRING_rudder_servo_v6', 'FAIRING_elevator_servo_v6']
        voxel_oml(tg, (868, -26, 105), (1276, 26, 335), 0.4, 2.0, 'fin_pylon', TR=0.85)
