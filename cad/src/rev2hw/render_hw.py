"""three views of the rev 2.1 hardware assembly (pyvista off-screen): assembled, avionics bay close-up, tail drive close-up"""
import sys; sys.path[:0] = ['src/rev2hw']
from hw_common import *
import pyvista as pv
pv.OFF_SCREEN = True
OUT = os.path.join(CAD, 'cad_out_rev2'); RD = os.path.join(CAD, 'renders')
L, _ = load_layout(os.environ.get('HW_LAYOUT')); man = json.load(open(os.path.join(OUT, 'manifest.json')))
GCOL = dict(servo=(0.95, 0.35, 0.1), fastener=(0.85, 0.85, 0.2), gland=(0.1, 0.7, 0.8), seal=(0.05, 0.05, 0.05), avionics=(0.85, 0.1, 0.55), phase3=(0.6, 0.2, 0.8),
            battery=(0.2, 0.3, 0.9), propulsion=(0.9, 0.1, 0.1), wand=(0.95, 0.6, 0.0), gear=(0.3, 0.3, 0.3), camera=(0.1, 0.8, 0.3), sensor=(0.9, 0.9, 0.1))
def pdata(v, f):
    return pv.PolyData(np.asarray(v), np.hstack([np.full((len(f), 1), 3), np.asarray(f)]).ravel())
HW = []
for it in L['items']:
    if it['proxy']: continue
    for v, f in world_meshes(it): HW.append((it, pdata(v, f)))
def scene(fname, title, struct_op, skip=(), clip=None, cam=None, zoom=1.0, hw_filter=None, size=(2400, 1500), only_struct=None):
    p = pv.Plotter(off_screen=True, window_size=size); p.set_background('white')
    for m in man['parts']:
        if m['name'].startswith('cots_') or any(m['name'].startswith(s) for s in skip): continue
        if only_struct and not any(m['name'].startswith(s) for s in only_struct): continue
        mesh = pv.read(os.path.join(OUT, m['stl']))
        if clip is not None: mesh = mesh.clip_box(clip, invert=False)
        if mesh.n_points == 0: continue
        p.add_mesh(mesh, color=(0.75, 0.75, 0.78), opacity=0.05 if m['skin'] else struct_op, specular=0.1)
    for it, mesh in HW:
        if hw_filter is not None and not hw_filter(it): continue
        p.add_mesh(mesh, color=GCOL.get(it['group'], (0.5, 0.5, 0.5)), specular=0.3)
    p.add_text(title, font_size=12, color='black')
    p.camera_position = cam; p.enable_parallel_projection(); p.reset_camera(); p.camera.zoom(zoom)
    p.screenshot(os.path.join(RD, fname)); p.close(); print('wrote', fname)
gear = ('gear_',)
bx = lambda it: True
scene('rev21_hw_bay.png', 'Sealed avionics bay (x 822-982): lid removed - ESC on heatsink wall, FC, PAB, UBEC, SiK, RP1, ASPD, DLVR, Pi 5 (Phase 3), glands, 17 lid inserts',
      0.35, skip=('lid_elec', 'hatch2'), only_struct=('bay_elec','esc_heatsink_plate','hull_seg5','hull_seg4','hatch2'), clip=[780, 1020, -80, 80, 40, 200],
      cam=[(500, -700, 650), (900, 0, 85), (0, 0, 1)], zoom=2.2, hw_filter=lambda it: 800 <= it['M'][0][3] <= 1000 and 40 <= it['M'][2][3] <= 160 and it['group'] in ('avionics', 'phase3', 'gland', 'fastener', 'seal', 'sensor'))
scene('rev21_hw_tail.png', 'Tail drive: Himax CR2816 contra motor on the firewall, APC 8x6E/8x6EP props + spinner, RunCam on the nacelle, CANnode, rudder servo, MB7040 under the tailplane',
      0.45, skip=('lid','hatch'), only_struct=('tail_nacelle','nacelle_pylon','fin_structure','tailplane_structure','hull_seg7','hull_seg8','hull_seg6'), clip=[1180, 1760, -200, 200, -10, 480],
      cam=[(900, -1300, 700), (1450, 0, 120), (0, 0, 1)], zoom=3.0, hw_filter=lambda it: it['M'][0][3] > 1180 and it['group'] not in ('gear',) )
