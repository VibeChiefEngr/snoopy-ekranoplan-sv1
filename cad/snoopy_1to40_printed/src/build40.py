"""Project Snoopy Rev P (all-printed LW-PLA) at 1:40 (default; SNOOPY_SCALE env overrides, e.g. 45).
Every airframe part is 3D printed: single-wall (0.5 mm, 1 line) LW-PLA skins with printed-in 45-degree geodetic ribs,
2-line (>= 1.0 mm) walls at joints / pin bosses / hinge lugs / spar sleeves / servo + torque-rod mounts.
Keyed PETG pins (P4 = D4, P3 = D3, asymmetric patterns) at every segment joint + carbon spar tubes.
Architecture kept from 1:60 h3: servos in the hull (1 aileron + 1 flap servo), coaxial torque rods on the hinge line,
quick-swap battery hatch with 2 quarter-turn cams, splash-proof dry bay.  1:60 trees are NOT touched (geometry is read
from the shared 1:30 trace via geom40.py).
Run:  <repo>/cad/venv/bin/python src/build40.py      (from cad/snoopy_1to40_printed)"""
import os, sys, json, math, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import cadquery as cq
from cadquery import Vector as V
from shapely.geometry import Polygon, box as sbox
import geom40 as G
from cadlib import *

S = G.SCALE; F = 60.0 / S            # factor vs the 1:60 h3 positions
ROOT = os.path.join(HERE, '..'); OUT = os.path.join(ROOT, ('exports' if S == 40 else f'exports_1to{int(S)}') + ('_semi' if G.WING == 'semi' else ''))
OSTEP, OSTL = os.path.join(OUT, 'step'), os.path.join(OUT, 'stl')
os.makedirs(OSTEP, exist_ok=True); os.makedirs(OSTL, exist_ok=True)
T0 = time.time()
def log(*a): print(f'[{time.time() - T0:6.1f}s]', *a, flush=True)
PARTS = {}
def add(name, shape, group, material='LW-PLA', kind='printed', up=(0, 0, 1), qty=1, note='', walls=None):
    PARTS[name] = dict(shape=shape, group=group, material=material, kind=kind, up=list(up), qty=qty, note=note, walls=walls or {})
    log(f'{name:30s} valid={shape.isValid()} solids={len(shape.Solids())} V={shape.Volume() / 1000:.1f} cm3')

# ------------------------------------------------------------------ print rules (manufacturability)
SKIN = 0.5          # 1 line @ 0.5 mm line width (0.4 outlet), LW-PLA single wall
T2 = 1.0            # 2 lines: joints, bosses, lugs, sleeves, rear (hinge) walls, hull bottom
T_HULL_TOP = 0.8    # hull above Z_THIN (2 x 0.4 lines)
Z_THIN = 40.0 * F   # hull: 1.0 mm below this waterline height (keel / bottom / spray zone)
RIB = 0.5           # printed-in geodetic ribs (1 line)
CLR_PIN = 0.2       # diametral pin clearance (0.1 mm radial)
PINS = dict(P4=dict(d=4.0, L=16.0), P3=dict(d=3.0, L=12.0))   # D-pins, 0.5 mm flat, printed flat on the flat
SPAR = dict(od=8.0, id=6.0, bore=8.3, y_end=0.762 * G.SEMI)   # 8/6 carbon tube, one piece through the hull
TSPAR = dict(od=4.0, id=2.0, bore=4.3)                         # tail spars (one per side, in the stub sockets)
FLAP_TUBE = dict(od=4.0, id=3.0, bore=4.4)                     # carbon flap torque tube (coaxial)
FLAP_BRASS = dict(od=5.0, id=4.1, bore=5.4, L=40.0)            # brass sleeve glued on the flap-tube root: runs in the hull bushing, clamped by the horn grub screw
AIL_ROD = dict(d=2.0, bore=2.3)                                # steel 2 mm aileron torque rod inside the flap tube
ELEV_ROD = dict(d=2.0, bore=2.3); RUD_ROD = dict(d=3.0, bore=3.3)
Y_ROOT = G.hull_params(600.0)[0] + 5.0     # wing root face (hull half-beam + fillet): 49.6 mm at 1:40
Y_JOINT = G.AIL_Y[0]                       # inboard/outboard wing segment joint = flap/aileron break
X_SPAR_C = 0.28
HULL_CUTS = [0.0, 240.0 * F / 1.5, G.X_WLE, 690.0 * F / 1.5, 920.0 * F / 1.5, G.HULL_LEN]
HATCH_B = dict(x=(258.0 * F / 1.5, 440.0 * F / 1.5), hw=33.0 * F / 1.5)     # battery + avionics hatch in H2 (moved forward for CG; 2 cams)
HATCH_S = dict(x=(696.0 * F / 1.5, 760.0 * F / 1.5), hw=26.0 * F / 1.5)     # servo hatch, wholly in H4 (aft of the H3/H4 joint at 690); held by the battery-lid lip
SHELF_Z = 60.0 * F / 1.5
TAIL_STUB_Y = 18.0 * F / 1.5
Z_FIN_SPLIT = G.FIN['z_top'] - 9.5 * F / 1.5   # fin / stub-pylon split plane
XF_SPLIT = None                                   # float split x (set in floats(): between the two wing-tip pins)
Z_FM = 0.5 * (G.FIN['z_root'] + Z_FIN_SPLIT)       # lower / upper fin split (bed fit)

def teardrop_cyl(p0, p1, r, up):
    """horizontal bore printable without support: circle + 45-deg roof towards 'up' (unit vector normal to the axis)."""
    c = cyl(p0, p1, r)
    p0, p1, up = np.array(p0, float), np.array(p1, float), np.array(up, float)
    ax = (p1 - p0) / np.linalg.norm(p1 - p0); side = np.cross(ax, up)
    a = r / math.sqrt(2); tip = r * math.sqrt(2)
    pts = [up * a + side * a, up * tip, up * a - side * a]
    w = wire3([tuple(p0 + q) for q in pts])
    pr = cq.Solid.extrudeLinear(cq.Face.makeFromWires(w), V(*(p1 - p0)))
    return c.fuse(pr)

def boss_socket(face_pt, axis, d_sock, depth, outer, into=1, web=None, gus=None):
    """pin boss (2-line wall) + blind socket at a joint face; axis = unit vector INTO the part. 45-deg cone closes the boss.
    web = thickness-direction vector for a boss that HANGS from the top face of a print: adds a 1.0 mm web across the
          section with an inverted-V (45 deg) underside, so the boss grows out of the skins instead of starting in mid-air.
    gus = print-up vector for a boss that sticks out SIDEWAYS from a vertical wall: teardrop boss (keel down), teardrop
          socket (roof up) and a 45-deg gusset under it."""
    p0 = np.array(face_pt, float); a = np.array(axis, float) * into
    ro = d_sock / 2 + 1.2; D1 = depth + 1.0
    if gus is not None:
        u = np.array(gus, float); u /= np.linalg.norm(u)
        body = teardrop_cyl(p0 - a * 0.01, p0 + a * D1, ro, -u)
        n = np.cross(a, u); n /= np.linalg.norm(n); ut = -u * ro * math.sqrt(2) + u * 0.3
        tri = [p0 - a * 0.01 + ut, p0 + a * D1 + ut, p0 - a * 0.01 + ut - u * (D1 + 0.01)]
        g = cq.Solid.extrudeLinear(cq.Face.makeFromWires(wire3([tuple(q - n * T2 / 2) for q in tri])), V(*(n * T2)))
        b = body.fuse(g).intersect(outer)
        sock = teardrop_cyl(p0 - a * 1.0, p0 + a * depth, d_sock / 2, u)
        return b, sock
    body = cyl(p0 - a * 0.01, p0 + a * D1, ro)
    cone = cq.Solid.makeCone(ro, 0.3, ro - 0.3, V(*(p0 + a * D1)), V(*a))
    body = body.fuse(cone)
    if web is not None:
        t = np.array(web, float); t = t - a * np.dot(t, a); t /= np.linalg.norm(t); n = np.cross(a, t); H = 40.0
        pl = [(0, -H), (D1 + ro + H, -H), (D1 + ro, 0), (D1 + ro + H, H), (0, H)]
        w = wire3([tuple(p0 + a * x + t * y - n * T2 / 2) for x, y in pl])
        body = body.fuse(cq.Solid.extrudeLinear(cq.Face.makeFromWires(w), V(*(n * T2))))
    b = body.intersect(outer)
    sock = cyl(p0 - a * 1.0, p0 + a * depth, d_sock / 2)
    return b, sock

def sockd(kind): return PINS[kind]['d'] + CLR_PIN

# ------------------------------------------------------------------ wing sections
def af_pts(c, part, inset=0.0, rear_extra=0.0):
    p = G.af_poly(c)
    xh = c - G.TE_CHORD
    if part == 'main': p = p.intersection(sbox(-1, -50, xh - 0.6, 80))
    elif part == 'aft': p = p.intersection(sbox(xh + 0.6, -50, c + 1, 80))
    if inset:
        p = p.buffer(-inset, join_style=2)
        if part == 'main': p = p.intersection(sbox(-1, -50, xh - 0.6 - rear_extra, 80))
        if part == 'full_te':     # full chord, solid TE where thinner than 2 skins
            pass
    if p.is_empty or p.area < 2.0: return None
    if p.geom_type == 'MultiPolygon': p = max(p.geoms, key=lambda g: g.area)
    return p

def wloft(y0, y1, part, inset=0.0, rear_extra=0.0, n=80):
    ws = []
    for y in (y0, y1):
        p = af_pts(G.chord_at(y), part, inset, rear_extra)
        if p is None: return None
        ws.append(section_wire_xz(resample(p, n), G.xle_at(y), y, 0.0))
    return loft(ws, ruled=True)

def af_thick_at(c, xc):
    p = G.af_poly(c); ln = p.intersection(sbox(xc * c - 0.01, -50, xc * c + 0.01, 80))
    b = ln.bounds; return b[1], b[3]

def hinge_x(y): return G.xle_at(y) + G.chord_at(y) - G.TE_CHORD
def hinge_z(y):
    c = G.chord_at(y); lo, hi = af_thick_at(c, 1 - (G.TE_CHORD - 4.4) / c); return 0.5 * (lo + hi)
def spar_pt(y):
    c = G.chord_at(y); lo, hi = af_thick_at(c, X_SPAR_C); return (G.xle_at(y) + X_SPAR_C * c, y, 0.5 * (lo + hi))
HZ0, HZ1 = hinge_z(Y_ROOT), hinge_z(G.SEMI)
AX_OFF = 4.4      # hinge axis sits 4.4 mm behind the hinge gap, inside the control-surface LE boss
def axis_pt(y):
    f = (abs(y) - Y_ROOT) / (G.SEMI - Y_ROOT); return (hinge_x(abs(y)) + AX_OFF, y, HZ0 + f * (HZ1 - HZ0))

def lug_xy(xa, xb, y_lo, y_hi, s, za, zb, cham=11.0):
    """lug plate in the x-y plane, 45-deg gusset on the root side (print-down side for root-down prints)."""
    pts = [(xa, s * (y_lo - cham)), (xb, s * y_lo), (xb, s * y_hi), (xa, s * y_hi)]
    return cq.Solid.extrudeLinear(cq.Face.makeFromWires(wire3([(x, y, za) for x, y in pts])), V(0, 0, zb - za))

def geodetic(inner, x0, x1, y0, y1, zlo, zhi, pitch, yflip=1):
    """45-deg ribs (both directions) as RIB-thick plates, clipped to 'inner' (printable at 45 deg when y is vertical)."""
    ribs = []
    L = 2.0 * (abs(x1 - x0) + abs(y1 - y0)); xc = 0.5 * (x0 + x1); yc = 0.5 * (y0 + y1)
    for sgn in (1, -1):
        for k in np.arange(-L / 2, L / 2, pitch):
            pl = cq.Solid.makeBox(L, RIB, zhi - zlo, V(-L / 2, -RIB / 2, zlo))
            pl = pl.rotate(V(0, 0, 0), V(0, 0, 1), 45 * sgn).translate(V(xc + k, yc, 0))
            ribs.append(pl)
    r = fuse_all(ribs)
    return r.intersect(inner)

# ------------------------------------------------------------------ hull
def hull_wire(x, inset, aft): return wire3([(x, y, z) for (y, z) in G.sec_yz(x, inset, aft)])
def hloft(x0, x1, inset=0.0, aft=None):
    aft = (x0 >= G.X_STEP - 1e-6) if aft is None else aft
    return loft([hull_wire(x, inset, aft) for x in G.stations(x0, x1, aft, maxdx=30.0)])
def hloft_any(x0, x1, inset=0.0):
    if x0 < G.X_STEP < x1:
        return hloft(x0, G.X_STEP, inset, False).fuse(hloft(G.X_STEP, x1, inset, True))
    return hloft(x0, x1, inset)

def land_ring(xj, sgn):
    """2-line joint land: 6 mm wide band inside the skin at a joint face, 45-deg chamfer away from the face (printable both ways)."""
    aft = xj > G.X_STEP + 1e-6 or (abs(xj - G.X_STEP) < 1e-6 and sgn > 0)
    xa, xb = (xj, xj + sgn * 7.0)
    o = loft([hull_wire(xa, 0.5, aft), hull_wire(xb, 0.5, aft)], True)
    i = loft([hull_wire(xa, 6.5, aft), hull_wire(xb, 0.6, aft)], True)
    return o.cut(i)

HULL_PIN_FR = [(0.12, 'P4'), (0.47, 'P4'), (0.80, 'P3')]   # fractions along the land path: asymmetric -> one way only
def hull_pin_pts(xj):
    aft = xj > G.X_STEP + 1e-6
    pts = G.sec_yz(xj, 3.5 + 0.5, aft); pts = np.array(pts)
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([pts, pts[:1]]), axis=0), axis=1))]
    out = []
    for fr, kind in HULL_PIN_FR:
        s = fr * seg[-1]; i = np.searchsorted(seg, s) - 1; i = max(0, min(i, len(pts) - 1)); j = (i + 1) % len(pts)
        t = (s - seg[i]) / max(seg[i + 1] - seg[i], 1e-9); y, z = pts[i] + t * (pts[j] - pts[i])
        out.append(((xj, y, z), kind))
    return out

def wing_stub(outer_only=False):
    """wing centre section inside the hull footprint, root faces at +-Y_ROOT (part of the hull segments)."""
    o = wloft(-Y_ROOT, Y_ROOT, 'full')
    return o

def wloft_full(y0, y1, inset=0.0):
    ws = []
    for y in (y0, y1):
        p = G.af_poly(G.chord_at(y))
        if inset: p = p.buffer(-inset, join_style=2)
        if p.geom_type == 'MultiPolygon': p = max(p.geoms, key=lambda g: g.area)
        ws.append(section_wire_xz(resample(p, 80), G.xle_at(y), y, 0.0))
    return loft(ws, ruled=True)

def edf_ducts():
    """2 x AEO 30 mm EDF: deck intake -> fan housing (32.4 bore, 1.2 wall) -> side outlet ahead of the wing (fixed, 12 deg down)."""
    k = F / 1.5; outs, ins = [], []
    for s in (1, -1):
        y = s * 19.0 * k; zf = 75.0 * k
        pin = (95.0 * k, s * 16.0 * k, 125.0 * k); f0 = (140.0 * k, y, zf); f1 = (182.0 * k, y, zf)
        pex = (232.0 * k, s * 56.0 * k, zf - 12.0 * k)
        for a, b, ro, ri in ((pin, f0, 17.4, 16.2), (f0, f1, 17.4, 16.2), (f1, pex, 17.4, 16.2)):
            outs.append(cyl(a, b, ro)); ins.append(cyl(np.array(a) - (np.array(b) - np.array(a)) * 0.02, np.array(b) + (np.array(b) - np.array(a)) * 0.08, ri))
        outs += [sphere(f0, 17.4), sphere(f1, 17.4)]; ins += [sphere(f0, 16.2), sphere(f1, 16.2)]
    return fuse_all(outs), fuse_all(ins)

def hull_segments():
    log('hull')
    outer_all = hloft_any(0.0, G.HULL_LEN, 0.0)
    stub_o = wloft_full(-Y_ROOT, Y_ROOT)
    stub_i = wloft_full(-Y_ROOT + T2, Y_ROOT - T2, T2)
    edf_o, edf_i = edf_ducts()
    names = ['H1_bow_edf_camera', 'H2_battery_avionics_bay', 'H3_wing_stub_spar', 'H4_wing_servo_bay', 'H5_aft_fin_socket']
    for i, nm in enumerate(names):
        x0, x1 = HULL_CUTS[i], HULL_CUTS[i + 1]
        clip = bx(x0, x1, -300, 300, -100, 400)
        outer = hloft_any(x0, x1, 0.0)
        ia, ib = (x0 + 1.5 if i == 0 else x0 - 1), (x1 - 1.5 if i == 4 else x1 + 1)
        inner1 = hloft_any(max(ia, 0.6), min(ib, G.HULL_LEN - 0.6), T2)
        inner08 = hloft_any(max(ia, 0.6), min(ib, G.HULL_LEN - 0.6), T_HULL_TOP)
        void = inner1.fuse(inner08.intersect(bx(-10, 2000, -300, 300, Z_THIN, 500)))
        has_stub = x1 > G.X_WLE + 1 and x0 < G.X_WLE + G.CR
        if has_stub:
            outer = outer.fuse(stub_o.intersect(clip)); void = void.fuse(stub_i.intersect(bx(x0 - 1, x1 + 1, -300, 300, -100, 400)))
        sh = outer.cut(void)
        up = (-1, 0, 0) if i == 0 else (1, 0, 0)          # print direction (segment stands on a joint face)
        upv = np.array(up, float)
        # joint lands + keyed pin bosses
        for xj, sgn in ((x0, 1), (x1, -1)):
            if xj in (0.0, G.HULL_LEN): continue
            sh = sh.fuse(land_ring(xj, sgn).intersect(outer))
            for p, kind in hull_pin_pts(xj):
                b, so = boss_socket(p, (sgn, 0, 0), sockd(kind), PINS[kind]['L'] / 2 + 0.5, outer)
                sh = sh.fuse(b).cut(so)
        if i == 0:
            sh = sh.fuse(edf_o.intersect(outer)).cut(edf_i)
        if i == 0:   # external camera saddle on the H1 deck aft of the EDF intakes (RunCam Thumb class, strapped; no hull penetration)
            xc = 205.0 * F / 1.5; zd = G.deck_z(xc)
            sad = bx(xc - 22, xc + 22, -16, 16, zd - 3, zd + 4).cut(bx(xc - 20, xc + 20, -14, 14, zd + 1.0, zd + 10))
            sh = sh.fuse(sad.cut(void))
        if has_stub:
            # spar sleeve through the hull (closed tube = no leak), teardrop for printing with x vertical
            p0 = spar_pt(Y_ROOT); xs, zs = p0[0], p0[2]
            if x0 < xs < x1:
                sl = teardrop_cyl((xs, -Y_ROOT, zs), (xs, Y_ROOT, zs), SPAR['bore'] / 2 + T2 + 0.2, upv)
                sh = sh.fuse(sl.intersect(outer)).cut(teardrop_cyl((xs, -Y_ROOT - 2, zs), (xs, Y_ROOT + 2, zs), SPAR['bore'] / 2, upv))
                # PETG wing-key sockets (sealed pockets) at 62 % chord, both sides
                c = G.chord_at(Y_ROOT); xk = G.xle_at(Y_ROOT) + 0.62 * c; lo, hi = af_thick_at(c, 0.62); zk = 0.5 * (lo + hi)
                for s in (1, -1):
                    ya, yb = sorted((s * (Y_ROOT - 22), s * Y_ROOT))
                    pocket_w = bx(xk - 10.2, xk + 10.2, ya, yb, zk - 5.2, zk + 5.2)
                    gus = cq.Solid.extrudeLinear(cq.Face.makeFromWires(wire3([(xk - 10.2, s * (Y_ROOT - 22), zk - 5.2), (xk - 10.2, s * Y_ROOT, zk - 5.2), (xk - 32.2, s * Y_ROOT, zk - 5.2)])), V(0, 0, 10.4))
                    gus = gus.cut(cq.Solid.extrudeLinear(cq.Face.makeFromWires(wire3([(xk - 11.2, s * (Y_ROOT - 19.5), zk - 4.2), (xk - 11.2, s * (Y_ROOT - 1), zk - 4.2), (xk - 29.7, s * (Y_ROOT - 1), zk - 4.2)])), V(0, 0, 8.4)))
                    yv0, yv1 = sorted((s * (Y_ROOT - 20.5), s * (Y_ROOT + 1)))
                    pocket_v = bx(xk - 8.2, xk + 8.2, yv0, yv1, zk - 3.7, zk + 3.7)
                    sh = sh.fuse(pocket_w.fuse(gus).intersect(outer)).cut(pocket_v)
            # torque-rod bushings (grease-packed, 12 mm long 2-line bosses) + horn bearing lugs inside the stub
            hx = hinge_x(Y_ROOT)
            if x0 < hx < x1:
                for s in (1, -1):
                    a0 = axis_pt(s * Y_ROOT); ya = s * (Y_ROOT - 12)
                    bos = teardrop_cyl((a0[0], ya, a0[2]), (a0[0], s * Y_ROOT, a0[2]), FLAP_BRASS['bore'] / 2 + 1.4, upv)
                    sh = sh.fuse(bos.intersect(outer)).cut(teardrop_cyl((a0[0], s * (Y_ROOT + 2), a0[2]), (a0[0], s * (Y_ROOT - 14), a0[2]), FLAP_BRASS['bore'] / 2, upv))
                    for yl in (Y_ROOT - 22, Y_ROOT - 36):
                        zt_ = a0[2] + 4.5; zb_ = -30.0
                        lug = cq.Solid.extrudeLinear(cq.Face.makeFromWires(wire3([(a0[0] - 4 - (zt_ - zb_), s * yl, zb_), (a0[0] + 4, s * yl, zb_), (a0[0] + 4, s * yl, zt_), (a0[0] - 4, s * yl, zt_)])), V(0, s * 3, 0))
                        sh = sh.fuse(lug.intersect(outer)).cut(teardrop_cyl((a0[0], s * (yl - 1), a0[2]), (a0[0], s * (yl + 4), a0[2]), FLAP_BRASS['bore'] / 2 if yl == Y_ROOT - 22 else 1.3, upv))
        if i == 3:   # servo shelf (2 x ES08MA II, outputs along x) with gussets; stuffing-tube-free (linkages stay inside)
            hw = HATCH_S['hw'] - 2
            shelf = bx(HATCH_S['x'][0] + 6, HATCH_S['x'][1] - 6, -hw, hw, SHELF_Z, SHELF_Z + 2.0)
            for xsv in (HATCH_S['x'][0] + 22, HATCH_S['x'][0] + 50):
                shelf = shelf.cut(bx(xsv - 6.1, xsv + 6.1, -11.8, 11.8, SHELF_Z - 1, SHELF_Z + 3))
            inner = hloft_any(x0, x1, T2)
            web = fuse_all([bx(HATCH_S['x'][0] + 6, HATCH_S['x'][1] - 6, s_ * hw - (2 if s_ > 0 else 0), s_ * hw + (0 if s_ > 0 else 2), 10, SHELF_Z) for s_ in (1, -1)])
            shelf = shelf.fuse(web).intersect(inner.fuse(bx(-1e4, 1e4, -1e3, 1e3, SHELF_Z - 0.1, SHELF_Z + 2.1)).intersect(outer))
            sh = sh.fuse(shelf)
        if i == 4:   # fin socket in the deck (fin tongue glued in, keyed pins)
            xl, c = fin_x(G.FIN['z_root'])
            tp = fin_sec(c, 'main', 0.0)
            zd = G.FIN['z_root']
            sock_o = loft([section_wire_xy(fin_sec(c, 'main', -1.2), xl, 0, zd - 16), section_wire_xy(fin_sec(c, 'main', -1.2), xl, 0, zd + 0.1)], True)
            sock_v = loft([section_wire_xy(fin_sec(c, 'main', -0.15), xl, 0, zd - 14), section_wire_xy(fin_sec(c, 'main', -0.15), xl, 0, zd + 5)], True)
            sh = sh.fuse(sock_o.intersect(outer)).cut(sock_v)
        # hatches
        for H, kind in ((HATCH_B, 'B'), (HATCH_S, 'S')):
            hx0, hx1 = H['x']
            if hx1 <= x0 or hx0 >= x1: continue
            zc = min(G.deck_z(hx0), G.deck_z(hx1)) - 4.0
            cut = bx(hx0, hx1, -H['hw'], H['hw'], zc, 400)
            lid = outer.intersect(cut).cut(void)
            frame = bx(hx0 - 3, hx1 + 3, -H['hw'] - 3, H['hw'] + 3, zc - 2.0, zc).cut(bx(hx0 + 2.5, hx1 - 2.5, -H['hw'] + 2.5, H['hw'] - 2.5, zc - 3, zc + 1))
            sh = sh.cut(cut).fuse(frame.intersect(outer))
            lid = lid.intersect(bx(hx0 + 0.25, hx1 - 0.25, -H['hw'] + 0.25, H['hw'] - 0.25, zc, 400))
            rim = bx(hx0 + 0.25, hx1 - 0.25, -H['hw'] + 0.25, H['hw'] - 0.25, zc, zc + 400).cut(bx(hx0 + 1.25, hx1 - 1.25, -H['hw'] + 1.25, H['hw'] - 1.25, zc - 1, 401)).intersect(outer)
            lid = lid.fuse(rim)
            if kind == 'B':
                for xc in (hx0 + 0.18 * (hx1 - hx0), hx0 + 0.82 * (hx1 - hx0)):
                    lid = lid.cut(cyl((xc, 0, zc - 1), (xc, 0, 400), 2.6))
                add('LID_battery_hatch', largest_solid(lid.clean()), 'hull', up=(0, 0, -1),
                    note='tool-free: 2 quarter-turn PETG cams, 1 mm closed-cell gasket tape', walls=dict(skin=T_HULL_TOP, rim=T2))
            else:
                tab = bx(hx1 - 1, hx1 + 6, -8, 8, zc - 1.0, zc)
                lid = lid.fuse(tab).cut(cyl((hx0 + 12, 0, zc - 1), (hx0 + 12, 0, 400), 2.6))     # 1 quarter-turn cam at the front
                add('LID_servo_hatch', largest_solid(lid.clean()), 'hull', up=(0, 0, -1),
                    note='aft tab hooks under the deck, 1 quarter-turn PETG cam at the front (no screws)', walls=dict(skin=T_HULL_TOP, rim=T2))
        sh = largest_solid(sh.clean())
        add(nm, sh, 'hull', up=up, note='LW-PLA; 1.0 mm below z %.0f, 0.8 mm above; 2-line joint lands + keyed P4/P4/P3 pins; glue joints (watertight)' % Z_THIN,
            walls=dict(bottom=T2, top=T_HULL_TOP, lands=T2, bosses=1.2))
    PARTS['_outer_all'] = dict(shape=outer_all)

# ------------------------------------------------------------------ wing panels
def wing_panels():
    log('wing')
    xh = hinge_x
    for s, side in ((1, 'L'), (-1, 'R')):
        for seg, (ya, yb) in (('W1', (Y_ROOT, Y_JOINT)), ('W2', (Y_JOINT, G.SEMI))):
            Ya, Yb = s * ya, s * yb
            # outer: full chord minus control-surface envelope (flap on W1 from FLAP_Y[0], aileron on W2)
            outer = wloft_full(Ya, Yb)
            cs0 = G.FLAP_Y[0] if seg == 'W1' else ya
            # control-surface cut: 45-deg planform end on the inboard flap end (printable roof), straight elsewhere
            ys0 = s * cs0; ys1 = s * (yb + 5)
            poly = [(xh(cs0) - 0.6, ys0), (xh(yb) - 0.6, ys1), (G.xle_at(yb) + G.chord_at(yb) + 5, ys1), (G.xle_at(cs0) + G.chord_at(cs0) + 5, ys0 + s * 0.0)]
            if seg == 'W1':
                poly = [(xh(cs0) - 0.6, ys0), (xh(yb) - 0.6, ys1), (G.xle_at(yb) + G.chord_at(yb) + 5, ys1),
                        (G.xle_at(cs0) + G.chord_at(cs0) + 5, ys0 + s * (G.TE_CHORD + 5)), (xh(cs0) + 0.6, ys0)]
            cs_env = cq.Solid.extrudeLinear(cq.Face.makeFromWires(wire3([(x, y, -20) for x, y in poly])), V(0, 0, 80))
            fixed_o = outer.cut(cs_env)
            # inner void: skin 0.5, 2-line rear (hinge) wall, closed root face (1.0) on the bed, open top
            inner = wloft_full(s * (ya + T2), s * (yb + 2), SKIN)
            inner = inner.cut(cs_env.translate(V(-T2, 0, 0))).cut(cs_env.translate(V(-0.71 * T2, -s * 0.71 * T2, 0)))
            sh = fixed_o.cut(inner)
            # geodetic ribs
            zmax = 0.15 * G.chord_at(ya) + 2
            sh = sh.fuse(geodetic(inner, G.xle_at(ya), xh(ya), ya * s, yb * s, -1, zmax, 70.0 * F / 1.5))
            # spar sleeve (2-line) + bore
            p0, p1 = spar_pt(ya), spar_pt(min(yb, SPAR['y_end']))
            if ya < SPAR['y_end']:
                q0 = (p0[0], s * p0[1], p0[2]); q1 = (p1[0], s * p1[1], p1[2])
                sl = cyl(q0, q1, SPAR['bore'] / 2 + T2 + 0.2).intersect(fixed_o)
                sh = sh.fuse(sl)
                d = np.array(q1) - np.array(q0); d /= np.linalg.norm(d)
                endc = np.array(q1) + d * (0 if yb <= SPAR['y_end'] else 0)
                if yb > SPAR['y_end']:
                    sh = sh.fuse(cq.Solid.makeCone(SPAR['bore'] / 2 + T2 + 0.2, 0.5, 6.0, V(*endc), V(*d)).intersect(fixed_o))
                sh = sh.cut(cyl(np.array(q0) - d * 3, np.array(q1) + d * (3 if yb <= SPAR['y_end'] else -T2), SPAR['bore'] / 2))
            # hinge axis: channel (fixed strip) + lugs with 45-deg chamfer (print up = +|y|)
            a0 = axis_pt(s * ya); a1 = axis_pt(s * yb)
            if seg == 'W1':
                ch = cyl(axis_pt(s * ya), axis_pt(s * (G.FLAP_Y[0] + 2)), FLAP_TUBE['bore'] / 2 + T2 + 0.2).intersect(fixed_o)
                sh = sh.fuse(ch)
                lug_ys = [0.5 * (G.FLAP_Y[0] + yb)]
                bore = FLAP_TUBE['bore']
            else:
                lug_ys = [ya + 4.0, 0.5 * (ya + yb), yb - 3.0]
                bore = AIL_ROD['bore']
            for yl in lug_ys:
                ap = axis_pt(s * yl); x_ = ap[0]
                lug = lug_xy(x_ - 11, x_ + bore / 2 + 1.4, yl - 2.5, yl + 2.5, s, -5, ap[2] + bore / 2 + 1.4).intersect(outer)
                sh = sh.fuse(lug)
            sh = sh.cut(cyl(np.array(a0) + np.array([0, -s * 2, 0]), np.array(a1) + np.array([0, s * 2, 0]), (FLAP_TUBE['bore'] if seg == 'W1' else AIL_ROD['bore']) / 2))
            if seg == 'W1':
                sh = sh.cut(cyl(axis_pt(s * (ya - 2)), axis_pt(s * (G.FLAP_Y[0] + 2)), FLAP_TUBE['bore'] / 2))
            # root features
            if seg == 'W1':
                c = G.chord_at(ya); xk = G.xle_at(ya) + 0.62 * c; lo, hi = af_thick_at(c, 0.62); zk = 0.5 * (lo + hi)
                y0k, y1k = sorted((s * ya, s * (ya + 24)))
                pw = bx(xk - 10.2, xk + 10.2, y0k, y1k, zk - 5.2, zk + 5.2).intersect(fixed_o)
                sh = sh.fuse(pw).cut(bx(xk - 8.2, xk + 8.2, *sorted((s * (ya - 1), s * (ya + 22))), zk - 3.7, zk + 3.7))
                sh = sh.cut(cyl((xk, s * (ya + 11), -5), (xk, s * (ya + 11), zk), 1.7))     # M3 nylon screw from below into the key insert
                # counterbore boss for the screw head (2-line)
            # keyed pins at the W1/W2 joint (P3 near LE at 12 %, P4 at 55 %): socket in both faces
            if True:
                yj = Y_JOINT; into = -1 if seg == 'W1' else 1
                for xc_, kind in ((0.12, 'P3'), (0.55, 'P4')):
                    c = G.chord_at(yj); lo, hi = af_thick_at(c, xc_)
                    fp = (G.xle_at(yj) + xc_ * c, s * yj, 0.5 * (lo + hi))
                    b, so = boss_socket(fp, (0, s, 0), sockd(kind), PINS[kind]['L'] / 2 + 0.5, fixed_o, into=into, web=((0, 0, 1) if into < 0 else None))
                    sh = sh.fuse(b).cut(so)
            if seg == 'W2':    # float pins at the tip (P3 at 40 %, P4 at 58 % of the tip chord)
                for xc_, kind in ((0.40, 'P3'), (0.58, 'P4')):
                    c = G.chord_at(G.SEMI); lo, hi = af_thick_at(c, xc_)
                    fp = (G.xle_at(G.SEMI) + xc_ * c, s * G.SEMI, min(0.5 * (lo + hi), 6.0 * F / 1.5 + 4))
                    b, so = boss_socket(fp, (0, s, 0), sockd(kind), PINS[kind]['L'] / 2 + 0.5, fixed_o, into=-1, web=(0, 0, 1))
                    sh = sh.fuse(b).cut(so)
            up = (0, s, 0)
            add(f'{seg}{side}_wing_{"inboard" if seg == "W1" else "outboard"}', largest_solid(sh.clean()), 'wing', up=up,
                note='single-wall LW-PLA + 45-deg geodetic ribs; print root-face down (open top end, closed by the mating part)',
                walls=dict(skin=SKIN, ribs=RIB, rear_wall=T2, root_face=T2, sleeve=T2, lugs=T2, bosses=1.2))
            # control surface
            if seg == 'W1': cy0, cy1, rb, nm = G.FLAP_Y[0] + 0.6, yb - 0.5, FLAP_TUBE['bore'], 'flap'
            else: cy0, cy1, rb, nm = ya + 0.5, yb - 0.3, AIL_ROD['bore'], 'aileron'
            co = wloft_full(s * cy0, s * cy1)
            cs = co.intersect(cs_env.translate(V(1.2, 0, 0)))
            ci = wloft_full(s * (cy0 + T2), s * (cy1 - T2), SKIN).intersect(cs_env.translate(V(1.2 + T2, 0, 0)))
            cs = cs.cut(ci)
            # LE boss around the axis (2-line) + bore
            cb0 = axis_pt(s * cy0); cb1 = axis_pt(s * cy1)
            cs = cs.fuse(cyl(cb0, cb1, rb / 2 + T2 + 0.2).intersect(co))
            cs = cs.cut(cyl(np.array(cb0) - np.array([0, s * 3, 0]), np.array(cb1) + np.array([0, s * 3, 0]), rb / 2))
            for yl in lug_ys:     # notches for the lugs (0.4 mm clearance)
                ap = axis_pt(s * yl)
                cs = cs.cut(bx(ap[0] - 12, ap[0] + 5.5, *sorted((s * (yl - 11.0), s * (yl + 2.9))), -5, 40))
            if seg == 'W1':   # flap end at the fixed strip has the 45-deg cut; also notch for the channel end
                pass
            cs = largest_solid(cs.clean())
            add(f'{"CF" if seg == "W1" else "CA"}{side}_{nm}', cs, 'wing', up=(0, s, 0),
                note=f'{nm}: single wall + 2-line LE boss on the hinge axis; glued to the {"4/3 carbon tube" if nm == "flap" else "2 mm steel rod"} (the rod is also the hinge pin)',
                walls=dict(skin=SKIN, le_boss=T2))

# ------------------------------------------------------------------ floats
def floats():
    global XF_SPLIT
    log('floats')
    Fl = G.FLT; L = Fl['x1'] - Fl['x0']
    ct_ = G.chord_at(G.SEMI); XF_SPLIT = G.xle_at(G.SEMI) + 0.49 * ct_     # between the 40 % (P3) and 58 % (P4) tip pins
    def fsec(x, inset):
        f = (x - Fl['x0']) / L
        k = min(1.0, (max(f, 0) / 0.22) ** 0.55) * min(1.0, ((1 - min(f, 1)) / 0.20) ** 0.7); k = max(k, 0.12)
        w = Fl['w'] * (0.55 + 0.45 * k) - 2 * inset
        zb = Fl['zb'] + 15 * F / 1.5 * max(0.0, (0.25 - f) / 0.25) ** 2 + inset
        zt = Fl['zt'] - 11 * F / 1.5 * max(0.0, (0.15 - f) / 0.15) ** 2 - 4 * F / 1.5 * max(0.0, (f - 0.85) / 0.15) ** 2 - inset
        zt = max(zt, zb + 3); zc, hh = 0.5 * (zb + zt), 0.5 * (zt - zb)
        pts = []
        for j in range(40):     # D-section: flat inner face (y = inset), superelliptic outboard
            th = 2 * math.pi * j / 40; c, s_ = math.cos(th), math.sin(th)
            yy = inset + max(0.0, w) * (abs(c) ** 0.5 if c > 0 else 0.0) if c > 0 else inset
            pts.append((yy, zc + hh * math.copysign(abs(s_) ** 0.5, s_)))
        # dedupe consecutive identical points
        out = [pts[0]]
        for p in pts[1:]:
            if abs(p[0] - out[-1][0]) + abs(p[1] - out[-1][1]) > 1e-3: out.append(p)
        return out
    for s, side in ((1, 'L'), (-1, 'R')):
        y0 = s * (G.SEMI + 0.3)
        def lf(inset, xa, xb, n=14):
            ws = []
            for x in np.linspace(xa, xb, n):
                pts = fsec(x, inset)
                ws.append(cq.Wire.makePolygon([V(x, y0 + s * py, pz) for py, pz in pts], close=True))
            return loft(ws, ruled=False)
        o = lf(0.0, Fl['x0'] + 0.5, Fl['x1'] - 0.5); i = lf(T2, Fl['x0'] + 4, Fl['x1'] - 4)
        P = o.cut(i)
        for xc_, kind in ((0.40, 'P3'), (0.58, 'P4')):
            c = G.chord_at(G.SEMI); lo, hi = af_thick_at(c, xc_)
            fp = (G.xle_at(G.SEMI) + xc_ * c, y0, min(0.5 * (lo + hi), 6.0 * F / 1.5 + 4))
            b, so = boss_socket(fp, (0, s, 0), sockd(kind), PINS[kind]['L'] / 2 + 0.5, o, into=1, gus=((-1, 0, 0) if fp[0] < XF_SPLIT else (1, 0, 0)))
            P = P.fuse(b).cut(so)
        # 289 mm float does not fit the 220 bed (even diagonally): split at XF_SPLIT into nose/tail halves that print
        # standing on the cut face, each closed there by a 2-line bulkhead (= 2 sealed compartments), 2 keyed pins, glued.
        xs_ = XF_SPLIT
        bh = o.intersect(bx(xs_ - T2, xs_ + T2, -1e3, 1e3, -1e3, 1e3))
        Pn = P.intersect(bx(-1e4, xs_, -1e3, 1e3, -1e3, 1e3)).fuse(bh.intersect(bx(xs_ - T2, xs_, -1e3, 1e3, -1e3, 1e3)))
        Pt = P.intersect(bx(xs_, 1e4, -1e3, 1e3, -1e3, 1e3)).fuse(bh.intersect(bx(xs_, xs_ + T2, -1e3, 1e3, -1e3, 1e3)))
        sec = fsec(xs_, 0.0); ymid = y0 + s * 0.5 * max(q[0] for q in sec); zlo = min(q[1] for q in sec); zhi = max(q[1] for q in sec)
        for zf_, kind in ((zlo + 0.28 * (zhi - zlo), 'P3'), (zlo + 0.72 * (zhi - zlo), 'P4')):
            fp = (xs_, ymid, zf_)
            b, so = boss_socket(fp, (-1, 0, 0), sockd(kind), PINS[kind]['L'] / 2 + 0.5, o, into=1); Pn = Pn.fuse(b).cut(so)
            b, so = boss_socket(fp, (1, 0, 0), sockd(kind), PINS[kind]['L'] / 2 + 0.5, o, into=1); Pt = Pt.fuse(b).cut(so)
        add(f'F{side}a_float_nose', largest_solid(Pn.clean()), 'float', up=(-1, 0, 0),
            note='stands on its bulkhead (cut face), nose up; 1.0 mm sealed shell; glued to the wing tip on 1 keyed pin + to the tail half on 2',
            walls=dict(skin=T2, bulkhead=T2, bosses=1.2))
        add(f'F{side}b_float_tail', largest_solid(Pt.clean()), 'float', up=(1, 0, 0),
            note='stands on its bulkhead (cut face), tail up; 1.0 mm sealed shell; glued to the wing tip on 1 keyed pin + to the nose half on 2',
            walls=dict(skin=T2, bulkhead=T2, bosses=1.2))

# ------------------------------------------------------------------ tail
def fin_sec(c, part, inset=0.0):
    p = G.af_poly(c, 'naca0010')      # symmetric section centred on y = 0 (the 1:60 copy shifted it by -0.05c: fixed)
    xh = G.FIN['x_hinge'] * c
    if part == 'main': p = p.intersection(sbox(-1, -60, xh - 0.6, 60))
    elif part == 'aft': p = p.intersection(sbox(xh + 0.6, -60, c + 1, 60))
    if inset: p = p.buffer(-inset, join_style=2)
    if p.is_empty or p.area < 2: return None
    if p.geom_type == 'MultiPolygon': p = max(p.geoms, key=lambda g: g.area)
    return resample(p, 64)
def fin_x(z):
    Fn = G.FIN; f = (z - Fn['z_root']) / Fn['h']
    return Fn['x_le_root'] + f * (Fn['x_le_top'] - Fn['x_le_root']), Fn['c_root'] + f * (Fn['c_top'] - Fn['c_root'])
def fin_loft(z0, z1, part, inset=0.0):
    ws = []
    for z in (z0, z1):
        xl, c = fin_x(z); pts = fin_sec(c, part, inset)
        if pts is None: return None
        ws.append(section_wire_xy(pts, xl, 0.0, z))
    return loft(ws, ruled=True)
def tail_c(y): Tl = G.TAIL; return Tl['cr'] + (Tl['ct'] - Tl['cr']) * abs(y) / (Tl['b'] / 2)
def tail_xl(y): Tl = G.TAIL; return Tl['x_le'] + math.tan(math.radians(Tl['sweep'])) * abs(y)
def tail_sec_poly(c, part, inset=0.0):
    p = G.af_poly(c, 'naca0010'); p = Polygon([(x, y - 0.05 * c) for x, y in p.exterior.coords])
    xh = G.TAIL['x_hinge'] * c
    if part == 'main': p = p.intersection(sbox(-1, -60, xh - 0.6, 60))
    elif part == 'aft': p = p.intersection(sbox(xh + 0.6, -60, c + 1, 60))
    if inset: p = p.buffer(-inset, join_style=2)
    if part == 'main' and inset: p = p.intersection(sbox(-1, -60, xh - 0.6 - T2, 60))
    if p.is_empty or p.area < 1.0: return None
    if p.geom_type == 'MultiPolygon': p = max(p.geoms, key=lambda g: g.area)
    return p
def tail_xform(px, pz, y):
    Tl = G.TAIL; xl = tail_xl(y); a = math.radians(G.TAIL_INC); ca, sa = math.cos(a), math.sin(a)
    xp = 0.25 * Tl['cr'] - (xl - Tl['x_le']); dx = px - xp
    return (xl + xp + dx * ca + pz * sa, y, Tl['z'] - dx * sa + pz * ca)
def tloft(y0, y1, part, inset=0.0):
    ws = []
    for y in (y0, y1):
        p = tail_sec_poly(tail_c(y), part, inset)
        if p is None: return None
        ws.append(wire3([tail_xform(px, pz, y) for px, pz in resample(p, 64)]))
    return loft(ws, ruled=True)
def tail_local_pt(xc, y): return tail_xform(xc * tail_c(y), 0.0, y)
TS_Y1 = 0.70 * G.TAIL['b'] / 2       # tail spar end
# tailplane segment joints: the 45-deg swept panels print root-down, so (segment height + tip chord + thickness) / sqrt2
# must stay < 216 mm.  Scale tail: 2 segments/side; semi-scale (bigger) tail: 3 segments/side.
_tb = G.TAIL['b'] / 2
T_JOINTS = [TAIL_STUB_Y + (_tb - TAIL_STUB_Y) * f for f in ((0.5,) if G.WING != 'semi' else (1 / 3, 2 / 3))]
T_JOINT = T_JOINTS[0]                # elevator split (inboard / outboard elevator)

def tail():
    log('tail')
    Fn = G.FIN; Tl = G.TAIL; z0, z1 = Fn['z_root'], Fn['z_top']
    # ---- fin (root-down print): single wall + geodetic ribs, 2-line hinge wall, root tongue, servo pockets
    fo = fin_loft(z0, Z_FIN_SPLIT, 'main')
    tongue_o = fin_loft(z0 - 14, z0 + 0.5, 'main', 0.15 + 0.0)
    xhf = lambda z: fin_x(z)[0] + Fn['x_hinge'] * fin_x(z)[1]
    slab = cq.Solid.extrudeLinear(cq.Face.makeFromWires(wire3([(xhf(z0 - 20) - 0.6 - T2, -50, z0 - 20), (xhf(z1 + 20) - 0.6 - T2, -50, z1 + 20),
                                                               (xhf(z1 + 20) + 500, -50, z1 + 20), (xhf(z0 - 20) + 500, -50, z0 - 20)])), V(0, 100, 0))
    fi = fin_loft(z0 + T2, Z_FIN_SPLIT + 2, 'main', SKIN).cut(slab)
    T0f = fo.cut(fi).fuse(tongue_o.cut(fin_loft(z0 - 12.5, z0 + 0.6, 'main', 1.15)))
    # ribs: 45 deg in the x-z plane (printable root-down)
    ribs = []
    Lr = 600
    for sgn in (1, -1):
        for k in np.arange(-400, 400, 60.0 * F / 1.5):
            pl = cq.Solid.makeBox(Lr, 40, RIB, V(-Lr / 2, -20, -RIB / 2)).rotate(V(0, 0, 0), V(0, 1, 0), 45 * sgn).translate(V(fin_x(z0)[0] + 80 + k, 0, 0.5 * (z0 + z1)))
            ribs.append(pl)
    T0f = T0f.fuse(fuse_all(ribs).intersect(fi))
    # servo pockets (ES08MA II) on alternate fin sides: elevator high, rudder low; 2-line walls
    for (zz, side) in ((z0 + 22.0 * F / 1.5, 1), (Z_FIN_SPLIT - 22.0 * F / 1.5, -1)):
        xlz, cz = fin_x(zz); xc = xlz + 0.42 * cz
        wall = bx(xc - 14.0, xc + 14.0, -7.5, 7.5, zz - 14.0, zz + 14.0).intersect(fo)
        T0f = T0f.fuse(wall)
        y0_, y1_ = (-5.75 - 0.3, 30.0) if side > 0 else (-30.0, 5.75 + 0.3)
        T0f = T0f.cut(bx(xc - 12.0, xc + 12.0, y0_, y1_, zz - 12.3, zz + 12.3))
    # rudder hinge lugs (2-line) with RUD_ROD bore along the hinge axis
    hz = lambda z: (fin_x(z)[0] + Fn['x_hinge'] * fin_x(z)[1] + 4.0, 0.0, z)
    fin_full = fin_loft(z0, Z_FIN_SPLIT, 'main').fuse(fin_loft(z0, Z_FIN_SPLIT, 'aft'))
    for zl in (z0 + 14, Z_FM + 16, Z_FIN_SPLIT - 8):
        p = hz(zl)
        pts = [(p[0] - 11, zl - 3 - 11), (p[0] + 3.0, zl - 3), (p[0] + 3.0, zl + 3), (p[0] - 11, zl + 3)]
        lug = cq.Solid.extrudeLinear(cq.Face.makeFromWires(wire3([(x, -4.0, z) for x, z in pts])), V(0, 8, 0))
        lug = lug.intersect(fin_full.fuse(bx(p[0] - 1, p[0] + 5, -5, 5, zl - 3, zl + 3)))
        T0f = T0f.fuse(lug)
    T0f = T0f.cut(cyl(hz(z0 - 2), hz(Z_FIN_SPLIT + 2), RUD_ROD['bore'] / 2))
    # keyed pins fin top -> stub/pylon (P4 front, P3 aft) and wire/pushrod channel
    for xc_, kind in ((0.22, 'P4'), (0.55, 'P3')):
        xl, c = fin_x(Z_FIN_SPLIT); fp = (xl + xc_ * c, 0.0, Z_FIN_SPLIT)
        b, so = boss_socket(fp, (0, 0, -1), sockd(kind), PINS[kind]['L'] / 2 + 0.5, fo, into=1, web=(0, 1, 0))
        T0f = T0f.fuse(b).cut(so)
    # the swept fin (x 886 -> 1214 over 139 mm) does not fit the 220 bed in one piece: split at mid-height Z_FM,
    # upper piece stands on a closed 2-line bulkhead (wire hole), lower piece open-topped; 2 keyed pins, glued.
    lo_ = T0f.intersect(bx(-1e4, 1e4, -1e3, 1e3, -1e3, Z_FM)); up_ = T0f.intersect(bx(-1e4, 1e4, -1e3, 1e3, Z_FM, 1e3))
    bh = fo.intersect(bx(-1e4, 1e4, -1e3, 1e3, Z_FM, Z_FM + T2))
    xlm, cm = fin_x(Z_FM)
    bh = bh.cut(cyl((xlm + 0.40 * cm, 0, Z_FM - 1), (xlm + 0.40 * cm, 0, Z_FM + T2 + 1), 4.0))
    up_ = up_.fuse(bh)
    for xc_, kind in ((0.20, 'P4'), (0.58, 'P3')):
        fp = (xlm + xc_ * cm, 0.0, Z_FM)
        b, so = boss_socket(fp, (0, 0, -1), sockd(kind), PINS[kind]['L'] / 2 + 0.5, fo, into=1, web=(0, 1, 0))
        lo_ = lo_.fuse(b).cut(so)
        b, so = boss_socket(fp, (0, 0, 1), sockd(kind), PINS[kind]['L'] / 2 + 0.5, fo, into=1)
        up_ = up_.fuse(b).cut(so)
    add('T0_fin_lower', largest_solid(lo_.clean()), 'tail', up=(0, 0, 1),
        note='root-down; hinge wall leans 52 deg (0.26 mm/layer shift at 0.2 mm layers < 0.5 line); glued into the H5 deck socket on its tongue; rudder servo pocket',
        walls=dict(skin=SKIN, ribs=RIB, hinge_wall=T2, root=T2, servo_pockets=T2, lugs=T2, bosses=1.2))
    add('T0_fin_upper', largest_solid(up_.clean()), 'tail', up=(0, 0, 1),
        note='stands on its closed 2-line bulkhead (wire hole); glued to the lower fin on 2 keyed pins; elevator servo pocket',
        walls=dict(skin=SKIN, ribs=RIB, hinge_wall=T2, bulkhead=T2, servo_pockets=T2, lugs=T2, bosses=1.2))
    # ---- rudder
    ro = fin_loft(z0 + 0.6, Z_FIN_SPLIT - 0.6, 'aft'); ri = fin_loft(z0 + 0.6 + T2, Z_FIN_SPLIT - 0.6 - T2, 'aft', SKIN)
    R = ro.cut(ri) if ri is not None else ro
    R = R.fuse(cyl(hz(z0 + 0.6), hz(Z_FIN_SPLIT - 0.6), RUD_ROD['bore'] / 2 + T2 + 0.2))
    R = R.cut(cyl(hz(z0 - 2), hz(Z_FIN_SPLIT + 2), RUD_ROD['bore'] / 2))
    for zl in (z0 + 14, Z_FM + 16, Z_FIN_SPLIT - 8):
        p = hz(zl); R = R.cut(bx(p[0] - 12, p[0] + 3.6, -6, 6, zl - 14.0, zl + 3.4))
    # horn (2-line tab) near the root
    p = hz(z0 + 20); R = R.fuse(bx(p[0] + 6, p[0] + 9, -1.0, 16.0, z0 + 16, z0 + 26)).cut(cyl((p[0] + 4, 12, z0 + 21), (p[0] + 11, 12, z0 + 21), 0.9))
    add('CR_rudder', largest_solid(R.clean()), 'tail', up=(0, 0, 1), note='single wall, 2-line LE boss on a 3 mm carbon hinge rod; printed horn', walls=dict(skin=SKIN, le_boss=T2, horn=1.5))
    # ---- stub + pylon (one print; tree support under the stub only)
    xl, c = fin_x(Z_FIN_SPLIT)
    stub = tloft(-TAIL_STUB_Y, TAIL_STUB_Y, 'main')
    stub_i = tloft(-TAIL_STUB_Y + T2, TAIL_STUB_Y - T2, 'main', SKIN)
    fintop = fin_loft(Z_FIN_SPLIT, Fn['z_top'], 'main'); fintop_i = fin_loft(Z_FIN_SPLIT, Fn['z_top'] + 1, 'main', SKIN)
    Pp = G.PYLON; N = G.NAC; za = N['axis_z']
    from build_helpers import naca_pts
    pyl = loft([wire3([(Pp['le0'] + x, y, Pp['z0'] - 2) for x, y in naca_pts(Pp['c0'], Pp['t'])]),
                wire3([(Pp['le1'] + x, y, za - N['r'] + 3.0) for x, y in naca_pts(Pp['c1'], Pp['t'])])], True)
    pyl_i = loft([wire3([(Pp['le0'] + 6 + x, y, Pp['z0'] - 1) for x, y in naca_pts(Pp['c0'] - 14, Pp['t'] * 0.8)]),
                  wire3([(Pp['le1'] + 6 + x, y, za - N['r'] + 1.0) for x, y in naca_pts(Pp['c1'] - 14, Pp['t'] * 0.8)])], True)
    zpad = za - N['r'] + 3.0
    o = stub.fuse(fintop).fuse(pyl)
    o = o.cut(bx(-1e4, 1e4, -1e3, 1e3, -1e3, Z_FIN_SPLIT))
    sp = o.cut(stub_i.fuse(fintop_i).fuse(pyl_i).cut(bx(-1e4, 1e4, -1e3, 1e3, -1e3, Z_FIN_SPLIT + T2)))
    # closed 2-line bottom (bed) + pin sockets matching the fin top
    for xc_, kind in ((0.22, 'P4'), (0.55, 'P3')):
        fp = (xl + xc_ * c, 0.0, Z_FIN_SPLIT)
        b, so = boss_socket(fp, (0, 0, 1), sockd(kind), PINS[kind]['L'] / 2 + 0.5, o, into=1)
        sp = sp.fuse(b).cut(so)
    # angled tail-spar sockets (one per side, along the 30 % chord line) + root-face pins (P3 at 70 % front of hinge)
    for s in (1, -1):
        q0 = np.array(tail_local_pt(0.30, 0.0)); q1 = np.array(tail_local_pt(0.30, s * TS_Y1)); d = (q1 - q0) / np.linalg.norm(q1 - q0)
        qa = q0 + d * (2.0 / abs(d[1]))
        qb = q0 + d * (TAIL_STUB_Y / abs(d[1]))
        sp = sp.fuse(cyl(qa, qb, TSPAR['bore'] / 2 + T2 + 0.2).intersect(o)).cut(cyl(qa, qb + d * 2, TSPAR['bore'] / 2))
        fp = tail_local_pt(0.62, s * TAIL_STUB_Y)
        b, so = boss_socket(fp, (0, s, 0), sockd('P3'), PINS['P3']['L'] / 2 + 0.5, stub, into=-1, gus=(0, 0, 1))
        sp = sp.fuse(b).cut(so)
    # nacelle pad + pins
    xpad0, xpad1 = Pp['le1'] + 6, Pp['le1'] + Pp['c1'] - 6
    for xx, kind in ((xpad0 + 10, 'P4'), (xpad1 - 10, 'P3')):
        b, so = boss_socket((xx, 0, zpad), (0, 0, -1), sockd(kind), PINS[kind]['L'] / 2 + 0.5, pyl, into=1, web=(0, 1, 0))
        sp = sp.fuse(b).cut(so)
    sp = sp.cut(cyl((xpad0 + 30, 0, zpad + 2), (xl + 0.4 * c, 0, Z_FIN_SPLIT - 2), 3.5))   # wire channel (motor leads)
    add('T0b_stub_pylon', largest_solid(sp.clean()), 'tail', up=(0, 0, 1),
        note='prints on the fin-top face; ONLY part needing support (tree support under the stub wings, ~%d mm tall)' % int(TAIL_STUB_Y),
        walls=dict(skin=SKIN, bottom=T2, sockets=T2, bosses=1.2))
    # ---- nacelle (stands on its rear face): 2-line skin, firewall with 4 x M2.5 on 16 mm (contra pattern UNVERIFIED)
    nac_o = cyl((N['x0'], 0, za), (N['x1'], 0, za), N['r']).fuse(cq.Solid.makeCone(N['r'], 3.0, N['cone'] * 1.2, V(N['x1'], 0, za), V(1, 0, 0)))
    nac_o = nac_o.fuse(bx(xpad0, xpad1, -N['r'] * 0.6, N['r'] * 0.6, zpad, za))
    nac_o = nac_o.cut(bx(-1e4, 1e4, -1e3, 1e3, -1e3, zpad))
    nac_i = cyl((N['x0'] + 3.0, 0, za), (N['x1'] + 1, 0, za), N['r'] - T2).fuse(cq.Solid.makeCone(N['r'] - T2, 2.0, N['cone'] * 1.2 - 2, V(N['x1'] + 1, 0, za), V(1, 0, 0)))
    nac_i = nac_i.cut(bx(-1e4, 1e4, -1e3, 1e3, -1e3, zpad + T2))
    NC = nac_o.cut(nac_i)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        NC = NC.cut(cyl((N['x0'] - 1, 8 * math.cos(a), za + 8 * math.sin(a)), (N['x0'] + 5, 8 * math.cos(a), za + 8 * math.sin(a)), 1.35))
    NC = NC.cut(cyl((N['x0'] - 1, 0, za), (N['x0'] + 5, 0, za), 4.0))
    for xx, kind in ((xpad0 + 10, 'P4'), (xpad1 - 10, 'P3')):
        b, so = boss_socket((xx, 0, zpad), (0, 0, 1), sockd(kind), PINS[kind]['L'] / 2 + 0.5, nac_o, into=1, gus=(1, 0, 0))
        NC = NC.fuse(b).cut(so)
    NC = NC.cut(cyl((xpad0 + 30, 0, zpad - 2), (xpad0 + 30, 0, za), 3.5))
    add('T0c_nacelle', largest_solid(NC.clean()), 'tail', up=(1, 0, 0), note='Himax CR2805 contra on the firewall (bolt pattern unverified: drill to suit); 2-line skin; cooling notches optional',
        walls=dict(skin=T2, firewall=3.0, bosses=1.2))
    # ---- tailplane: 2 (scale) or 3 (semi-scale) fixed segments per side + 2 elevator segments per side
    edges = [TAIL_STUB_Y + 0.3] + T_JOINTS + [Tl['b'] / 2]
    segs = [(f'T{j + 1}', edges[j], edges[j + 1]) for j in range(len(edges) - 1)]
    rod_end = Tl['b'] / 2 - 8.0            # 2 mm carbon elevator spine runs (almost) to the tip
    ax = lambda y: tail_xform(Tl['x_hinge'] * tail_c(y) + 3.8, 0.0, y)
    segname = {1: 'inboard', 2: 'outboard' if len(segs) == 2 else 'middle', 3: 'outboard'}
    for s, side in ((1, 'L'), (-1, 'R')):
        all_lugs = []
        for j, (seg, ya, yb) in enumerate(segs):
            last = j == len(segs) - 1
            Ya, Yb = s * ya, s * yb
            o = tloft(Ya, Yb, 'main')
            i = tloft(s * (ya + T2), s * (yb + 2), 'main', SKIN)
            P = o.cut(i) if i is not None else o
            if i is not None:
                xr0 = tail_xl(ya); xr1 = tail_xl(yb) + tail_c(yb)
                P = P.fuse(geodetic(i, xr0, xr1, Ya, Yb, Tl['z'] - 20, Tl['z'] + 20, 55.0 * F / 1.5))
            q0 = np.array(tail_local_pt(0.30, 0.0)); q1 = np.array(tail_local_pt(0.30, s * TS_Y1)); d = (q1 - q0) / np.linalg.norm(q1 - q0)
            if ya < TS_Y1:
                qa = q0 + d * (ya / abs(d[1])); qb = q0 + d * (min(yb, TS_Y1) / abs(d[1]))
                P = P.fuse(cyl(qa, qb, TSPAR['bore'] / 2 + T2 + 0.2).intersect(o)).cut(cyl(qa - d * 2, qb + d * (2 if yb <= TS_Y1 else -T2), TSPAR['bore'] / 2))
            # hinge axis lugs (elevator rod 2 mm) along the 70 % line
            lugs = [ya + 3.5, (yb - 3.0) if not last else (rod_end - 3.0)]
            all_lugs += lugs
            for yl in lugs:
                ap = np.array(ax(s * yl))
                lug = lug_xy(ap[0] - 11, ap[0] + 2.6, yl - 2.5, yl + 2.5, s, ap[2] - 4, ap[2] + 4)
                lug = lug.intersect(tloft(Ya, Yb, 'main').fuse(tloft(Ya, Yb, 'aft')).fuse(bx(ap[0] - 1, ap[0] + 5, -1e3, 1e3, ap[2] - 3.0, ap[2] + 3.0)))
                P = P.fuse(lug)
            P = P.cut(cyl(np.array(ax(s * (ya - 1))), np.array(ax(s * min(yb + 1, rod_end))), ELEV_ROD['bore'] / 2))
            # joint pins (P3 at 15 %, P4 at 45 %) at each segment joint; root pin (P3 at 62 %) to the stub
            for yj, into in ((ya, 1), (yb, -1)):
                if yj in (edges[0], edges[-1]): continue
                for xc_, kind in ((0.15, 'P3'), (0.45, 'P4')):
                    fp = tail_local_pt(xc_, s * yj)
                    b, so = boss_socket(fp, (0, s, 0), sockd(kind), PINS[kind]['L'] / 2 + 0.5, o, into=into, web=((0, 0, 1) if into < 0 else None))
                    P = P.fuse(b).cut(so)
            if j == 0:
                fp = tail_local_pt(0.62, s * (TAIL_STUB_Y + 0.3))
                b, so = boss_socket(fp, (0, s, 0), sockd('P3'), PINS['P3']['L'] / 2 + 0.5, o, into=1)
                P = P.fuse(b).cut(so)
            add(f'{seg}{side}_tailplane_{segname[j + 1]}', largest_solid(P.clean()), 'tail', up=(0, s, 0),
                note='single wall + geodetic ribs; root-face down; LE leans 45 deg (sweep) = printable limit',
                walls=dict(skin=SKIN, ribs=RIB, rear_wall=T2, sleeve=T2, lugs=T2, bosses=1.2))
        # elevators: inboard (stub -> T_JOINT) + outboard (T_JOINT -> tip), glued on the one 2 mm carbon spine
        for en, (ya, yb) in (('E1', (edges[0], T_JOINT)), ('E2', (T_JOINT, edges[-1]))):
            ey0, ey1 = ya + 0.4, yb - 0.4
            eo = tloft(s * ey0, s * ey1, 'aft')
            ei = tloft(s * (ey0 + T2), s * (ey1 - T2), 'aft', SKIN)
            E = eo.cut(ei) if ei is not None else eo
            ye_end = min(ey1, rod_end)
            E = E.fuse(cyl(ax(s * ey0), ax(s * ye_end), ELEV_ROD['bore'] / 2 + T2 + 0.2).intersect(tloft(s * ey0, s * ey1, 'aft').fuse(cyl(ax(s * ey0), ax(s * ye_end), 2.2))))
            E = E.cut(cyl(ax(s * (ey0 - 2)), ax(s * (ye_end + (2 if en == 'E1' else -1))), ELEV_ROD['bore'] / 2))
            for yl in all_lugs:
                if ey0 - 3 < yl < ey1 + 3:
                    ap = ax(s * yl); E = E.cut(bx(ap[0] - 12, ap[0] + 3.2, *sorted((s * (yl - 11.0), s * (yl + 2.9))), ap[2] - 6, ap[2] + 6))
            if en == 'E1':   # horn at the elevator root (pushrod from the fin servo)
                ap = ax(s * (ey0 + 8)); E = E.fuse(bx(ap[0] + 4, ap[0] + 7, *sorted((s * (ey0 + 6), s * (ey0 + 9))), ap[2] - 16, ap[2])).cut(cyl((ap[0] + 5.5, s * (ey0 + 4), ap[2] - 12), (ap[0] + 5.5, s * (ey0 + 11), ap[2] - 12), 0.9))
            add(f'{en}{side}_elevator_{"inboard" if en == "E1" else "outboard"}', largest_solid(E.clean()), 'tail', up=(0, s, 0),
                note='single wall; both segments glued on one 2 mm carbon rod (hinge pin + spine)', walls=dict(skin=SKIN, le_boss=T2))

# ------------------------------------------------------------------ internal PETG parts + pins
def internals():
    log('internals')
    k = F / 1.5
    # battery cradle + avionics deck (one PETG part, glued to the H3 floor lands): keyed shoe guide, XT90 socket cage
    x0, x1 = HATCH_B['x'][0] + 4, HATCH_B['x'][1] - 4
    zf = 22.0 * k
    tray = bx(x0, x1, -27, 27, zf, zf + 2.0)
    for s in (1, -1):
        tray = tray.fuse(bx(x0 + 60, x1, s * 21 - 1.2, s * 21 + 1.2, zf, zf + 18))   # shoe guides (pack 3S1300 ~ 72 x 35 x 26 + shoe)
    tray = tray.fuse(bx(x0 + 45, x0 + 60, -14, 14, zf, zf + 20)).cut(bx(x0 + 47, x0 + 58, -11, 11, zf + 2, zf + 30))   # XT90 socket cage (floating)
    tray = tray.cut(bx(x0 + 66, x1 - 6, -6, 6, zf - 1, zf + 3))                     # drain notch
    for xx in np.arange(x0 + 6, x0 + 42, 9):
        tray = tray.cut(cyl((xx, -18, zf - 1), (xx, -18, zf + 3), 1.4)).cut(cyl((xx, 18, zf - 1), (xx, 18, zf + 3), 1.4))   # zip-tie holes for FC/ESCs
    add('PETG_battery_cradle_avionics_deck', tray.clean(), 'internal', material='PETG', up=(0, 0, 1),
        note='glued (CA) onto the H2 floor; front 40 mm = avionics deck (zip ties), aft = keyed shoe guides + XT90 cage', walls=dict(min=1.2))
    shoe = bx(0, 86, -19.6, 19.6, 0, 1.6)
    for s in (1, -1): shoe = shoe.fuse(bx(0, 86, s * 19.6 - (1.6 if s > 0 else 0), s * 19.6 + (0 if s > 0 else 1.6), 0, 14))
    shoe = shoe.fuse(bx(-10, 2, -11, 11, 0, 14)).cut(bx(-8.5, 0.5, -10.6, 10.6, -1, 15))     # XT90 plug holder
    shoe = shoe.fuse(bx(40, 44, -19.6, 19.6, 30, 33)).fuse(bx(40, 44, 17.6, 19.6, 0, 33)).fuse(bx(40, 44, -19.6, -17.6, 0, 33)).fuse(bx(41, 43, -8, 8, 33, 43))  # bail + pull tab
    shoe = shoe.fuse(bx(80, 86, 15, 19.6, 0, 14))      # key (asymmetric corner): only goes in one way
    shoe = shoe.translate(V(x0 + 60 - 0.5, 0, zf + 2.0))
    add('PETG_battery_shoe', shoe.clean(), 'internal', material='PETG', up=(0, 0, 1), note='drop-in pack carrier: XT90 blind mate, keyed corner, pull tab', walls=dict(min=1.6))
    # cams (bar + knob, 2 sets) and wing keys
    cams = [(HATCH_B, HATCH_B['x'][0] + 0.18 * (HATCH_B['x'][1] - HATCH_B['x'][0])), (HATCH_B, HATCH_B['x'][0] + 0.82 * (HATCH_B['x'][1] - HATCH_B['x'][0])),
            (HATCH_S, HATCH_S['x'][0] + 12)]
    for i, (H, xc) in enumerate(cams):
        zc = min(G.deck_z(H['x'][0]), G.deck_z(H['x'][1])) - 4.0
        bar = bx(xc - 3.5, xc + 3.5, -H['hw'] - 1.5, H['hw'] + 1.5, zc - 5.0, zc - 2.4).cut(cyl((xc, 0, zc - 6), (xc, 0, zc), 2.0))
        knob = cyl((xc, 0, zc - 2.4), (xc, 0, zc + 9), 2.45).fuse(bx(xc - 9, xc + 9, -2.5, 2.5, zc + 9, zc + 15))
        add(f'PETG_cam_bar_{i + 1}', bar.clean(), 'internal', material='PETG', up=(0, 0, 1), note='quarter-turn cam bar (locks under the coaming)', walls=dict(min=2.6))
        add(f'PETG_cam_knob_{i + 1}', knob.clean(), 'internal', material='PETG', up=(1, 0, 0), note='knob + shaft, print on its side; press/CA into the bar', walls=dict(min=2.4))
    for s, side in ((1, 'L'), (-1, 'R')):
        c = G.chord_at(Y_ROOT); xk = G.xle_at(Y_ROOT) + 0.62 * c; lo, hi = af_thick_at(c, 0.62); zk = 0.5 * (lo + hi)
        key = bx(xk - 8.0, xk + 8.0, *sorted((s * (Y_ROOT - 20.5), s * (Y_ROOT + 21.5))), zk - 3.5, zk + 3.5)
        key = key.cut(cyl((xk, s * (Y_ROOT + 11), zk - 4), (xk, s * (Y_ROOT + 11), zk + 4), 2.0))        # M3 heat-set insert (4.0 hole)
        key = key.cut(bx(xk - 8.5, xk - 5.0, *sorted((s * (Y_ROOT + 15), s * (Y_ROOT + 22))), zk - 4, zk + 4))  # asymmetric notch = keyed
        add(f'PETG_wing_key_{side}', key.clean(), 'internal', material='PETG', up=(0, 0, 1),
            note='glued into the hull stub pocket; wing slides over it; 1 x M3 nylon screw from below into its insert', walls=dict(min=3.5))
    # torque horns (inside the hull stub, under the servo hatch): arm points aft, vertical pushrod hole at its end.
    #   flap horn: round bore on the brass sleeve, clamped by 1 x M3 grub screw from the top (hex key through the servo hatch)
    #   aileron horn: D socket on the filed D-flat of the 2 mm steel rod (plugs in as the wing slides on, no tool)
    for s, side in ((1, 'L'), (-1, 'R')):
        a0 = axis_pt(s * Y_ROOT)
        for nm, yl, hole in (('flap', Y_ROOT - 22, 'grub'), ('aileron', Y_ROOT - 36, 'D')):
            y0_, y1_ = sorted((s * (yl - 6.5), s * (yl - 0.5)))
            rh = 4.6 if hole == 'D' else FLAP_BRASS['bore'] / 2 - 0.2 + 2.2
            hb = cyl((a0[0], y0_, a0[2]), (a0[0], y1_, a0[2]), rh).fuse(bx(a0[0], a0[0] + 16, y0_, y1_, a0[2] - 2.5, a0[2] + 2.5))
            hb = hb.cut(cyl((a0[0] + 13, 0.5 * (y0_ + y1_), a0[2] - 4), (a0[0] + 13, 0.5 * (y0_ + y1_), a0[2] + 4), 0.9))       # pushrod Z-bend hole
            if hole == 'grub':
                hb = hb.cut(cyl((a0[0], y0_ - 1, a0[2]), (a0[0], y1_ + 1, a0[2]), FLAP_BRASS['od'] / 2 + 0.08))
                hb = hb.cut(cyl((a0[0], 0.5 * (y0_ + y1_), a0[2]), (a0[0], 0.5 * (y0_ + y1_), a0[2] + rh + 1), 1.25))          # M3 grub: tap 2.5 hole
            else:
                hb = hb.cut(cyl((a0[0], y0_ - 1, a0[2]), (a0[0], y1_ + 1, a0[2]), 1.1).cut(bx(a0[0] - 2, a0[0] + 2, y0_ - 2, y1_ + 2, a0[2] + 0.7, a0[2] + 2)))
            add(f'PETG_horn_{nm}_{side}', largest_solid(hb.clean()), 'internal', material='PETG', up=(0, 1, 0),
                note=(f'flap horn on the brass sleeve, 1 x M3 grub screw (tighten through the servo hatch)' if hole == 'grub'
                      else 'aileron horn: D socket, the rod (filed D-flat) plugs in as the wing slides on'), walls=dict(min=2.0))

    # pins (one STL per type; quantities in the BOM)
    for kind, pp in PINS.items():
        d, L = pp['d'], pp['L']
        pin = cyl((0, 0, 0), (L, 0, 0), d / 2).cut(bx(-1, L + 1, -d, d, -d / 2 - 1, -d / 2 + 0.5))
        add(f'PIN_{kind}_D{d:.0f}x{L:.0f}', pin.clean(), 'pins', material='PETG', up=(0, 0, 1), qty=0,
            note=f'keyed D-pin, print flat on the flat face (layers along the pin = strong), 100 % infill; socket {d + CLR_PIN:.1f} mm', walls=dict(min=d / 2))

def count_pins():
    n = dict(P4=0, P3=0)
    for i in range(4):
        for _, kind in hull_pin_pts(HULL_CUTS[i + 1]): n[kind] += 1
    n['P3'] += 2; n['P4'] += 2          # W1/W2 joints
    n['P3'] += 2; n['P4'] += 2          # floats
    n['P4'] += 1; n['P3'] += 1          # fin top -> stub
    n['P3'] += 2                        # stub -> tailplane roots
    n['P3'] += 2 * len(T_JOINTS); n['P4'] += 2 * len(T_JOINTS)   # tailplane segment joints
    n['P4'] += 1; n['P3'] += 1          # pylon -> nacelle
    n['P4'] += 1; n['P3'] += 1          # lower fin -> upper fin (bed-fit split)
    n['P4'] += 2; n['P3'] += 2          # float nose -> float tail (bed-fit split)
    return n

def export(merge=True):
    mp = os.path.join(OUT, 'manifest.json')
    man = json.load(open(mp)) if (merge and os.path.exists(mp)) else {}
    pins = count_pins()
    for nm, d in PARTS.items():
        if nm.startswith('_'): continue
        sh = d['shape']; fn = f'{G.TAG}_{nm}'
        if nm.startswith('PIN_'): d['qty'] = pins[nm.split('_')[1]]
        cq.exporters.export(cq.Workplane().add(sh), os.path.join(OSTEP, fn + '.step'))
        cq.exporters.export(cq.Workplane().add(sh), os.path.join(OSTL, fn + '.stl'), tolerance=0.05, angularTolerance=0.2)
        bb = sh.BoundingBox(); c = sh.Center()
        man[nm] = dict(file=fn, group=d['group'], material=d['material'], kind=d['kind'], up=d['up'], qty=d['qty'], note=d['note'], walls=d['walls'],
                       valid=sh.isValid(), n_solids=len(sh.Solids()), volume_mm3=sh.Volume(), area_mm2=sh.Area(),
                       centroid=[c.x, c.y, c.z], bbox=[bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax])
    params = dict(scale=S, K=G.K, span=G.SPAN, semi=G.SEMI, cr=G.CR, ct=G.CT, S_dm2=None, mac=G.MAC, x_mac_le=G.X_MAC_LE, x_wle=G.X_WLE,
                  hull_len=G.HULL_LEN, hull_cuts=HULL_CUTS, y_root=Y_ROOT, y_joint=Y_JOINT, hatch_b=HATCH_B, hatch_s=HATCH_S, shelf_z=SHELF_Z,
                  spar=SPAR, tspar=TSPAR, flap_tube=FLAP_TUBE, ail_rod=AIL_ROD, pins=PINS, pin_counts=pins, skin=SKIN, t2=T2, t_hull_top=T_HULL_TOP,
                  z_thin=Z_THIN, axis_z=[HZ0, HZ1], spar_root=spar_pt(Y_ROOT), fin=G.FIN, tail=G.TAIL, nac=G.NAC, flt=G.FLT,
                  tail_stub_y=TAIL_STUB_Y, z_fin_split=Z_FIN_SPLIT, ts_y1=TS_Y1, t_joint=T_JOINT, t_joints=T_JOINTS, wing=G.WING, wing_scale=G.WING_SCALE, s_ref=G.S_REF, flap_y=G.FLAP_Y, ail_y=G.AIL_Y, te_chord=G.TE_CHORD)
    json.dump(man, open(os.path.join(OUT, 'manifest.json'), 'w'), indent=1, default=float)
    json.dump(params, open(os.path.join(OUT, 'params.json'), 'w'), indent=1, default=float)
    log('exported', len(man), 'parts')

def main():
    only = sys.argv[1:]
    if not only or 'hull' in only: hull_segments()
    if not only or 'wing' in only: wing_panels()
    if not only or 'float' in only: floats()
    if not only or 'tail' in only: tail()
    if not only or 'int' in only: internals()
    export(merge=bool(only))

if __name__ == '__main__':
    main()
