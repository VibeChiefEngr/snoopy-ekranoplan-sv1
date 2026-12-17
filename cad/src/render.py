"""Offscreen renders (pyvista): assembled view + exploded view + hull print-split view."""
import os, sys, json
import numpy as np, pyvista as pv
pv.OFF_SCREEN = True
ROOT = os.path.join(os.path.dirname(__file__), '..')
M = json.load(open(os.path.join(ROOT, 'cad_out/manifest.json')))
OUT = os.path.join(ROOT, 'renders')

def load(m, offset=(0, 0, 0)):
    mesh = pv.read(os.path.join(ROOT, m['stl']))
    if offset is not None:
        mesh = mesh.translate(offset, inplace=False)
    return mesh

def scene(exploded, fname, title, show_film):
    p = pv.Plotter(off_screen=True, window_size=(2400, 1500))
    p.set_background('white')
    for m in M['parts']:
        if m['skin'] and not show_film:
            continue
        off = m['explode'] if exploded else (0, 0, 0)
        mesh = load(m, off)
        p.add_mesh(mesh, color=m['color'], opacity=0.28 if m['skin'] else 1.0, smooth_shading=False,
                   specular=0.2, show_edges=False)
        if exploded and not m['skin']:
            c = np.array(mesh.center); 
            p.add_point_labels([c + np.array([0, 0, 0])], [m['name']], font_size=16, point_size=1, shape_opacity=0.6,
                               always_visible=True, text_color='black', shape_color='white')
    p.add_text(title, font_size=12, color='black')
    p.camera_position = [(-1500, -2100, 1500), (950, 0, 80), (0, 0, 1)]
    p.camera.zoom(1.25 if not exploded else 1.05)
    p.enable_parallel_projection()
    p.screenshot(os.path.join(OUT, fname))
    p.close()
    print('wrote', fname)

if __name__ == '__main__':
    scene(False, 'assembled_view.png', 'Orlyonok A-90 1:30 - assembled (film translucent)', True)
    scene(True, 'exploded_view.png', 'Orlyonok A-90 1:30 - exploded take-apart assembly', False)
