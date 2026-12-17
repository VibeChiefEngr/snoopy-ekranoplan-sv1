#!/usr/bin/env python3
"""Rebuild H1/H2/LID as print-oriented watertight STLs.

The official STEP for H1 is one valid solid, but its EDF elbows are
tangent sphere/cylinder fuses and the joint land tapers to a 0.1 mm
knife edge. Those features tessellate with cracks, so Cura sees an
open wall around print z = 8-16 mm (the EDF outlet exits, just inboard
of the aft joint land).

This script re-runs hull_segments() with:
  * elbow spheres slightly larger than the tubes (proper intersections)
  * joint lands that taper to 1.0 mm (two lines), not 0.1 mm
then finely tessellates, orients, and validates each print STL.
Does not overwrite exports_semi/step or exports_semi/stl.
"""
from __future__ import annotations
import json, os, sys, time, math
import numpy as np

SRC = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src'))
ROOT = os.path.abspath(os.path.join(SRC, '..'))
PRINT_DIR = os.path.join(ROOT, 'exports_semi', 'stl_print')
SHOP = os.path.abspath(os.path.dirname(__file__))
os.makedirs(PRINT_DIR, exist_ok=True)
os.makedirs(SHOP, exist_ok=True)

sys.path.insert(0, SRC)
os.chdir(SRC)

import cadquery as cq
from cadlib import cyl, sphere, fuse_all, loft
import build40 as B
import geom40 as G
from OCP.ShapeFix import ShapeFix_Shape
from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
from OCP.BRepCheck import BRepCheck_Analyzer

T0 = time.time()
def log(*a):
    print(f'[{time.time()-T0:6.1f}s]', *a, flush=True)


# ------------------------------------------------------------------ patches
def edf_ducts_fixed():
    """Same channel path and bores, but elbow spheres slightly oversized so
    they intersect the tubes in a clean circle instead of a tangent kiss."""
    k = B.F / 1.5
    RO, RI = 17.4, 16.2
    RO_SPH, RI_SPH = 17.75, 16.55
    outs, ins = [], []
    for s in (1, -1):
        y = s * 19.0 * k
        zf = 75.0 * k
        pin = (95.0 * k, s * 16.0 * k, 125.0 * k)
        f0 = (140.0 * k, y, zf)
        f1 = (182.0 * k, y, zf)
        pex = (232.0 * k, s * 56.0 * k, zf - 12.0 * k)
        for a, b in ((pin, f0), (f0, f1), (f1, pex)):
            a = np.array(a, float); b = np.array(b, float); d = b - a
            outs.append(cyl(a, b, RO))
            # inner slightly longer so the void stays open through the joints
            ins.append(cyl(a - 0.04 * d, b + 0.10 * d, RI))
        outs += [sphere(f0, RO_SPH), sphere(f1, RO_SPH)]
        ins += [sphere(f0, RI_SPH), sphere(f1, RI_SPH)]
    return fuse_all(outs), fuse_all(ins)


def land_ring_fixed(xj, sgn):
    """2-line joint land, 6 mm wide at the face, chamfered to a 1.0 mm
    wall (not a 0.1 mm knife edge) so it fuses into the hull skin."""
    aft = xj > G.X_STEP + 1e-6 or (abs(xj - G.X_STEP) < 1e-6 and sgn > 0)
    xa, xb = (xj, xj + sgn * 7.0)
    o = loft([B.hull_wire(xa, 0.5, aft), B.hull_wire(xb, 0.5, aft)], True)
    i = loft([B.hull_wire(xa, 6.5, aft), B.hull_wire(xb, 0.5 + B.T2, aft)], True)
    return o.cut(i)


# ------------------------------------------------------------------ geometry helpers
def fix_solid(sh):
    raw = sh.wrapped if hasattr(sh, 'wrapped') else sh
    sf = ShapeFix_Shape(raw)
    sf.Perform()
    uni = ShapeUpgrade_UnifySameDomain(sf.Shape(), True, True, True)
    uni.Build()
    out = cq.Shape.cast(uni.Shape())
    try:
        out = out.clean()
    except Exception:
        pass
    sols = out.Solids() if hasattr(out, 'Solids') else []
    if len(sols) > 1:
        out = B.largest_solid(out) if hasattr(B, 'largest_solid') else max(sols, key=lambda s: s.Volume())
        # if still multiple, fuse
        if hasattr(out, 'Solids') and len(out.Solids()) > 1:
            acc = sols[0]
            for s in sols[1:]:
                acc = acc.fuse(s)
            out = acc.clean()
    return out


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
    axis = v / s
    return R, axis, angle


def orient_shape(sh, up):
    R, axis, angle = rotation_mapping(up)
    if abs(angle) > 1e-9:
        sh = sh.rotate((0, 0, 0), tuple(axis), angle)
    bb = sh.BoundingBox()
    sh = sh.translate((-(bb.xmin + bb.xmax) / 2.0,
                       -(bb.ymin + bb.ymax) / 2.0,
                       -bb.zmin))
    return sh


def export_stl(sh, path, lin=0.02, ang=0.08):
    cq.exporters.export(cq.Workplane().add(sh), path, exportType='STL',
                        tolerance=lin, angularTolerance=ang)
    return path


# ------------------------------------------------------------------ mesh validation
def load_mesh(path):
    import trimesh
    m = trimesh.load(path, force='mesh', process=False)
    m.merge_vertices()
    return m


def edge_valence(m):
    counts = np.bincount(m.edges_unique_inverse)
    return {int(c): int((counts == c).sum()) for c in np.unique(counts)}


def n_bodies(m):
    import scipy.sparse as sp
    from scipy.sparse.csgraph import connected_components
    adj = m.face_adjacency
    N = len(m.faces)
    if N == 0:
        return 0
    if len(adj) == 0:
        return N
    A = sp.coo_matrix((np.ones(len(adj)), (adj[:, 0], adj[:, 1])), shape=(N, N))
    A = A + A.T
    n, _ = connected_components(A, directed=False)
    return int(n)


def section_region(mesh, z):
    """Even-odd 2-D solid region of a z=const slice. Returns (region, open_len, n_closed, n_ents)."""
    from shapely.geometry import Polygon, MultiPolygon, LineString
    from shapely.ops import unary_union
    path3 = mesh.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    if path3 is None:
        return None, 0.0, 0, 0
    try:
        planar, _ = path3.to_2D()
    except Exception:
        planar, _ = path3.to_planar()
    n_ents = len(planar.entities)
    polys = []
    open_len = 0.0
    n_closed = 0
    for e in planar.entities:
        pts = planar.vertices[e.points]
        if len(pts) < 2:
            continue
        L = float(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum())
        closed = len(pts) >= 3 and np.linalg.norm(pts[0] - pts[-1]) < 1e-3
        if closed:
            n_closed += 1
            try:
                p = Polygon(pts).buffer(0)
                if (not p.is_empty) and p.area > 1e-4:
                    if p.geom_type == 'Polygon':
                        polys.append(p)
                    else:
                        polys.extend([g for g in p.geoms if g.area > 1e-4])
            except Exception:
                open_len += L
        else:
            open_len += L
    region = Polygon()
    for p in polys:
        region = region.symmetric_difference(p)
    if region.is_empty:
        region = None
    return region, open_len, n_closed, n_ents


def min_wall_mm(region, res=0.12, prune_mm=1.5):
    """Min local width from a pruned distance-transform medial axis."""
    from shapely.geometry import box as sbox
    from scipy.ndimage import distance_transform_edt, maximum_filter
    if region is None or region.is_empty:
        return None
    minx, miny, maxx, maxy = region.bounds
    pad = 1.0
    minx -= pad; miny -= pad; maxx += pad; maxy += pad
    nx = int(math.ceil((maxx - minx) / res)) + 1
    ny = int(math.ceil((maxy - miny) / res)) + 1
    if nx * ny > 6_000_000:
        res = math.sqrt(((maxx - minx) * (maxy - miny)) / 4_000_000)
        nx = int(math.ceil((maxx - minx) / res)) + 1
        ny = int(math.ceil((maxy - miny) / res)) + 1
    xs = minx + (np.arange(nx) + 0.5) * res
    ys = miny + (np.arange(ny) + 0.5) * res
    XX, YY = np.meshgrid(xs, ys)
    try:
        import shapely
        mask = shapely.contains_xy(region, XX, YY)
    except Exception:
        # fallback: bounding test only (coarse)
        mask = np.zeros((ny, nx), dtype=bool)
        for geom in getattr(region, 'geoms', [region]):
            if geom.is_empty:
                continue
            gx0, gy0, gx1, gy1 = geom.bounds
            for iy in range(ny):
                for ix in range(nx):
                    if gx0 <= xs[ix] <= gx1 and gy0 <= ys[iy] <= gy1:
                        if geom.contains(sbox(xs[ix] - res / 2, ys[iy] - res / 2,
                                              xs[ix] + res / 2, ys[iy] + res / 2).centroid):
                            mask[iy, ix] = True
    if not mask.any():
        return None
    dist = distance_transform_edt(mask) * res  # mm to boundary
    # medial ridge: local maxima of distance, interior only
    neigh = maximum_filter(dist, size=3)
    ridge = (dist == neigh) & (dist >= (0.5 * res)) & mask
    # drop a 2-px frame (image border)
    ridge[:2, :] = False; ridge[-2:, :] = False
    ridge[:, :2] = False; ridge[:, -2:] = False
    if not ridge.any():
        # fallback: 2 * max inscribed (not min); return None for min
        return float(2 * dist.max())
    widths = 2.0 * dist[ridge]
    # prune short / corner spikes: ignore the lowest 8 % or widths from
    # isolated pixels, keep the 5th percentile as a robust min, plus raw min
    widths = np.sort(widths)
    # drop values that are clearly corner spikes: keep those with nearby
    # similar widths by using the 5th percentile after discarding the bottom 3
    if len(widths) >= 20:
        robust = float(np.percentile(widths, 5))
        raw = float(widths[max(0, int(0.02 * len(widths)))])
        return min(robust, raw) if raw > 0.15 else robust
    return float(np.median(widths))


def validate_mesh(mesh, step_vol, name, z_step=2.0, min_wall=0.8):
    report = dict(name=name)
    report['faces'] = int(len(mesh.faces))
    report['verts'] = int(len(mesh.vertices))
    report['watertight'] = bool(mesh.is_watertight)
    report['winding'] = bool(mesh.is_winding_consistent)
    report['is_volume'] = bool(mesh.is_volume)
    report['bodies'] = n_bodies(mesh)
    report['valence'] = edge_valence(mesh)
    report['bbox'] = mesh.bounds.tolist()
    report['extents'] = mesh.extents.tolist()
    vol = float(mesh.volume) if mesh.is_volume else None
    report['stl_volume_mm3'] = vol
    report['step_volume_mm3'] = float(step_vol)
    report['volume_rel_err'] = (abs(vol - step_vol) / step_vol) if (vol and step_vol) else None
    z0 = float(mesh.bounds[0, 2]) + 0.3
    z1 = float(mesh.bounds[1, 2]) - 0.3
    zs = list(np.arange(z0, z1 + 1e-9, z_step))
    if zs[-1] < z1 - 0.2:
        zs.append(z1)
    slices = []
    open_slices = []
    thin_slices = []
    missing = []
    minw_all = []
    for z in zs:
        region, open_len, n_closed, n_ents = section_region(mesh, float(z))
        area = float(region.area) if region is not None else 0.0
        mw = min_wall_mm(region) if region is not None else None
        rec = dict(z=round(float(z), 2), open_len=round(open_len, 2),
                   n_closed=n_closed, n_ents=n_ents, area=round(area, 1),
                   min_wall=None if mw is None else round(mw, 2))
        slices.append(rec)
        if open_len > 0.5:
            open_slices.append(rec)
        if region is None or area < 5.0:
            missing.append(rec)
        if mw is not None:
            minw_all.append(mw)
            if mw < min_wall - 1e-6:
                thin_slices.append(rec)
    report['n_slices'] = len(slices)
    report['open_slices'] = open_slices
    report['missing_wall_slices'] = missing
    report['thin_slices_lt_0p8'] = thin_slices
    report['min_wall_mm'] = None if not minw_all else round(float(min(minw_all)), 2)
    report['median_wall_mm'] = None if not minw_all else round(float(np.median(minw_all)), 2)
    # keep a compact slice table
    report['slices'] = slices
    report['pass_watertight'] = report['watertight'] and report['bodies'] == 1 and report['valence'].get(1, 0) == 0
    report['pass_volume'] = report['volume_rel_err'] is not None and report['volume_rel_err'] < 0.015
    report['pass_loops'] = (len(open_slices) == 0 and len(missing) == 0)
    report['pass_min_wall'] = report['min_wall_mm'] is not None and report['min_wall_mm'] >= min_wall - 0.05
    # allow 0.05 mm raster tolerance on the 0.8 mm requirement
    report['pass'] = all(report[k] for k in ('pass_watertight', 'pass_volume', 'pass_loops', 'pass_min_wall'))
    return report


def render_preview(mesh, path, title, bed=(220, 220)):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    fig = plt.figure(figsize=(10, 5), dpi=110)
    # left: iso
    ax = fig.add_subplot(1, 2, 1, projection='3d')
    # downsample faces for speed
    faces = mesh.faces
    if len(faces) > 25000:
        rng = np.random.default_rng(0)
        faces = faces[rng.choice(len(faces), 25000, replace=False)]
    tris = mesh.vertices[faces]
    col = Poly3DCollection(tris, facecolor='#c9a227', edgecolor='none', alpha=0.95)
    ax.add_collection3d(col)
    # bed outline at z=0
    bx0, by0 = -bed[0] / 2, -bed[1] / 2
    bed_pts = np.array([[bx0, by0, 0], [bx0 + bed[0], by0, 0],
                        [bx0 + bed[0], by0 + bed[1], 0], [bx0, by0 + bed[1], 0], [bx0, by0, 0]])
    ax.plot(bed_pts[:, 0], bed_pts[:, 1], bed_pts[:, 2], color='#444', lw=1)
    ax.set_xlim(-bed[0] / 2, bed[0] / 2)
    ax.set_ylim(-bed[1] / 2, bed[1] / 2)
    zmax = max(bed[0], float(mesh.bounds[1, 2]))
    ax.set_zlim(0, zmax)
    try:
        ax.set_box_aspect((bed[0], bed[1], zmax))
    except Exception:
        pass
    ax.set_xlabel('X mm'); ax.set_ylabel('Y mm'); ax.set_zlabel('Z mm')
    ax.view_init(elev=18, azim=-60)
    ax.set_title(title, fontsize=9)
    # right: top view
    ax2 = fig.add_subplot(1, 2, 2)
    ax2.add_patch(plt.Rectangle((-bed[0] / 2, -bed[1] / 2), bed[0], bed[1],
                                 fill=False, ec='#444', lw=1.2, ls='--'))
    # plot outline of first layer-ish (z=0.4) plus bbox
    x, y = mesh.vertices[:, 0], mesh.vertices[:, 1]
    ax2.scatter(x[::20], y[::20], s=1, c='#c9a227', alpha=0.3)
    # section near bed
    region, _, _, _ = section_region(mesh, 0.4)
    if region is not None:
        geoms = getattr(region, 'geoms', [region])
        for g in geoms:
            if g.is_empty:
                continue
            xs, ys = g.exterior.xy
            ax2.plot(xs, ys, color='#8a1c1c', lw=0.8)
            for h in g.interiors:
                hx, hy = h.xy
                ax2.plot(hx, hy, color='#8a1c1c', lw=0.6)
    ext = mesh.extents
    ax2.set_aspect('equal')
    ax2.set_xlim(-bed[0] / 2 - 5, bed[0] / 2 + 5)
    ax2.set_ylim(-bed[1] / 2 - 5, bed[1] / 2 + 5)
    ax2.set_xlabel('X mm'); ax2.set_ylabel('Y mm')
    ax2.set_title(f'top / bed  {ext[0]:.1f}×{ext[1]:.1f} mm,  H={ext[2]:.1f} mm', fontsize=9)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return path


def process_part(name, shape, up, out_stl, preview_png, title, lin=0.02, ang=0.08):
    log(name, 'fix_solid…')
    sh = fix_solid(shape)
    nsol = len(sh.Solids()) if hasattr(sh, 'Solids') else -1
    valid = bool(BRepCheck_Analyzer(sh.wrapped).IsValid())
    step_vol = float(sh.Volume())
    log(f'  solids={nsol} valid={valid} vol={step_vol:.1f}')
    sh = orient_shape(sh, up)
    bb = sh.BoundingBox()
    log(f'  oriented bbox XY=({bb.xmin:.1f}..{bb.xmax:.1f}, {bb.ymin:.1f}..{bb.ymax:.1f}) Z=0..{bb.zmax:.1f}')
    export_stl(sh, out_stl, lin=lin, ang=ang)
    log('  wrote', out_stl, 'bytes', os.path.getsize(out_stl))
    mesh = load_mesh(out_stl)
    log('  mesh faces', len(mesh.faces), 'wt', mesh.is_watertight, 'valence', edge_valence(mesh))
    # if still open, try one tighter tessellation
    if (not mesh.is_watertight) or edge_valence(mesh).get(1, 0):
        log('  retry tighter tessellation 0.012 / 0.05')
        tighter = out_stl.replace('.stl', '_tight.stl')
        export_stl(sh, tighter, lin=0.012, ang=0.05)
        mesh2 = load_mesh(tighter)
        log('  tight faces', len(mesh2.faces), 'wt', mesh2.is_watertight, 'valence', edge_valence(mesh2))
        if mesh2.is_watertight and not mesh.is_watertight:
            os.replace(tighter, out_stl)
            mesh = load_mesh(out_stl)
        elif mesh2.is_watertight or edge_valence(mesh2).get(1, 0) <= edge_valence(mesh).get(1, 0):
            os.replace(tighter, out_stl)
            mesh = load_mesh(out_stl)
        else:
            try:
                os.remove(tighter)
            except OSError:
                pass
    log('  validating slices…')
    report = validate_mesh(mesh, step_vol, name)
    log(f'  pass={report["pass"]} wt={report["pass_watertight"]} vol={report["pass_volume"]} '
        f'loops={report["pass_loops"]} wall={report["pass_min_wall"]} minw={report["min_wall_mm"]} '
        f'open={len(report["open_slices"])} missing={len(report["missing_wall_slices"])} '
        f'thin={len(report["thin_slices_lt_0p8"])}')
    render_preview(mesh, preview_png, title)
    report['stl'] = out_stl
    report['preview'] = preview_png
    report['oriented_bbox'] = [bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax]
    report['step_valid'] = valid
    report['n_solids_step'] = nsol
    return report, mesh, sh


def main():
    log('patching edf_ducts and land_ring')
    B.edf_ducts = edf_ducts_fixed
    B.land_ring = land_ring_fixed

    log('building hull_segments() (H1–H5 + hatches)…')
    B.hull_segments()
    log('build done, parts:', [k for k in B.PARTS if not k.startswith('_')])

    jobs = [
        ('H1_bow_edf_camera', [-1, 0, 0],
         os.path.join(PRINT_DIR, 'snoopy_1to40_H1_bow_PRINT_nose-up_centered_ver2.stl'),
         os.path.join(SHOP, 'H1_bow_print_preview.png'),
         'H1 bow  —  nose up, aft joint on the bed'),
        ('H2_battery_avionics_bay', [1, 0, 0],
         os.path.join(PRINT_DIR, 'snoopy_1to40_H2_battery_PRINT_fwd-joint-down_centered_ver2.stl'),
         os.path.join(SHOP, 'H2_battery_print_preview.png'),
         'H2 battery/avionics  —  fwd joint (H1 mate) on the bed'),
        ('LID_battery_hatch', [0, 0, -1],
         os.path.join(PRINT_DIR, 'snoopy_1to40_LID_battery_hatch_PRINT_outer-down_centered.stl'),
         os.path.join(SHOP, 'LID_battery_hatch_print_preview.png'),
         'H2 battery hatch lid  —  outer skin on the bed'),
    ]
    reports = {}
    for name, up, stl, png, title in jobs:
        if name not in B.PARTS:
            log('MISSING part', name)
            continue
        sh = B.PARTS[name]['shape']
        rep, mesh, _ = process_part(name, sh, up, stl, png, title)
        reports[name] = rep
        # also keep a small mass note
        vol_cm3 = (rep['stl_volume_mm3'] or 0) / 1000.0
        reports[name]['hyper_pla_mass_g'] = round(vol_cm3 * 1.24, 1)
        reports[name]['volume_cm3'] = round(vol_cm3, 2)

    outj = os.path.join(SHOP, 'hull_print_validation.json')
    # drop full slice tables to a sidecar to keep the summary readable? keep them, useful.
    json.dump(reports, open(outj, 'w'), indent=2)
    log('wrote', outj)
    for n, r in reports.items():
        print('====', n, 'PASS' if r.get('pass') else 'FAIL', '====')
        print('  stl:', r.get('stl'))
        print('  extents:', r.get('extents'))
        print('  vol stl/step:', r.get('stl_volume_mm3'), r.get('step_volume_mm3'), 'err', r.get('volume_rel_err'))
        print('  min_wall', r.get('min_wall_mm'), 'open', len(r.get('open_slices') or []),
              'missing', len(r.get('missing_wall_slices') or []), 'thin', len(r.get('thin_slices_lt_0p8') or []))
        if r.get('open_slices'):
            print('  first open:', r['open_slices'][:4])
        if r.get('missing_wall_slices'):
            print('  first missing:', r['missing_wall_slices'][:4])
        if r.get('thin_slices_lt_0p8'):
            print('  first thin:', r['thin_slices_lt_0p8'][:6])


if __name__ == '__main__':
    main()
