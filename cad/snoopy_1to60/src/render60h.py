"""Project Snoopy Rev A HYBRID (1:60) renders: assembly, exploded, top, waterline, servo-bay/linkage cutaway + section."""
import os, sys, json
import numpy as np, pyvista as pv
pv.OFF_SCREEN = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import geom60 as G
G.TAG = 'snoopy_1to60_revA_hybrid'
ROOT = os.path.join(HERE, '..'); OUT = os.path.join(ROOT, 'exports_hybrid'); RD = os.path.join(ROOT, 'renders')
M = json.load(open(os.path.join(OUT, 'manifest.json'))); HY = json.load(open(os.path.join(OUT, 'hybrid_params.json')))
HYD = os.path.join(ROOT, '..', '..', 'analysis', 'hydrostatics_1to60', 'results', 'hydrostatics_revA_hybrid.json')
COL = dict(M1=(0.93, 0.93, 0.90), M2=(0.80, 0.86, 0.95), M3=(0.95, 0.85, 0.75), M4=(0.80, 0.92, 0.80), M5=(0.92, 0.80, 0.92),
           W0=(0.98, 0.95, 0.70), T0=(0.75, 0.75, 0.9), hatch=(0.5, 0.5, 0.55))
FOAM = (0.82, 0.93, 0.80); FOAM_CS = (0.62, 0.82, 0.62); REF = (0.15, 0.15, 0.15); PETG = (0.95, 0.55, 0.15)
EXP = dict(M1=(-120, 0, 0), M2=(-60, 0, 0), M3=(0, 0, 0), M4=(60, 0, 140), M5=(120, 0, 160), W0=(0, 0, -110),
           W1=(0, 130, -110), W2=(0, -130, -110), F1=(0, 230, -110), F2=(0, -230, -110), T0=(160, 0, 260), T1=(200, 90, 320), T2=(200, -90, 320), hatch=(0, 0, 90))
def mesh_of(k): return pv.read(os.path.join(OUT, 'stl', M[k]['file'] + '.stl'))
def colr(k, v):
    if v['kind'] == 'sled': return (0.95, 0.45, 0.2)
    if v['kind'] == 'foam': return FOAM_CS if 'control' in v['note'] else FOAM
    if v['kind'] == 'ref': return REF
    if '_RF_' in k: return PETG
    return COL.get(v['module'], (0.8, 0.8, 0.8))
def servo_boxes(p, dz=0.0):
    zb = HY['shelf_z'] - 24.0
    for xs, lab in ((HY['servo_x_ail'], 'AIL'), (HY['servo_x_flap'], 'FLAP')):
        p.add_mesh(pv.Box(bounds=(xs - 5.75, xs + 5.75, -11.5, 11.5, zb + dz, HY['shelf_z'] + 3 + dz)), color=(0.1, 0.25, 0.75))
        p.add_mesh(pv.Box(bounds=(xs - 8, xs + 8, -1, 1, zb - 4 + dz, zb - 2.5 + dz)), color=(0.9, 0.9, 0.95))
def scene(fname, title, exploded=False, cam=None, zoom=1.2, extra=None, size=(2400, 1500), op_hull=1.0, only=None, skip=()):
    p = pv.Plotter(off_screen=True, window_size=size); p.set_background('white')
    for k, v in M.items():
        if only and not any(k.startswith(o) for o in only): continue
        if any(s in k for s in skip): continue
        m = mesh_of(k); mod = v['module']
        if exploded:
            d = np.array(EXP.get(mod, (0, 0, 0)), float)
            if v['kind'] == 'sled': d = d + np.array([0, 0, -50])
            if k.startswith('M2_hatch'): d = np.array(EXP['M2']) + np.array([0, 0, 70])
            if k.startswith('M3_hatch'): d = np.array([0, 0, 90])
            m = m.translate(d, inplace=False)
        op = op_hull if ((mod.startswith('M') or mod == 'W0' or k.startswith('T0_fin')) and v['kind'] != 'sled') else 1.0
        p.add_mesh(m, color=colr(k, v), opacity=op, specular=0.25)
    if extra: extra(p)
    p.add_text(title, font_size=11, color='black')
    p.camera_position = cam or [(-700, -1000, 700), (480, 0, 60), (0, 0, 1)]
    p.enable_parallel_projection(); p.reset_camera(); p.camera.zoom(zoom)
    p.screenshot(os.path.join(RD, fname)); p.close(); print('wrote', fname)

def main():
    T = G.TAG
    scene(f'{T}_iso_assembly.png', 'Project Snoopy Rev A hybrid (1:60) - printed hull/fin (colours), EPP foam wing/floats/tail (green), PETG root towers (orange)')
    scene(f'{T}_exploded.png', 'Project Snoopy Rev A hybrid - exploded (foam green, carbon/steel rods black, sleds orange)', exploded=True, zoom=1.0,
          cam=[(-700, -1100, 900), (480, 0, 80), (0, 0, 1)])
    scene(f'{T}_top.png', 'Project Snoopy Rev A hybrid - top', cam=[(480, 0, 3000), (480, 0, 0), (1, 0, 0)], zoom=1.3)
    # servo bay cutaway: hull translucent, lid off, servos + rods + towers visible
    scene(f'{T}_servo_bay_cutaway.png', 'Servo bay (M3, lid removed): 2 wing servos hang from the upper shelf; rods exit through grease-packed tubes at z 44 into the root towers',
          cam=[(250, -420, 330), (470, 0, 30), (0, 0, 1)], zoom=2.6, op_hull=0.28, skip=('M3_hatch', 'M1', 'M5', 'T0', 'T1', 'T2', 'F1', 'F2', 'M2_'),
          extra=lambda p: servo_boxes(p))
    if os.path.exists(HYD):
        H = json.load(open(HYD)); d, th = H['upright']['heave_d_mm'], np.radians(H['upright']['trim_deg'])
        def extra(p):
            wb = pv.Box(bounds=(-80, 1050, -420, 420, -70, 0)).rotate_y(-np.degrees(th), point=(0, 0, 0), inplace=False).translate((0, 0, d / np.cos(th)), inplace=False)
            p.add_mesh(wb, color=(0.15, 0.4, 0.85), opacity=0.35)
        s = H['upright_survey_mm']
        t = (f'Rev A hybrid floating at rest, {H["mass_g"]:.0f} g: wing bottom {-s["wing bottom TE (immersion -)"]:.0f} mm under, deck freeboard {s["deck centreline (min)"]:.0f} mm, '
             f'wing servos {s["wing servos: lowest body corner (M3)"]:.0f} mm above water, GM_T {H["GM_T_mm"]:.0f} mm')
        scene(f'{T}_waterline_side.png', t, extra=extra, cam=[(480, 3000, 20), (480, 0, 20), (0, 0, 1)], zoom=1.5)
        scene(f'{T}_waterline_front.png', 'Rev A hybrid - waterline from ahead (foam wing + floats are solid buoyancy)', extra=extra, cam=[(-3000, 0, 40), (480, 0, 40), (0, 0, 1)], zoom=1.6)
    section()

def section():
    import trimesh, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle, Polygon as MP
    xc = 0.5 * (HY['servo_x_ail'] + HY['servo_x_flap'])
    fig, ax = plt.subplots(figsize=(14, 7.5))
    for k, v in M.items():
        if not (v['bbox'][0] < xc < v['bbox'][3]) or v['kind'] == 'ref': continue
        m = trimesh.load(os.path.join(OUT, 'stl', v['file'] + '.stl'))
        sec = m.section(plane_origin=[xc, 0, 0], plane_normal=[1, 0, 0])
        if sec is None: continue
        for ent in sec.discrete: ax.fill(ent[:, 1], ent[:, 2], color=colr(k, v), alpha=0.9, lw=0.4, ec='k')
    zb = HY['shelf_z'] - 24
    ax.add_patch(Rectangle((-11.5, zb), 23, 24, fc=(0.1, 0.25, 0.75), alpha=0.5, ec='b')); ax.text(-11, zb + 10, 'ES08MA II\n(hangs from shelf)', color='w', fontsize=8)
    ax.plot([-8, 8], [zb - 3, zb - 3], color='k', lw=3); ax.text(-8, zb - 8, 'servo horn', fontsize=8)
    for s in (1, -1):
        ax.plot([s * 6, s * 36.5], [HY['z_exit'], HY['z_exit']], 'k-', lw=1.5)
        ax.add_patch(Rectangle((min(s * 21, s * 30), HY['z_exit'] - 1.5), 9, 3, fc='gold', ec='k')); 
        ax.plot([s * 37, s * 37], [HY['z_exit'] - 2, 4.5], 'k-', lw=1.5)
        ax.plot([s * 33, s * 37, s * 33], [HY['z_exit'], HY['z_exit'] - 2, HY['z_exit'] - 4], color='r', lw=2)
        ax.plot(s * 37, 4.5, 'ro')
    ax.text(14, HY['z_exit'] + 2.5, 'brass stuffing tube\n(grease-packed)', fontsize=8)
    ax.text(38, 26, 'vertical rod\nin root tower\n(free-flooding)', fontsize=8)
    ax.text(38, 46, 'bellcrank', color='r', fontsize=8)
    ax.text(38, 2, 'torque-rod horn\n(inside wing root)', fontsize=8)
    if os.path.exists(HYD):
        H = json.load(open(HYD)); s_ = H['upright_survey_mm']; wl = s_['rod exits / stuffing tubes (hull side, z %.0f)' % HY['z_exit']]
        zw = HY['z_exit'] - wl
        ax.axhline(zw, color=(0.1, 0.4, 0.9), lw=2); ax.fill_between([-80, 80], -15, zw, color=(0.15, 0.4, 0.85), alpha=0.15)
        ax.text(-78, zw + 1, f'static waterline (z ~ {zw:.0f} mm): servos {s_["wing servos: lowest body corner (M3)"]:.0f} mm, rod exits {wl:.0f} mm above', color=(0.1, 0.3, 0.8), fontsize=9)
    ax.set_aspect('equal'); ax.set_xlim(-80, 80); ax.set_ylim(-15, 95); ax.grid(alpha=.3)
    ax.set_xlabel('y [mm]'); ax.set_ylabel('z [mm] (wing bottom = 0)')
    ax.set_title(f'Section x = {xc:.0f} mm: splash-proof servo bay, wet linkage outside the hull (no hull penetrations below the waterline)')
    fig.tight_layout(); fig.savefig(os.path.join(RD, f'{G.TAG}_servo_bay_section.png'), dpi=120); print('wrote section')

if __name__ == '__main__':
    main()
