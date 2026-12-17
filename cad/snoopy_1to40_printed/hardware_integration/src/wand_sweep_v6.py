"""Wand sweep clash check: rod/cap/hub/skid through the full travel (phi -10..65 deg, plus the fold-back park at -30 deg) vs every static part within reach."""
import cadquery as cq, math, json, os, csv
from cadquery import Vector as V
H = os.path.abspath(os.path.dirname(__file__) + '/..'); P = H + '/v6_parts/'
M = json.load(open(P + 'v6_parts.json'))['_wand']; PX, PZ = M['pivot']; L = M['L']; PHI0 = M['phi_drawn']
ld = lambda f: cq.importers.importStep(f).val()
EX = H + '/../exports_semi/step/snoopy_1to40_printed_semi_'
stat = {'FLb_float_tail': ld(EX + 'FLb_float_tail.step'), 'FLa_float_nose': ld(EX + 'FLa_float_nose.step'), 'W2L_wing_outboard': ld(H + '/regen_v6/W2L_wing_outboard.step'),
        'CAL_aileron': ld(EX + 'CAL_aileron.step'), 'T3L_tailplane_outboard': ld(H + '/regen_v6/T3L_tailplane_outboard.step'), 'E2L_elevator_outboard': ld(H + '/regen_v6/E2L_elevator_outboard.step'),
        'wand_pod': ld(P + 'PETG_wand_pod_v6.step'), 'wand_pin': ld(P + 'STDIN_wand_pin.step'), 'wand_magnet': ld(P + 'STDIN_wand_magnet.step'), 'as5600': ld(P + 'STDIN_as5600_wall.step')}
mov = {'hub': ld(P + 'PETG_wand_hub_v6.step'), 'cap': ld(P + 'PETG_wand_cap_v6.step'), 'rod': ld(P + 'STDIN_wand_rod.step')}
skid0 = ld(P + 'PETG_wand_skid_v6.step')
def tip(phi): return (PX + L * math.cos(math.radians(phi)), PZ - L * math.sin(math.radians(phi)))
rows = []
# the pin/hub pair is a designed rotating fit (hub bore 3.2 vs pin 3.0; magnet in its pocket): exclude hub<->pin, hub<->magnet; hub<->pod wall is a 0.3 mm gap
skip = {('hub', 'wand_pin'), ('hub', 'wand_magnet')}
for phi in (-30, -10, -5, 0, 5, 10, 15, 20, 30, 40, 50, 60, 65):
    d = phi - PHI0; parts = {k: v.rotate(V(PX, 0, PZ), V(PX, 1, PZ), d) for k, v in mov.items()}
    t0, t1 = tip(PHI0), tip(phi); parts['skid'] = skid0.translate(V(t1[0] - t0[0], 0, t1[1] - t0[1]))
    for kn, kv in parts.items():
        kb = kv.BoundingBox()
        for sn, sv in stat.items():
            if (kn, sn) in skip: continue
            sb = sv.BoundingBox()
            if kb.xmax < sb.xmin - 1 or kb.xmin > sb.xmax + 1 or kb.ymax < sb.ymin - 1 or kb.ymin > sb.ymax + 1 or kb.zmax < sb.zmin - 1 or kb.zmin > sb.zmax + 1: continue
            vol = kv.intersect(sv).Volume()
            from OCP.BRepExtrema import BRepExtrema_DistShapeShape
            dd = BRepExtrema_DistShapeShape(kv.wrapped, sv.wrapped); dd.Perform(); dist = dd.Value() if vol < 1e-6 else 0.0
            rows.append((phi, kn, sn, round(vol, 3), round(dist, 2)))
    h = L * math.sin(math.radians(phi)) - PZ
    print(f'phi {phi:4d} deg  h_w(level) {h:6.1f} mm  tip x {t1[0]:.0f} z {t1[1]:.0f}  -> ' + ('; '.join(f'{a}<>{b}: vol {v} dist {d}' for p, a, b, v, d in rows if p == phi) or 'no near neighbours (all clear > 1 mm)'))
with open(H + '/reports/wand_sweep_v6.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['phi_deg', 'moving', 'static', 'overlap_mm3', 'min_dist_mm']); w.writerows(rows)
bad = [r for r in rows if r[3] > 0.5]
print('CLASHES:', bad if bad else 'none')
