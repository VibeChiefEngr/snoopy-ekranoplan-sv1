"""Priority 2: 3D take-apart airframe (CadQuery). Exports per-part STEP/STL, assembly STEP, manifest.json."""
import os, sys, json, math, time
sys.path.insert(0, os.path.dirname(__file__))
from params import *
import cadquery as cq
from cadquery import Vector as V

ROOT = os.path.join(os.path.dirname(__file__), '..')
OSTEP = os.path.join(ROOT, 'cad_out/step'); OSTL = os.path.join(ROOT, 'cad_out/stl')
os.makedirs(OSTEP, exist_ok=True); os.makedirs(OSTL, exist_ok=True)
T0 = time.time()
def log(*a):
    print(f'[{time.time() - T0:6.1f}s]', *a, flush=True)

# ======================= generic helpers =======================
def wire3(pts):
    return cq.Wire.makePolygon([V(*p) for p in pts], close=True)

def _ring_wire(coords, mapper):
    P = np.array(coords[:-1])
    c = P.mean(axis=0); r = np.linalg.norm(P - c, axis=1)
    if len(P) >= 24 and r.std() < 0.01 * r.mean():      # true circle -> exact circle edge (small STEP)
        p0 = np.array(mapper(*c)); p1 = np.array(mapper(c[0], c[1] + 1)); p2 = np.array(mapper(c[0] + 1, c[1]))
        n = np.cross(p2 - p0, p1 - p0)
        return cq.Wire.assembleEdges([cq.Edge.makeCircle(float(r.mean()), V(*p0), V(*n))])
    return wire3([mapper(x, y) for x, y in P])

def face_from_poly(poly, mapper):
    poly = poly.simplify(0.03, preserve_topology=True)
    outer = _ring_wire(list(poly.exterior.coords), mapper)
    inners = [_ring_wire(list(r.coords), mapper) for r in poly.interiors]
    return cq.Face.makeFromWires(outer, inners)

def extrude_poly(poly, mapper, vec):
    polys = getattr(poly, 'geoms', [poly])
    sols = [cq.Solid.extrudeLinear(face_from_poly(p, mapper), V(*vec)) for p in polys if p.area > 1]
    return sols[0] if len(sols) == 1 else cq.Compound.makeCompound(sols)

def ruled(profiles):
    return cq.Solid.makeLoft([wire3(p) for p in profiles], True)

def cyl_between(p0, p1, r, ri=0.0):
    p0, p1 = V(*p0), V(*p1); d = p1 - p0
    s = cq.Solid.makeCylinder(r, d.Length, p0, d.normalized())
    if ri > 0:
        s = s.cut(cq.Solid.makeCylinder(ri, d.Length, p0, d.normalized()))
    return s

def bx(x0, x1, y0, y1, z0, z1):
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))

def compound(lst):
    return cq.Compound.makeCompound([s for s in lst if s is not None])

# ======================= built-up wing =======================
def af_band(chord, x0, x1, kind='clarky14', which='top', t=None, n=14):
    """profile (x,z) list: full-thickness slice (which='full') or a sheet of thickness t on top/bot."""
    xs = np.linspace(x0, x1, n)
    if kind == 'clarky14':
        xu, yu, yl = AF_X, AF_YU, AF_YL
    else:
        xu, yu, yl = naca00(int(kind[-2:]) / 100.0); off = -yl.max() if False else (-yl).max(); yu, yl = yu + off, yl + off
    up = np.interp(xs / chord, xu, yu) * chord; lo = np.interp(xs / chord, xu, yl) * chord
    if which == 'full':
        return list(zip(xs, up)) + list(zip(xs[::-1], lo[::-1]))
    if which == 'top':
        return list(zip(xs, up)) + list(zip(xs[::-1], up[::-1] - t))
    return list(zip(xs, lo + t)) + list(zip(xs[::-1], lo[::-1]))

def built_up_surface(ribs, stations, place, kind, caps_x, cap, sleeves=(), le=True, dbox=True, te=True, skin_n=40):
    """ribs: list of (station, chord, xle, parts[(nm,poly)], thickness)
    place(x, z, s) -> 3D point for rib-plane coords at station s.
    Returns dict(structure=[solids], skin=solid, mass_items=[(material, volume_mm3)])."""
    solids = []; mass = []
    for s, c, xle, parts, t, mat in ribs:
        for nm, p in parts:
            m = 'balsa1.6' if mat.startswith('balsa1.6') else mat
            mat_this = mat if nm != 'A' else ('balsa1.6' if 'naca' in kind else 'balsa2.4')
            sol = extrude_poly(p, lambda x, z, s=s, xle=xle: place(xle + x, z, s - t / 2), place_vec(place, t))
            solids.append(sol); mass.append((mat_this, p.area * t, 'rib'))
    # spanwise members between consecutive stations of the surface
    s0, s1 = stations[0], stations[-1]
    def chord_xle(s):
        for st, c, xle, *_ in ribs:
            pass
        return None
    return solids, mass

def place_vec(place, t):
    a = np.array(place(0, 0, 0)); b = np.array(place(0, 0, t))
    return tuple(b - a)

def member(prof_fn, s0, s1, place):
    """ruled loft of a (x,z) profile generated at stations s0, s1."""
    p0 = [place(x, z, s0) for x, z in prof_fn(s0)]
    p1 = [place(x, z, s1) for x, z in prof_fn(s1)]
    return ruled([p0, p1])

def loft_area_vol(sol):
    return sol.Volume()

# ---- wing geometry functions (station = y, rib-plane coords x from rib LE, z up) ----
def wing_place(side):
    return lambda x, z, y: (X_WLE + x, side * y, z)

def wing_x0(y):
    return xle_at(y)

def wing_members(y0, y1, side, sleeve=None, mass=None, tag=''):
    """spar caps, rear spar, LE stock, TE sheets, D-box sheets, (sleeve) for one bay range."""
    P = wing_place(side); out = []
    def add(sol, mat, kind):
        out.append(sol); mass.append((mat, abs(sol.Volume()), kind))
    def cap_prof(top):
        def f(y):
            c = chord_at(y); xs = X_SPAR * c + xle_at(y)
            zb, zt = zrange(airfoil_poly(c).buffer(-T_SHEET, join_style=1), X_SPAR * c)
            z0 = zt - CAP if top else zb
            return [(xs - CAP / 2, z0), (xs + CAP / 2, z0), (xs + CAP / 2, z0 + CAP), (xs - CAP / 2, z0 + CAP)]
        return f
    add(member(cap_prof(True), y0, y1, P), 'spruce', 'spar cap'); add(member(cap_prof(False), y0, y1, P), 'spruce', 'spar cap')
    def rs(y):
        c = chord_at(y); xr = X_RSPAR * c + xle_at(y)
        return [(xr - RS_W / 2, 0), (xr + RS_W / 2, 0), (xr + RS_W / 2, RS_H), (xr - RS_W / 2, RS_H)]
    add(member(rs, y0, y1, P), 'basswood', 'rear spar')
    def lep(y):
        c = chord_at(y); return [(x + xle_at(y), z) for x, z in af_band(c, 0.0, X_NOSE, which='full', n=8)]
    add(member(lep, y0, y1, P), 'balsa_hard', 'LE stock')
    for which in ('top', 'bot'):
        def dbx(y, which=which):
            c = chord_at(y); return [(x + xle_at(y), z) for x, z in af_band(c, X_NOSE, X_SPAR * c + CAP / 2, which=which, t=T_SHEET)]
        add(member(dbx, y0, y1, P), 'balsa1.6', 'D-box sheet')
        def tes(y, which=which):
            c = chord_at(y); return [(x + xle_at(y), z) for x, z in af_band(c, c - TE_SHEET_W, c - 0.3, which=which, t=T_SHEET, n=6)]
        add(member(tes, y0, y1, P), 'balsa1.6', 'TE sheet')
    if sleeve:
        a, b = sleeve
        def axis(y):
            c = chord_at(y); xs = X_SPAR * c + xle_at(y)
            zb, zt = zrange(airfoil_poly(c).buffer(-T_SHEET, join_style=1), X_SPAR * c)
            return (X_WLE + xs, side * y, 0.5 * (zb + zt))
        add(cyl_between(axis(a), axis(b), TUBE_OD / 2, TUBE_OD / 2 - 1.0), 'carbon', 'sleeve 10x8')
    return out

def wing_skin(y0, y1, side):
    P = wing_place(side)
    def full(y):
        c = chord_at(y); return [(x + xle_at(y), z) for x, z in af_band(c, 0.0, c, which='full', n=36)]
    return member(full, y0, y1, P)

def build_wing(mass_by_part):
    log('wing ribs')
    res = {}
    W = wing_ribs()
    for grp, side in (('wing_center', 0), ('wing_panel_L', 1), ('wing_panel_R', -1)):
        sols = []; mass = []
        sides = (1, -1) if grp == 'wing_center' else (side,)
        for r in W:
            if (grp == 'wing_center') != (r['panel'] == 'center'):
                continue
            rr = make_rib(r['chord'], **r['kw'])
            for sd in sides:
                if r['name'] == 'C0' and sd == -1:
                    continue
                for nm, p in rr['parts']:
                    mat = r['material'] if nm != 'A' else r['aft_material']
                    t = T_PLY if mat == 'ply3' else T_RIB
                    y = r['y']
                    yy = y + (t / 2 if (r['name'] == 'C3') else (-t / 2 if r['name'] == 'W1' else 0))  # ply joint ribs face to face
                    if r['name'] == 'C3': yy = y - t / 2
                    if r['name'] == 'W1': yy = y + t / 2
                    if r['name'] == 'W9': yy = y - t / 2
                    xl = xle_at(y)
                    mp = lambda x, z, xl=xl, yy=yy, sd=sd, t=t: (X_WLE + xl + x, sd * (yy - t / 2), z)
                    sols.append(extrude_poly(p, mp, (0, sd * t, 0)))
                    mass.append((mat, p.area * t, 'rib'))
                    if nm == 'A' and r.get('aft_qty', 2) == 4:   # doubled end ribs between flap & aileron
                        mp2 = lambda x, z, xl=xl, yy=yy, sd=sd, t=t: (X_WLE + xl + x, sd * (yy + t / 2), z)
                        sols.append(extrude_poly(p, mp2, (0, sd * t, 0))); mass.append((mat, p.area * t, 'rib'))
        if grp == 'wing_center':
            for sd in (1, -1):
                sols += wing_members(0.0 if sd == 1 else 0.0, 150.0 - T_PLY, sd, sleeve=(8.0, 150.0), mass=mass)
            skins = [wing_skin(0, 150, 1), wing_skin(0, 150, -1)]
            # joiner rods (8 mm, 8x6 tube), drawn here; dowels
            for sd in (1, -1):
                def axis(y):
                    c = chord_at(y); xs = X_SPAR * c + xle_at(y)
                    zb, zt = zrange(airfoil_poly(c).buffer(-T_SHEET, join_style=1), X_SPAR * c)
                    return (X_WLE + xs, sd * y, 0.5 * (zb + zt))
                j = cyl_between(axis(10.0), axis(SLEEVE_END_Y - 2), 4.0, 3.0); sols.append(j); mass.append(('carbon', j.Volume(), 'joiner 8x6'))
                d = cyl_between((X_WLE - 15, sd * 40, 22), (X_WLE + 25, sd * 40, 22), 2.5); sols.append(d); mass.append(('carbon', d.Volume(), 'wing dowel 5mm'))
        else:
            sols += wing_members(150.0 + T_PLY, SEMI, side, sleeve=(150.0 + T_PLY, SLEEVE_END_Y), mass=mass)
            # anti-rotation pin 4 mm (sticks out of the panel root into the CS joint rib)
            c = chord_at(150); xp = X_WLE + xle_at(150) + 0.56 * c
            zr = zrange(airfoil_poly(c), 0.56 * c)
            pn = cyl_between((xp, side * 120, 0.5 * sum(zr)), (xp, side * 200, 0.5 * sum(zr)), PIN_D / 2)
            sols.append(pn); mass.append(('carbon', pn.Volume(), 'pin 4mm'))
            skins = [wing_skin(150, SEMI, side)]
        res[grp] = dict(structure=compound(sols), skin=compound(skins), mass=mass)
        log(grp, len(sols), 'solids')
    return res

# ======================= tail (built-up) =======================
def build_tail():
    log('tail')
    out = {}
    # tailplane: ribs in XZ planes at y, LE sweep 30
    T = TAIL; tanl = math.tan(math.radians(T['sweep']))
    def c_at(y): return T['cr'] + (T['ct'] - T['cr']) * abs(y) / (T['b'] / 2)
    def x_at(y): return T['x_le'] + tanl * abs(y)
    sols = []; mass = []
    for r in tail_ribs():
        rr = make_rib(r['chord'], **r['kw'])
        for sd in ((1,) if r['y'] == 0 else (1, -1)):
            for nm, p in rr['parts']:
                mat = r['material'] if nm != 'A' else r['aft_material']
                t = T_PLY if mat == 'ply3' else T_SHEET
                xl = x_at(r['y']); y = r['y']
                mp = lambda x, z, xl=xl, y=y, sd=sd, t=t: (xl + x, sd * y - t / 2, T['z'] + z)
                sols.append(extrude_poly(p, mp, (0, t, 0))); mass.append((mat, p.area * t, 'rib'))
    skins = []
    kind = T['kind']; th = int(kind[-2:]) / 100
    for sd in (1, -1):
        P = lambda x, z, y, sd=sd: (x, sd * y, T['z'] + z)
        def full(y): c = c_at(y); return [(x + x_at(y), z) for x, z in af_band(c, 0, c, kind=kind, which='full', n=30)]
        skins.append(member(full, 0, T['b'] / 2, P))
        def capf(top):
            def f(y):
                c = c_at(y); xs = 0.25 * c + x_at(y); zb, zt = zrange(airfoil_poly(c, kind), 0.25 * c)
                cp = IN / 8; z0 = zt - cp if top else zb
                return [(xs - cp / 2, z0), (xs + cp / 2, z0), (xs + cp / 2, z0 + cp), (xs - cp / 2, z0 + cp)]
            return f
        for top in (True, False):
            m = member(capf(top), 0, T['b'] / 2, P); sols.append(m); mass.append(('spruce', m.Volume(), 'spar cap'))
        def lep(y): c = c_at(y); return [(x + x_at(y), z) for x, z in af_band(c, 0, X_NOSE, kind=kind, which='full', n=6)]
        m = member(lep, 0, T['b'] / 2, P); sols.append(m); mass.append(('balsa_hard', m.Volume(), 'LE'))
        def hs(y):  # 1/8 false spar + elevator LE sheet (approx as one 6.4 mm wide member)
            c = c_at(y); return [(x + x_at(y), z) for x, z in af_band(c, T['x_hinge'] * c - IN / 8, T['x_hinge'] * c + IN / 8, kind=kind, which='full', n=4)]
        m = member(hs, 0, T['b'] / 2, P); sols.append(m); mass.append(('balsa1.6', m.Volume() * 0.5, 'false spar/hinge'))
        def tes(y): c = c_at(y); return [(x + x_at(y), z) for x, z in af_band(c, c - TE_SHEET_W, c - 0.3, kind=kind, which='full', n=5)]
        m = member(tes, 0, T['b'] / 2, P); sols.append(m); mass.append(('balsa1.6', m.Volume() * 0.6, 'TE'))
    out['tailplane'] = dict(structure=compound(sols), skin=compound(skins), mass=mass)
    # fin: horizontal ribs (XY planes) at z
    sols = []; mass = []
    for r in fin_ribs():
        rr = make_rib(r['chord'], **r['kw'])
        off = (int(FIN['kind'][-2:]) / 100) * r['chord'] / 2
        for nm, p in rr['parts']:
            mat = r['material'] if nm != 'A' else r['aft_material']
            t = T_PLY if mat == 'ply3' else T_SHEET
            z0 = r['z'] - (0 if r['name'] == 'V0' else (t if r['name'] == 'V4' else t / 2))
            mp = lambda x, z, xl=r['x_le'], z0=z0, off=off: (xl + x, z - off, z0)
            sols.append(extrude_poly(p, mp, (0, 0, t))); mass.append((mat, p.area * t, 'rib'))
    def fx(z): f = (z - FIN['z_root']) / FIN['h']; return FIN['x_le_root'] + f * (FIN['x_le_top'] - FIN['x_le_root'])
    def fc(z): f = (z - FIN['z_root']) / FIN['h']; return FIN['c_root'] + f * (FIN['c_top'] - FIN['c_root'])
    kind = FIN['kind']
    def P(x, yy, z): return (x, yy, z)
    def fin_member(prof):
        p0 = [(x, y, FIN['z_root']) for x, y in prof(FIN['z_root'])]
        p1 = [(x, y, FIN['z_top']) for x, y in prof(FIN['z_top'])]
        return ruled([p0, p1])
    def shifted(c, pts):
        off = (int(kind[-2:]) / 100) * c / 2
        return [(x, z - off) for x, z in pts]
    skin = fin_member(lambda z: [(x + fx(z), y) for x, y in shifted(fc(z), af_band(fc(z), 0, fc(z), kind=kind, which='full', n=30))])
    for top in (True, False):
        def capf(z, top=top):
            c = fc(z); xs = 0.25 * c + fx(z); zb, zt = zrange(airfoil_poly(c, kind), 0.25 * c); off = (int(kind[-2:]) / 100) * c / 2
            cp = IN / 8; z0 = (zt - cp if top else zb) - off
            return [(xs - cp / 2, z0), (xs + cp / 2, z0), (xs + cp / 2, z0 + cp), (xs - cp / 2, z0 + cp)]
        m = fin_member(capf); sols.append(m); mass.append(('spruce', m.Volume(), 'spar cap'))
    m = fin_member(lambda z: [(x + fx(z), y) for x, y in shifted(fc(z), af_band(fc(z), 0, X_NOSE, kind=kind, which='full', n=6))])
    sols.append(m); mass.append(('balsa_hard', m.Volume(), 'LE'))
    m = fin_member(lambda z: [(x + fx(z), y) for x, y in shifted(fc(z), af_band(fc(z), fc(z) - TE_SHEET_W, fc(z) - 0.3, kind=kind, which='full', n=5))])
    sols.append(m); mass.append(('balsa1.6', m.Volume() * 0.6, 'TE'))
    # 2 carbon pins 4 mm from fin root into hull socket
    for xf in (0.15, 0.55):
        x = FIN['x_le_root'] + xf * FIN['c_root']
        pn = cyl_between((x, 0, FIN['z_root'] - 12), (x, 0, FIN['z_root'] + 40), 2.0); sols.append(pn); mass.append(('carbon', pn.Volume(), 'fin pin'))
    out['fin'] = dict(structure=compound(sols), skin=skin, mass=mass)
    return out

# ======================= printed hull =======================
NEXP = 2.6
def sec_pts(x, w, h, zc, n=56):
    pts = []
    for k in range(n):
        th = 2 * math.pi * k / n
        c, s = math.cos(th), math.sin(th)
        y = (w / 2) * math.copysign(abs(c) ** (2 / NEXP), c)
        z = zc + (h / 2) * math.copysign(abs(s) ** (2 / NEXP), s)
        pts.append(V(x, y, z))
    return pts

def sec_wire(x, inset=0.0):
    w, h, zb = hull_sec(x)
    pts = sec_pts(x, w - 2 * inset, h - 2 * inset, zb + h / 2)
    return cq.Wire.assembleEdges([cq.Edge.makeSpline(pts, periodic=True)])

def hull_loft(x0, x1, inset=0.0, n=4):
    xs = np.linspace(x0, x1, n)
    return cq.Solid.makeLoft([sec_wire(x, inset) for x in xs], False)

def prism(x0, x1, inset):
    w, h, zb = hull_sec(0.5 * (x0 + x1))
    pts = sec_pts(x0, w - 2 * inset, h - 2 * inset, zb + h / 2)
    wi = cq.Wire.assembleEdges([cq.Edge.makeSpline(pts, periodic=True)])
    return cq.Solid.extrudeLinear(cq.Face.makeFromWires(wi), V(x1 - x0, 0, 0))

FL_W, FL_SCREW, FL_INS = 8.0, 3.0, 4.5
INSERT_D = 4.0      # M3 x 4 mm short heat-set insert (CNC Kitchen style) -> 4.0 mm hole
def flange_holes(xj):
    w, h, zb = hull_sec(xj); zc = zb + h / 2; a = w / 2 - WALL; b = h / 2 - WALL
    pts = []
    for sz in (1, -1):
        zh = sz * 0.30 * b
        yb = a * (1 - abs(zh / b) ** NEXP) ** (1 / NEXP)
        for sy in (1, -1):
            pts.append((sy * (yb - FL_W / 2 - 0.5), zc + zh))
    keys = [(0.0, zc + b - FL_W / 2 - 0.8), (0.0, zc - b + FL_W / 2 + 0.8)]
    return pts, keys

def wing_cut_solid(clear=0.4):
    """wing volume inside the hull (|y|<=75) + clearance; used for the saddle."""
    def prof(y):
        c = chord_at(y); poly = airfoil_poly(c).buffer(clear, join_style=2)
        poly = poly.simplify(0.05)
        return poly, xle_at(y)
    secs = []
    for y in (-75.0, 0.0, 75.0):
        poly, xl = prof(y)
        pts = [(X_WLE + xl + x, y, z) for x, z in list(poly.exterior.coords)[:-1]]
        secs.append(pts)
    # ruled loft needs equal vertex counts -> resample
    def resample(pts, n=120):
        P = np.array(pts); P = np.vstack([P, P[:1]]); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        s = np.linspace(0, d[-1], n, endpoint=False)
        return [tuple(np.interp(si, d, P[:, k]) for k in range(3)) for si in s]
    secs = [resample(s) for s in secs]
    # align start points (leftmost x)
    al = []
    for s in secs:
        i = int(np.argmin([p[0] for p in s])); al.append(s[i:] + s[:i])
    return cq.Solid.makeLoft([wire3(s) for s in al], True)

CLEAN = {}
def build_hull():
    log('hull')
    parts = {}
    wing = wing_cut_solid()
    xs_belly = (X_WLE - 5.0, SEG_X[5])
    for i in range(N_SEG):
        x0, x1 = SEG_X[i], SEG_X[i + 1]
        outer = hull_loft(x0, x1, 0.0, 5 if i in (0, N_SEG - 1) else 3)
        xi0 = x0 + (3.0 if i == 0 else 0.0); xi1 = x1 - (3.0 if i == N_SEG - 1 else 0.0)
        inner = hull_loft(xi0, xi1, WALL, 5 if i in (0, N_SEG - 1) else 3)
        seg = outer.cut(inner)
        CLEAN[i + 1] = seg
        # joint flanges: rear (screw side) and front (insert side)
        if i < N_SEG - 1:
            r = prism(x1 - FL_SCREW, x1, WALL * 0.5).cut(prism(x1 - FL_SCREW, x1, WALL + FL_W))
            pts, keys = flange_holes(x1)
            for (y, z) in pts:
                r = r.cut(cyl_between((x1 - 10, y, z), (x1 + 1, y, z), M3_CLR / 2))
            for (y, z) in keys:
                r = r.cut(cyl_between((x1 - 10, y, z), (x1 + 1, y, z), 2.25))
            seg = seg.fuse(r)
        if i > 0:
            r = prism(x0, x0 + FL_INS, WALL * 0.5).cut(prism(x0, x0 + FL_INS, WALL + FL_W))
            pts, keys = flange_holes(x0)
            for (y, z) in pts:
                r = r.cut(cyl_between((x0 - 1, y, z), (x0 + FL_INS + 1, y, z), INSERT_D / 2))
            seg = seg.fuse(r)
            for (y, z) in keys:   # printed alignment pegs 4 mm x 3 mm
                seg = seg.fuse(cyl_between((x0 - 3.0, y, z), (x0 + 1.0, y, z), 2.0))
        parts[f'hull_seg{i + 1}'] = seg
    log('hull segments lofted')
    # ---- seg1: EDF pads (bow EDF-assist engines) ----
    s = parts['hull_seg1']
    for sy in (1, -1):
        x0 = EDF['x0'] + 25; x1 = x0 + 70; y = sy * EDF['y']
        w, h, zb = hull_sec(x0 + 35); zc = zb + h / 2
        ztop = zc + (h / 2) * (1 - (abs(EDF['y']) / (w / 2)) ** NEXP) ** (1 / NEXP)
        EDF.setdefault('z_pad', {})[sy] = ztop + 4.0
        pad = bx(x0, x1, y - 9, y + 9, ztop - 10, ztop + 4.0)
        for xx in (x0 + 12, x1 - 12):
            pad = pad.cut(cyl_between((xx, y, ztop - 11), (xx, y, ztop + 5), INSERT_D / 2))
        s = s.fuse(pad)
    parts['hull_seg1'] = s
    # ---- wing saddle + belly pans (segments 4, 5) ----
    saddle_lo = bx(xs_belly[0], xs_belly[1] + 0.01, -200, 200, -100, 0.0)
    for k in (4, 5):
        seg = parts[f'hull_seg{k}']
        belly = seg.intersect(saddle_lo)
        upper = seg.cut(saddle_lo).cut(wing)
        parts[f'hull_seg{k}'] = upper
        parts[f'belly_pan{k - 3}'] = belly
    log('saddle cut')
    # wing bolt bosses (rear, x = X_WLE + 0.80 c), insert bosses above the wing; belly pillars below
    xb = X_WLE + 0.80 * CR
    zr = zrange(airfoil_poly(CR), 0.80 * CR)
    for sy in (1, -1):
        y = sy * 48.0
        w, h, zb = hull_sec(xb)
        boss = cyl_between((xb, y, zr[1] + 0.4), (xb, y, zr[1] + 12), 5.0).fuse(bx(xb - 2, xb + 2, min(y, sy * (w / 2 - 0.5)), max(y, sy * (w / 2 - 0.5)), zr[1] + 0.4, zr[1] + 12))
        boss = boss.cut(cyl_between((xb, y, zr[1]), (xb, y, zr[1] + 7), INSERT_D / 2))
        parts['hull_seg5'] = parts['hull_seg5'].fuse(boss)
        pil = cyl_between((xb, y, -30 + 0.3), (xb, y, -0.4), 4.0).cut(cyl_between((xb, y, -40), (xb, y, 1), M3_CLR / 2))
        parts['belly_pan2'] = parts['belly_pan2'].fuse(pil).cut(cyl_between((xb, y, -40), (xb, y, 1), M3_CLR / 2))
        # belly front screws into wing ply plates (WBP) at X_WLE+60
        xf = X_WLE + 60
        pil = cyl_between((xf, y, -30 + 0.3), (xf, y, -0.4), 4.0).cut(cyl_between((xf, y, -40), (xf, y, 1), M3_CLR / 2))
        parts['belly_pan1'] = parts['belly_pan1'].fuse(pil).cut(cyl_between((xf, y, -40), (xf, y, 1), M3_CLR / 2))
    # front wing dowel sockets in seg4: block with 5.2 mm holes at X_WLE-25..-5
    for sy in (1, -1):
        blk = bx(X_WLE - 28, X_WLE - 4, sy * 32 - 7, sy * 32 + 7 + sy * 0, 12, 32) if False else bx(X_WLE - 28, X_WLE - 4, min(sy * 33, sy * 47), max(sy * 33, sy * 47), 14, 30)
        blk = blk.cut(cyl_between((X_WLE - 30, sy * 40, 22), (X_WLE, sy * 40, 22), 2.6))
        parts['hull_seg4'] = parts['hull_seg4'].fuse(blk)
    log('bosses')
    # ---- hatches: seg4 (avionics) and seg5 (battery) ----
    for k, (a, b) in ((4, (SEG_X[3] + 12, SEG_X[4] - 12)), (5, (SEG_X[4] + 12, SEG_X[5] - 12))):
        w, h, zb = hull_sec(0.5 * (a + b)); zc = zb + h / 2
        hy = 42.0
        cut = bx(a, b, -hy, hy, zc + 30, zc + 200)
        seg = parts[f'hull_seg{k}']
        hatch = CLEAN[k].intersect(bx(a + 0.3, b - 0.3, -hy + 0.3, hy - 0.3, zc + 30, zc + 200))
        log('hatch vol', hatch.Volume())
        # ledge under the opening edge inside the hull (6 mm wide, 1.5 mm thick)
        ring = bx(a - 6, b + 6, -hy - 6, hy + 6, zc + 25, zc + 200).cut(bx(a, b, -hy, hy, zc + 20, zc + 210))
        ledge = ring.intersect(hull_loft(a - 8, b + 8, WALL * 0.5, 3)).cut(hull_loft(a - 8, b + 8, WALL + 1.5, 3))
        seg2 = seg.cut(cut).fuse(ledge)
        log('seg', k, 'vol before/after hatch', seg.Volume(), seg2.Volume(), 'ledge', ledge.Volume())
        seg = seg2
        # 2 magnets 6x3 pockets in ledge front/back
        for xm in (a - 3, b + 3):
            w2, h2, zb2 = hull_sec(xm); ztop = zb2 + h2 - WALL
            seg = seg.cut(cyl_between((xm, 0, ztop - 4.0), (xm, 0, ztop + 0.1), 3.1))
        parts[f'hull_seg{k}'] = seg
        parts[f'hatch{k - 3}'] = hatch
    log('hatches')
    # ---- fin socket on seg7/seg8 ----
    fx0, fx1 = FIN['x_le_root'] + 10, FIN['x_le_root'] + FIN['c_root'] - 40
    zr0 = FIN['z_root']
    for k in (7, 8):
        a, b = SEG_X[k - 1], SEG_X[k]
        lo_, hi_ = max(fx0, a + (FL_INS if k > 1 else 0) + 0.5), min(fx1, b - FL_SCREW - 0.5)
        if hi_ <= lo_:
            continue
        seg = parts[f'hull_seg{k}']
        seg = seg.cut(bx(lo_ - 0.01, hi_ + 0.01, -9, 9, zr0, zr0 + 60))   # recess for 3 mm ply root rib
        blk = bx(lo_, hi_, -10, 10, zr0 - 12, zr0).intersect(hull_loft(a, b, WALL * 0.5, 3))
        for xf in (0.15, 0.55):
            x = FIN['x_le_root'] + xf * FIN['c_root']
            if lo_ < x < hi_:
                blk = blk.cut(cyl_between((x, 0, zr0 - 13), (x, 0, zr0 + 1), 2.15))
        for x in (FIN['x_le_root'] + 0.32 * FIN['c_root'], FIN['x_le_root'] + 0.75 * FIN['c_root']):
            if lo_ + 5 < x < hi_ - 5:
                blk = blk.cut(cyl_between((x, 0, zr0 - 7), (x, 0, zr0 + 1), INSERT_D / 2))
        parts[f'hull_seg{k}'] = seg.fuse(blk)
    log('fin socket')
    return parts

# ======================= other printed parts =======================
def build_edf_nacelles():
    out = {}
    R = EDF['housing_od'] / 2 + 0.3; Ro = R + 1.6
    for sy, nm in ((1, 'edf_nacelle_L'), (-1, 'edf_nacelle_R')):
        zp = EDF['z_pad'][sy]; zax = zp + 6 + Ro
        y = sy * EDF['y']; x0 = EDF['x0']; L = EDF['nacelle_len']
        tube = cyl_between((x0, y, zax), (x0 + L, y, zax), Ro, R)
        lip = cyl_between((x0 - 6, y, zax), (x0, y, zax), Ro + 1.2, R - 1.5)  # rounded intake ring
        stop = cyl_between((x0 + 18 + EDF['housing_len'], y, zax), (x0 + 21 + EDF['housing_len'], y, zax), R, R - 3)  # housing stop ring
        pyl = bx(EDF['x0'] + 25, EDF['x0'] + 95, y - 8, y + 8, zp, zax - R + 0.5).cut(cyl_between((x0, y, zax), (x0 + L, y, zax), R))
        for xx in (EDF['x0'] + 37, EDF['x0'] + 83):
            pyl = pyl.cut(cyl_between((xx, y, zp - 1), (xx, y, zp + 30), M3_CLR / 2))
        out[nm] = tube.fuse(lip).fuse(stop).fuse(pyl)
    return out

def build_pod():
    T = TAIL
    zt = T['z'] + int(T['kind'][-2:]) / 100 * T['cr']
    R = POD['d'] / 2; zax = zt + R + 2
    x0 = T['x_le'] - 55; x1 = x0 + POD['len']
    shell = cyl_between((x0, 0, zax), (x1, 0, zax), R, R - 1.2)
    fw = cyl_between((x0, 0, zax), (x0 + 3, 0, zax), R)
    for (dy, dz) in ((8, 0), (-8, 0), (0, 9.5), (0, -9.5)):   # 16/19 mm X-mount (2216)
        fw = fw.cut(cyl_between((x0 - 1, dy, zax + dz), (x0 + 4, dy, zax + dz), 1.65))
    fw = fw.cut(cyl_between((x0 - 1, 0, zax), (x0 + 4, 0, zax), 4.5))
    base = bx(x0 + 30, x1 - 10, -12, 12, zt - 0.0, zax - R + 3).cut(cyl_between((x0, 0, zax), (x1, 0, zax), R - 1.2))
    for xx in (x0 + 45, x1 - 25):
        base = base.cut(cyl_between((xx, 0, zt - 1), (xx, 0, zt + 10), M3_CLR / 2))
    POD['zax'] = zax; POD['x0'] = x0
    return {'tail_motor_pod': shell.fuse(fw).fuse(base)}

def build_floats():
    out = {}
    L, Wd, Dp = 240.0, 26.0, 38.0
    xt = X_WLE + xle_at(SEMI) - 4.0
    def fsec(x, inset):
        f = (x - xt) / L
        k = max(0.0, math.sin(math.pi * min(max(f, 0), 1) ** 0.75)) ** 0.6
        hw = max(Wd / 2 * k, 3.0) - inset; dp = max(Dp * (0.35 + 0.65 * k), 8.0) - inset
        pts = []
        for j in range(32):
            th = 2 * math.pi * j / 32
            c, s_ = math.cos(th), math.sin(th)
            zz = (dp * s_) if s_ < 0 else (2.0 - inset * 0.5) * s_   # deep keel below, 2 mm crown on top
            pts.append((hw * c, -2.5 + zz))
        return pts
    for sy, nm in ((1, 'float_L'), (-1, 'float_R')):
        yc = sy * (SEMI - 5.0)
        def wires(inset, xa, xb, n=9):
            out_ = []
            for x in np.linspace(xa, xb, n):
                pts = [V(x, yc + py, pz) for py, pz in fsec(x, inset)]
                out_.append(cq.Wire.assembleEdges([cq.Edge.makeSpline(pts, periodic=True)]))
            return out_
        outer = cq.Solid.makeLoft(wires(0.0, xt + 1.0, xt + L - 1.0), False)
        inner = cq.Solid.makeLoft(wires(1.0, xt + 4, xt + L - 4), False)
        sol = outer.cut(inner)
        # top deck (closed) + outboard endplate tab with 2 M3 holes matching the W9 float holes
        sol = sol.fuse(bx(xt + 4, xt + L - 4, yc - 14, yc + 14, -1.6, -0.4).intersect(outer))
        c = CT
        ty0 = SEMI + (sy * 0)  # outer face of the tip rib
        tab_y = (SEMI + 0.2, SEMI + 3.2)
        y0, y1 = (tab_y if sy == 1 else (-tab_y[1], -tab_y[0]))
        xa = X_WLE + xle_at(SEMI) + 0.40 * c - 14; xb = X_WLE + xle_at(SEMI) + 0.58 * c + 14
        tab = bx(xa, xb, y0, y1, -1.0, 14.0)
        for xc in (0.40, 0.58):
            xh = X_WLE + xle_at(SEMI) + xc * c
            tab = tab.cut(cyl_between((xh, y0 - 1, 6.0), (xh, y1 + 1, 6.0), M3_CLR / 2))
        out[nm] = sol.fuse(tab)
    return out

# ======================= export =======================
COLORS = dict(hull=(0.85, 0.86, 0.88), belly=(0.70, 0.72, 0.75), hatch=(0.35, 0.55, 0.85), edf=(0.30, 0.30, 0.33),
              pod=(0.30, 0.30, 0.33), float=(0.85, 0.30, 0.25), wood=(0.87, 0.74, 0.52), skin=(0.95, 0.85, 0.2))

SHAPES = {}
def main():
    manifest = []
    mass_items = []
    def export(name, shape, group, color, material, explode, printed=False, skin=False):
        step = os.path.join(OSTEP, name + '.step'); stl = os.path.join(OSTL, name + '.stl')
        cq.exporters.export(cq.Workplane().add(shape), step, opt={'write_pcurves': False})
        SHAPES[name] = shape
        cq.exporters.export(cq.Workplane().add(shape), stl, tolerance=0.15, angularTolerance=0.2)
        bb = shape.BoundingBox()
        manifest.append(dict(name=name, group=group, color=color, material=material, explode=explode, printed=printed,
                             skin=skin, step=os.path.relpath(step, ROOT), stl=os.path.relpath(stl, ROOT),
                             volume_mm3=abs(shape.Volume()), bbox=[bb.xlen, bb.ylen, bb.zlen]))
        log('exported', name, 'vol cm3 %.1f' % (shape.Volume() / 1000), 'valid', shape.isValid(), 'bbox %.0f x %.0f x %.0f' % (bb.xlen, bb.ylen, bb.zlen))
    hull = build_hull()
    ex_hull = {f'hull_seg{i + 1}': (i * 60 - 240, 0, 0) for i in range(N_SEG)}
    for nm, sh in hull.items():
        if nm.startswith('hull_seg'):
            export(nm, sh, 'hull', COLORS['hull'], 'LW-PLA', [ex_hull[nm][0], 0, 140], printed=True)
        elif nm.startswith('belly'):
            k = int(nm[-1]); export(nm, sh, 'hull', COLORS['belly'], 'LW-PLA', [ex_hull[f'hull_seg{k + 3}'][0], 0, -120], printed=True)
        elif nm.startswith('hatch'):
            k = int(nm[-1]); export(nm, sh, 'hull', COLORS['hatch'], 'LW-PLA', [ex_hull[f'hull_seg{k + 3}'][0], 0, 260], printed=True)
    for nm, sh in build_edf_nacelles().items():
        export(nm, sh, 'propulsion', COLORS['edf'], 'LW-PLA', [-260, 60 if nm.endswith('L') else -60, 240], printed=True)
    for nm, sh in build_floats().items():
        export(nm, sh, 'floats', COLORS['float'], 'LW-PLA', [0, 160 if nm.endswith('L') else -160, -140], printed=True)
    for nm, sh in build_pod().items():
        export(nm, sh, 'propulsion', COLORS['pod'], 'PETG', [200, 0, 300], printed=True)
    wing = build_wing(None)
    ex = dict(wing_center=[0, 0, -60], wing_panel_L=[0, 140, -60], wing_panel_R=[0, -140, -60])
    for nm, d in wing.items():
        export(nm + '_structure', d['structure'], 'wing', COLORS['wood'], 'wood', ex[nm])
        export(nm + '_film', d['skin'], 'wing', COLORS['skin'], 'film', ex[nm], skin=True)
        mass_items += [(nm, *m) for m in d['mass']]
    tail = build_tail()
    ex = dict(tailplane=[200, 0, 200], fin=[200, 0, 90])
    for nm, d in tail.items():
        export(nm + '_structure', d['structure'], 'tail', COLORS['wood'], 'wood', ex[nm])
        export(nm + '_film', d['skin'], 'tail', COLORS['skin'], 'film', ex[nm], skin=True)
        mass_items += [(nm, *m) for m in d['mass']]
    json.dump(dict(parts=manifest, wood_items=mass_items,
                   layout=dict(X_WLE=X_WLE, TAIL=TAIL, FIN=FIN, EDF={k: v for k, v in EDF.items() if k != 'z_pad'}, POD=POD,
                               SEG_X=SEG_X, HULL_LEN=HULL_LEN)),
              open(os.path.join(ROOT, 'cad_out/manifest.json'), 'w'), indent=1, default=float)
    # assembly STEP (assembled + exploded)
    for exploded in (False, True):
        asm = cq.Assembly(name='orlyonok_1to30' + ('_exploded' if exploded else ''))
        for m in manifest:
            sh = SHAPES[m['name']]
            loc = cq.Location(V(*m['explode'])) if exploded else cq.Location()
            asm.add(sh, name=m['name'], loc=loc, color=cq.Color(*m['color'], 0.35 if m['skin'] else 1.0))
        fn = os.path.join(ROOT, 'cad_out/orlyonok_assembly' + ('_exploded' if exploded else '') + '.step')
        try:
            asm.export(fn, 'STEP', write_pcurves=False)
        except TypeError:
            asm.save(fn, 'STEP', write_pcurves=False)
        log('assembly saved', fn)

if __name__ == '__main__':
    main()
