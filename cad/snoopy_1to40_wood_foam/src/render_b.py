import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
import numpy as np, pyvista as pv
pv.OFF_SCREEN = True
C = os.path.join(ROOT, 'cad_out'); R = os.path.join(ROOT, 'renders'); os.makedirs(R, exist_ok=True)
BALSA = (0.93, 0.82, 0.58); PLY = (0.78, 0.60, 0.36); FOAM = (0.75, 0.85, 0.95); PRINT = (0.95, 0.55, 0.15); CARB = (0.12, 0.12, 0.12); XPS = (0.55, 0.75, 0.95)
STYLE = {'formers': (PLY, 1.0), 'keel': (PLY, 1.0), 'longerons': (BALSA, 1.0), 'skin': (FOAM, 0.22), 'printed_nose': (PRINT, 1.0),
         'wing_ribs_ply': (PLY, 1.0), 'wing_ribs_balsa': (BALSA, 1.0), 'wing_bottom_sheet': (BALSA, 0.55), 'wing_controls': ((0.85, 0.75, 0.5), 0.8),
         'wing_sticks': (BALSA, 1.0), 'carbon': (CARB, 1.0), 'tail_ribs': (BALSA, 1.0), 'tail_elev': ((0.85, 0.75, 0.5), 0.8), 'tail_sticks': (BALSA, 1.0),
         'fin_ribs': (BALSA, 1.0), 'fin_posts': (PLY, 1.0), 'rudder': ((0.85, 0.75, 0.5), 0.8), 'floats_xps': (XPS, 0.9)}
V6 = '<repo>/cad/snoopy_1to40_printed/hardware_integration'
def scene(fname, cam, title, size=(2200, 1400), zoom=1.2, extra=None):
    p = pv.Plotter(off_screen=True, window_size=size); p.set_background('white')
    for g, (col, op) in STYLE.items():
        f = os.path.join(C, f'{g}.stl')
        if os.path.exists(f): p.add_mesh(pv.read(f), color=col, opacity=op, specular=0.2, smooth_shading=(g == 'skin'))
    # printed nacelle + stub pylon stand-ins (kept printed in config B)
    nac = pv.Cylinder(center=(1056, 0, 311.25), direction=(1, 0, 0), radius=15.5, height=163); p.add_mesh(nac, color=PRINT)
    p.add_mesh(pv.Box(bounds=(1050, 1130, -3, 3, 271.5, 300)), color=PRINT)
    p.add_text(title, font_size=12, color='black')
    p.camera_position = cam; p.enable_parallel_projection(); p.reset_camera(); p.camera.zoom(zoom)
    p.screenshot(os.path.join(R, fname)); p.close(); print('wrote', fname)
scene('configB_iso_structure.png', [(-500, -1100, 750), (650, 0, 120), (0, 0, 1)], 'Config B concept: lite-ply formers + keel, Depron skin (translucent), balsa ribs, XPS floats; orange = printed', zoom=1.9)
scene('configB_top.png', [(700, 0, 2500), (700, 0, 0), (0, 1, 0)], 'Config B top view: rib layout on the v6 planform (nose left)', size=(2400, 1500), zoom=1.15)
scene('configB_side.png', [(650, -2500, 120), (650, 0, 120), (0, 0, 1)], 'Config B side view: formers at 65-75 mm, keel, fin posts', size=(2400, 900), zoom=2.3)
