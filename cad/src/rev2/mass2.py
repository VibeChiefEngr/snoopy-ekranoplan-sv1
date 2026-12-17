"""Rev 2 mass + CG estimate: manifest volumes/centroids + wood + film + hardware + electrical (with rev 2 swaps)."""
import os, sys, json, csv, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ROOT = os.path.join(HERE, '../..')
from params2 import BATT
M = json.load(open(os.path.join(ROOT, 'cad_out_rev2/manifest.json')))
SH = json.load(open(os.path.join(ROOT, '../shared_params.json')))
RHO = {'LW-PLA': 0.62, 'PETG': 1.27, 'aluminium': 2.70, 'carbon_rod': 1.55,
       'balsa2.4': 0.16, 'balsa1.6': 0.13, 'balsa_hard': 0.20, 'ply3': 0.50, 'spruce': 0.45, 'basswood': 0.42, 'carbon': 1.55, 'pvc': 1.38, 'aluminum': 2.7, 'steel': 7.8, 'fiberglass': 1.9}
# solid-modelled PETG parts printed with sparse infill: effective fill fraction
FILL = {'nacelle_pylon': 0.45, 'gear_main_yoke': 0.50, 'gear_nose_mount': 0.60, 'gear_nose_fork': 0.70, 'edf_bulkhead': 1.0, 'batt_cradle': 0.6}
GEAR_PREFIX = ('gear_', 'cots_gear', 'cots_wheel')
COTS_SKIP = ('cots_',)            # cots placeholders are counted from the electrical list instead
WET = 2.05
S = dict(wing=SH['wing']['area_m2'], tail=SH['tailplane']['area_m2'], fin=SH['fin']['area_m2'])

def run():
    items = []          # (name, g, x, category)
    gear_items = []
    by = {p['name']: p for p in M['parts']}
    for p in M['parts']:
        n = p['name']
        if n.startswith(COTS_SKIP) and not n.startswith(('cots_gear', 'cots_wheel', 'cots_wand')): continue
        if p['material'] in ('wood', 'film'): continue
        if n.startswith(('cots_gear', 'cots_wheel', 'cots_wand')):
            g = {'cots_gear_axle': 3.0, 'cots_wheel_main_L': 9.0, 'cots_wheel_main_R': 9.0, 'cots_wheel_nose': 5.0, 'cots_wand_magnet': 0.6}[n]
        else:
            g = p['volume_mm3'] / 1000 * RHO[p['material']] * FILL.get(n, 1.0)
        row = (n, round(g, 1), p['centroid'][0], 'printed' if p['printed'] else p['material'])
        (gear_items if (n.startswith(GEAR_PREFIX) and n != 'gear_blank_plugs') else items).append(row)
    # wood by structure group (centroid of the structure solid)
    wood = collections.defaultdict(float)
    for grp, mat, vol, kind in M['wood_items']:
        wood[grp] += vol / 1000 * RHO[mat]
    grpmap = {'wing_center': 'wing_center_structure', 'wing_panel_L': 'wing_panel_L_structure', 'wing_panel_R': 'wing_panel_R_structure',
              'tailplane': 'tailplane_structure', 'fin': 'fin_structure'}
    for grp, g in wood.items():
        nm = grpmap.get(grp) or next((k for k in by if k.startswith(grp) and k.endswith('structure')), None)
        x = by[nm]['centroid'][0] if nm in by else 760.0
        items.append(('wood: ' + grp, round(g * 1.10, 1), x, 'wood+10% glue'))
    for k, nm in (('wing', 'wing_center_film'), ('tail', 'tailplane_film'), ('fin', 'fin_film')):
        items.append((f'film {k} ({S[k] * WET:.3f} m2 x 45 g/m2)', round(S[k] * WET * 45, 1), by[nm]['centroid'][0], 'film'))
    tubs = M['tubs']; nscr = sum(t['n_screws'] for t in tubs.values()); cord = sum(t['cord_len_mm'] for t in tubs.values())
    gl = [g for t in tubs.values() for g in t['glands']]
    n9 = sum(g['type'] == 'PG9' for g in gl); n7 = sum(g['type'] == 'PG7' for g in gl); nv = sum(g['type'] == 'M12vent' for g in gl)
    n_ins = nscr + 8 * 4 + 4 + 6 + 8 + 4   # lids + hull joints (8x4) + tub ears + belly pans + floats + nacelle
    hw = [('M3 heat-set inserts x%d (0.35 g)' % n_ins, n_ins * 0.35, 800), ('M3 SS screws x%d (0.75 g)' % (n_ins + 4), (n_ins + 4) * 0.75, 800),
          ('O-ring cord 2 mm Buna-N %.0f mm' % cord, cord / 1000 * 3.8, 812), ('PG9 glands x%d (5 g)' % n9, n9 * 5.0, 880),
          ('PG7 glands x%d (3.5 g)' % n7, n7 * 3.5, 900), ('M12 vents x%d (3 g)' % nv, nv * 3.0, 890),
          ('pitot barb + sealant + silicone grease', 6.0, 830), ('hinges, horns, pushrods, servo extensions', 70.0, 950),
          ('wing tubes/bolts, magnets', 25.0, 700),
          ('LiPo bag x2 (McMaster 4895T2 PE) + adhesive shrink + epoxy + hook-loop strap + foam + XT60 pair', 22.0, BATT['x'])]
    for n, g, x in hw: items.append((n, round(g, 1), x, 'hardware'))
    # electrical: core parts with rev 2 swaps
    pos = {'fc': 900, 'esc4': 900, 'pab': 870, 'cannode': 1300, 'gps': 1000, 'sonar': 1360, 'radio': 940, 'rx': 950, 'bec': 960,
           'srv_sw': 700, 'srv_x10': 1330, 'edf': 212, 'batt': by['cots_battery']['centroid'][0], 'wiring': 800,
           'cam_tail': 1360, 'aspd': 840, 'tx': 0, 'cam_bow': 120, 'pi5': by['cots_pi5']['centroid'][0], 'picam': 60, 'cabling': 600}
    elec = []
    for r in csv.DictReader(open(os.path.join(ROOT, '../twin-julia/data/parts.csv'))):
        if r['status'] not in ('core', 'crawl', 'walk') or r['id'] in ('tx',): continue
        q = int(r['qty']); g = float(r['unit_mass_g'])
        if r['id'] == 'prop': continue                              # replaced by the contra set
        if r['id'] == 'tmotor':
            elec.append(('Himax CR2816-1100 contra motor (incl. adapters)', 164.0, NAC_X(), r['status']))
            elec.append(('APC 8x6E + 8x6EP props x2', 24.0, NAC_X() - 30, r['status'])); continue
        if r['id'] == 'srv_sv':           # 4 x SV-1250MGP: 2 elevator halves (tail) + 2 flaps (wing); parts.csv rev 2.1-hw rows: srv_sv x4, srv_sw x4, srv_x10 x1
            elec.append(('Savox SV-1250MGP HV x%d (elevator halves, tail)' % (q // 2), (q // 2) * g, 1600, r['status']))
            elec.append(('Savox SV-1250MGP x%d (flaps; boot + conformal coat)' % (q - q // 2), (q - q // 2) * g, 950, r['status'])); continue
        if r['id'] == 'wiring':
            elec.append(('wiring (rev 1 220 g + 2nd contra 3-phase run up the fin +30 g)', 250.0, 900, r['status'])); continue
        elec.append((r['part'][:58] + (' x%d' % q if q > 1 else ''), q * g, pos.get(r['id'], 900), r['status']))
    elec.append(('AS5600 board (potted in wand pod) + 4-core lead', 6.0, 1000, 'walk'))
    tot = lambda L: sum(i[1] for i in L)
    mom = lambda L: sum(i[1] * i[2] for i in L)
    tiers = {}
    for tier, keep in (('core', ('core',)), ('crawl', ('core', 'crawl')), ('walk', ('core', 'crawl', 'walk'))):
        E = [e for e in elec if e[3] in keep]
        m = tot(items) + tot(E); xcg = (mom(items) + mom(E)) / m
        tiers[tier] = dict(all_up_g=round(m), x_cg_mm=round(xcg, 1))
    xle, mac = SH['wing']['x_le_root_m'] * 1000, SH['wing']['mac_m'] * 1000
    out = dict(airframe_items=items, electrical_items=elec, gear_kit=gear_items, gear_kit_g=round(tot(gear_items)),
               airframe_g=round(tot(items)), tiers=tiers, x_le_root_mm=xle, mac_mm=mac, target_g=3000)
    json.dump(out, open(os.path.join(ROOT, 'cad_out_rev2/mass_estimate.json'), 'w'), indent=1)
    L = ['# Rev 2 mass + CG estimate (generated by src/rev2/mass2.py)', '', '| item | g | x (mm) |', '|---|---:|---:|']
    for n, g, x, c in items: L.append(f'| {n} ({c}) | {g:.0f} | {x:.0f} |')
    L.append(f'| **airframe subtotal** | **{tot(items):.0f}** | |')
    for n, g, x, c in elec: L.append(f'| elec [{c}]: {n} | {g:.0f} | {x:.0f} |')
    for t, v in tiers.items():
        L.append(f'| **ALL-UP {t}** | **{v["all_up_g"]}** | CG x = {v["x_cg_mm"]} mm = {v["x_cg_mm"] - xle:.0f} mm aft of root LE |')
    L.append(f'| pavement gear kit (removable, not in flight mass) | {tot(gear_items):.0f} | |')
    open(os.path.join(ROOT, 'cad_out_rev2/mass_estimate.md'), 'w').write('\n'.join(L) + '\n')
    print('\n'.join(L))

def NAC_X():
    return (M['layout']['NAC']['x0'] + 60.0)

if __name__ == '__main__':
    run()
