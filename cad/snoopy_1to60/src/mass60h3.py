"""[h3 FROZEN Rev A baseline: 0.8 mm upper walls/lids/fin, EPP 20 g/L, else h2] Project Snoopy Rev A HYBRID (1:60) - mass & CG roll-up (printed hull + EPP foam surfaces + in-hull servos).
Configs: CRAWL (no ballast; walk/run pockets kept empty), RUN (walk/run hardware fitted, battery re-trimmed by detent).
Grades: V vendor-verified, B earlier verified table, A estimate, CAD from geometry."""
import os, sys, json, csv
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, trimesh
import geom60 as G
G.TAG = 'snoopy_1to60_revA_hybrid_h3'
ROOT = os.path.join(HERE, '..'); OUT = os.path.join(ROOT, 'exports_hybrid_h3'); REP = os.path.join(ROOT, 'reports')
M = json.load(open(os.path.join(OUT, 'manifest.json')))
RHO_EPP = float(os.environ.get('RHO_EPP', '0.020'))           # g/cm3 = 20 g/L (h3: JSP ARPRO / ARPLANK 1.3 pcf class; weigh the sheet)
FILM_TOP, FILM_BOT = 42.0, 75.0                                # g/m2: 1.7 mil (A, scaled) top, 3 mil (V: 15.6 g/ft on 27 in roll) bottom
RHO = {'LW-PLA': G.RHO_LW, 'PETG': G.RHO_PETG, 'PLA': G.RHO_PLA, 'EPP30': RHO_EPP / 1000 * 1000}
rows = []
def item(name, group, m, x, y, z, grade, cfg=('crawl', 'run'), note=''):
    rows.append(dict(name=name, group=group, mass_g=float(m), x=float(x), y=float(y), z=float(z), grade=grade, cfg=set(cfg), note=note))

film_area = 0.0; film_m = 0.0
for k, v in M.items():
    if v['kind'] == 'ref':
        continue                                              # carbon/steel reference bodies: charged explicitly below
    mat = v['material']; Vt, Vf = v['volume_mm3'], v['feature_volume_mm3']
    if k.startswith('M1_outlet'): mat = 'PLA'
    if mat == 'EPP30':
        m = Vt / 1000 * RHO_EPP
        A = trimesh.load(os.path.join(OUT, 'stl', v['file'] + '.stl')).area   # mm2 (includes small bores; film wraps outside)
        fm = A / 1e6 * 0.5 * (FILM_TOP + FILM_BOT) * 1.08         # 8 % overlap/LE wraps
        film_area += A; film_m += fm
        item(k, 'EPP foam surfaces', m, *v['centroid'], 'CAD', note=f'EPP {RHO_EPP*1000:.0f} g/L, {Vt/1000:.1f} cm3')
        item('film: ' + k, 'covering film', fm, *v['centroid'], 'A', note=f'{A/1e4:.1f} dm2 x {0.5*(FILM_TOP+FILM_BOT):.0f} g/m2 x 1.08')
        continue
    if mat == 'LW-PLA': m = (Vt - Vf) * RHO['LW-PLA'] + Vf * RHO['PLA']
    else: m = Vt * RHO[mat]
    grp = 'sleds (PETG)' if v['kind'] == 'sled' else 'printed airframe'
    item(k, grp, m, *v['centroid'], 'CAD', note=f'{mat}, {Vt/1000:.1f} cm3 (features {Vf/1000:.1f} cm3 @ PLA)')
P = [r for r in rows if r['group'] == 'printed airframe']; sm = sum(r['mass_g'] for r in P)
item('NO PAINT: joint/ledge/servo-exit sealant only (silicone grease O-ring faces + 4 g PU/CA sealant)', 'finish', 4.0,
     sum(r['mass_g'] * r['x'] for r in P) / sm, 0, sum(r['mass_g'] * r['z'] for r in P) / sm, 'A')
xs_w = G.xle_at(150) + 0.5 * G.chord_at(150)
item('foam adhesive (UHU Por / foam-safe CA / 3M 77 mist under film)', 'finish', 7.0, xs_w, 0, 4.0, 'A')
item('hinge tape (Blenderm-class) 6 hinges', 'finish', 2.0, 500, 0, 30, 'A')
item('hatch gaskets (1 mm closed-cell tape, 3 hatches) + vent baffle grease', 'finish', 1.5, 400, 0, 74, 'A')
# propulsion / power (as Rev A all-PLA, with the cheap fixes)
E = G.EDF; N = G.NAC
item('XFly Galaxy X4 40 mm EDF (1413-5000Kv), single bow fan', 'propulsion', 40.0, E['x_front'] + E['L'] / 2, 0, E['z'], 'B')
item('Himax CR2805-1430 contra + 2x APC 6x4E/EP (assembly est.)', 'propulsion', 73.0, N['x0'] - 28.0, 0, N['axis_z'], 'A')
item('ARK 4IN1 ESC (4 x 50 A), M2 sled', 'power/avionics', 14.5, 226.0, 0, G.Z_RAIL[0] + 7.0, 'B')
H = json.load(open(os.path.join(OUT, 'hybrid_params.json'))); BT = H['bat']
item('CNHL MiniStar 3S 1000 mAh 100C (listing 98 g +-5, 28x29x62 mm; verify) on the quick-swap shoe', 'battery', 98.0, BT['pack_cx'], 0, BT['pack_cz'], 'A', note='listing weight; incl. its own leads; weigh the real pack')
item('Amass XT90 pair (plug on shoe, socket in the floating cage)', 'battery', 8.0, BT['xc'], 0, BT['zs'] + 8.0, 'A', note='class mass 7-9 g per pair; verify')
item('2 x velcro pack straps 8 mm x 140 mm', 'battery', 1.0, BT['pack_cx'], 0, BT['zpk'], 'A')
item('ARK PAB power module (M2 rear sled)', 'power/avionics', 11.5, 270.0, 0, G.Z_RAIL[0] + 6.0, 'B')
item('5 V 5 A UBEC (servos + camera), M2 rear sled', 'power/avionics', 15.0, 284.0, 0, G.Z_RAIL[0] + 6.0, 'A', note='class mass 12-18 g; verify')
item('ARK FPV flight controller (stacked on ESC, M2)', 'power/avionics', 7.5, 226.0, 0, G.Z_RAIL[0] + 14.0, 'B')
item('ARK SAM GPS MINI (foam-taped under the H4 servo-bay lid; keeps compass away from the lid cams)', 'power/avionics', 8.0, 472.0, 0, G.HATCH_Z + 2.0, 'B')
item('ELRS receiver RP1 + T-antenna', 'power/avionics', 2.0, 440.0, 0, 70.0, 'A')
item('ARK CANnode (rudder + elevator PWM, M4)', 'power/avionics', 5.0, 540.0, 0, G.Z_RAIL[1] + 5.0, 'A')
item('RunCam Thumb Pro 4K (cockpit)', 'camera', 16.0, 200.0, 0, 80.0, 'B')
item('microSD cards', 'camera', 0.8, 300.0, 0, 50.0, 'A')
# servos: 2 x ES08MA II in the M3 upper bay (hang from shelf z 71), 3 x ES9051 (2 fin-root/fin, 1 outlet)
zs = H['shelf_z'] - 12.0
item('EMAX ES08MA II aileron servo (M3 shelf, drives both ailerons)', 'servos', 12.9, H['servo_x_ail'], 0, zs, 'B')
item('EMAX ES08MA II flap servo (M3 shelf, drives both flaps)', 'servos', 12.9, H['servo_x_flap'], 0, zs, 'B')
F = G.FIN
def fin_x(z):
    f = (z - F['z_root']) / F['h']; return F['x_le_root'] + f * (F['x_le_top'] - F['x_le_root']), F['c_root'] + f * (F['c_top'] - F['c_root'])
for nm, zz in (('elevator', F['z_root'] + 14), ('rudder', F['z_top'] - 16)):
    xl, c = fin_x(zz); item(f'ES9051 {nm} servo (printed fin)', 'servos', 4.6, xl + 0.45 * c, 0, zz, 'V')
item('ES9051 outlet-swivel servo (M1 upper)', 'servos', 4.6, 165.0, 0, 70.0, 'V')
# wiring
item('socket lead 12 AWG 2x0.14 m (cradle socket -> M2 PAB) + heat-shrink', 'wiring', 2 * 0.14 * 32 + 1.0, 320.0, 0, 40.0, 'A')
item('EDF phase leads 3x18 AWG 0.15 m + 3 pairs 3.5 mm gold bullets', 'wiring', 3 * 0.15 * 9 + 3 * 1.0, 200.0, 0, 50.0, 'A')
item('tail phase leads 3x18 AWG 0.52 m (M2 ESC->fin->nacelle) + MR30 pair', 'wiring', 3 * 0.52 * 9 + 2.5, 520.0, 0, 90.0, 'A')
item('servo / CAN / GPS / camera leads ~1.6 m + JST-GH (no wing leads)', 'wiring', 1.6 * 4 + 3.0, 430.0, 0, 55.0, 'A')
item('wiring contingency (heat-shrink, ties, Velcro)', 'wiring', 8.0, 400.0, 0, 50.0, 'A')
# structure + linkage hardware
xsp = lambda y: G.xle_at(y) + G.X_SPAR * G.chord_at(y)
item('2 x carbon spar tube 6/4 mm x 194 mm (24 g/m)', 'structure hw', 2 * 0.194 * 24, xsp(100), 0, 10.0, 'A')
item('2 x carbon strip 1x3 mm x 155 mm (bottom spar cap)', 'structure hw', 2 * 0.155 * 4.65, xsp(110), 0, 0.5, 'A')
item('2 x carbon tail joiner 3 mm x 69 mm', 'structure hw', 2 * 0.069 * 11, G.TAIL['x_le'] + 40, 0, G.TAIL['z'], 'A')
item('2 x carbon flap torque tube 3/2 mm x 108 mm (6.1 g/m)', 'linkage hw', 2 * 0.108 * 6.1, 477.0, 0, 3.7, 'A')
item('2 x steel aileron torque rod 1.5 mm x 226 mm (13.9 g/m)', 'linkage hw', 2 * 0.226 * 13.9, 477.5, 0, 3.7, 'A')
item('steel pushrods 1.2 mm: 4 lateral + 4 vertical + elevator + rudder (0.42 m)', 'linkage hw', 0.42 * 8.9, 520.0, 0, 50.0, 'A')
item('4 bellcranks + 6 horns + clevises/ball links', 'linkage hw', 4.5, 470.0, 0, 35.0, 'A')
item('4 brass stuffing tubes 3/2 x 12 mm + grease; PTFE guide tube 0.12 m', 'linkage hw', 4 * 0.4 + 1.0 + 0.6, 475.0, 0, 44.0, 'A')
item('M2 heat-set inserts (18) + M2 screws (18) + pins', 'structure hw', 18 * 0.12 + 18 * 0.30, 430.0, 0, 30.0, 'A')
item('2 x Ø2 carbon float pins', 'structure hw', 0.6, G.xle_at(G.SEMI) + 0.5 * G.CT, 0, 4.5, 'A')
# walk/run hardware (run only; pockets stay empty in crawl - no ballast)
FUT = [
 ('DJI O4 Air Unit Pro camera module', 16.4, G.MODX['M2'][0] + 14.0, -13.0, 67.0, 'V'),
 ('DJI O4 Air Unit Pro transmission module (M4 pocket)', 15.6, 526.0, 0, G.Z_RAIL[1] + 6.0, 'V'),
 ('2x DJI O4 antennas', 4.2, 600.0, 0, 95.0, 'V'), ('O4 cables/mount', 3.0, 500.0, 0, G.Z_RAIL[1] + 6.0, 'A'),
 ('Meshtastic node RAK19003 + RAK4631 (M4 pocket)', 9.0, 561.0, 0, G.Z_RAIL[1] + 6.0, 'A'),
 ('915 MHz LoRa antenna in the fin LE', 4.0, 615.0, 0, 120.0, 'A'),
]
for nm, m, x, y, z, gr in FUT:
    item(nm, 'walk/run hardware', m, x, y, z, gr, cfg=('run',))

def rollup(cfg, battery_x=None):
    R = [dict(r) for r in rows if cfg in r['cfg']]
    if battery_x is not None:
        for r in R:
            if r['group'] == 'battery' and r['name'].startswith('CNHL'): r['x'] = battery_x
    m = sum(r['mass_g'] for r in R); cg = [sum(r['mass_g'] * r[a] for r in R) / m for a in 'xyz']
    Iyy = sum(r['mass_g'] * ((r['x'] - cg[0]) ** 2 + (r['z'] - cg[2]) ** 2) for r in R) / 1e9
    Ixx = sum(r['mass_g'] * ((r['y'] - cg[1]) ** 2 + (r['z'] - cg[2]) ** 2) for r in R) / 1e9
    return R, m, cg, Ixx, Iyy

MAC, XLE = G.MAC, G.X_MAC_LE
X_TARGET_MAC = float(os.environ.get('CG_TARGET_MAC', '0.48'))
rail_x0 = G.MODX['M3'][0] + G.T + 0.2; rail_end = 456.0; sled_len = 100.0   # battery sled on the M3 lower rails, kept clear of the servo/rod zone (x > 456)
def battery_for(cfg, target_mac):
    R, m, cg, *_ = rollup(cfg); mb = 98.0; xb0 = [r['x'] for r in R if r['group'] == 'battery'][0]
    xb = xb0 + (XLE + target_mac * MAC - cg[0]) * m / mb
    det = rail_x0 + 5.0 * np.arange(1, 40); det = det[det + sled_len <= rail_end + 1e-6]
    xc_fix = BT['pack_cx']; idx = int(round((H['cradle_x0'] - rail_x0) / 5))
    return dict(x_centre_ideal=xb, cradle_detent_index=idx, x_centre_detent=xc_fix, pack_offset_from_cradle_x0=xc_fix - H['cradle_x0'],
                x_per_detent_shift_cg_mm=5.0 * mb / m, in_range=bool(det[0] + 62 <= xb <= det[-1] + 62))

if __name__ == '__main__':
    out = dict(MAC_mm=MAC, X_MAC_LE_mm=XLE, target_mac=X_TARGET_MAC, rho_epp_g_per_L=RHO_EPP * 1000,
               film_g_m2=dict(top=FILM_TOP, bottom=FILM_BOT), film_area_dm2=film_area / 1e4, film_mass_g=film_m)
    res = {}; bat = {}
    for cfg in ('crawl', 'run'):
        bat[cfg] = battery_for(cfg, X_TARGET_MAC)
        R, m, cg, Ixx, Iyy = rollup(cfg, battery_x=bat[cfg]['x_centre_detent'])
        res[cfg] = dict(mass_g=m, cg_mm=cg, cg_mac=(cg[0] - XLE) / MAC, Ixx_kgm2=Ixx, Iyy_kgm2=Iyy)
        with open(os.path.join(REP, f'{G.TAG}_mass_{cfg}.csv'), 'w', newline='') as fh:
            w = csv.writer(fh); w.writerow(['item', 'group', 'mass_g', 'x_mm', 'y_mm', 'z_mm', 'grade', 'note'])
            for r in sorted(R, key=lambda r: r['group']):
                w.writerow([r['name'], r['group'], f"{r['mass_g']:.2f}", f"{r['x']:.1f}", f"{r['y']:.1f}", f"{r['z']:.1f}", r['grade'], r['note']])
            w.writerow(['TOTAL', '', f'{m:.1f}', f'{cg[0]:.1f}', f'{cg[1]:.2f}', f'{cg[2]:.1f}', '', f'CG {res[cfg]["cg_mac"]:.3f} MAC'])
    # run config with the CRAWL battery position (no re-trim) for reference
    R, m, cg, *_ = rollup('run', battery_x=bat['crawl']['x_centre_detent'])
    res['run_no_retrim'] = dict(mass_g=m, cg_mm=cg, cg_mac=(cg[0] - XLE) / MAC)
    out['battery'] = bat; out['configs'] = res
    grp = {}
    for cfg in ('crawl', 'run'):
        R, *_ = rollup(cfg, battery_x=bat[cfg]['x_centre_detent'])
        for r in R: grp.setdefault(r['group'], {}).setdefault(cfg, 0.0); grp[r['group']][cfg] += r['mass_g']
    out['groups'] = grp
    R, m, *_ = rollup('crawl'); out['grade_split_crawl'] = {}
    for r in R: out['grade_split_crawl'][r['grade']] = out['grade_split_crawl'].get(r['grade'], 0) + r['mass_g']
    out['cg_shift_per_detent_mm'] = 5.0 * 98.0 / res['crawl']['mass_g']
    out['target_band_g'] = [720, 800]
    json.dump(out, open(os.path.join(REP, f'{G.TAG}_mass_cg.json'), 'w'), indent=1, default=float)
    print(json.dumps(out, indent=1, default=lambda o: round(float(o), 3)))
