"""Rev 2.1-hw mass / CG / Iyy: rev 2.1 mass_estimate (structure, wood, film, unmodeled lumps) with the electronics, servos, propulsion, battery,
cameras and modeled fasteners/glands re-positioned at the REAL placed hardware (layout.pkl). Mass of each purchased item stays the BOM/parts.csv value
(spread equally over its placed copies); fastener/gland/seal lumps are replaced by the catalog masses x modeled counts (+ the unmodeled remainder).
Writes cad_out_rev2/mass_estimate_hw.json/.md and inertia_hw.json."""
import sys; sys.path[:0] = ['src/rev2hw']
from hw_common import *
import trimesh
ROOT = CAD; OUT = os.path.join(CAD, 'cad_out_rev2')
L, _ = load_layout(os.environ.get('HW_LAYOUT')); CATL = L['cat']
ME = json.load(open(f'{OUT}/mass_estimate.json')); M = json.load(open(f'{OUT}/manifest.json')); by = {p['name']: p for p in M['parts']}
SH = json.load(open(os.path.join(CAD, '../shared_params.json'))); XLE, MAC = ME['x_le_root_mm'], ME['mac_mm']
XLE_MAC = SH['wing']['x_mac_quarter_m'] * 1000 - 0.25 * MAC   # LE of the MAC; 843.6 mm = 0.520 MAC uses this, not the root LE
items = [i for i in L['items'] if not i['proxy']]
def cen(it):
    a = np.vstack([v for v, f in world_meshes(it)]); return (a.min(0) + a.max(0)) / 2
C = {i['name']: cen(i) for i in items}
by_cat = {}
for i in items: by_cat.setdefault(i['cat'], []).append(i)
# ---------- 1. airframe lumps replaced by the modeled hardware ----------
DROP = ('M3 heat-set inserts', 'M3 SS screws', 'O-ring cord', 'PG9 glands', 'PG7 glands', 'M12 vents', 'pitot barb', 'LiPo bag', 'cots_wand_magnet')
air = [r for r in ME['airframe_items'] if not r[0].startswith(DROP)]
rows = []   # (name, g, x, z, tier, kind)
for n, g, x, c in air: rows.append((n, g, x, None, 'all', 'airframe'))
FLIGHT_EXCL = {'gear'}      # pavement gear kit (wheels, axles, collars) is removable, not flight mass
cm = lambda cid: {'insert': 0.35, 'm3x8': 0.75, 'm3x12': 0.75, 'vent': 3.0, 'barb': 0.5}.get(cid, CATL[cid]['mass_g'])
mod = {k: len(by_cat.get(k, [])) for k in ('insert', 'm3x8', 'm3x12')}
flight = lambda it: it['group'] not in FLIGHT_EXCL and 'gear' not in it['name']
for cid in ('insert', 'm3x8', 'm3x12', 'pg9', 'pg7', 'vent', 'oring', 'barb', 'bag', 'strap', 'xt60', 'magnet', 'dowel'):
    for it in by_cat.get(cid, []):
        if not flight(it): continue
        rows.append((it['name'], cm(cid), C[it['name']][0], C[it['name']][2], 'all', 'hw_fastener'))
# unmodeled remainder of the rev 2.1 fastener count (wing bolts, belly pans, floats, nacelle): 71 inserts, 75 screws in mass2
n_ins_mod = sum(1 for it in by_cat['insert'] if flight(it)); n_scr_mod = sum(1 for k in ('m3x8', 'm3x12') for it in by_cat[k] if flight(it))
# rev 2.2: hull-joint hardware now explicit (7 joints x 4): M3x5.7 heat-set inserts (0.50 g) + M3x10 socket screws (1.1 g); the mass2 lump assumed 32 x (0.35 + 0.75) g
JH = json.load(open(os.path.join(CAD, 'src/rev2/joint_hw.json')))
for j, d in JH.items():
    for (y, z) in d['screws']:
        rows.append((f'hull joint {j} M3x5.7 insert', 0.50, d['x'] + 2.0, z, 'all', 'hw_fastener'))
        rows.append((f'hull joint {j} M3x10 screw', 1.10, d['x'] - 2.0, z, 'all', 'hw_fastener'))
n_joint = sum(len(d['screws']) for d in JH.values())
n_ins_mod += n_joint; n_scr_mod += n_joint
rows.append((f'unmodeled M3 inserts x{max(0, 71 - n_ins_mod)} (belly pan/float/nacelle/wing-bolt)', max(0, 71 - n_ins_mod) * cm('insert'), 800, 70.0, 'all', 'unmodeled'))
rows.append((f'unmodeled M3 screws x{max(0, 75 - n_scr_mod)}', max(0, 75 - n_scr_mod) * cm('m3x8'), 800, 70.0, 'all', 'unmodeled'))
rows.append(('pitot barb sealant + silicone grease (remainder of the 6 g mass2 lump)', 5.5, 830, 40.0, 'all', 'unmodeled'))
# ---------- 2. purchased electronics at the real positions ----------
MAP = [('ARK FPV', 'fpv', 'core'), ('ARK 4IN1', 'esc', 'core'), ('ARK 12S', 'pab', 'core'), ('ARK CANnode', 'cannode', 'core'), ('ARK SAM', 'gps', 'core'), ('MaxBotix', 'mb7040', 'core'),
       ('Holybro SiK', 'sik', 'core'), ('RadioMaster RP1', 'rp1', 'core'), ('Holybro UBEC', 'ubec', 'core'), ('Savox SV-1250MGP', 'sv1250', 'core'), ('KST X10', 'x10', 'core'),
       ('Savox SW-0250MGP', 'sw0250', 'core'), ('XFly', 'edf', 'core'), ('Himax', 'himax', 'core'), ('APC', 'apc', 'core'), ('CNHL', 'lipo', 'core'),
       ('RunCam Thumb 2 4K action camera (TAIL', 'runcam_tail', 'crawl'), ('Matek ASPD', 'aspd', 'crawl'), ('RunCam Thumb 2 4K action camera (BOW', 'runcam_bow', 'walk'),
       ('Raspberry Pi 5', 'pi5', 'walk'), ('Raspberry Pi Camera', 'picam3', 'walk')]
tot_by = {}; tier_by = {}
for n, g, x, c in ME['electrical_items']:
    hit = next((m for m in MAP if n.startswith(m[0]) or m[0] in n), None)
    if hit is None: rows.append((n, g, {'wiring': 900}.get(n[:6], 900) if False else x, 90.0 if 'wiring' in n else 100.0, c, 'electrical_lump')); continue
    tot_by[hit[1]] = tot_by.get(hit[1], 0) + g; tier_by[hit[1]] = hit[2]
for cid, g in tot_by.items():
    if cid == 'runcam_tail': its = [i for i in items if i['name'] == 'hw_cam_tail']
    elif cid == 'runcam_bow': its = [i for i in items if i['name'] == 'hw_cam_bow']
    elif cid == 'apc': its = by_cat['apc']
    else: its = by_cat[cid]
    for it in its: rows.append((f'{it["name"]} [{cid}]', g / len(its), C[it['name']][0], C[it['name']][2], tier_by[cid], 'purchased'))
# AS5600 (potted in the wand pod, lump included the lead) is in electrical_lump above at x~1000: re-position at the sensor
rows = [r if not r[0].startswith('AS5600') else (r[0], r[1], C['hw_as5600'][0], C['hw_as5600'][2], r[4], r[5]) for r in rows]
# ---------- 3. z for the airframe rows (same rules as inertia2) ----------
zrule = [('wood: wing', 10), ('wood: tail', 362), ('wood: fin', 260), ('film wing', 14), ('film tail', 362), ('film fin', 260), ('hinges', 200), ('wing tubes', 20)]
def zair(n):
    if n in by: return by[n]['centroid'][2]
    for k, z in zrule:
        if k in n: return z
    return 80.0
rows = [(n, g, x, zair(n) if z is None else z, t, k) for n, g, x, z, t, k in rows]
# ---------- 4. totals per tier ----------
res = {}
for tier, keep in (('core', ('all', 'core')), ('crawl', ('all', 'core', 'crawl')), ('walk', ('all', 'core', 'crawl', 'walk'))):
    R = [r for r in rows if r[4] in keep]; m = sum(r[1] for r in R)
    res[tier] = dict(all_up_g=round(m, 1), x_cg_mm=round(sum(r[1] * r[2] for r in R) / m, 2), z_cg_mm=round(sum(r[1] * r[3] for r in R) / m, 2))
    res[tier]['cg_mac'] = round((res[tier]['x_cg_mm'] - XLE_MAC) / MAC, 4)
# gear-ON cases (pavement test): flight tiers above are GEAR-OFF (water config, blanking plugs fitted). Add the removable gear kit (printed yoke/mount/fork + wheels/axle) + its fasteners
kit = []
for n, g, x, c in ME['gear_kit']:
    zz = by[n]['centroid'][2] if n in by else (-30.0 if 'wheel' in n or 'axle' in n else 0.0)
    kit.append((n, g, x, zz))
for cid in ('insert', 'm3x8', 'm3x12', 'dowel'):
    for it in by_cat.get(cid, []):
        if flight(it): continue
        kit.append((it['name'], cm(cid), C[it['name']][0], C[it['name']][2]))
kit.append(('gear: 2 pin + 1 grub screw M3x6 + 6 M3x12 screws (added rev 2.2)', 6 * 1.0 + 1.0 + 0.3, 1180, -10.0))
for tier, keep in (('core', ('all', 'core')), ('walk', ('all', 'core', 'crawl', 'walk'))):
    R = [r for r in rows if r[4] in keep]; m0 = sum(r[1] for r in R); mk = sum(k[1] for k in kit)
    mx = (sum(r[1] * r[2] for r in R) + sum(k[1] * k[2] for k in kit)) / (m0 + mk); mz = (sum(r[1] * r[3] for r in R) + sum(k[1] * k[3] for k in kit)) / (m0 + mk)
    res[tier + '+gear'] = dict(all_up_g=round(m0 + mk, 1), x_cg_mm=round(mx, 2), z_cg_mm=round(mz, 2), cg_mac=round((mx - XLE_MAC) / MAC, 4), gear_kit_g=round(mk, 1))
# ---------- 5. Iyy (walk tier) ----------
pts = []
for n, g, x, z, t, k in rows:
    if t not in ('all', 'core', 'crawl', 'walk'): continue
    Iyy = 0.0
    if n in by and by[n]['printed'] and os.path.exists(f"{OUT}/{by[n]['stl']}"):
        try:
            me = trimesh.load(f"{OUT}/{by[n]['stl']}"); vol = by[n]['volume_mm3']; Iyy = (me.moment_inertia[1, 1] / vol) * g * 1e-9
        except Exception as e: print('mesh fail', n, e)
    pts.append((g / 1e3, x / 1e3, z / 1e3, Iyy))
P = np.array(pts); m = P[:, 0].sum(); xc = (P[:, 0] * P[:, 1]).sum() / m; zc = (P[:, 0] * P[:, 2]).sum() / m
Iyy = (P[:, 3] + P[:, 0] * ((P[:, 1] - xc) ** 2 + (P[:, 2] - zc) ** 2)).sum()
inert = dict(mass_kg=m, x_cg_m=xc, z_cg_m=zc, Iyy_kgm2=Iyy, k_y_m=(Iyy / m) ** 0.5, note='walk tier, hardware at real placed positions; same method as inertia2.py')
json.dump(inert, open(f'{OUT}/inertia_hw.json', 'w'), indent=1)
json.dump(dict(tiers=res, rows=[list(r) for r in rows], x_le_root_mm=XLE, mac_mm=MAC), open(f'{OUT}/mass_estimate_hw.json', 'w'), indent=1)
Lm = ['# Rev 2.1-hw mass + CG (generated by src/rev2hw/mass_hw.py)', '', '| item | g | x (mm) | z (mm) | tier | kind |', '|---|---:|---:|---:|---|---|']
for n, g, x, z, t, k in rows: Lm.append(f'| {n[:80]} | {g:.1f} | {x:.0f} | {z:.0f} | {t} | {k} |')
for t, v in res.items(): Lm.append(f'| **ALL-UP {t}** | **{v["all_up_g"]}** | CG x = {v["x_cg_mm"]} mm = {v["cg_mac"]:.3f} MAC | z = {v["z_cg_mm"]} | | |')
open(f'{OUT}/mass_estimate_hw.md', 'w').write('\n'.join(Lm) + '\n')
print(json.dumps(res, indent=1)); print(inert)
