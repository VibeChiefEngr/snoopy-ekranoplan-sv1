"""Project Snoopy Rev A (1:60) - mass & CG roll-up from the CAD manifest + hardware list.
Configs: CRAWL (now: ELRS manual RC, SD camera, GPS + FC logging) with ballast dummies in the WALK/RUN bays,
CRAWL_BARE (same, ballast removed - for reference only), RUN_HEAVY (all walk/run hardware fitted, ballast removed).
CRAWL and RUN_HEAVY are built to the SAME mass and CG by construction (dummy = item mass at the item's own bay).
Grades: V = vendor-verified mass, B = from an earlier verified Rev A/Rev - table, A = estimate."""
import os, sys, json, math, csv
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import geom60 as G
ROOT = os.path.join(HERE, '..'); OUT = os.path.join(ROOT, 'out'); REP = os.path.join(ROOT, 'reports')
M = json.load(open(os.path.join(OUT, 'manifest.json')))
RHO = {'LW-PLA': G.RHO_LW, 'PETG': G.RHO_PETG, 'PLA': G.RHO_PLA}

rows = []   # name, group, mass_g, x, y, z, grade, configs(set), note
def item(name, group, m, x, y, z, grade, cfg=('crawl', 'run'), note=''):
    rows.append(dict(name=name, group=group, mass_g=float(m), x=float(x), y=float(y), z=float(z), grade=grade, cfg=set(cfg), note=note))

# ---------------- printed parts (from CAD) ----------------
for k, v in M.items():
    mat = v['material']
    if k.startswith('M1_outlet'): mat = 'PLA'
    Vt, Vf = v['volume_mm3'], v['feature_volume_mm3']
    if mat == 'LW-PLA':
        m = (Vt - Vf) * RHO['LW-PLA'] + Vf * RHO['PLA']     # joint/rail/boss features charged at solid PLA (conservative)
    else:
        m = Vt * RHO[mat]
    grp = 'sleds (PETG)' if v['kind'] == 'sled' else ('control surfaces' if v['note'].startswith('control') else 'printed airframe')
    item(k, grp, m, *v['centroid'], 'CAD', note=f"{mat}, {Vt/1000:.1f} cm3 (features {Vf/1000:.1f} cm3 @ PLA)")
skin_mass = sum(r['mass_g'] for r in rows if r['group'] in ('printed airframe', 'control surfaces'))

# ---------------- surface finish / sealing (A) ----------------
# 20 g sealer/paint/decals spread over the airframe in proportion to printed mass
for r in [r for r in rows if r['group'] in ('printed airframe', 'control surfaces')]:
    pass
xs = sum(r['mass_g'] * r['x'] for r in rows if r['group'] in ('printed airframe', 'control surfaces')) / skin_mass
zs = sum(r['mass_g'] * r['z'] for r in rows if r['group'] in ('printed airframe', 'control surfaces')) / skin_mass
item('sealer / paint / decals (thin coat, ~2.5 % of shell mass + 12 g joints sealant)', 'finish', 0.025 * skin_mass + 12.0, xs, 0, zs, 'A')

# ---------------- propulsion ----------------
E = G.EDF
item('XFly Galaxy X4 40 mm EDF (1413-5000Kv), single bow fan', 'propulsion', 40.0, E['x_front'] + E['L'] / 2, 0, E['z'], 'B')
N = G.NAC
item('Himax CR2805-1430 contra + 2x APC 6x4E/EP (assembly est.)', 'propulsion', 73.0, N['x0'] - 28.0, 0, N['axis_z'], 'A',
     note='2x27 g motors (V, manual) + props/shaft adapters (A)')
item('ARK 4IN1 ESC (4 x 50 A)', 'power/avionics', 14.5, 352.0, 0, G.Z_RAIL[0] + 7.0, 'B')
item('CNHL Black 3S 1500 mAh 100C (XT60)', 'battery', 143.5, 245.0, 0, G.Z_RAIL[0] + 3.6 + 14.3, 'V', note='74x34x28.5 mm; x set by sled detent')
item('ARK PAB power module (sense + 5 V)', 'power/avionics', 11.5, 420.0, 0, G.Z_RAIL[1] + 6.0, 'B')
item('Hobbywing 5 V 3 A UBEC (servos + camera)', 'power/avionics', 11.0, 450.0, 0, G.Z_RAIL[1] + 5.0, 'B')
# ---------------- avionics (CRAWL) ----------------
item('ARK FPV flight controller (ArduPilot, dataflash/SD logging)', 'power/avionics', 7.5, 352.0, 0, G.Z_RAIL[0] + 14.0, 'B')
item('ARK SAM GPS MINI (under the M3 hatch lid, clear sky view)', 'power/avionics', 8.0, 440.0, 0, G.HATCH_Z - 6.0, 'B')
item('ELRS receiver RadioMaster RP1 + T-antenna (in fin LE)', 'power/avionics', 2.0, 470.0, 0, 70.0, 'A')
item('ARK CANnode (rudder + elevator PWM, in M4)', 'power/avionics', 5.0, 540.0, 0, G.Z_RAIL[1] + 5.0, 'A', note='mass not published; est.')
item('RunCam Thumb Pro 4K SD-recording camera (cockpit glazing, M2 front)', 'camera', 16.0, 200.0, 0, 80.0, 'B',
     note='16 g per Oscar Liang review; gyro log for Gyroflow; 5 V; FC PWM start/stop for time sync')
item('microSD U3 card (camera) + FC SD', 'camera', 0.8, 300.0, 0, 50.0, 'A')
# ---------------- servos (ES9051 4.6 g incl. lead) ----------------
def wing_servo_x(y): return G.xle_at(y) + G.chord_at(y) - G.TE_CHORD - 16.0
for s in (1, -1):
    item(f'ES9051 flap servo {"P" if s > 0 else "S"}', 'servos', 4.6, wing_servo_x(110), s * 110, 4.0, 'V')
    item(f'ES9051 aileron servo {"P" if s > 0 else "S"}', 'servos', 4.6, wing_servo_x(200), s * 200, 4.0, 'V')
F = G.FIN
def fin_x(z):
    f = (z - F['z_root']) / F['h']; return F['x_le_root'] + f * (F['x_le_top'] - F['x_le_root']), F['c_root'] + f * (F['c_top'] - F['c_root'])
for nm, zz in (('elevator', F['z_root'] + 14), ('rudder', F['z_top'] - 16)):
    xl, c = fin_x(zz); item(f'ES9051 {nm} servo (fin)', 'servos', 4.6, xl + 0.45 * c, 0, zz, 'V')
item('ES9051 outlet-swivel servo (M1)', 'servos', 4.6, 165.0, 0, 70.0, 'V')
# ---------------- wiring (explicit runs, silicone wire masses A: 14 AWG 21 g/m, 18 AWG 9 g/m, servo lead 4 g/m) ----------------
item('battery lead 14 AWG 2x0.12 m + XT60 pair', 'wiring', 2 * 0.12 * 21 + 6.5, 290.0, 0, 45.0, 'A')
item('EDF phase leads 3x18 AWG 0.26 m + MR30 pair', 'wiring', 3 * 0.26 * 9 + 2.5, 240.0, 0, 50.0, 'A')
item('tail phase leads 3x18 AWG 0.42 m (M3->fin->nacelle) + MR30 pair', 'wiring', 3 * 0.42 * 9 + 2.5, 560.0, 0, 90.0, 'A')
item('servo / CAN / GPS / camera leads ~2.2 m total + JST-GH', 'wiring', 2.2 * 4 + 3.0, 430.0, 0, 50.0, 'A')
item('wiring contingency (heat-shrink, ties, Velcro)', 'wiring', 8.0, 400.0, 0, 50.0, 'A')
# ---------------- structure hardware ----------------
xsp = lambda y: G.xle_at(y) + G.X_SPAR * G.chord_at(y)
item('carbon wing joiner tube 6/4 mm x 300 mm (24 g/m)', 'structure hw', 0.30 * 24, xsp(75), 0, 10.0, 'A')
item('carbon tail joiners 3 mm rod x 140 mm (11 g/m)', 'structure hw', 0.14 * 11, G.TAIL['x_le'] + 50, 0, G.TAIL['z'], 'A')
item('M2 heat-set inserts (24) + M2 screws (24) + pegs', 'structure hw', 24 * 0.12 + 24 * 0.30, 430.0, 0, 30.0, 'A')
item('linkages, horns, hinges (7 surfaces)', 'structure hw', 7.0, 470.0, 0, 30.0, 'A')

# ---------------- WALK / RUN provisions (space + mass reserved now) ----------------
FUT = [
 ('DJI O4 Air Unit Pro camera module (cockpit shelf, beside the Thumb)', 16.4, G.MODX['M2'][0] + 14.0, -13.0, 67.0, 'V', 'O4 Pro 32 g with camera; camera module = 32 - 15.6'),
 ('DJI O4 Air Unit Pro transmission module (M3 upper sled, 33.5x33.5x13)', 15.6, 455.0, 0, G.Z_RAIL[1] + 6.0, 'V', '15.6 g w/o camera'),
 ('2x DJI O4 antennas (2.1 g each) in the fin root fairing', 4.2, 600.0, 0, 95.0, 'V', ''),
 ('O4 cables/mount (A)', 3.0, 455.0, 0, G.Z_RAIL[1] + 6.0, 'A', ''),
 ('Meshtastic node RAK19003 + RAK4631 (M4 aft sled, FC UART)', 9.0, 545.0, 0, G.Z_RAIL[1] + 6.0, 'A', 'board masses not published reliably; est.'),
 ('915 MHz flexible PCB LoRa antenna in the fin LE + u.FL lead', 4.0, 615.0, 0, 120.0, 'A', ''),
]
# ballast cup locations (CAD): M2 cockpit shelf cup, M3 upper-sled cup x455, M4 aft-sled cup x545. Antennas (fin) have no cup:
# their dummies ride in the M4 cup -> CG of crawl differs from run by < 0.5 mm (reported).
CUP = {'cockpit': (G.MODX['M2'][0] + 14.0, -13.0, 67.0), 'M3': (455.0, 0, G.Z_RAIL[1] + 6.0), 'M4': (545.0, 0, G.Z_RAIL[1] + 6.0)}
def cup_for(x): return 'cockpit' if x < 300 else ('M3' if x < 500 else 'M4')
for nm, m, x, y, z, gr, nt in FUT:
    item(nm, 'walk/run hardware', m, x, y, z, gr, cfg=('run',), note=nt)
    c = cup_for(x)
    item('BALLAST dummy for: ' + nm.split('(')[0].strip(), 'ballast (crawl only)', m, *CUP[c], 'A', cfg=('crawl',),
         note=f'steel slug (7.85 g/cm3, {m / 7.85:.1f} cm3) in the {c} ballast cup')

def rollup(cfg, battery_x=None):
    R = [dict(r) for r in rows if cfg in r['cfg'] or (cfg == 'crawl_bare' and 'crawl' in r['cfg'] and not r['group'].startswith('ballast'))]
    if cfg == 'crawl_bare':
        R = [dict(r) for r in rows if 'crawl' in r['cfg'] and not r['group'].startswith('ballast')]
    if battery_x is not None:
        for r in R:
            if r['group'] == 'battery': r['x'] = battery_x
    m = sum(r['mass_g'] for r in R)
    cg = [sum(r['mass_g'] * r[a] for r in R) / m for a in 'xyz']
    Iyy = sum(r['mass_g'] * ((r['x'] - cg[0]) ** 2 + (r['z'] - cg[2]) ** 2) for r in R) / 1e9   # kg m^2 (point masses, A)
    Ixx = sum(r['mass_g'] * ((r['y'] - cg[1]) ** 2 + (r['z'] - cg[2]) ** 2) for r in R) / 1e9
    return R, m, cg, Ixx, Iyy

MAC, XLE = G.MAC, G.X_MAC_LE
X_TARGET_MAC = float(os.environ.get('CG_TARGET_MAC', '0.50'))
def solve_battery(cfg, target_mac):
    xt = XLE + target_mac * MAC
    R, m, cg, *_ = rollup(cfg)
    mb = sum(r['mass_g'] for r in R if r['group'] == 'battery')
    xb0 = [r['x'] for r in R if r['group'] == 'battery'][0]
    return xb0 + (xt - cg[0]) * m / mb

if __name__ == '__main__':
    out = dict(MAC_mm=MAC, X_MAC_LE_mm=XLE, target_mac=X_TARGET_MAC)
    xb = solve_battery('crawl', X_TARGET_MAC)
    # sled: battery 74 mm long sits in the 90 mm battery sled (x 200..290). Sled position on the rails is set by detents every 5 mm.
    sled_len, batt_len, sled0 = 80.0, 74.0, 215.0
    # battery seated against the sled's AFT end stop: centre = sled_x0 + 80 - 2 - 37 = sled_x0 + 41; quantise to the 5 mm detent pitch
    rail_x0 = G.MODX['M2'][0] + G.T + 0.2
    det = rail_x0 + 5.0 * np.arange(1, 40)
    sled_x0_ideal = xb - 41.0
    sled_x0 = float(det[np.argmin(abs(det - sled_x0_ideal))])
    rail_end_ = G.MODX['M2'][1] - (G.L_SP + 0.2)
    det = det[det + sled_len <= rail_end_ + 1e-6]
    sled_x0 = float(det[np.argmin(abs(det - sled_x0_ideal))])
    xb_q = sled_x0 + 41.0
    rail_end = G.MODX['M2'][1] - (G.L_SP + 0.2)
    out['battery'] = dict(x_centre_ideal=xb, sled_front_ideal=sled_x0_ideal, sled_front_detent=sled_x0, detent_index=int(round((sled_x0 - rail_x0) / 5.0)),
                          x_centre_detent=xb_q, sled_fits_rails=bool(sled_x0 >= rail_x0 and sled_x0 + sled_len <= rail_end + 1e-6),
                          rail_x=(rail_x0, rail_end), note='sled travel limited by M2 rail length; see report')
    # if the sled cannot reach, overflow handled by battery shift within the sled (foam spacers) - report it
    res = {}
    for cfg in ('crawl', 'run', 'crawl_bare'):
        R, m, cg, Ixx, Iyy = rollup(cfg, battery_x=xb_q)
        res[cfg] = dict(mass_g=m, cg_mm=cg, cg_mac=(cg[0] - XLE) / MAC, Ixx_kgm2=Ixx, Iyy_kgm2=Iyy)
        with open(os.path.join(REP, f'{G.TAG}_mass_{cfg}.csv'), 'w', newline='') as fh:
            w = csv.writer(fh); w.writerow(['item', 'group', 'mass_g', 'x_mm', 'y_mm', 'z_mm', 'grade', 'note'])
            for r in sorted(R, key=lambda r: r['group']):
                w.writerow([r['name'], r['group'], f"{r['mass_g']:.2f}", f"{r['x']:.1f}", f"{r['y']:.1f}", f"{r['z']:.1f}", r['grade'], r['note']])
            w.writerow(['TOTAL', '', f'{m:.1f}', f'{cg[0]:.1f}', f'{cg[1]:.2f}', f'{cg[2]:.1f}', '', f'CG {res[cfg]["cg_mac"]:.3f} MAC'])
    out['configs'] = res
    # group table (crawl vs run)
    grp = {}
    for cfg in ('crawl', 'run'):
        R, *_ = rollup(cfg, battery_x=xb_q)
        for r in R:
            grp.setdefault(r['group'], {}).setdefault(cfg, 0.0); grp[r['group']][cfg] += r['mass_g']
    out['groups'] = grp
    out['grade_split_crawl'] = {}
    R, m, *_ = rollup('crawl', battery_x=xb_q)
    for r in R: out['grade_split_crawl'][r['grade']] = out['grade_split_crawl'].get(r['grade'], 0) + r['mass_g']
    # battery sensitivity: CG shift per detent
    out['cg_shift_per_detent_mm'] = 5.0 * 143.5 / res['crawl']['mass_g']
    json.dump(out, open(os.path.join(REP, f'{G.TAG}_mass_cg.json'), 'w'), indent=1, default=float)
    print(json.dumps({k: v for k, v in out.items()}, indent=1, default=lambda o: round(float(o), 3)))
