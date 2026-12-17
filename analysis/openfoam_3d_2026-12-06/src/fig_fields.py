"""Field figures: surface Cp render, cushion slices, mesh views (dark theme)."""
import os, sys, json, glob, math
import numpy as np, pyvista as pv
sys.path.insert(0, os.path.dirname(__file__)); from figstyle import plt, tag, FG, BG
import matplotlib.colors as mcol
from matplotlib.collections import PolyCollection
from scipy.interpolate import griddata
B = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); R = f'{B}/raw'; C = 0.24305
pv.OFF_SCREEN = True
def surf(case, name):
    fs = sorted(glob.glob(f'{R}/{case}/postProcessing/surf/*/{name}.vt*'), key=lambda f: float(f.split('/')[-2]))
    return pv.read(fs[-1]) if fs else None
def meta(case): return json.load(open(f'{R}/{case}/case.json'))
NORM = mcol.TwoSlopeNorm(vmin=-1.6, vcenter=0.0, vmax=1.0)

def fig_cp(case, out, title):
    m = surf(case, 'body'); md = meta(case)
    if m is None: return
    m = m.cell_data_to_point_data() if 'Cp' not in m.point_data else m
    full = m.merge(m.reflect((0, 1, 0), point=(0, 0, 0)))
    p = pv.Plotter(off_screen=True, window_size=(2000, 1150), shape=(1, 2), border=False); p.set_background(BG)
    zg = 0.0 if md['hc'] is not None else full.bounds[4] - 0.05
    ground = pv.Plane(center=(0.75, 0, zg), direction=(0, 0, 1), i_size=2.6, j_size=1.6, i_resolution=26, j_resolution=16)
    cmap = plt.get_cmap('RdBu_r')
    for k, (cam, ttl) in enumerate([([(-0.55, 1.55, -1.05), (0.72, 0.12, 0.08), (0, 0, 1)], 'underside: the cushion (red) under the wing'),
                                     ([(-0.55, 1.10, 0.95), (0.70, 0.0, 0.10), (0, 0, 1)], 'top side: suction (blue)')]):
        p.subplot(0, k)
        p.add_mesh(full, scalars='Cp', cmap=cmap, clim=(-1.6, 1.0), smooth_shading=True, show_scalar_bar=(k == 1), specular=0.2, scalar_bar_args=dict(title='Cp', color=FG, position_x=0.25, position_y=0.04, width=0.5, n_labels=6, title_font_size=16, label_font_size=13))
        if k == 1: p.add_mesh(ground, color='#1f6feb', opacity=0.55, show_edges=True, edge_color='#58a6ff', line_width=0.5)
        p.camera_position = cam; p.camera.zoom(1.15)
        p.add_text(ttl, position='upper_edge', font_size=13, color=FG)
    img = p.screenshot(return_img=True, transparent_background=False); p.close()
    fig = plt.figure(figsize=(17.5, 10.6)); ax = fig.add_axes([0, 0, 1, 0.88]); ax.imshow(img); ax.axis('off')
    fig.text(0.02, 0.955, title, fontsize=20, fontweight='bold')
    hcs = 'free air' if md['hc'] is None else f"h/c {md['hc']:g} ({md['z_pivot_m']*1000:.0f} mm, flat bottom at the MAC ¼-chord)"
    fig.text(0.02, 0.92, f"OpenFOAM 3D RANS, 10 m/s, α {md['alpha']:g}°, {hcs}; moving ground. Surface pressure coefficient Cp, mirrored half model.", fontsize=11.5, color='#8b949e')
    tag(fig); fig.savefig(out, dpi=115); plt.close(fig)

def slice_xy(case, name):
    m = surf(case, name)
    if m is None: return None
    cc = m.cell_centers().points; d = m.cell_data
    return m, cc, d

def fig_slices(cases, out, yname='y150', ylab='150 mm outboard of the centreline (inner wing)'):
    fig = plt.figure(figsize=(17, 10.2))
    axs = [fig.add_axes([0.05, 0.53, 0.43, 0.33]), fig.add_axes([0.54, 0.53, 0.43, 0.33]), fig.add_axes([0.05, 0.08, 0.43, 0.33]), fig.add_axes([0.54, 0.08, 0.43, 0.33])]
    tp = None
    for j, (case, ttl) in enumerate(cases):
        r = slice_xy(case, yname); md = meta(case)
        if r is None: continue
        m, cc, d = r
        polys = [m.points[m.get_cell(i).point_ids][:, [0, 2]] for i in range(m.n_cells)] if m.n_cells < 400000 else None
        x0 = 0.38; x1 = 1.05; zc = md['z_pivot_m']; z0 = 0.0 if md['hc'] is not None else zc - 0.12; z1 = zc + 0.14
        sel = (cc[:, 0] > x0 - 0.05) & (cc[:, 0] < x1 + 0.05) & (cc[:, 2] > z0 - 0.02) & (cc[:, 2] < z1 + 0.02)
        idx = np.where(sel)[0]
        for row, (fld, cmap, norm, lab) in enumerate([('Cp', 'RdBu_r', NORM, 'pressure coefficient Cp'), ('U', 'magma', mcol.Normalize(0, 14), 'speed |U| [m/s]')]):
            ax = axs[row * 2 + j]
            val = d[fld][idx] if fld == 'Cp' else np.linalg.norm(d['U'][idx], axis=1)
            pc = PolyCollection([polys[i] for i in idx], array=val, cmap=cmap, norm=norm, edgecolors='face', linewidths=0.3, antialiased=False, rasterized=True)
            ax.add_collection(pc)
            gx, gz = np.meshgrid(np.linspace(x0, x1, 260), np.linspace(z0, z1, 120))
            ux = griddata(cc[idx][:, [0, 2]], d['U'][idx][:, 0], (gx, gz), method='linear'); uz = griddata(cc[idx][:, [0, 2]], d['U'][idx][:, 2], (gx, gz), method='linear')
            ax.streamplot(gx, gz, ux, uz, color=(1, 1, 1, 0.45), density=1.5, linewidth=0.6, arrowsize=0.5)
            ax.set_xlim(x0, x1); ax.set_ylim(z0, z1); ax.set_aspect('equal'); ax.set_facecolor('#222')
            if md['hc'] is not None: ax.axhspan(z0 - 0.05, 0, color='#1f6feb', alpha=0.6)
            ax.set_title(ttl if row == 0 else ttl + ' — speed'); ax.set_xlabel('x [m] from the bow'); ax.set_ylabel('z [m]')
            if j == 0:
                cb = fig.colorbar(pc, ax=[axs[row * 2], axs[row * 2 + 1]], orientation='vertical', fraction=0.02, pad=0.01); cb.set_label(lab)
    fig.text(0.02, 0.955, f'Inside the cushion: chordwise slice {ylab}', fontsize=19, fontweight='bold')
    fig.text(0.02, 0.925, 'Near the water the flow under the flat bottom slows down (dark) and its pressure rises (red); the top-side suction barely changes.', fontsize=11.5, color='#8b949e')
    tag(fig); fig.savefig(out, dpi=115); plt.close(fig)

def fig_mesh(case, coarse, out):
    fig = plt.figure(figsize=(17, 10.2))
    axs = [fig.add_axes([0.04, 0.50, 0.92, 0.36]), fig.add_axes([0.04, 0.06, 0.44, 0.36]), fig.add_axes([0.53, 0.06, 0.44, 0.36])]
    md = meta(case)
    for ax, cs, (xl, zl), ttl in [(axs[0], case, ((-0.3, 2.3), (0.0, 0.62)), None), (axs[1], case, ((0.42, 0.82), (0.0, 0.11)), 'medium mesh: wing in the gap'), (axs[2], coarse, ((0.42, 0.82), (0.0, 0.11)), 'coarse mesh (mesh check)')]:
        if not os.path.exists(f'{R}/{cs}/case.json'): continue
        m = surf(cs, 'y150')
        if m is None: continue
        cc = m.cell_centers().points
        sel = np.where((cc[:, 0] > xl[0] - 0.05) & (cc[:, 0] < xl[1] + 0.05) & (cc[:, 2] < zl[1] + 0.05))[0]
        polys = [m.points[m.get_cell(i).point_ids][:, [0, 2]] for i in sel]
        ax.add_collection(PolyCollection(polys, facecolors='none', edgecolors='#58a6ff', linewidths=0.15))
        ax.set_xlim(*xl); ax.set_ylim(*zl); ax.set_aspect('equal'); ax.axhspan(-0.05, 0, color='#1f6feb', alpha=0.6)
        ax.set_xlabel('x [m]'); ax.set_ylabel('z [m]')
        ncell = json.load(open(f'{B}/data/of_cases.json'))
        n = next((s['cells'] for s in ncell if s['case'] == cs), None)
        ax.set_title(ttl or f'slice through the inner wing (y = 150 mm): {n/1e6:.1f} M cells (half model), 2.5 mm on the wing, 1.25 mm on the edges, 2.5 mm in the gap')
    fig.text(0.02, 0.955, 'Mesh: snappyHexMesh, hex-dominant, refined around the craft and through the ground gap', fontsize=19, fontweight='bold')
    fig.text(0.02, 0.925, 'Background 40 mm, 20 mm wake box, 10/5 mm distance bands round every surface, 2.5 mm through the cushion, wall functions (no prism layers).', fontsize=11.5, color='#8b949e')
    tag(fig); fig.savefig(out, dpi=115); plt.close(fig)

if __name__ == '__main__':
    F = f'{B}/figures'
    w = sys.argv[1:] or ['cp', 'slice', 'mesh']
    if 'cp' in w:
        if os.path.exists(f'{R}/h020_a40/DONE'): fig_cp('h020_a40', f'{F}/01_of_surface_cp_h020_a4.png', 'Snoopy 5 cm above the water: surface pressure')
        elif os.path.exists(f'{R}/h020_a15/DONE'): fig_cp('h020_a15', f'{F}/01_of_surface_cp_h020_a15.png', 'Snoopy 5 cm above the water: surface pressure')
    if 'slice' in w:
        if os.path.exists(f'{R}/free_a40/DONE'): fig_slices([('free_a40', 'free air, α 4°'), ('h020_a40', 'h/c 0.2 over water, α 4°')], f'{F}/02_of_cushion_slice_a4.png')
        elif os.path.exists(f'{R}/h020_a15/DONE'): fig_slices([('h020_a15', 'h/c 0.2, α 1.5°'), ('h020_a15', 'h/c 0.2, α 1.5°')], f'{F}/02_of_cushion_slice_test.png')
    if 'mesh' in w: fig_mesh('h020_a40' if os.path.exists(f'{R}/h020_a40/DONE') else 'h020_a15', 'h020_a40_coarse', f'{F}/04_of_mesh.png')
    print('fields ok')
