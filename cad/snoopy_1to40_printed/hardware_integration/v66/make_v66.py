"""v6.6 CAD changes on top of v6.5 (v6.5 files untouched). Runs on the compute node in ~/snoopy/v66_cad/hardware_integration/v66.
usage: make_v66.py [SPAR] [W1] [HOLES]      writes v66/<name>_v66.step/.brep + v66/v66_parts.json"""
import os, sys, json, math
import numpy as np, cadquery as cq
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.gp import gp_Pln, gp_Pnt, gp_Dir
HI = os.path.abspath('..'); OUT = os.path.abspath('.'); JP = OUT + '/v66_parts.json'
V = cq.Vector; ARGS = sys.argv[1:] or ['SPAR', 'W1', 'HOLES']
def imp(p): return cq.importers.importStep(p).val() if p.endswith('.step') else cq.Shape.importBrep(p)
def cyl(p0, p1, r):
    p0, p1 = np.array(p0, float), np.array(p1, float); d = p1 - p0; L = np.linalg.norm(d)
    return cq.Solid.makeCylinder(r, L, V(*p0), V(*(d / L)))
def clean(s0):
    try:
        s = s0.clean()
        if not s.isValid(): s = s0
    except Exception: s = s0
    if isinstance(s, cq.Compound) and len(s.Solids()) == 1: s = s.Solids()[0]
    return s
def save(nm, sh, material, rho, note, up, src, extra=None):
    sh = clean(sh)
    cq.exporters.export(sh, f'{OUT}/{nm}.step'); sh.exportBrep(f'{OUT}/{nm}.brep')
    c = sh.Center(); v = sh.Volume() / 1000; bb = sh.BoundingBox()
    m = dict(material=material, rho=rho, up=up, vol_cm3=round(v, 3), mass_g=round(v * rho, 2), centroid=[round(c.x, 2), round(c.y, 2), round(c.z, 2)],
             bbox=[round(q, 2) for q in (bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax)], n_solids=len(sh.Solids()), valid=sh.isValid(), source=src, note=note)
    if extra: m.update(extra)
    M2 = json.load(open(JP)) if os.path.exists(JP) else {}; M2[nm] = m; json.dump(M2, open(JP, 'w'), indent=1)
    print(nm, m, flush=True); return sh
def part(nm):   # current file for a placement instance (v6.6 if already made, else the v6.5 placement)
    import csv
    if os.path.exists(f'{OUT}/{nm}_v66.brep'): return imp(f'{OUT}/{nm}_v66.brep'), f'v66/{nm}_v66.brep'
    P = {r['instance']: r['part'] for r in csv.DictReader(open(HI + '/placements_v65.csv'))}
    p = P[nm]; b = HI + '/' + p.replace('.step', '.brep')
    return (imp(b) if os.path.exists(b) else imp(HI + '/' + p)), p

# ------------------------------------------------------------------ spar geometry (v6.5 CAD path: lateral hull leg + swept wing legs, 12.1 deg kink at |y| 49.625)
SP0 = np.array([547.80, 49.625, 19.60]); SP1 = np.array([621.77, 396.05, 14.89]); D = (SP1 - SP0) / np.linalg.norm(SP1 - SP0)
V0 = SP0 - D * (SP0[1] / D[1])                 # where the straight wing axis crosses y = 0 (V vertex)
def ax(s): d = D * np.array([1, s, 1]); v = V0 * np.array([1, s, 1]); return v, d
def at_y(s, y): v, d = ax(s); return v + d * (y / D[1])
YB = float(os.environ.get('J_YB', 21.0))       # tube inner end (bore bottom): tubes clear each other (8 mm OD + 1 mm) from |y| 21
YE = float(os.environ.get('J_YE', 46.5))       # joiner arm end (inside the H3a side wall)
YTIP = 388.0                                   # v6.5 spar tip (792 mm path)
HB, WB = float(os.environ.get('J_H', 20.0)), float(os.environ.get('J_W', 13.0))   # hub beam section (z x horizontal)
RA = float(os.environ.get('J_RA', 7.1))       # arm ring OD 14.2 (3 mm wall on the 8.2 bore)
def beam(s, t0, t1, h, w):
    v, d = ax(s); n = np.cross(d, [0, 0, 1]); n /= np.linalg.norm(n); c = v + d * (t0 + t1) / 2
    pl = cq.Plane(origin=tuple(c), xDir=tuple(d), normal=tuple(n))
    b = cq.Workplane(pl).rect(t1 - t0, h).extrude(w / 2, both=True)
    try: b = b.edges('not |Z').fillet(min(2.0, w / 4))
    except Exception: pass
    return b.val()
def joiner(off=0.0, bores=True):
    tb, te = YB / D[1], YE / D[1]; S = None
    for s in (1, -1):
        v, d = ax(s)
        if os.environ.get('J_FULL', '1') == '1': p = beam(s, -6.0, te, HB + 2 * off, WB + 2 * off)      # v6.6 iter2: full-length box beam around the bore
        else: p = beam(s, -6.0, tb + 4.0, HB + 2 * off, WB + 2 * off).fuse(cyl(v + d * (tb - 1.0), v + d * te, RA + off))
        S = p if S is None else S.fuse(p)
    if bores:
        for s in (1, -1):
            v, d = ax(s); S = S.cut(cyl(v + d * tb, v + d * (te + 2), 4.1))
    return clean(S)

if 'SPAR' in ARGS:
    J = joiner()
    tb = YB / D[1]; Lt = (YTIP - YB) / D[1]; Ls = (150.0 - YB) / D[1]
    save('PRINT_spar_joiner_12deg_v66', J, 'HyperPLA', 1.24, f'v6.6: printed V-joiner for two straight 8/6 tubes (12.1 deg each side of y). Hub beam {WB:g} x {HB:g} mm (w x h) through the V vertex at x {V0[0]:.1f}, full-length box-beam arms around the 8.2 bores from |y| {YB:g} to {YE:g}; print flat, 100 % infill, Hyper PLA (or PETG-CF); bond tubes with 30-min epoxy', [0, 0, 1], 'new', dict(vertex=np.round(V0, 2).tolist(), axis_dir=np.round(D, 4).tolist()))
    for s, side in ((1, 'L'), (-1, 'R')):
        v, d = ax(s)
        T = cyl(v + d * tb, v + d * (tb + Lt), 4.0).cut(cyl(v + d * (tb - 1), v + d * (tb + Lt + 1), 3.0))
        save(f'CF_spar_8x6_{side}_v66', T, 'CF', 1.55, f'v6.6: straight pultruded carbon tube 8/6 x {Lt:.0f} mm, |y| {YB:g} -> {YTIP:g} along the wing spar bore (replaces the single kinked 792 mm spar)', None, 'new', dict(length_mm=round(Lt, 1), mass_calc_g=round(math.pi / 4 * 28 * Lt * 1.55e-3, 2)))
        Sl = cyl(v + d * tb, v + d * (tb + Ls), 3.0).cut(cyl(v + d * (tb - 1), v + d * (tb + Ls + 1), 2.0))
        save(f'CF_sleeve_6x4_{side}_v66', Sl, 'CF', 1.55, f'v6.6: straight carbon tube 6/4 x {Ls:.0f} mm bonded inside the {side} spar from its inner end to |y| 150', None, 'new', dict(length_mm=round(Ls, 1), mass_calc_g=round(math.pi / 4 * 20 * Ls * 1.55e-3, 2)))
    H, src = part('H3a_wing_stub'); v0 = H.Volume()
    P = joiner(off=float(os.environ.get('J_CLR', 0.25)), bores=False)
    H2 = H.cut(cyl([547.8, -47.0, 19.6], [547.8, 47.0, 19.6], 5.6)).cut(P)        # old lateral spar tunnel out, joiner pocket in
    for s in (1, -1):
        v, d = ax(s); H2 = H2.cut(cyl(at_y(s, 38.0), at_y(s, 56.0), 4.15))         # straight 8.3 bores through the side walls
    sols = sorted(H2.Solids(), key=lambda q: -q.Volume()); print('H3a solids', [round(q.Volume(), 1) for q in sols][:6], flush=True)
    H2 = sols[0]
    save('H3a_wing_stub_v66', H2, 'LWPLA', 0.62, f'v6.6: lateral spar tunnel removed; pocket for the printed 12 deg V-joiner (+{os.environ.get("J_CLR", "0.25")} mm bond gap); straight 8.3 bores along each wing spar axis through the side walls; dV {(H2.Volume()-v0)/1000:+.2f} cm3; {len(sols)-1} loose slivers dropped', [1, 0, 0], src)

# ------------------------------------------------------------------ W1: spar-bore boss (+ optional key-pocket collar) inside the closed cells, at the slam hot spots
if 'W1' in ARGS:
    RJ = float(os.environ.get('W1_RJ', 5.6)); Y0, Y1 = float(os.environ.get('W1_Y0', 150.0)), float(os.environ.get('W1_Y1', 272.0))
    KEY = os.environ.get('W1_KEY', '0') == '1'
    for side, s in (('L', 1), ('R', -1)):
        W, src = imp(f'{HI}/v65/W1{side}_wing_inboard_v65.brep'), f'v65/W1{side}_wing_inboard_v65.brep'; v0 = W.Volume()
        shells = W.Shells(); vols = [abs(cq.Solid.makeSolid(q).Volume()) for q in shells]; io = int(np.argmax(vols))
        voids = []
        for i, q in enumerate(shells):
            if i == io: continue
            vv = cq.Solid.makeSolid(q)
            if vv.Volume() < 0: vv = cq.Solid(vv.wrapped.Reversed())
            voids.append(vv)
        # bore radius: nearest material to the axis in the y = 200 plane
        p0 = at_y(s, 200.0)
        sc = BRepAlgoAPI_Section(W.wrapped, gp_Pln(gp_Pnt(*p0), gp_Dir(0, 1, 0))); sc.Build()
        pts = np.array([e.positionAt(t).toTuple() for e in cq.Shape.cast(sc.Shape()).Edges() for t in np.linspace(0, 1, 30)])
        rb = float(np.min(np.linalg.norm((pts - p0)[:, [0, 2]], axis=1))); print(side, 'bore r', round(rb, 3), flush=True)
        tool = cyl(at_y(s, s * Y0 if False else Y0), at_y(s, Y1), RJ).cut(cyl(at_y(s, Y0 - 1), at_y(s, Y1 + 1), rb + 0.02))
        for spec in [q for q in os.environ.get('W1_SKIN', '').split(';') if q]:     # local bottom-skin doublers: x0,x1,y0,y1,t (|y|)
            x0, x1, y0, y1, t = [float(q) for q in spec.split(',')]
            tool = tool.fuse(cq.Solid.makeBox(x1 - x0, y1 - y0, t + 0.5, V(x0, y0 if s > 0 else -y1, -0.5)))
        if KEY:   # 1.5 mm collar around the wing-key pocket (x 634.5-651.7, |y| 49.4-72.5, z 10.8-18.8)
            k = cq.Solid.makeBox(17.2 + 3, 23.1 + 1.5, 8.0 + 3, V(634.5 - 1.5, 49.4 if s > 0 else -72.5 - 1.5, 10.8 - 1.5))
            tool = tool.fuse(k)
        add = None
        for vv in voids:
            a = vv.intersect(tool)
            if a.Volume() > 1e-3: add = a if add is None else add.fuse(a)
        S = W.fuse(add) if add is not None else W
        for spec in [q for q in os.environ.get('W1_FILL', '').split(';') if q]:   # solid fills outside the cells: x0,x1,|y0|,|y1|,z0,z1 (notch-root gusset at the flap-cove corner)
            x0, x1, y0, y1, z0, z1 = [float(q) for q in spec.split(',')]
            S = S.fuse(cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0 if s > 0 else -y1, z0)))
        S = S.clean() if os.environ.get('W1_FILL') else S
        if side == 'L' and os.environ.get('W1_CHAN', '1') == '1' and '625,672' in os.environ.get('W1_SKIN', ''):   # I2 (ToF lead) channel through the filled key-root block
            P1, P2 = np.array([660.48, 50.05, 19.23]), np.array([667.16, 74.85, 11.88]); d2 = np.array([0.1443, 0.9895, -0.0082])
            a, b = P1 - 4.0 * (P2 - P1) / np.linalg.norm(P2 - P1), P2 + 10.0 * d2
            S = S.cut(cyl(a, b, 2.0)); S = sorted(S.Solids(), key=lambda q: -q.Volume())[0]
        SUF = os.environ.get('W1_SUF', '')
        if SUF and side == 'R': continue
        save(f'W1{side}_wing_inboard_v66{SUF}', S, 'LWPLA', 0.62, f'v6.6: v6.5 + spar-bore boss r {RJ:g} (bore r {rb:.2f}) over |y| {Y0:g}-{Y1:g} inside the closed cells{" + 1.5 mm key-pocket collar" if KEY else ""}{"; bottom-skin doublers (x0,x1,|y0|,|y1|,t) " + os.environ.get("W1_SKIN") if os.environ.get("W1_SKIN") else ""}{"; flap-cove corner fills (x0,x1,|y0|,|y1|,z0,z1) " + os.environ.get("W1_FILL") if os.environ.get("W1_FILL") else ""}; dV {(S.Volume()-v0)/1000:+.2f} cm3. Material note: print in Hyper PLA if the LW-PLA SF < 2', [0, s, 0], src)

# ------------------------------------------------------------------ wire pass-through holes (from crossings_v66.json), grommet/PTFE-sleeve holes
if 'HOLES' in ARGS:
    import trimesh
    C = json.load(open('crossings_v66.json'))
    # (route, part, z/y window) -> label; the fin skins are grazed by the routes in places, so only the listed plates/ribs get holes
    WANT = [('P5P6', 'H5a_fin_socket', None, 'fin root (H5a/T0)'), ('S3S4B2', 'H5a_fin_socket', None, 'fin root, servo leads'),
            ('P5P6', 'T0_fin_lower_v6', (105, 112), 'fin root plate'), ('S3S4B2', 'T0_fin_lower_v6', (105, 112), 'fin root plate, servo leads'),
            ('P5P6', 'T0_fin_lower_v6', (170, 176), 'internal fin rib z~172'), ('S3S4B2', 'T0_fin_lower_v6', (170, 176), 'internal fin rib z~172, servo leads'),
            ('P5P6', 'T0b_stub_pylon_v65', None, 'pylon base / pylon-nacelle joint'), ('P5P6', 'T0c_nacelle_cr2805_v65', None, 'pylon-nacelle joint (nacelle floor)'),
            ('P5P6', 'H3b_wing_stub', None, 'H3b/H4a joint bulkhead'), ('P5P6', 'H4a_servo_bay_v65', None, 'H3b/H4a joint bulkhead (H4a side)'),
            ('S2', 'H4a_servo_bay_v65', None, 'servo-bay rib'), ('I2', 'H3b_wing_stub', None, 'wing-root wall (J2 / ToF lead)'),
            ('I2', 'W2L_wing_outboard', None, 'outer wing rib'), ('I2', 'W1L_wing_inboard_v65', None, 'inner wing rib')]
    if os.environ.get('HOLES_W1', '0') != '1': WANT = [w for w in WANT if not w[1].startswith('W1L')]
    ONLY = os.environ.get('HOLES_ONLY')
    byp = {}
    for h in C['holes']:
        for r, p, win, lab in WANT:
            if h['route'] == r and h['part'] == p and (win is None or win[0] <= h['center'][2] <= win[1]):
                if h['run_mm'] < 0.45: continue
                if p == 'W1L_wing_inboard_v65' and 45 <= h['center'][1] <= 85 and os.environ.get('W1_CHAN', '1') == '1': continue   # covered by the key-block channel
                byp.setdefault(p, []).append(dict(h, label=lab))
    NAMES = {'H5a_fin_socket': 'H5a_fin_socket', 'T0_fin_lower_v6': 'T0_fin_lower', 'T0b_stub_pylon_v65': 'T0b_stub_pylon', 'T0c_nacelle_cr2805_v65': 'T0c_nacelle_cr2805',
             'H3b_wing_stub': 'H3b_wing_stub', 'H4a_servo_bay_v65': 'H4a_servo_bay', 'W2L_wing_outboard': 'W2L_wing_outboard', 'W1L_wing_inboard_v65': 'W1L_wing_inboard'}
    MAT = {'H5a_fin_socket': ('LWPLA', 0.62, [1, 0, 0]), 'H3b_wing_stub': ('LWPLA', 0.62, [1, 0, 0]), 'H4a_servo_bay': ('LWPLA', 0.62, [1, 0, 0]), 'W2L_wing_outboard': ('LWPLA', 0.62, [0, 1, 0]),
           'T0_fin_lower': ('LWPLA', 0.62, [0, 0, 1]), 'T0b_stub_pylon': ('LWPLA', 0.62, [0, 0, 1]), 'T0c_nacelle_cr2805': ('LWPLA', 0.62, [1, 0, 0]), 'W1L_wing_inboard': ('LWPLA', 0.62, [0, 1, 0])}
    REP = []
    for p, hs in byp.items():
        nm = NAMES[p]
        if ONLY and nm not in ONLY.split(','): continue
        if os.path.exists(f'{OUT}/{nm}_v66.brep'): S, src = imp(f'{OUT}/{nm}_v66.brep'), f'v66/{nm}_v66.brep'
        else: S, src = part(p)
        vs, fs = S.tessellate(0.05, 0.3); TM = trimesh.Trimesh(np.array([v.toTuple() for v in vs]), np.array(fs), process=True)
        v0 = S.Volume(); lab = []
        for h in hs:
            c, d = np.array(h['center'], float), np.array(h['dir'], float); d /= np.linalg.norm(d); r = h['dia'] / 2
            n1 = np.cross(d, [0, 0, 1]) if abs(d[2]) < 0.9 else np.cross(d, [1, 0, 0]); n1 /= np.linalg.norm(n1); n2 = np.cross(d, n1)
            RMIN = {'P5P6': 2.5, 'S3S4B2': 2.0, 'S2': 1.6, 'I2': 1.3, 'B1': 1.6, 'C2': 1.3}[h['route']]
            PQ = trimesh.proximity.ProximityQuery(TM); e = h['run_mm'] / 2 + 1.2
            best = None
            for rr in np.arange(r, RMIN - 1e-6, -0.25):
                for u in np.arange(-8, 8.01, 0.5):
                    for w in np.arange(-8, 8.01, 0.5):
                        if u * u + w * w > 64: continue
                        cc = c + n1 * u + n2 * w
                        ends = np.array([cc + d * e, cc - d * e])
                        ring = np.array([cc + sg * d * e + (n1 * np.cos(t) + n2 * np.sin(t)) * rr for sg in (1, -1) for t in np.linspace(0, 2 * np.pi, 8, endpoint=False)])
                        if TM.contains(ends).any() or TM.contains(ring).any(): continue
                        if not TM.contains(np.array([cc + d * t for t in np.linspace(-e, e, 13)])).any(): continue   # the hole must actually go through material
                        dmin = float(np.min(np.abs(PQ.signed_distance(np.vstack([ends, ring])))))
                        if dmin < 0.5: continue
                        cand = (u * u + w * w, cc)
                        if best is None or cand[0] < best[0]: best = cand
                    if best is not None and best[0] < 0.01: break
                if best is not None: r2 = rr; break
            if best is None: REP.append(f'SKIPPED {nm} {h["label"]} at {np.round(c,1).tolist()}: no clear spot for >= {2*RMIN:g} mm within 8 mm'); print(REP[-1], flush=True); continue
            shift = best[1] - c
            c2 = c + shift; L = 2 * e
            S = S.cut(cyl(c2 - d * L / 2, c2 + d * L / 2, r2)); lab.append(f"{h['label']} {2*r2:.1f} mm at ({c2[0]:.0f},{c2[1]:.0f},{c2[2]:.0f})")
        sols = sorted(S.Solids(), key=lambda q: -q.Volume()); S = sols[0]
        prev = json.load(open(JP)).get(f'{nm}_v66', {}).get('note', '') if os.path.exists(JP) else ''
        prev = prev.split(' | v6.6 wire holes')[0] if 'v6.6 wire holes' in prev and not prev.startswith('v6.6 wire holes') else ('' if prev.startswith('v6.6 wire holes') else prev)
        mat = MAT[nm]
        save(f'{nm}_v66', S, mat[0], mat[1], (prev + ' | ' if prev else '') + f'v6.6 wire holes ({len(lab)}, grommet/PTFE sleeve): ' + '; '.join(lab) + f'; dV {(S.Volume()-v0)/1000:+.3f} cm3', mat[2], src, dict(holes=lab))
    json.dump(REP, open('holes_skipped.json', 'w'))

# ------------------------------------------------------------------ T0c: nacelle-floor hole aligned with the pylon-top hole (the search found no 5 mm spot from the nacelle side)
if 'T0C' in ARGS:
    import trimesh
    S, src = part('T0c_nacelle_cr2805_v65'); v0 = S.Volume(); x, y, r = float(os.environ.get('T0C_X', 1068)), float(os.environ.get('T0C_Y', -10)), float(os.environ.get('T0C_R', 2.75))
    S2 = S.cut(cyl([x, y, 290.0], [x, y, 300.0], r)); sols = sorted(S2.Solids(), key=lambda q: -q.Volume()); S2 = sols[0]
    vs, fs = S2.tessellate(0.05, 0.3); TM = trimesh.Trimesh(np.array([v.toTuple() for v in vs]), np.array(fs), process=True)
    zs = np.arange(291, 300.1, 0.5); col = ''.join('#' if q else '.' for q in TM.contains(np.array([[x, y, z] for z in zs])))
    print('T0c column after cut', col, 'dV', (S2.Volume() - v0) / 1000, flush=True)
    save('T0c_nacelle_cr2805_v66', S2, 'LWPLA', 0.62, f'v6.6 wire holes (1, grommet): pylon-nacelle joint (nacelle floor) {2*r:g} mm at ({x:.0f},{y:.0f},~294), aligned with the T0b top hole; dV {(S2.Volume()-v0)/1000:+.3f} cm3', [1, 0, 0], src, dict(holes=[f'pylon-nacelle joint {2*r:g} mm at ({x:.0f},{y:.0f},294)']))
# ------------------------------------------------------------------ FORCE: holes the search skipped -> cut at the route crossing itself (min grommet size), keep only if it removes material
if 'FORCE' in ARGS:
    C = json.load(open('crossings_v66.json')); SK = json.load(open('holes_skipped.json'))
    NAMES = {'H5a_fin_socket': 'H5a_fin_socket', 'T0_fin_lower_v6': 'T0_fin_lower', 'T0b_stub_pylon_v65': 'T0b_stub_pylon', 'T0c_nacelle_cr2805_v65': 'T0c_nacelle_cr2805',
             'H3b_wing_stub': 'H3b_wing_stub', 'H4a_servo_bay_v65': 'H4a_servo_bay', 'W2L_wing_outboard': 'W2L_wing_outboard', 'W1L_wing_inboard_v65': 'W1L_wing_inboard'}
    RMIN = {'P5P6': 2.5, 'S3S4B2': 2.0, 'S2': 1.6, 'I2': 1.3, 'B1': 1.6, 'C2': 1.3}
    byp = {}
    for line in SK:
        nm = line.split()[1]; xyz = [float(q) for q in line.split('at [')[1].split(']')[0].split(',')]
        h = min([h for h in C['holes'] if NAMES.get(h['part']) == nm], key=lambda h: np.linalg.norm(np.array(h['center']) - xyz))
        if nm == 'T0c_nacelle_cr2805': continue          # already has the forced, T0b-aligned hole from the T0C section
        byp.setdefault(nm, []).append(h)
    REPF = []
    for nm, hs in byp.items():
        S = imp(f'{OUT}/{nm}_v66.brep'); v0 = S.Volume(); lab = []
        for h in hs:
            c, d = np.array(h['center'], float), np.array(h['dir'], float); d /= np.linalg.norm(d); r = RMIN[h['route']]; L = h['run_mm'] + 3.0
            S2 = S.cut(cyl(c - d * L / 2, c + d * L / 2, r)); S2 = sorted(S2.Solids(), key=lambda q: -q.Volume())[0]; dv = (S.Volume() - S2.Volume())
            if dv < 0.5: REPF.append(f'{nm}: route {h["route"]} at {np.round(c,1).tolist()} passes through no wall here (no hole needed)'); continue
            S = S2; lab.append(f"{h['route']} {2*r:.1f} mm at ({c[0]:.0f},{c[1]:.0f},{c[2]:.0f}) [-{dv:.0f} mm3]")
        if not lab: continue
        J0 = json.load(open(JP))[f'{nm}_v66']; M = dict(J0.get('holes') or [])  if False else None
        save(f'{nm}_v66', S, J0['material'], J0['rho'], J0['note'] + f' | v6.6 forced wire holes at the route crossing ({len(lab)}): ' + '; '.join(lab) + f'; dV {(S.Volume()-v0)/1000:+.3f} cm3',
             J0['up'], J0['source'], dict(holes=(J0.get('holes') or []) + lab))
    json.dump(REPF, open('holes_forced_report.json', 'w'), indent=1); print('\n'.join(REPF))
print('MAKE_V66_DONE', ARGS)
