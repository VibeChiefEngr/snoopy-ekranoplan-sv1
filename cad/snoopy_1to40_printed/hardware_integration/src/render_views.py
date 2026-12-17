"""pyvista off-screen renders of the hardware-integration assembly (cutaway at y=0, port half of the airframe removed)."""
import sys, os, csv, hashlib, importlib.util
import numpy as np, pyvista as pv, cadquery as cq
H = os.path.abspath(os.path.dirname(__file__) + '/..')
spec = importlib.util.spec_from_file_location('A', '$HOME/agent-data/workflows/vendor-step-assembly/scripts/assemble.py')
A = importlib.util.module_from_spec(spec); sys.path.insert(0, os.path.dirname(spec.origin)); spec.loader.exec_module(A)
pv.OFF_SCREEN = True
placements = sys.argv[1] if len(sys.argv) > 1 else H + '/placements.csv'
clash_csv = sys.argv[2] if len(sys.argv) > 2 else H + '/asm_out/clash_report.csv'
tag = sys.argv[3] if len(sys.argv) > 3 else ''
items = A.load_placements(placements, H)
bad = set()
if os.path.exists(clash_csv):
    for r in csv.DictReader(open(clash_csv)):
        if r['status'].startswith('CLASH'):
            for n in (r['a'], r['b']):
                bad.add(n)
CUT = lambda n: n.startswith(('H1', 'H2', 'H3', 'H4', 'H5', 'LID', 'T0', 'W1L', 'W2L', 'CAL', 'CFL', 'FL', 'PETG_battery', 'PETG_wing_key_L', 'PETG_horn_aileron_L', 'PETG_horn_flap_L', 'BALLAST'))
meshes = []
for it in items:
    key = hashlib.md5((it['name'] + it['part'] + str(it['shape'].BoundingBox().center)).encode()).hexdigest()[:10]
    f = f'{H}/mesh_cache/{it["name"]}_{key}.stl'
    if not os.path.exists(f):
        cq.exporters.export(cq.Workplane().add(it['shape']), f, tolerance=0.15, angularTolerance=0.2)
    m = pv.read(f)
    af = it['group'] in ('airframe', 'nacelle', 'ballast')
    if CUT(it['name']):
        m = m.clip(normal=(0, 1, 0), origin=(0, 0.01, 0), invert=True)   # keep y < 0 (starboard)
    if m.n_points == 0: continue
    meshes.append((it['name'], m, it['color'] or '#cccccc', af))
print('meshes', len(meshes), 'clash parts', sorted(bad))
WING = ('W1', 'W2', 'CAL', 'CAR', 'CFL', 'CFR', 'FLa', 'FLb', 'FRa', 'FRb')
def shot(fn, focal, pos, up=(0, 0, 1), zoom=1.0, xr=None, title='', hide=()):
    p = pv.Plotter(off_screen=True, window_size=(1800, 1100)); p.set_background('white')
    for n, m, c, af in meshes:
        if any(n.startswith(h) for h in hide): continue
        if xr is not None:
            b = m.bounds
            if b[1] < xr[0] or b[0] > xr[1]: continue
        col = c
        if n in bad and not af: col = '#ff2020'
        p.add_mesh(m, color=col, opacity=0.35 if af and not n.startswith(('PETG', 'BALLAST', 'T0c_nacelle')) else 1.0,
                   smooth_shading=False, show_edges=False)
    p.camera.focal_point = focal; p.camera.position = pos; p.camera.up = up; p.camera.zoom(zoom)
    p.add_text(title, font_size=11, color='black')
    p.enable_parallel_projection() if zoom == 'ortho' else None
    p.screenshot(f'{H}/renders/{fn}{tag}.png'); p.close(); print('wrote', fn)
shot('overall_cutaway', (650, 0, 150), (650, -2600, 700), zoom=1.25, title='Snoopy 1:40 v6 - cutaway (port half removed), 7x5 contra discs, red = clash')
shot('closeup_bow_edf_bay', (160, 0, 85), (60, -420, 260), zoom=1.0, xr=(0, 300), title='Bow v6: ballast pod, 2x 30 mm EDF in channels (lead notches), RunCam Thumb cradle', hide=WING)
shot('closeup_battery_bay', (350, 0, 60), (280, -430, 260), zoom=1.0, xr=(230, 470), title='Battery bay v6: 3S1300 in shoe, XT60 cage, ESC/FC stack, RX (antenna up), UBEC, GPS shelf', hide=WING)
shot('closeup_servo_bay', (730, 0, 45), (660, -260, 220), zoom=1.0, xr=(660, 800), title='Servo bay v6: side-mounted aileron + flap servos on webs, pushrods to torque horns (no bellcranks)', hide=WING)
shot('closeup_tail_contra', (1040, 0, 250), (900, -650, 420), zoom=1.0, xr=(900, 1250), title='Tail v6: fin servo pockets + cap fairings, T0b at -2.5 deg + shims, CR2805 nacelle, 7x5 discs', hide=WING + ('T1', 'T2', 'T3', 'E1', 'E2'))
