s = open('render60h.py').read()
s = s.replace("snoopy_1to60_revA_hybrid'", "snoopy_1to60_revA_hybrid_h2'").replace("'exports_hybrid')", "'exports_hybrid_h2')").replace("hydrostatics_revA_hybrid.json", "hydrostatics_revA_hybrid_h2.json")
s = s.replace("""    if v['kind'] == 'ref': return REF""", """    if k.startswith('BAT_ref_pack'): return (0.25, 0.55, 0.9)
    if k.startswith('BAT_ref_XT90'): return (0.85, 0.1, 0.1)
    if k.startswith('BAT_cam') or k.startswith('BAT_shoe'): return (0.15, 0.7, 0.45)
    if v['kind'] == 'ref': return REF""")
s = s.replace("""            if v['kind'] == 'sled': d = d + np.array([0, 0, -50])""", """            if v['kind'] == 'sled': d = d + np.array([0, 0, -50])
            if k.startswith('BAT_shoe') or k.startswith('BAT_ref_pack') or k.startswith('BAT_ref_XT90_plug'): d = np.array([0, 0, 60.0])
            if k.startswith('BAT_ref_XT90_socket'): d = np.array([0, 0, -50.0])
            if k.startswith('BAT_cam'): d = np.array([0, 0, 95.0])
            if k.startswith('M3_H3'): d = np.array([0, 0, 90.0])
            if k.startswith('M3_H4'): d = np.array([0, 0, 90.0])""")
s = s.replace("            if k.startswith('M3_hatch'): d = np.array([0, 0, 90])\n", "")
s = s.replace("skip=('M3_hatch', 'M1',", "skip=('M3_H4_hatch', 'M3_H3', 'BAT_', 'M1',")
# battery swap scene + section
s = s.replace("    section()\n\ndef section():", """    swap_scene(); battery_section(); section()

def swap_scene():
    T = G.TAG; lift = 55.0
    def ex(p):
        pass
    p = pv.Plotter(off_screen=True, window_size=(2400, 1500)); p.set_background('white')
    for k, v in M.items():
        if not (k.startswith('M3_hull') or k.startswith('BAT_') or k.startswith('M3_H') or k.startswith('W0') or k.startswith('M2_hull')): continue
        m = mesh_of(k); mod = v['module']; op = 1.0
        if k.startswith('M3_hull') or k.startswith('M2_hull') or k.startswith('W0'): op = 0.22
        if k.startswith('M3_H3') or k.startswith('BAT_cam'): m = m.translate((0, 0, 70 + lift), inplace=False)
        if k.startswith('M3_H4'): m = m.translate((0, 0, 20), inplace=False)
        if k.startswith('BAT_shoe') or k.startswith('BAT_ref_pack') or k.startswith('BAT_ref_XT90_plug'): m = m.translate((0, 0, lift), inplace=False)
        p.add_mesh(m, color=colr(k, v), opacity=op, specular=0.25)
    p.add_text('Battery quick-swap (H3 hatch open): cams turned 90 deg, lid lifted, shoe + pack + XT90 plug pulled straight up by the pinch tab; cradle + floating XT90 socket stay fixed', font_size=11, color='black')
    p.camera_position = [(180, -420, 330), (415, 0, 70), (0, 0, 1)]
    p.enable_parallel_projection(); p.reset_camera(); p.camera.zoom(3.0)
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
    ax.annotate('XT90 socket in 1 mm floating cage\\n(plug enters 9 mm vertically as the shoe seats)', (B_['xc'], B_['zs'] + 8), (338, 80), arrowprops=dict(arrowstyle='->'), fontsize=8)
    ax.annotate('pinch tab (10 mm)', (xcp - 14 + 0, B_['tab_top'] - 2), (372, 88), arrowprops=dict(arrowstyle='->'), fontsize=8)
    ax.annotate('3S 1000 pack\\n62 x 29 x 28 mm', (xcp, B_['pack_cz']), (430, 24), arrowprops=dict(arrowstyle='->'), fontsize=8)
    for xcam in HY['cam_x']: ax.annotate('cam latch', (xcam, 83), (xcam - 12, 90), arrowprops=dict(arrowstyle='->'), fontsize=8)
    ax.annotate('H4 servo/electronics hatch (separate)', (472, 80), (455, 18), arrowprops=dict(arrowstyle='->'), fontsize=8)
    ax.annotate('hard stop: shoe plate on cradle', (xcp + 30, B_['zp']), (440, 30), arrowprops=dict(arrowstyle='->'), fontsize=8)
    draw(axs[1], [xcp, 0, 0], [1, 0, 0], 1, 2)
    ax = axs[1]; ax.set_aspect('equal'); ax.set_xlim(-34, 34); ax.set_ylim(15, 92); ax.grid(alpha=.3)
    ax.set_xlabel('y [mm]'); ax.set_title(f'Section x = {xcp:.0f} mm (pack centre): 43.6 mm opening, 36 mm shoe, bail posts + pinch tab, cam bar under the ledge')
    fig.tight_layout(); fig.savefig(os.path.join(RD, f'{G.TAG}_battery_swap_section.png'), dpi=120); print('wrote battery section')

def section():""")
open('render60h2.py', 'w').write(s)
b = open('bedfit60h.py').read().replace("exports_hybrid'", "exports_hybrid_h2'").replace("revA_hybrid_bedfit", "revA_hybrid_h2_bedfit")
open('bedfit60h2.py', 'w').write(b)
