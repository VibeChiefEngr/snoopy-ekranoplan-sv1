"""Project Snoopy Rev A (1:60) renders (pyvista offscreen)."""
import os, sys, json
import numpy as np, pyvista as pv
pv.OFF_SCREEN = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import geom60 as G
ROOT = os.path.join(HERE, '..'); OUT = os.path.join(ROOT, 'out'); RD = os.path.join(ROOT, 'renders')
M = json.load(open(os.path.join(OUT, 'manifest.json')))
COL = dict(M1=(0.93, 0.93, 0.90), M2=(0.80, 0.86, 0.95), M3=(0.95, 0.85, 0.75), M4=(0.80, 0.92, 0.80), M5=(0.92, 0.80, 0.92),
           W0=(0.98, 0.95, 0.70), W1=(0.85, 0.85, 0.85), W2=(0.85, 0.85, 0.85), F1=(0.6, 0.75, 0.9), F2=(0.6, 0.75, 0.9),
           T0=(0.75, 0.75, 0.9), T1=(0.85, 0.85, 0.85), T2=(0.85, 0.85, 0.85), hatch=(0.5, 0.5, 0.55))
EXP = dict(M1=(-120, 0, 0), M2=(-60, 0, 0), M3=(0, 0, 0), M4=(60, 0, 140), M5=(120, 0, 160), W0=(0, 0, -110),
           W1=(0, 130, -110), W2=(0, -130, -110), F1=(0, 210, -110), F2=(0, -210, -110), T0=(160, 0, 260), T1=(200, 90, 320), T2=(200, -90, 320), hatch=(0, 0, 90))
def mesh_of(k): return pv.read(os.path.join(OUT, 'stl', M[k]['file'] + '.stl'))
def colr(k, v):
    if v['kind'] == 'sled': return (0.95, 0.45, 0.2)
    if v['note'].startswith('control'): return (0.55, 0.65, 0.75)
    return COL.get(v['module'], (0.8, 0.8, 0.8))
def scene(fname, title, exploded=False, cam=None, zoom=1.2, labels=False, extra=None, size=(2400, 1500), op_hull=1.0, only=None):
    p = pv.Plotter(off_screen=True, window_size=size); p.set_background('white')
    for k, v in M.items():
        if only and not any(k.startswith(o) for o in only): continue
        m = mesh_of(k)
        mod = v['module']
        if exploded:
            d = np.array(EXP.get(mod, (0, 0, 0)), float)
            if v['kind'] == 'sled': d = d + np.array([0, 0, 0]) + (np.array([0, 0, -50]) if 'M2' in k else np.array([0, 0, -50]))
            if k.startswith('M2_hatch'): d = np.array(EXP['M2']) + np.array([0, 0, 70])
            if k.startswith('M3_hatch'): d = np.array([0, 0, 90])
            m = m.translate(d, inplace=False)
        op = op_hull if (mod.startswith('M') and v['kind'] != 'sled') else 1.0
        p.add_mesh(m, color=colr(k, v), opacity=op, specular=0.25, smooth_shading=False)
        if labels and v['kind'] != 'sled' and not v['note']:
            p.add_point_labels([np.array(m.center) + np.array([0, 0, 20])], [k.split('_')[0] if not k.startswith(('M2_hatch', 'M3_hatch')) else k[:8]],
                               font_size=14, point_size=1, shape_opacity=0.7, always_visible=True, text_color='black', shape_color='white')
    if extra: extra(p)
    p.add_text(title, font_size=11, color='black')
    p.camera_position = cam or [(-700, -1000, 700), (480, 0, 60), (0, 0, 1)]
    p.enable_parallel_projection(); p.reset_camera(); p.camera.zoom(zoom)
    p.screenshot(os.path.join(RD, fname)); p.close(); print('wrote', fname)

def _main1():
    T = G.TAG
    scene(f'{T}_iso_assembly.png', 'Project Snoopy Rev A (1:60) - assembled, isometric  |  968 mm long, 525 mm span')
    scene(f'{T}_exploded_modules.png', 'Project Snoopy Rev A (1:60) - exploded modules (sleds orange)', exploded=True, labels=True, zoom=1.0,
          cam=[(-700, -1100, 900), (480, 0, 80), (0, 0, 1)])
    scene(f'{T}_side.png', 'Project Snoopy Rev A (1:60) - port side', cam=[(480, 3000, 80), (480, 0, 80), (0, 0, 1)], zoom=1.5)
    scene(f'{T}_top.png', 'Project Snoopy Rev A (1:60) - top', cam=[(480, 0, 3000), (480, 0, 0), (1, 0, 0)], zoom=1.3)

# ---------------- waterline + cross-sections ----------------
def waterline_view():
    H = json.load(open(os.path.join(ROOT, '..', '..', 'analysis', 'hydrostatics_1to60', 'results', 'hydrostatics_revA.json')))
    d, th = H['upright']['heave_d_mm'], np.radians(H['upright']['trim_deg'])
    def extra(p):
        z = lambda x: (d + np.sin(th) * x) / np.cos(th)
        wb = pv.Box(bounds=(-80, 1050, -420, 420, -70, 0)).rotate_y(-np.degrees(th), point=(0, 0, 0), inplace=False).translate((0, 0, d / np.cos(th)), inplace=False)
        p.add_mesh(wb, color=(0.15, 0.4, 0.85), opacity=0.35)
        p.add_mesh(pv.Line((-80, -421, z(-80)), (1050, -421, z(1050))), color=(0, 0, 0.6), line_width=3)
    t = (f'Project Snoopy Rev A (1:60) - floating at rest, {H["mass_g"]:.0f} g: wing bottom {-H["upright_survey_mm"]["wing bottom TE (immersion -)"]:.0f} mm under, '
         f'step draft {H["upright_survey_mm"]["keel at step (draft +)"]:.0f} mm, deck freeboard {H["upright_survey_mm"]["deck centreline (min)"]:.0f} mm, GM_T {H["GM_T_mm"]:.0f} mm')
    scene(f'{G.TAG}_waterline_side.png', t, extra=extra, cam=[(480, 3000, 20), (480, 0, 20), (0, 0, 1)], zoom=1.5)
    scene(f'{G.TAG}_waterline_front.png', 'Project Snoopy Rev A (1:60) - waterline, from ahead (floats + wing carry the roll stability)', extra=extra,
          cam=[(-3000, 0, 40), (480, 0, 40), (0, 0, 1)], zoom=1.6)

def sections():
    import trimesh, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    cuts = [(245.0, 'x = 245 mm: M2 battery bay (CNHL 3S 1500 on the lower-rail sled)'),
            (352.0, 'x = 352 mm: M3 ESC/FC stack (ARK 4IN1 + ARK FPV, 30.5 mm posts) under the hatch'),
            (455.0, 'x = 455 mm: M3 upper sled (PAB, BEC, GPS under lid; O4 TX bay / ballast cup)')]
    fig, axs = plt.subplots(1, 3, figsize=(18, 7.2))
    for ax, (xc, ttl) in zip(axs, cuts):
        for k, v in M.items():
            if not (v['bbox'][0] < xc < v['bbox'][3]): continue
            m = trimesh.load(os.path.join(OUT, 'stl', v['file'] + '.stl'))
            sec = m.section(plane_origin=[xc, 0, 0], plane_normal=[1, 0, 0])
            if sec is None: continue
            for ent in sec.discrete:
                ax.fill(ent[:, 1], ent[:, 2], color=colr(k, v), alpha=0.85, lw=0.4, ec='k')
        if xc == 245:
            ax.add_patch(Rectangle((-17, G.Z_RAIL[0] + 3.6), 34, 28.5, fc='none', ec='r', lw=1.6, ls='--')); ax.text(-16, G.Z_RAIL[0] + 20, 'battery 34x28.5', color='r', fontsize=8)
        if xc == 352:
            ax.add_patch(Rectangle((-20.5, G.Z_RAIL[0] + 7.0), 41, 7.6, fc='none', ec='r', lw=1.6, ls='--')); ax.text(-20, G.Z_RAIL[0] + 15.5, 'ARK 4IN1 + FPV stack', color='r', fontsize=8)
            ax.add_patch(Rectangle((-20.5, G.Z_RAIL[0] + 15.0), 41, 8.3, fc='none', ec='r', lw=1.2, ls=':'))
        if xc == 455:
            ax.add_patch(Rectangle((-16.75, G.Z_RAIL[1] + 3.6), 33.5, 13, fc='none', ec='m', lw=1.6, ls='--')); ax.text(-16, G.Z_RAIL[1] + 18, 'O4 TX bay (walk)', color='m', fontsize=8)
        ax.add_patch(Rectangle((-20, G.HATCH_Z - 1), 40, 2, fc='none', ec='g', lw=1)); ax.text(-20, G.HATCH_Z + 3, f'hatch clear opening {2 * (G.HATCH_HALF_W - G.LEDGE_W):.0f} mm', color='g', fontsize=8)
        ax.set_aspect('equal'); ax.grid(alpha=.3); ax.set_title(ttl, fontsize=9); ax.set_xlabel('y [mm]'); ax.set_ylabel('z [mm] (wing bottom = 0)')
        ax.set_xlim(-45, 45)
    fig.suptitle('Project Snoopy Rev A (1:60) - hull cross-sections: dovetail rails at z 32 / 60 mm, PETG sleds (orange), hardware envelopes dashed')
    fig.tight_layout(); fig.savefig(os.path.join(RD, f'{G.TAG}_hull_sections.png'), dpi=120); print('wrote sections')

if __name__ == '__main__':
    _main1(); waterline_view(); sections()
