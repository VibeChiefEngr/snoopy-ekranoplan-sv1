"""Rev 2 airframe (A-90 likeness, sealed O-ring bay, contra-rotating fin-top nacelle).
Reuses the rev-1 built-up wing/tail builders (src/airframe.py) with rev-2 parameters patched in.
Outputs: cad_out_rev2/{step,stl}, manifest.json, orlyonok_rev2_assembly(.step|_exploded.step)."""
import os, sys, json, math, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..')); sys.path.insert(0, HERE)
import numpy as np
import airframe as A                      # rev-1 module (helpers + wing/tail builders)
import params2 as P
from params2 import *                     # noqa
import cadquery as cq
from cadquery import Vector as V
from shapely.geometry import Polygon, Point, box, LineString
from shapely import affinity
import common as C

ROOT = os.path.join(HERE, '../..')
OUT = os.path.join(ROOT, 'cad_out_rev2')
OSTEP = os.path.join(OUT, 'step'); OSTL = os.path.join(OUT, 'stl')
os.makedirs(OSTEP, exist_ok=True); os.makedirs(OSTL, exist_ok=True)
T0 = time.time()
def log(*a): print(f'[{time.time() - T0:6.1f}s]', *a, flush=True)
bx, cyl_between, wire3, compound, extrude_poly = A.bx, A.cyl_between, A.wire3, A.compound, A.extrude_poly
INSERT_D, M3_CLR = A.INSERT_D, C.M3_CLR

# ======================= rib schedules (rev 2) =======================
_make_rib = C.make_rib
def make_rib2(chord, conduit=None, **kw):
    res = _make_rib(chord, **kw)
    if conduit:
        xc, zc, ax, ay = conduit
        e = affinity.translate(affinity.scale(Point(0, 0).buffer(1.0, 64), ax, ay), xc, zc)
        res['parts'] = [(nm, p.difference(e)) for nm, p in res['parts']]
    return res

def wing_ribs2():
    R = []
    for i, y in enumerate([0.0, 50.0, 100.0, 150.0]):
        ply = (i == 3)
        R.append(dict(name=f'C{i}', y=y, chord=chord_at(y), qty=1 if i == 0 else 2,
                      material='ply3' if ply else 'balsa2.4', panel='center',
                      kw=dict(tube=(i > 0), joint_holes=ply, lighten=True)))
    for j, y in enumerate(PANEL_Y):
        n = j + 1; ply = n in (1, 9); c = chord_at(y)
        R.append(dict(name=f'W{n}', y=y, chord=c, qty=2, panel='outer',
                      material='ply3' if ply else 'balsa2.4', aft_material='balsa2.4',
                      aft_qty=4 if n == 4 else 2,          # doubled end ribs at the flap/aileron break
                      kw=dict(tube=(y <= SLEEVE_END_Y + 1), joint_holes=(n == 1), float_holes=(n == 9),
                              split_hinge=True, x_hinge=1.0 - TE_CHORD / c)))
    return R

def tail_ribs2():
    R = []
    ys = [12.0, 45.0, 100.0, 160.0, 220.0, 280.0, 340.0, 395.0, TAIL['b'] / 2]
    for i, y in enumerate(ys):
        c = TAIL['cr'] + (TAIL['ct'] - TAIL['cr']) * y / (TAIL['b'] / 2)
        ply = i in (0, 1)
        R.append(dict(name=f'H{i}', y=y, chord=c, qty=2, panel='tailplane',
                      material='ply3' if ply else 'balsa1.6', aft_material='balsa1.6',
                      kw=dict(kind=TAIL['kind'], inset=0, dbox=False, te_sheet=True, cap=C.IN / 8, x_spar=0.25,
                              rear_spar=False, split_hinge=(i >= 1), x_hinge=TAIL['x_hinge'], min_web=4.0,
                              min_hole=8.0 if c > 90 else 60.0)))
    return R

def conduit_line():
    """fin wiring conduit: root point (on the deck) -> top point (fin top)."""
    x0 = FIN['x_le_root'] + CONDUIT['fin_root_xc'] * FIN['c_root']
    return (x0, FIN['z_root']), (CONDUIT['fin_top_x'], FIN['z_top'])

def fin_ribs2():
    R = []; n = 5
    (xa, za), (xb, zb) = conduit_line()
    phi = math.atan2(xb - xa, zb - za)
    for i in range(n):
        f = i / (n - 1)
        z = FIN['z_root'] + f * FIN['h']
        c = FIN['c_root'] + (FIN['c_top'] - FIN['c_root']) * f
        xle = FIN['x_le_root'] + f * (FIN['x_le_top'] - FIN['x_le_root'])
        xc = xa + (z - za) * math.tan(phi) - xle
        r = CONDUIT['od'] / 2 + 0.4
        ply = i in (0, n - 1)
        R.append(dict(name=f'V{i}', z=z, chord=c, qty=1, panel='fin', material='ply3' if ply else 'balsa1.6',
                      aft_material='balsa1.6', aft_qty=1, x_le=xle,
                      kw=dict(kind=FIN['kind'], inset=0, dbox=False, te_sheet=True, cap=C.IN / 8, x_spar=0.25,
                              rear_spar=False, split_hinge=True, x_hinge=FIN['x_hinge'], min_web=4.0, min_hole=8.0,
                              conduit=(xc, 0.05 * c, r / math.cos(phi), r))))
    return R

# patch the rev-1 builders
A.X_WLE = X_WLE; A.TAIL = TAIL; A.FIN = FIN
A.wing_ribs = wing_ribs2; A.tail_ribs = tail_ribs2; A.fin_ribs = fin_ribs2; A.make_rib = make_rib2

# ======================= hull (chined, stepped) =======================
# --- rev 2.2 self-aligning hull joints (tongue + groove + dowels; screws only clamp) ---
# radial layout measured as inset from the outer skin: skin 0-1.2 | insert/screw axis at 3.5 | groove 6.8-9.2 (tongue 7.0-9.0) | flange ends at 10.0
FL_W, FL_SCREW, FL_INS = 8.8, 4.5, 4.5     # flange ring width (inside the 1.2 wall -> 10.0 total), fwd (clearance) flange thickness, aft (insert) ring thickness
SCREW_INS = 3.5                              # screw / dowel axis inset from outer skin
TONGUE_IN, TONGUE_OUT = 7.0, 9.0             # tongue band (inset from skin), 2.0 mm wide
TONGUE_H, GROOVE_D, FIT = 2.0, 2.4, 0.2     # tongue height, groove depth (0.4 axial slack), FDM clearance per side
INS_HOLE_D, INS_DEPTH = INSERT_D, 6.4        # M3x5.7 heat-set insert: 4.0 hole, 6.4 deep (blind) in a 45-deg boss
CLR_D = C.M3_CLR                             # M3 clearance 3.3 in the forward flange
PIN_R, PIN_HOLE_R, PIN_H = 2.0, 2.2, 3.5     # dowel d4.0 protruding 3.5 (0.2/side into d4.4 holes, 4.0 deep blind)
JOINT_HW = json.load(open(os.path.join(HERE, 'joint_hw.json')))
def aft_of(x0): return x0 >= X_STEP - 1e-6

def sec_wire(x, inset, aft):
    return wire3([(x, y, z) for y, z in sec_yz(x, inset, aft)])

def stations(x0, x1, maxdx=40.0):
    tab = [s[0] for s in (HULL_ST_AFT if aft_of(x0) else HULL_ST)]
    xs = sorted(set([x0, x1] + [x for x in tab if x0 + 2 < x < x1 - 2]))
    out = [xs[0]]
    for a, b in zip(xs[:-1], xs[1:]):
        k = int(math.ceil((b - a) / maxdx))
        out += list(np.linspace(a, b, k + 1)[1:])
    return out

def hull_loft(x0, x1, inset=0.0, aft=None):
    aft = aft_of(x0) if aft is None else aft
    return cq.Solid.makeLoft([sec_wire(x, inset, aft) for x in stations(x0, x1)], False)

def sec_poly(x, inset=0.0, aft=None):
    aft = aft_of(x) if aft is None else aft
    p = Polygon(sec_yz(x, 0.0, aft))
    return p.buffer(-inset, join_style=2) if inset else p

def yz_extrude(poly, x0, x1):
    return extrude_poly(poly, lambda y, z: (x0, y, z), (x1 - x0, 0, 0))

def joint_polys(xj):
    pre, post = sec_poly(xj, 0, False if xj <= X_STEP + 1e-6 else True), sec_poly(xj, 0, xj >= X_STEP - 1e-6)
    inner_cut = post.buffer(-(WALL + FL_W), join_style=2)
    rear_ring = pre.buffer(-WALL * 0.5, join_style=2).difference(pre.buffer(-(WALL + FL_W), join_style=2))
    front_ring = post.buffer(-WALL * 0.5, join_style=2).difference(inner_cut)
    def band(sec, a, b): return sec.buffer(-a, join_style=2).difference(sec.buffer(-b, join_style=2))
    tongue = band(pre, TONGUE_IN, TONGUE_OUT).intersection(band(post, TONGUE_IN, TONGUE_OUT))
    tongue = tongue.buffer(-0.8, join_style=2).buffer(0.8, join_style=2)          # drop slivers (< 1.6 mm) at the planing step
    hw = JOINT_HW[str(SEG_X.index(xj))]
    if hw.get('rev'):                                    # tapered nose joint: screws sit deeper (inset ~5.2) so the groove/tongue band is interrupted around each screw
        from shapely.ops import unary_union
        gaps = unary_union([Point(y, z).buffer(3.2) for (y, z) in hw['screws']])
        tongue = tongue.difference(gaps).buffer(-0.8, join_style=2).buffer(0.8, join_style=2)
    return rear_ring, front_ring, [tuple(p) for p in hw['screws']], [tuple(p) for p in hw['keys']], tongue

def tongue_solid(tongue, x0, front_ring):
    """tongue pointing forward (-X) from the aft segment's front face x0; stepped (0.4/0.2 mm per side) lead-in at the tip."""
    out = None
    t = tongue.intersection(front_ring)
    for (xa, xb, ins_) in ((x0 - TONGUE_H, x0 - TONGUE_H + 0.4, 0.4), (x0 - TONGUE_H + 0.4, x0 - TONGUE_H + 0.8, 0.2), (x0 - TONGUE_H + 0.8, x0 + 0.3, 0.0)):
        pol = t.buffer(-ins_, join_style=2) if ins_ else t
        if pol.is_empty: continue
        sh = yz_extrude(pol, xa, xb)
        out = sh if out is None else out.fuse(sh)
    return out

def cone_x(y, z, x0, r0, r1, length):
    """frustum along +X from x0 (radius r0) to x0+length (radius r1)."""
    return cq.Solid.makeCone(r0, r1, length, V(x0, y, z), V(1, 0, 0))

CLEAN = {}; OUTER = {}; HATCH_SEG = {}
def build_hull():
    log('hull')
    parts = {}
    for i in range(N_SEG):
        x0, x1 = SEG_X[i], SEG_X[i + 1]
        outer = hull_loft(x0, x1, 0.0)
        xi0 = x0 + (3.0 if i == 0 else 0.0); xi1 = x1 - (3.0 if i == N_SEG - 1 else 0.0)
        inner = hull_loft(xi0, xi1, WALL, aft_of(x0))
        seg = outer.cut(inner)
        CLEAN[i + 1] = seg; OUTER[i + 1] = outer
        if i < N_SEG - 1:
            rr, fr, holes, keys, tongue = joint_polys(x1)
            rev = JOINT_HW[str(i + 1)].get('rev', False)                 # rev joint: inserts in the FORWARD segment, screw heads in the AFT one (tapering nose)
            r = yz_extrude(rr, x1 - (FL_INS if rev else FL_SCREW), x1).intersect(outer)
            g = tongue.intersection(rr).buffer(FIT, join_style=2).intersection(rr)          # groove = tongue + 0.2 mm/side
            if not g.is_empty:
                r = r.cut(yz_extrude(g, x1 - GROOVE_D, x1 + 0.5))
            if rev:
                for (y, z) in holes:
                    r = r.fuse(cq.Solid.makeCone(5.2, 2.5, 2.8, V(x1 - FL_INS + 0.01, y, z), V(-1, 0, 0)))
                r = r.intersect(outer)
                for (y, z) in holes:
                    r = r.cut(cyl_between((x1 + 1, y, z), (x1 - INS_DEPTH, y, z), INS_HOLE_D / 2))
            else:
                for (y, z) in holes:
                    r = r.cut(cyl_between((x1 - 10, y, z), (x1 + 1, y, z), CLR_D / 2))
            for (y, z) in keys:
                r = r.cut(cyl_between((x1 - PIN_H - 0.5, y, z), (x1 + 1, y, z), PIN_HOLE_R))
            seg = seg.fuse(r)
        if i > 0:
            rr, fr, holes, keys, tongue = joint_polys(x0)
            rev = JOINT_HW[str(i)].get('rev', False)
            r = yz_extrude(fr, x0, x0 + (FL_SCREW if rev else FL_INS)).intersect(outer)
            if rev:
                for (y, z) in holes:
                    r = r.cut(cyl_between((x0 - 1, y, z), (x0 + FL_SCREW + 1, y, z), CLR_D / 2))
            else:
                for (y, z) in holes:                                                              # 45-deg boss deepens the insert pocket without a flat overhang
                    r = r.fuse(cone_x(y, z, x0 + FL_INS - 0.01, 5.2, 2.5, 2.8))
                r = r.intersect(outer)
                for (y, z) in holes:
                    r = r.cut(cyl_between((x0 - 1, y, z), (x0 + INS_DEPTH, y, z), INS_HOLE_D / 2))
            seg = seg.fuse(r)
            tg = tongue_solid(tongue, x0, fr)
            if tg is not None:
                seg = seg.fuse(tg)
            for (y, z) in keys:                                                              # dowel with a conical lead-in
                seg = seg.fuse(cyl_between((x0 - PIN_H + 0.6, y, z), (x0 + 1.5, y, z), PIN_R))
                seg = seg.fuse(cq.Solid.makeCone(PIN_R - 0.6, PIN_R, 0.6, V(x0 - PIN_H, y, z), V(1, 0, 0)))
        parts[f'hull_seg{i + 1}'] = seg
        log('seg', i + 1, 'valid', seg.isValid())
    return parts

# ---------------- generic swept channel (Bezier path, superellipse sections) ----------------
def bez(P0, P1, P2, P3, t):
    P0, P1, P2, P3 = map(np.array, (P0, P1, P2, P3)); u = 1 - t
    p = u ** 3 * P0 + 3 * u * u * t * P1 + 3 * u * t * t * P2 + t ** 3 * P3
    d = 3 * u * u * (P1 - P0) + 6 * u * t * (P2 - P1) + 3 * t * t * (P3 - P2)
    return p, d / np.linalg.norm(d)

def channel(ctrl, shape, ref, extra=0.0, t0=0.0, t1=1.0, n=13, m=40):
    """shape(t)->(a,b,e): semi-axis along u (ref-projected), along v, superellipse exponent."""
    wires = []
    for t in np.linspace(t0, t1, n):
        p, T = bez(*ctrl, t)
        R = np.array(ref, float); u = R - R.dot(T) * T; u /= np.linalg.norm(u); v = np.cross(T, u)
        a, b, e = shape(min(max(t, 0), 1)); a += extra; b += extra
        pts = []
        for k in range(m):
            ph = 2 * math.pi * k / m; c, s = math.cos(ph), math.sin(ph)
            ca = math.copysign(abs(c) ** (2 / e), c); sb = math.copysign(abs(s) ** (2 / e), s)
            q = p + a * ca * u + b * sb * v
            pts.append(V(*q))
        wires.append(cq.Wire.assembleEdges([cq.Edge.makeSpline(pts, periodic=True)]))
    return cq.Solid.makeLoft(wires, False)

def deck_z(x):
    b, zk, zd, hc, r = hull_params(x, False); return zd

def intake_ctrl(sy):
    """flush top scoop: the channel leaves the deck at a shallow angle (bend radius >= 5x section size, so the
    swept loft never self-intersects - the rev 2 first cut dived 40 mm in 8 mm and broke the seg1 booleans)."""
    xa = EDF['intake_x'][0] + 5.0
    P0 = (xa, sy * EDF['intake_y'], deck_z(xa) + 8.0)
    P3 = (EDF['x_fan'], sy * EDF['y'], EDF['z'])
    return [P0, (100.0, sy * EDF['intake_y'], deck_z(100.0) - 12.0), (P3[0] - 50, P3[1], P3[2]), P3]

def intake_shape(t):
    a = 15.0 + (EDF['fan_r'] - 15.0) * t          # lateral semi-axis
    b = 17.0 + (EDF['fan_r'] - 17.0) * t          # normal semi-axis
    return a, b, 3.0 - 1.0 * t

NOZ_Y = 72.0; NOZ_RI = 21.5
def exhaust_ctrl(sy):
    P0 = (EDF['x_fan'] + EDF['len'], sy * EDF['y'], EDF['z']); P3 = (EDF['noz_x'], sy * NOZ_Y, EDF['noz_z'])
    return [P0, (P0[0] + 40, P0[1], P0[2]), (P3[0] - 40, P3[1], P3[2]), P3]

def exhaust_shape(t):
    r = EDF['fan_r'] + (NOZ_RI + 0.5 - EDF['fan_r']) * t
    return r, r, 2.0

def outlet_tube(sy, defl, ri, ro, x_len=None):
    L = EDF['noz_len'] if x_len is None else x_len
    p = (EDF['noz_x'], sy * NOZ_Y, EDF['noz_z'])
    s = cyl_between(p, (p[0] + L, p[1], p[2]), ro, ri)
    return s.rotate(V(*p), V(p[0], p[1] + 1, p[2]), defl)

def build_bow(parts):
    """internal EDF intakes/exhausts, outlet fairings + recess, EDF bulkhead, swivel outlets, glazing."""
    log('bow')
    out = {}
    s1, s2 = parts['hull_seg1'], parts['hull_seg2']
    for sy in (1, -1):
        ci = intake_ctrl(sy)
        di_o = channel(ci, intake_shape, (0, 1, 0), extra=1.2)
        di_i = channel(ci, intake_shape, (0, 1, 0), extra=0.0, t0=-0.05, t1=1.02)
        ce = exhaust_ctrl(sy)
        de_o = channel(ce, exhaust_shape, (0, 0, 1), extra=1.2)
        de_i = channel(ce, exhaust_shape, (0, 0, 1), extra=0.0, t0=-0.02, t1=1.02)
        # bulge fairing ahead of the outlet (drawing: hull widens to ~164 mm at x 900 u)
        E = cq.Solid.makeSphere(1.0, V(0, 0, 0)).transformGeometry(cq.Matrix([[62, 0, 0, 0], [0, 27, 0, 0], [0, 0, 30, 0]]))
        E = E.translate(V(300, sy * 66, EDF['noz_z']))
        Ein = cq.Solid.makeSphere(1.0, V(0, 0, 0)).transformGeometry(cq.Matrix([[60.8, 0, 0, 0], [0, 25.8, 0, 0], [0, 0, 28.8, 0]])).translate(V(300, sy * 66, EDF['noz_z']))
        cutx = bx(150, EDF['noz_x'], -200, 200, -100, 300)
        bulge = E.intersect(cutx).cut(Ein).cut(OUTER[2])
        # outlet swing recess: envelope of the outlet (0..40 deg) cut from the hull, closed by a pocket wall
        env = None; wall = None
        for d in (0, 10, 20, 30, 40):
            e1 = outlet_tube(sy, d, 0, 25.5, 48); w1 = outlet_tube(sy, d, 0, 27.0, 49.5)
            env = e1 if env is None else env.fuse(e1); wall = w1 if wall is None else wall.fuse(w1)
        sph = cq.Solid.makeSphere(26.5, V(EDF['noz_x'], sy * NOZ_Y, EDF['noz_z']))
        env = env.fuse(sph); wall = wall.fuse(cq.Solid.makeSphere(28.0, V(EDF['noz_x'], sy * NOZ_Y, EDF['noz_z'])))
        inside = hull_loft(SEG_X[1], SEG_X[2], WALL * 0.5)
        pocket = wall.cut(env).intersect(inside)
        s2 = s2.cut(env).fuse(pocket.cut(de_i))
        # seg1 / seg2 get their share of the intake channel
        # seg1 / seg2 get their share of the intake channel (trimmed to the hull outer skin so the scoop is flush)
        s1 = s1.cut(di_i).fuse(di_o.cut(di_i).intersect(bx(-10, SEG_X[1], -200, 200, -100, 400)).intersect(OUTER[1]))
        s2 = s2.fuse(di_o.cut(di_i).intersect(bx(SEG_X[1], 400, -200, 200, -100, 400)))
        s2 = s2.cut(de_i).fuse(de_o.cut(de_i).cut(env)).fuse(bulge.cut(de_i).cut(env))
        # swivel outlet: ball socket over the channel end + tube + pivot pins (axis Y)
        pc = (EDF['noz_x'], sy * NOZ_Y, EDF['noz_z'])
        ball = cq.Solid.makeSphere(25.0, V(*pc)).cut(cq.Solid.makeSphere(23.6, V(*pc))).intersect(bx(pc[0] - 6, pc[0] + 30, -300, 300, -300, 300))
        noz = ball.fuse(cyl_between((pc[0] + 9, pc[1], pc[2]), (pc[0] + 50, pc[1], pc[2]), NOZ_RI + 1.4, NOZ_RI))
        for s in (1, -1):
            noz = noz.fuse(cyl_between((pc[0], pc[1] + s * 23.5, pc[2]), (pc[0], pc[1] + s * 30.5, pc[2]), 2.0))
        noz = noz.cut(outlet_tube(sy, 0, 0, NOZ_RI, 60).translate(V(-30, 0, 0)))
        noz = noz.rotate(V(*pc), V(pc[0], pc[1] + 1, pc[2]), EDF['noz_defl_deg'])
        out['outlet_' + ('L' if sy > 0 else 'R')] = noz
        s2 = s2.fix()
        # COTS EDF housing placeholder
        out['cots_edf_' + ('L' if sy > 0 else 'R')] = cyl_between((EDF['x_fan'], sy * EDF['y'], EDF['z']), (EDF['x_fan'] + EDF['len'], sy * EDF['y'], EDF['z']), EDF['od'] / 2, EDF['od'] / 2 - 1.5)
    # EDF bulkhead (glued at X=205): hull inner section minus two housing holes, lightened
    xb = EDF['bulkhead_x']
    pol = sec_poly(xb, WALL + 0.2)
    for sy in (1, -1):
        pol = pol.difference(Point(sy * EDF['y'], EDF['z']).buffer(EDF['od'] / 2 + 0.3, 64))
    b_, zk_, zd_, hc_, r_ = hull_params(xb)
    pol = pol.difference(box(-14, EDF['z'] + EDF['od'] / 2 + 6, 14, zd_ - 6)).difference(box(-45, zk_ + 12, 45, EDF['z'] - EDF['od'] / 2 - 4))
    pol = pol.difference(Point(0, EDF['z']).buffer(0.1))
    out['edf_bulkhead'] = yz_extrude(pol, xb, xb + 3.0)
    # glazing: nose side windows (seg1) + cockpit strip (seg2): cut out, printed in clear/smoke PETG
    gl = {}
    for sy in (1, -1):
        g = []
        for (k, xa, xb2, za, zb) in ((1, 70, 125, 98, 113), (2, 172, 238, 147, 158)):
            sh = CLEAN[k].intersect(bx(xa, xb2, min(0, sy * 200), max(0, sy * 200), za, zb)).intersect(
                bx(xa, xb2, -200 if sy < 0 else 18, 200 if sy > 0 else -18, za, zb))
            if k == 1: s1 = s1.cut(sh)
            else: s2 = s2.cut(sh)
            g.append(sh)
            # 1.5 mm backing frame (inside) so the glazing can be glued in
        out['glazing_' + ('L' if sy > 0 else 'R')] = compound(g)
    parts['hull_seg1'], parts['hull_seg2'] = s1, s2
    return out

# ======================= wing saddle, belly pans, wing bosses, hatches, fin socket =======================
def build_mid(parts):
    log('mid hull')
    wing = A.wing_cut_solid()
    x_lo, x_hi = X_WLE - 5.0, SEG_X[5]
    saddle_lo = bx(x_lo, x_hi + 0.01, -200, 200, -100, 0.0)
    for k, nm in ((4, 'belly_pan1'), (5, 'belly_pan2')):
        seg = parts[f'hull_seg{k}']
        parts[nm] = seg.intersect(saddle_lo)
        parts[f'hull_seg{k}'] = seg.cut(saddle_lo).cut(wing)
    # wing bolts: rear (X_WLE + 0.80 c) into insert bosses above the wing; front dowels into seg3 sockets
    xb = X_WLE + 0.80 * CR
    zr = C.zrange(C.airfoil_poly(CR), 0.80 * CR)
    for sy in (1, -1):
        y = sy * 48.0
        b = hull_params(xb)[0]
        boss = cyl_between((xb, y, zr[1] + 0.4), (xb, y, zr[1] + 12), 5.0).fuse(
            bx(xb - 2, xb + 2, min(y, sy * (b - 0.5)), max(y, sy * (b - 0.5)), zr[1] + 0.4, zr[1] + 12))
        boss = boss.cut(cyl_between((xb, y, zr[1]), (xb, y, zr[1] + 7), INSERT_D / 2)).intersect(OUTER[5])
        parts['hull_seg5'] = parts['hull_seg5'].fuse(boss)
        blk = bx(X_WLE - 34, SEG_X[3] - 0.2, min(sy * 33, sy * 47), max(sy * 33, sy * 47), 12, 32).intersect(OUTER[3])
        blk = blk.cut(cyl_between((X_WLE - 36, sy * 40, 22), (X_WLE, sy * 40, 22), 2.6))
        parts['hull_seg3'] = parts['hull_seg3'].fuse(blk)
        # belly pan pillars (screws up into the wing centre-section bottom sheet / WBP plates)
        for xp, k in ((X_WLE + 60, 1), (xb - 20, 2)):
            zb_ = hull_params(xp)[1] + 18 * hull_params(xp)[3] / hull_params(xp)[0]
            pil = cyl_between((xp, sy * 18, zb_ - 2), (xp, sy * 18, -0.4), 4.0).intersect(OUTER[3 + k])
            parts[f'belly_pan{k}'] = parts[f'belly_pan{k}'].fuse(pil).cut(cyl_between((xp, sy * 18, -60), (xp, sy * 18, 1), M3_CLR / 2))
    log('saddle + bosses')
    # hatches: battery (seg3, over the LiPo-bag cradle) and the sealed electronics tub (seg5); deck above Z=140
    kb = 3
    hb_a = max(SEG_X[2] + FL_INS + 1.5, BATT['x'] - 95.0); hb_b = min(SEG_X[3] - FL_SCREW - 3, BATT['x'] + 95.0)
    for hname, k, (a, b) in (('hatch1', kb, (hb_a, hb_b)), ('hatch2', 5, (SEG_X[4] + FL_INS + 1.5, TUBS['bay_elec']['x1'] + 4))):
        seg = parts[f'hull_seg{k}']
        hatch = CLEAN[k].intersect(bx(a + 0.3, b - 0.3, -100, 100, HATCH_Z + 0.3, 300))
        inner_band = hull_loft(a - 8, b + 8, WALL * 0.5, False).cut(hull_loft(a - 8, b + 8, WALL + 2.5, False))
        sel = bx(a - 6, a + 6, -100, 100, HATCH_Z - 6, 300).fuse(bx(b - 6, b + 6, -100, 100, HATCH_Z - 6, 300)).fuse(
            bx(a, b, -100, 100, HATCH_Z - 6, HATCH_Z + 6))
        ledge = inner_band.intersect(sel).intersect(OUTER[k])
        for kj in (k - 1, k):                                                    # keep the joint pockets / holes / sockets of this segment clear of the ledge
            if str(kj) in JOINT_HW:
                hwj = JOINT_HW[str(kj)]; xj_ = hwj['x']
                for (y_, z_) in hwj['screws']:
                    ledge = ledge.cut(cyl_between((xj_ - 6, y_, z_), (xj_ + INS_DEPTH, y_, z_), 2.1) if kj == k - 1 else cyl_between((xj_ - FL_SCREW - 24.0, y_, z_), (xj_ + 1, y_, z_), 2.6))   # fwd side: 24 mm hex-key corridor behind the screw head
                for (y_, z_) in hwj['keys']:
                    if kj == k:
                        ledge = ledge.cut(cyl_between((xj_ - PIN_H - 0.5, y_, z_), (xj_ + 1, y_, z_), PIN_HOLE_R + 0.1))
        for xm in (a + 3, b - 3):
            zd = hull_params(xm)[2]
            ledge = ledge.cut(cyl_between((xm, 0, zd - WALL - 4.0), (xm, 0, zd + 0.1), 3.1))
        seg = seg.cut(bx(a, b, -100, 100, HATCH_Z, 300)).fuse(ledge)
        parts[f'hull_seg{k}'] = seg
        parts[hname] = hatch
        HATCH_SEG[hname] = k
        log('hatch', hname, k, 'vol', round(hatch.Volume()))
    # tub hold-down bosses (insert, vertical) on the hull side walls under the tub ears
    for nm, t in TUBS.items():
        for xe in (t['x0'] + 30, t['x1'] - 30):
            k = 4 if xe < SEG_X[4] else 5
            for sy in (1, -1):
                blk = bx(xe - 6, xe + 6, min(sy * 46.5, sy * 60), max(sy * 46.5, sy * 60), EAR_Z - 12, EAR_Z - 0.3).intersect(OUTER[k])
                blk = blk.cut(cyl_between((xe, sy * 51.5, EAR_Z - 7), (xe, sy * 51.5, EAR_Z), INSERT_D / 2))
                parts[f'hull_seg{k}'] = parts[f'hull_seg{k}'].fuse(blk)
    # ESC cooling: starboard inlet + outlet notches in seg5 beside the ESC plate
    for (xa, xb2) in ((850, 870), (955, 975)):
        parts['hull_seg5'] = parts['hull_seg5'].cut(bx(xa, xb2, -80, -50, 88, 108))
    # fin socket (seg7/seg8): deck block with pin + insert holes, conduit hole
    fx0, fx1 = FIN['x_le_root'] + 10, FIN['x_le_root'] + FIN['c_root'] - 40
    zr0 = FIN['z_root']
    (cx0, cz0), _ = conduit_line()
    for k in (7, 8):
        a, b = SEG_X[k - 1], SEG_X[k]
        lo_, hi_ = max(fx0, a + FL_INS + 0.5), min(fx1, b - FL_SCREW - 0.5)
        if hi_ <= lo_:
            continue
        seg = parts[f'hull_seg{k}']
        blk = bx(lo_, hi_, -10, 10, zr0 - 12, zr0).intersect(hull_loft(a, b, WALL * 0.5))
        for xf in (0.15, 0.55):
            x = FIN['x_le_root'] + xf * FIN['c_root']
            if lo_ < x < hi_:
                blk = blk.cut(cyl_between((x, 0, zr0 - 13), (x, 0, zr0 + 1), 2.15))
        for x in (FIN['x_le_root'] + 0.32 * FIN['c_root'], FIN['x_le_root'] + 0.75 * FIN['c_root']):
            if lo_ + 5 < x < hi_ - 5:
                blk = blk.cut(cyl_between((x, 0, zr0 - 7), (x, 0, zr0 + 1), INSERT_D / 2))
        seg = seg.fuse(blk)
        if a < cx0 < b:
            seg = seg.cut(cyl_between((cx0, 0, zr0 - 20), (cx0, 0, zr0 + 1), CONDUIT['od'] / 2 + 0.4))
        parts[f'hull_seg{k}'] = seg
    log('fin socket')

# ======================= sealed electronics bay =======================
def rrect(x0, x1, y0, y1, r):
    return box(x0, y0, x1, y1).buffer(-r, join_style=1).buffer(r, join_style=1)

def z_extrude(poly, z0, z1):
    return extrude_poly(poly, lambda x, y: (x, y, z0), (0, 0, z1 - z0))

def screw_points(opening):
    line = opening.buffer(SEAL['screw_off'], join_style=1).exterior
    n = int(math.ceil(line.length / SEAL['pitch_max']))
    return [line.interpolate(i * line.length / n).coords[0] for i in range(n)], line.length / n

GLAND = {'PG7': 12.7, 'PG9': 15.4, 'M12vent': 12.2, 'barb': 5.2}
def tub_glands(nm, t):
    """(wall, axis-pos along wall, z, type, purpose)"""
    xo0, xo1 = t['x0'] + SEAL['land'], t['x1'] - SEAL['land']
    if nm == 'bay_batt':
        return [('rear', 0.0, 85, 'PG9', 'battery leads out (2x 12 AWG, 2-hole insert) -> bay_elec'),
                ('rear', 0.0, 106, 'M12vent', 'ePTFE membrane vent')]
    return [('front', 8.0, 85, 'PG9', 'battery leads in (2x 12 AWG)'),
            ('front', 22.0, 105, 'barb', 'pitot/static barb (sealed, Matek ASPD-4525 inside)'),
            ('port', xo0 + 25, 88, 'PG9', 'EDF-L 3 phases (3-hole insert)'),
            ('port', xo0 + 75, 88, 'PG7', 'port servos: outlet-L, flap-L, aileron-L (round 3-core, 3-hole insert)'),
            ('stbd', xo0 + 16.5, 88, 'PG9', 'EDF-R 3 phases (3-hole insert)'),
            ('stbd', xo1 - 21.5, 88, 'PG7', 'stbd servos: outlet-R, flap-R, aileron-R'),
            ('rear', 18.0, 85, 'PG9', 'contra motor 2x3 phases up the fin conduit (6-hole insert)'),
            ('rear', -18.0, 85, 'PG7', 'tail: elevator L/R + rudder servo leads, sonar I2C'),
            ('rear', 0.0, 106, 'M12vent', 'ePTFE membrane vent')]

def build_cradle():
    """Printed battery cradle for the bagged 4S pack: floor + two window bulkheads glued to the hull inner skin."""
    B = BATT; zb = B['z_floor']; wcl = B['W'] / 2 + B['bag_t'] + 0.6
    x0, x1 = B['x'] - B['L'] / 2 - 9.0, B['x'] + B['L'] / 2 + 9.0
    z_top_pack = zb + 3.0 + B['H'] + B['bag_t'] + 0.6
    floor = bx(x0, x1, -60, 60, zb, zb + 1.6).intersect(hull_loft(x0, x1, WALL * 0.5))
    for sy in (1, -1):                                        # strap notches (hook-and-loop strap loops under the floor)
        for xs in (B['x'] - 38.0, B['x'] + 38.0):
            floor = floor.cut(bx(xs - 13.5, xs + 13.5, min(sy * (wcl + 0.2), sy * (wcl + 2.8)), max(sy * (wcl + 0.2), sy * (wcl + 2.8)), zb - 1, zb + 3))   # 27 x 2.6 notch for the 25.4 mm strap
    ribs = None
    for xr in (x0, x1 - B['rib_t']):
        pol = sec_poly(xr, WALL + 0.2).intersection(box(-70, zb - 40, 70, z_top_pack + 6))
        pol = pol.difference(box(-wcl, zb + 1.6, wcl, z_top_pack))
        r = yz_extrude(pol, xr, xr + B['rib_t'])
        ribs = r if ribs is None else ribs.fuse(r)
    return dict(batt_cradle=floor.fuse(ribs))

ESC_WIN = dict(x0=870.0, x1=930.0, z0=68.0, z1=104.0)
def build_tubs():
    log('tubs')
    out = {}; info = {}
    S = SEAL; hw = S['half_w_open']
    for nm, t in TUBS.items():
        x0, x1 = t['x0'], t['x1']
        opening = rrect(x0 + S['land'], x1 - S['land'], -hw, hw, 4.0)
        wall_o = opening.buffer(S['wall'], join_style=1)
        flange = rrect(x0, x1, -(hw + S['land']), hw + S['land'], 6.0)
        zf, zt = S['z_floor'], S['z_top']
        body = z_extrude(wall_o, zf, zt).fuse(z_extrude(flange, zt - S['flange_t'], zt))
        pts, pitch = screw_points(opening)
        for (x, y) in pts:
            body = body.fuse(cyl_between((x, y, zt - S['boss_t']), (x, y, zt), 3.6))
        body = body.cut(z_extrude(opening, zf + S['floor'], zt + 1))
        groove = opening.buffer(S['groove_off'] + S['groove_w'] / 2, join_style=1).difference(opening.buffer(S['groove_off'] - S['groove_w'] / 2, join_style=1))
        body = body.cut(z_extrude(groove, zt - S['groove_depth'], zt + 1))
        pts, pitch = screw_points(opening)
        for (x, y) in pts:
            body = body.cut(cyl_between((x, y, zt - S.get('relief_len', S['insert_len'])), (x, y, zt + 1), S['insert_hole'] / 2))
        # ears (outside the sealed volume) -> M3 down into hull side bosses
        for xe in (x0 + 30, x1 - 30):
            for sy in (1, -1):
                ear = bx(xe - 6, xe + 6, min(sy * (hw + S['wall'] - 0.5), sy * 56), max(sy * (hw + S['wall'] - 0.5), sy * 56), EAR_Z, EAR_Z + 5)
                body = body.fuse(ear).cut(cyl_between((xe, sy * 51.5, EAR_Z - 1), (xe, sy * 51.5, EAR_Z + 6), M3_CLR / 2))
        # gland / vent holes
        g_out = []
        for (w, pos, z, typ, why) in tub_glands(nm, t):
            d = GLAND[typ]
            if w in ('front', 'rear'):
                xw = x0 + S['land'] - S['wall'] if w == 'front' else x1 - S['land']
                hole = cyl_between((xw - 1, pos, z), (xw + S['wall'] + 1, pos, z), d / 2)
                g_out.append(dict(wall=w, x=round(xw, 1), y=pos, z=z, type=typ, hole_d=d, purpose=why))
            else:
                sy = 1 if w == 'port' else -1
                hole = cyl_between((pos, sy * (hw - 1), z), (pos, sy * (hw + S['wall'] + 1), z), d / 2)
                g_out.append(dict(wall=w, x=pos, y=sy * hw, z=z, type=typ, hole_d=d, purpose=why))
            body = body.cut(hole)
        if nm == 'bay_elec':
            E = ESC_WIN
            body = body.cut(bx(E['x0'], E['x1'], -hw - S['wall'] - 1, -hw + 1, E['z0'], E['z1']))
            for xx in (E['x0'] - 6, E['x1'] + 6):
                for zz in (E['z0'] - 2, E['z1'] + 2):
                    bs = cyl_between((xx, -hw - S['wall'], zz), (xx, -hw + 5.5, zz), 4.0).cut(
                        cyl_between((xx, -hw - S['wall'] - 1, zz), (xx, -hw + 4.0, zz), INSERT_D / 2))
                    body = body.fuse(bs)
            out['esc_heatsink_plate'] = bx(E['x0'] - 10, E['x1'] + 10, -hw - S['wall'] - 2.0, -hw - S['wall'], E['z0'] - 8, E['z1'] + 8)
            for xx in (E['x0'] - 6, E['x1'] + 6):
                for zz in (E['z0'] - 2, E['z1'] + 2):
                    out['esc_heatsink_plate'] = out['esc_heatsink_plate'].cut(cyl_between((xx, -60, zz), (xx, -30, zz), M3_CLR / 2))
        out[nm] = body
        # lid: flat 3.5 mm plate + 1.6x4 mm ribs, screw clearance holes
        lid = z_extrude(flange, zt, zt + S['lid_t'])
        ribs = None
        for yy in (-17.0, 17.0):
            r = bx(x0 + S['land'] + 2, x1 - S['land'] - 2, yy - 0.8, yy + 0.8, zt + S['lid_t'], zt + S['lid_t'] + 4)
            ribs = r if ribs is None else ribs.fuse(r)
        for xx in np.linspace(x0 + S['land'] + 20, x1 - S['land'] - 20, 4):
            ribs = ribs.fuse(bx(xx - 0.8, xx + 0.8, -hw + 2, hw - 2, zt + S['lid_t'], zt + S['lid_t'] + 4))
        lid = lid.fuse(ribs)
        for (x, y) in pts:
            lid = lid.cut(cyl_between((x, y, zt - 1), (x, y, zt + 10), 3.4 / 2))
        out[nm.replace('bay_', 'lid_')] = lid
        cord_len = opening.buffer(S['groove_off'], join_style=1).exterior.length
        info[nm] = dict(x0=x0, x1=x1, opening_mm=[round(x1 - x0 - 2 * S['land'], 1), 2 * hw], interior_h_mm=round(zt - zf - S['floor'], 1),
                        n_screws=len(pts), pitch_mm=round(pitch, 1), cord_len_mm=round(cord_len, 0), glands=g_out,
                        interior_volume_cm3=round(opening.area * (zt - zf - S['floor']) / 1000, 0))
    # COTS placeholders in the bay
    B = BATT; zb = B['z_floor'] + 3.0
    out['cots_battery'] = bx(B['x'] - B['L'] / 2, B['x'] + B['L'] / 2, -B['W'] / 2, B['W'] / 2, zb, zb + B['H'])
    out['cots_lipo_bag'] = bx(B['x'] - B['L'] / 2 - 6, B['x'] + B['L'] / 2 + 6, -B['W'] / 2 - B['bag_t'], B['W'] / 2 + B['bag_t'], zb - B['bag_t'], zb + B['H'] + B['bag_t']).cut(
        bx(B['x'] - B['L'] / 2 - 6, B['x'] + B['L'] / 2 + 6, -B['W'] / 2, B['W'] / 2, zb, zb + B['H']))
    out['cots_fc_esc_stack'] = bx(840, 876, -10, 26, SEAL['z_floor'] + 6, SEAL['z_floor'] + 26)
    out['cots_esc_on_plate'] = bx(878, 922, -hw + 0.0, -hw + 7.0, 66, 106)
    out['cots_pi5'] = bx(880, 965, -8, 34, SEAL['z_floor'] + 40, SEAL['z_floor'] + 58)
    log('tubs done')
    return out, info

# ======================= tail cruise nacelle + pylon (contra-rotating) =======================
def naca_sec(c, t, n=24):
    xs = 0.5 * (1 - np.cos(np.linspace(0, np.pi, n)))
    yt = 5 * t * (0.2969 * np.sqrt(xs) - 0.1260 * xs - 0.3516 * xs ** 2 + 0.2843 * xs ** 3 - 0.1036 * xs ** 4)
    up = [(x * c, y * c) for x, y in zip(xs, yt)]
    lo = [(x * c, -y * c) for x, y in zip(xs[::-1][1:-1], yt[::-1][1:-1])]
    return up + lo

def build_nacelle(tail_skin):
    log('nacelle')
    out = {}
    N = NAC; za = N['axis_z']; R = N['r']
    # pylon: NACA 0016 loft from the fin top up into the nacelle, saddled over the tailplane root
    Pp = PYLON
    w0 = wire3([(Pp['le0'] + x, y, Pp['z0']) for x, y in naca_sec(Pp['c0'], Pp['t'])])
    w1 = wire3([(Pp['le1'] + x, y, za - 6) for x, y in naca_sec(Pp['c1'], Pp['t'])])
    pyl = cq.Solid.makeLoft([w0, w1], True)
    pyl = pyl.cut(tail_skin)
    (cxa, cza), (cxb, czb) = conduit_line()
    chan = cyl_between((cxb, 0, czb - 2), (1445, 0, za + 2), 6.0)
    pyl = pyl.cut(chan)
    nac_outer = cyl_between((N['x0'], 0, za), (N['x1'], 0, za), R)
    pyl = pyl.cut(nac_outer)
    for xx in (1430.0, 1480.0):
        pyl = pyl.cut(cyl_between((xx, 0, za - R - 8), (xx, 0, za - R + 1), INSERT_D / 2))
    out['nacelle_pylon'] = pyl
    # nacelle: tube + tail cone + firewall (Himax CR2816 back-mount, 43 mm bolt circle) + pylon pad
    tube = cyl_between((N['x0'], 0, za), (N['x1'], 0, za), R, R - 1.4)
    cone = cq.Solid.makeCone(R, 8.0, N['cone'], V(N['x1'], 0, za), V(1, 0, 0)).cut(cq.Solid.makeCone(R - 1.4, 6.6, N['cone'] - 1.0, V(N['x1'], 0, za), V(1, 0, 0)))
    fw_x = N['x0'] + N['motor_len'] + 3.0
    fw = cyl_between((fw_x, 0, za), (fw_x + 5, 0, za), R - 1.0)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        fw = fw.cut(cyl_between((fw_x - 1, N['bolt_circle'] / 2 * math.cos(a), za + N['bolt_circle'] / 2 * math.sin(a)),
                                (fw_x + 6, N['bolt_circle'] / 2 * math.cos(a), za + N['bolt_circle'] / 2 * math.sin(a)), N['bolt_d'] / 2))
    fw = fw.cut(cyl_between((fw_x - 1, 0, za), (fw_x + 6, 0, za), 7.0))           # wire pass
    pad = bx(1418, 1492, -9, 9, za - R, za - R + 4.0).intersect(cyl_between((N['x0'], 0, za), (N['x1'], 0, za), R - 0.2))
    for xx in (1430.0, 1480.0):
        pad = pad.cut(cyl_between((xx, 0, za - R - 1), (xx, 0, za - R + 6), M3_CLR / 2))
    nac = tube.fuse(cone).fuse(fw).fuse(pad)
    nac = nac.cut(cyl_between((1445, 0, za - R - 2), (1445, 0, za - R + 6), 5.5))  # conduit entry
    # cooling notches in the cowl behind the motor
    out['tail_nacelle'] = nac
    # COTS: contra motor + two 8 in props + spinner
    out['cots_contra_motor'] = cyl_between((fw_x - N['motor_len'], 0, za), (fw_x, 0, za), N['motor_d'] / 2)
    for k, xp in enumerate(N['prop_x']):
        out[f'cots_prop_{"front" if k == 0 else "rear"}'] = cyl_between((xp - 1.5, 0, za), (xp + 1.5, 0, za), N['prop_d'] / 2)
    out['cots_spinner'] = cq.Solid.makeCone(14.0, 2.0, 30.0, V(N['prop_x'][0] - 2, 0, za), V(-1, 0, 0))
    return out

# ======================= tip floats (2-piece each) =======================
def _noop(): pass
FLT = dict(x0=639.0, x1=1024.0, xs=830.0, w=18.0, zb=-29.0, zt=32.0)
def build_floats():
    log('floats')
    out = {}
    L = FLT['x1'] - FLT['x0']
    def fsec(x, inset):
        f = (x - FLT['x0']) / L
        k = min(1.0, (max(f, 0) / 0.22) ** 0.55) * min(1.0, ((1 - min(f, 1)) / 0.20) ** 0.7)
        k = max(k, 0.12)
        hw = FLT['w'] / 2 * (0.55 + 0.45 * k) - inset
        zb = FLT['zb'] + 30 * max(0.0, (0.25 - f) / 0.25) ** 2 + inset
        zt = FLT['zt'] - 22 * max(0.0, (0.15 - f) / 0.15) ** 2 - 8 * max(0.0, (f - 0.85) / 0.15) ** 2 - inset
        zt = max(zt, zb + 6)
        zc, hh = 0.5 * (zb + zt), 0.5 * (zt - zb)
        pts = []
        for j in range(40):
            th = 2 * math.pi * j / 40; c, s = math.cos(th), math.sin(th)
            pts.append((hw * math.copysign(abs(c) ** 0.5, c), zc + hh * math.copysign(abs(s) ** 0.5, s)))
        return pts
    for sy, nm in ((1, 'L'), (-1, 'R')):
        yc = sy * (SEMI + 0.3 + FLT['w'] / 2)
        def loft(inset, xa, xb, n=10):
            ws = []
            for x in np.linspace(xa, xb, n):
                ws.append(cq.Wire.assembleEdges([cq.Edge.makeSpline([V(x, yc + py, pz) for py, pz in fsec(x, inset)], periodic=True)]))
            return cq.Solid.makeLoft(ws, False)
        for part, (xa, xb) in (('front', (FLT['x0'] + 1, FLT['xs'])), ('rear', (FLT['xs'], FLT['x1'] - 1))):
            outer = loft(0.0, xa, xb)
            build_floats.cache[f'float_{nm}_{part}_outer'] = outer
            inner = loft(1.2, xa + (3 if part == 'front' else 1.6), xb - (1.6 if part == 'front' else 3))
            sol = outer.cut(inner)
            if part == 'front':
                for zz in (-12.0, 18.0):
                    sol = sol.fuse(cyl_between((xb - 6, yc, zz), (xb + 5, yc, zz), 2.0).fuse(cyl_between((xb - 6, yc, zz), (xb, yc, zz), 4.0).intersect(outer)))
            else:
                for zz in (-12.0, 18.0):
                    sol = sol.fuse(cyl_between((xa, yc, zz), (xa + 8, yc, zz), 4.0).intersect(outer)).cut(cyl_between((xa - 1, yc, zz), (xa + 6, yc, zz), 2.15))
                c = CT
                for xc in (0.40, 0.58):            # through-bosses for 2 M3 into the W9 ply tip rib (blind nuts inside)
                    xh = X_WLE + xle_at(SEMI) + xc * c
                    sol = sol.fuse(cyl_between((xh, yc - 9.5, 6.0), (xh, yc + 9.5, 6.0), 4.0).intersect(outer)).cut(
                        cyl_between((xh, yc - 12, 6.0), (xh, yc + 12, 6.0), M3_CLR / 2))
            out[f'float_{nm}_{part}'] = sol
    return out

build_floats.cache = {}
# ======================= root LE fillets (thin printed gloves, glued to the CS LE) =======================
def build_fillets():
    log('fillets')
    out = {}
    wing = A.wing_cut_solid(clear=0.3)
    def secs_for(sy, inset):
        secs = []
        for y in np.linspace(56.0, 132.0, 7):
            f = (y - 56.0) / 76.0
            e = 64.0 * (1 - f) ** 2 + 0.5
            c0 = chord_at(y); c = c0 + e; xl = X_WLE + xle_at(y) - e
            poly = affinity.scale(C.airfoil_poly(c), 1.0, c0 / c, origin=(0, 0))
            poly = poly.intersection(box(-1, -50, e + 0.30 * c0, 200))
            if inset: poly = poly.buffer(-inset, join_style=2)
            pts = list(poly.exterior.coords)[:-1]
            Pn = np.array(pts); Pn = np.vstack([Pn, Pn[:1]]); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Pn, axis=0), axis=1))]
            s_ = np.linspace(0, d[-1], 80, endpoint=False)
            rs = [(np.interp(si, d, Pn[:, 0]), np.interp(si, d, Pn[:, 1])) for si in s_]
            i0 = int(np.argmin([p[0] + 0.001 * p[1] for p in rs])); rs = rs[i0:] + rs[:i0]
            secs.append([(xl + x, sy * y, z) for x, z in rs])
        return secs
    for sy in (1, -1):
        outer = cq.Solid.makeLoft([wire3(s) for s in secs_for(sy, 0.0)], True)
        inner = cq.Solid.makeLoft([wire3(s) for s in secs_for(sy, 1.0)], True)
        sol = outer.cut(inner).cut(wing).cut(OUTER[3].fuse(OUTER[4]))
        out['fillet_' + ('L' if sy > 0 else 'R')] = sol
    return out

# ======================= Moth-style ride-height wand (port float) =======================
def build_wand():
    log('wand')
    W = WAND; out = {}
    x, y, z = W['x'], W['y'], W['z']
    px0, px1, pz0, pz1 = W['pod']
    yc = SEMI + 0.3 + FLT['w'] / 2
    # potted sensor pod: block conforming to the float side, 4.5 mm board cavity, 1.0 mm window to the magnet
    pod = bx(px0, px1, yc, y - 3.8, pz0, pz1)
    flt = build_floats.cache['float_L_rear_outer']
    pod = pod.cut(flt)
    pod = pod.cut(bx(px0 + 2, px1 - 2, y - 9.8, y - 4.8, pz0 + 2, pz1 - 2))          # AS5600 board cavity (potted)
    pod = pod.cut(cyl_between((px0 + 4, y - 7, pz1 - 4), (px0 + 4, y - 7, pz1 + 1), 2.0))  # cable exit (potted)
    # outer arm carrying the cantilevered axle (pin) on the far side of the hub
    arm = bx(x - 6, x + 6, y - 4.0, y + 8.0, pz1 - 5, pz1).fuse(bx(x - 6, x + 6, y + 4.0, y + 8.0, z - 8, pz1))
    arm = arm.cut(cyl_between((x, y + 2, z), (x, y + 9, z), 1.5))
    out['wand_pod'] = pod.fuse(arm)
    # hub (rotates on a 3 mm pin; 6x2.5 diametric magnet in its inboard face) with rod socket
    hub = cyl_between((x, y - 3.0, z), (x, y + 3.6, z), W['hub_r'])
    hub = hub.cut(cyl_between((x, y - 3.1, z), (x, y - 0.4, z), 3.05))               # magnet pocket
    hub = hub.cut(cyl_between((x, y + 0.5, z), (x, y + 3.7, z), 1.55))               # pin bore (blind)
    phi = math.radians(wand_angle(50.0, 0.0))
    d = np.array([math.cos(phi), 0, -math.sin(phi)])
    sock = cyl_between(tuple(np.array([x, y, z]) + d * 5), tuple(np.array([x, y, z]) + d * 20), 3.0)
    hub = hub.fuse(sock).cut(cyl_between(tuple(np.array([x, y, z]) + d * 8), tuple(np.array([x, y, z]) + d * 21), W['rod_d'] / 2 + 0.1))
    out['wand_hub'] = hub
    p0 = np.array([x, y, z]) + d * 8; p1 = np.array([x, y, z]) + d * (W['L'] - 4)
    out['wand_rod'] = cyl_between(tuple(p0), tuple(p1), W['rod_d'] / 2)
    # planing skid tip: flattened ellipsoid 26 x 10 x 6
    tip = np.array([x, y, z]) + d * W['L']
    sk = cq.Solid.makeSphere(1.0, V(0, 0, 0)).transformGeometry(cq.Matrix([[13, 0, 0, 0], [0, 5, 0, 0], [0, 0, W['r_skid'], 0]]))
    sk = sk.translate(V(*tip)).cut(cyl_between(tuple(tip - d * 12), tuple(tip + d * 1), W['rod_d'] / 2 + 0.1))
    out['wand_skid'] = sk
    out['cots_wand_magnet'] = cyl_between((x, y - 3.0, z), (x, y - 0.5, z), 3.0)
    return out


# ======================= install access: L-key ports (forward segment skin) + flush plugs =======================
PORT_D, PORT_FIT = 9.0, 0.1
def add_access(hull):
    """radial 9 mm L-key ports (hex key short arm along the screw axis, long arm out through the skin) + flush press-in plugs.
    access_ports.json is written by access_select.py; entries with mode 'hatch' are reached through hatch1/hatch2 and get no hole."""
    fn = os.path.join(HERE, 'access_ports.json')
    plugs = {}
    if not os.path.exists(fn): return plugs
    AP = json.load(open(fn))
    for j, d in AP.items():
        j = int(j); pl = None; nport = 0
        for pt in d['ports']:
            if pt.get('mode') != 'port': continue
            xp = pt['x_port']; y, z = pt['screw']; dy, dz = pt['dir']
            # start on the screw axis plane, go outward through the skin (+8 mm beyond)
            L = pt['skin_dist'] + 8.0
            pnt = V(xp, y, z); dr = V(0, dy, dz)
            hole = cq.Solid.makeCylinder(PORT_D / 2, L, pnt, dr)
            jt = j + 1 if d.get('rev') else j                                   # segment that holds the screw heads (and gets the port)
            hull[f'hull_seg{jt}'] = hull[f'hull_seg{jt}'].cut(hole)
            plug = cq.Solid.makeCylinder(PORT_D / 2 - PORT_FIT, L, pnt, dr).intersect(CLEAN[jt])
            pl = plug if pl is None else pl.fuse(plug)
            nport += 1
        if pl is not None: plugs[f'hull_plug_J{j}'] = pl
    return plugs

# ======================= removable pavement test gear =======================
def build_gear(parts):
    log('ground gear')
    G = GEAR; out = {}
    # inserts in seg7 bottom (4) and seg2 keel (2): printed pads inside the hull with M3 heat-set holes from below
    PLUGS = []                                                     # (k, x, y, zs, hole_r) -> flush blanking plugs for the gear-off configuration
    def pads(k, pts, hole_r=INSERT_D / 2, pin=False):
        for (xx, yy) in pts:
            b_, zk, zd, hc, r = hull_params(xx)
            zs = zk + abs(yy) * hc / b_
            pad = cyl_between((xx, yy, zs - 3), (xx, yy, zs + 7), 4.5).intersect(OUTER[k])
            top = zs + 6.0 if pin else zs + 4.6
            hole = cyl_between((xx, yy, zs - 4), (xx, yy, top), hole_r)
            parts[f'hull_seg{k}'] = parts[f'hull_seg{k}'].fuse(pad).cut(hole)      # hole also through the 1.2 mm skin (rev2.1-hw fix)
            PLUGS.append((k, xx, yy, zs, hole_r))
    mpts = [(1176.0, 20.0), (1176.0, -20.0), (1210.0, 20.0), (1210.0, -20.0)]
    npts = [(290.0, 0.0), (316.0, 0.0)]
    # rev 2.2 removable gear: keyed locating pins (asymmetric: flip-proof) + sockets in the hull pads, so the screws only clamp
    ypin = [(1172.0, 6.0), (1213.0, -8.0)]; npin = [(303.0, 9.0)]
    PIN_R_G, SOCK_R_G = 1.5, 1.7
    pads(7, mpts); pads(2, npts); pads(7, ypin, SOCK_R_G, True); pads(2, npin, SOCK_R_G, True)
    # main gear yoke (PETG): saddle under the V aft of the step, 3 mm steel axle, 2 x Du-Bro 2in wheels
    zg = ground_z(G['main_x']); R = G['main_d'] / 2
    za = zg + R
    yoke = bx(1168, 1218, -48, 48, za - 6, 40).cut(OUTER[7]).cut(bx(1160, 1230, -60, 60, 40 - 1e-3, 80))
    yoke = yoke.intersect(bx(1168, 1218, -48, 48, za - 6, 40))
    yoke = yoke.cut(cyl_between((G['main_x'], -60, za), (G['main_x'], 60, za), 1.6))
    yoke = yoke.cut(bx(1180, 1206, -36, 36, za - 7, za + 12))                        # lightening notch
    for (xx, yy) in mpts:
        yoke = yoke.cut(cyl_between((xx, yy, za - 10), (xx, yy, 40), M3_CLR / 2))
        zs_ = hull_params(xx)[1] + abs(yy) * hull_params(xx)[3] / hull_params(xx)[0]
        yoke = yoke.cut(cyl_between((xx, yy, za - 10), (xx, yy, zs_ + 4.6 - 12.0), 3.2))   # M3x12 head counterbore (head seat 12 mm below the insert top)
        yoke = yoke.cut(cyl_between((xx, yy, zs_ - 5.0), (xx, yy, 40), 2.1))                    # relief for the 4.0 mm insert that stands 4 mm below the skin
    for (xx, yy) in ypin:                                                               # 3.0 mm locating pins, 0.2 mm/side in the 3.4 mm sockets
        zs_ = hull_params(xx)[1] + abs(yy) * hull_params(xx)[3] / hull_params(xx)[0]
        yoke = yoke.fuse(cyl_between((xx, yy, zs_ - 3.0), (xx, yy, zs_ + 5.5), PIN_R_G))
    out['gear_main_yoke'] = yoke
    out['cots_gear_axle'] = cyl_between((G['main_x'], -G['main_y'] - 10, za), (G['main_x'], G['main_y'] + 10, za), 1.5)
    for sy in (1, -1):
        out['cots_wheel_main_' + ('L' if sy > 0 else 'R')] = cyl_between((G['main_x'], sy * (G['main_y'] - G['main_w'] / 2), za), (G['main_x'], sy * (G['main_y'] + G['main_w'] / 2), za), R, 2.0)
    # castoring nose gear: keel mount + 8 mm strut + fork (trail behind the pivot)
    xn = 303.0; zgn = ground_z(xn + G['nose_trail']); Rn = G['nose_d'] / 2; zan = zgn + Rn
    b_, zk, zd, hc, r = hull_params(xn)
    mount = bx(282, 324, -14, 14, zk - 8, zk + 25).cut(OUTER[2]).intersect(bx(282, 324, -14, 14, zk - 8, zk + 25))
    mount = mount.fuse(cyl_between((xn, 0, zk - 18), (xn, 0, zk - 2), 9.0))
    for (xx, yy) in npts:
        mount = mount.cut(cyl_between((xx, yy, zk - 20), (xx, yy, zk + 30), M3_CLR / 2))
    mount = mount.cut(cyl_between((xn, 0, zk - 19), (xn, 0, zk - 3), 4.1))                 # strut bore, 16 mm deep
    for sy_ in (1, -1):                                                                  # M3x4 insert for a M3x6 cup-point grub screw (captive strut, castoring free) - both sides, use either
        mount = mount.cut(cyl_between((xn, sy_ * 9.5, zk - 12.5), (xn, sy_ * 4.0, zk - 12.5), INSERT_D / 2))
    for (xx, yy) in npin:
        zs_ = zk + abs(yy) * hc / b_
        mount = mount.fuse(cyl_between((xx, yy, zs_ - 3.0), (xx, yy, zs_ + 5.5), PIN_R_G))
    out['gear_nose_mount'] = mount
    zcr = zan + Rn + 2.0                                                              # fork crown clears the 38.1 mm wheel top by 2 mm
    fork = cyl_between((xn, 0, zk - 4.0), (xn, 0, zcr + 2.0), 4.0)                      # strut now 15 mm into the 16 mm bore
    fork = fork.fuse(bx(xn - 4, xn + G['nose_trail'] + 6, -12, 12, zcr, zcr + 6))
    for sy in (1, -1):
        fork = fork.fuse(bx(xn + G['nose_trail'] - 6, xn + G['nose_trail'] + 6, sy * 9.5 - 1.5, sy * 9.5 + 1.5, zan - 4, zcr + 6))
    fork = fork.cut(cyl_between((xn + G['nose_trail'], -13, zan), (xn + G['nose_trail'], 13, zan), 1.6))
    fork = fork.cut(cyl_between((xn, 0, zk - 14.0), (xn, 0, zk - 11.0), 4.5).cut(cyl_between((xn, 0, zk - 14.5), (xn, 0, zk - 10.5), 3.0)))   # 3 mm wide neck (r3.0) for the grub-screw tip
    out['gear_nose_fork'] = fork
    # flush blanking plugs for the gear-off configuration (skin-thick discs, 0.1 mm/side clearance, hold with a dab of CA or tape)
    pl = None
    for (k_, xx, yy, zs_, hr) in PLUGS:
        disc = cyl_between((xx, yy, zs_ - 4.0), (xx, yy, zs_ + 4.0), hr - 0.1).intersect(CLEAN[k_])
        pl = disc if pl is None else pl.fuse(disc)
    out['gear_blank_plugs'] = pl
    out['cots_wheel_nose'] = cyl_between((xn + G['nose_trail'], -G['nose_w'] / 2, zan), (xn + G['nose_trail'], G['nose_w'] / 2, zan), Rn, 1.6)
    # float skids (PTFE/UHMW tape on the sole) -> VHB under each float rear
    for sy in (1, -1):
        yc = sy * (SEMI + 0.3 + FLT['w'] / 2)
        xa, xb = G['skid_x']
        zs = ground_z(xb) + G['skid_clear']
        sk = bx(xa, xb, yc - 6, yc + 6, zs, FLT['zb'] + 6).cut(build_floats.cache['float_%s_rear_outer' % ('L' if sy > 0 else 'R')])
        sk = sk.intersect(bx(xa, xb, yc - 6, yc + 6, zs, FLT['zb'] + 6))
        out['gear_float_skid_' + ('L' if sy > 0 else 'R')] = sk
    return out

# ======================= export =======================
COLORS = dict(hull=(0.86, 0.87, 0.89), belly=(0.70, 0.72, 0.75), hatch=(0.35, 0.55, 0.85), edf=(0.30, 0.30, 0.33),
              pod=(0.25, 0.45, 0.75), float=(0.85, 0.30, 0.25), wood=(0.87, 0.74, 0.52), skin=(0.95, 0.85, 0.2),
              tub=(0.20, 0.65, 0.45), lid=(0.15, 0.50, 0.85), glazing=(0.10, 0.15, 0.25), cots=(0.25, 0.25, 0.25),
              alu=(0.75, 0.75, 0.78), wand=(0.95, 0.45, 0.05), gear=(0.55, 0.35, 0.75), prop=(0.1, 0.1, 0.1), fillet=(0.80, 0.82, 0.86))
SHAPES = {}
def main():
    manifest = []; mass_items = []
    def export(name, shape, group, color, material, explode, printed=False, skin=False, opacity=None):
        step = os.path.join(OSTEP, name + '.step'); stl = os.path.join(OSTL, name + '.stl')
        cq.exporters.export(cq.Workplane().add(shape), step, opt={'write_pcurves': False})
        cq.exporters.export(cq.Workplane().add(shape), stl, tolerance=0.15, angularTolerance=0.2)
        SHAPES[name] = shape
        bb = shape.BoundingBox()
        try:
            cg = shape.Center()
            cg = [cg.x, cg.y, cg.z]
        except Exception:
            cg = [bb.center.x, bb.center.y, bb.center.z]
        manifest.append(dict(name=name, group=group, color=color, material=material, explode=list(explode), printed=printed,
                             skin=skin, opacity=opacity, step=os.path.relpath(step, OUT), stl=os.path.relpath(stl, OUT),
                             volume_mm3=abs(shape.Volume()), bbox=[bb.xlen, bb.ylen, bb.zlen], centroid=cg))
        log('exported', name, 'vol cm3 %.1f' % (shape.Volume() / 1000), 'valid', shape.isValid(), 'bbox %.0f x %.0f x %.0f' % (bb.xlen, bb.ylen, bb.zlen))
    hull = build_hull()
    bow = build_bow(hull)
    hull['hull_seg1'] = hull['hull_seg1'].cut(cyl_between((P.PITOT['x_tip'], 0, P.PITOT['z']), (P.PITOT['x_tip'] + P.PITOT['hole_len'] + 55.0, 0, P.PITOT['z']), P.PITOT['hole_d'] / 2))   # rev 2.1 hw: pitot hole in the nose
    build_mid(hull)
    plugs = add_access(hull)
    exs = {f'hull_seg{i + 1}': (i * 55 - 220) for i in range(N_SEG)}
    for nm, sh in bow.items():
        if nm.startswith('outlet'):
            export(nm, sh, 'propulsion', COLORS['edf'], 'PETG', [exs['hull_seg2'] + 40, 90 if nm.endswith('L') else -90, 160], printed=True)
        elif nm.startswith('cots_edf'):
            export(nm, sh, 'cots', COLORS['cots'], 'cots', [exs['hull_seg2'], 0, 300])
        elif nm == 'edf_bulkhead':
            export(nm, sh, 'propulsion', COLORS['edf'], 'PETG', [exs['hull_seg2'], 0, 300], printed=True)
        elif nm.startswith('intake_duct'):
            export(nm, sh, 'propulsion', COLORS['edf'], 'PETG', [exs['hull_seg1'] + 20, 70 if nm.endswith('L') else -70, 220], printed=True)
        elif nm.startswith('glazing'):
            export(nm, sh, 'hull', COLORS['glazing'], 'PETG', [exs['hull_seg1'], 60 if nm.endswith('L') else -60, 160], printed=True)
    tubs, tinfo = build_tubs()
    for nm, sh in tubs.items():
        if nm.startswith('bay_'):
            export(nm, sh, 'bay', COLORS['tub'], 'PETG', [exs['hull_seg4'] + 55, 0, 230], printed=True)
        elif nm.startswith('lid_'):
            export(nm, sh, 'bay', COLORS['lid'], 'PETG', [exs['hull_seg4'] + 55, 0, 330], printed=True)
        elif nm == 'esc_heatsink_plate':
            export(nm, sh, 'bay', COLORS['alu'], 'aluminium', [exs['hull_seg5'], -40, 230])
        elif nm in ('cots_battery', 'cots_lipo_bag'):
            export(nm, sh, 'cots', COLORS['cots'], 'cots', [exs['hull_seg3'], 0, 120])
        else:
            export(nm, sh, 'cots', COLORS['cots'], 'cots', [exs['hull_seg4'] + 55, 0, 230])
    for nm, sh in build_cradle().items():
        export(nm, sh, 'bay', COLORS['tub'], 'PETG', [exs['hull_seg3'], 0, 60], printed=True)
    for nm, sh in build_floats().items():
        sy = 1 if '_L_' in nm else -1
        export(nm, sh, 'floats', COLORS['float'], 'LW-PLA', [0 if 'front' in nm else 40, sy * 170, -160], printed=True)
    for nm, sh in build_wand().items():
        export(nm, sh, 'wand', COLORS['wand'], 'cots' if nm.startswith('cots') else ('carbon_rod' if nm == 'wand_rod' else 'PETG'),
               [60, 140, -60], printed=not (nm.startswith('cots') or nm == 'wand_rod'))
    gear = build_gear(hull)
    for nm, sh in gear.items():
        export(nm, sh, 'gear', COLORS['gear'] if not nm.startswith('cots') else COLORS['cots'], 'cots' if nm.startswith('cots') else 'PETG',
               [0, 0, -260], printed=not nm.startswith('cots'))
    hull.update(plugs)
    for nm, sh in hull.items():
        if nm.startswith('hull_seg'):
            export(nm, sh, 'hull', COLORS['hull'], 'LW-PLA', [exs[nm], 0, 160], printed=True)
        elif nm.startswith('belly'):
            k = int(nm[-1]); export(nm, sh, 'hull', COLORS['belly'], 'LW-PLA', [exs[f'hull_seg{k + 3}'], 0, -150], printed=True)
        elif nm.startswith('hull_plug'):
            export(nm, sh, 'hull', COLORS['hatch'], 'LW-PLA', [exs['hull_seg%d' % int(nm.split('_J')[1])], 0, 200], printed=True)
        elif nm.startswith('hatch'):
            export(nm, sh, 'hull', COLORS['hatch'], 'LW-PLA', [exs[f'hull_seg{HATCH_SEG[nm]}'], 0, 420], printed=True)
    for nm, sh in build_fillets().items():
        export(nm, sh, 'hull', COLORS['fillet'], 'LW-PLA', [-40, 70 if nm.endswith('L') else -70, -40], printed=True)
    wing = A.build_wing(None)
    ex = dict(wing_center=[0, 0, -90], wing_panel_L=[0, 150, -90], wing_panel_R=[0, -150, -90])
    for nm, d in wing.items():
        export(nm + '_structure', d['structure'], 'wing', COLORS['wood'], 'wood', ex[nm])
        export(nm + '_film', d['skin'], 'wing', COLORS['skin'], 'film', ex[nm], skin=True)
        mass_items += [(nm, *m) for m in d['mass']]
    tail = A.build_tail()
    _T = A.TAIL; _xq = _T['x_le'] + 0.25 * _T['cr']
    for _k in ('structure', 'skin'):                 # rev 2.1 tailplane incidence about the root quarter chord (Y axis; + = LE up)
        tail['tailplane'][_k] = tail['tailplane'][_k].rotate(cq.Vector(_xq, 0, _T['z']), cq.Vector(_xq, 1, _T['z']), P.TAIL_INC_DEG)
    (cxa, cza), (cxb, czb) = conduit_line()
    cond = cyl_between((cxa, 0, cza - 12), (cxb, 0, czb), CONDUIT['od'] / 2, CONDUIT['id'] / 2)
    tail['fin']['structure'] = compound([tail['fin']['structure'], cond])
    tail['fin']['mass'].append(('pvc', cond.Volume(), 'wiring conduit 12x10'))
    ex = dict(tailplane=[260, 0, 300], fin=[260, 0, 150])
    for nm, d in tail.items():
        export(nm + '_structure', d['structure'], 'tail', COLORS['wood'], 'wood', ex[nm])
        export(nm + '_film', d['skin'], 'tail', COLORS['skin'], 'film', ex[nm], skin=True)
        mass_items += [(nm, *m) for m in d['mass']]
    nac = build_nacelle(tail['tailplane']['skin'])
    for nm, sh in nac.items():
        if nm.startswith('cots_prop'):
            export(nm, sh, 'cots', COLORS['prop'], 'cots', [200, 0, 420], opacity=0.35)
        elif nm.startswith('cots'):
            export(nm, sh, 'cots', COLORS['cots'], 'cots', [230, 0, 420])
        else:
            # pylon is a fairing -> LW-PLA; the nacelle carries the motor firewall -> PETG
            export(nm, sh, 'propulsion', COLORS['pod'], 'PETG' if nm == 'tail_nacelle' else 'LW-PLA', [260, 0, 420 if nm == 'tail_nacelle' else 360], printed=True)
    json.dump(dict(rev=2, parts=manifest, wood_items=mass_items, tubs=tinfo, seal=SEAL,
                   layout=dict(X_WLE=X_WLE, TAIL=TAIL, FIN=FIN, NAC=NAC, PYLON=PYLON, EDF=EDF, SEG_X=SEG_X, HULL_LEN=HULL_LEN,
                               X_STEP=X_STEP, FLAP_Y=FLAP_Y, AIL_Y=AIL_Y, TE_CHORD=TE_CHORD, FLOAT=FLT, WAND=WAND, GEAR=GEAR)),
              open(os.path.join(OUT, 'manifest.json'), 'w'), indent=1, default=float)
    for exploded in (False, True):
        asm = cq.Assembly(name='orlyonok_rev2' + ('_exploded' if exploded else ''))
        for m in manifest:
            loc = cq.Location(V(*m['explode'])) if exploded else cq.Location()
            asm.add(SHAPES[m['name']], name=m['name'], loc=loc, color=cq.Color(*m['color'], 0.35 if m['skin'] else 1.0))
        fn = os.path.join(OUT, 'orlyonok_rev2_assembly' + ('_exploded' if exploded else '') + '.step')
        asm.export(fn, 'STEP', write_pcurves=False)
        log('assembly saved', fn)

if __name__ == '__main__':
    main()
