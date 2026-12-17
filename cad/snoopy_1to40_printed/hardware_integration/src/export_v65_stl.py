"""Print-oriented STLs for the v6.5 structurally fixed parts (never scaled; z-min 0, centred) -> exports_semi/stl_print/*_v65.stl"""
import os, sys, json
sys.path.insert(0, '<repo>/cad/snoopy_1to40_printed/shop_next')
import rebuild_hull_h1h5_v4 as V4
import cadquery as cq, numpy as np
HI = '<repo>/cad/snoopy_1to40_printed/hardware_integration'; PD = V4.PRINT_DIR; D5 = HI + '/v65/'
J = []
for nm, up, tag, mat in [('H2_battery_avionics_bay_v65', [1, 0, 0], 'fwd-joint-down', 'LW-PLA'), ('H4a_servo_bay_v65', [1, 0, 0], 'fwd-joint-down', 'LW-PLA'),
                         ('W1L_wing_inboard_v65', [0, 1, 0], 'root-down', 'LW-PLA'), ('W1R_wing_inboard_v65', [0, -1, 0], 'root-down', 'LW-PLA'),
                         ('T0b_stub_pylon_v65', [0, 0, 1], 'fin-face-down', 'LW-PLA'), ('T0c_nacelle_cr2805_v65', [1, 0, 0], 'firewall-down', 'LW-PLA'),
                         ('PETG_tof_frame_v65', [0, 0, 1], 'flange-down', 'PETG')]:
    if len(sys.argv) > 1 and not any(a in nm for a in sys.argv[1:]): continue
    sh = cq.Shape.importBrep(D5 + nm + '.brep')
    path = os.path.join(PD, f"snoopy_1to40_{nm.replace('_v65', '')}_PRINT_{tag}_centered_v65.stl")
    _, vol, valid, nsol = V4.export_oriented(sh, up, path, 0.01, 0.05)
    m = V4.clean_mesh(path)
    J.append(dict(name=nm, stl=path, up=up, material=mat, valid=valid, n_solids=nsol, watertight=bool(m.is_watertight),
                  extents=np.round(m.extents, 2).tolist(), zmin=float(m.bounds[0][2]), vol_cm3=round(vol / 1000, 3)))
    print(nm, J[-1]['extents'], 'watertight', J[-1]['watertight'], 'valid', valid, flush=True)
P = D5 + 'stl_v65.json'; old = {j['name']: j for j in (json.load(open(P)) if os.path.exists(P) else [])}
old.update({j['name']: j for j in J}); json.dump(list(old.values()), open(P, 'w'), indent=1); print('STL DONE')
