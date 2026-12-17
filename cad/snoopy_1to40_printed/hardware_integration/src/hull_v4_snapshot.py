# READ-ONLY SNAPSHOT of shop_next/rebuild_hull_h1h5_v4.py (AEB-34 owns the original). Paths redirected; main() not used.
#!/usr/bin/env python3
"""H1–H5 + both hatch lids, Hyper PLA fit export (v4).

Parametric: set HYPER=False for the LW-PLA 1.0 mm / 3.3-4.3 socket export.
Does not overwrite official exports_semi/step or exports_semi/stl.
"""
from __future__ import annotations
import json, math, os, sys, time
import numpy as np

SRC = '<repo>/cad/snoopy_1to40_printed/src'
ROOT = os.path.abspath(os.path.join(SRC, '..'))
PRINT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'hull_v4_asm')
SHOP = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'hull_v4_asm')
os.makedirs(PRINT_DIR, exist_ok=True)
sys.path.insert(0, SRC)
os.chdir(SRC)

import cadquery as cq
from cadquery import Vector as V
import geom40 as G
import build40 as B
from cadlib import cyl, sphere, fuse_all, loft, bx, wire3, largest_solid, section_wire_xy
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.ShapeFix import ShapeFix_Shape
from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain

# -------------------- parameters (one-flag LW export) --------------------
HYPER = True
T_SKIN = 1.2 if HYPER else 1.0
LAND_THICK = 2.0
SOCK_D = {'P3': 3.4 if HYPER else 3.3, 'P4': 4.4 if HYPER else 4.3}
LEAD_IN = 0.5   # 45 deg chamfer depth at the joint face
VARIANT = 'v4'

T0 = time.time()
def log(*a):
    print(f'[{time.time()-T0:6.1f}s]', *a, flush=True)


def fix_solid(sh):
    sf = ShapeFix_Shape(sh.wrapped)
    sf.Perform()
    uni = ShapeUpgrade_UnifySameDomain(sf.Shape(), True, True, True)
    uni.Build()
    out = cq.Shape.cast(uni.Shape())
    try:
        out = out.clean()
    except Exception:
        pass
    sols = out.Solids() if hasattr(out, 'Solids') else []
    if not sols:
        return out
    if len(sols) == 1:
        return sols[0]
    return fuse_all(sols)


def fuse_solids(sh):
    sols = sh.Solids() if hasattr(sh, 'Solids') else []
    if not sols:
        return sh
    if len(sols) == 1:
        return sols[0]
    log(f'  fusing {len(sols)} solids')
    return fuse_all(sols)


def land_ring_fixed(xj, sgn):
    """>= 2 mm land at the glue face, 45° blend into the 1.2 mm skin.
    No blunt downward end-face (that became a 500+ mm² roof in print) and
    no knife edge."""
    aft = xj > G.X_STEP + 1e-6 or (abs(xj - G.X_STEP) < 1e-6 and sgn > 0)
    xa = xj
    xb = xj + sgn * 7.0
    # 45° blend length from LAND_THICK down to T_SKIN
    run = max(LAND_THICK - T_SKIN, 0.8)  # ~0.8 mm at 1.2 skin
    xmid = xb - sgn * run
    o = loft([B.hull_wire(xa, 0.5, aft), B.hull_wire(xb, 0.5, aft)], True)
    i = loft([
        B.hull_wire(xa, 0.5 + 6.0, aft),
        B.hull_wire(xmid, 0.5 + LAND_THICK, aft),
        B.hull_wire(xb, T_SKIN, aft),
    ], True)
    return o.cut(i)


def edf_ducts_fixed():
    k = B.F / 1.5
    RO, RI = 17.4, 16.2
    outs, ins = [], []
    for s in (1, -1):
        y = s * 19.0 * k
        zf = 75.0 * k
        pin = np.array((95.0 * k, s * 16.0 * k, 125.0 * k), float)
        f0 = np.array((140.0 * k, y, zf), float)
        f1 = np.array((182.0 * k, y, zf), float)
        pex = np.array((232.0 * k, s * 56.0 * k, zf - 12.0 * k), float)
        for a, b in ((pin, f0), (f0, f1), (f1, pex)):
            d = b - a
            n = np.linalg.norm(d)
            u = d / n
            outs.append(cyl(a - 6 * u, b + 6 * u, RO))
            ins.append(cyl(a - 8 * u, b + 10 * u, RI))
        # 1.2 mm hotend lip so the exit doesn't knife-edge
        outs.append(cyl(pex - 8 * (pex - f1) / np.linalg.norm(pex - f1),
                        pex + 8 * (pex - f1) / np.linalg.norm(pex - f1), RO + 0.2))
    return fuse_all(outs), fuse_all(ins)


def deck_fairings():
    k = B.F / 1.5
    bits = []
    for s in (1, -1):
        for x in (140.0 * k, 182.0 * k):
            y = s * 19.0 * k
            zd = G.deck_z(x)
            cap = sphere((x, y, zd + 2.0), 10.0).intersect(
                bx(x - 12, x + 12, y - 12, y + 12, zd - 0.2, zd + 20))
            bits.append(cap)
    return fuse_all(bits)


def deck_patch(outer, void, x0=118.0, x1=240.0, below=2.5):
    zs = [G.deck_z(x) for x in np.linspace(x0, x1, 12)]
    zlo = min(zs) - below
    skin = outer.cut(void)
    return skin.intersect(bx(x0, x1, -80, 80, zlo, 400))


def chevron_pts(hx0, hx1, hw, inset=0.0):
    a = hx0 + inset
    b = hx1 - inset
    w = hw - inset
    if w < 2.0 or (b - a) < 2 * w + 4:
        raise ValueError(f'chevron too tight: length={b-a:.1f} hw={w:.1f}')
    return [(a, 0.0), (a + w, w), (b - w, w), (b, 0.0), (b - w, -w), (a + w, -w)]


def prism_xy(pts_xy, z0, z1):
    face = cq.Face.makeFromWires(wire3([(x, y, z0) for x, y in pts_xy]))
    return cq.Solid.extrudeLinear(face, V(0, 0, z1 - z0))


def lead_in_cut(p, sgn, kind):
    """0.5 mm 45° lead-in plus the socket bore, at the joint face."""
    d = SOCK_D[kind]
    axis = np.array((sgn, 0.0, 0.0))
    p = np.array(p, float)
    sock = cyl(p - axis * 1.0, p + axis * (B.PINS[kind]['L'] / 2 + 0.5), d / 2)
    # cone: face radius d/2+0.5, tapering to d/2 over LEAD_IN
    cone = cq.Solid.makeCone(d / 2 + LEAD_IN, d / 2, LEAD_IN, V(*p), V(*axis))
    return sock.fuse(cone)


def add_lands_and_pins(sh, outer, x0, x1, skip=()):
    def vol(s):
        try:
            return float(s.Volume())
        except Exception:
            return 0.0
    v0 = vol(sh)
    for xj, sgn in ((x0, 1), (x1, -1)):
        if xj in skip or xj in (0.0, G.HULL_LEN):
            continue
        sh = fix_solid(sh.fuse(land_ring_fixed(xj, sgn).intersect(outer)))
        for p, kind in B.hull_pin_pts(xj):
            b, _old = B.boss_socket(p, (sgn, 0, 0), SOCK_D[kind],
                                    B.PINS[kind]['L'] / 2 + 0.5, outer)
            sh = fix_solid(sh.fuse(b))
            v_before = vol(sh)
            sh = sh.cut(lead_in_cut(p, sgn, kind))
            v_after = vol(sh)
            if v_after < 0.5 * v_before or v_after < 0.4 * v0:
                raise RuntimeError(
                    f'pin cut {kind} at x={xj} collapsed volume '
                    f'{v_before/1000:.1f} -> {v_after/1000:.1f} cm3')
            sh = fix_solid(sh)
    return sh


def tip_45(sh, void, x_solid=12.0):
    """45° inner roof at the H1a tip so the last layers don't bridge a flat cap."""
    # cut the existing void back: a cone from x=0 with 45° (radius grows 1:1 with x)
    # Remove cavity in x < x_solid by cutting nothing extra; instead fuse a
    # solid cone-plug into the cavity at the tip.
    # Cone apex near x=0, opens aft at 45°.
    zc, yc = 55.0, 0.0  # mid-ish of the nose section
    # A cone along +X, r = 0 at x=2, r = x_solid-2 at x=x_solid (45°)
    h = x_solid - 2.0
    cone = cq.Solid.makeCone(0.2, h, h, V(2.0, yc, zc), V(1, 0, 0))
    return sh.fuse(cone.intersect(void))


def add_edf(sh, outer, void):
    edf_o, edf_i = edf_ducts_fixed()
    sh = fix_solid(sh.fuse(edf_o.intersect(outer)).cut(edf_i))
    log(f'    after channels V={sh.Volume()/1000:.1f} cm3')
    patch = deck_patch(outer, void)
    sh = fix_solid(fuse_solids(sh.fuse(patch)))
    log(f'    after deck patch V={sh.Volume()/1000:.1f} cm3')
    fair = deck_fairings()
    blister = fair.cut(bx(-10, 118, -80, 80, -100, 400))
    zlo_b = min(G.deck_z(140.0), G.deck_z(182.0)) - 1.0
    blister = blister.cut(void).intersect(bx(118, 240, -80, 80, zlo_b, 400))
    sh = fix_solid(sh.fuse(blister))
    log(f'    after blisters V={sh.Volume()/1000:.1f} cm3')
    xc = 205.0 * B.F / 1.5
    zd = G.deck_z(xc)
    # chamfer the saddle's aft and fwd faces at 45° (print X is assembly X)
    # by making the saddle a hex extrusion in X... keep the box but chamfer
    # via two 45° wedge cuts on the downward (fwd) face at x=xc-22.
    sad = bx(xc - 22, xc + 22, -16, 16, zd - 3, zd + 4).cut(
        bx(xc - 20, xc + 20, -14, 14, zd + 1.0, zd + 10))
    # 45° undercut on the fwd face (normal -X, a downward roof when printed aft-up)
    # wedge: remove material inboard of a 45° plane from the fwd lower/inner edge
    # Simple: taper the saddle 4 mm at each X end with a box cut is insufficient.
    # Cut a triangular prism along Y at each end.
    for end, sgn in ((xc - 22, 1), (xc + 22, -1)):
        # prism in Y, triangle in XZ? actually we need triangle in X-print = X-assy vs Z? 
        # Downward face is YZ at x=end. Chamfer in the X direction over 4 mm (height of saddle ~7).
        # Cut box that takes the outer 4 mm of X and the 'bottom' in print = toward mid.
        pass
    sh = fix_solid(sh.fuse(sad.cut(void)))
    return sh


def add_hatch(sh, outer, void, H, kind, lids):
    hx0, hx1 = H['x']
    hw = H['hw']
    zc = min(G.deck_z(hx0), G.deck_z(hx1)) - 4.0
    cut = prism_xy(chevron_pts(hx0, hx1, hw, 0.0), zc, 400)
    frame_o = prism_xy(chevron_pts(hx0, hx1, hw, -3.0), zc - 2.0, zc)
    frame_i = prism_xy(chevron_pts(hx0, hx1, hw, 2.5), zc - 3.0, zc + 1.0)
    frame = frame_o.cut(frame_i)
    # lid: flat gasket plate on the inner lip (bed face), curved skin above it
    gasket = prism_xy(chevron_pts(hx0, hx1, hw, 0.25), zc, zc + 1.4)
    skin = outer.intersect(cut).cut(void).intersect(bx(hx0 - 1, hx1 + 1, -80, 80, zc + 1.2, 400))
    rim_o = prism_xy(chevron_pts(hx0, hx1, hw, 0.25), zc, zc + 400)
    rim_i = prism_xy(chevron_pts(hx0, hx1, hw, 1.25), zc - 1, 401)
    rim = rim_o.cut(rim_i).intersect(outer)
    lid = gasket.fuse(skin).fuse(rim)
    if kind == 'B':
        for xc in (hx0 + 0.32 * (hx1 - hx0), hx0 + 0.68 * (hx1 - hx0)):
            lid = lid.cut(cyl((xc, 0, zc - 1), (xc, 0, 400), 2.6))
        name = 'LID_battery_hatch'
    else:
        tab = bx(hx1 - 1, hx1 + 6, -8, 8, zc - 1.0, zc + 1.4)
        lid = lid.fuse(tab).cut(cyl((hx0 + 12, 0, zc - 1), (hx0 + 12, 0, 400), 2.6))
        name = 'LID_servo_hatch'
    lids[name] = largest_solid(fuse_solids(lid).clean())
    log(f'    {name} V={lids[name].Volume()/1000:.1f} cm3')
    sh = sh.cut(cut).fuse(frame.intersect(outer))
    return sh


def add_stub_features(sh, outer, void, x0, x1, upv):
    """Wing stub, spar sleeve (already teardrop in official), keys, torque-rod bosses."""
    if not (x1 > G.X_WLE + 1 and x0 < G.X_WLE + G.CR):
        return sh
    stub_o = B.wloft_full(-B.Y_ROOT, B.Y_ROOT)
    stub_i = B.wloft_full(-B.Y_ROOT + T_SKIN, B.Y_ROOT - T_SKIN, T_SKIN)
    clip = bx(x0, x1, -300, 300, -100, 400)
    # the hull outer/void were already built from the hull loft only; fuse stub
    # into the existing solid via intersect with expanded outer
    outer_s = outer.fuse(stub_o.intersect(clip))
    sh = sh.fuse(stub_o.intersect(clip).cut(stub_i))
    p0 = B.spar_pt(B.Y_ROOT)
    xs, zs = p0[0], p0[2]
    if x0 < xs < x1:
        sl = B.teardrop_cyl((xs, -B.Y_ROOT, zs), (xs, B.Y_ROOT, zs),
                            B.SPAR['bore'] / 2 + T_SKIN + 0.2, upv)
        sh = sh.fuse(sl.intersect(outer_s)).cut(
            B.teardrop_cyl((xs, -B.Y_ROOT - 2, zs), (xs, B.Y_ROOT + 2, zs),
                           B.SPAR['bore'] / 2, upv))
        c = G.chord_at(B.Y_ROOT)
        xk = G.xle_at(B.Y_ROOT) + 0.62 * c
        lo, hi = B.af_thick_at(c, 0.62)
        zk = 0.5 * (lo + hi)
        for s in (1, -1):
            ya, yb = sorted((s * (B.Y_ROOT - 22), s * B.Y_ROOT))
            pocket_w = bx(xk - 10.2, xk + 10.2, ya, yb, zk - 5.2, zk + 5.2)
            gus = cq.Solid.extrudeLinear(cq.Face.makeFromWires(wire3([
                (xk - 10.2, s * (B.Y_ROOT - 22), zk - 5.2),
                (xk - 10.2, s * B.Y_ROOT, zk - 5.2),
                (xk - 32.2, s * B.Y_ROOT, zk - 5.2)])), V(0, 0, 10.4))
            gus = gus.cut(cq.Solid.extrudeLinear(cq.Face.makeFromWires(wire3([
                (xk - 11.2, s * (B.Y_ROOT - 19.5), zk - 4.2),
                (xk - 11.2, s * (B.Y_ROOT - 1), zk - 4.2),
                (xk - 29.7, s * (B.Y_ROOT - 1), zk - 4.2)])), V(0, 0, 8.4)))
            yv0, yv1 = sorted((s * (B.Y_ROOT - 20.5), s * (B.Y_ROOT + 1)))
            pocket_v = bx(xk - 8.2, xk + 8.2, yv0, yv1, zk - 3.7, zk + 3.7)
            sh = sh.fuse(pocket_w.fuse(gus).intersect(outer_s)).cut(pocket_v)
    hx = B.hinge_x(B.Y_ROOT)
    if x0 < hx < x1:
        for s in (1, -1):
            a0 = B.axis_pt(s * B.Y_ROOT)
            ya = s * (B.Y_ROOT - 12)
            bos = B.teardrop_cyl((a0[0], ya, a0[2]), (a0[0], s * B.Y_ROOT, a0[2]),
                                 B.FLAP_BRASS['bore'] / 2 + 1.4, upv)
            sh = sh.fuse(bos.intersect(outer_s)).cut(
                B.teardrop_cyl((a0[0], s * (B.Y_ROOT + 2), a0[2]),
                               (a0[0], s * (B.Y_ROOT - 14), a0[2]),
                               B.FLAP_BRASS['bore'] / 2, upv))
            for yl in (B.Y_ROOT - 22, B.Y_ROOT - 36):
                zt_ = a0[2] + 4.5
                zb_ = -30.0
                lug = cq.Solid.extrudeLinear(cq.Face.makeFromWires(wire3([
                    (a0[0] - 4 - (zt_ - zb_), s * yl, zb_),
                    (a0[0] + 4, s * yl, zb_),
                    (a0[0] + 4, s * yl, zt_),
                    (a0[0] - 4, s * yl, zt_)])), V(0, s * 3, 0))
                sh = sh.fuse(lug.intersect(outer_s)).cut(
                    B.teardrop_cyl((a0[0], s * (yl - 1), a0[2]),
                                   (a0[0], s * (yl + 4), a0[2]),
                                   B.FLAP_BRASS['bore'] / 2 if yl == B.Y_ROOT - 22 else 1.3,
                                   upv))
    return fix_solid(sh)


def add_servo_shelf(sh, outer, x0, x1):
    if not (x0 < B.HATCH_S['x'][1] and x1 > B.HATCH_S['x'][0]):
        return sh
    hw = B.HATCH_S['hw'] - 2
    shelf = bx(B.HATCH_S['x'][0] + 6, B.HATCH_S['x'][1] - 6, -hw, hw, B.SHELF_Z, B.SHELF_Z + 2.0)
    for xsv in (B.HATCH_S['x'][0] + 22, B.HATCH_S['x'][0] + 50):
        shelf = shelf.cut(bx(xsv - 6.1, xsv + 6.1, -11.8, 11.8, B.SHELF_Z - 1, B.SHELF_Z + 3))
    inner = B.hloft_any(x0, x1, T_SKIN)
    web = fuse_all([
        bx(B.HATCH_S['x'][0] + 6, B.HATCH_S['x'][1] - 6,
           s_ * hw - (2 if s_ > 0 else 0), s_ * hw + (0 if s_ > 0 else 2),
           10, B.SHELF_Z) for s_ in (1, -1)])
    shelf = shelf.fuse(web).intersect(
        inner.fuse(bx(-1e4, 1e4, -1e3, 1e3, B.SHELF_Z - 0.1, B.SHELF_Z + 2.1)).intersect(outer))
    return fix_solid(sh.fuse(shelf))


def add_fin_socket(sh, outer, x0, x1):
    xl, c = B.fin_x(G.FIN['z_root'])
    zd = G.FIN['z_root']
    # only if the root chord overlaps this segment
    if xl + c < x0 or xl > x1:
        return sh
    sock_o = loft([section_wire_xy(B.fin_sec(c, 'main', -1.2), xl, 0, zd - 16),
                   section_wire_xy(B.fin_sec(c, 'main', -1.2), xl, 0, zd + 0.1)], True)
    sock_v = loft([section_wire_xy(B.fin_sec(c, 'main', -0.15), xl, 0, zd - 14),
                   section_wire_xy(B.fin_sec(c, 'main', -0.15), xl, 0, zd + 5)], True)
    clip = bx(x0, x1, -300, 300, -100, 400)
    # keep a 1.2 mm wall around the socket: inset the void slightly more if needed
    # by intersecting the socket with this segment
    sh = sh.fuse(sock_o.intersect(outer).intersect(clip)).cut(sock_v.intersect(clip))
    return fix_solid(sh)


def rotation_mapping(up):
    up = np.asarray(up, float)
    up = up / np.linalg.norm(up)
    target = np.array([0.0, 0.0, 1.0])
    v = np.cross(up, target)
    c = float(np.dot(up, target))
    if np.linalg.norm(v) < 1e-12:
        if c > 0:
            return np.eye(3), np.array([1.0, 0.0, 0.0]), 0.0
        axis = np.array([1.0, 0.0, 0.0]) if abs(up[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
        axis = axis - np.dot(axis, up) * up
        axis = axis / np.linalg.norm(axis)
        return 2 * np.outer(axis, axis) - np.eye(3), axis, 180.0
    s = np.linalg.norm(v)
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    R = np.eye(3) + vx + vx @ vx * ((1 - c) / (s ** 2))
    angle = math.degrees(math.atan2(s, c))
    return R, v / s, angle


def orient_shape(sh, up):
    R, axis, angle = rotation_mapping(up)
    if abs(angle) > 1e-9:
        sh = sh.rotate((0, 0, 0), tuple(axis), angle)
    bb = sh.BoundingBox()
    sh = sh.translate((-(bb.xmin + bb.xmax) / 2.0,
                       -(bb.ymin + bb.ymax) / 2.0,
                       -bb.zmin))
    return sh


def export_oriented(sh, up, path, lin=0.02, ang=0.08):
    sh = fix_solid(sh)
    vol = float(sh.Volume())
    valid = bool(BRepCheck_Analyzer(sh.wrapped).IsValid())
    nsol = len(sh.Solids())
    sh = orient_shape(sh, up)
    cq.exporters.export(cq.Workplane().add(sh), path, exportType='STL',
                        tolerance=lin, angularTolerance=ang)
    return sh, vol, valid, nsol


def clean_mesh(path):
    import trimesh, scipy.sparse as sp
    from scipy.sparse.csgraph import connected_components
    m = trimesh.load(path, force='mesh', process=False)
    m.merge_vertices()
    adj = m.face_adjacency
    N = len(m.faces)
    if N == 0:
        return m
    if len(adj):
        A = sp.coo_matrix((np.ones(len(adj)), (adj[:, 0], adj[:, 1])), shape=(N, N))
        A = A + A.T
        n, labels = connected_components(A, directed=False)
        keep = np.where(labels == np.argmax(np.bincount(labels)))[0]
        if len(keep) < N:
            log(f'  dropped {N-len(keep)} sliver faces from {os.path.basename(path)}')
            m = m.submesh([keep], append=True, repair=False)
            m.merge_vertices()
    c = np.bincount(m.edges_unique_inverse)
    bad = np.where(c != 2)[0]
    if len(bad):
        v = m.vertices.copy()
        collapsed = 0
        for e in bad:
            i, j = m.edges_unique[e]
            if np.linalg.norm(v[j] - v[i]) < 1.2:
                mid = 0.5 * (v[i] + v[j])
                v[i] = v[j] = mid
                collapsed += 1
        if collapsed:
            m = trimesh.Trimesh(v, m.faces, process=False)
            m.merge_vertices()
            keep = np.where(m.area_faces > 1e-8)[0]
            if len(keep) < len(m.faces):
                m = m.submesh([keep], append=True, repair=False)
                m.merge_vertices()
            log(f'  collapsed {collapsed} short non-manifold edges in {os.path.basename(path)}')
    m.export(path)
    return m


# piece table: name, x0, x1, up, flags
PIECES = [
    ('H1a_bow',                 0.0,    80.0,   [-1, 0, 0], dict(nose=True, tip=True)),
    ('H1b_edf_camera',          80.0,   240.0,  [1, 0, 0],  dict(edf=True)),
    ('H2_battery_avionics_bay', 240.0,  456.0,  [1, 0, 0],  dict(hatch_b=True)),
    ('H3a_wing_stub',           456.0,  573.0,  [1, 0, 0],  dict(stub=True)),
    ('H3b_wing_stub',           573.0,  690.0,  [1, 0, 0],  dict(stub=True)),
    ('H4a_servo_bay',           690.0,  805.0,  [1, 0, 0],  dict(stub=True, hatch_s=True, shelf=True)),
    ('H4b_aft',                 805.0,  920.0,  [1, 0, 0],  dict()),
    ('H5a_fin_socket',          920.0,  1090.0, [1, 0, 0],  dict(fin=True)),
    ('H5b_tailcone',            1090.0, 1150.5, [-1, 0, 0], dict(stern=True)),
]


def build_parts():
    parts = {}
    lids = {}
    for nm, x0, x1, up, fl in PIECES:
        log(f'building {nm}  x={x0:.0f}–{x1:.0f}')
        outer = B.hloft_any(x0, x1, 0.0)
        ia = (x0 + 1.5 if fl.get('nose') else x0 - 1.0)
        ib = (x1 - 1.5 if fl.get('stern') else x1 + 1.0)
        void = B.hloft_any(max(ia, 0.6), min(ib, G.HULL_LEN - 0.6), T_SKIN)
        sh = outer.cut(void)
        if fl.get('tip'):
            sh = tip_45(sh, void)
        sh = add_lands_and_pins(sh, outer, x0, x1)
        upv = np.array(up, float)
        if fl.get('edf'):
            sh = add_edf(sh, outer, void)
        if fl.get('stub'):
            sh = add_stub_features(sh, outer, void, x0, x1, upv)
        if fl.get('shelf'):
            sh = add_servo_shelf(sh, outer, x0, x1)
        if fl.get('hatch_b'):
            sh = add_hatch(sh, outer, void, B.HATCH_B, 'B', lids)
        if fl.get('hatch_s'):
            sh = add_hatch(sh, outer, void, B.HATCH_S, 'S', lids)
        if fl.get('fin'):
            sh = add_fin_socket(sh, outer, x0, x1)
        sh = fuse_solids(sh)
        sh = largest_solid(sh.clean())
        bb = sh.BoundingBox()
        vol = sh.Volume() / 1000
        log(f'  {nm} solids={len(sh.Solids())} valid={sh.isValid()} '
            f'V={vol:.1f} cm3  dx={bb.xmax-bb.xmin:.1f}')
        if vol < 5 or (bb.xmax - bb.xmin) < 0.6 * (x1 - x0) - 2:
            raise RuntimeError(f'{nm} failed sanity: V={vol:.1f} dx={bb.xmax-bb.xmin:.1f}')
        parts[nm] = (sh, up, x0, x1)
    for ln, lid in lids.items():
        # gasket / inner lip down
        parts[ln] = (lid, [0, 0, 1], None, None)
    return parts


def stl_name(nm, up):
    if nm.startswith('LID_battery'):
        return os.path.join(PRINT_DIR, f'snoopy_1to40_LID_battery_hatch_PRINT_gasket-down_centered_{VARIANT}.stl')
    if nm.startswith('LID_servo'):
        return os.path.join(PRINT_DIR, f'snoopy_1to40_LID_servo_hatch_PRINT_gasket-down_centered_{VARIANT}.stl')
    tag = 'nose-up' if list(up) == [-1, 0, 0] else 'fwd-joint-down' if up[0] > 0 else 'aft-cap-down'
    return os.path.join(PRINT_DIR, f'snoopy_1to40_{nm}_PRINT_{tag}_centered_{VARIANT}.stl')


def main():
    parts = build_parts()
    report = {}
    import trimesh
    for nm, (sh, up, x0, x1) in parts.items():
        path = stl_name(nm, up)
        log(f'export {nm}')
        lin, ang = (0.01, 0.05) if nm.startswith('LID') else (0.02, 0.08)
        _, vol, valid, nsol = export_oriented(sh, up, path, lin, ang)
        log(f'  wrote {path}  ({os.path.getsize(path)} bytes)  stepV={vol:.1f} valid={valid} sols={nsol}')
        mesh = clean_mesh(path)
        c = np.bincount(mesh.edges_unique_inverse)
        valence = {int(i): int(v) for i, v in zip(*np.unique(c, return_counts=True))}
        mvol = float(mesh.volume) if mesh.is_volume else None
        log(f'  mesh faces={len(mesh.faces)} wt={mesh.is_watertight} vol={mvol} valence={valence}')
        c0 = sh.Center()
        report[nm] = dict(
            stl=path, up=list(up), x0=x0, x1=x1,
            step_volume_mm3=vol, step_valid=valid, n_solids=nsol,
            faces=int(len(mesh.faces)), watertight=bool(mesh.is_watertight),
            extents=mesh.extents.tolist(), valence=valence,
            volume_cm3=round((mvol if mvol else vol) / 1000, 2),
            hyper_pla_g=round((mvol if mvol else vol) / 1000 * 1.24, 1),
            lwpla_g=round((mvol if mvol else vol) / 1000 * 0.62, 1),
            centroid_assy=[c0.x, c0.y, c0.z],
            skin_mm=T_SKIN, sock_d=SOCK_D, hyper=HYPER,
        )
    json.dump(report, open(os.path.join(SHOP, 'hull_h1h5_v4_export.json'), 'w'), indent=2)
    open(os.path.join(SHOP, 'hull_h1h5_v4_BUILD_DONE'), 'w').write('ok\n')
    print('BUILD DONE')
    for n, r in report.items():
        print(n, 'V', r['volume_cm3'], 'cm3  Hyper', r['hyper_pla_g'], 'g  LW', r['lwpla_g'], 'g  ',
              'H', round(r['extents'][2], 1), 'wt', r['watertight'])


if __name__ == '__main__':
    main()
