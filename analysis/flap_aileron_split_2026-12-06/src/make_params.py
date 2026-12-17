"""Build per-split geometry/aero tables (splits.csv) and the flap parameter file read by the Julia takeoff model."""
import csv, math, json, numpy as np
from wing import *
SPLITS = [('S274 (current)', 0.27375), ('S310', 0.310), ('S337 (wood CAD)', 0.337), ('S370', 0.370), ('S400', 0.400)]
FLAPS = [0, 10, 15, 20, 30]
FLAP_REF_AREA = TE * (0.27375 - Y_ROOT)      # current flap surface area per side
rows = []; prm = []
for nm, yb in SPLITS + [('FLAPERON (full span)', None)]:
    if yb is None:
        fl = surface(Y_ROOT, SEMI); al = surface(Y_ROOT, SEMI)      # same surface does both jobs
    else:
        fl = surface(Y_ROOT, yb); al = surface(yb, SEMI)
    hinge_f = hinge_coeffs(fl['E_mean']); hinge_a = hinge_coeffs(al['E_mean'])
    rows.append(dict(split=nm, y_break_mm=round(1e3 * (yb if yb else SEMI), 1), flap_span_mm=round(1e3 * fl['span'], 1), ail_span_mm=round(1e3 * (SEMI - yb) if yb else 1e3 * (SEMI - Y_ROOT), 1),
                     flap_area_cm2=round(1e4 * fl['area'], 2), ail_area_cm2=round(1e4 * al['area'], 2), flap_S_over_S=round(fl['Sf_over_S'], 4), ail_S_over_S=round(al['Sf_over_S'], 4),
                     E_flap=round(fl['E_mean'], 3), E_ail=round(al['E_mean'], 3),
                     Cl_da_per_rad=round(al['Cl_da'], 4), dCL_per_deg_free=round(fl['dCL_drad'] * math.pi / 180, 5), dCm_per_deg=round(fl['dCm_drad'] * math.pi / 180, 5),
                     Ch_alpha_f=round(hinge_f[0], 3), Ch_delta_f=round(hinge_f[1], 3), Ch_alpha_a=round(hinge_a[0], 3), Ch_delta_a=round(hinge_a[1], 3)))
    for d in FLAPS:
        k = eta_delta(d) / ETA0 * math.radians(d)
        dcl = fl['dCL_drad'] / ETA0 * ETA0 * k  # dCL_drad already has e0 -> multiply by shape factor
        dcl = fl['dCL_drad'] * (eta_delta(d) / ETA0) * math.radians(d)
        dcm = fl['dCm_drad'] * (eta_delta(d) / ETA0) * math.radians(d)
        dcd = 0.15 * math.radians(d) ** 2 * (fl['area'] / FLAP_REF_AREA)
        prm.append(dict(split=nm, y_break=yb if yb else SEMI, delta=d, dCL=round(dcl, 5), dCm=round(dcm, 5), dCD=round(dcd, 5), area_ratio=round(fl['area'] / FLAP_REF_AREA, 4)))
for fn, R in (('../outputs/splits_geometry_aero.csv', rows), ('../outputs/flap_params.csv', prm)):
    with open(fn, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(R[0].keys())); w.writeheader(); w.writerows(R)
for r in rows: print(r)
for p in prm[:5] + prm[-5:]: print(p)
