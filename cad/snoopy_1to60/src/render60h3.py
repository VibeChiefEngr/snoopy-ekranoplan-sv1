"""Project Snoopy Rev A HYBRID (1:60) renders: assembly, exploded, top, waterline, servo-bay/linkage cutaway + section."""
import os, sys, json
import numpy as np, pyvista as pv
pv.OFF_SCREEN = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import geom60 as G
G.TAG = 'snoopy_1to60_revA_hybrid_h3'
ROOT = os.path.join(HERE, '..'); OUT = os.path.join(ROOT, 'exports_hybrid_h3'); RD = os.path.join(ROOT, 'renders')
M = json.load(open(os.path.join(OUT, 'manifest.json'))); HY = json.load(open(os.path.join(OUT, 'hybrid_params.json')))
HYD = os.path.join(ROOT, '..', '..', 'analysis', 'hydrostatics_1to60', 'results', 'hydrostatics_revA_hybrid_h3.json')
COL = dict(M1=(0.93, 0.93, 0.90), M2=(0.80, 0.86, 0.95), M3=(0.95, 0.85, 0.75), M4=(0.80, 0.92, 0.80), M5=(0.92, 0.80, 0.92),
           W0=(0.98, 0.95, 0.70), T0=(0.75, 0.75, 0.9), hatch=(0.5, 0.5, 0.55))
FOAM = (0.82, 0.93, 0.80); FOAM_CS = (0.62, 0.82, 0.62); REF = (0.15, 0.15, 0.15); PETG = (0.95, 0.55, 0.15)
EXP = dict(M1=(-120, 0, 0), M2=(-60, 0, 0), M3=(0, 0, 0), M4=(60, 0, 140), M5=(120, 0, 160), W0=(0, 0, -110),
           W1=(0, 130, -110), W2=(0, -130, -110), F1=(0, 230, -110), F2=(0, -230, -110), T0=(160, 0, 260), T1=(200, 90, 320), T2=(200, -90, 320), hatch=(0, 0, 90))
def mesh_of(k): return pv.read(os.path.join(OUT, 'stl', M[k]['file'] + '.stl'))
def colr(k, v):
    if k.startswith('BAT_shoe') or k.startswith('BAT_cam'): return (0.15, 0.7, 0.45)
    if v['kind'] == 'sled': return (0.95, 0.45, 0.2)
    if v['kind'] == 'foam': return FOAM_CS if 'control' in v['note'] else FOAM
    if k.startswith('BAT_ref_pack'): return (0.25, 0.55, 0.9)
    if k.startswith('BAT_ref_XT90'): return (0.85, 0.1, 0.1)
    if k.startswith('BAT_cam') or k.startswith('BAT_shoe'): return (0.15, 0.7, 0.45)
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
            if k.startswith('BAT_shoe') or k.startswith('BAT_ref_pack') or k.startswith('BAT_ref_XT90_plug'): d = np.array([0, 0, 60.0])
            if k.startswith('BAT_ref_XT90_socket'): d = np.array([0, 0, -50.0])
            if k.startswith('BAT_cam'): d = np.array([0, 0, 95.0])
            if k.startswith('M3_H3'): d = np.array([0, 0, 90.0])
            if k.startswith('M3_H4'): d = np.array([0, 0, 90.0])
            if k.startswith('M2_hatch'): d = np.array(EXP['M2']) + np.array([0, 0, 70])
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
    scene(f'{T}_iso_assembly.png', 'Project Snoopy Rev A hybrid h3 (frozen baseline) (1:60) - printed hull/fin (colours), EPP foam wing/floats/tail (green), PETG root towers (orange)')
    scene(f'{T}_exploded.png', 'Project Snoopy Rev A hybrid h3 (frozen baseline) - exploded (foam green, carbon/steel rods black, sleds orange)', exploded=True, zoom=1.0,
          cam=[(-700, -1100, 900), (480, 0, 80), (0, 0, 1)])
    scene(f'{T}_top.png', 'Project Snoopy Rev A hybrid h3 (frozen baseline) - top', cam=[(480, 0, 3000), (480, 0, 0), (1, 0, 0)], zoom=1.3)
    # servo bay cutaway: hull translucent, lid off, servos + rods + towers visible
    scene(f'{T}_servo_bay_cutaway.png', 'Servo bay (M3, lid removed): 2 wing servos hang from the upper shelf; rods exit through grease-packed tubes at z 44 into the root towers',
          cam=[(250, -420, 330), (470, 0, 30), (0, 0, 1)], zoom=2.6, op_hull=0.28, skip=('M3_H4_hatch', 'M3_H3', 'BAT_', 'M1', 'M5', 'T0', 'T1', 'T2', 'F1', 'F2', 'M2_'),
          extra=lambda p: servo_boxes(p))
    if os.path.exists(HYD):
        H = json.load(open(HYD)); d, th = H['upright']['heave_d_mm'], np.radians(H['upright']['trim_deg'])
        def extra(p):
            wb = pv.Box(bounds=(-80, 1050, -420, 420, -70, 0)).rotate_y(-np.degrees(th), point=(0, 0, 0), inplace=False).translate((0, 0, d / np.cos(th)), inplace=False)
            p.add_mesh(wb, color=(0.15, 0.4, 0.85), opacity=0.35)
        s = H['upright_survey_mm']
        t = (f'Rev A hybrid h3 (frozen baseline) floating at rest, {H["mass_g"]:.0f} g: wing bottom {-s["wing bottom TE (immersion -)"]:.0f} mm under, deck freeboard {s["deck centreline (min)"]:.0f} mm, '
             f'wing servos {s["wing servos: lowest body corner (M3)"]:.0f} mm above water, GM_T {H["GM_T_mm"]:.0f} mm')
        scene(f'{T}_waterline_side.png', t, extra=extra, cam=[(480, 3000, 20), (480, 0, 20), (0, 0, 1)], zoom=1.5)
        scene(f'{T}_waterline_front.png', 'Rev A hybrid h3 (frozen baseline) - waterline from ahead (foam wing + floats are solid buoyancy)', extra=extra, cam=[(-3000, 0, 40), (480, 0, 40), (0, 0, 1)], zoom=1.6)
    if os.environ.get('ONLY_BAT'): swap_scene(); battery_section(); return
    swap_scene(); battery_section(); section()

def swap_scene():
    T = G.TAG; lift = 38.0
    def ex(p):
        pass
    p = pv.Plotter(off_screen=True, window_size=(2400, 1500)); p.set_background('white')
    for k, v in M.items():
        if not (k.startswith('M3_hull') or k.startswith('BAT_') or k.startswith('M3_H') or k.startswith('W0') or k.startswith('M2_hull')): continue
        m = mesh_of(k); mod = v['module']; op = 1.0
        if k.startswith('M3_hull') or k.startswith('M2_hull') or k.startswith('W0'): op = 0.22
        if k.startswith('M3_H3') or k.startswith('BAT_cam'): m = m.translate((0, 0, 48.0), inplace=False)
        if k.startswith('M3_H4'): m = m.translate((0, 0, 20), inplace=False)
        if k.startswith('BAT_shoe') or k.startswith('BAT_ref_pack') or k.startswith('BAT_ref_XT90_plug'): m = m.translate((0, 0, lift), inplace=False)
        p.add_mesh(m, color=colr(k, v), opacity=op, specular=0.25)
    p.add_text('Battery quick-swap (H3 hatch open): cams turned 90 deg, lid lifted, shoe + pack + XT90 plug pulled straight up by the pinch tab; cradle + floating XT90 socket stay fixed', font_size=11, color='black')
    p.camera_position = [(120, -480, 360), (410, 0, 75), (0, 0, 1)]
    p.enable_parallel_projection(); p.reset_camera(); p.camera.zoom(2.3)
    p.screenshot(os.path.join(RD, f'{T}_battery_swap_open.png')); p.close(); print('wrote swap scene')

def battery_section():
    import trimesh, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    B_ = HY['bat']; xcp = B_['pack_cx']
    fig, axs = plt.subplots(1, 2, figsize=(17, 7.2), gridspec_kw=dict(width_ratios=[2.1, 1]))
    def draw(ax, plane_o, plane_n, hor, ver, only_bat=False):
        for k, v in M.items():
            if v['kind'] == 'foam' or k.startswith(('M1', 'M5', 'T', 'F1', 'F2', 'W1', 'W2')) or 'fin' in k: continue
            if v['kind'] == 'ref' and not k.startswith('BAT_ref'): continue
            m = trimesh.load(os.path.join(OUT, 'stl', v['file'] + '.stl'))
            if not (m.bounds[0][0] - 1 < (plane_o[0] if plane_n[0] else plane_o[1]) < m.bounds[1][0] + 1 if plane_n[0] else m.bounds[0][1] - 1 < plane_o[1] < m.bounds[1][1] + 1): continue
            try: sec = m.section(plane_origin=plane_o, plane_normal=plane_n)
            except Exception: sec = None
            if sec is None: continue
            for ent in sec.discrete:
                ax.fill(ent[:, hor], ent[:, ver], color=colr(k, v), alpha=0.55 if v['kind'] == 'ref' else 0.9, lw=0.4, ec='k')
    draw(axs[0], [0, 0, 0], [0, 1, 0], 0, 2)
    ax = axs[0]; ax.set_aspect('equal'); ax.set_xlim(335, 500); ax.set_ylim(15, 92); ax.grid(alpha=.3)
    ax.set_xlabel('x [mm] (bow -> stern)'); ax.set_ylabel('z [mm]')
    ax.set_title('Longitudinal section y = 0: cradle + floating XT90 socket (fixed) | shoe + pack + XT90 plug (drop-in) | cam latches + lid | servo bay (H4)')
    ax.annotate('XT90 socket in 1 mm floating cage\n(plug enters 9 mm vertically as the shoe seats)', (B_['xc'], B_['zs'] + 8), (338, 80), arrowprops=dict(arrowstyle='->'), fontsize=8)
    ax.annotate('pinch tab (10 mm)', (xcp - 14 + 0, B_['tab_top'] - 2), (372, 88), arrowprops=dict(arrowstyle='->'), fontsize=8)
    ax.annotate('3S 1000 pack\n62 x 29 x 28 mm', (xcp, B_['pack_cz']), (430, 24), arrowprops=dict(arrowstyle='->'), fontsize=8)
    for xcam in HY['cam_x']: ax.annotate('cam latch', (xcam, 83), (xcam - 12, 90), arrowprops=dict(arrowstyle='->'), fontsize=8)
    ax.annotate('H4 servo/electronics hatch (separate)', (472, 80), (455, 18), arrowprops=dict(arrowstyle='->'), fontsize=8)
    ax.annotate('hard stop: shoe plate on cradle', (xcp + 30, B_['zp']), (440, 30), arrowprops=dict(arrowstyle='->'), fontsize=8)
    draw(axs[1], [xcp, 0, 0], [1, 0, 0], 1, 2)
    ax = axs[1]; ax.set_aspect('equal'); ax.set_xlim(-34, 34); ax.set_ylim(15, 92); ax.grid(alpha=.3)
    ax.set_xlabel('y [mm]'); ax.set_title(f'Cross-section x = {xcp:.0f} mm: 43.6 mm opening, 36 mm shoe', fontsize=10)
    fig.tight_layout(); fig.savefig(os.path.join(RD, f'{G.TAG}_battery_swap_section.png'), dpi=120); print('wrote battery section')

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
