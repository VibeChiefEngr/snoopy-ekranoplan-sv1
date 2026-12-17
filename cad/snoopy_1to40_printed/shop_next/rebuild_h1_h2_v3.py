#!/usr/bin/env python3
"""H1/H2/lid manufacturability rebuild (v3).

Fixes:
  * Close the H1 deck where the EDF cut severed it (deck patch + fuse-all
    before largest_solid; modest A-90-style fairing blisters over the fans).
  * 45-degree chevron ends on the H2 battery hatch (and matching lid).
  * 1.2 mm hull skins (3 x 0.4 mm lines) for Hyper PLA fit prints.
  * Joint lands taper to 2.0 mm, not a knife edge.
  * Split H1 at x=80 (ahead of the intakes) so print heights are 80 mm + 160 mm.
    H2 stays one piece: the hatch spans nearly its full length.
Does not overwrite official exports_semi/step or exports_semi/stl, and does
not rebuild H3–H5.
"""
from __future__ import annotations
import json, math, os, sys, time
import numpy as np

SRC = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src'))
ROOT = os.path.abspath(os.path.join(SRC, '..'))
PRINT_DIR = os.path.join(ROOT, 'exports_semi', 'stl_print')
SHOP = os.path.abspath(os.path.dirname(__file__))
os.makedirs(PRINT_DIR, exist_ok=True)

sys.path.insert(0, SRC)
os.chdir(SRC)

import cadquery as cq
from cadquery import Vector as V
import geom40 as G
import build40 as B
from cadlib import cyl, sphere, fuse_all, loft, bx, wire3, largest_solid
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.ShapeFix import ShapeFix_Shape
from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain

T0 = time.time()
def log(*a):
    print(f'[{time.time()-T0:6.1f}s]', *a, flush=True)

T_SKIN = 1.2          # Hyper PLA fit: 3 x 0.4 mm lines
LAND_END = 2.0        # min land thickness at the inboard chamfer
H1_SPLIT = 80.0       # ahead of EDF intakes (~x 94)
SKIN = T_SKIN


def land_ring_fixed(xj, sgn):
    aft = xj > G.X_STEP + 1e-6 or (abs(xj - G.X_STEP) < 1e-6 and sgn > 0)
    xa, xb = (xj, xj + sgn * 7.0)
    o = loft([B.hull_wire(xa, 0.5, aft), B.hull_wire(xb, 0.5, aft)], True)
    i = loft([B.hull_wire(xa, 6.5, aft), B.hull_wire(xb, 0.5 + LAND_END, aft)], True)
    return o.cut(i)


def edf_ducts_fixed():
    """Same path and 32.4 mm bore; overlapping tubes (no tangent spheres)."""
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
            # overlap joints by 6 mm so the fuse is a solid intersection
            outs.append(cyl(a - 6 * u, b + 6 * u, RO))
            ins.append(cyl(a - 8 * u, b + 10 * u, RI))
    return fuse_all(outs), fuse_all(ins)


def deck_fairings():
    """Small A-90-style blisters over each fan housing (above the deck).
    r=10 mm sphere centred 2 mm above the deck -> ~8 mm external hump,
    clipped below the local deck so the cabin stays empty."""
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
    """Restore the deck SKIN aft of the intakes (never the filled outer,
    which would pour a solid cap into the cabin)."""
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
    return [
        (a, 0.0),
        (a + w, w),
        (b - w, w),
        (b, 0.0),
        (b - w, -w),
        (a + w, -w),
    ]


def prism_xy(pts_xy, z0, z1):
    face = cq.Face.makeFromWires(wire3([(x, y, z0) for x, y in pts_xy]))
    return cq.Solid.extrudeLinear(face, V(0, 0, z1 - z0))


def add_lands_and_pins(sh, outer, x0, x1, skip=()):
    """ShapeFix after each fuse. A raw fuse of the P3 boss into a 2 mm land
    can leave the hull invalid; the following socket cut then wipes the part
    down to a 12 mm joint stub."""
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
            b, so = B.boss_socket(p, (sgn, 0, 0), B.sockd(kind), B.PINS[kind]['L'] / 2 + 0.5, outer)
            sh = fix_solid(sh.fuse(b))
            v_before = vol(sh)
            sh = sh.cut(so)
            v_after = vol(sh)
            if v_after < 0.5 * v_before or v_after < 0.4 * v0:
                raise RuntimeError(
                    f'pin cut {kind} at x={xj} collapsed volume '
                    f'{v_before/1000:.1f} -> {v_after/1000:.1f} cm3')
            sh = fix_solid(sh)
    return sh


def fuse_solids(sh):
    sols = sh.Solids() if hasattr(sh, 'Solids') else []
    if not sols:
        return sh
    if len(sols) == 1:
        return sols[0]
    log(f'  fusing {len(sols)} solids')
    return fuse_all(sols)


def build_parts():
    log('lofting hull skins (1.2 mm)…')
    names_cuts = [
        ('H1a_bow', 0.0, H1_SPLIT, True, False, False),   # nose, no edf, no hatch
        ('H1b_edf_camera', H1_SPLIT, 240.0, False, True, False),
        ('H2_battery_avionics_bay', 240.0, 456.0, False, False, True),
    ]
    edf_o, edf_i = edf_ducts_fixed()
    log('  EDF channels built')
    fair = deck_fairings()
    parts = {}

    for nm, x0, x1, is_nose, do_edf, do_hatch in names_cuts:
        log(f'building {nm}  x={x0:.0f}–{x1:.0f}')
        clip = bx(x0, x1, -300, 300, -100, 400)
        outer = B.hloft_any(x0, x1, 0.0)
        ia = (x0 + 1.5 if is_nose else x0 - 1.0)
        ib = x1 + 1.0
        void = B.hloft_any(max(ia, 0.6), min(ib, G.HULL_LEN - 0.6), T_SKIN)
        sh = outer.cut(void)
        skip = (0.0, G.HULL_LEN)
        sh = add_lands_and_pins(sh, outer, x0, x1, skip=skip)
        if do_edf:
            sh = fix_solid(sh.fuse(edf_o.intersect(outer)).cut(edf_i))
            log(f'    after channels V={sh.Volume()/1000:.1f} cm3')
            # reconnect / restore any severed deck SKIN (not a filled cap)
            patch = deck_patch(outer, void)
            sh = fix_solid(fuse_solids(sh.fuse(patch)))
            log(f'    after deck patch V={sh.Volume()/1000:.1f} cm3')
            # external A-90-style blisters only (cut cabin void, keep above deck)
            blister = fair.cut(bx(-10, 118, -80, 80, -100, 400))
            zlo_b = min(G.deck_z(140.0), G.deck_z(182.0)) - 1.0
            blister = blister.cut(void).intersect(bx(118, 240, -80, 80, zlo_b, 400))
            sh = fix_solid(sh.fuse(blister))
            log(f'    after blisters V={sh.Volume()/1000:.1f} cm3')
            # camera saddle, same place
            xc = 205.0 * B.F / 1.5
            zd = G.deck_z(xc)
            sad = bx(xc - 22, xc + 22, -16, 16, zd - 3, zd + 4).cut(
                bx(xc - 20, xc + 20, -14, 14, zd + 1.0, zd + 10))
            sh = fix_solid(sh.fuse(sad.cut(void)))
        if do_hatch:
            H = B.HATCH_B
            hx0, hx1 = H['x']
            hw = H['hw']
            zc = min(G.deck_z(hx0), G.deck_z(hx1)) - 4.0
            cut = prism_xy(chevron_pts(hx0, hx1, hw, 0.0), zc, 400)
            frame_o = prism_xy(chevron_pts(hx0, hx1, hw, -3.0), zc - 2.0, zc)
            frame_i = prism_xy(chevron_pts(hx0, hx1, hw, 2.5), zc - 3.0, zc + 1.0)
            frame = frame_o.cut(frame_i)
            lid = outer.intersect(cut).cut(void)
            sh = sh.cut(cut).fuse(frame.intersect(outer))
            lid = lid.intersect(prism_xy(chevron_pts(hx0, hx1, hw, 0.25), zc, 400))
            rim_o = prism_xy(chevron_pts(hx0, hx1, hw, 0.25), zc, zc + 400)
            rim_i = prism_xy(chevron_pts(hx0, hx1, hw, 1.25), zc - 1, 401)
            rim = rim_o.cut(rim_i).intersect(outer)
            lid = lid.fuse(rim)
            # cams sit in the straight mid-span, not on the points
            for xc in (hx0 + 0.32 * (hx1 - hx0), hx0 + 0.68 * (hx1 - hx0)):
                lid = lid.cut(cyl((xc, 0, zc - 1), (xc, 0, 400), 2.6))
            lid = largest_solid(fuse_solids(lid).clean())
            parts['LID_battery_hatch'] = lid
            log(f'  lid solids={len(lid.Solids())} V={lid.Volume()/1000:.1f} cm3 valid={lid.isValid()}')
        sh = fuse_solids(sh)
        sh = largest_solid(sh.clean())
        bb = sh.BoundingBox()
        dx, dz = bb.xmax - bb.xmin, bb.zmax - bb.zmin
        vol = sh.Volume() / 1000
        log(f'  {nm} solids={len(sh.Solids())} valid={sh.isValid()} V={vol:.1f} cm3  dx={dx:.1f} dz={dz:.1f}')
        # sanity: do not export a stub or a cabin-filled brick
        expect = {
            'H1a_bow': (12, 35, 70, 90),          # vmin,vmax, length span xmin
            'H1b_edf_camera': (50, 125, 150, 170),
            'H2_battery_avionics_bay': (70, 140, 200, 230),
        }
        if nm in expect:
            vmin, vmax, dmin, dmax = expect[nm]
            span = dx  # assembly X is the segment length
            if not (vmin <= vol <= vmax and dmin <= span <= dmax):
                raise RuntimeError(
                    f'{nm} failed sanity: V={vol:.1f} cm3 (want {vmin}-{vmax}), '
                    f'x-span={span:.1f} mm (want {dmin}-{dmax})')
        parts[nm] = sh
    return parts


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
    return fuse_solids(out)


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
    # collapse short non-manifold edges (typical 0.5 mm land tessellation slivers)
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


# -------------------- validation / plots (imported after build) --------------------
def main():
    parts = build_parts()
    jobs = [
        ('H1a_bow', parts['H1a_bow'], [-1, 0, 0],
         os.path.join(PRINT_DIR, 'snoopy_1to40_H1a_bow_PRINT_nose-up_centered_v3.stl'),
         'H1a bow  x0–80  nose up, joint at x=80 on the bed'),
        ('H1b_edf_camera', parts['H1b_edf_camera'], [1, 0, 0],
         os.path.join(PRINT_DIR, 'snoopy_1to40_H1b_edf_PRINT_fwd-joint-down_centered_v3.stl'),
         'H1b EDF/camera  x80–240  fwd joint (H1a mate) on the bed'),
        ('H2_battery_avionics_bay', parts['H2_battery_avionics_bay'], [1, 0, 0],
         os.path.join(PRINT_DIR, 'snoopy_1to40_H2_battery_PRINT_fwd-joint-down_centered_v3.stl'),
         'H2 battery bay  x240–456  fwd joint (H1 mate) on the bed, chevron hatch'),
        ('LID_battery_hatch', parts['LID_battery_hatch'], [0, 0, -1],
         os.path.join(PRINT_DIR, 'snoopy_1to40_LID_battery_hatch_PRINT_outer-down_centered_ver2.stl'),
         'H2 battery lid  chevron outline, outer skin on the bed'),
    ]
    report = {}
    meshes = {}
    for name, sh, up, path, title in jobs:
        log(f'export {name}')
        lin, ang = (0.01, 0.05) if 'LID' in name else (0.02, 0.08)
        _, vol, valid, nsol = export_oriented(sh, up, path, lin, ang)
        log(f'  wrote {path}  ({os.path.getsize(path)} bytes)  stepV={vol:.1f} valid={valid} sols={nsol}')
        mesh = clean_mesh(path)
        c = np.bincount(mesh.edges_unique_inverse)
        valence = {int(i): int(v) for i, v in zip(*np.unique(c, return_counts=True))}
        log(f'  mesh faces={len(mesh.faces)} wt={mesh.is_watertight} vol={float(mesh.volume) if mesh.is_volume else None} valence={valence}')
        report[name] = dict(
            stl=path, title=title, up=up,
            step_volume_mm3=vol, step_valid=valid, n_solids=nsol,
            faces=int(len(mesh.faces)), verts=int(len(mesh.vertices)),
            watertight=bool(mesh.is_watertight),
            stl_volume_mm3=float(mesh.volume) if mesh.is_volume else None,
            extents=mesh.extents.tolist(),
            bbox=mesh.bounds.tolist(),
            valence=valence,
            volume_cm3=round((float(mesh.volume) if mesh.is_volume else vol) / 1000, 2),
            hyper_pla_g=round((float(mesh.volume) if mesh.is_volume else vol) / 1000 * 1.24, 1),
            lwpla_g=round((float(mesh.volume) if mesh.is_volume else vol) / 1000 * 0.62, 1),
            centroid_print=mesh.center_mass.tolist() if mesh.is_volume else None,
        )
        # assembly-frame centroid from the un-oriented solid
        c0 = sh.Center()
        report[name]['centroid_assy'] = [c0.x, c0.y, c0.z]
        meshes[name] = mesh

    # centroid of each part in assembly is already on the raw solid
    json.dump(report, open(os.path.join(SHOP, 'h1h2_v3_export.json'), 'w'), indent=2)
    log('wrote export json')
    # leave validation to a second phase in this process:
    return report, meshes, parts


if __name__ == '__main__':
    report, meshes, parts = main()
    # stash meshes as stl already written; write a pickle-less marker
    open(os.path.join(SHOP, 'h1h2_v3_BUILD_DONE'), 'w').write('ok\n')
    print('BUILD DONE')
    for n, r in report.items():
        print(n, 'V', r['volume_cm3'], 'cm3  Hyper', r['hyper_pla_g'], 'g  LW', r['lwpla_g'], 'g  ',
              'extents', [round(x,1) for x in r['extents']], 'wt', r['watertight'])
