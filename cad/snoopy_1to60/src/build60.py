"""Project Snoopy Rev A (1:60) - parametric airframe build (CadQuery).
Run:  ../../venv/bin/python src/build60.py   (from cad/snoopy_1to60)
Writes out/step/<TAG>_<part>.step, out/stl/<TAG>_<part>.stl, out/manifest.json, assembly STEPs."""
import os, sys, json, math, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import cadquery as cq
from cadquery import Vector as V
from shapely.geometry import Polygon, box as sbox, Point
import geom60 as G
from cadlib import *

ROOT = os.path.join(HERE, '..'); OUT = os.path.join(ROOT, 'out')
OSTEP, OSTL = os.path.join(OUT, 'step'), os.path.join(OUT, 'stl')
os.makedirs(OSTEP, exist_ok=True); os.makedirs(OSTL, exist_ok=True)
T0 = time.time()
def log(*a): print(f'[{time.time() - T0:6.1f}s]', *a, flush=True)
PARTS = {}      # name -> dict(shape, module, material, kind, features(list of solids charged at PLA))
def add(name, shape, module, material='LW-PLA', kind='printed', feats=None, note=''):
    PARTS[name] = dict(shape=shape, module=module, material=material, kind=kind, feats=feats or [], note=note)
    log(f'{name:28s} valid={shape.isValid()} solids={len(shape.Solids())} V={shape.Volume() / 1000:.1f} cm3')

# =================================================================== hull
def hull_wire(x, inset, aft):
    return wire3([(x, y, z) for (y, z) in G.sec_yz(x, inset, aft)])
def hloft(x0, x1, inset=0.0, aft=None):
    aft = (x0 >= G.X_STEP - 1e-6) if aft is None else aft
    return loft([hull_wire(x, inset, aft) for x in G.stations(x0, x1, aft)])
def hloft_any(x0, x1, inset=0.0):
    """loft across the planing step if needed (union of the pre- and post-step lofts)."""
    if x0 < G.X_STEP < x1:
        return hloft(x0, G.X_STEP, inset, False).fuse(hloft(G.X_STEP, x1, inset, True))
    return hloft(x0, x1, inset)

def hull_outer_all():
    return hloft_any(0.0, G.HULL_LEN, 0.0)

def wall_y(x, aft=None):
    b, zk, zd, hc, r = G.hull_params(x, aft)
    return b - G.T

def rail_solid(x0, x1, z, side):
    """dovetail rail on the inner side wall (narrow at the wall, wide at the tip)."""
    yw = wall_y(0.5 * (x0 + x1)); s = side
    h, wr, wt = G.RAIL['h'], G.RAIL['w_root'], G.RAIL['w_tip']
    pts = [(s * (yw + 0.6), z - wr / 2), (s * (yw - h), z - wt / 2), (s * (yw - h), z + wt / 2), (s * (yw + 0.6), z + wr / 2)]
    w = wire3([(x0, y, zz) for (y, zz) in pts])
    sol = cq.Solid.extrudeLinear(cq.Face.makeFromWires(w), V(x1 - x0, 0, 0))
    # detent bumps every 5 mm on the rail top face (snap-latch detents for CG trim)
    bumps = [sphere((xx, s * (yw - h / 2), z + wt / 2 - 0.1), 0.5) for xx in np.arange(x0 + 5, x1 - 4, 5.0)]
    return sol, bumps

def w0_envelope():
    """saddle cut: wing centre section + belly (everything W0 owns inside the hull footprint)."""
    return PARTS['_W0_outer']['shape']

def hull_module(name, x0, x1):
    front = name != 'M1'; aft_collar = name != 'M5'
    feats = []
    outer = hloft_any(x0, x1, 0.0)
    xa = x0 + (2.0 if name == 'M1' else G.T)
    xb = x1 - (G.L_SP if aft_collar else 2.0)
    void = hloft_any(xa, xb, G.T)
    if aft_collar:
        coll = hloft_any(xb - 0.01, x1 + 0.6, G.T_C)
        void = void.fuse(coll)
        feats.append(outer.intersect(hloft_any(xb, x1, 0.0)).cut(coll))
    sh = outer.cut(void)
    if front:      # spigot ring into the forward module's collar (uses the forward module's sections)
        so = hloft_any(x0 - G.L_SP, x0 + 0.5, G.T_C + G.CLR)
        si = hloft_any(x0 - G.L_SP - 0.5, x0, G.T_C + G.CLR + G.T_SP)
        spig = so.cut(si)
        # key ridge on the top centreline (clocks the joint; mates the groove in the forward collar)
        zt = G.deck_z(x0) - G.T_C - G.CLR
        key = bx(x0 - G.L_SP + 1.0, x0, -1.5, 1.5, zt - 1.0, zt + 1.0).cut(si)
        spig = spig.fuse(key)
        # 2 x M2 insert bosses (radial, side walls at Z_JSCREW) + 2 alignment pegs (fwd, z 45)
        for s in (1, -1):
            yw = G.hull_params(x0 - 4)[0] - G.T_C - G.CLR - G.T_SP
            boss = cyl((x0 - 4, s * (yw + 0.5), G.Z_JSCREW), (x0 - 4, s * (yw - 3.5), G.Z_JSCREW), G.M2_INS['boss_r']).intersect(so)
            spig = spig.fuse(boss)
            spig = spig.cut(cyl((x0 - 4, s * (yw + 2.5), G.Z_JSCREW), (x0 - 4, s * (yw - G.M2_INS['depth'] + 0.5), G.Z_JSCREW), G.M2_INS['hole'] / 2))
            ypeg = G.hull_params(x0 - G.L_SP)[0] - G.T_C - G.CLR - G.T_SP / 2
            spig = spig.fuse(cyl((x0 - G.L_SP + 0.2, s * ypeg, 45.0), (x0 - G.L_SP - 3.0, s * ypeg, 45.0), 0.75))
        feats.append(spig)
        sh = sh.fuse(spig)
    if aft_collar:  # matching groove, countersunk clearance holes, peg lugs
        zt = G.deck_z(x1) - G.T_C
        sh = sh.cut(bx(x1 - G.L_SP, x1 + 1, -1.7, 1.7, zt - 1.2, zt + 0.1))
        for s in (1, -1):
            b = G.hull_params(x1 - 4)[0]
            sh = sh.cut(cyl((x1 - 4, s * (b + 1), G.Z_JSCREW), (x1 - 4, s * (b - G.T_C - 0.5), G.Z_JSCREW), G.M2_CLR / 2))
            sh = sh.cut(cq.Solid.makeCone(G.M2_CSK / 2, 0.0, G.M2_CSK / 2, V(x1 - 4, s * (b + 0.01), G.Z_JSCREW), V(0, -s, 0)))
            ypeg = G.hull_params(x1 - G.L_SP)[0] - G.T_C - G.CLR - G.T_SP / 2
            lug = bx(x1 - G.L_SP - 4.0, x1 - G.L_SP, s * ypeg - 2.2 if s > 0 else s * ypeg - 2.2,
                     s * ypeg + 2.2, 42.0, 48.0)
            lug = lug.fuse(bx(x1 - G.L_SP - 4.0, x1 - G.L_SP, min(s * ypeg, s * (b - 0.5)), max(s * ypeg, s * (b - 0.5)), 43.0, 47.0)).intersect(outer)
            lug = lug.cut(cyl((x1 - G.L_SP + 0.1, s * ypeg, 45.0), (x1 - G.L_SP - 3.6, s * ypeg, 45.0), 0.9))
            feats.append(lug); sh = sh.fuse(lug)
    return sh, outer, feats

def add_rails(sh, outer, x0, x1, feats):
    for z in G.Z_RAIL:
        for s in (1, -1):
            r, bumps = rail_solid(x0, x1, z, s)
            r = r.intersect(outer)
            for bmp in bumps:
                r = r.fuse(bmp)
            feats.append(r); sh = sh.fuse(r)
    return sh

def hatch(sh, outer, hx, name, feats):
    x0, x1 = hx; hw = G.HATCH_HALF_W; zc = G.HATCH_Z
    cutbox = bx(x0, x1, -hw, hw, zc, 200)
    lid_raw = sh.intersect(cutbox)
    sh = sh.cut(cutbox)
    # internal ledge frame under the lid edge (clear opening = 2*(hw-LEDGE_W))
    inner = hloft_any(x0 - 4, x1 + 4, G.T)
    frame = bx(x0 - 3, x1 + 3, -hw - 3, hw + 3, zc - 2.0, zc).cut(bx(x0 + G.LEDGE_W, x1 - G.LEDGE_W, -hw + G.LEDGE_W, hw - G.LEDGE_W, zc - 3, zc + 1))
    frame = frame.intersect(inner)
    pads = []
    for xx in (x0 + 0.5, x1 - 0.5):          # insert pads for 2 x M2 lid screws
        p = bx(xx - 3.5, xx + 3.5, -3.5, 3.5, zc - 4.5, zc).intersect(inner)
        p = p.cut(cyl((xx, 0, zc + 0.5), (xx, 0, zc - G.M2_INS['depth']), G.M2_INS['hole'] / 2))
        pads.append(p)
    frame = fuse_all([frame] + pads)
    feats.append(frame); sh = sh.fuse(frame)
    lid = lid_raw.cut(bx(x0 - 1, x1 + 1, -hw - 1, hw + 1, -50, zc + 0.01))
    lid = lid.intersect(bx(x0 + 0.25, x1 - 0.25, -hw + 0.25, hw - 0.25, zc, 200))
    for xx in (x0 + 0.5, x1 - 0.5):
        pass
    for xx in (x0 + 2.0, x1 - 2.0):
        lid = lid.cut(cyl((xx, 0, zc - 1), (xx, 0, 200), G.M2_CLR / 2))
    add(f'{name}_hatch_lid', largest_solid(lid), 'hatch')
    return sh

def bulkhead_windows(sh, x0, name):
    """connector windows through the module's front bulkhead (blind-mate MR30/XT60 + JST-GH holders)."""
    wins = {'M2': [(-9, 64, 17, 9)], 'M3': [(-12, 64, 17, 9), (8, 64, 17, 9)],
            'M4': [(-12, 64, 17, 9), (8, 64, 17, 9)], 'M5': [(-12, 64, 17, 9), (8, 64, 17, 9)]}.get(name, [])
    for (yc, zc, w, h) in wins:
        sh = sh.cut(bx(x0 - 0.5, x0 + G.T + 0.5, yc - w / 2, yc + w / 2, zc - h / 2, zc + h / 2))
    return sh

# =================================================================== wing
NW = 72
def wing_sec(c, part='main', inset=0.0):
    p = G.af_poly(c)
    xh = c - G.TE_CHORD
    if part == 'main':
        p = p.intersection(sbox(-1, -50, xh - 0.4, 50))
    elif part == 'aft':
        p = p.intersection(sbox(xh + 0.4, -50, c + 1, 50))
    if inset:
        p = p.buffer(-inset, join_style=2)
        if part == 'main':
            p = p.intersection(sbox(-1, -50, xh - 0.4 - inset, 50))
    if p.is_empty or p.area < 2.0:
        return None
    return resample(p, NW)

def wing_loft(ys, part='main', inset=0.0):
    ws = []
    for y in ys:
        pts = wing_sec(G.chord_at(y), part, inset)
        if pts is None:
            return None
        ws.append(section_wire_xz(pts, G.xle_at(y), y, 0.0))
    return loft(ws, ruled=True)

def spar_line(y):
    return G.xle_at(y) + G.X_SPAR * G.chord_at(y)

def spar_sleeve_web(y0, y1, outer):
    """Ø6 carbon joiner sleeve (8/6.2 mm) on the swept 28 % chord line + full-depth 1 mm shear web."""
    zc = lambda y: 0.5 * 0.12 * G.chord_at(y) + 0.5   # about mid-depth at 28 % (Clark Y 14 % flat bottom)
    p0, p1 = (spar_line(y0), y0, zc(y0)), (spar_line(y1), y1, zc(y1))
    d = np.array(p1) - np.array(p0); n = np.array([d[1], -d[0], 0.0]); n /= np.linalg.norm(n)
    a = np.array(p0) - 0.5 * n; b = np.array(p1) - 0.5 * n
    pts = [(a[0], a[1], -5), (b[0], b[1], -5), (b[0], b[1], 40), (a[0], a[1], 40)]
    web = cq.Solid.extrudeLinear(cq.Face.makeFromWires(wire3(pts)), V(*(n * 1.0))).intersect(outer)
    sl = tube(p0, p1, 4.0, 3.1)
    return web.fuse(cyl(p0, p1, 4.0).intersect(outer)).cut(cyl(np.array(p0) - d / np.linalg.norm(d) * 2, np.array(p1) + d / np.linalg.norm(d) * 2, 3.1)), sl

def servo_pocket(part, outer, xc, yc, feats):
    """ES9051 (19.7 x 8.3 x 23.2 mm) pocket open to the lower surface, closed walls (wing stays sealed)."""
    pk = bx(xc - 10.5, xc + 10.5, yc - 12.2, yc + 12.2, -1.0, 9.0)
    wall = bx(xc - 11.5, xc + 11.5, yc - 13.2, yc + 13.2, -0.5, 10.0).intersect(outer)
    feats.append(wall)
    return part.fuse(wall).cut(pk)

def build_wing():
    log('wing')
    # ---- W0 centre section + belly (one sealed hollow part) ----
    ysW0 = [-G.Y_W0, 0.0, G.Y_W0]
    w_out = wing_loft(ysW0, 'full')
    w_in = wing_loft([-G.Y_W0 + G.T, 0.0, G.Y_W0 - G.T], 'full', G.T)
    xa, xb = G.X_J['J2'], G.X_J['J3']
    belly_o = hloft_any(xa, xb, 0.0).intersect(bx(xa - 1, xb + 1, -40, 40, -40, 0.3))
    belly_i = hloft_any(xa + G.T, xb - G.T, G.T).intersect(bx(xa - 1, xb + 1, -40, 40, -40, 0.6))
    outer = w_out.fuse(belly_o).clean()
    PARTS['_W0_outer'] = dict(shape=outer)
    W0 = outer.cut(w_in.fuse(belly_i))
    feats = []
    for s in (1, -1):
        web, sl = spar_sleeve_web(s * 6.0, s * (G.Y_W0 - 0.5), outer); feats.append(web); W0 = W0.fuse(web)
    # 4 sealed through-tubes for the M2 x 30 bolts that hold M3 down on the wing (from below)
    for (x, y) in ((322.0, 21.0), (322.0, -21.0), (470.0, 21.0), (470.0, -21.0)):
        t = cyl((x, y, -30), (x, y, 60), 2.6).intersect(outer)
        feats.append(t); W0 = W0.fuse(t).cut(cyl((x, y, -30), (x, y, 60), G.M2_CLR / 2))
        W0 = W0.cut(cq.Solid.makeCone(2.4, 0, 2.4, V(x, y, G.hull_params(x)[1] - 0.01), V(0, 0, 1)))
    # outer-panel lap tabs (z 0..1.6 under the panel root, flush in the panel's bottom pocket)
    for s in (1, -1):
        yr = s * G.Y_W0; c = G.chord_at(G.Y_W0); xt = G.xle_at(G.Y_W0) + 0.60 * c
        tab = bx(xt - 6, xt + 6, min(yr - s * 3, yr + s * 10), max(yr - s * 3, yr + s * 10), 0.0, 1.6)
        tab = tab.cut(cyl((xt, yr + s * 5, -1), (xt, yr + s * 5, 3), G.M2_CLR / 2))
        feats.append(tab); W0 = W0.fuse(tab)
    add('W0_wing_centre_belly', W0.clean(), 'W0', feats=feats)
    # ---- W1 (port, +y) / W2 (stbd) outer panels + flap + aileron ----
    for s, nm in ((1, 'W1'), (-1, 'W2')):
        ya, yb = s * G.Y_W0, s * G.SEMI
        ys = [ya, yb]
        o = wing_loft(ys, 'main'); i = wing_loft([ya + s * G.T, yb - s * G.T], 'main', G.T)
        P = o.cut(i); feats = []
        web, sl = spar_sleeve_web(ya + s * 0.5, s * 150.0, o); feats.append(web); P = P.fuse(web)
        # root lap pocket + insert pad (sealed)
        c = G.chord_at(G.Y_W0); xt = G.xle_at(G.Y_W0) + 0.60 * c
        pad = bx(xt - 8, xt + 8, min(ya, ya + s * 13), max(ya, ya + s * 13), 0.0, 7.0).intersect(o)
        feats.append(pad); P = P.fuse(pad)
        P = P.cut(bx(xt - 6.3, xt + 6.3, min(ya - s * 1, ya + s * 10.3), max(ya - s * 1, ya + s * 10.3), -1, 1.8))
        P = P.cut(cyl((xt, ya + s * 5, 1.0), (xt, ya + s * 5, 1.8 + G.M2_INS['depth']), G.M2_INS['hole'] / 2))
        # tip insert pads for the float (2 x M2, horizontal)
        ct = G.CT
        for xc in (0.40, 0.58):
            xh = G.xle_at(G.SEMI) + xc * ct
            pd = bx(xh - 4.5, xh + 4.5, min(yb, yb - s * 9), max(yb, yb - s * 9), 0.5, 9.0).intersect(o)
            feats.append(pd); P = P.fuse(pd)
            P = P.cut(cyl((xh, yb + s * 1, 4.5), (xh, yb - s * G.M2_INS['depth'], 4.5), G.M2_INS['hole'] / 2))
        # servo pockets: flap servo at y 110, aileron servo at y 200
        for yy in (110.0, 200.0):
            cc = G.chord_at(yy); xs_ = G.xle_at(yy) + cc - G.TE_CHORD - 16.0
            P = servo_pocket(P, o, xs_, s * yy, feats)
        add(f'{nm}_outer_wing_{"port" if s > 0 else "stbd"}', P.clean(), nm, feats=feats)
        for cs, (y0, y1) in (('flap', G.FLAP_Y), ('aileron', G.AIL_Y)):
            y0g, y1g = s * (y0 + 0.4), s * (y1 - 0.4)
            co = wing_loft([y0g, y1g], 'aft'); ci = wing_loft([y0g + s * 0.8, y1g - s * 0.8], 'aft', 0.8)
            cpart = co.cut(ci) if ci is not None else co
            add(f'{nm}_{cs}', cpart, nm, note='control surface')

# =================================================================== floats
def build_floats():
    log('floats')
    F = G.FLT; L = F['x1'] - F['x0']; wsc = G.FLOAT_W_SCALE
    def fsec(x, inset):
        f = (x - F['x0']) / L
        k = min(1.0, (max(f, 0) / 0.22) ** 0.55) * min(1.0, ((1 - min(f, 1)) / 0.20) ** 0.7)
        k = max(k, 0.12)
        hw = F['w'] * wsc / 2 * (0.55 + 0.45 * k) - inset
        zb = F['zb'] + 15 * max(0.0, (0.25 - f) / 0.25) ** 2 + inset
        zt = F['zt'] - 11 * max(0.0, (0.15 - f) / 0.15) ** 2 - 4 * max(0.0, (f - 0.85) / 0.15) ** 2 - inset
        zt = max(zt, zb + 3); zc, hh = 0.5 * (zb + zt), 0.5 * (zt - zb)
        pts = []
        for j in range(40):
            th = 2 * math.pi * j / 40; c, s_ = math.cos(th), math.sin(th)
            pts.append((hw * math.copysign(abs(c) ** 0.5, c), zc + hh * math.copysign(abs(s_) ** 0.5, s_)))
        return pts
    for s, nm, mod in ((1, 'F1_float_port', 'F1'), (-1, 'F2_float_stbd', 'F2')):
        yc = s * (G.SEMI + 0.3 + F['w'] * wsc / 2)
        def lf(inset, xa, xb, n=12):
            ws = [cq.Wire.assembleEdges([cq.Edge.makeSpline([V(x, yc + py, pz) for py, pz in fsec(x, inset)], periodic=True)])
                  for x in np.linspace(xa, xb, n)]
            return loft(ws)
        o = lf(0.0, F['x0'] + 0.5, F['x1'] - 0.5); i = lf(G.T, F['x0'] + 3, F['x1'] - 3)
        P = o.cut(i); feats = []
        for xc in (0.40, 0.58):
            xh = G.xle_at(G.SEMI) + xc * G.CT
            t = cyl((xh, yc - 8, 4.5), (xh, yc + 8, 4.5), 2.3).intersect(o); feats.append(t)
            P = P.fuse(t).cut(cyl((xh, yc - 8, 4.5), (xh, yc + 8, 4.5), G.M2_CLR / 2))
        add(nm, P.clean(), mod, feats=feats)
        PARTS['_' + nm + '_outer'] = dict(shape=o)

# =================================================================== tail
def fin_sec(c, part, inset=0.0):
    p = G.af_poly(c, 'naca0010')
    p = Polygon([(x, y - 0.05 * c) for x, y in p.exterior.coords])      # centre on y = 0
    xh = G.FIN['x_hinge'] * c
    if part == 'main': p = p.intersection(sbox(-1, -50, xh - 0.4, 50))
    elif part == 'aft': p = p.intersection(sbox(xh + 0.4, -50, c + 1, 50))
    if inset:
        p = p.buffer(-inset, join_style=2)
        if part == 'main': p = p.intersection(sbox(-1, -50, xh - 0.4 - inset, 50))
    if p.is_empty or p.area < 2: return None
    return resample(p, 56)

def fin_x(z):
    F = G.FIN; f = (z - F['z_root']) / F['h']
    return F['x_le_root'] + f * (F['x_le_top'] - F['x_le_root']), F['c_root'] + f * (F['c_top'] - F['c_root'])

def fin_loft(z0, z1, part, inset=0.0):
    ws = []
    for z in (z0, z1):
        xl, c = fin_x(z)
        pts = fin_sec(c, part, inset)
        if pts is None: return None
        ws.append(section_wire_xy(pts, xl, 0.0, z))
    return loft(ws, ruled=True)

def tail_sec(c, part, inset=0.0):
    p = G.af_poly(c, 'naca0010'); p = Polygon([(x, y - 0.05 * c) for x, y in p.exterior.coords])
    xh = G.TAIL['x_hinge'] * c
    if part == 'main': p = p.intersection(sbox(-1, -50, xh - 0.4, 50))
    elif part == 'aft': p = p.intersection(sbox(xh + 0.4, -50, c + 1, 50))
    if inset:
        p = p.buffer(-inset, join_style=2)
        if part == 'main': p = p.intersection(sbox(-1, -50, xh - 0.4 - inset, 50))
    if p.is_empty or p.area < 1.5: return None
    return resample(p, 56)

def tail_loft(y0, y1, part, inset=0.0):
    Tl = G.TAIL; ws = []; semi = Tl['b'] / 2
    for y in (y0, y1):
        c = Tl['cr'] + (Tl['ct'] - Tl['cr']) * abs(y) / semi
        xl = Tl['x_le'] + math.tan(math.radians(Tl['sweep'])) * abs(y)
        pts = tail_sec(c, part, inset)
        if pts is None: return None
        ws.append(section_wire_xz(pts, xl, y, Tl['z'], inc_deg=G.TAIL_INC, xpivot=0.25 * Tl['cr'] - (xl - Tl['x_le'])))
    return loft(ws, ruled=True)

def naca_pts(c, t, n=24):
    xs = 0.5 * (1 - np.cos(np.linspace(0, np.pi, n)))
    yt = 5 * t * (0.2969 * np.sqrt(xs) - 0.1260 * xs - 0.3516 * xs ** 2 + 0.2843 * xs ** 3 - 0.1036 * xs ** 4)
    return [(x * c, y * c) for x, y in zip(xs, yt)] + [(x * c, -y * c) for x, y in zip(xs[::-1][1:-1], yt[::-1][1:-1])]

def build_tail():
    log('tail')
    F = G.FIN; z0, z1 = F['z_root'], F['z_top']
    fo = fin_loft(z0, z1, 'main'); fi = fin_loft(z0 + G.T, z1 - G.T, 'main', G.T)
    feats = []
    # root tongue (solid) into the M5 deck socket
    xl, c = fin_x(z0); tp = fin_sec(c, 'main', 1.0)
    tongue = loft([section_wire_xy(tp, xl, 0, z0 - 8.0), section_wire_xy(tp, xl, 0, z0 + 0.5)], ruled=True)
    feats.append(tongue)
    # tail centre stub (y +-12) on the fin top
    so = tail_loft(-G.TAIL_STUB_Y, G.TAIL_STUB_Y, 'full'); si = tail_loft(-G.TAIL_STUB_Y + G.T, G.TAIL_STUB_Y - G.T, 'full', G.T)
    # pylon + nacelle (CR2805 contra sits ahead of the nacelle firewall, bells exposed like the A-90 spinner/gearbox)
    Pp = G.PYLON; N = G.NAC; za = N['axis_z']
    pyl = loft([wire3([(Pp['le0'] + x, y, Pp['z0'] - 2) for x, y in naca_pts(Pp['c0'], Pp['t'])]),
                wire3([(Pp['le1'] + x, y, za - 4) for x, y in naca_pts(Pp['c1'], Pp['t'])])], True)
    nac_o = cyl((N['x0'], 0, za), (N['x1'], 0, za), N['r']).fuse(cq.Solid.makeCone(N['r'], 3.0, N['cone'], V(N['x1'], 0, za), V(1, 0, 0)))
    nac_i = cyl((N['x0'] + 2.5, 0, za), (N['x1'], 0, za), N['r'] - G.T).fuse(cq.Solid.makeCone(N['r'] - G.T, 2.0, N['cone'] - 1.0, V(N['x1'], 0, za), V(1, 0, 0)))
    fw = cyl((N['x0'], 0, za), (N['x0'] + 2.5, 0, za), N['r'])
    for k in range(4):     # firewall: 4 x M2.5 on 16 mm (HC2805 front-face pattern; CONTRA PATTERN UNVERIFIED - drill to suit)
        a = math.pi / 4 + k * math.pi / 2
        fw = fw.cut(cyl((N['x0'] - 1, 8 * math.cos(a), za + 8 * math.sin(a)), (N['x0'] + 4, 8 * math.cos(a), za + 8 * math.sin(a)), 1.35))
    fw = fw.cut(cyl((N['x0'] - 1, 0, za), (N['x0'] + 4, 0, za), 3.5))
    outer = fo.fuse(tongue).fuse(so).fuse(pyl).fuse(nac_o)
    void = fi.fuse(si).fuse(nac_i)
    # wiring conduit: fin interior <-> nacelle (open passage through pylon), wires pass the tongue via a 6 mm hole
    cond = cyl((fin_x(z1)[0] + 30, 0, z1 - 20), (N['x0'] + 30, 0, za), 3.0)
    T0p = outer.cut(void).cut(cond).fuse(fw)
    T0p = T0p.cut(cyl((xl + 0.3 * c, 0, z0 - 9), (xl + 0.3 * c, 0, z0 + 3), 3.0))   # wire pass through the tongue
    # elevator + rudder servo pockets (ES9051, on the fin sides)
    for (zz, side) in ((z0 + 14.0, 1), (z1 - 16.0, -1)):
        xlz, cz = fin_x(zz); xc = xlz + 0.45 * cz
        wall = bx(xc - 11.5, xc + 11.5, -5.5, 5.5, zz - 13.2, zz + 13.2).intersect(fo)
        feats.append(wall); T0p = T0p.fuse(wall)
        # pocket open to one fin side; the servo body may stand proud and is faired by a printed blister (A)
        y0, y1 = (-4.2, 20.0) if side > 0 else (-20.0, 4.2)
        T0p = T0p.cut(bx(xc - 10.5, xc + 10.5, y0, y1, zz - 12.2, zz + 12.2))
    # tail joiner sleeve (Ø3 carbon) through the stub
    Tl = G.TAIL; xj = Tl['x_le'] + 0.30 * Tl['cr']
    T0p = T0p.fuse(cyl((xj, -G.TAIL_STUB_Y + 0.3, Tl['z']), (xj, G.TAIL_STUB_Y - 0.3, Tl['z']), 2.6)).cut(cyl((xj, -20, Tl['z']), (xj, 20, Tl['z']), 1.6))
    add('T0_fin_nacelle_pylon', largest_solid(T0p.clean()), 'T0', feats=feats)
    ro = fin_loft(z0 + 0.5, z1 - 0.5, 'aft'); ri = fin_loft(z0 + 1.3, z1 - 1.3, 'aft', 0.8)
    add('T0_rudder', ro.cut(ri) if ri is not None else ro, 'T0', note='control surface')
    for s, nm in ((1, 'T1_tailplane_port'), (-1, 'T2_tailplane_stbd')):
        ya, yb = s * G.TAIL_STUB_Y, s * Tl['b'] / 2
        # bed limit: each half prints as inboard + outboard piece (split at y = 115), glued on a 3 mm carbon joiner
        ym = s * 115.0
        o = tail_loft(ya, ym, 'main'); i = tail_loft(ya + s * G.T, ym - s * G.T, 'main', G.T)
        P = o.cut(i) if i is not None else o
        P = P.fuse(cyl((xj, ya, Tl['z']), (xj, ya + s * 30, Tl['z']), 2.6).intersect(o)).cut(cyl((xj, ya - s, Tl['z']), (xj, ya + s * 28, Tl['z']), 1.6))
        xs2 = Tl['x_le'] + 115.0 + 0.30 * (Tl['cr'] + (Tl['ct'] - Tl['cr']) * 115.0 / (Tl['b'] / 2))
        xs2 = 0.5 * (xs2 + Tl['x_le'] + 115.0 + 0.45 * (Tl['cr'] + (Tl['ct'] - Tl['cr']) * 115.0 / (Tl['b'] / 2)))
        jn = lambda sh_, a, b: sh_.fuse(cyl((xs2, a, Tl['z']), (xs2, b, Tl['z']), 2.4).intersect(sh_ if False else tail_loft(min(a,b) if s>0 else max(a,b), max(a,b) if s>0 else min(a,b), 'main'))).cut(cyl((xs2, a - s, Tl['z']), (xs2, b + s, Tl['z']), 1.6))
        P = jn(P, ym - s * 20, ym)
        add(nm + '_inboard', P.clean(), nm[:2])
        o2 = tail_loft(ym, yb, 'main'); i2 = tail_loft(ym + s * G.T, yb * 0.72, 'main', G.T)
        P2 = o2.cut(i2) if i2 is not None else o2
        P2 = jn(P2, ym, ym + s * 20)
        add(nm + '_outboard', P2.clean(), nm[:2])
        eo = tail_loft(ya + s * 0.4, yb - s * 0.4, 'aft')
        add(f'{nm[:2]}_elevator', eo, nm[:2], note='control surface (solid, thin)')

# =================================================================== bow EDF installation (M1)
def bez(P, t):
    P0, P1, P2, P3 = map(np.array, P); u = 1 - t
    p = u ** 3 * P0 + 3 * u * u * t * P1 + 3 * u * t * t * P2 + t ** 3 * P3
    d = 3 * u * u * (P1 - P0) + 6 * u * t * (P2 - P1) + 3 * t * t * (P3 - P2)
    return p, d / np.linalg.norm(d)

def channel(ctrl, shape, ref, extra=0.0, n=11, m=36):
    wires = []
    for t in np.linspace(0, 1, n):
        p, Tn = bez(ctrl, t)
        R = np.array(ref, float); u = R - R.dot(Tn) * Tn; u /= np.linalg.norm(u); v = np.cross(Tn, u)
        a, b, e = shape(t); a += extra; b += extra
        pts = []
        for k in range(m):
            ph = 2 * math.pi * k / m; c, s = math.cos(ph), math.sin(ph)
            q = p + a * math.copysign(abs(c) ** (2 / e), c) * u + b * math.copysign(abs(s) ** (2 / e), s) * v
            pts.append(V(*q))
        wires.append(cq.Wire.assembleEdges([cq.Edge.makeSpline(pts, periodic=True)]))
    return loft(wires)

def edf_install(sh, outer):
    E = G.EDF; xf, xr, zc, R = E['x_front'], E['x_front'] + E['L'], E['z'], E['od'] / 2
    feats = []
    ring = tube((xf - 3, 0, zc), (xr + 2, 0, zc), R + 0.25 + 1.6, R + 0.25)
    stop = tube((xr + 1, 0, zc), (xr + 2, 0, zc), R + 0.25, R - 1.5)          # fan stop lip
    web = bx(xf + 4, xr - 4, -0.8, 0.8, -20, zc - R).intersect(outer)          # keel web
    inl, inl_v, exh, exh_v = [], [], [], []
    for s in (1, -1):
        ci = [(E['intake_x'][0], s * E['intake_y'], G.deck_z(E['intake_x'][0]) - 1.0),
              (55.0, s * E['intake_y'], G.deck_z(55.0) - 9.0), (78.0, s * 9.0, zc + 3.0), (xf - 2.0, s * 8.5, zc)]
        sh_in = lambda t: (6.0 + (12.0 - 6.0) * t, 3.5 + (12.0 - 3.5) * t, 3.0 - 1.0 * t)
        inl.append(channel(ci, sh_in, (0, 0, 1), 1.2)); inl_v.append(channel(ci, sh_in, (0, 0, 1), 0.0))
        ce = [(xr + 1.0, s * 9.0, zc), (xr + 14.0, s * 10.0, zc), (E['noz_x'] - 16.0, s * 22.0, E['noz_z']), (E['noz_x'], s * (E['noz_y'] + 3.0), E['noz_z'])]
        sh_ex = lambda t: (12.0 + (E['noz_r'] - 12.0) * t, 12.0 + (E['noz_r'] - 12.0) * t, 2.0)
        exh.append(channel(ce, sh_ex, (0, 0, 1), 1.2)); exh_v.append(channel(ce, sh_ex, (0, 0, 1), 0.0))
    walls = fuse_all(inl + exh).intersect(outer)
    voids = fuse_all(inl_v + exh_v + [cyl((xf - 4, 0, zc), (xr + 3, 0, zc), R + 0.25)])
    fan_bay = fuse_all([ring, stop, web]).cut(fuse_all(inl_v + exh_v))
    feats += [walls, fan_bay]
    sh = sh.fuse(walls).fuse(fan_bay).cut(voids.intersect(outer).cut(ring.fuse(stop)))
    # swivelling outlets (separate parts, outside the skin): 0..40 deg down, linked to one servo
    for s, nm in ((1, 'port'), (-1, 'stbd')):
        p0 = (E['noz_x'], s * (G.hull_params(E['noz_x'])[0] - 0.5), E['noz_z'])
        p1 = (E['noz_x'] + 6.0, s * (G.hull_params(E['noz_x'])[0] + 9.0), E['noz_z'])
        add(f'M1_outlet_{nm}', tube(p0, p1, E['noz_r'] + 1.0, E['noz_r']), 'M1', note='swivel outlet')
    return sh, feats

# =================================================================== sleds (PETG, slide on the dovetail rails)
def sled(name, x0, x1, z_rail, deck='plate', posts=None, mod='M2', cups=None):
    yw = wall_y(0.5 * (x0 + x1)); h, wr, wt = G.RAIL['h'], G.RAIL['w_root'], G.RAIL['w_tip']
    parts = []
    for s in (1, -1):
        blk = bx(x0, x1, min(s * (yw - 0.4), s * (yw - h - 2.2)), max(s * (yw - 0.4), s * (yw - h - 2.2)), z_rail - 3.6, z_rail + 3.6)
        dv = [(s * (yw + 0.8), z_rail - wr / 2 - 0.2), (s * (yw - h - 0.2), z_rail - wt / 2 - 0.2),
              (s * (yw - h - 0.2), z_rail + wt / 2 + 0.2), (s * (yw + 0.8), z_rail + wr / 2 + 0.2)]
        ch = cq.Solid.extrudeLinear(cq.Face.makeFromWires(wire3([(x0 - 1, y, z) for y, z in dv])), V(x1 - x0 + 2, 0, 0))
        blk = blk.cut(ch)
        # snap finger: U-notch frees a 14 mm cantilever with a 0.5 mm nub that clicks into the rail detents
        xm = 0.5 * (x0 + x1)
        blk = blk.cut(bx(xm - 8, xm + 8, min(s * (yw - h - 0.2), s * (yw - h - 1.4)), max(s * (yw - h - 0.2), s * (yw - h - 1.4)), z_rail + wt / 2 + 0.2, z_rail + 3.7))
        blk = blk.cut(bx(xm + 6.5, xm + 8, min(s * (yw - 0.4), s * (yw - h - 2.3)), max(s * (yw - 0.4), s * (yw - h - 2.3)), z_rail + wt / 2 + 0.2, z_rail + 3.7))
        parts.append(blk)
    yi = yw - h - 2.2
    plate = bx(x0, x1, -yi - 0.5, yi + 0.5, z_rail + 2.4, z_rail + 3.6)
    for xx in np.arange(x0 + 11, x1 - 8, 13.0):          # skeletal lightening holes (1.2 mm plate, 3 mm ribs)
        plate = plate.cut(bx(xx - 5, xx + 5, -yi + 4, yi - 4, z_rail, z_rail + 5))
    parts.append(plate)
    parts.append(bx(x0, x0 + 2.0, -yi, yi, z_rail + 3.0, z_rail + 9.0))     # end stops
    parts.append(bx(x1 - 2.0, x1, -yi, yi, z_rail + 3.0, z_rail + 9.0))
    for (px, py) in (posts or []):                                            # M3 standoff posts (30.5 mm pattern)
        parts.append(tube((px, py, z_rail + 2.4), (px, py, z_rail + 7.0), 3.0, 1.35))
        parts.append(tube((px, py, z_rail + 2.4), (px, py, z_rail + 3.6), 4.5, 1.35))       # pad ring bridges the lightening holes
        parts.append(bx(px - 0.9, px + 0.9, -yi, yi, z_rail + 2.4, z_rail + 3.6))          # tie rib across the plate
    for (xc, ix, iy, dep) in (cups or []):                                  # ballast cups (crawl dummies for walk/run kit)
        cup = bx(xc - ix / 2 - 1.2, xc + ix / 2 + 1.2, -iy / 2 - 1.2, iy / 2 + 1.2, z_rail + 2.4, z_rail + 3.6 + dep)
        cup = cup.cut(bx(xc - ix / 2, xc + ix / 2, -iy / 2, iy / 2, z_rail + 3.6, z_rail + 4.0 + dep))
        parts.append(cup)
    s_ = fuse_all(parts)
    add(name, s_, mod, material='PETG', kind='sled')

# =================================================================== main
def main():
    build_wing(); build_floats(); build_tail()
    env = w0_envelope()
    for name, (x0, x1) in G.MODX.items():
        log('module', name)
        sh, outer, feats = hull_module(name, x0, x1)
        if name in ('M2', 'M3', 'M4'):
            rx0 = x0 + G.T + 0.2; rx1 = x1 - (G.L_SP + 0.2)
            sh = add_rails(sh, outer, rx0, rx1, feats)
        if name in ('M3', 'M4'):
            sh = sh.cut(env)
            feats = [f.cut(env) for f in feats]
        if name == 'M3':     # insert bosses for the 4 hold-down bolts through W0
            for (x, y) in ((322.0, 21.0), (322.0, -21.0), (470.0, 21.0), (470.0, -21.0)):
                yy = 1 if y > 0 else -1
                zt = 30.0 if x < 400 else 12.0
                boss = cyl((x, y, zt - 6), (x, y, zt + 8), 3.0).fuse(bx(x - 2.5, x + 2.5, min(y, yy * 29.5), max(y, yy * 29.5), zt - 6, zt + 8)).intersect(outer).cut(env)
                boss = boss.cut(cyl((x, y, zt - 10), (x, y, zt + 8 - 1.5), G.M2_INS['hole'] / 2))
                feats.append(boss); sh = sh.fuse(boss)
        if name == 'M1':
            sh, f2 = edf_install(sh, outer); feats += f2
        if name == 'M2':    # cockpit camera shelf: RunCam Thumb Pro now, DJI O4 camera later; ballast cup for the O4 camera dummy (16.4 g)
            inner = hloft_any(x0 + G.T, x0 + 40, G.T)
            shelf = bx(x0 + G.T, x0 + 34, -22, 22, 62.0, 63.6).intersect(inner)
            cupw = bx(x0 + 3, x0 + 25, -21, -5, 63.6, 70.0).cut(bx(x0 + 4.2, x0 + 23.8, -19.8, -6.2, 63.6, 71.0))
            gus = [bx(x0 + G.T, x0 + 34, s_ * 20.5 - 0.8, s_ * 20.5 + 0.8, 50.0, 63.6).intersect(inner) for s_ in (1, -1)]
            sh_ = fuse_all([shelf, cupw] + gus)
            feats.append(sh_); sh = sh.fuse(sh_)
        for hn, h in G.HATCHES.items():
            if h['mod'] == name:
                sh = hatch(sh, outer, h['x'], name, feats)
        sh = bulkhead_windows(sh, x0, name)
        if name == 'M5':    # fin socket pocket (closed box: M5 stays sealed) + 2 sealed side tubes for the fin screws
            F = G.FIN; xl, c = fin_x(F['z_root']); tp = fin_sec(c, 'main', 1.0 - 0.2)
            sock_v = loft([section_wire_xy(tp, xl, 0, F['z_root'] - 8.3), section_wire_xy(tp, xl, 0, F['z_root'] + 3)], ruled=True)
            tpw = fin_sec(c, 'main', 1.0 - 0.2 - 1.6) if False else None
            sock_w = bx(xl - 2, xl + 0.7 * c + 2, -9.5, 9.5, F['z_root'] - 10.0, F['z_root'] + 1).intersect(outer)
            feats.append(sock_w); sh = sh.fuse(sock_w).cut(sock_v)
            for xx in (xl + 0.25 * c, xl + 0.55 * c):
                b = G.hull_params(xx, True)[0]
                for s in (1, -1):
                    t = cyl((xx, s * (b + 1), 77.0), (xx, s * 5.0, 77.0), 2.4).intersect(outer)
                    feats.append(t); sh = sh.fuse(t).cut(sock_v)
                sh = sh.cut(cyl((xx, b + 2, 77.0), (xx, -b - 2, 77.0), G.M2_CLR / 2))
            sh = sh.cut(cyl((xl + 0.3 * c, 0, 60), (xl + 0.3 * c, 0, F['z_root'] - 7), 3.0))  # wire pass into the fin
        PARTS['_' + name + '_outer'] = dict(shape=outer)
        add(f'{name}_hull_' + dict(M1='bow_edf_swingnose', M2='fwd_battery_bay', M3='centre_avionics_bay', M4='aft_step', M5='tailcone_fin_socket')[name],
            largest_solid(sh.clean()), name, feats=feats)
    # sleds
    sled('SLED_battery_M2', 215.0, 295.0, G.Z_RAIL[0], mod='M2')
    sled('SLED_esc_fc_M3', 312.0, 392.0, G.Z_RAIL[0], posts=[(352 + dx, dy) for dx in (-15.25, 15.25) for dy in (-15.25, 15.25)], mod='M3')
    sled('SLED_avionics_M3', 400.0, 488.0, G.Z_RAIL[1], mod='M3', cups=[(455.0, 24.0, 20.0, 6.0)])   # O4 TX dummy 15.6 g + cables 3 g
    sled('SLED_aft_M4', 504.0, 576.0, G.Z_RAIL[1], mod='M4', cups=[(545.0, 22.0, 18.0, 6.0)])     # Meshtastic + antennas dummy 17.2 g
    export()

def export():
    man = {}
    for nm, d in PARTS.items():
        if nm.startswith('_'):
            continue
        sh = d['shape']; fn = f'{G.TAG}_{nm}'
        cq.exporters.export(cq.Workplane().add(sh), os.path.join(OSTEP, fn + '.step'))
        cq.exporters.export(cq.Workplane().add(sh), os.path.join(OSTL, fn + '.stl'), tolerance=0.03, angularTolerance=0.15)
        bb = sh.BoundingBox(); c = sh.Center()
        fv = 0.0
        if d['feats']:
            try:
                fv = sh.intersect(fuse_all(d['feats'])).Volume()      # feature material actually present in the part
            except Exception as e:
                log('feature volume fallback', nm, e); fv = sum(f.Volume() for f in d['feats'])
        man[nm] = dict(file=fn, module=d['module'], material=d['material'], kind=d['kind'], note=d['note'],
                       valid=sh.isValid(), n_solids=len(sh.Solids()), volume_mm3=sh.Volume(), feature_volume_mm3=min(fv, sh.Volume()),
                       centroid=[c.x, c.y, c.z], bbox=[bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax],
                       size=[bb.xlen, bb.ylen, bb.zlen])
    # hydro outer mold line pieces
    for nm in [k for k in PARTS if k.startswith('_') and k.endswith('_outer')]:
        cq.exporters.export(cq.Workplane().add(PARTS[nm]['shape']), os.path.join(OSTL, f'{G.TAG}_OML{nm}.stl'), tolerance=0.05, angularTolerance=0.2)
    json.dump(man, open(os.path.join(OUT, 'manifest.json'), 'w'), indent=1)
    asm = cq.Assembly(name=f'{G.TAG}_assembly')
    for nm, d in PARTS.items():
        if not nm.startswith('_'):
            asm.add(cq.Workplane().add(d['shape']), name=nm)
    asm.save(os.path.join(OUT, f'{G.TAG}_assembly.step'))
    log('exported', len(man), 'parts')

if __name__ == '__main__':
    main()
