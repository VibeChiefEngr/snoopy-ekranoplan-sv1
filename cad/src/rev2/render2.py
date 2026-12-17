"""Rev 2 renders: assembled, exploded, pavement-gear stance, wand detail (pyvista offscreen)."""
import os, sys, json
import numpy as np, pyvista as pv
pv.OFF_SCREEN = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ROOT = os.path.join(HERE, '../..'); OUT = os.path.join(ROOT, 'cad_out_rev2'); RD = os.path.join(ROOT, 'renders')
M = json.load(open(os.path.join(OUT, 'manifest.json')))
import params2 as P

def scene(fname, title, exploded=False, film=True, skip=(), only=None, cam=None, zoom=1.2, labels=False, ground=None, size=(2400, 1500)):
    p = pv.Plotter(off_screen=True, window_size=size); p.set_background('white')
    for m in M['parts']:
        if any(m['name'].startswith(s) for s in skip): continue
        if only and not any(m['name'].startswith(s) for s in only): continue
        if m['skin'] and not film: continue
        mesh = pv.read(os.path.join(OUT, m['stl']))
        if exploded: mesh = mesh.translate(m['explode'], inplace=False)
        op = 0.28 if m['skin'] else (m.get('opacity') or 1.0)
        p.add_mesh(mesh, color=m['color'], opacity=op, specular=0.2)
        if labels and not m['skin'] and not m['name'].startswith('cots'):
            p.add_point_labels([np.array(mesh.center)], [m['name']], font_size=11, point_size=1, shape_opacity=0.6,
                               always_visible=True, text_color='black', shape_color='white')
    if ground is not None:
        th = np.radians(P.GEAR['pitch_deg'])
        pl = pv.Box(bounds=(-400, 1900, -700, 700, -3, 0)).rotate_y(-np.degrees(th), point=(0, 0, 0), inplace=False)
        pl = pl.translate((0, 0, P.ground_z(0)), inplace=False)
        p.add_mesh(pl, color=(0.30, 0.30, 0.32), opacity=1.0)
    p.add_text(title, font_size=12, color='black')
    p.camera_position = cam or [(-1500, -2100, 1500), (800, 0, 120), (0, 0, 1)]
    p.enable_parallel_projection(); p.reset_camera(); p.camera.zoom(zoom)
    p.screenshot(os.path.join(RD, fname)); p.close(); print('wrote', fname)

if __name__ == '__main__':
    gear = ('gear_', 'cots_wheel', 'cots_gear')
    scene('rev2_assembled_view.png', 'Orlyonok A-90 1:30 rev 2 - assembled (water config; film translucent)', skip=gear)
    scene('rev2_exploded_view.png', 'Orlyonok rev 2 - exploded take-apart assembly', exploded=True, film=False, labels=True, zoom=0.85, cam=[(-1500, -2100, 1800), (800, 0, 300), (0, 0, 1)])
    scene('rev2_side_view.png', 'Rev 2 side (port) view', skip=gear, cam=[(800, 3000, 150), (800, 0, 150), (0, 0, 1)], zoom=1.6)
    scene('rev2_pavement_gear.png', 'Rev 2 pavement test config: gear bolted on, 5.5 deg stance, TE clearance 50 mm, wand removed (or tip-wheel)',
          skip=('wand', 'cots_wand'), ground=True, cam=[(750, 3000, 0), (750, 0, 0), (-0.0958, 0, 0.9954)], zoom=1.15)
    scene('rev2_wand_detail.png', 'Ride-height wand on the port float (potted AS5600 pod, magnet hub, 3 mm carbon rod, planing skid)',
          only=('float_L', 'wand', 'cots_wand', 'wing_panel_L'), film=True,
          cam=[(1250, 900, 250), (1050, 545, 0), (0, 0, 1)], zoom=3.0, size=(1800, 1300))
