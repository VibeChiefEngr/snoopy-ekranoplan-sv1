"""Rev A hybrid h2 - lightening ledger: grams per item (applied vs option), computed from the h2 CAD exports + h1/h2 mass roll-ups.
Run after build60h2.py + mass60h2.py:  ../venv/bin/python src/lighten60h2.py"""
import os, sys, json, csv
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, trimesh
import geom60 as G
ROOT = os.path.join(HERE, '..'); OUT = os.path.join(ROOT, 'exports_hybrid_h2'); REP = os.path.join(ROOT, 'reports')
M = json.load(open(os.path.join(OUT, 'manifest.json')))
h1 = json.load(open(os.path.join(REP, 'snoopy_1to60_revA_hybrid_mass_cg.json'))); h2 = json.load(open(os.path.join(REP, 'snoopy_1to60_revA_hybrid_h2_mass_cg.json')))
def rows(tag, cfg='crawl'):
    return {r['item']: r for r in csv.DictReader(open(os.path.join(REP, f'{tag}_mass_{cfg}.csv')))}
R1, R2 = rows('snoopy_1to60_revA_hybrid'), rows('snoopy_1to60_revA_hybrid_h2')
g = lambda R, pat: sum(float(r['mass_g']) for k, r in R.items() if pat(k))
T = G.T; RLW, RPLA, RPETG = G.RHO_LW, G.RHO_PLA, G.RHO_PETG
tab = []   # (id, item, grams (negative = saved), status, basis)
def add(i, item, dg, status, basis): tab.append(dict(id=i, item=item, delta_g=float(dg), status=status, basis=basis))

# ---------------- applied
add('A1', '3S 1500 mAh (143.5 g) -> 3S 1000 mAh (98 g listing)', 98.0 - 143.5, 'APPLIED', 'vendor listing weights; weigh the real pack')
fin1 = g(R1, lambda k: k.startswith('sealer / paint')); fin2 = g(R2, lambda k: k.startswith('NO PAINT'))
add('A2', 'no paint: sealer/paint 2.5 % of printed mass + 8 g sealant -> 4 g joint/ledge/servo-exit sealant', fin2 - fin1, 'APPLIED', f'{fin1:.1f} g -> {fin2:.1f} g')
w1 = g(R1, lambda k: k.startswith('battery lead')); w2 = g(R2, lambda k: k.startswith('socket lead')) + g(R2, lambda k: k.startswith('Amass XT90 pair'))
add('A3', 'battery lead 0.20 m + XT90 pair (12 g) -> 0.14 m socket lead + XT90 pair (8 g)', w2 - w1, 'APPLIED', f'{w1:.1f} g -> {w2:.1f} g (connector at the fwd end of the cradle, closer to the PAB)')
s1 = g(R1, lambda k: k == 'SLED_battery_M3')
s2 = g(R2, lambda k: k in ('BAT_cradle', 'BAT_shoe')); c2 = g(R2, lambda k: k.startswith('BAT_cam')); st = g(R2, lambda k: k.startswith('2 x velcro'))
add('A4', 'quick-swap carrier: old rail sled (PETG) -> fixed cradle + drop-in shoe + straps', s2 + st - s1, 'APPLIED (cost)', f'{s1:.1f} g -> cradle+shoe {s2:.1f} g + straps {st:.1f} g')
l1 = g(R1, lambda k: k.startswith('M3_hatch_lid')); l2 = g(R2, lambda k: k.startswith('M3_H3_batt_hatch_lid') or k.startswith('M3_H4_hatch_lid'))
add('A5', 'two lids (battery H3 + servo H4, 2 cams) instead of one long H3 lid', l2 + c2 - l1, 'APPLIED (cost)', f'lid {l1:.1f} g -> lids {l2:.1f} g + cams {c2:.1f} g')
gp1 = g(R1, lambda k: k.startswith('hatch gaskets')); gp2 = g(R2, lambda k: k.startswith('hatch gaskets'))
add('A6', 'extra gasket length (3rd hatch)', gp2 - gp1, 'APPLIED (cost)', 'tape')
# remaining delta (hull etc.)
tot1, tot2 = h1['configs']['crawl']['mass_g'], h2['configs']['crawl']['mass_g']
known = sum(t['delta_g'] for t in tab); other = (tot2 - tot1) - known
add('A7', 'hull/hatch geometry changes (split hatch H3|H4, bridge rib, no M2 pad change, cradle keys)', other, 'APPLIED (cost)', 'residual of the CAD roll-up difference')

# ---------------- options (NOT applied), from the h2 CAD
def mesh(k): return trimesh.load(os.path.join(OUT, 'stl', M[k]['file'] + '.stl'))
hull = [k for k in M if '_hull_' in k]
a_up = 0.0; vf_tot = 0.0; shell_m = 0.0
for k in hull:
    m = mesh(k); fc = m.triangles_center; ar = m.area_faces
    a_up += 0.5 * ar[fc[:, 2] > 40.0].sum()          # outer skin above the 40 mm line (inner skin ~ same area)
    vf_tot += M[k]['feature_volume_mm3']; shell_m += (M[k]['volume_mm3'] - M[k]['feature_volume_mm3']) * RLW / 1000
add('O1', 'hull walls 1.0 -> 0.8 mm above z = 40 mm (keel/bottom and joints stay 1.0)', -0.2 * a_up * RLW, 'OPTION (best candidate)', f'upper bound (area includes some internal feature faces): {0.5*a_up/100:.0f} cm2 skin x 0.2 mm x {RLW*1000:.2f} g/cm3; 0.8 mm = 2 x 0.4 mm lines (print test needed; slam/splash dents)')
fin = [k for k in M if k.startswith('T0_fin')]
fa = sum(0.5 * mesh(k).area for k in fin)
add('O2', 'fin fairing walls 1.0 -> 0.8 mm', -0.2 * fa * RLW, 'OPTION', f'{fa/100:.0f} cm2')
lids = [k for k in M if 'hatch_lid' in k]
lm = sum(M[k]['volume_mm3'] for k in lids) * RLW
add('O3', 'hatch lids 1.0 -> 0.8 mm', -0.2 * lm, 'OPTION', f'lids {lm:.1f} g; thinner lids flex under the gasket/cam load')
sl = [k for k in M if M[k]['kind'] == 'sled' and not k.startswith('BAT_')]
sm = sum(M[k]['volume_mm3'] for k in sl) * RPETG
add('O4', 'ESC/PAB/aft sleds PETG -> LW-PLA (rails creep/crack; not the battery cradle)', -sm * (1 - RLW / RPETG), 'OPTION (not recommended)', f'{sm:.1f} g of PETG sleds')
add('O5', 'hull features (collars, spigots, rails, bosses, channels) printed at foamed density instead of solid PLA', -vf_tot * (RPLA - RLW), 'OPTION (not recommended)', f'{vf_tot/1000:.1f} cm3 of features; weakens every joint, dovetail and M2 insert boss')
# bulkheads
Ab = 0.0; nb = 0
for nm, (x0, x1) in G.MODX.items():
    if nm == 'M1': continue
    pts = np.array(G.sec_yz(x0 + 0.5, 0.0, x0 >= G.X_STEP - 1e-6)); y, z = pts[:, 0], pts[:, 1]
    A = 0.5 * abs(np.dot(y, np.roll(z, 1)) - np.dot(z, np.roll(y, 1))); Ab += A; nb += 1
mb = Ab * T * RLW
add('O5b', 'trim 20 % of the solid-PLA joint features (shorter spigots, pocketed rail roots, thinner collars) - CAD rework + joint tests', -0.2 * vf_tot * RPLA, 'OPTION', 'about 20 % of the feature mass; needs a redesign pass, not a print setting')
add('O6', f'lightening cut-outs in the {nb} module bulkheads (55 % open)', -0.55 * mb, 'OPTION (not recommended)', f'bulkhead area {Ab/100:.0f} cm2 x {T} mm = {mb:.1f} g; opening them joins the compartments (flooding/splash isolation, hull stiffness at the joints)')
RPLY = 0.60
add('O7', '1.5 mm laser-ply bulkheads (replacing the printed 1.0 mm bulkheads)', Ab * 1.5 * RPLY / 1000 - mb, 'OPTION (adds mass)', f'ply {RPLY} g/cm3 x 1.5 mm vs LW-PLA {RLW*1000:.2f} g/cm3 x {T} mm; stiffer, but heavier; needs the cut-outs below to break even')
add('O8', '1.5 mm ply bulkheads + 55 % cut-outs + 0.8 mm shell above z 40', Ab * 1.5 * RPLY / 1000 * 0.45 - mb - 0.2 * a_up * RLW, 'OPTION (not recommended)', 'combined; ply with 55 % cut-outs, thinner shell')
foam = sum(float(r['mass_g']) for r in R2.values() if r['group'] == 'EPP foam surfaces')
add('O9', 'EPP 30 g/L -> 20 g/L for the wing/float/tail surfaces (not a print item)', -foam / 3.0, 'OPTION', f'{foam:.0f} g of EPP now; 20 g/L is softer (dents, flutter risk on thin tail)')
add('O10', 'true hot-swap backup cell', 0.0, 'DROPPED', 'owner swaps powered-off between flights; one README line only')
out = dict(rows=tab, total_h1_crawl_g=tot1, total_h2_crawl_g=tot2, applied_net_g=tot2 - tot1, applied_savings_g=sum(t['delta_g'] for t in tab if t['status'] == 'APPLIED'),
           option_total_not_recommended_g=sum(t['delta_g'] for t in tab if t['status'].startswith('OPTION (not')), option_recommended_g=sum(t['delta_g'] for t in tab if t['status'] in ('OPTION', 'OPTION (best candidate)')))
json.dump(out, open(os.path.join(REP, 'snoopy_1to60_revA_hybrid_h2_lightening.json'), 'w'), indent=1)
with open(os.path.join(REP, 'snoopy_1to60_revA_hybrid_h2_lightening.csv'), 'w', newline='') as fh:
    w = csv.writer(fh); w.writerow(['id', 'item', 'delta_g (negative = saved)', 'status', 'basis'])
    for t in tab: w.writerow([t['id'], t['item'], f"{t['delta_g']:+.1f}", t['status'], t['basis']])
for t in tab: print(f"{t['id']:3s} {t['delta_g']:+7.1f} g  {t['status']:26s} {t['item']}")
print(f"crawl total h1 {tot1:.1f} g -> h2 {tot2:.1f} g ({tot2-tot1:+.1f} g)")
