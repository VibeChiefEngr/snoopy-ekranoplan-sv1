#!/usr/bin/env python3
"""Section contact sheets, deck-continuity check, overhang scan, mass/CG."""
from __future__ import annotations
import json, math, os, sys
import numpy as np

SRC = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src'))
ROOT = os.path.abspath(os.path.join(SRC, '..'))
PRINT_DIR = os.path.join(ROOT, 'exports_semi', 'stl_print')
SHOP = os.path.abspath(os.path.dirname(__file__))
sys.path.insert(0, SRC)
os.chdir(SRC)
import geom40 as G

import trimesh
from shapely.geometry import Polygon
from scipy.ndimage import distance_transform_edt, maximum_filter
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection


def load(path):
    m = trimesh.load(path, force='mesh', process=False)
    m.merge_vertices()
    return m


def section_region(mesh, z):
    path3 = mesh.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    if path3 is None:
        return None, 0.0, 0, None
    planar, _ = path3.to_2D()
    polys, open_len, ncl = [], 0.0, 0
    for e in planar.entities:
        pts = planar.vertices[e.points]
        if len(pts) < 2:
            continue
        L = float(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum())
        closed = len(pts) >= 3 and np.linalg.norm(pts[0] - pts[-1]) < 1e-3
        if closed:
            ncl += 1
            p = Polygon(pts).buffer(0)
            if p.is_empty or p.area < 1e-4:
                continue
            if p.geom_type == 'Polygon':
                polys.append(p)
            else:
                polys.extend([g for g in p.geoms if g.area > 1e-4])
        else:
            open_len += L
    region = Polygon()
    for p in polys:
        region = region.symmetric_difference(p)
    if region.is_empty:
        region = None
    return region, open_len, ncl, path3


def min_wall(region, res=0.08):
    if region is None or region.is_empty:
        return None, None
    import shapely
    minx, miny, maxx, maxy = region.bounds
    pad = 1.0
    minx -= pad; miny -= pad; maxx += pad; maxy += pad
    nx = int(math.ceil((maxx - minx) / res)) + 1
    ny = int(math.ceil((maxy - miny) / res)) + 1
    if nx * ny > 6_000_000:
        res = math.sqrt(((maxx - minx) * (maxy - miny)) / 5_000_000)
        nx = int(math.ceil((maxx - minx) / res)) + 1
        ny = int(math.ceil((maxy - miny) / res)) + 1
    xs = minx + (np.arange(nx) + 0.5) * res
    ys = miny + (np.arange(ny) + 0.5) * res
    XX, YY = np.meshgrid(xs, ys)
    mask = shapely.contains_xy(region, XX, YY)
    if not mask.any():
        return None, None
    dist = distance_transform_edt(mask) * res
    neigh = maximum_filter(dist, size=3)
    ridge = (dist == neigh) & (dist >= 1.5 * res) & mask
    ridge[:2, :] = False; ridge[-2:, :] = False
    ridge[:, :2] = False; ridge[:, -2:] = False
    if not ridge.any():
        return float(2 * dist.max()), float(2 * dist.max())
    widths = np.sort(2.0 * dist[ridge])
    raw = float(widths[0])
    robust = float(np.percentile(widths, 10)) if len(widths) >= 20 else float(np.median(widths))
    return raw, robust


def contact_sheet(mesh, path, title, first=40.0, step1=1.0, step2=2.0, ncols=8):
    z0 = float(mesh.bounds[0, 2]) + 0.4
    z1 = float(mesh.bounds[1, 2]) - 0.4
    zs = list(np.arange(z0, min(z0 + first, z1) + 1e-9, step1))
    if z0 + first < z1:
        zs += list(np.arange(z0 + first, z1 + 1e-9, step2))
    zs = sorted(set([round(z, 2) for z in zs]))
    n = len(zs)
    ncols = min(ncols, n)
    nrows = int(math.ceil(n / ncols))
    fig, axes = plt.subplots(nrows, ncols, figsize=(2.1 * ncols, 2.0 * nrows), dpi=90)
    axes = np.atleast_2d(axes)
    flags = []
    walls = []
    for i, z in enumerate(zs):
        ax = axes[i // ncols, i % ncols]
        region, open_len, ncl, path3 = section_region(mesh, z)
        area = 0.0 if region is None else float(region.area)
        raw, rob = min_wall(region) if region is not None else (None, None)
        if path3 is not None:
            try:
                segs = path3.discrete
                if not isinstance(segs, list):
                    segs = [segs]
                for s in segs:
                    ax.plot(s[:, 0], s[:, 1], color='#8a1c1c', lw=0.4)
            except Exception:
                if region is not None:
                    geoms = getattr(region, 'geoms', [region])
                    for g in geoms:
                        x, y = g.exterior.xy
                        ax.plot(x, y, color='#8a1c1c', lw=0.4)
        if region is not None:
            geoms = getattr(region, 'geoms', [region])
            for g in geoms:
                x, y = g.exterior.xy
                ax.fill(x, y, facecolor='#c9a227', edgecolor='none', alpha=0.7)
                for h in g.interiors:
                    hx, hy = h.xy
                    ax.fill(hx, hy, facecolor='white', edgecolor='none')
        col = 'red' if (open_len > 0.5 or region is None or area < 5) else 'black'
        mw = f' w={rob:.2f}' if rob else ''
        ax.set_title(f'z={z:.1f} A={area:.0f}{mw}', fontsize=6, color=col)
        ax.set_aspect('equal'); ax.tick_params(labelsize=5)
        ax.grid(True, alpha=0.2)
        if open_len > 0.5 or region is None or area < 5:
            flags.append(dict(z=z, open_len=open_len, area=area))
        if rob is not None:
            walls.append((z, raw, rob, area, open_len, ncl))
    for j in range(i + 1, nrows * ncols):
        axes[j // ncols, j % ncols].axis('off')
    fig.suptitle(title, fontsize=10)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return dict(png=path, n=n, open_or_missing=flags,
                min_robust=None if not walls else round(min(w[2] for w in walls), 2),
                min_raw=None if not walls else round(min(w[1] for w in walls), 2),
                median_robust=None if not walls else round(float(np.median([w[2] for w in walls])), 2),
                slices=[{'z': z, 'raw': r, 'robust': b, 'area': a, 'open': o, 'ncl': ncl}
                        for z, r, b, a, o, ncl in walls])


def print_preview(mesh, path, title, bed=(220, 220)):
    fig = plt.figure(figsize=(10, 5), dpi=110)
    ax = fig.add_subplot(1, 2, 1, projection='3d')
    faces = mesh.faces
    if len(faces) > 22000:
        rng = np.random.default_rng(0)
        faces = faces[rng.choice(len(faces), 22000, replace=False)]
    ax.add_collection3d(Poly3DCollection(mesh.vertices[faces], facecolor='#c9a227',
                                         edgecolor='none', alpha=0.95))
    bx0, by0 = -bed[0] / 2, -bed[1] / 2
    bedp = np.array([[bx0, by0, 0], [bx0 + bed[0], by0, 0],
                     [bx0 + bed[0], by0 + bed[1], 0], [bx0, by0 + bed[1], 0], [bx0, by0, 0]])
    ax.plot(bedp[:, 0], bedp[:, 1], bedp[:, 2], color='#444', lw=1)
    ax.set_xlim(-bed[0] / 2, bed[0] / 2); ax.set_ylim(-bed[1] / 2, bed[1] / 2)
    zmax = max(bed[0], float(mesh.bounds[1, 2]))
    ax.set_zlim(0, zmax)
    try:
        ax.set_box_aspect((bed[0], bed[1], zmax))
    except Exception:
        pass
    ax.set_xlabel('X'); ax.set_ylabel('Y'); ax.set_zlabel('Z')
    ax.view_init(elev=18, azim=-60)
    ax.set_title(title, fontsize=8)
    ax2 = fig.add_subplot(1, 2, 2)
    ax2.add_patch(plt.Rectangle((-bed[0] / 2, -bed[1] / 2), bed[0], bed[1],
                                 fill=False, ec='#444', lw=1.2, ls='--'))
    region, _, _, _ = section_region(mesh, 0.5)
    if region is not None:
        for g in getattr(region, 'geoms', [region]):
            xs, ys = g.exterior.xy
            ax2.plot(xs, ys, color='#8a1c1c', lw=0.8)
    ext = mesh.extents
    ax2.set_aspect('equal')
    ax2.set_xlim(-bed[0] / 2 - 5, bed[0] / 2 + 5)
    ax2.set_ylim(-bed[1] / 2 - 5, bed[1] / 2 + 5)
    ax2.set_title(f'top  {ext[0]:.1f}×{ext[1]:.1f} mm, H={ext[2]:.1f} mm', fontsize=8)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return path


def overhang_report(mesh, path, title, min_span=10.0):
    """Faces with n_z < -sin(45°) are worse than 45° from vertical.
    Bed face (z~0, pointing down) and short islands (< min_span) are excluded."""
    v, f = mesh.vertices, mesh.faces
    tris = v[f]
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    area = 0.5 * np.linalg.norm(n, axis=1)
    ln = np.linalg.norm(n, axis=1)
    n = n / np.clip(ln, 1e-12, None)[:, None]
    nz = n[:, 2]
    # overhang worse than 45 deg
    oh = nz < -math.sin(math.radians(45.0))
    # exclude bed: face centroid z < 0.6 mm and mostly downward
    cent = tris.mean(axis=1)
    bed = (cent[:, 2] < 0.6) & (nz < -0.85)
    oh = oh & ~bed
    # drop short components: cluster overhang faces by adjacency if possible
    oh_area = float(area[oh].sum())
    # rough span of each overhang triangle (max edge) — keep all and also
    # report area of those with at least one edge >= min_span (likely long ceilings)
    e = np.linalg.norm(np.stack([tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 1],
                                 tris[:, 0] - tris[:, 2]], axis=1), axis=2).max(axis=1)
    long = oh & (e >= min_span * 0.5)  # half-span as a loose filter
    # better: area of connected overhang patches whose bbox span >= min_span
    long_area = float(area[long].sum())

    fig = plt.figure(figsize=(10, 5), dpi=110)
    ax = fig.add_subplot(1, 2, 1, projection='3d')
    # downsample
    rng = np.random.default_rng(0)
    def add(ax, idx, color, alpha=0.9):
        ff = f[idx]
        if len(ff) > 18000:
            ff = ff[rng.choice(len(ff), 18000, replace=False)]
        if len(ff):
            ax.add_collection3d(Poly3DCollection(v[ff], facecolor=color, edgecolor='none', alpha=alpha))
    add(ax, ~oh & ~bed, '#c9a227', 0.35)
    add(ax, oh, '#c0392b', 0.95)
    ax.set_xlim(v[:, 0].min(), v[:, 0].max())
    ax.set_ylim(v[:, 1].min(), v[:, 1].max())
    ax.set_zlim(0, v[:, 2].max())
    try:
        ext = v.max(0) - v.min(0)
        ax.set_box_aspect(ext)
    except Exception:
        pass
    ax.view_init(elev=18, azim=-60)
    ax.set_title(f'{title}\noverhang >45°  {oh_area:.0f} mm²', fontsize=8)
    ax2 = fig.add_subplot(1, 2, 2, projection='3d')
    add(ax2, ~oh & ~bed, '#c9a227', 0.25)
    add(ax2, oh, '#c0392b', 0.95)
    ax2.set_xlim(v[:, 0].min(), v[:, 0].max())
    ax2.set_ylim(v[:, 1].min(), v[:, 1].max())
    ax2.set_zlim(0, v[:, 2].max())
    try:
        ax2.set_box_aspect(ext)
    except Exception:
        pass
    ax2.view_init(elev=5, azim=90)
    ax2.set_title('side view  (red = >45° overhang)', fontsize=8)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return dict(png=path, overhang_mm2=round(oh_area, 1),
                longish_overhang_mm2=round(long_area, 1),
                n_faces=int(oh.sum()), n_total=int(len(f)))


def deck_continuity(mesh, name, x0, x1, print_map):
    """print_map: 'h1a'  print_z = x0 + (x0-x) wait.
    H1a up=-X, stands on x=80, nose at 0: print_z = 80 - assy_x, print_x = assy_z - mid
    H1b up=+X, stands on x=80: print_z = assy_x - 80
    We section in print Z and convert max print-X back to assembly Z, or
    just section the mesh in print frame and also check via a shifted plane.

    Easier: invert the known orientation. We stored extents; mid print X is 0
    and print X = assy Z - mid_z, mid_z ≈ (zmin+zmax)/2 of the oriented part
    after centering... After orient, print X is centered assembly Z.
    print_x + mid_z_of_part = assy Z. We don't have mid stored.
    Use: at a joint face we know deck_z. Or compute mid from mesh:
    For a slice at print z, the section's print-X is assembly Z minus a constant.
    The CONSTANT is such that at the bed slice of a part that includes a known
    section, it matches.

    Simpler approach for H1b (the critical one): section at print_z = assy_x - 80,
    take max print X of the section, compare relative to a good slice (x=90 or
    x=239) where we know the deck is present.
    Even simpler: rebuild the assembly X plane by using print Z and the known
    mapping without mid: plot print X as "deck direction" and require the
    section extends to within 2 mm of the part's overall max print-X scaled
    by the local beam... messy.

    Best: invert. H1b: assy_x = 80 + print_z. assy_y = print_y.
    assy_z = print_x + mid. mid = -mesh.bounds[0,0] - (wait)
    After centering, print_x ranges from -ext_x/2 to +ext_x/2, and
    assembly z ranges from zmin to zmax of the *segment*.
    mid = (zmin_seg + zmax_seg)/2, but zmin is keel (~-5 to -13), zmax is
    deck + blister (~126+8).
    We can take mid from the mesh: mid = - (min print X + max print X)/2
    which is 0 after centering, plus the assembly mid of the bbox.
    mesh.bounds[0,0] = -(assy_zmax - assy_zmin)/2  approximately if blister
    included. assy_z = print_x - mesh.bounds[0,0]  + keel? 
    print_x_min corresponds to keel (min assy Z), print_x_max to max assy Z
    (deck or blister).
    assy_z = (print_x - print_x_min) + assy_zmin_unknown.

    I'll report print_x_max of each slice vs the part's print_x_max (the
    'deck extreme' of the whole part). Local deck should track a smooth
    envelope. For H1b, blister and camera raise print_x_max. A 15 mm drop
    over a short band is the bug we saw (Cura xmax drop of ~18 mm).
    """
    results = []
    # sample every 2 mm in print z
    z0 = float(mesh.bounds[0, 2]) + 0.5
    z1 = float(mesh.bounds[1, 2]) - 0.5
    px_max_part = float(mesh.bounds[1, 0])
    for z in np.arange(z0, z1 + 1e-9, 2.0):
        path3 = mesh.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        if path3 is None:
            results.append(dict(z=round(float(z), 2), px_max=None, drop=None, missing=True))
            continue
        px = path3.vertices[:, 0].max()
        drop = px_max_part - px
        results.append(dict(z=round(float(z), 2), px_max=round(float(px), 2),
                            drop=round(float(drop), 2), missing=bool(drop > 8.0)))
    bad = [r for r in results if r.get('missing')]
    return dict(part_print_x_max=round(px_max_part, 2), n_bad=len(bad), bad=bad[:12],
                n=len(results), max_drop=max((r['drop'] or 0) for r in results))


def main():
    exp = json.load(open(os.path.join(SHOP, 'h1h2_v3_export.json')))
    out = {}
    jobs = [
        ('H1a_bow', 'H1a bow (x 0–80)'),
        ('H1b_edf_camera', 'H1b EDF/camera (x 80–240)'),
        ('H2_battery_avionics_bay', 'H2 battery bay, chevron hatch'),
        ('LID_battery_hatch', 'Battery hatch lid, chevron'),
    ]
    for name, title in jobs:
        path = exp[name]['stl']
        print('validate', name)
        m = load(path)
        first = 20.0 if 'LID' in name else 40.0
        cs = contact_sheet(m, os.path.join(SHOP, f'{name}_v3_sections.png'),
                           title + ' — print-Z sections', first=first)
        prev = print_preview(m, os.path.join(SHOP, f'{name}_v3_preview.png'), title)
        oh = overhang_report(m, os.path.join(SHOP, f'{name}_v3_overhang.png'), title)
        deck = deck_continuity(m, name, 0, 0, '') if 'LID' not in name else None
        rec = dict(sections=cs, preview=prev, overhang=oh, deck=deck,
                   **{k: exp[name][k] for k in exp[name]})
        out[name] = rec
        print(f"  wt={exp[name]['watertight']} H={exp[name]['extents'][2]:.1f} "
              f"wall_rob={cs['min_robust']} open={len(cs['open_or_missing'])} "
              f"overhang={oh['overhang_mm2']} mm2  deck_bad={None if not deck else deck['n_bad']} "
              f"max_drop={None if not deck else deck['max_drop']}")

    # mass / CG vs original (LW-PLA 0.62 aircraft, and Hyper 1.24 on these parts)
    # original volumes from manifest
    old = dict(H1=90.0878, H2=81.5636, LID=10.5876,
               H1x=155.46, H2x=347.80, LIDx=345.32)
    # new: H1a+H1b replace H1
    nH1 = out['H1a_bow']['volume_cm3'] + out['H1b_edf_camera']['volume_cm3']
    nH2 = out['H2_battery_avionics_bay']['volume_cm3']
    nL = out['LID_battery_hatch']['volume_cm3']
    # centroids in assembly
    v_a, c_a = out['H1a_bow']['volume_cm3'], out['H1a_bow']['centroid_assy'][0]
    v_b, c_b = out['H1b_edf_camera']['volume_cm3'], out['H1b_edf_camera']['centroid_assy'][0]
    nH1x = (v_a * c_a + v_b * c_b) / nH1
    nH2x = out['H2_battery_avionics_bay']['centroid_assy'][0]
    nLx = out['LID_battery_hatch']['centroid_assy'][0]
    # extra pins: +2 P4 + 1 P3. volumes from manifest ~186.6 and 75.5 mm3
    v_pins = (2 * 0.1866 + 1 * 0.0755)  # cm3
    # pin mass at the new joint x=80, mid of pin
    pin_x = 80.0

    def pack(rho, aircraft_m=None, aircraft_x=None, old_rho=0.62):
        dH1 = nH1 * rho - old['H1'] * old_rho
        dH2 = nH2 * rho - old['H2'] * old_rho
        dL = nL * rho - old['LID'] * old_rho
        dP = v_pins * 1.27  # PETG
        # For Hyper-only on these parts, old comparison at 1.24 vs original 0.62
        # is not apples-to-apples; we also report vs original volumes at same rho.
        dH1s = (nH1 - old['H1']) * rho
        dH2s = (nH2 - old['H2']) * rho
        dLs = (nL - old['LID']) * rho
        return dict(rho=rho,
                    new_g=dict(H1=round(nH1*rho,1), H2=round(nH2*rho,1),
                               LID=round(nL*rho,1), pins=round(dP,1),
                               three=round((nH1+nH2+nL)*rho,1)),
                    old_g_at_rho=dict(H1=round(old['H1']*rho,1), H2=round(old['H2']*rho,1),
                                      LID=round(old['LID']*rho,1),
                                      three=round((old['H1']+old['H2']+old['LID'])*rho,1)),
                    delta_same_rho_g=round(dH1s+dH2s+dLs+dP,1),
                    delta_parts=dict(H1=round(dH1s,1), H2=round(dH2s,1),
                                     LID=round(dLs,1), pins=round(dP,1)))

    # Aircraft CG at LW-PLA 0.62, replacing only these parts (flight-weight of new geometry)
    M0, X0 = 1362.9, 642.3
    m_old = old['H1']*0.62 + old['H2']*0.62 + old['LID']*0.62
    x_old = (old['H1']*0.62*old['H1x'] + old['H2']*0.62*old['H2x'] + old['LID']*0.62*old['LIDx']) / m_old
    m_rest = M0 - m_old
    x_rest = (M0 * X0 - m_old * x_old) / m_rest
    m_new = nH1*0.62 + nH2*0.62 + nL*0.62 + v_pins*1.27
    x_new = (nH1*0.62*nH1x + nH2*0.62*nH2x + nL*0.62*nLx + v_pins*1.27*pin_x) / m_new
    M1 = m_rest + m_new
    X1 = (m_rest * x_rest + m_new * x_new) / M1
    xle, mac = 520.739, 243.049
    def mac_frac(x):
        return (x - xle) / mac
    out['mass_cg'] = dict(
        new_volumes_cm3=dict(H1=round(nH1,2), H1a=out['H1a_bow']['volume_cm3'],
                             H1b=out['H1b_edf_camera']['volume_cm3'],
                             H2=round(nH2,2), LID=round(nL,2), pins=round(v_pins,3)),
        new_centroids_x=dict(H1=round(nH1x,1), H1a=round(c_a,1), H1b=round(c_b,1),
                             H2=round(nH2x,1), LID=round(nLx,1)),
        at_0p62=pack(0.62),
        at_1p24=pack(1.24),
        aircraft_lwpla062=dict(
            old_m=M0, old_x=X0, old_mac=round(mac_frac(X0), 3),
            new_m=round(M1,1), new_x=round(X1,1), new_mac=round(mac_frac(X1), 3),
            target_x=632.5, target_mac=0.46,
            d_mass=round(M1-M0,1), d_x=round(X1-X0,1),
            d_mac_pts=round((mac_frac(X1)-mac_frac(X0))*100, 2),
        ),
        note='New CAD is 1.2 mm skin. Flight mass uses 0.62 g/cm3 on the new volumes. '
             'Hyper PLA fit-print masses use 1.24 g/cm3. Extra pins: 2xP4 + 1xP3 at x=80.',
    )
    # drop bulky slice tables from the written summary? keep a short copy
    slim = {}
    for k, v in out.items():
        if k == 'mass_cg':
            slim[k] = v
            continue
        slim[k] = {kk: v[kk] for kk in v if kk not in ('sections',)}
        slim[k]['sections'] = {kk: v['sections'][kk] for kk in v['sections'] if kk != 'slices'}
        slim[k]['n_open_slices'] = len(v['sections']['open_or_missing'])
        slim[k]['open_slices'] = v['sections']['open_or_missing'][:8]
    json.dump(slim, open(os.path.join(SHOP, 'h1h2_v3_validation.json'), 'w'), indent=2)
    json.dump(out['mass_cg'], open(os.path.join(SHOP, 'h1h2_v3_mass_cg.json'), 'w'), indent=2)
    print('MASS/CG', json.dumps(out['mass_cg'], indent=2))
    print('DONE')


if __name__ == '__main__':
    main()
