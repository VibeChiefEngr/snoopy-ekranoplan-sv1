"""Print-oriented STLs for the v6 non-hull parts (never scaled; z-min 0, centred).  -> exports_semi/stl_print/*_v6.stl"""
import os, sys, json
sys.path.insert(0, '<repo>/cad/snoopy_1to40_printed/shop_next')
import rebuild_hull_h1h5_v4 as V4
import cadquery as cq
import numpy as np
HI = '<repo>/cad/snoopy_1to40_printed/hardware_integration'
PD = V4.PRINT_DIR
J = []
ONLY = sys.argv[1:]
def go(nm, src, up, tag, mat):
    if ONLY and not any(o in nm for o in ONLY): return
    sh = cq.Shape.importBrep(src) if src.endswith('.brep') else cq.importers.importStep(src).val()
    path = os.path.join(PD, f'snoopy_1to40_{nm}_PRINT_{tag}_centered_v6.stl')
    _, vol, valid, nsol = V4.export_oriented(sh, up, path, 0.01, 0.05)
    m = V4.clean_mesh(path)
    J.append(dict(name=nm, stl=path, up=up, material=mat, valid=valid, n_solids=nsol, watertight=bool(m.is_watertight),
                  extents=np.round(m.extents, 2).tolist(), zmin=float(m.bounds[0][2]), vol_cm3=round(vol / 1000, 3)))
    print(nm, J[-1]['extents'], J[-1]['watertight'], flush=True)
R6, P6, NP = HI + '/regen_v6/', HI + '/v6_parts/', HI + '/new_parts/'
LW = 'LW-PLA'
for nm, up, tag in [('T1L_tailplane_inboard', [0, 1, 0], 'root-down'), ('T1R_tailplane_inboard', [0, -1, 0], 'root-down'),
                    ('T2L_tailplane_middle', [0, 1, 0], 'root-down'), ('T2R_tailplane_middle', [0, -1, 0], 'root-down'),
                    ('T3L_tailplane_outboard', [0, 1, 0], 'root-down'), ('T3R_tailplane_outboard', [0, -1, 0], 'root-down'),
                    ('W1L_wing_inboard', [0, 1, 0], 'root-down'), ('W1R_wing_inboard', [0, -1, 0], 'root-down'),
                    ('W2L_wing_outboard', [0, 1, 0], 'root-down'), ('W2R_wing_outboard', [0, -1, 0], 'root-down')]:
    go(nm, R6 + nm + '.brep', up, tag, LW)
M6 = json.load(open(P6 + 'v6_parts.json'))
for nm, tag in [('T0_fin_lower_v6', 'root-down'), ('T0_fin_upper_v6', 'bulkhead-down'), ('T0b_stub_pylon_v6', 'fin-face-down'),
                ('T0c_nacelle_cr2805_v6', 'firewall-down'), ('FAIRING_rudder_servo_v6', 'top-down'), ('FAIRING_elevator_servo_v6', 'top-down'),
                ('PETG_tray_xt60_v6', 'floor-down'), ('PETG_battery_shoe_v6', 'floor-down'), ('PETG_gps_shelf_v6', 'flat'),
                ('PETG_camera_cradle_thumb_v6', 'rim-down'), ('PETG_horn_flap_L_v6', 'side-down'), ('PETG_horn_flap_R_v6', 'side-down')]:
    up = M6[nm]['up']
    if nm == 'PETG_camera_cradle_thumb_v6': up = [0, 0, -1]
    if nm == 'PETG_horn_flap_R_v6': up = [0, -1, 0]
    if nm == 'PETG_gps_shelf_v6': up = [0, 0, -1]
    go(nm.replace('_v6', ''), P6 + nm + '.brep', up, tag, M6[nm]['material'])
for nm, up, tag in [('BALLAST_POD_nose', [1, 0, 0], 'closed-end-down'), ('BALLAST_POD_cap', [-1, 0, 0], 'flange-down'),
                    ('TAILKIT_shim_washer_0p5', [0, 0, 1], 'flat')]:
    go(nm, NP + nm + '.step', up, tag, 'PETG')
json.dump(J, open(P6 + ('stl_v6.json' if not ONLY else 'stl_v6_partial.json'), 'w'), indent=1)
print('STL DONE')
