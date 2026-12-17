"""Build hours, print/laser time, material cost, heavy-build sensitivity and the mass-breakdown chart for configs A-D."""
import os, sys, csv, json
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
R = os.path.join(ROOT, 'reports'); S = json.load(open(os.path.join(R, 'mass_summary.json'))); LT = json.load(open(os.path.join(R, 'laser_time.json')))
res = S['results']
def load(cfg): return list(csv.DictReader(open(os.path.join(R, f'mass_cg_config{cfg}.csv'))))
def is_lw(r):
    g, s = r['group'], r['source']
    return g in ('printed hull', 'printed wing', 'printed tail', 'printed float') or 'LW' in s or 'x 0.62' in s or 'PRINTED EDF' in r['item'] or 'H1a' in r['item']
def is_petg(r):
    return (r['group'] in ('printed internal', 'printed pins', 'ballast') and 'lead' not in r['item']) or ('PETG' in r['item'] and r['group'].startswith('printed')) or 'shim kit' in r['item']
NEW = ('foam hull', 'wood wing', 'wood tail', 'wood fin', 'foam float')
out = {}
for cfg in 'ABCD':
    rows = [r for r in load(cfg) if r['item'] != 'TOTAL']
    lw = sum(float(r['mass_g']) for r in rows if is_lw(r)); petg = sum(float(r['mass_g']) for r in rows if is_petg(r) and not is_lw(r))
    new = sum(float(r['mass_g']) for r in rows if r['group'] in NEW)
    out[cfg] = dict(lw_g=lw, petg_g=petg, print_h=0.10 * lw + 0.05 * petg, wood_foam_g=new)
# laser hours (attended): B everything; C wing ribs only; D wing + tail ribs
lw_wing = (LT['rib_cut_mm']['t1p6'] * 22 / 36 / 1000 + LT['rib_cut_mm']['t1p5'] / 450 * 2 + LT['rib_cut_mm']['t3p0'] * 0.55 / 200 * 2.5) / 60 * 1.3
laser = dict(A=0.0, B=LT['laser_hours_B'], C=lw_wing, D=LT['laser_hours_wing_tail'])
# hands-on hours (estimates; v6 figure from docs/bom_cost_hours.md)
HANDS = {
 'A': [('print prep, cleanup, pins, glue, sanding', 12), ('systems install + linkages', 8)],
 'B': [('wing pair: ribs on the board, spar, bottom sheet, D-box, caps, LE, glass bottom, film, controls', 14), ('tailplane + elevators', 5), ('fin box + rudder', 3),
       ('hull: former/keel jig, Depron planking, sanding', 11), ('hull: glass + fill + sand, hatch frames, nose-module bond', 9), ('XPS floats: cut, shape, glass', 3),
       ('systems install in a new layout (battery over the wing)', 10)],
 'C': [('v6 hull + tail print prep, cleanup, glue', 10), ('wing pair (as B)', 14), ('XPS floats', 3), ('systems install + linkages', 8)],
 'D': [('v6 hull print prep, cleanup, glue', 9), ('wing pair (as B)', 14), ('tailplane + elevators + rudder', 6), ('XPS floats', 3), ('systems install + linkages', 8), ('tail lead + CG trim', 0.5)],
}
COST = {   # structure materials only (hardware is identical); USD, approximate, verify before buying
 'A': [('eSUN ePLA-LW 1 kg x 2 (v6 BOM)', 58, 74), ('PETG (on hand)', 2, 2)],
 'B': [('Depron 6 mm, 2 x 1 m2 sheets (n/a each, RCLeo) + oversize shipping', 40, 60), ('balsa 1/16 x 4 x 36 x 12 (n/a each)', 36, 60), ('balsa 3/32 + 1/8 sheet x 4 (controls)', 16, 24),
       ('balsa/spruce sticks (LE, longerons, caps)', 10, 15), ('lite ply 3 mm 600x400 x 2 (~n/a) + 1.5 mm birch ply', 15, 20), ('0.75 oz glass, 2 sq yd (n/a each, Radical RC)', 30, 35),
       ('Z-Poxy finishing resin 12 oz (n/a-30)', 25, 30), ('Oralight 2 m roll (~GBP 25) or UltraCote Lite', 20, 35), ('glues: aliphatic, foam-safe CA, UHU Por, 5-min epoxy', 20, 30),
       ('XPS offcut (floats, tailcone)', 0, 15), ('LW-PLA/PETG for the printed bits (~0.15 kg)', 5, 8), ('blades, sandpaper, pins, tape', 10, 15)],
 'C': [('eSUN ePLA-LW 1 kg x 1 (hull + tail ~0.6 kg)', 29, 37), ('balsa sheet x 9 + sticks', 35, 55), ('lite ply + 1.5 mm ply', 10, 15), ('0.75 oz glass 1 sq yd', 15, 17),
       ('Z-Poxy finishing resin 12 oz', 25, 30), ('Oralight 2 m roll', 20, 35), ('glues', 15, 20), ('XPS offcut', 0, 15)],
 'D': [('eSUN ePLA-LW 1 kg x 1', 29, 37), ('balsa sheet x 12 + sticks', 45, 70), ('lite ply + 1.5 mm ply', 10, 15), ('0.75 oz glass 1 sq yd', 15, 17),
       ('Z-Poxy finishing resin 12 oz', 25, 30), ('Oralight 2 m roll', 20, 35), ('glues', 15, 20), ('XPS offcut', 0, 15)],
}
TOOLS = 'Not counted: a covering iron + sock (~n/a-40) and a hot-wire bow (~n/a-40) if not owned; the laser and printer are on hand.'
table = []
for cfg in 'ABCD':
    r = res[cfg]; o = out[cfg]
    hands = sum(h for _, h in HANDS[cfg]) + laser[cfg]      # the laser must be attended
    clo = sum(a for _, a, b in COST[cfg]); chi = sum(b for _, a, b in COST[cfg])
    heavy = r['AUW_g'] + 0.25 * o['wood_foam_g']             # heavy build: wood/foam/glass items +25 %
    o.update(hands_h=hands, laser_h=laser[cfg], cost_lo=clo, cost_hi=chi, AUW_heavy=heavy)
    table.append(dict(config=r['name'], AUW_g=round(r['AUW_g']), AUW_heavy_build_g=round(heavy), dM_vs_A=round(r['dM_vs_A']), nose_ballast_g=round(r['nose_ballast_g'], 1),
                      tail_ballast_g=round(r['tail_ballast_g'], 1), battery_aft_mm=round(r['battery_aft_mm']), TW=round(r['TW'], 2), TW_heavy=round(S['thrust_g'] / heavy, 2),
                      wing_loading_gdm2=round(r['wing_loading_gdm2'], 1), V_stall_GE_ms=round(r['V_stall_GE_ms'], 2), Iyy_ratio=round(r['Iyy_ratio'], 2), Ixx_ratio=round(r['Ixx_ratio'], 2),
                      print_h=round(o['print_h']), laser_h=round(laser[cfg], 1), hands_on_h=round(hands), cost_usd=f'{clo:.0f}-{chi:.0f}'))
with open(os.path.join(R, 'config_comparison.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(table[0])); w.writeheader(); w.writerows(table)
with open(os.path.join(R, 'hours_cost_breakdown.csv'), 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['config', 'kind', 'item', 'low', 'high'])
    for cfg in 'ABCD':
        for n, h in HANDS[cfg]: w.writerow([cfg, 'hands-on h', n, h, h])
        w.writerow([cfg, 'laser h (attended)', 'rib/former cutting', round(laser[cfg], 1), round(laser[cfg], 1)])
        w.writerow([cfg, 'printer h (unattended)', 'all printed parts', round(out[cfg]['print_h']), round(out[cfg]['print_h'])])
        for n, a, b in COST[cfg]: w.writerow([cfg, 'USD', n, a, b])
json.dump(dict(out=out, table=table, hands=HANDS, cost=COST, tools=TOOLS), open(os.path.join(R, 'tradeoff.json'), 'w'), indent=1)
# chart
cats = ['hull', 'wing', 'tail + fin', 'floats', 'ballast', 'hardware + internals']
fig, ax = plt.subplots(figsize=(9, 4.2)); left = np.zeros(4); cols = ['#4C78A8', '#F2B701', '#3BB9C4', '#9D9D9D', '#555555', '#CCCCCC']
names = [res[c]['name'] for c in 'ABCD']
for k, col in zip(cats, cols):
    v = np.array([res[c]['by_group'].get(k, 0) for c in 'ABCD']); ax.barh(names, v, left=left, color=col, label=k); left += v
for i, t in enumerate(left): ax.text(t + 10, i, f'{t:.0f} g', va='center', fontsize=9)
ax.invert_yaxis(); ax.set_xlabel('mass (g)'); ax.legend(ncol=3, fontsize=8, loc='lower right'); ax.set_xlim(0, 1900); ax.set_title('AUW by group (CG trimmed to 45 % MAC)')
plt.tight_layout(); plt.savefig(os.path.join(ROOT, 'renders', 'mass_breakdown.png'), dpi=150)
for t in table: print(t)
