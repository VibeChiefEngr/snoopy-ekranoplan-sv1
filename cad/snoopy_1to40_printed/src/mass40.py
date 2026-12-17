"""Mass / CG / performance for the all-printed 1:40 Snoopy (and 1:45 if exports_1to45 exists).
Printed masses come from the CAD manifest (volume x density). Bought parts are itemised below with positions in the
1:40 frame (x aft from the bow, y port +, z up from the keel datum of the shared trace). Performance re-uses the
validated scale-study physics (analysis/scale-study/src/study.py: evaluate) with its mass build-up replaced by this one.
Run:  ../venv/bin/python src/mass40.py      (from cad/snoopy_1to40_printed)"""
import os, sys, json, math, csv, copy
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
SC = float(os.environ.get('SNOOPY_SCALE', '40'))
import geom40 as G
import build40 as B
STUDY = os.path.abspath(os.path.join(ROOT, '..', '..', 'analysis', 'scale-study', 'src')); sys.path.insert(0, STUDY)
import catalog as C
import study as ST

EXP = os.path.join(ROOT, ('exports' if SC == 40 else f'exports_1to{int(SC)}') + ('_semi' if G.WING == 'semi' else ''))
TAG = f'1to{int(SC)}' + ('_semi' if G.WING == 'semi' else '')
CS_HINGE_K = G.WING_SCALE['SPAN'] * G.WING_SCALE['TE'] ** 2      # control-surface hinge moment vs the scale wing (span x chord^2)
RHO = {'LW-PLA': 0.62, 'PETG': 1.27, 'PLA': 1.24}
PETG_FILL = 0.85          # (A) PETG small parts: 3 walls + 40 % infill ~ 85 % of solid
k = 60.0 / SC / 1.5       # 1.0 at 1:40

# extra batteries (not in the study catalog)
C.BATTS['3S1000'] = dict(name='CNHL MiniStar 3S 1000 mAh 100C', s=3, Ah=1.0, C=100, mass_g=98.0, dims=(62, 29, 28), conn='XT60',
                         price='~n/a (A, not re-checked)', note='(B) h3 pick: 98 g +-5, 28x29x62 mm; weigh the real pack')
C.BATTS['3S1300'] = dict(name='CNHL Black 3S 1300 mAh 100C (class)', s=3, Ah=1.3, C=100, mass_g=118.0, dims=(72, 35, 25), conn='XT60',
                         price='~n/a (A, not checked)', note='(A) mass/dims ESTIMATE for the class (110-125 g); verify before buying')
PACKS = ['3S850', '3S1000', '3S1300', '3S1500']

def printed(rho_lw):
    man = json.load(open(os.path.join(EXP, 'manifest.json'))); rows = []
    for nm, d in man.items():
        mat = d['material']; rho = rho_lw if mat == 'LW-PLA' else RHO[mat] * (PETG_FILL if mat == 'PETG' and not nm.startswith('PIN_') else 1.0)
        q = d['qty']; m = d['volume_mm3'] / 1000 * rho
        xx = d['centroid'][0] if not nm.startswith('PIN_') else G.X_MAC_LE + 0.46 * G.MAC   # pins are spread over the airframe
        rows.append(dict(item=nm, group='printed ' + d['group'], qty=q, mass_g=m * q, x=xx, y=d['centroid'][1] if q == 1 else 0.0,
                         z=d['centroid'][2], grade='CAD', note=f"{mat} {d['volume_mm3'] / 1000:.1f} cm3 x {q} @ {rho:.2f} g/cm3"))
    return rows, man

def bought(pack, tail='CR2805+6x4E', av='cheap'):
    sp0 = B.spar_pt(B.Y_ROOT); sp1 = B.spar_pt(B.SPAR['y_end'])
    z0, zs = G.FIN['z_root'], B.Z_FIN_SPLIT
    fx = lambda z: B.fin_x(z)[0] + 0.42 * B.fin_x(z)[1]
    hs = B.HATCH_S['x'][0]; N = G.NAC
    b = C.BATTS[pack]; t = C.TAILS[tail]
    R = []
    def a(item, group, m, x, y, z, grade, note=''): R.append(dict(item=item, group=group, qty=1, mass_g=m, x=x, y=y, z=z, grade=grade, note=note))
    a(f"battery {b['name']}", 'battery', b['mass_g'], None, 0, 38 * k, 'B' if pack in ('3S850', '3S1000', '3S1500') else 'A', b['note'])
    a('XT60 pair + 2 velcro straps', 'battery', 7.5, None, 0, 40 * k, 'A')
    a('2 x AEO RC Power-X 30 mm EDF 8000Kv (fixed outlets)', 'propulsion', 2 * 25.8, 161 * k, 0, 75 * k, 'V', 'turbines-rc listing 25.8 g each')
    a(t['name'], 'propulsion', t['mass_g'], 933 * k, 0, 311.25 * k, 'A', 'h3 position x1.5; contra assembly mass is an estimate')
    for i, (nm, x, z) in enumerate((('aileron (both, torque rod)', hs + 22, B.SHELF_Z + 12), ('flap (both, torque tube)', hs + 50, B.SHELF_Z + 12),
                                     ('rudder (lower fin pocket)', fx(z0 + 22 * k), z0 + 22 * k), ('elevator (upper fin pocket)', fx(zs - 22 * k), zs - 22 * k))):
        a(f'EMAX ES08MA II {nm}', 'servos', 12.9, x, 0, z, 'V')
    if av == 'cheap':
        xa = B.HATCH_B['x'][0] + 25
        a('wing FC (SpeedyBee F405 WING MINI class, PDB + BEC + current sensor)', 'avionics', 22.0, xa, 0, 48 * k, 'A', 'class mass 18-25 g')
        a('4-in-1 BLHeli_S 35 A ESC 20x20 (2 EDF + 2 contra rotors)', 'avionics', 9.0, xa, 0, 42 * k, 'A', 'class mass 7-10 g')
        a('ELRS receiver (RadioMaster RP1 class) + antenna', 'avionics', 1.5, xa + 20, 0, 60 * k, 'A')
        a('M10 GPS + compass (BN-180/M10Q class) under the hatch lid', 'avionics', 8.0, B.HATCH_B['x'][1] - 20, 0, 100 * k, 'A')
        a('5 V 5 A UBEC (servos)', 'avionics', 10.0, 690 * k, 0, 40 * k, 'A', 'class mass 7-12 g')
    else:
        for nm, m in (('ARK 4IN1 ESC', 14.5), ('ARK PAB', 11.5), ('ARK FPV FC', 7.5), ('ARK SAM GPS MINI', 8.0), ('ELRS RX', 2.0), ('5 V 5 A UBEC', 15.0), ('ARK CANnode', 5.0)):
            a(nm, 'avionics', m, B.HATCH_B['x'][0] + 25, 0, 45 * k, 'B')
    a('RunCam Thumb Pro 4K on the H1 deck saddle + microSD', 'camera', 16.8, 205 * k, 0, G.deck_z(205 * k) + 12, 'B')
    L_sp = 2 * B.SPAR['y_end']
    a(f'carbon spar tube 8/6 x {L_sp:.0f} mm (34 g/m)', 'structure hw', 0.034 * L_sp, 0.5 * (sp0[0] + sp1[0]), 0, 0.5 * (sp0[2] + sp1[2]), 'A')
    a(f'2 x carbon tail spar 4/2 x {B.TS_Y1:.0f} mm (14.6 g/m)', 'structure hw', 2 * B.TS_Y1 / 1000 * 14.6, G.TAIL['x_le'] + 0.3 * G.TAIL['cr'] + 60 * k, 0, G.TAIL['z'], 'A')
    yf = G.FLAP_Y[1] - (B.Y_ROOT - 36); ya = G.AIL_Y[1] - (B.Y_ROOT - 36)
    a(f'2 x carbon flap torque tube 4/3 x {yf:.0f} mm (8.5 g/m)', 'linkage hw', 2 * yf * 0.0085, B.hinge_x(B.Y_ROOT) + 5, 0, B.HZ0, 'A')
    a(f'2 x steel aileron torque rod 2 mm x {ya:.0f} mm (24.7 g/m)', 'linkage hw', 2 * ya * 0.0247, B.hinge_x(150) + 5, 0, B.HZ0 + 2, 'A',
      'music wire; carbon is far too soft in torsion over this length')
    a(f'2 mm carbon elevator spine 2 x {G.TAIL["b"] / 2:.0f} mm + 3 mm carbon rudder rod 140 mm', 'linkage hw', G.TAIL['b'] / 1000 * 4.7 + 0.14 * 10.6, 1150 * k, 0, 260 * k, 'A')
    a('pushrods 1.2 mm steel ~0.55 m + 6 clevises / Z-bends', 'linkage hw', 0.55 * 8.9 + 3.0, 820 * k, 0, 120 * k, 'A')
    a('M3 nylon screws (2) + M3 heat-set inserts (2) + M2.5 motor screws (4) + servo screws', 'fasteners', 4.0, 600 * k, 0, 40 * k, 'A')
    a('glue for permanent joints (hull, fin, floats, stub): ~8 g medium CA / 5-min epoxy', 'fasteners', 8.0, 650 * k, 0, 60 * k, 'A')
    a('gasket tape (hatch), grease (bushings), sealant', 'fasteners', 3.0, 580 * k, 0, 70 * k, 'A')
    a('wiring: 4 x 3 tail phase leads 20 AWG ~0.75 m, EDF leads 18 AWG, pack lead 14 AWG, servo/GPS/RX leads, bullets, shrink', 'wiring', 80.0, 600 * k, 0, 80 * k, 'A',
      'bottom-up estimate ~66 g + 20 % (the scale-study harness scaling gave 120 g: conservative case)')
    return R

def cg(rows):
    m = sum(r['mass_g'] for r in rows)
    return m, sum(r['mass_g'] * r['x'] for r in rows) / m, sum(r['mass_g'] * r['y'] for r in rows) / m, sum(r['mass_g'] * r['z'] for r in rows) / m

def build(rho_lw, pack, tail='CR2805+6x4E', av='cheap', target=0.46):
    pr, man = printed(rho_lw); bo = bought(pack, tail, av); rows = pr + bo
    bat = [r for r in rows if r['group'] == 'battery']
    lo, hi = B.HATCH_B['x'][0] + 4 + 60 + C.BATTS[pack]['dims'][0] / 2, B.HATCH_B['x'][1] - 4 - C.BATTS[pack]['dims'][0] / 2
    xt = G.X_MAC_LE + target * G.MAC
    for r in bat: r['x'] = 0.0
    m0, x0, _, _ = cg([r for r in rows if r['group'] != 'battery']); mb = sum(r['mass_g'] for r in bat)
    xb = ((m0 + mb) * xt - m0 * x0) / mb; xb_c = min(max(xb, lo), hi)
    for r in bat: r['x'] = xb_c + (-38 * k if r['item'].startswith('XT60') else 0)
    m, x, y, z = cg(rows); mbal = 0.0
    if x > G.X_MAC_LE + 0.51 * G.MAC:          # battery already at the front stop: nose ballast (bow, x 60) to bring CG to 50 % MAC
        xt2 = G.X_MAC_LE + 0.50 * G.MAC; xbow = 60.0 * k
        mbal = m * (x - xt2) / (xt2 - xbow)
        rows.append(dict(item='nose ballast (steel/lead in the bow tip pocket)', group='ballast', qty=1, mass_g=mbal, x=xbow, y=0, z=25 * k, grade='calc', note='only if CG is aft of 51 % MAC with the pack at its front stop'))
        m, x, y, z = cg(rows)
    return rows, dict(mass_g=m, x_cg=x, y_cg=y, z_cg=z, cg_mac=(x - G.X_MAC_LE) / G.MAC, batt_x=xb_c, batt_x_wanted=xb, batt_range=(lo, hi),
                      ballast_needed_g=mbal)

def perf(mass_rows, pack, tail):
    """study.evaluate with this mass build-up."""
    grp = {}
    for r in mass_rows: grp[r['group']] = grp.get(r['group'], 0) + r['mass_g']
    ST.mass_buildup = lambda g, mods, pick, I: dict(grp)
    g = ST.geom(int(SC)); mods = ST.modules(g)
    g['S_m2'] = G.S_REF / 1e6; g['mac_mm'] = G.MAC; g['span_mm'] = G.SPAN     # semi-scale wing
    pick = dict(tail=tail, edf='AEO30', batt=pack, servo='ES08MAII', av='micro', nserv=4, perception=False)
    r, M = ST.evaluate(g, mods, pick)
    req = ST.REQ; b = C.BATTS[pack]
    r['hinge_sf_shared'] = C.SERVOS['ES08MAII']['torque_kgcm'] / max(2 * r['hinge_kgcm'] * CS_HINGE_K, 1e-9)   # one servo drives BOTH ailerons
    r['ok'] = dict(TW=r['TW'] >= req['TW_min'], hump=r['hump_margin'] >= req['hump_margin_min'], tail_only=r['hump_tail_only'] >= req['hump_tail_only_min'],
                   cruise=r['cruise_margin'] >= req['cruise_margin_min'], endur=r['endur_min'] >= req['endur_min'],
                   C=r['I_peak'] <= req['C_use'] * b['C'] * b['Ah'], servo=r['hinge_sf_shared'] >= req['servo_torque_sf'],
                   takeoff=not math.isnan(r['t_takeoff']))
    return r

def main():
    os.makedirs(os.path.join(ROOT, 'reports'), exist_ok=True)
    out = []; summary = {}
    for rho in (0.62, 0.80):
        for tail in ('CR2805+6x4E', 'CR2805+7x5E'):
            for pack in PACKS:
                rows, c = build(rho, pack, tail)
                r = perf(rows, pack, tail)
                key = f'{rho:.2f}|{tail}|{pack}'
                summary[key] = dict(rho=rho, tail=tail, pack=pack, **{kk: (list(v) if isinstance(v, tuple) else v) for kk, v in c.items()},
                                    S_dm2=r['mass_g'] / r['wl_gdm2'],
                                    wl=r['wl_gdm2'], TW=r['TW'], TW_tail=r['TW_tail'], T_static=r['T_static'], hump=r['hump_margin'], hump_tail=r['hump_tail_only'],
                                    cruise_margin=r['cruise_margin'], V_cruise=r['V_cruise'], Vs_ge=r['Vs_ge'], Vs_free=r['Vs_free'], Vs_flap=r['Vs_flap'], VLO=r['VLO'], Re_cruise=r['Re_cruise'], D_cruise=r['D_cruise'], LD_ge=r['LD_ge'], P_cruise=r['P_cruise_W'], endur=r['endur_min'],
                                    flight_min_est=r['endur_min'] * 0.8, I_peak=r['I_peak'], C_peak=r['C_peak'], t_to=r['t_takeoff'], x_to=r['x_takeoff'],
                                    draft=r['draft_mm'], z_wl=r['z_wl_mm'], reserve_buoy=r['reserve_buoy'], hinge_sf_shared=r['hinge_sf_shared'], ok=r['ok'],
                                    all_ok=all(r['ok'].values()))
                if tail == 'CR2805+6x4E' and pack in ('3S1000', '3S1300'):
                    fn = os.path.join(ROOT, 'reports', f'snoopy_{TAG}_printed_mass_cg_{"lwpla062" if rho == 0.62 else "hyper080"}_{pack}.csv')
                    with open(fn, 'w', newline='') as fh:
                        w = csv.writer(fh); w.writerow(['item', 'group', 'qty', 'mass_g', 'x_mm', 'y_mm', 'z_mm', 'grade', 'note'])
                        for rr in sorted(rows, key=lambda q: (q['group'], -q['mass_g'])):
                            w.writerow([rr['item'], rr['group'], rr['qty'], f"{rr['mass_g']:.1f}", f"{rr['x']:.1f}", f"{rr['y']:.1f}", f"{rr['z']:.1f}", rr['grade'], rr['note']])
                        w.writerow(['TOTAL', '', '', f"{c['mass_g']:.1f}", f"{c['x_cg']:.1f}", f"{c['y_cg']:.2f}", f"{c['z_cg']:.1f}", '', f"CG {c['cg_mac']:.3f} MAC; battery centre x {c['batt_x']:.0f}"])
                    grp = {}
                    for rr in rows: grp[rr['group']] = grp.get(rr['group'], 0) + rr['mass_g']
                    summary[key]['groups'] = grp
    json.dump(summary, open(os.path.join(ROOT, 'reports', f'snoopy_{TAG}_printed_perf.json'), 'w'), indent=1, default=float)
    print(f"{'rho':>5} {'tail':12} {'pack':7} {'mass':>6} {'wl':>5} {'CG%':>5} {'bx':>5} {'TW':>5} {'hump':>5} {'tOnly':>5} {'endur':>5} {'Vcr':>5} {'Ipk':>5} {'srvSF':>5} {'bal':>4} {'Vsge':>5} ok")
    for kk, s in summary.items():
        print(f"{s['rho']:5.2f} {s['tail']:12} {s['pack']:7} {s['mass_g']:6.0f} {s['wl']:5.1f} {100 * s['cg_mac']:5.1f} {s['batt_x']:5.0f} {s['TW']:5.2f} {s['hump']:5.2f} {s['hump_tail']:5.2f} "
              f"{s['endur']:5.1f} {s['V_cruise']:5.1f} {s['I_peak']:5.1f} {s['hinge_sf_shared']:5.1f} {s['ballast_needed_g']:4.0f} {s['Vs_ge']:5.2f} {'' if s['all_ok'] else [k_ for k_, v in s['ok'].items() if not v]}")

if __name__ == '__main__':
    main()
