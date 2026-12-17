"""Fits that the pairwise report masks (pair already CLASH/contact): pack body vs shoe walls/bail, servo case vs shelf notch,
contra rotor vs firewall bore, ear tips vs nacelle skin, GPS vs lid, camera vs intake blisters."""
import sys, os, importlib.util, cadquery as cq
from cadquery import Vector as V
H = os.path.abspath(os.path.dirname(__file__) + '/..')
spec = importlib.util.spec_from_file_location('A', '$HOME/agent-data/workflows/vendor-step-assembly/scripts/assemble.py')
A = importlib.util.module_from_spec(spec); sys.path.insert(0, os.path.dirname(spec.origin)); spec.loader.exec_module(A)
it = {i['name']: i['shape'] for i in A.load_placements(sys.argv[1] if len(sys.argv) > 1 else H + '/placements.csv', H)}
bn = [n for n in it if n.startswith('BATT')][0]
bb = it[bn].BoundingBox()
body = cq.Solid.makeBox(bb.xmax - 0 - (bb.xmin + 30), bb.ylen, bb.zlen, V(bb.xmin + 30, bb.ymin, bb.zmin))  # pack body without leads
def d(a, b):
    i = a.intersect(b); v = i.Volume()
    if v > 1e-3:
        q = i.BoundingBox(); return f'OVERLAP {v:.1f} mm3 @x {q.xmin:.1f}..{q.xmax:.1f} y {q.ymin:.1f}..{q.ymax:.1f} z {q.zmin:.1f}..{q.zmax:.1f}'
    return f'gap {A.min_distance(a, b):.2f} mm'
sh = it['PETG_battery_shoe']
print('pack body vs shoe:', d(body, sh))
for zlo, nm in ((24, 'shoe below bail (z<54)'),):
    pass
bail = sh.intersect(cq.Solid.makeBox(20, 60, 30, V(354, -30, 50)))
walls = sh.intersect(cq.Solid.makeBox(120, 60, 25, V(300, -30, 28)))
print('pack body top vs shoe bail:', d(body, bail), '| pack body sides vs shoe walls:', d(body, walls))
print('pack body vs cradle:', d(body, it['PETG_battery_cradle_avionics_deck']), '| vs H2:', d(body, it['H2_battery_avionics_bay']), '| vs lid:', d(body, it['LID_battery_hatch']))
for s in ('SERVO_aileron', 'SERVO_flap'):
    b = it[s].BoundingBox(); case = cq.Solid.makeBox(11.5, 23, 15.4, V(b.xmin, -11.5, 46.5))
    print(s, 'case (below tabs) vs H4a shelf:', d(case, it['H4a_servo_bay']), '| case vs servo hatch lid:', d(it[s], it['LID_servo_hatch']))
x0 = 975.0
rotor = cq.Solid.makeCylinder(13.9, 15.4, V(x0, 0, 311.25), V(1, 0, 0))
print('CR2805 rear rotor vs nacelle_cr2805:', d(rotor, it['T0c_nacelle_cr2805']))
ears = it['CONTRA_CR2805'].intersect(cq.Solid.makeBox(1.3, 60, 60, V(973.7, -30, 281.25)))
outer = cq.Solid.makeCylinder(20.625, 1.3, V(973.7, 0, 311.25), V(1, 0, 0))
print('CR2805 flange/ears outside the nacelle OD (proud volume):', round(ears.cut(outer).Volume(), 2), 'mm3')
print('GPS vs lid:', d(it['GPS_M10Q'], it['LID_battery_hatch']), '| GPS vs H2:', d(it['GPS_M10Q'], it['H2_battery_avionics_bay']))
print('UBEC vs shoe:', d(it['UBEC_5A'], sh), '| UBEC vs pack:', d(it['UBEC_5A'], it[bn]))
print('ESC vs cradle:', d(it['ESC_4in1'], it['PETG_battery_cradle_avionics_deck']), '| FC vs H2:', d(it['FC_F405_wing_mini'], it['H2_battery_avionics_bay']), '| FC vs H1b:', d(it['FC_F405_wing_mini'], it['H1b_edf_camera']))
print('EDF_L vs H1a:', d(it['EDF_L'], it['H1a_bow']), '| EDF_L vs ballast pod:', d(it['EDF_L'], it['BALLAST_POD_nose']))
print('pod vs H1b:', d(it['BALLAST_POD_nose'], it['H1b_edf_camera']), '| cap vs H1b:', d(it['BALLAST_POD_cap'], it['H1b_edf_camera']), '| cap vs H1a:', d(it['BALLAST_POD_cap'], it['H1a_bow']))
for s, f in (('SERVO_rudder', 'T0_fin_lower'), ('SERVO_elevator', 'T0_fin_upper')):
    b = it[s].BoundingBox(); print(s, 'bbox y', round(b.ymin, 2), round(b.ymax, 2))
