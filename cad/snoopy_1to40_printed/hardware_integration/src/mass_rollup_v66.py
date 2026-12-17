"""v6.6 mass/CG roll-up (v6.5 + v6.6: straight spar tubes + 12 deg printed joiner, W1 spar boss, wire holes, electrical fold-in).
v6.5 docstring follows:
 (v6.4 COTS lock + v6.5 structural fixes; overrides from v65/v65_parts.json).
v6 mass/CG roll-up (real hardware, v6 parts).  usage: mass_rollup_v6.py [lw|hyper] [6x4|7x5]
hull material: lw = LW-PLA 0.62 (design basis, same as step 2 / Julia), hyper = Hyper PLA 1.24 (fit-print)."""
import csv, json, sys, os
H = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/..'); ROOT = os.path.abspath(H + '/..')
MAC_LE, MAC = 520.74, 243.05
# parametric hardware (key=value args): hull=lw|hyper prop=7x5|6x4 contra_g=62.8 edf_g=25.8 batt_g=125
KV = dict(a.split('=') for a in sys.argv[1:] if '=' in a)
POS = [a for a in sys.argv[1:] if '=' not in a]
HULLMAT = KV.get('hull', POS[0] if POS else 'lw'); PROP = KV.get('prop', POS[1] if len(POS) > 1 else '7x5')
CONTRA_G = float(KV.get('contra_g', 62.8)); EDF_G = float(KV.get('edf_g', 25.8)); BATT_G = float(KV.get('batt_g', 125.0))
COTS = KV.get('cots', '0') == '1'     # v6.3: locked COTS hardware (ARK stack, ToF, itemised wiring, SS hinge pins/pushrods)
COTS_ = KV.get('cots', '0') == '1'
if COTS_ and 'batt_g' not in KV: BATT_G = 113.0     # v6.4: CNHL Black 3S 1300 Ver.2.0 130C listing 113 g (+-5)
VISION = KV.get('vision', '0') == '1' or COTS     # v6.1: add the vision height-sensing hardware (no active ranging)
RH = 0.62 if HULLMAT == 'lw' else 1.24
V65 = json.load(open(H + '/v65/v65_parts.json'))
V66 = json.load(open(H + '/v66/v66_parts.json'))
for _k, _v in V66.items():          # v6.6 parts override the v6.5 ones under the same lookup key (<name>_v65)
    V65[_k.replace('_v66', '_v65')] = dict(_v, note='v6.6 ' + _v['note'])
base = [r for r in csv.DictReader(open(ROOT + '/reports/snoopy_1to40_semi_printed_mass_cg_lwpla062_3S1300.csv')) if r['item'] != 'TOTAL']
rows = []
def add(item, grp, m, x, y, z, src):
    rows.append(dict(item=item, group=grp, mass_g=round(m, 2), x_mm=round(x, 1), y_mm=round(y, 1), z_mm=round(z, 1), source=src))
drop_items = ('PETG_battery_cradle_avionics_deck', 'PETG_battery_shoe', 'PETG_horn_flap_L', 'PETG_horn_flap_R')
for r in base:
    it = r['item']
    if it.startswith('carbon spar tube 8/6 x 792'): continue      # v6.6: two straight tubes, added below
    if COTS and (r['group'] == 'wiring' or it.startswith('pushrods 1.2 mm steel')):
        continue
    if r['group'] in ('printed hull', 'printed tail', 'avionics', 'battery', 'camera', 'propulsion', 'servos', 'ballast') or it.startswith(('W1', 'W2')) or it in drop_items:
        continue
    add(it, r['group'], float(r['mass_g']), float(r['x_mm']), float(r['y_mm']), float(r['z_mm'] or 0), 'base CSV (unchanged part)')
hv4 = {l.split('\t')[0]: l.split('\t') for l in open('<repo>/analysis/julia_stability_2026-12-05/inputs/hull_v4_parts.tsv').read().strip().split('\n')}
for n in ('H1a_bow', 'H5b_tailcone'):
    h = hv4[n]; add(n + ' (v4, unchanged)', 'printed hull', float(h[1]) * RH, float(h[4]), float(h[5]), float(h[6]), f'hull_v4_parts.tsv vol x {RH}')
for n in ('H1b_edf_camera', 'H2_battery_avionics_bay', 'H3a_wing_stub', 'H3b_wing_stub', 'H4a_servo_bay', 'H4b_aft', 'H5a_fin_socket', 'LID_battery_hatch', 'LID_servo_hatch'):
    j = json.load(open(ROOT + f'/shop_next/hull_v6_parts/{n}.json'))
    if n + '_v65' in V65:
        v = V65[n + '_v65']; add(n + ' (v6.5)', 'printed hull', v['vol_cm3'] * RH, *v['centroid'], f'v65 vol x {RH}: ' + v['note'][:60]); continue
    add(n + ' (v6)', 'printed hull', j['volume_cm3'] * RH, *j['centroid_assy'], f'hull_v6 vol x {RH}')
wing = json.load(open(H + '/regen_v6/regen_wing.json')); tail = json.load(open(H + '/regen_v6/regen_tail.json'))
for k, v in wing.items():
    if k + '_v65' in V65:
        v = V65[k + '_v65']; add(k + ' (' + v['note'][:40] + ')', 'printed wing', v['vol_cm3'] * 0.62, *v['centroid'], 'v65 wing, LW 0.62'); continue
    if k.startswith('W'): add(k + ' (0.8 mm, 3.4/4.4)', 'printed wing', v['vol_cm3'] * 0.62, *v['centroid'], 'regen_v6 wing, LW 0.62')
for k, v in tail.items():
    if k.startswith(('T0', )): continue
    add(k + ' (-2.5 deg)', 'printed tail', v['vol_cm3'] * 0.62, *v['centroid'], 'regen_v6 tail, LW 0.62')
P6 = json.load(open(H + '/v6_parts/v6_parts.json'))
for k in ('T0_fin_lower_v6', 'T0_fin_upper_v6', 'T0b_stub_pylon_v6', 'T0c_nacelle_cr2805_v6', 'FAIRING_rudder_servo_v6', 'FAIRING_elevator_servo_v6'):
    k5 = k.replace('_v6', '_v65')
    if k5 in V65: add(k5, 'printed tail', V65[k5]['vol_cm3'] * 0.62, *V65[k5]['centroid'], 'v65 part, LW 0.62'); continue
    add(k, 'printed tail', P6[k]['mass_g'], *P6[k]['centroid'], 'v6_parts, LW 0.62')
for _side in ('L', 'R'):
    _t = V66[f'CF_spar_8x6_{_side}_v66']; add('carbon spar tube 8/6 x %.0f mm, straight (%s) (v6.6)' % (_t['length_mm'], _side), 'structure hw', _t['mass_calc_g'], *_t['centroid'], 'v6.6, 34 g/m class pultruded (calc 1.55 g/cm3)')
    _s = V66[f'CF_sleeve_6x4_{_side}_v66']; add('carbon sleeve tube 6/4 x %.0f mm bonded inside the %s spar root (v6.6)' % (_s['length_mm'], _side), 'structure hw', _s['mass_calc_g'], *_s['centroid'], 'v6.6, CF 1.55 g/cm3 (calc)')
_j = V66['PRINT_spar_joiner_12deg_v66']; add('printed 12 deg V spar joiner, Hyper PLA 100 %% infill (v6.6)', 'structure hw', _j['mass_g'], *_j['centroid'], 'v6.6 part, 1.24 g/cm3 solid')
add('epoxy for the joiner/tube/sleeve bonds (v6.6)', 'structure hw', 2.0, _j['centroid'][0], 0, 20, 'ESTIMATE')
for k in ('PETG_tray_xt60_v6', 'PETG_battery_shoe_v6', 'PETG_gps_shelf_v6', 'PETG_camera_cradle_thumb_v6', 'PETG_horn_flap_L_v6', 'PETG_horn_flap_R_v6'):
    add(k, 'printed internal', P6[k]['mass_g'], *P6[k]['centroid'], 'v6_parts, PETG 1.27')
NP = json.load(open(H + '/new_parts/new_parts.json'))
for k in ('BALLAST_POD_nose', 'BALLAST_POD_cap'):
    add(k + ' (empty, PETG)', 'ballast', NP[k]['mass_g'], *NP[k]['centroid'], 'new_parts, PETG 1.27')
tk = P6['_tailkit_v6']
add('tail shim kit: 4 x 0.5 PETG washers + M3x25 nylon + M3 insert', 'fasteners', 4 * NP['TAILKIT_shim_washer_0p5']['mass_g'] + 1.4, tk['x_screw'], 0, 261, 'est.')
if COTS:
    add(f'CNHL Black 3S 1300 Ver.2.0 130C (78x39x19, {BATT_G:g} g +-5)', 'battery', BATT_G, 324 + 39, 0, 25.6 + 9.5, 'chinahobbyline listing 113 g (CONFIRMED listing; weigh on receipt)')
else:
    add(f'CNHL Black 3S 1300 100C (78x35x28, {BATT_G:g} g)', 'battery', BATT_G, 324 + 39, 0, 25.6 + 14, 'listing; shoe front stop x 324')
add('XT60 pair (lead <= 40 mm) + 2 velcro straps', 'battery', 7.5, 305, 0, 32, 'base CSV mass')
if not COTS:
    add('SpeedyBee F405 WING MINI (stack x 266)', 'avionics', 19.0, 267.5, 0, 41.5, 'listing 19 g')
    add('SpeedyBee BLS 35A Mini Ver.2 4-in-1 (stack x 266)', 'avionics', 7.2, 266, 0, 27.8, 'listing')
    add('470 uF ESC cap', 'avionics', 2.0, 236.5, 8, 30, 'est.')
    add('Hobbywing UBEC 5A (bay +y wall, 3+ mm gap)', 'avionics', 21.0, 370, 36.0, 45, 'listing 21 g')
    add('Matek M10Q-5883 GPS on the v6 shelf', 'avionics', 9.0, 424, 0, 111.0, 'Matek 9 g')
    add('RadioMaster RP1 Ver.2 (antenna vertical, -y wall)', 'avionics', 2.2, 298.5, -36, 48, 'listing 2.2 g')
else:
    add('ARK FPV FC (ArduPilot) 36.5x36x8.3', 'avionics', 7.5, 267.0, 0, 41.25, 'arkelectron.com 7.5 g (CONFIRMED)')
    add('ARK 4IN1 ESC (solder pads) 43x40.5x7.6', 'avionics', 14.5, 267.0, 0, 28.3, 'arkelectron.com 14.5 g (CONFIRMED)')
    add('ARK 12S PAB power module 38.1x22x11.3 (on top of FC, 4 mm gap)', 'avionics', 11.5, 267.0, 0, 55.05, 'arkelectron.com 11.5 g (CONFIRMED)')
    add('ARK SAM GPS MINI on the v6 shelf', 'avionics', 8.0, 424.0, 0, 109.5, 'arkelectron.com 8 g (CONFIRMED)')
    add('Pololu D24V50F5 5 V 5 A servo BEC 17.8x20.3x8.8 on a PETG pad, +y wall of the H2 bay', 'avionics', 3.0, 365.0, 34.0, 50.0, 'pololu.com/product/2851 3.0 g (CONFIRMED)')
    add('RadioMaster RP1 Ver.2 + 65 mm T antenna (antenna out of hull)', 'avionics', 2.2, 300.0, -36, 42, 'listings 2.2 g incl antenna (CONFIRMED)')
add('RunCam Thumb (52x19x13, 9.8 g) on the PETG cradle', 'camera', 9.8, 220.0, 0, P6['_camera']['seat_z'] + 6.5, 'runcam.com 9.8 g')
add(f'2 x AEO Power-X 30 mm EDF ({EDF_G:g} g each, UNCONFIRMED Kv/length)', 'propulsion', 2 * EDF_G, 162.3, 0, 75, 'listing 25.8 g each')
add(f'Himax CR2805-1430 contra (est. {CONTRA_G:g} g, UNCONFIRMED)', 'propulsion', CONTRA_G, 973.7, 0, 311.25, 'ESTIMATE - weigh it')
if PROP == '7x5':
    add('APC 7x5E + 7x5EP pair (APC 0.28 oz = 7.94 g each)', 'propulsion', 15.9, 948.3, 0, 311.25, 'ESTIMATE')
else:
    add('APC 6x4E + 6x4EP', 'propulsion', 10.2, 948.3, 0, 311.25, 'APC 5.1 g each')
if VISION:     # v6.2: PRIMARY height wand on the port float rear (x 745, y +544) - expendable, waterproof, contactless
    for k in ('PETG_wand_pod_v6', 'PETG_wand_hub_v6', 'PETG_wand_cap_v6', 'PETG_wand_skid_v6'):
        add(k, 'height wand', P6[k]['mass_g'], *P6[k]['centroid'], 'v6_parts, PETG 1.27 solid (conservative)')
    add('Wand rod: 3/32 in CF x 201 mm (BOM 1.25 row, 1:40)', 'height wand', 1.4, *P6['STDIN_wand_rod']['centroid'], 'density 1.6 g/cc x 4.45 mm2 x 201 mm')
    add('3 mm stainless pin (BOM 1.12), 9 mm used', 'height wand', 0.5, 745.0, 547.2, 18.0, 'steel 7.9 g/cc')
    add('Diametric magnet 6x2.5 (hub) + 6x3 fuse magnet + 6x1 steel disc + shim', 'height wand', 1.4, 750.0, 544.0, 17.0, 'ESTIMATE (N42 ~0.5/0.65/0.2)')
    add('Torsion spring, music wire (BOM 1.11)', 'height wand', 0.3, 745.0, 544.0, 18.0, 'ESTIMATE')
    add('AS5600 board (Adafruit 6357) in the pod + potting epoxy (832C)', 'height wand', 2.4, 745.0, 537.2, 18.0, 'ESTIMATE 1.5 g board + 0.9 g potting; weigh it')
    if not COTS: add('Wand lead: 4 x 30 AWG ~0.9 m float->wing->hull->FC, tether, UHMW tape', 'height wand', 1.3, 600.0, 270.0, 15.0, 'ESTIMATE')
SV = json.load(open(H + '/linkage_v6.json'))['servo_pos']
add('ES08MA II aileron (side-mount, -y web) + 2-arm horn', 'servos', 13.5, SV['aileron'][0], -19.0, 55, 'listing 12.9 + horn')
add('ES08MA II flap (side-mount, +y web) + 1-arm horn', 'servos', 13.5, SV['flap'][0], 19.0, 55, 'listing 12.9 + horn')
FS = P6['_fin_servos']
add('ES08MA II rudder (lower fin) + horn', 'servos', 13.4, FS['rudder']['xc'], FS['rudder']['y_case_bottom'] + 10, 145, 'listing')
add('ES08MA II elevator (upper fin) + horn', 'servos', 13.4, FS['elevator']['xc'], FS['elevator']['y_case_bottom'] - 10, 240, 'listing')
if COTS:
    for k, lab in (('PETG_tof_frame_v6', 'ToF PETG frame + lid'), ('PETG_tof_hood_v6', 'ToF PETG spray hood')):
        k5 = k.replace('_v6', '_v65')
        if k5 in V65: add(k5 + ' (bonded doubler)', 'ToF', V65[k5]['mass_g'], *V65[k5]['centroid'], 'v65 part, PETG 1.27'); continue
        add(k, 'ToF', P6[k]['mass_g'], *P6[k]['centroid'], 'v6_parts, PETG 1.27')
    add('ToF module VL53L1X (Pololu 3415 0.5 g w/o pins)', 'ToF', 0.5, 636.0, -40.0, 3.0, 'Pololu 0.5 g (CONFIRMED)')
    add('ToF PMMA window 12x10x1.2', 'ToF', 0.2, 640.0, -40.0, 0.6, 'calc')
    add('ToF black gasket 0.8 mm + septum', 'ToF', 0.05, 640.0, -40.0, 1.6, 'ESTIMATE')
    wj = json.load(open(H + '/wiring_v6.json'))
    SC = {'P5': 1150 / 1050, 'P6': 1150 / 1050, 'B1': 0.518 / 0.326, 'B2': 0.518 / 0.326}     # v6.6: tail phase leads cut at 1.15 m; servo bus B1/B2 22 -> 20 AWG
    for r in wj['rows']:
        f = SC.get(r['id'], 1.0)
        add(f"wiring {r['id']}: {r['wire'][:90]}" + (f' (v6.6 x{f:.3f})' if f != 1 else ''), 'wiring', r['mass_g'] * f, r['x'], r['y'], r['z'], 'wiring_v6.py (ESTIMATE)' + (' scaled v6.6' if f != 1 else ''))
    add('C2 camera 5 V lead, 26 AWG 150 mm, PAB 5.2 V -> RunCam (v6.6)', 'wiring', 0.6, 240.0, 0, 110.0, 'electrical README v6.4 (ESTIMATE)')
    add('U7 I2C splice board + 3V3 LDO (v6.6)', 'avionics', 1.0, 296.0, 26.0, 62.0, 'electrical README v6.4 (ESTIMATE)')
    add('D1 Schottky diode-OR (SS14) in the B3 RP1 backup lead, heat-shrunk (v6.6)', 'avionics', 0.1, 312.0, 14.0, 70.0, 'electrical README v6.4')
    add('C3 330 uF 25 V low-ESR bus cap at the ESC battery pads + leads (v6.6)', 'avionics', 4.0, 238.0, 22.0, 44.0, 'bspice README (~4 g, ESTIMATE)')
    add('grommets / PTFE sleeve at the v6.6 wire pass-throughs', 'wiring', 0.8, 900.0, 0, 120.0, 'ESTIMATE')
    add('stainless spring-wire hinge-pin allowance 1.5 mm (wing hinge lines; where no torque rod/spine)', 'linkage hw', 8.0, 740.0, 0, 5, 'ASSUMED pending hinge-line audit (14 g/m)')
    add('stainless spring-wire hinge-pin allowance 1.5 mm (tail hinge lines)', 'linkage hw', 5.0, 1150.0, 0, 260, 'ASSUMED pending hinge-line audit')
    add('SS spring-wire pushrods 1.0-1.2 mm ~0.55 m + 6 metal clevises/EZ-connectors (replaces plain-steel row)', 'linkage hw', 7.9, 820.0, 0, 120, 'carried from base CSV mass')
    add('brass sleeves (flap torque horn x2, wand hub) + dry PTFE lube', 'linkage hw', 0.9, 725.0, 0, 8, 'ESTIMATE')
if COTS and KV.get('trim', '1') == '1':     # the port wand + its lead put the CG ~5 mm to port: cancel with dead weight in the starboard float nose
    Sy = sum(r['mass_g'] * r['y_mm'] for r in rows); mt = Sy / 525.9
    add('TRIM ballast: lead/steel in starboard float nose cancels the port-wand roll moment (CG y -> 0)', 'ballast', mt, 589.7, -525.9, 4.1, 'computed: sum(m*y)/525.9; replace by a twin wand if a 2nd AS5600 channel is wanted')
M = sum(r['mass_g'] for r in rows); X = sum(r['mass_g'] * r['x_mm'] for r in rows) / M
Y = sum(r['mass_g'] * r['y_mm'] for r in rows) / M; Z = sum(r['mass_g'] * r['z_mm'] for r in rows) / M
pc = lambda x: 100 * (x - MAC_LE) / MAC
XB, ZB = 61.3, 70.0
res = dict(hull=HULLMAT, prop=PROP, contra_g=CONTRA_G, edf_g=EDF_G, batt_g=BATT_G, auw_no_ballast=round(M, 1), cg_x=round(X, 1), cg_y=round(Y, 2), pct=round(pc(X), 2), cg_z=round(Z, 1), ballast={})
print(f'hull {HULLMAT} prop {PROP}: AUW (no ballast) {M:.1f} g, CG x {X:.1f} mm = {pc(X):.1f} % MAC, y {Y:.2f}, z {Z:.1f}')
for p in (44, 45, 46):
    xt = MAC_LE + p / 100 * MAC; b = M * (X - xt) / (xt - XB)
    res['ballast'][p] = dict(g=round(b, 1), auw=round(M + max(b, 0), 1), x_target=round(xt, 1))
    print(f'  ballast at x {XB} for {p}% (x {xt:.1f}): {b:.1f} g -> AUW {M + max(b, 0):.1f} g')
# inertia about the 45 % CG with ballast (point masses; panel/plate self-inertia not included -> ~5-10 % low on Ixx)
b45 = max(res['ballast'][45]['g'], 0); pts = [(r['mass_g'], r['x_mm'], r['y_mm'], r['z_mm']) for r in rows] + [(b45, XB, 0, ZB)]
Mt = sum(p[0] for p in pts); xc = sum(p[0] * p[1] for p in pts) / Mt; zc = sum(p[0] * p[3] for p in pts) / Mt
I = dict(Ixx=0, Iyy=0, Izz=0, Ixz=0)
for m, x, y, z in pts:
    dx, dy, dz = (x - xc) / 1000, y / 1000, (z - zc) / 1000; m /= 1000
    I['Ixx'] += m * (dy * dy + dz * dz); I['Iyy'] += m * (dx * dx + dz * dz); I['Izz'] += m * (dx * dx + dy * dy); I['Ixz'] += m * dx * dz
res['at45'] = dict(mass_kg=round(Mt / 1000, 4), cg_x_m=round(xc / 1000, 4), cg_z_m=round(zc / 1000, 4), inertia_point_mass_kgm2={k: round(v, 4) for k, v in I.items()})
print('  at 45 %:', res['at45'])
tag = f'{HULLMAT}_{PROP}_v66'
out = ROOT + f'/reports/v66_mass_cg_{tag}_2026-12-06.csv'
with open(out, 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    w.writerow(dict(item='TOTAL (no ballast)', mass_g=round(M, 1), x_mm=round(X, 1), z_mm=round(Z, 1), source=f'{pc(X):.1f} % MAC'))
json.dump(res, open(H + f'/v66/mass_v66_{tag}.json', 'w'), indent=1)
