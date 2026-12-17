"""first_print renders: seg1 rear face, seg2 front face, seg1+seg2 exploded along X, port/plug close-up, gear-off hull belly, gear-on."""
import os, sys, json
import numpy as np, pyvista as pv
pv.OFF_SCREEN = True
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')); OUT = ROOT + '/cad_out_rev2'; RD = ROOT + '/first_print'
M = {p['name']: p for p in json.load(open(OUT + '/manifest.json'))['parts']}
def mesh(n): return pv.read(OUT + '/' + M[n]['stl'])
def shot(fn, meshes, cam, title, zoom=1.0, size=(2200, 1500), ortho=True):
    p = pv.Plotter(off_screen=True, window_size=size); p.set_background('white')
    for m, col, op in meshes:
        p.add_mesh(m, color=col, opacity=op, specular=0.25, smooth_shading=False, show_edges=False)
        try: p.add_mesh(m.extract_feature_edges(boundary_edges=True, feature_angle=35, manifold_edges=False, non_manifold_edges=False), color='black', line_width=1.2)
        except Exception: pass
    p.enable_eye_dome_lighting() if False else None
    p.add_text(title, font_size=11, color='black'); p.camera_position = cam
    if ortho: p.enable_parallel_projection()
    p.reset_camera(); p.camera.zoom(zoom); p.screenshot(RD + '/' + fn); p.close(); print('wrote', fn)
HULL = (0.80, 0.82, 0.86); A = (0.2, 0.55, 0.9)
s1, s2 = mesh('hull_seg1'), mesh('hull_seg2')
shot('render1_seg1_rear_face.png', [(s1, HULL, 1)], [(560, 190, 190), (150, 0, 80), (0, 0, 1)],
     'hull_seg1 rear face (view from aft): joint 1 is reversed - 4 heat-set pockets in cone bosses, 2 d4.4 dowel sockets, groove interrupted around the deep screws', zoom=1.0, ortho=False)
shot('render2_seg2_front_face.png', [(s2, HULL, 1)], [(-380, 190, 190), (160, 0, 90), (0, 0, 1)],
     'hull_seg2 front face (view from forward): 4 M3 clearance holes, 2 dowel pins, 2 mm tongue with stepped lead-in (joint 1: heads sit here)', zoom=1.0, ortho=False)
shot('render3_seg1_seg2_exploded.png', [(s1.translate((-45, 0, 0), inplace=False), HULL, 1), (s2.translate((45, 0, 0), inplace=False), (0.75, 0.8, 0.9), 1)],
     [(-500, -900, 650), (160, 0, 80), (0, 0, 1)], 'hull_seg1 + hull_seg2 exploded 90 mm along X (as they mate)', zoom=1.1)

ORG = (1.0, 0.45, 0.05)
pj1 = mesh('hull_plug_J1')
shot('render3b_seg1_seg2_exploded_top.png', [(s1.translate((-45, 0, 0), inplace=False), HULL, 1), (s2.translate((45, 0, 0), inplace=False), (0.75, 0.8, 0.9), 1), (pj1.translate((45, 0, 0), inplace=False), ORG, 1)],
     [(160, -1100, 60), (160, 0, 80), (0, 0, 1)], 'seg1 + seg2 exploded - side view (J1 access ports + their plugs, orange, on the seg2 skin at x=178)', zoom=1.1)
s3 = mesh('hull_seg3'); pj2 = mesh('hull_plug_J2')
shot('render4_access_ports_J2_plugs.png', [(s2, HULL, 1), (s3, (0.75, 0.8, 0.9), 1), (pj2, ORG, 1), (mesh('hull_plug_J1'), ORG, 1)],
     [(370, -700, -250), (370, 0, 70), (0, 0, 1)], 'access ports (d9) at joints 1 and 2 with press-in plugs (orange) - seen from port/below', zoom=1.8)
s7 = mesh('hull_seg7'); y = mesh('gear_main_yoke'); bp = mesh('gear_blank_plugs')
shot('render5_gear_on.png', [(s7, HULL, 1), (y, (0.55, 0.35, 0.75), 1), (mesh('hull_seg6'), HULL, 1)], [(1220, 0, -900), (1220, 0, 20), (1, 0, 0)],
     'removable main gear ON: yoke clamped by 4 x M3x12 into inserts, 2 locating pins (asymmetric)', zoom=2.0)
shot('render6_gear_off.png', [(s7, HULL, 1), (bp.clip_box([1100, 1300, -100, 100, -100, 100], invert=False), ORG, 1), (mesh('hull_seg6'), HULL, 1)], [(1220, 0, -900), (1220, 0, 20), (1, 0, 0)],
     'gear OFF: clean hull belly, main-gear blanking plugs (orange) in the 4 screw + 2 pin holes (nose-mount plugs not in view)', zoom=2.0)
