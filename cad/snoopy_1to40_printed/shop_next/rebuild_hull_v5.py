#!/usr/bin/env python3
"""Hull v5: slice-check fixes on top of v4 (H1b, H2, H3a, H3b, H4a, H4b, H5a + both lids).

H1a and H5b stay v4 (already cleared). Never scales geometry. Writes *_v5.stl only.
Fixes (see reports/hull_fix_2026-12-05.md, v5 section):
  - stub skin no longer crosses the hull interior (H3 ~2x volume bug)
  - spar sleeve is a double teardrop with a 45-deg gothic web under it
  - land blend run 1.5 mm (was 0.8 = 58 deg)
  - H1b: true 1.2 mm deck crust x190-240, sphere elbows in channels,
         cone-faired blisters, chamfered camera saddle, exits open through the land
  - H4a: shelf/webs run to the bed (x=690), servo pockets 45-deg pointed
  - H4b: closed 40-deg step riser (was an open notch) + vented step pocket,
         fin-socket front part with 45-deg LE chamfer
  - lids: flat plate (deck plane fit) with 50-deg side chamfers, printed outer-face-down
"""
import os, sys, json, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rebuild_hull_h1h5_v4 as V4
from rebuild_hull_h1h5_v4 import (cq, V, G, B, cyl, sphere, fuse_all, loft, bx, wire3,
                                  largest_solid, section_wire_xy, fix_solid, fuse_solids,
                                  chevron_pts, prism_xy, log, T_SKIN, LAND_THICK)
V4.VARIANT = 'v5'
SHOP = V4.SHOP
PRINT_DIR = V4.PRINT_DIR
ONLY = set(sys.argv[1:])


# ---------------------------------------------------------------- lands
def land_ring_v5(xj, sgn):
    aft = xj > G.X_STEP + 1e-6 or (abs(xj - G.X_STEP) < 1e-6 and sgn > 0)
    xa, xb = xj, xj + sgn * 7.0
    run = 1.5                                   # 0.8 mm over 1.5 mm = 28 deg
    xmid = xb - sgn * run
    o = loft([B.hull_wire(xa, 0.5, aft), B.hull_wire(xb, 0.5, aft)], True)
    i = loft([B.hull_wire(xa, 0.5 + 6.0, aft),
              B.hull_wire(xmid, 0.5 + LAND_THICK, aft),
              B.hull_wire(xb, T_SKIN, aft)], True)
    return o.cut(i)
V4.land_ring_fixed = land_ring_v5


# ---------------------------------------------------------------- matched lofts
def _hl(x0, x1, inset, aft):
    return loft([B.hull_wire(x, inset, aft) for x in G.stations(x0, x1, aft, maxdx=30.0)])


def _ext(x, inset, aft, dx):
    w = B.hull_wire(x, inset, aft)
    return loft([w, w.translate((dx, 0, 0))], True)


def matched_void(x0, x1, inset, nose=False, stern=False):
    """void lofted on EXACTLY the outer's stations (a different station set made the
    spline loft thin the H1b skin to ~0 at x 225-233), plus 1 mm ruled end extensions."""
    if x0 < G.X_STEP < x1:
        v = _hl(x0, G.X_STEP, inset, False).fuse(_hl(G.X_STEP, x1, inset, True))
    else:
        v = _hl(x0, x1, inset, x0 >= G.X_STEP - 1e-6)
    a0 = x0 >= G.X_STEP - 1e-6
    a1 = x1 > G.X_STEP + 1e-6
    if not nose:
        v = v.fuse(_ext(x0, inset, a0, -1.0))
    if not stern:
        v = v.fuse(_ext(x1, inset, a1, 1.0))
    return fix_solid(v)


# ---------------------------------------------------------------- helpers
def halfspace_le(a, b, c, d, big=2000.0):
    """solid {a*x + c*z <= d} (plane contains the Y axis), as an XZ polygon prism."""
    assert abs(b) < 1e-12
    import shapely.geometry as sg
    sq = sg.box(-big, -big, big, big)
    # half-plane polygon: clip the square by a*x + c*z <= d
    n = np.array((a, c), float); p0 = n * d / n.dot(n)
    t = np.array((-c, a), float); t /= np.linalg.norm(t)
    nn = n / np.linalg.norm(n)
    hp = sg.Polygon([p0 + 3 * big * t, p0 - 3 * big * t, p0 - 3 * big * t - 3 * big * nn, p0 + 3 * big * t - 3 * big * nn])
    poly = list(sq.intersection(hp).exterior.coords)[:-1]
    f = cq.Face.makeFromWires(wire3([(x, -big / 4, z) for x, z in poly]))
    return cq.Solid.extrudeLinear(f, V(0, big / 2, 0))


def double_teardrop(p0, p1, r, upv):
    return B.teardrop_cyl(p0, p1, r, upv).fuse(B.teardrop_cyl(p0, p1, r, -np.asarray(upv)))


# ---------------------------------------------------------------- H1b EDF
def edf_ducts_v5():
    k = B.F / 1.5
    RO, RI = 17.4, 16.2
    outs, ins = [], []
    for s in (1, -1):
        y = s * 19.0 * k; zf = 75.0 * k
        pin = np.array((95.0 * k, s * 16.0 * k, 125.0 * k))
        f0 = np.array((140.0 * k, y, zf)); f1 = np.array((182.0 * k, y, zf))
        pex = np.array((232.0 * k, s * 56.0 * k, zf - 12.0 * k))
        segs = ((pin, f0), (f0, f1), (f1, pex))
        for j, (a, b) in enumerate(segs):
            u = (b - a) / np.linalg.norm(b - a)
            outs.append(cyl(a - (6 * u if j == 0 else 0 * u), b + (6 * u if j == 2 else 0 * u), RO))
            ins.append(cyl(a - (8 * u if j == 0 else 0 * u), b + (10 * u if j == 2 else 0 * u), RI))
        for c in (f0, f1):                       # sphere elbows: no flat inner caps
            outs.append(sphere(tuple(c), RO + 0.15))
            ins.append(sphere(tuple(c), RI - 0.1))
    return fuse_all(outs), fuse_all(ins), k


def blisters_v5(void):
    k = B.F / 1.5
    bits = []
    for s in (1, -1):
        y = s * 19.0 * k
        for xc in (140.0 * k, 182.0 * k):
            zd = G.deck_z(xc)
            sph = sphere((xc, y, zd + 2.0), 10.0)
            xa = xc - 24.0
            apex = np.array((xa, y, G.deck_z(xa) - 1.0))
            base = np.array((xc - 1.0, y, zd + 2.0))
            ax = base - apex; L = float(np.linalg.norm(ax))
            cone = cq.Solid.makeCone(0.0, 9.9, L, V(*apex), V(*(ax / L)))
            bits.append(sph.fuse(cone))
    return fuse_all(bits).cut(void)


def saddle_v5(void):
    """camera saddle sheared onto the local deck line; bottom only 1.0 mm into the 1.2 mm skin
    (no void boolean needed); 45-deg front ramp; pocket aft wall 45 deg."""
    xc = 205.0 * B.F / 1.5
    xa, xb = xc - 22, xc + 22
    xs_ = np.linspace(xa - 7, xb, 12)
    kd, cd = np.polyfit(xs_, [G.deck_z(x) for x in xs_], 1)
    L = lambda x: kd * x + cd
    prof = [(xa - 7, L(xa - 7) - 1.0), (xb, L(xb) - 1.0), (xb, L(xb) + 4), (xa, L(xa) + 4)]
    pk = [(xc - 20, L(xc - 20) + 1), (xc + 17, L(xc + 17) + 1), (xc + 20, L(xc + 20) + 4.01),
          (xc + 26, L(xc + 26) + 12), (xc - 20, L(xc - 20) + 12)]
    def ext(pts, y0, y1):
        f = cq.Face.makeFromWires(wire3([(x, y0, z) for x, z in pts]))
        return cq.Solid.extrudeLinear(f, V(0, y1 - y0, 0))
    return ext(prof, -16, 16).cut(ext(pk, -14, 14))


def add_edf_v5(sh, outer, void):
    edf_o, edf_i, k = edf_ducts_v5()
    sh = fix_solid(sh.fuse(edf_o.intersect(outer)).cut(edf_i))
    log(f'    after channels V={sh.Volume()/1000:.1f} cm3')
    # true 1.2 mm deck crust (the loft void thins the deck to ~0 near x 225-233)
    x0, x1 = 190.0, 240.0
    zlo = min(G.deck_z(x) for x in np.linspace(x0, x1, 11)) - 8.0
    try:
        crust = outer.intersect(bx(x0, x1, -80, 80, zlo, 400)).cut(outer.translate((0, 0, -T_SKIN)))
        sh = fix_solid(fuse_solids(sh.fuse(crust)))
        log(f'    after deck crust V={sh.Volume()/1000:.1f} cm3')
    except Exception as e:
        log(f'    deck crust skipped ({e}); matched void already gives 1.2 mm')
    sh = fix_solid(sh.fuse(blisters_v5(void)))
    log(f'    after blisters V={sh.Volume()/1000:.1f} cm3')
    sh = fix_solid(sh.fuse(saddle_v5(void)))
    # keep the side outlet exits open through the joint land (no roof over the exit)
    for s in ((1, -1) if EXIT_WINDOW else ()):
        sl = edf_i.intersect(bx(226, 233, *(sorted((s * 30, s * 80))), -50, 300))
        if sl.Volume() > 1:
            bb = sl.BoundingBox()
            ya, yb = sorted((s * 36.0, s * 80.0))
            sh = sh.cut(bx(226, 241, ya, yb, bb.zmin + 1.0, bb.zmax - 1.0))
            log(f'    exit window side {s}: z {bb.zmin:.1f}-{bb.zmax:.1f}')
    # re-seat any joint pin boss the window removed
    for p, kind in (B.hull_pin_pts(240.0) if EXIT_WINDOW else ()):
        if abs(p[1]) > 34.0:
            b_, _ = B.boss_socket(p, (-1, 0, 0), V4.SOCK_D[kind], B.PINS[kind]['L'] / 2 + 0.5, outer)
            sh = fix_solid(sh.fuse(b_)).cut(V4.lead_in_cut(p, -1, kind))
            log(f'    re-seated {kind} boss at y={p[1]:.1f} z={p[2]:.1f}')
    sh = fix_solid(sh.cut(edf_i))
    return sh


# ---------------------------------------------------------------- stub (H3a/H3b/H4a)
def add_stub_v5(sh, outer, void, x0, x1, upv):
    if not (x1 > G.X_WLE + 1 and x0 < G.X_WLE + G.CR):
        return sh, outer
    clip = bx(x0, x1, -300, 300, -100, 400)
    stub_o = B.wloft_full(-B.Y_ROOT, B.Y_ROOT).intersect(clip)
    stub_i = B.wloft_full(-B.Y_ROOT + T_SKIN, B.Y_ROOT - T_SKIN, T_SKIN)
    # stub skin only OUTSIDE the hull void: hull wall stays closed, no airfoil plates inside
    stub_o_full = B.wloft_full(-B.Y_ROOT, B.Y_ROOT)
    fair_o, fair_i = [], []
    if x0 < G.xle_at(B.Y_ROOT) + 2 < x1:      # 45-deg swept nose fairing (print support for the LE)
        stub_if = B.wloft_full(-B.Y_ROOT + T_SKIN, B.Y_ROOT - T_SKIN, 1.7)
        for sgn, sel in ((1, '>Y'), (-1, '<Y')):
            wo = cq.Workplane().add(stub_o_full).faces(sel).val().outerWire()
            wi = cq.Workplane().add(stub_if).faces(sel).val().outerWire()
            d = (-FAIR_L, -sgn * FAIR_L, 0)
            fair_o.append(loft([wo, wo.translate(d)], True))
            fair_i.append(loft([wi, wi.translate(d)], True))
    so = stub_o
    si = stub_i
    if fair_o:
        so = so.fuse(fuse_all(fair_o).intersect(clip))
        si = si.fuse(fuse_all(fair_i))
    sh = fix_solid(sh.fuse(so.cut(si).cut(void)))
    outer_s = outer.fuse(so)
    log(f'    after stub skin V={sh.Volume()/1000:.1f} cm3')
    p0 = B.spar_pt(B.Y_ROOT); xs, zs = p0[0], p0[2]
    if x0 < xs < x1:
        r = B.SPAR['bore'] / 2 + T_SKIN + 0.2
        sl = double_teardrop((xs, -B.Y_ROOT, zs), (xs, B.Y_ROOT, zs), r, upv)
        xbot = xs - r * math.sqrt(2.0)
        Yw = B.Y_ROOT
        xt = xbot + 1.5
        web_pts = [(xbot - Yw, -Yw), (xbot, 0.0), (xbot - Yw, Yw), (xt, Yw), (xt, -Yw)]
        web = prism_xy(web_pts, zs - 0.6, zs + 0.6).intersect(outer_s)
        sh = fix_solid(sh.fuse(sl.intersect(outer_s)).fuse(web))
        sh = sh.cut(B.teardrop_cyl((xs, -B.Y_ROOT - 2, zs), (xs, B.Y_ROOT + 2, zs),
                                   B.SPAR['bore'] / 2, upv))
        log(f'    spar sleeve x={xs:.1f} web from x={xbot-Yw:.1f}')
    # wing-key pockets + torque-rod bosses: identical to v4 (fused solids, clipped to outer_s)
    c = G.chord_at(B.Y_ROOT); xk = G.xle_at(B.Y_ROOT) + 0.62 * c
    if x0 < xk < x1:
        lo, hi = B.af_thick_at(c, 0.62); zk = 0.5 * (lo + hi)
        for s in (1, -1):
            ya, yb = sorted((s * (B.Y_ROOT - 22), s * B.Y_ROOT))
            pocket_w = bx(xk - 10.2, xk + 10.2, ya, yb, zk - 5.2, zk + 5.2)
            gus = cq.Solid.extrudeLinear(cq.Face.makeFromWires(wire3([
                (xk - 10.2, s * (B.Y_ROOT - 22), zk - 5.2), (xk - 10.2, s * B.Y_ROOT, zk - 5.2),
                (xk - 32.2, s * B.Y_ROOT, zk - 5.2)])), V(0, 0, 10.4))
            gus = gus.cut(cq.Solid.extrudeLinear(cq.Face.makeFromWires(wire3([
                (xk - 11.2, s * (B.Y_ROOT - 19.5), zk - 4.2), (xk - 11.2, s * (B.Y_ROOT - 1), zk - 4.2),
                (xk - 29.7, s * (B.Y_ROOT - 1), zk - 4.2)])), V(0, 0, 8.4)))
            yv0, yv1 = sorted((s * (B.Y_ROOT - 20.5), s * (B.Y_ROOT + 1)))
            pocket_v = bx(xk - 8.2, xk + 8.2, yv0, yv1, zk - 3.7, zk + 3.7)
            sh = sh.fuse(pocket_w.fuse(gus).intersect(outer_s)).cut(pocket_v)
    hx = B.hinge_x(B.Y_ROOT)
    if x0 < hx < x1:
        for s in (1, -1):
            a0 = B.axis_pt(s * B.Y_ROOT); ya = s * (B.Y_ROOT - 12)
            bos = B.teardrop_cyl((a0[0], ya, a0[2]), (a0[0], s * B.Y_ROOT, a0[2]),
                                 B.FLAP_BRASS['bore'] / 2 + 1.4, upv)
            sh = sh.fuse(bos.intersect(outer_s)).cut(
                B.teardrop_cyl((a0[0], s * (B.Y_ROOT + 2), a0[2]), (a0[0], s * (B.Y_ROOT - 14), a0[2]),
                               B.FLAP_BRASS['bore'] / 2, upv))
            for yl in (B.Y_ROOT - 22, B.Y_ROOT - 36):
                zt_ = a0[2] + 4.5; zb_ = -30.0
                lug = cq.Solid.extrudeLinear(cq.Face.makeFromWires(wire3([
                    (a0[0] - 4 - (zt_ - zb_), s * yl, zb_), (a0[0] + 4, s * yl, zb_),
                    (a0[0] + 4, s * yl, zt_), (a0[0] - 4, s * yl, zt_)])), V(0, s * 3, 0))
                sh = sh.fuse(lug.intersect(outer_s)).cut(
                    B.teardrop_cyl((a0[0], s * (yl - 1), a0[2]), (a0[0], s * (yl + 4), a0[2]),
                                   B.FLAP_BRASS['bore'] / 2 if yl == B.Y_ROOT - 22 else 1.3, upv))
    return fix_solid(sh), outer_s


# ---------------------------------------------------------------- H4a shelf
def add_servo_shelf_v5(sh, outer, x0, x1):
    hx0, hx1 = B.HATCH_S['x']
    hw = B.HATCH_S['hw'] - 2
    xs0 = x0                                   # run to the bed (joint face)
    shelf = bx(xs0, hx1 - 6, -hw, hw, B.SHELF_Z, B.SHELF_Z + 2.0)
    for xsv in (hx0 + 22, hx0 + 50):
        pk = [(xsv - 6.1, -11.8), (xsv + 6.1, -11.8), (xsv + 6.1 + 11.8, 0.0), (xsv + 6.1, 11.8), (xsv - 6.1, 11.8)]
        shelf = shelf.cut(prism_xy(pk, B.SHELF_Z - 1, B.SHELF_Z + 3))
    inner = B.hloft_any(x0, x1, T_SKIN)
    web = fuse_all([bx(xs0, hx1 - 6, s_ * hw - (2 if s_ > 0 else 0), s_ * hw + (0 if s_ > 0 else 2),
                       10, B.SHELF_Z) for s_ in (1, -1)])
    shelf = shelf.fuse(web).intersect(
        inner.fuse(bx(-1e4, 1e4, -1e3, 1e3, B.SHELF_Z - 0.1, B.SHELF_Z + 2.1)).intersect(outer))
    return fix_solid(sh.fuse(shelf))


# ---------------------------------------------------------------- H4b step
D_STEP = 18.0
FAIR_L = 26.0
EXIT_WINDOW = False
def step_void_and_pocket(x0, x1):
    xa = G.X_STEP - D_STEP
    wf = B.hull_wire(xa, T_SKIN, False); wa = B.hull_wire(G.X_STEP, T_SKIN, True)
    trans = loft([wf, wa], True)
    zf = wf.BoundingBox().zmin; za = wa.BoundingBox().zmin
    slope = (za - zf) / D_STEP
    log(f'    step: inner keel {zf:.2f} -> {za:.2f} over {D_STEP} mm ({math.degrees(math.atan(slope)):.1f} deg)')
    off = T_SKIN * math.sqrt(1 + slope ** 2)
    tdown = trans.fuse(loft([wa, wa.translate((0.3, 0, 0))], True)).translate((0, 0, -off))
    fwd = loft([wf, B.hull_wire(G.X_STEP + 0.3, T_SKIN, False)], True)
    pf = np.array(G.sec_yz(xa, T_SKIN, False)); pa = np.array(G.sec_yz(G.X_STEP, T_SKIN, True))
    def chine(p):
        q = p[np.abs(p[:, 0]) > np.abs(p[:, 0]).max() - 0.05]
        return q[:, 1].min()
    c0, c1 = chine(pf) - 2.0, chine(pa) - 2.0
    cs = (c1 - c0) / D_STEP
    hs = halfspace_le(-cs, 0.0, 1.0, c0 - cs * xa)
    pocket = fwd.cut(tdown).intersect(hs)
    log(f'    step pocket V={pocket.Volume()/1000:.2f} cm3, chine {c0+2:.1f}->{c1+2:.1f}')
    return trans, pocket


def add_fin_socket_v5(sh, outer, x0, x1):
    xl, c = B.fin_x(G.FIN['z_root'])
    zd = G.FIN['z_root']
    if xl + c < x0 or xl > x1:
        return sh
    sock_o = loft([section_wire_xy(B.fin_sec(c, 'main', -1.2), xl, 0, zd - 16),
                   section_wire_xy(B.fin_sec(c, 'main', -1.2), xl, 0, zd + 0.1)], True)
    sock_v = loft([section_wire_xy(B.fin_sec(c, 'main', -0.15), xl, 0, zd - 14),
                   section_wire_xy(B.fin_sec(c, 'main', -0.15), xl, 0, zd + 5)], True)
    xo = xl - 1.2
    # 45-deg LE chamfer: z + x >= zd + xo  (depth grows 1:1 aft of the LE)
    ch_o = halfspace_le(-1, 0, -1, -(zd + xo))
    ch_v = halfspace_le(-1, 0, -1, -(zd + xo + 1.2 * math.sqrt(2)))
    clip = bx(x0, x1, -300, 300, -100, 400)
    sh = sh.fuse(sock_o.intersect(ch_o).intersect(outer).intersect(clip)).cut(
        sock_v.intersect(ch_v).intersect(clip))
    return fix_solid(sh)


# ---------------------------------------------------------------- hatches / lids
def lid_v5(H, kind, outer, void):
    hx0, hx1 = H['x']; hw = H['hw']
    zc = min(G.deck_z(hx0), G.deck_z(hx1)) - 4.0
    xs = np.linspace(hx0, hx1, 25)
    zs = np.array([G.deck_z(x) for x in xs])
    b, a = np.polyfit(xs, zs, 1)
    res = zs - (a + b * xs)
    xm = 0.5 * (hx0 + hx1)
    # deck drop at the lid edge (|y| = hw - 0.25), worst over x
    yw = hw - 0.25
    drops = []
    for x in np.linspace(hx0 + hw, hx1 - hw, 5):
        p = np.array(G.sec_yz(x, 0.0, x > G.X_STEP))
        top = p[p[:, 1] > G.deck_z(x) - 15]
        top = top[np.argsort(top[:, 0])]
        zr = np.interp(yw, top[top[:, 0] > 0][:, 0], top[top[:, 0] > 0][:, 1])
        drops.append(G.deck_z(x) - zr)
    drop = float(np.mean(drops))
    m = math.tan(math.radians(50))
    y0 = max(yw - drop / m, 8.0)
    # top surface solid: z <= z_plane(x) - m*max(0,|y|-y0), built in a local frame then tilted
    def top_solid(dz, dch):
        Y = 70.0
        pts = [(-Y, -dch - m * (Y - y0)), (-(y0 - (dch - dz) / m) if dch > dz else -y0, -dz),
               ((y0 - (dch - dz) / m) if dch > dz else y0, -dz), (Y, -dch - m * (Y - y0)), (Y, -150), (-Y, -150)]
        f = cq.Face.makeFromWires(wire3([(xm - 150, y, z) for y, z in pts]))
        s = cq.Solid.extrudeLinear(f, V(300, 0, 0))
        s = s.translate((0, 0, a + b * xm))
        return s.rotate((xm, 0, a + b * xm), (xm, 1, a + b * xm), -math.degrees(math.atan(b)))
    outer_lid = prism_xy(chevron_pts(hx0, hx1, hw, 0.25), zc, zc + 200).intersect(top_solid(0.0, 0.0))
    cav = prism_xy(chevron_pts(hx0, hx1, hw, 0.25 + 1.2), zc - 1, zc + 200).intersect(
        top_solid(T_SKIN, T_SKIN * math.sqrt(1 + m * m)))
    lid = outer_lid.cut(cav)
    if kind == 'B':
        for xc in (hx0 + 0.32 * (hx1 - hx0), hx0 + 0.68 * (hx1 - hx0)):
            lid = lid.cut(cyl((xc, 0, zc - 1), (xc, 0, 400), 2.6))
        name = 'LID_battery_hatch'
    else:
        tab = bx(hx1 - 1.5, hx1 + 4, -8, 8, zc, zc + 1.2)
        lid = lid.fuse(tab).cut(cyl((hx0 + 12, 0, zc - 1), (hx0 + 12, 0, 400), 2.6))
        name = 'LID_servo_hatch'
    lid = largest_solid(fix_solid(fuse_solids(lid)))
    # mismatch vs the true deck along the centre line and at the edge
    info = dict(plane_a=a, plane_b=b, plane_resid_max=float(np.abs(res).max()),
                y_flat=y0, edge_drop_deck=drop, edge_drop_lid=m * (yw - y0), chamfer_deg=50,
                zc=zc, up=[b / math.hypot(b, 1), 0.0, -1 / math.hypot(b, 1)])
    log(f'    {name}: plane resid {info["plane_resid_max"]:.2f} mm, flat |y|<{y0:.1f}, '
        f'edge drop deck {drop:.2f} vs lid {info["edge_drop_lid"]:.2f}, V={lid.Volume()/1000:.2f}')
    return name, lid, info


def add_hatch_v5(sh, outer, void, H, kind, lids):
    hx0, hx1 = H['x']; hw = H['hw']
    zc = min(G.deck_z(hx0), G.deck_z(hx1)) - 4.0
    cut = prism_xy(chevron_pts(hx0, hx1, hw, 0.0), zc, 400)
    frame_o = prism_xy(chevron_pts(hx0, hx1, hw, -3.0), zc - 2.0, zc)
    frame_i = prism_xy(chevron_pts(hx0, hx1, hw, 2.5), zc - 3.0, zc + 1.0)
    frame = frame_o.cut(frame_i)
    # 1.2 mm coaming from the frame up to the deck skin: ties the frame's V tips to the deck
    # (v4/v5a had a free-standing 0.8 mm frame tip column -> TIP_RISK) and registers the lid
    coam = prism_xy(chevron_pts(hx0, hx1, hw, -1.2), zc - 2.0, 400).cut(
        prism_xy(chevron_pts(hx0, hx1, hw, 0.0), zc - 3.0, 401)).intersect(outer)
    if kind == 'S':          # notch for the servo-lid tab at the aft point
        coam = coam.cut(bx(hx1 - 3, hx1 + 6, -8.6, 8.6, zc - 0.1, zc + 1.6))
    name, lid, info = lid_v5(H, kind, outer, void)
    lids[name] = (lid, info)
    return fix_solid(sh.cut(cut).fuse(frame.intersect(outer)).fuse(coam))


# ---------------------------------------------------------------- pieces
PIECES = [p for p in V4.PIECES if p[0] not in ('H1a_bow', 'H5b_tailcone')]
for p in PIECES:
    if p[0] == 'H4b_aft':
        p[4].update(step=True, fin=True)


def build_parts():
    parts, lids = {}, {}
    for nm, x0, x1, up, fl in PIECES:
        if ONLY and nm not in ONLY and not (nm.startswith('H2') and 'LID_battery_hatch' in ONLY) \
                and not (nm.startswith('H4a') and 'LID_servo_hatch' in ONLY):
            continue
        log(f'building {nm}  x={x0:.0f}-{x1:.0f}')
        outer = B.hloft_any(x0, x1, 0.0)
        void = matched_void(x0, x1, T_SKIN)
        pocket = None
        if fl.get('step'):
            trans, pocket = step_void_and_pocket(x0, x1)
            void = void.cut(bx(G.X_STEP - D_STEP, G.X_STEP, -300, 300, -100, 400)).fuse(trans)
            void = fix_solid(void)
        sh = fix_solid(outer.cut(void))
        if pocket is not None:
            sh = fix_solid(sh.cut(pocket))
            log(f'    after step riser+pocket V={sh.Volume()/1000:.1f} cm3')
        sh = V4.add_lands_and_pins(sh, outer, x0, x1)
        upv = np.array(up, float)
        outer_s = outer
        if fl.get('edf'):
            sh = add_edf_v5(sh, outer, void)
        if fl.get('stub'):
            sh, outer_s = add_stub_v5(sh, outer, void, x0, x1, upv)
        if fl.get('shelf'):
            sh = add_servo_shelf_v5(sh, outer, x0, x1)
        if fl.get('hatch_b'):
            sh = add_hatch_v5(sh, outer, void, B.HATCH_B, 'B', lids)
        if fl.get('hatch_s'):
            sh = add_hatch_v5(sh, outer, void, B.HATCH_S, 'S', lids)
        if fl.get('fin'):
            sh = add_fin_socket_v5(sh, outer, x0, x1)
        sh = largest_solid(fuse_solids(sh).clean())
        bb = sh.BoundingBox(); vol = sh.Volume() / 1000
        log(f'  {nm} solids={len(sh.Solids())} valid={sh.isValid()} V={vol:.1f} cm3 dx={bb.xmax-bb.xmin:.1f}')
        if vol < 5 or (bb.xmax - bb.xmin) < 0.6 * (x1 - x0) - 2:
            raise RuntimeError(f'{nm} failed sanity')
        if not ONLY or nm in ONLY:
            parts[nm] = (sh, up, x0, x1, {})
    for ln, (lid, info) in lids.items():
        if not ONLY or ln in ONLY:
            parts[ln] = (lid, info['up'], None, None, info)
    return parts


def stl_name(nm, up):
    if nm.startswith('LID'):
        return os.path.join(PRINT_DIR, f'snoopy_1to40_{nm}_PRINT_outer-down_centered_v5.stl')
    return os.path.join(PRINT_DIR, f'snoopy_1to40_{nm}_PRINT_fwd-joint-down_centered_v5.stl')


def main():
    parts = build_parts()
    os.makedirs(os.path.join(SHOP, 'hull_v5_parts'), exist_ok=True)
    report = {}
    for nm, (sh, up, x0, x1, info) in parts.items():
        path = stl_name(nm, up)
        lin, ang = (0.01, 0.05) if nm.startswith('LID') else (0.02, 0.08)
        _, vol, valid, nsol = V4.export_oriented(sh, up, path, lin, ang)
        mesh = V4.clean_mesh(path)
        mvol = float(mesh.volume) if mesh.is_volume else vol
        b = mesh.bounds
        c0 = sh.Center()
        report[nm] = dict(stl=path, up=list(map(float, up)), x0=x0, x1=x1, step_volume_mm3=vol,
                          step_valid=valid, n_solids=nsol, watertight=bool(mesh.is_watertight),
                          extents=mesh.extents.tolist(), zmin=float(b[0][2]),
                          center_xy=[float((b[0][0] + b[1][0]) / 2), float((b[0][1] + b[1][1]) / 2)],
                          volume_cm3=round(mvol / 1000, 2), hyper_g=round(mvol / 1000 * 1.24, 1),
                          lw_g=round(mvol / 1000 * 0.62, 1), centroid_assy=[c0.x, c0.y, c0.z], info=info)
        log(f'  wrote {os.path.basename(path)} V={mvol/1000:.2f} cm3 wt={mesh.is_watertight} '
            f'ext={np.round(mesh.extents,1).tolist()} zmin={b[0][2]:.3f}')
        json.dump(report[nm], open(os.path.join(SHOP, 'hull_v5_parts', nm + '.json'), 'w'), indent=2)
    print('BUILD DONE')


if __name__ == '__main__':
    main()
