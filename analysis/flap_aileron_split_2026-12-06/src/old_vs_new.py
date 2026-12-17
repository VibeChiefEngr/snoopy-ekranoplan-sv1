import json, csv, math
GD = json.load(open('../outputs/geom_derivs.json')); D = GD['table']['0.35']['D']; S = GD['splits']
OLD = dict(CL_de=0.62, Cm_de=-1.76, Cl_da=0.20, Cn_da=-0.012, Cn_dr=0.062, CY_dr=-0.08, Cl_dr=0.004, Cm_q=-20.0, Cl_p=-0.45, Cn_r=-0.12, Cl_r=0.10, Cn_p=-0.03, CY_b=-0.61, Cn_b=0.124, Cl_b=-0.05)
SRC = dict(CL_de='VLM tail incl. downwash x ETA_D 0.8 [DER]', Cm_de='VLM tail x ETA_D 0.8, about CG 630 mm [DER]', Cl_da='VLM S274 aileron strip, GE h/c .35, x ETA_D 0.8 [DER]', Cn_da='Etkin 2*K*CL*Cl_da, K=-0.075 (adverse) [DER/Etkin]; raw VLM +0.0064 (no profile drag) kept as --cn-da vlm',
           Cn_dr='VLM fin x KFIN 1.45 x ETA_D 0.8, arm 0.39 m [DER; DATCOM endplate]', CY_dr='VLM fin x KFIN x ETA_D [DER]', Cl_dr='VLM fin above CG (z-arm) [DER]', Cm_q='VLM rate derivative x K_CAL 0.91 [DER; calibrated to OF CLa]',
           Cl_p='VLM x K_CAL 0.91 [DER], GE h/c .35', Cn_r='VLM + fin KFIN [DER]', Cl_r='VLM [DER]', Cn_p='VLM [DER]', CY_b='VLM fin+hull (Munk k2-k1 0.9, K_i 1.0) [DER; Etkin/DATCOM]', Cn_b='VLM + Munk hull + fin [DER] (range -0.05..+0.03 over K_i 0.5-1.5)', Cl_b='VLM dihedral/GE [DER]')
rows = []
for k, o in OLD.items():
    n = D[k]
    if k == 'Cl_da': n = S['S274']['0.35']['Cl_da']
    if k == 'Cn_da': n = 2 * (-0.075) * 0.731 * S['S274']['0.35']['Cl_da']
    r = n / o if abs(o) > 1e-9 else float('nan')
    rows.append(dict(derivative=k, old_lumped=o, new_geometry=round(n, 4), ratio_new_over_old=round(r, 2), sign_flip=(n * o < 0), source_new=SRC[k]))
rows.append(dict(derivative='DA_MAX [deg]', old_lumped=20, new_geometry=25, ratio_new_over_old=1.25, sign_flip=False, source_new='[CAD/Dyad] +-25 deg surface (table line 42)'))
rows.append(dict(derivative='roll spring dCl/dphi @85 mm', old_lumped=round(-0.108, 3), new_geometry=round(D['roll_spring'], 3), ratio_new_over_old=round(D['roll_spring'] / -0.108, 2), sign_flip=False, source_new='VLM image-method banked ground plane [DER]'))
rows.append(dict(derivative='actuator', old_lumped='40 ms first-order lag', new_geometry='ES08MA II rate/torque/ZOH/5 ms/deadband + linkage table', ratio_new_over_old='', sign_flip='', source_new='[DATASHEET]+[CAD]+[ASSUMED]'))
rows.append(dict(derivative='flaps', old_lumped='not modelled', new_geometry='CL_df/Cm_df/CD_df per split (VLM)', ratio_new_over_old='', sign_flip='', source_new='[DER]'))
with open('../outputs/old_vs_new_derivatives.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
with open('../outputs/old_vs_new_derivatives.md', 'w') as f:
    f.write('| derivative | old (lumped) | new (geometry, h/c 0.35) | new/old | sign flip | source of new |\n|---|---|---|---|---|---|\n')
    for r in rows: f.write(f"| {r['derivative']} | {r['old_lumped']} | {r['new_geometry']} | {r['ratio_new_over_old']} | {'**YES**' if r['sign_flip'] is True else ''} | {r['source_new']} |\n")
print(open('../outputs/old_vs_new_derivatives.md').read())
