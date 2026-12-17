"""Rev A hybrid h3 lightening ledger vs h2 (and h1). Run after mass60h3.py."""
import os, sys, json, csv
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import geom60 as G
ROOT = os.path.join(HERE, '..'); REP = os.path.join(ROOT, 'reports')
h1 = json.load(open(os.path.join(REP, 'snoopy_1to60_revA_hybrid_mass_cg.json')))
h2 = json.load(open(os.path.join(REP, 'snoopy_1to60_revA_hybrid_h2_mass_cg.json')))
h3 = json.load(open(os.path.join(REP, 'snoopy_1to60_revA_hybrid_h3_mass_cg.json')))
L2 = json.load(open(os.path.join(REP, 'snoopy_1to60_revA_hybrid_h2_lightening.json')))

def rows(tag, cfg='crawl'):
    return {r['item']: r for r in csv.DictReader(open(os.path.join(REP, f'{tag}_mass_{cfg}.csv')))}
R2, R3 = rows('snoopy_1to60_revA_hybrid_h2'), rows('snoopy_1to60_revA_hybrid_h3')
g = lambda R, pred: sum(float(r['mass_g']) for k, r in R.items() if pred(k) and k != 'TOTAL')
tab = []
def add(i, item, dg, status, basis):
    tab.append(dict(id=i, item=item, delta_g=float(dg), status=status, basis=basis))

t1, t2, t3 = h1['configs']['crawl']['mass_g'], h2['configs']['crawl']['mass_g'], h3['configs']['crawl']['mass_g']
# group deltas h2 -> h3
def grp(R, name):
    # groups are in the csv 'group' column
    return sum(float(r['mass_g']) for k, r in R.items() if r.get('group') == name)
# item-level
pr2, pr3 = g(R2, lambda k: R2[k]['group']=='printed airframe'), g(R3, lambda k: R3[k]['group']=='printed airframe')
fo2, fo3 = g(R2, lambda k: R2[k]['group']=='EPP foam surfaces'), g(R3, lambda k: R3[k]['group']=='EPP foam surfaces')
fi2, fi3 = g(R2, lambda k: R2[k]['group']=='covering film'), g(R3, lambda k: R3[k]['group']=='covering film')
# hull / fin / lids specifically
hull2 = g(R2, lambda k: '_hull_' in k)
hull3 = g(R3, lambda k: '_hull_' in k)
fin2 = g(R2, lambda k: k.startswith('T0_fin'))
fin3 = g(R3, lambda k: k.startswith('T0_fin'))
lid2 = g(R2, lambda k: 'hatch_lid' in k)
lid3 = g(R3, lambda k: 'hatch_lid' in k)
add('H3-A1', 'hull walls 1.0 -> 0.8 mm above z 40 (1.0 mm keel, joints, rails, bosses, 8 mm hatch coamings)', hull3-hull2, 'APPLIED', f'hull printed mass {hull2:.1f} g -> {hull3:.1f} g')
add('H3-A2', 'fin fairing walls 1.0 -> 0.8 mm (tongue, servo pockets, pylon, nacelle kept)', fin3-fin2, 'APPLIED', f'fin {fin2:.1f} g -> {fin3:.1f} g')
add('H3-A3', 'hatch lids 1.0 -> 0.8 mm + underside ribs and cam pads', lid3-lid2, 'APPLIED', f'lids {lid2:.1f} g -> {lid3:.1f} g (ribs add a little back)')
add('H3-A4', 'EPP 30 g/L -> 20 g/L (JSP ARPRO / ARPLANK 1.3 pcf class; same outer volume)', fo3-fo2, 'APPLIED', f'foam {fo2:.1f} g -> {fo3:.1f} g; film unchanged at {fi3:.1f} g')
known = sum(t['delta_g'] for t in tab)
resid = (t3 - t2) - known
add('H3-A5', 'other printed-part residual (W0h, features, rounding)', resid, 'APPLIED', 'roll-up residual')
# carry forward h2 applied (informational)
add('ref-h2', 'h2 already applied (smaller pack, no paint, shorter lead, minus swap hardware)', t2-t1, 'ALREADY IN H2', f'h1 {t1:.1f} g -> h2 {t2:.1f} g')
# options still not applied
for t in L2['rows']:
    if t['id'] in ('O4','O5','O5b','O6','O7','O8','O10'):
        add('H3-'+t['id'], t['item']+' (still not applied)', t['delta_g'], t['status'].replace('OPTION (best candidate)','OPTION'), t['basis'])

out = dict(rows=tab, total_h1_crawl_g=t1, total_h2_crawl_g=t2, total_h3_crawl_g=t3,
           h3_vs_h2_g=t3-t2, h3_vs_h1_g=t3-t1)
json.dump(out, open(os.path.join(REP, 'snoopy_1to60_revA_hybrid_h3_lightening.json'), 'w'), indent=1)
with open(os.path.join(REP, 'snoopy_1to60_revA_hybrid_h3_lightening.csv'), 'w', newline='') as fh:
    w = csv.writer(fh); w.writerow(['id','item','delta_g (negative = saved)','status','basis'])
    for t in tab: w.writerow([t['id'], t['item'], f"{t['delta_g']:+.1f}", t['status'], t['basis']])
for t in tab:
    print(f"{t['id']:8s} {t['delta_g']:+7.1f} g  {t['status']:22s} {t['item'][:80]}")
print(f"crawl h1 {t1:.1f} -> h2 {t2:.1f} -> h3 {t3:.1f} g")
