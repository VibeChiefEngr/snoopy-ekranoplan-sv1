"""STLs for the v6.3 new small parts (wand, ToF) and H3b with the ToF window hole. Orientations are FIRST GUESSES (z-up as modelled; H3b like v6 fwd-joint-down): verify in the slicer."""
import os, sys, json
sys.path.insert(0, '<repo>/cad/snoopy_1to40_printed/shop_next')
import rebuild_hull_h1h5_v4 as V4
import cadquery as cq, numpy as np
HI = '<repo>/cad/snoopy_1to40_printed/hardware_integration'; P6 = HI + '/v6_parts/'
J = []
for nm, src, up, tag in [('H3b_wing_stub_tof', P6 + 'H3b_wing_stub_tof_v6.brep', [1, 0, 0], 'fwd-joint-down'), ('PETG_wand_pod', P6 + 'PETG_wand_pod_v6.brep', [0, 0, 1], 'as-modelled'),
        ('PETG_wand_hub', P6 + 'PETG_wand_hub_v6.brep', [0, 0, 1], 'as-modelled'), ('PETG_wand_cap', P6 + 'PETG_wand_cap_v6.brep', [0, 0, 1], 'as-modelled'),
        ('PETG_wand_skid', P6 + 'PETG_wand_skid_v6.brep', [0, 0, 1], 'as-modelled'), ('PETG_tof_frame', P6 + 'PETG_tof_frame_v6.brep', [0, 0, 1], 'as-modelled'),
        ('PETG_tof_hood', P6 + 'PETG_tof_hood_v6.brep', [0, 0, 1], 'as-modelled')]:
    sh = cq.Shape.importBrep(src)
    path = os.path.join(V4.PRINT_DIR, f'snoopy_1to40_{nm}_PRINT_{tag}_centered_v6.stl')
    _, vol, valid, nsol = V4.export_oriented(sh, up, path, 0.01, 0.05); m = V4.clean_mesh(path)
    J.append(dict(name=nm, stl=path, valid=valid, solids=nsol, watertight=bool(m.is_watertight), extents=np.round(m.extents, 2).tolist(), vol_cm3=round(vol / 1000, 3)))
    print(nm, J[-1]['extents'], J[-1]['watertight'], valid, flush=True)
json.dump(J, open(P6 + 'stl_cots_v6.json', 'w'), indent=1)
