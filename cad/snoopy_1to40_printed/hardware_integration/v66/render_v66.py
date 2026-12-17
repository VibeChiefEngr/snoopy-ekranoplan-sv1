"""Light renders on the box from viz_v66.npz: 01 iso (v6.6-changed parts highlighted), 02 spar-joiner close-up."""
import sys, numpy as np, pyvista as pv
sys.path.insert(0, '<repo>/analysis/v65_fea_2026-12-05/src'); from figstyle import plt, BG, FG, tag
pv.OFF_SCREEN = True
D = np.load('viz_v66.npz'); V, F, ID, names, cols = D['V'], D['F'], D['ID'], list(D['names']), list(D['cols'])
def mesh(i):
    f = F[ID == i]; u, inv = np.unique(f, return_inverse=True); return pv.PolyData(V[u], np.c_[np.full(len(f), 3), inv.reshape(-1, 3)].ravel())
NEW = ('joiner', 'CF_spar', 'CF_sleeve', 'C3_cap', 'D1_schottky')
CHG = ('_v66',)
def finish(img, out, title, sub, legend):
    fig = plt.figure(figsize=(16, 9)); ax = fig.add_axes([0, 0.02, 1, 0.86]); ax.imshow(img); ax.axis('off')
    fig.text(0.02, 0.94, title, fontsize=24, fontweight='bold', color=FG); fig.text(0.02, 0.905, sub, fontsize=13, color='#8b949e')
    y = 0.85
    for c, t in legend: fig.text(0.02, y, '■', color=c, fontsize=16); fig.text(0.045, y + 0.004, t, color=FG, fontsize=12); y -= 0.04
    tag(fig); fig.savefig(out, dpi=120); plt.close(fig); print(out)
which = sys.argv[1:] or ['iso', 'joiner']
if 'iso' in which:
    pl = pv.Plotter(window_size=(2400, 1350)); pl.set_background(BG)
    for i, n in enumerate(names):
        isnew = any(k in n for k in NEW); ischg = n.endswith('_v66') or 'v66' in n
        c = '#ffa657' if isnew else ('#58a6ff' if ischg else '#c9d1d9')
        pl.add_mesh(mesh(i), color=c, smooth_shading=True, specular=0.25, opacity=1.0)
    pl.enable_anti_aliasing('ssaa'); pl.camera_position = 'iso'; pl.camera.azimuth = 200; pl.camera.elevation = 8; pl.reset_camera(); pl.camera.zoom(1.35)
    img = pl.screenshot(return_img=True); pl.close()
    finish(img, 'renders/01_v66_iso.png', 'Project Snoopy v6.6 — 1:40 printed build', 'straight carbon spar tubes + printed 12° joiner, stiffened inner wings, wire pass-throughs, 330 µF cap + D1 mounts',
           [('#ffa657', 'new in v6.6 (joiner, spar tubes, sleeves)'), ('#58a6ff', 'changed in v6.6'), ('#c9d1d9', 'unchanged')])
if 'joiner' in which:
    pl = pv.Plotter(window_size=(2400, 1350)); pl.set_background(BG)
    for i, n in enumerate(names):
        m = mesh(i); b = m.bounds
        if b[0] > 660 or b[1] < 420 or (b[2] > 120 or b[3] < -120) and 'spar' not in n: continue
        if 'joiner' in n: pl.add_mesh(m, color='#ffa657', smooth_shading=True, specular=0.4)
        elif 'CF_spar' in n: pl.add_mesh(m.clip_box([420, 700, -130, 130, -50, 80], invert=False), color='#30363d', smooth_shading=True, specular=0.6)
        elif 'CF_sleeve' in n: pl.add_mesh(m.clip_box([420, 700, -130, 130, -50, 80], invert=False), color='#79c0ff', smooth_shading=True)
        elif 'H3a' in n: pl.add_mesh(m, color='#c9d1d9', opacity=0.18, smooth_shading=True)
    pl.enable_anti_aliasing('ssaa'); c = (542, 0, 20)
    pl.camera_position = [(c[0] - 150, c[1] - 210, c[2] + 150), c, (0, 0, 1)]; pl.camera.zoom(1.0)
    img = pl.screenshot(return_img=True); pl.close()
    finish(img, 'renders/02_v66_spar_joiner.png', 'Spar joiner — two straight 8/6 carbon tubes, printed 12° V joiner', 'Hyper PLA 100% infill, 13 x 20 mm box beam, 8.2 mm bores to |y| 46.5; float-strike SF 2.2 (FEA), tube root SF 2.5 (hand calc)',
           [('#ffa657', 'joiner (Hyper PLA, 26.9 g)'), ('#30363d', '8/6 carbon tube, 375 mm each'), ('#79c0ff', '6/4 carbon sleeve, 132 mm'), ('#c9d1d9', 'H3a spar box (ghost)')])
