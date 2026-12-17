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
    meshes.append((it['name'], m, it['color'] or '#cccccc', af, CUT(it['name'])))
print('meshes', len(meshes), 'clash parts', sorted(bad))
WING = ('W1', 'W2', 'CAL', 'CAR', 'CFL', 'CFR', 'FLa', 'FLb', 'FRa', 'FRb')
def shot(fn, focal, pos, up=(0, 0, 1), zoom=1.0, xr=None, title='', hide=(), cut=True, side=-1):
    p = pv.Plotter(off_screen=True, window_size=(1800, 1100)); p.set_background('white')
    for n, m, c, af, cu in meshes:
        if cut and cu:
            m = m.clip(normal=(0, 1, 0), origin=(0, 0.01, 0), invert=(side < 0))
            if m.n_points == 0: continue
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
    p.screenshot(f'{H}/renders_v6/{fn}{tag}.png'); p.close(); print('wrote', fn)

shot('v64_avionics_bay', (330, 0, 50), (330, -330, 140), zoom=1.3, xr=(235, 460), hide=WING, title='v6.4: avionics bay - ARK ESC/FC/PAB stack x 267, 3S Ver.2.0 pack 78x39x19 in the widened shoe, Pololu BEC on the +y wall, RP1, GPS shelf')
shot('v64_avionics_bay_port', (350, 10, 50), (350, 330, 140), zoom=1.5, xr=(235, 460), hide=WING, side=1, title='v6.4 port-side view: Pololu BEC on the +y wall (5 mm gap) beside the 78x39x19 pack and the widened shoe')
shot('v64_tof_section', (640, -40, 6), (640, -140, 70), zoom=2.4, xr=(590, 690), hide=('FL', 'FR', 'W1R', 'W2R', 'CAR', 'CFR'), title='v6.4: ToF VL53L1X behind the flush PMMA window (starboard wing stub, x 640, y -40)')
shot('v64_wand', (745, 520, 20), (760, 300, 170), zoom=2.2, xr=(600, 850), cut=False, hide=('W1R', 'W2R', 'CAR', 'CFR', 'FR', 'W2L', 'CAL', 'H', 'LID'), title='v6.4: height wand pod + hub + rod + skid on the port float rear, shown at 30 deg')
shot('v64_nose_pitot_reserve', (30, 0, 70), (30, -170, 100), zoom=2.0, xr=(-40, 120), hide=WING, title='v6.4: nose - reserved optional pitot tube path (45x3x3 at z 71) and the lead ballast pod')
shot('v64_overall_cutaway', (650, 0, 100), (500, -2400, 450), zoom=1.2, title='Snoopy 1:40 v6.4: ARK stack, Ver.2.0 pack, BEC, ToF, wand (starboard half cut away)')
