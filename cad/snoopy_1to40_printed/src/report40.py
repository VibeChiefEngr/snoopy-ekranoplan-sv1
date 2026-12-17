"""Print hours, filament, part / pin / fastener counts, filament cost and a manufacturability (wall) table from the manifest.
Estimates (A): LW-PLA single-wall path = V / (0.5 mm line x 0.25 mm layer) at 45 mm/s (eSUN: 40-80 mm/s, no retraction)
x 1.25 overhead (travel, first layer, Z moves); PETG: V x 0.85 at 6 mm3/s x 1.3; filament = part mass x 1.07 (skirt, purge, failures)."""
import os, sys, json, math, csv
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import geom40 as G
EXP = os.path.join(ROOT, 'exports' + ('_semi' if G.WING == 'semi' else ''))
TAG = G.TAG
PRICE = {'eSUN ePLA-LW (0.62)': 33.0, 'Creality Hyper Lightweight PLA (0.80)': 59.72, 'PETG': 20.0}   # $/kg (A: mid of the listings)
def main():
    man = json.load(open(os.path.join(EXP, 'manifest.json')))
    bf = {r['part']: r for r in csv.DictReader(open(os.path.join(ROOT, 'reports', os.path.basename(EXP) + '_bedfit.csv')))}
    rows = []; tot = dict(h=0, lw_cm3=0, petg_cm3=0, parts=0, prints=0, pins=0)
    for nm, d in sorted(man.items()):
        V = d['volume_mm3']; q = d['qty']
        if d['material'] == 'LW-PLA':
            h = V / (0.5 * 0.25) / 45.0 * 1.25 / 3600 + 0.1; tot['lw_cm3'] += V / 1000 * q
        else:
            h = V * (1.0 if nm.startswith('PIN_') else 0.85) / 6.0 * 1.3 / 3600 + (0.0 if nm.startswith('PIN_') else 0.1); tot['petg_cm3'] += V / 1000 * q * (1.0 if nm.startswith('PIN_') else 0.85)
        if nm.startswith('PIN_'):
            tot['pins'] += q; h = h * q + 0.15      # all pins of one size on one plate
            tot['prints'] += 1
        else:
            h = h * q; tot['parts'] += q; tot['prints'] += q
        tot['h'] += h
        rows.append(dict(part=nm, material=d['material'], qty=q, volume_cm3=round(V / 1000, 1), mass_g_062=round(V / 1000 * q * (0.62 if d['material'] == 'LW-PLA' else 1.27 * (0.85 if not nm.startswith('PIN_') else 1)), 1),
                         mass_g_080=round(V / 1000 * q * (0.80 if d['material'] == 'LW-PLA' else 1.27 * (0.85 if not nm.startswith('PIN_') else 1)), 1),
                         print_h=round(h, 2), up=d['up'], bed=bf.get(nm, {}).get('result', '?'), height_mm=bf.get(nm, {}).get('height_mm', ''),
                         min_wall_mm=min([v for v in d['walls'].values() if isinstance(v, (int, float))] or [0]), walls=';'.join(f'{k}={v}' for k, v in d['walls'].items()), note=d['note']))
    fn = os.path.join(ROOT, 'reports', f'{TAG}_parts_print_table.csv')
    with open(fn, 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); [w.writerow(r) for r in rows]
    lw062 = tot['lw_cm3'] * 0.62 * 1.07 / 1000; lw080 = tot['lw_cm3'] * 0.80 * 1.07 / 1000; petg = tot['petg_cm3'] * 1.27 * 1.07 / 1000
    out = dict(printed_parts=tot['parts'], print_jobs=tot['prints'], pins=tot['pins'], print_hours=tot['h'], lw_cm3=tot['lw_cm3'], petg_cm3=tot['petg_cm3'],
               filament_kg_lw_062=lw062, filament_kg_lw_080=lw080, filament_kg_petg=petg,
               cost_lw_esun=lw062 * PRICE['eSUN ePLA-LW (0.62)'], cost_lw_creality=lw080 * PRICE['Creality Hyper Lightweight PLA (0.80)'], cost_petg=petg * PRICE['PETG'],
               spools_esun=math.ceil(lw062), spools_creality=math.ceil(lw080))
    json.dump(out, open(os.path.join(ROOT, 'reports', f'{TAG}_print_summary.json'), 'w'), indent=1)
    for k, v in out.items(): print(f'{k:22s} {v:.2f}' if isinstance(v, float) else f'{k:22s} {v}')
if __name__ == '__main__':
    main()
