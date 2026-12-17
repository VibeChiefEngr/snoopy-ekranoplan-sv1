"""Rev 2.1 pitch inertia + CG z: mesh inertia (printed parts, unit-density scaled to mass) + point masses (wood/film/hardware/electrical).
Reads cad_out_rev2/mass_estimate.json + manifest; writes cad_out_rev2/inertia.json."""
import os, json, numpy as np, trimesh
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '../..')
M = json.load(open(f'{ROOT}/cad_out_rev2/manifest.json')); ME = json.load(open(f'{ROOT}/cad_out_rev2/mass_estimate.json'))
by = {p['name']: p for p in M['parts']}
Zc = lambda n, d=60.0: by[n]['centroid'][2] if n in by else d
zrule = [('wood: wing', 10), ('wood: tail', 362), ('wood: fin', 260), ('film wing', 14), ('film tail', 362), ('film fin', 260), ('M3', 70), ('O-ring', 88), ('PG', 88), ('M12', 100),
         ('pitot', 40), ('hinges', 200), ('wing tubes', 20), ('LiPo bag', 26)]
zel = [('ARK FPV', 88), ('ARK 4IN1', 88), ('ARK 12S', 88), ('ARK CANnode', 330), ('ARK SAM', 150), ('MaxBotix', 200), ('Holybro SiK', 88), ('RadioMaster', 88), ('Holybro UBEC', 88),
       ('Savox SV-1250MGP HV', 362), ('KST X10', 260), ('Savox SW-0250MGP', 20), ('Savox SV-1250MGP x2', 10), ('XFly', 93), ('Himax', 362), ('APC', 362), ('CNHL', 26), ('wiring', 120),
       ('RunCam Thumb 2 4K action camera (TAIL', 340), ('Matek', 100), ('RunCam Thumb 2 4K action camera (BOW', 120), ('Raspberry Pi 5', 88), ('Raspberry Pi Camera', 100), ('Camera/Pi', 100), ('AS5600', 10)]
def zof(name, rules, default=80.0):
    for k, z in rules:
        if k in name: return z
    return default
pts = []     # (m_kg, x_m, z_m, I_own kg m^2)
for n, g, x, c in ME['airframe_items']:
    if n in by and by[n]['printed'] and os.path.exists(f"{ROOT}/cad_out_rev2/{by[n]['stl']}"):
        try:
            me = trimesh.load(f"{ROOT}/cad_out_rev2/{by[n]['stl']}"); vol = by[n]['volume_mm3']
            I = me.moment_inertia                                   # about COM, unit density, mm^5
            Iyy = (I[1, 1] / vol) * g * 1e-9                        # g mm^2 -> kg m^2 : g*1e-3 * mm^2*1e-6
            pts.append((g / 1e3, by[n]['centroid'][0] / 1e3, by[n]['centroid'][2] / 1e3, Iyy)); continue
        except Exception as e: print('mesh fail', n, e)
    z = Zc(n, None) if n in by else zof(n, zrule)
    if n.startswith('wood:'):
        grp = n.split(': ')[1].split(' ')[0]; z = zof(n, zrule)
    pts.append((g / 1e3, x / 1e3, z / 1e3, 0.0))
for n, g, x, c in ME['electrical_items']:
    pts.append((g / 1e3, x / 1e3, zof(n, zel) / 1e3, 0.0))
P = np.array(pts); m = P[:, 0].sum(); xc = (P[:, 0] * P[:, 1]).sum() / m; zc = (P[:, 0] * P[:, 2]).sum() / m
Iyy = (P[:, 3] + P[:, 0] * ((P[:, 1] - xc) ** 2 + (P[:, 2] - zc) ** 2)).sum()
out = dict(mass_kg=m, x_cg_m=xc, z_cg_m=zc, Iyy_kgm2=Iyy, Iyy_own_part=P[:, 3].sum(), k_y_m=(Iyy / m) ** 0.5, note='walk-tier (all items); mass differs slightly from mass_estimate tiers')
json.dump(out, open(f'{ROOT}/cad_out_rev2/inertia.json', 'w'), indent=1); print(out)
