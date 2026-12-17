"""Mass/CG roll-up with real hardware.  Base = reports/..._lwpla062_3S1300.csv (LW 0.62) ->
 v4 hull volumes, wing B (0.8 mm panels, CS unchanged), tail regenerated at -2.5 deg, new nacelle, real component masses/positions.
Writes reports/hardware_integration_mass_cg_2026-12-05.csv and prints the ballast table."""
import csv, json, sys, os
H = os.path.dirname(os.path.abspath(__file__)) + '/..'
ROOT = H + '/..'
MAC_LE, MAC = 520.74, 243.05
base = list(csv.DictReader(open(ROOT + '/reports/snoopy_1to40_semi_printed_mass_cg_lwpla062_3S1300.csv')))
base = [r for r in base if r['item'] != 'TOTAL']
rows = []
def add(item, grp, m, x, y, z, src):
    rows.append(dict(item=item, group=grp, mass_g=round(m, 2), x_mm=round(x, 1), y_mm=round(y, 1), z_mm=round(z, 1), source=src))
wing = json.load(open(H + '/regen/regen_wing.json')); tail = json.load(open(H + '/regen/regen_tail.json'))
newp = json.load(open(H + '/new_parts/new_parts.json'))
hull = [l.split('\t') for l in open('<repo>/analysis/julia_stability_2026-12-05/inputs/hull_v4_parts.tsv').read().strip().split('\n')]
drop_prefix = ('H1_', 'H2_', 'H3_', 'H4_', 'H5_', 'LID_', 'W1', 'W2', 'T0', 'T1', 'T2', 'T3', 'E1', 'E2', 'CR_')
for r in base:
    it = r['item']
    if it.startswith(drop_prefix) or r['group'] in ('avionics', 'battery', 'camera', 'propulsion', 'servos', 'ballast'):
        continue
    add(it, r['group'], float(r['mass_g']), float(r['x_mm']), float(r['y_mm']), float(r['z_mm']), 'base CSV (unchanged)')
for h in hull:
    add(h[0] + ' (v4 1.2 mm)', 'printed hull', float(h[2]), float(h[4]), float(h[5]), float(h[6]), 'hull_v4_parts.tsv, LW 0.62')
for k, v in wing.items():
    if k.startswith('W'):
        add(k + ' (B, 0.8 mm)', 'printed wing', v['vol_cm3'] * 0.62, *v['centroid'], 'regen wing B, LW 0.62')
for k, v in tail.items():
    if k == 'T0c_nacelle': continue
    add(k + ' (-2.5 deg)', 'printed tail', v['vol_cm3'] * 0.62, *v['centroid'], 'regen tail, LW 0.62')
n = newp['T0c_nacelle_cr2805']; add('T0c_nacelle_cr2805', 'printed tail', n['mass_g'], *n['centroid'], 'new_parts, LW 0.62')
for k in ('BALLAST_POD_nose', 'BALLAST_POD_cap'):
    n = newp[k]; add(k + ' (empty, PETG)', 'ballast', n['mass_g'], *n['centroid'], 'new_parts, PETG 1.27')
add('tail shim kit: M3x16 nylon + insert + 4 x 0.5 shims', 'fasteners', 1.2, 1166.7, 0, 262, 'est.')
batt = sys.argv[1] if len(sys.argv) > 1 else '1300'
if batt == '1300':
    add('CNHL Black 3S 1300 100C (real 125 g, 78x35x28)', 'battery', 125.0, 324 + 39, 0, 25.6 + 14, 'chinahobbyline listing; shoe front stop x 324')
else:
    add('CNHL MiniStar 3S 1000 100C (real 98 g, 62x29x28)', 'battery', 98.0, 324 + 31, 0, 25.6 + 14, 'chinahobbyline listing; at the shoe front stop + 16 mm aft spacer')
add('XT60 mate + 2 velcro straps', 'battery', 7.5, 320, 0, 40, 'base CSV')
add('SpeedyBee F405 WING MINI', 'avionics', 19.0, 283, 0, 41.5, 'listing 19 g')
add('SpeedyBee BLS 35A Mini Ver.2 4-in-1 + 470 uF cap', 'avionics', 9.2, 281, 0, 28, 'listing 7.2 g + 2 g cap')
add('Hobbywing UBEC 5A (moved to battery-bay port wall)', 'avionics', 21.0, 370, 37.5, 45, 'listing 21 g')
add('Matek M10Q-5883 GPS', 'avionics', 9.0, 420, 0, 113.6, 'Matek 9 g')
add('RadioMaster RP1 Ver.2', 'avionics', 2.2, 296, -24.5, 25.5, 'listing 2.2 g')
add('RunCam Thumb Pro 4K + microSD', 'camera', 16.8, 205, 0, 136.7, 'listing 16 g + card')
add('2 x AEO Power-X 30 mm EDF', 'propulsion', 51.6, 162.3, 0, 75, 'listing 25.8 g each')
add('Himax CR2805-1430 contra (est. 62.8 g)', 'propulsion', 62.8, 973.7, 0, 311.25, 'ESTIMATE - weigh it')
add('APC 6x4E + 6x4EP', 'propulsion', 10.2, 948.3, 0, 311.25, 'APC 5.1 g each')
for nm, x, z in (('aileron', 718, 57), ('flap', 746, 57), ('rudder', 994.6, 145), ('elevator', 1109.4, 240)):
    add(f'EMAX ES08MA II {nm} + horn', 'servos', 13.4, x, 0, z, 'listing 12.9 g + horn')
M = sum(r['mass_g'] for r in rows); X = sum(r['mass_g'] * r['x_mm'] for r in rows) / M; Z = sum(r['mass_g'] * r['z_mm'] for r in rows) / M
pc = lambda x: 100 * (x - MAC_LE) / MAC
XB = 60.0
print(f'{batt}: AUW (no ballast) {M:.1f} g, CG x {X:.1f} mm = {pc(X):.1f} % MAC, z {Z:.1f}')
res = dict(batt=batt, auw_no_ballast=round(M, 1), cg_x=round(X, 1), pct=round(pc(X), 1), cg_z=round(Z, 1), ballast={})
for p in (44, 45, 46, 48):
    xt = MAC_LE + p / 100 * MAC; b = M * (X - xt) / (xt - XB)
    res['ballast'][p] = round(b, 1); print(f'  ballast at x {XB} for {p}% (x {xt:.1f}): {b:.1f} g -> AUW {M + b:.1f} g')
out = ROOT + f'/reports/hardware_integration_mass_cg_{batt}_2026-12-05.csv'
with open(out, 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    w.writerow(dict(item='TOTAL (no ballast)', mass_g=round(M, 1), x_mm=round(X, 1), z_mm=round(Z, 1), source=f'{pc(X):.1f} % MAC'))
json.dump(res, open(H + f'/mass_{batt}.json', 'w'), indent=1)
